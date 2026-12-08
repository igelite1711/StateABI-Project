"""Bounded local state artifacts using a canonical manifest and safetensors payload.

The manifest and tensor payload are separate files inside one immutable directory.
Writers stage both files in a sibling temporary directory, flush them, and rename
the directory into place. Readers enforce path, size, schema, digest, geometry and
finite-value checks before importing tensors. safetensors is used instead of pickle
or executable model code. This is local artifact validation, not authentication or
production qualification.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import shutil
import stat
import tempfile

import torch
from safetensors.torch import load as deserialize_safetensors
from safetensors.torch import save as serialize_safetensors

from .canonical import digest
from .reference import Cache, TinyTransformer
from .schemas import (
    EnvironmentFingerprint,
    MAX_HEAD_DIM,
    MAX_KV_HEADS,
    MAX_LAYERS,
    MAX_PAYLOAD_BYTES,
    MAX_PREFIX_TOKENS,
    StateManifest,
    TensorDescriptor,
    canonical_model_bytes,
    load_canonical_model,
)


MANIFEST_NAME = "manifest.json"
PAYLOAD_NAME = "state.safetensors"
PRODUCER_NAME = "producer.json"
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_SAFETENSORS_OVERHEAD = 1024 * 1024
VOCAB_SIZE = 64


class ArtifactError(ValueError):
    """Typed artifact failures for numerical-harness diagnostics."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, eq=False)
class Artifact:
    manifest: StateManifest
    cache: Cache
    producer: EnvironmentFingerprint | None = None


