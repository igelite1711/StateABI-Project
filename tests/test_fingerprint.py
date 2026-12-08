"""T05 acceptance cases for measured fields and pre-import identity gates."""
from pathlib import Path
import platform

import pytest
import torch

from stateabi import artifacts, fingerprint as identity
from stateabi.artifacts import (Artifact, PRODUCER_NAME, capture_artifact,
                                load_artifact, load_artifact_for_model, write_artifact)
from stateabi.canonical import digest
from stateabi.fingerprint import IdentityError, check_identity, fingerprint_producer
from stateabi.reference import TinyTransformer
from stateabi.schemas import EnvironmentFingerprint, StateManifest, canonical_model_bytes


D = "sha256:" + "b" * 64


@pytest.fixture
def model(identity_runtime_stub):
    return TinyTransformer()


def changed(model, **fields):
    data = model.model_dump(mode="json")
    data.update(fields)
    return type(model).create(**data)


def test_measured_identity_is_repeatable_and_binds_actual_weights(model):
    first = fingerprint_producer(model)
    assert fingerprint_producer(TinyTransformer()) == first
    assert first.weights_digest == identity.model_digest(model)
    assert first.model_revision == first.weights_digest
    with torch.no_grad():
        model.tokens.weight[0, 0] += 0.25
    other = fingerprint_producer(model)
    assert other.weights_digest != first.weights_digest
    assert other.fingerprint_id != first.fingerprint_id
    assert other.config_digest == first.config_digest
    assert fingerprint_producer(TinyTransformer(7)).weights_digest != first.weights_digest


def test_configuration_change_is_independent_of_weights(model):
    first = fingerprint_producer(model)
    model.blocks[0].norm.eps = 0.002
    second = fingerprint_producer(model)
    assert second.config_digest != first.config_digest
    assert second.weights_digest == first.weights_digest


def test_runtime_build_change_changes_identity(model, monkeypatch):
    first = fingerprint_producer(model)
    monkeypatch.setattr(identity, "_runtime_identity", lambda versions: D)
    other = fingerprint_producer(model)
    assert other.runtime_build_digest != first.runtime_build_digest
    assert other.fingerprint_id != first.fingerprint_id


def test_execution_settings_are_measured_and_restored(model):
    first = fingerprint_producer(model)
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(2 if threads == 1 else 1)
        other = fingerprint_producer(model)
        assert other.execution_digest != first.execution_digest
        assert other.weights_digest == first.weights_digest
    finally:
        torch.set_num_threads(threads)
    assert fingerprint_producer(model) == first


@pytest.mark.parametrize("mutation,code", [
    (lambda m: m.double(), "E_LAYOUT"),
    (lambda m: m.train(), "E_MODEL"),
    (lambda m: setattr(m.tokens, "num_embeddings", 63), "E_LAYOUT"),
    (lambda m: setattr(m.blocks[0].norm, "normalized_shape", (16,)), "E_LAYOUT"),
    (lambda m: setattr(m.blocks[0].qkv, "out_features", 95), "E_LAYOUT"),
    (lambda m: setattr(m.blocks[0].ff[2], "approximate", "unknown"), "E_MODEL"),
    (lambda m: setattr(m.blocks[0].norm, "eps", float("nan")), "E_MODEL"),
    (lambda m: m.output.register_forward_hook(lambda *args: None), "E_MODEL"),
])
def test_unsupported_model_rejected_before_runtime_measurement(model, mutation, code, monkeypatch):
    mutation(model)
    monkeypatch.setattr(identity, "_runtime_identity", lambda versions: pytest.fail("Runtime scan reached"))
    with pytest.raises(IdentityError) as error:
        fingerprint_producer(model)
    assert error.value.code == code


def test_nonfinite_weights_and_subclasses_rejected(model):
    with torch.no_grad():
        model.tokens.weight[0, 0] = float("inf")
    with pytest.raises(IdentityError, match="finite"):
        fingerprint_producer(model)
    class Unsupported(TinyTransformer):
        pass
    with pytest.raises(IdentityError, match="exact reference"):
        fingerprint_producer(Unsupported())


