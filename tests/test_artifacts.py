import hashlib
import json
import os
from pathlib import Path

import pytest
import torch
from safetensors.torch import save as serialize_safetensors

from stateabi import artifacts
from stateabi.artifacts import (
    MANIFEST_NAME,
    PAYLOAD_NAME,
    Artifact,
    capture_artifact,
    load_artifact,
    read_manifest,
    write_artifact,
)
from stateabi.canonical import canonical_bytes
from stateabi.reference import Cache, TinyTransformer
from stateabi.fingerprint import fingerprint_producer
from stateabi.schemas import (
    EnvironmentFingerprint,
    StateManifest,
    canonical_model_bytes,
    load_canonical_model,
)


@pytest.fixture(scope="module")
def model():
    torch.set_num_threads(1)
    return TinyTransformer(seed=42)


@pytest.fixture
def fingerprint(model, identity_runtime_stub):
    return fingerprint_producer(model)


@pytest.fixture
def artifact(model, fingerprint):
    return capture_artifact(model, [1, 3, 5, 7], fingerprint)


def cache_tensors(cache):
    return {
        f"{layer}.{kind}": tensor.detach().contiguous().clone()
        for layer, pair in enumerate(cache.layers)
        for kind, tensor in zip(("key", "value"), pair)
    }


def rewrite_manifest(path, **changes):
    manifest = load_canonical_model(StateManifest, path.read_bytes())
    values = manifest.model_dump(mode="json")
    values.update(changes)
    path.write_bytes(canonical_model_bytes(StateManifest.create(**values)))


def test_exact_round_trip(artifact, tmp_path):
    destination = tmp_path / "state"
    assert write_artifact(destination, artifact) == destination
    assert (destination / MANIFEST_NAME).is_file()
    assert (destination / PAYLOAD_NAME).is_file()
    loaded = load_artifact(destination)
    assert loaded.manifest == artifact.manifest
    assert loaded.cache.length == artifact.cache.length
    for original, restored in zip(cache_tensors(artifact.cache).values(),
                                  cache_tensors(loaded.cache).values()):
        assert torch.equal(original, restored)
    raw = (destination / PAYLOAD_NAME).read_bytes()
    assert artifact.manifest.payload_digest == "sha256:" + hashlib.sha256(raw).hexdigest()
    assert artifact.manifest.payload_bytes == sum(
        descriptor.nbytes for descriptor in artifact.manifest.tensor_descriptors
    )