def _sha256(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def _prefix_list(prefix, vocabulary=VOCAB_SIZE) -> list[int]:
    if not isinstance(prefix, (tuple, list)):
        raise ValueError("Prefix must be a tuple or list of token IDs")
    if not 1 <= len(prefix) <= MAX_PREFIX_TOKENS:
        raise ValueError("Prefix is outside the artifact bounds")
    if any(type(token) is not int or not 0 <= token < vocabulary for token in prefix):
        raise ValueError("Invalid token ID in prefix")
    return list(prefix)


def _cache_tensors(cache: Cache) -> tuple[tuple[str, torch.Tensor], ...]:
    if not isinstance(cache, Cache):
        raise ValueError("Invalid cache object")
    if type(cache.length) is not int or not 1 <= cache.length <= MAX_PREFIX_TOKENS:
        raise ValueError("Cache length is outside the artifact bounds")
    if type(cache.layers) is not tuple or not 1 <= len(cache.layers) <= MAX_LAYERS:
        raise ValueError("Invalid cache layer count")
    tensors = []
    geometry = None
    for layer, pair in enumerate(cache.layers):
        if type(pair) is not tuple or len(pair) != 2:
            raise ValueError("Invalid cache layer pair")
        for kind, tensor in zip(("key", "value"), pair):
            if not isinstance(tensor, torch.Tensor):
                raise ValueError("Cache entries must be tensors")
            if tensor.dtype != torch.float32 or tensor.device.type != "cpu":
                raise ValueError("Cache tensors must be CPU FP32")
            if tensor.layout != torch.strided or tensor.ndim != 4:
                raise ValueError("Cache tensors must be strided four-dimensional tensors")
            if tensor.shape[0] != 1 or tensor.shape[2] != cache.length:
                raise ValueError("Cache tensor batch or sequence geometry is invalid")
            if not 1 <= tensor.shape[1] <= MAX_KV_HEADS:
                raise ValueError("Cache tensor head count is outside the bounds")
            if not 1 <= tensor.shape[3] <= MAX_HEAD_DIM:
                raise ValueError("Cache tensor head dimension is outside the bounds")
            if geometry is None:
                geometry = (tensor.shape[1], tensor.shape[3])
            elif geometry != (tensor.shape[1], tensor.shape[3]):
                raise ValueError("Cache tensor geometry is inconsistent")
            if not bool(torch.isfinite(tensor).all()):
                raise ValueError("Cache tensors must be finite")
            tensors.append((f"{layer}.{kind}", tensor.detach().contiguous()))
    total = sum(tensor.numel() * tensor.element_size() for _, tensor in tensors)
    if total <= 0 or total > MAX_PAYLOAD_BYTES:
        raise ValueError("Cache tensor payload is outside the bounds")
    return tuple(tensors)


def _serialize_cache(cache: Cache) -> tuple[bytes, tuple[TensorDescriptor, ...], int]:
    tensors = _cache_tensors(cache)
    descriptors = tuple(
        TensorDescriptor(
            name=name, shape=tuple(tensor.shape), dtype="float32",
            nbytes=tensor.numel() * tensor.element_size(),
        )
        for name, tensor in tensors
    )
    try:
        payload = serialize_safetensors(dict(tensors))
    except (RuntimeError, ValueError) as error:
        raise ValueError(f"Unable to serialize cache payload: {error}") from error
    total = sum(descriptor.nbytes for descriptor in descriptors)
    return payload, descriptors, total


def _causal_mask_digest(length: int) -> str:
    return digest({"kind": "causal", "prefix_length": length})


def _check_transition_digests(manifest: StateManifest) -> None:
    if manifest.positions_digest != digest(list(range(manifest.prefix_length))):
        raise ValueError("Manifest positions digest does not match its prefix length")
    if manifest.mask_digest != _causal_mask_digest(manifest.prefix_length):
        raise ValueError("Manifest mask digest does not match its causal mask")


def _build_manifest(
    cache: Cache, prefix, fingerprint: EnvironmentFingerprint,
) -> tuple[StateManifest, bytes]:
    if not isinstance(fingerprint, EnvironmentFingerprint):
        raise ValueError("Expected a validated environment fingerprint")
    from .contracts import for_identity
    prefix_ids = _prefix_list(prefix, for_identity(fingerprint.model_id).vocabulary)
    if len(prefix_ids) != cache.length:
        raise ValueError("Prefix length does not match cache length")
    payload, descriptors, total = _serialize_cache(cache)
    kv_heads, head_dim = descriptors[0].shape[1], descriptors[0].shape[3]
    manifest = StateManifest.create(
        schema_version="0.1",
        state_type="transformer.kv_cache",
        producer_fingerprint_id=fingerprint.fingerprint_id,
        weights_digest=fingerprint.weights_digest,
        config_digest=fingerprint.config_digest,
        tokenizer_digest=fingerprint.tokenizer_digest,
        prefix_digest=digest(prefix_ids),
        prefix_length=cache.length,
        positions_digest=digest(list(range(cache.length))),
        mask_digest=_causal_mask_digest(cache.length),
        layer_count=len(cache.layers),
        kv_heads=kv_heads,
        head_dim=head_dim,
        layout="B,H,T,D",
        dtype="float32",
        tensor_descriptors=descriptors,
        payload_digest=_sha256(payload),
        payload_bytes=total,
    )
    return manifest, payload


def capture_artifact(
    model: TinyTransformer, prefix, fingerprint: EnvironmentFingerprint | None = None,
    *, dependency_lock: str | Path | None = None,
) -> Artifact:
    """Capture state bound to measured identity, rejecting stale caller claims."""
    from .fingerprint import IdentityError, fingerprint_producer
    from .contracts import for_model
    _prefix_list(prefix, for_model(model).vocabulary)
    measured = fingerprint_producer(model, dependency_lock=dependency_lock)
    if fingerprint is not None and fingerprint != measured:
        raise IdentityError("E_MODEL", "Supplied producer fingerprint does not match the measured producer")
    _, cache = model.full(prefix)
    after = fingerprint_producer(model, dependency_lock=dependency_lock)
    if after != measured:
        raise IdentityError("E_DEP_UNKNOWN", "Producer identity changed during capture")
    manifest, _ = _build_manifest(cache, prefix, measured)
    return Artifact(manifest, cache, measured)


def _validate_bundle(artifact: Artifact) -> bytes:
    if not isinstance(artifact, Artifact):
        raise ValueError("Expected an Artifact")
    if not isinstance(artifact.manifest, StateManifest):
        raise ValueError("Expected a validated state manifest")
    if artifact.producer is not None:
        _check_producer_binding(artifact.manifest, artifact.producer)
    _check_transition_digests(artifact.manifest)
    payload, descriptors, total = _serialize_cache(artifact.cache)
    manifest = artifact.manifest
    if manifest.tensor_descriptors != descriptors:
        raise ValueError("Manifest descriptors do not match cache tensors")
    if manifest.prefix_length != artifact.cache.length:
        raise ValueError("Manifest prefix length does not match cache length")
    if manifest.layer_count != len(artifact.cache.layers):
        raise ValueError("Manifest layer count does not match cache layers")
    if manifest.kv_heads != descriptors[0].shape[1]:
        raise ValueError("Manifest head count does not match cache tensors")
    if manifest.head_dim != descriptors[0].shape[3]:
        raise ValueError("Manifest head dimension does not match cache tensors")
    if manifest.payload_bytes != total:
        raise ValueError("Manifest payload length does not match tensor bytes")
    if manifest.payload_digest != _sha256(payload):
        raise ValueError("Manifest payload digest does not match serialized tensors")
    return payload


def _write_bytes(path: Path, content: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def _fsync_directory(path: Path) -> None:
    try:
        descriptor = os.open(str(path), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def write_artifact(directory: str | Path, artifact: Artifact) -> Path:
    """Atomically write a new immutable artifact directory; never overwrite."""
    destination = Path(directory)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Artifact destination already exists: {destination}")
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True)
    payload = _validate_bundle(artifact)
    staging = Path(tempfile.mkdtemp(
        prefix=f".{destination.name or 'artifact'}.tmp-", dir=parent,
    ))
    try:
        _write_bytes(staging / MANIFEST_NAME, canonical_model_bytes(artifact.manifest))
        _write_bytes(staging / PAYLOAD_NAME, payload)
        if artifact.producer is not None:
            _write_bytes(staging / PRODUCER_NAME, canonical_model_bytes(artifact.producer))
        _fsync_directory(staging)
        os.replace(staging, destination)
        _fsync_directory(parent)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return destination


def _require_regular_file(path: Path) -> os.stat_result:
    try:
        metadata = path.lstat()
    except OSError as error:
        raise ValueError(f"Artifact file is unavailable: {path.name}") from error
    if not stat.S_ISREG(metadata.st_mode) or path.is_symlink():
        raise ValueError(f"Artifact path is not a regular file: {path.name}")
    return metadata


def _read_bounded(path: Path, limit: int) -> bytes:
    expected = _require_regular_file(path)
    try:
        with path.open("rb") as stream:
            opened = os.fstat(stream.fileno())
            if (not stat.S_ISREG(opened.st_mode)
                    or (opened.st_dev, opened.st_ino) != (expected.st_dev, expected.st_ino)):
                raise ValueError(f"Artifact file changed while opening: {path.name}")
            if opened.st_size > limit:
                raise ArtifactError("E_LIMIT", f"Artifact file exceeds size bound of {limit} bytes: {path.name}")
            raw = stream.read(limit + 1)
    except OSError as error:
        raise ValueError(f"Unable to read artifact file: {path.name}") from error
    if len(raw) > limit:
        raise ArtifactError("E_LIMIT", f"Artifact file exceeds size bound of {limit} bytes: {path.name}")
    return raw


def read_manifest(directory: str | Path) -> StateManifest:
    """Read and validate only the bounded manifest from an artifact directory."""
    root = Path(directory)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Artifact path must be a real directory")
    manifest_path = root / MANIFEST_NAME
    _require_regular_file(manifest_path)
    raw = _read_bounded(manifest_path, MAX_MANIFEST_BYTES)
    try:
        return load_canonical_model(StateManifest, raw)
    except ValueError as error:
        raise ValueError(f"Invalid artifact manifest: {error}") from error


def _load_cache(manifest: StateManifest, payload_path: Path) -> Cache:
    _check_transition_digests(manifest)
    descriptors = manifest.tensor_descriptors
    expected_names = [descriptor.name for descriptor in descriptors]
    expected_total = sum(descriptor.nbytes for descriptor in descriptors)
    if manifest.payload_bytes != expected_total:
        raise ValueError("Manifest payload length does not match its descriptors")
    # Hash and parse one bounded, immutable byte snapshot. Never reopen the
    # payload after verifying its digest: the path could now contain other bytes.
    payload = _read_bounded(payload_path, MAX_PAYLOAD_BYTES + MAX_SAFETENSORS_OVERHEAD)
    if len(payload) < manifest.payload_bytes:
        raise ArtifactError("E_INTEGRITY", "Artifact payload file is smaller than its descriptors")
    if _sha256(payload) != manifest.payload_digest:
        raise ArtifactError("E_INTEGRITY", "Artifact payload digest mismatch")
    expected_shape = (
        1, manifest.kv_heads, manifest.prefix_length, manifest.head_dim,
    )
    loaded = {}
    try:
        tensors = deserialize_safetensors(payload)
        if set(tensors) != set(expected_names):
            raise ArtifactError("E_LAYOUT", "Artifact payload keys do not match the manifest")
        for descriptor in descriptors:
            tensor = tensors[descriptor.name]
            if (tensor.dtype != torch.float32 or tensor.device.type != "cpu"
                    or tensor.layout != torch.strided
                    or tuple(tensor.shape) != descriptor.shape
                    or tuple(tensor.shape) != expected_shape):
                raise ArtifactError("E_LAYOUT", "Artifact tensor geometry or dtype mismatch")
            if not tensor.is_contiguous():
                raise ArtifactError("E_LAYOUT", "Artifact tensor is not contiguous")
            if not bool(torch.isfinite(tensor).all()):
                raise ArtifactError("E_NUMERIC", "Artifact tensor contains nonfinite values")
            loaded[descriptor.name] = tensor.detach().clone()
    except ValueError:
        raise
    except Exception as error:
        raise ValueError(f"Unable to parse artifact payload: {error}") from error
    if sum(tensor.numel() * tensor.element_size() for tensor in loaded.values()) != manifest.payload_bytes:
        raise ValueError("Artifact tensor bytes do not match the manifest")
    layers = tuple(
        (loaded[f"{layer}.key"], loaded[f"{layer}.value"])
        for layer in range(manifest.layer_count)
    )
    return Cache(layers, manifest.prefix_length)


def load_artifact(directory: str | Path) -> Artifact:
    """Validate and import an artifact without executing payload code."""
    root = Path(directory)
    manifest = read_manifest(root)
    producer = _read_producer(root, manifest)
    payload_path = root / PAYLOAD_NAME
    _require_regular_file(payload_path)
    cache = _load_cache(manifest, payload_path)
    return Artifact(manifest, cache, producer)


def _check_producer_binding(manifest: StateManifest, producer: EnvironmentFingerprint) -> None:
    from .fingerprint import IdentityError
    try:
        producer = EnvironmentFingerprint.model_validate(producer.model_dump(mode="json"))
    except (AttributeError, ValueError) as error:
        raise IdentityError("E_SCHEMA", "Invalid producer fingerprint") from error
    if manifest.producer_fingerprint_id != producer.fingerprint_id or any(
        getattr(manifest, field) != getattr(producer, field)
        for field in ("weights_digest", "config_digest", "tokenizer_digest")
    ):
        raise IdentityError("E_INTEGRITY", "Manifest does not bind this producer fingerprint")


def _read_producer(root: Path, manifest: StateManifest) -> EnvironmentFingerprint | None:
    path = root / PRODUCER_NAME
    if not path.exists() and not path.is_symlink():
        return None  # Legacy T04 artifacts remain structurally inspectable.
    producer = load_canonical_model(EnvironmentFingerprint, _read_bounded(path, MAX_MANIFEST_BYTES))
    _check_producer_binding(manifest, producer)
    return producer


def load_artifact_for_model(directory: str | Path, model: TinyTransformer, prefix,
                            *, dependency_lock: str | Path | None = None) -> Artifact:
    """Check producer/candidate identity BEFORE importing tensors; not qualification."""
    from .fingerprint import IdentityError, check_identity, fingerprint_producer
    root = Path(directory)
    manifest = read_manifest(root)
    producer = _read_producer(root, manifest)
    if producer is None:
        raise IdentityError("E_DEP_UNKNOWN", "Artifact has no measured producer identity; recapture required")
    candidate = fingerprint_producer(model, dependency_lock=dependency_lock)
    check_identity(manifest, producer, candidate, prefix)
    cache = _load_cache(manifest, root / PAYLOAD_NAME)
    return Artifact(manifest, cache, producer)