@pytest.mark.parametrize("edit", [
    lambda s: s.replace(f"# CPython {platform.python_version()}", "# CPython 0.0.0"),
    lambda s: s.replace("--require-hashes", "--no-deps"),
    lambda s: s.replace("torch==2.9.1+cpu", "torch==0.0.0+cpu"),
    lambda s: s + "bad-package @ https://example.invalid/file.whl\n",
    lambda s: s + next(line for line in s.splitlines() if line.startswith("numpy==")) + "\n",
])
def test_invalid_or_mismatched_lock_fails_closed(model, tmp_path, edit):
    path = tmp_path / "lock.txt"
    path.write_text(edit(identity.DEFAULT_LOCK.read_text()), encoding="utf-8")
    with pytest.raises(IdentityError) as error:
        fingerprint_producer(model, dependency_lock=path)
    assert error.value.code == "E_DEP_UNKNOWN"
    assert error.value.verdict == "inconclusive"


def test_missing_lock_fails_closed(model, tmp_path):
    with pytest.raises(IdentityError, match="lock"):
        fingerprint_producer(model, dependency_lock=tmp_path / "absent")


def test_file_digest_measures_bytes_not_only_metadata(tmp_path):
    path = tmp_path / "runtime.dll"
    path.write_bytes(b"build-a")
    before = identity._file_digest(path)
    path.write_bytes(b"build-b")
    assert identity._file_digest(path) != before
    path.unlink()
    with pytest.raises(IdentityError):
        identity._file_digest(path)


def test_runtime_measurement_hashes_installed_code(tmp_path, monkeypatch):
    path = tmp_path / "runtime.py"
    path.write_bytes(b"build-a")
    class Distribution:
        def read_text(self, name):
            assert name == "RECORD"
            return "runtime.py,,\n"
        def locate_file(self, entry):
            return tmp_path / entry
    monkeypatch.setattr(identity.metadata, "distribution", lambda name: Distribution())
    monkeypatch.setattr(identity.sys, "prefix", str(tmp_path))
    monkeypatch.setattr(identity, "_native_images", lambda file_digest=None: {"synthetic-native.dll": D})
    first = identity._runtime_identity({"synthetic-runtime": "1"})
    path.write_bytes(b"build-b")
    assert identity._runtime_identity({"synthetic-runtime": "1"}) != first


def test_capture_derives_and_persists_producer(model, tmp_path):
    item = capture_artifact(model, [1, 2, 3])
    assert item.producer == fingerprint_producer(model)
    path = write_artifact(tmp_path / "artifact", item)
    assert (path / PRODUCER_NAME).read_bytes() == canonical_model_bytes(item.producer)
    restored = load_artifact_for_model(path, model, [1, 2, 3])
    assert restored.producer == item.producer
    for (ka, va), (kb, vb) in zip(restored.cache.layers, item.cache.layers):
        assert torch.equal(ka, kb) and torch.equal(va, vb)


def test_capture_rejects_fabricated_fingerprint_before_prefill(model, monkeypatch):
    false_identity = changed(fingerprint_producer(model), weights_digest=D)
    monkeypatch.setattr(TinyTransformer, "full", lambda *args: pytest.fail("Prefill reached"))
    with pytest.raises(IdentityError, match="does not match"):
        capture_artifact(model, [1, 2], false_identity)


def test_capture_rejects_identity_change_during_prefill(model, monkeypatch):
    original = TinyTransformer.full
    def mutate(self, ids):
        result = original(self, ids)
        with torch.no_grad():
            self.tokens.weight[0, 0] += 0.1
        return result
    monkeypatch.setattr(TinyTransformer, "full", mutate)
    with pytest.raises(IdentityError, match="changed during capture"):
        capture_artifact(model, [1, 2])


@pytest.mark.parametrize("field", ["weights_digest", "config_digest", "tokenizer_digest"])
def test_hard_model_identity_mismatches_rejected(model, field):
    item = capture_artifact(model, [1, 2])
    candidate = changed(item.producer, **{field: D})
    with pytest.raises(IdentityError) as error:
        check_identity(item.manifest, item.producer, candidate, [1, 2])
    assert error.value.code == "E_MODEL"


@pytest.mark.parametrize("field", ["runtime_build_digest", "runtime_version", "adapter_digest",
                                   "dependency_lock_digest", "device_identity", "execution_digest"])