def test_read_manifest_returns_validated_metadata(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    assert read_manifest(destination) == artifact.manifest
    (destination / PAYLOAD_NAME).unlink()
    assert read_manifest(destination) == artifact.manifest
    with pytest.raises(ValueError):
        load_artifact(destination)


def test_loaded_cache_can_continue(model, fingerprint, tmp_path):
    prefix = [1, 5, 9]
    artifact = capture_artifact(model, prefix, fingerprint)
    destination = write_artifact(tmp_path / "state", artifact)
    loaded = load_artifact(destination)
    restored, cache = model.step(2, loaded.cache)
    clean, _ = model.full(prefix + [2])
    torch.testing.assert_close(restored, clean[-1], atol=1e-5, rtol=1e-5)
    assert cache.length == 4


def test_refuses_to_overwrite_existing_artifact(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    before = (destination / MANIFEST_NAME).read_bytes()
    with pytest.raises(FileExistsError):
        write_artifact(destination, artifact)
    assert (destination / MANIFEST_NAME).read_bytes() == before


def test_failed_payload_write_leaves_no_complete_artifact(artifact, tmp_path, monkeypatch):
    original = artifacts._write_bytes

    def fail_on_payload(path, content):
        if path.name == PAYLOAD_NAME:
            raise OSError("simulated interrupted write")
        return original(path, content)

    monkeypatch.setattr(artifacts, "_write_bytes", fail_on_payload)
    destination = tmp_path / "state"
    with pytest.raises(OSError):
        write_artifact(destination, artifact)
    assert not destination.exists()
    assert not list(tmp_path.glob(".state.tmp-*"))


def test_failed_directory_replace_leaves_no_complete_artifact(artifact, tmp_path, monkeypatch):
    def fail_replace(source, target):
        raise OSError("simulated replace failure")

    monkeypatch.setattr(artifacts.os, "replace", fail_replace)
    destination = tmp_path / "state"
    with pytest.raises(OSError):
        write_artifact(destination, artifact)
    assert not destination.exists()
    assert not list(tmp_path.glob(".state.tmp-*"))


def test_payload_tamper_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    payload = destination / PAYLOAD_NAME
    payload.write_bytes(payload.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="digest"):
        load_artifact(destination)


def test_truncated_payload_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    payload = destination / PAYLOAD_NAME
    payload.write_bytes(payload.read_bytes()[:-1])
    with pytest.raises(ValueError):
        load_artifact(destination)


def test_manifest_digest_tamper_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    rewrite_manifest(destination / MANIFEST_NAME, payload_digest="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="digest"):
        load_artifact(destination)


def test_transition_digest_tamper_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    manifest_path = destination / MANIFEST_NAME
    rewrite_manifest(manifest_path, positions_digest="sha256:" + "0" * 64)
    with pytest.raises(ValueError, match="positions"):
        load_artifact(destination)
    rewrite_manifest(
        manifest_path,
        positions_digest=artifact.manifest.positions_digest,
        mask_digest="sha256:" + "0" * 64,
    )
    with pytest.raises(ValueError, match="mask"):
        load_artifact(destination)


def test_manifest_id_tamper_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    path = destination / MANIFEST_NAME
    values = json.loads(path.read_text(encoding="utf-8"))
    values["manifest_id"] = "sha256:" + "0" * 64
    path.write_bytes(canonical_bytes(values))
    with pytest.raises(ValueError, match="manifest"):
        load_artifact(destination)


def test_extra_payload_tensor_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    payload_path = destination / PAYLOAD_NAME
    tensors = cache_tensors(artifact.cache)
    tensors["extra"] = torch.ones(1, dtype=torch.float32)
    payload_path.write_bytes(serialize_safetensors(tensors))
    digest = "sha256:" + hashlib.sha256(payload_path.read_bytes()).hexdigest()
    rewrite_manifest(destination / MANIFEST_NAME, payload_digest=digest)
    with pytest.raises(ValueError, match="keys"):
        load_artifact(destination)


def test_wrong_payload_shape_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    payload_path = destination / PAYLOAD_NAME
    tensors = cache_tensors(artifact.cache)
    first = next(iter(tensors))
    tensors[first] = torch.zeros((1, 2, 8, 16), dtype=torch.float32)
    payload_path.write_bytes(serialize_safetensors(tensors))
    digest = "sha256:" + hashlib.sha256(payload_path.read_bytes()).hexdigest()
    rewrite_manifest(destination / MANIFEST_NAME, payload_digest=digest)
    with pytest.raises(ValueError, match="geometry"):
        load_artifact(destination)


def test_nonfinite_payload_tensor_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    payload_path = destination / PAYLOAD_NAME
    tensors = cache_tensors(artifact.cache)
    first = next(iter(tensors))
    tensors[first] = torch.full_like(tensors[first], float("nan"))
    payload_path.write_bytes(serialize_safetensors(tensors))
    digest = "sha256:" + hashlib.sha256(payload_path.read_bytes()).hexdigest()
    rewrite_manifest(destination / MANIFEST_NAME, payload_digest=digest)
    with pytest.raises(ValueError, match="nonfinite"):
        load_artifact(destination)


def test_manifest_and_payload_size_limits(artifact, tmp_path, monkeypatch):
    destination = write_artifact(tmp_path / "state", artifact)
    monkeypatch.setattr(artifacts, "MAX_MANIFEST_BYTES", 10)
    with pytest.raises(ValueError, match="exceeds"):
        load_artifact(destination)
    monkeypatch.setattr(artifacts, "MAX_MANIFEST_BYTES", 1024 * 1024)
    monkeypatch.setattr(artifacts, "MAX_PAYLOAD_BYTES", 1)
    monkeypatch.setattr(artifacts, "MAX_SAFETENSORS_OVERHEAD", 0)
    with pytest.raises(ValueError, match="size bound"):
        load_artifact(destination)


def test_missing_manifest_or_payload_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    (destination / PAYLOAD_NAME).unlink()
    with pytest.raises(ValueError, match="unavailable"):
        load_artifact(destination)
    (destination / MANIFEST_NAME).unlink()
    with pytest.raises(ValueError, match="unavailable"):
        load_artifact(destination)


def test_noncanonical_manifest_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    path = destination / MANIFEST_NAME
    path.write_bytes(b'{"schema_version":"0.1","schema_version":"0.1"}')
    with pytest.raises(ValueError):
        load_artifact(destination)


def test_capture_rejects_bad_prefix(model, fingerprint):
    for prefix in ([], [64], [1] * 257, [True], [1.0], "tokens"):
        with pytest.raises(ValueError):
            capture_artifact(model, prefix, fingerprint)


def test_write_rejects_bundle_mismatch(artifact, tmp_path):
    key, value = artifact.cache.layers[0]
    changed = Cache(((key, value + 1.0), artifact.cache.layers[1]), artifact.cache.length)
    with pytest.raises(ValueError):
        write_artifact(tmp_path / "state", Artifact(artifact.manifest, changed))
    assert not (tmp_path / "state").exists()


def test_symlinked_artifact_directory_is_rejected(artifact, tmp_path):
    destination = write_artifact(tmp_path / "state", artifact)
    link = tmp_path / "state-link"
    try:
        os.symlink(destination, link, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks are unavailable on this host")
    with pytest.raises(ValueError, match="real directory"):
        load_artifact(link)


def test_payload_replacement_after_hash_uses_verified_snapshot(artifact, tmp_path, monkeypatch):
    destination = write_artifact(tmp_path / "state", artifact)
    payload_path = destination / PAYLOAD_NAME
    original_payload = payload_path.read_bytes()
    tensors = cache_tensors(artifact.cache)
    tensors["0.value"] += 3.0
    replacement = serialize_safetensors(tensors)
    real_hash = artifacts._sha256
    swapped = []

    def hash_then_replace(data):
        result = real_hash(data)
        payload_path.write_bytes(replacement)
        swapped.append(True)
        return result

    monkeypatch.setattr(artifacts, "_sha256", hash_then_replace)
    loaded = load_artifact(destination)
    assert swapped == [True]
    assert payload_path.read_bytes() != original_payload
    for name, original in cache_tensors(artifact.cache).items():
        assert torch.equal(cache_tensors(loaded.cache)[name], original)
    # A subsequent read sees the replacement and rejects the stale manifest.
    with pytest.raises(ValueError, match="digest"):
        load_artifact(destination)


def test_bad_digest_never_reaches_tensor_parser(artifact, tmp_path, monkeypatch):
    destination = write_artifact(tmp_path / "state", artifact)
    payload = destination / PAYLOAD_NAME
    payload.write_bytes(payload.read_bytes() + b"tamper")

    def forbidden_parse(data):
        pytest.fail("Unverified bytes reached the tensor parser")

    monkeypatch.setattr(artifacts, "deserialize_safetensors", forbidden_parse)
    with pytest.raises(ValueError, match="digest"):
        load_artifact(destination)


def test_opened_file_identity_is_checked(tmp_path, monkeypatch):
    expected = tmp_path / "expected"
    replacement = tmp_path / "replacement"
    expected.write_bytes(b"good")
    replacement.write_bytes(b"evil")
    real_open = Path.open

    def swap_open(path, *args, **kwargs):
        return real_open(replacement if path == expected else path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", swap_open)
    with pytest.raises(ValueError, match="changed while opening"):
        artifacts._read_bounded(expected, 10)


def test_payload_growth_after_open_is_bounded(tmp_path, monkeypatch):
    payload = tmp_path / PAYLOAD_NAME
    payload.write_bytes(b"small")
    real_fstat = artifacts.os.fstat
    calls = []

    def grow_after_stat(descriptor):
        metadata = real_fstat(descriptor)
        payload.write_bytes(b"x" * 32)
        calls.append(True)
        return metadata

    monkeypatch.setattr(artifacts.os, "fstat", grow_after_stat)
    with pytest.raises(ValueError, match="size bound"):
        artifacts._read_bounded(payload, 16)
    assert calls == [True]