def test_execution_identity_change_needs_requalification(model, field):
    item = capture_artifact(model, [1, 2])
    candidate = changed(item.producer, **{field: D})
    with pytest.raises(IdentityError) as error:
        check_identity(item.manifest, item.producer, candidate, [1, 2])
    assert error.value.code == "E_DEP_UNKNOWN"
    assert error.value.verdict == "inconclusive"


@pytest.mark.parametrize("field", ["prefix_digest", "positions_digest", "mask_digest"])
def test_transition_identity_change_rejected(model, field):
    item = capture_artifact(model, [1, 2])
    manifest = changed(item.manifest, **{field: D})
    with pytest.raises(IdentityError) as error:
        check_identity(manifest, item.producer, item.producer, [1, 2])
    assert error.value.code == "E_PREFIX"


@pytest.mark.parametrize("candidate_kind", ["weights", "config", "prefix"])
def test_checked_load_rejects_before_tensor_import(model, tmp_path, monkeypatch, candidate_kind):
    item = capture_artifact(model, [1, 2])
    path = write_artifact(tmp_path / "artifact", item)
    prefix = [1, 2]
    if candidate_kind == "weights":
        with torch.no_grad():
            model.tokens.weight[0, 0] += 0.5
    elif candidate_kind == "config":
        model.output[0].eps = 0.002
    else:
        prefix = [2, 1]
    monkeypatch.setattr(artifacts, "_load_cache", lambda *args: pytest.fail("Tensor import reached"))
    with pytest.raises(IdentityError):
        load_artifact_for_model(path, model, prefix)


def test_legacy_artifact_is_inspectable_but_not_identity_checked(model, tmp_path, monkeypatch):
    item = capture_artifact(model, [1, 2])
    path = write_artifact(tmp_path / "legacy", Artifact(item.manifest, item.cache))
    assert load_artifact(path).producer is None
    monkeypatch.setattr(artifacts, "_load_cache", lambda *args: pytest.fail("Tensor import reached"))
    with pytest.raises(IdentityError) as error:
        load_artifact_for_model(path, model, [1, 2])
    assert error.value.code == "E_DEP_UNKNOWN"


def test_sidecar_tamper_rejected(model, tmp_path):
    item = capture_artifact(model, [1, 2])
    path = write_artifact(tmp_path / "artifact", item)
    (path / PRODUCER_NAME).write_bytes(canonical_model_bytes(changed(item.producer, tokenizer_digest=D)))
    with pytest.raises(IdentityError, match="bind"):
        load_artifact(path)


def test_cpu_autocast_is_rejected(model):
    with torch.autocast("cpu", dtype=torch.bfloat16):
        with pytest.raises(IdentityError) as error:
            fingerprint_producer(model)
    assert error.value.code == "E_LAYOUT"


def test_missing_native_observation_cannot_become_placeholder(model, monkeypatch):
    def unavailable(versions):
        raise OSError("synthetic unavailable native file")
    monkeypatch.setattr(identity, "_runtime_identity", unavailable)
    with pytest.raises(IdentityError) as error:
        fingerprint_producer(model)
    assert error.value.code == "E_DEP_UNKNOWN"


def test_mutation_during_measurement_is_inconclusive(model, monkeypatch):
    def change_model(versions):
        with torch.no_grad():
            model.tokens.weight[0, 0] += 0.25
        return D
    monkeypatch.setattr(identity, "_runtime_identity", change_model)
    with pytest.raises(IdentityError, match="changed during identity measurement"):
        fingerprint_producer(model)


def test_identity_binding_cannot_be_resealed_in_manifest_alone(model):
    item = capture_artifact(model, [1, 2])
    manifest = changed(item.manifest, weights_digest=D)
    with pytest.raises(IdentityError) as error:
        check_identity(manifest, item.producer, item.producer, [1, 2])
    assert error.value.code == "E_INTEGRITY"


def test_unvalidated_identity_objects_are_rejected(model):
    item = capture_artifact(model, [1, 2])
    candidate = item.producer.model_copy(update={"dtype": "float16"})
    with pytest.raises(IdentityError) as error:
        check_identity(item.manifest, item.producer, candidate, [1, 2])
    assert error.value.code == "E_SCHEMA"
