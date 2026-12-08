"""Strict versioned metadata models for StateABI Verify 0.1.

These models describe proposed SA-002 data contracts. They do not implement
artifact capture, evidence aggregation or qualification logic. Hashes establish
equality, not authenticity. Canonical JSON uses the restricted encoding in
``stateabi.canonical``; optional null fields are omitted from hash inputs.

Decimal policy and metric values are canonical strings, not floats:
``0`` or a nonzero integer followed by an optional fractional part without
trailing zeros or exponent. Schema version ``0.1`` is fixed; unknown fields and
unsupported versions are rejected.
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
import json
from pathlib import Path
from types import MappingProxyType
from typing import Annotated, Any, ClassVar, Literal, TypeVar

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    field_serializer,
    field_validator,
    model_validator,
)

from .canonical import canonical_bytes, digest, strict_loads


SCHEMA_VERSION = "0.1"
MAX_PREFIX_TOKENS = 256
MAX_CONTINUATION_TOKENS = 16
MAX_LAYERS = 64
MAX_KV_HEADS = 64
MAX_HEAD_DIM = 256
MAX_PAYLOAD_BYTES = 256 * 1024 * 1024

DIGEST_PATTERN = r"^sha256:[0-9a-f]{64}$"
IDENTIFIER_PATTERN = r"^[^\x00-\x1f\x7f]+$"
DECIMAL_PATTERN = r"^(0|[1-9][0-9]*)(\.[0-9]*[1-9])?$"
UTC_PATTERN = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"

Identifier = Annotated[
    str, StringConstraints(min_length=1, max_length=256, pattern=IDENTIFIER_PATTERN)
]
Digest = Annotated[str, StringConstraints(pattern=DIGEST_PATTERN)]
CanonicalDecimal = Annotated[str, StringConstraints(pattern=DECIMAL_PATTERN)]
UtcTimestamp = Annotated[str, StringConstraints(pattern=UTC_PATTERN)]

ReasonCode = Literal[
    "E_SCHEMA",
    "E_MODEL",
    "E_PREFIX",
    "E_LAYOUT",
    "E_INTEGRITY",
    "E_LIMIT",
    "E_CLEAN_UNSTABLE",
    "E_IMPORT_UNPROVEN",
    "E_NUMERIC",
    "E_EVIDENCE",
    "E_DEP_UNKNOWN",
    "E_IO",
]

_PLACEHOLDER_DIGEST = "sha256:" + "0" * 64
_RECOMPUTE = object()
_T = TypeVar("_T")


def _as_tuple(value: Any) -> Any:
    return tuple(value) if isinstance(value, list) else value


def _immutable(items: Any, *, minimum: int | None = None, maximum: int | None = None):
    metadata = [BeforeValidator(_as_tuple)]
    if minimum is not None or maximum is not None:
        metadata.append(Field(min_length=minimum, max_length=maximum))
    return Annotated[tuple[items, ...], *metadata]


class StrictModel(BaseModel):
    """Forbid unknown fields, coercion, mutation and non-finite values."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)


class _IdentifiedModel(StrictModel):
    _id_field: ClassVar[str] = ""

    @classmethod
    def create(cls, **data: Any):
        """Validate content, compute the model's digest ID and seal the result."""
        if not cls._id_field:
            return cls.model_validate(data)
        data[cls._id_field] = _PLACEHOLDER_DIGEST
        return cls.model_validate(data, context={"recompute": _RECOMPUTE})

    def computed_id(self) -> str:
        if not self._id_field:
            raise ValueError("Model has no digest ID field")
        values = self.model_dump(mode="json", exclude_none=True)
        values.pop(self._id_field)
        return digest(values)

    @model_validator(mode="after")
    def _check_digest_id(self, info: ValidationInfo):
        if not self._id_field:
            return self
        computed = self.computed_id()
        context = info.context or {}
        if context.get("recompute") is _RECOMPUTE:
            object.__setattr__(self, self._id_field, computed)
        elif getattr(self, self._id_field) != computed:
            raise ValueError(f"{self._id_field} does not match canonical content")
        return self


def _positive_decimal(value: str) -> str:
    if value == "0":
        raise ValueError("Policy thresholds must be positive")
    return value


def _nonnegative_decimal(value: str) -> str:
    return value


def _utc_timestamp(value: str) -> str:
    datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    return value


class TensorDescriptor(StrictModel):
    name: Identifier
    shape: Annotated[
        tuple[int, int, int, int], BeforeValidator(_as_tuple)
    ]
    dtype: Literal["float32"]
    nbytes: int = Field(ge=1, le=MAX_PAYLOAD_BYTES)

    @field_validator("shape")
    @classmethod
    def _positive_shape(cls, value: tuple[int, int, int, int]):
        if any(type(dimension) is not int or dimension <= 0 for dimension in value):
            raise ValueError("Tensor shape dimensions must be positive integers")
        return value

    @model_validator(mode="after")
    def _check_nbytes(self):
        expected = 4
        for dimension in self.shape:
            expected *= dimension
        if self.nbytes != expected:
            raise ValueError("Tensor nbytes must equal 4 * product(shape)")
        return self


class EnvironmentFingerprint(_IdentifiedModel):
    _id_field: ClassVar[str] = "fingerprint_id"

    schema_version: Literal["0.1"]
    model_id: Identifier
    model_revision: Identifier
    weights_digest: Digest
    config_digest: Digest
    tokenizer_digest: Digest
    runtime_name: Identifier
    runtime_version: Identifier
    runtime_build_digest: Digest
    adapter_id: Identifier
    adapter_digest: Digest
    dependency_lock_digest: Digest
    device_type: Literal["cpu"]
    device_identity: Identifier
    dtype: Literal["float32"]
    execution_digest: Digest
    fingerprint_id: Digest


class StateManifest(_IdentifiedModel):
    _id_field: ClassVar[str] = "manifest_id"

    schema_version: Literal["0.1"]
    state_type: Literal["transformer.kv_cache"]
    producer_fingerprint_id: Digest
    weights_digest: Digest
    config_digest: Digest
    tokenizer_digest: Digest
    prefix_digest: Digest
    prefix_length: int = Field(ge=1, le=MAX_PREFIX_TOKENS)
    positions_digest: Digest
    mask_digest: Digest
    layer_count: int = Field(ge=1, le=MAX_LAYERS)
    kv_heads: int = Field(ge=1, le=MAX_KV_HEADS)
    head_dim: int = Field(ge=1, le=MAX_HEAD_DIM)
    layout: Literal["B,H,T,D"]
    dtype: Literal["float32"]
    tensor_descriptors: _immutable(
        TensorDescriptor, minimum=1, maximum=2 * MAX_LAYERS
    )
    payload_digest: Digest
    payload_bytes: int = Field(ge=1, le=MAX_PAYLOAD_BYTES)
    manifest_id: Digest

    @field_validator("tensor_descriptors")
    @classmethod
    def _check_descriptors(cls, value):
        names = [descriptor.name for descriptor in value]
        if len(set(names)) != len(names):
            raise ValueError("Tensor descriptor names must be unique")
        return value

    @model_validator(mode="after")
    def _check_geometry(self):
        expected_names = [
            f"{layer}.{kind}"
            for layer in range(self.layer_count)
            for kind in ("key", "value")
        ]
        names = [descriptor.name for descriptor in self.tensor_descriptors]
        if names != expected_names:
            raise ValueError(
                "Tensor descriptors must be ordered as '<layer>.key', '<layer>.value'"
            )
        expected_shape = (1, self.kv_heads, self.prefix_length, self.head_dim)
        if any(descriptor.shape != expected_shape for descriptor in self.tensor_descriptors):
            raise ValueError("Tensor descriptor shape does not match manifest geometry")
        total = sum(descriptor.nbytes for descriptor in self.tensor_descriptors)
        if total > MAX_PAYLOAD_BYTES:
            raise ValueError("Tensor payload exceeds the 256 MiB initial limit")
        if self.payload_bytes < total:
            raise ValueError("payload_bytes is smaller than the declared tensor data")
        return self


class PolicyLimits(StrictModel):
    max_prefix_tokens: int = Field(ge=1, le=MAX_PREFIX_TOKENS)
    max_continuation_tokens: int = Field(ge=1, le=MAX_CONTINUATION_TOKENS)
    max_layers: int = Field(ge=1, le=MAX_LAYERS)
    max_kv_heads: int = Field(ge=1, le=MAX_KV_HEADS)
    max_head_dim: int = Field(ge=1, le=MAX_HEAD_DIM)
    max_payload_bytes: int = Field(ge=1, le=MAX_PAYLOAD_BYTES)


class Policy(_IdentifiedModel):
    _id_field: ClassVar[str] = "policy_id"

    schema_version: Literal["0.1"]
    suite_digest: Digest
    mandatory_test_ids: _immutable(Identifier, minimum=1, maximum=256)
    centered_max_error: CanonicalDecimal
    max_kl: CanonicalDecimal
    top1_rule: Literal["require_equal"]
    clean_repeat_count: int = Field(ge=2, le=10)
    supported_transformations: _immutable(Identifier, maximum=64)
    limits: PolicyLimits
    policy_id: Digest

    @field_validator("centered_max_error", "max_kl")
    @classmethod
    def _positive_threshold(cls, value: str) -> str:
        return _positive_decimal(value)

    @field_validator("mandatory_test_ids", "supported_transformations")
    @classmethod
    def _unique_values(cls, value: tuple[str, ...]):
        if len(set(value)) != len(value):
            raise ValueError("Policy identifiers must be unique")
        return value


class EvidenceMetrics(StrictModel):
    max_raw_error: CanonicalDecimal
    max_centered_error: CanonicalDecimal
    kl: CanonicalDecimal
    top1_equal: bool

    @field_validator("max_raw_error", "max_centered_error", "kl")
    @classmethod
    def _nonnegative_metrics(cls, value: str) -> str:
        return _nonnegative_decimal(value)


class Timing(StrictModel):
    wall_time_ns: int = Field(ge=0)
    cpu_time_ns: int = Field(ge=0)
    peak_memory_bytes: int = Field(ge=0)


class ExecutionProvenance(StrictModel):
    run_id: Identifier
    executed_at_utc: UtcTimestamp
    host_id: Identifier
    harness_name: Identifier
    harness_version: Identifier

    @field_validator("executed_at_utc")
    @classmethod
    def _real_utc_timestamp(cls, value: str) -> str:
        return _utc_timestamp(value)


class Evidence(_IdentifiedModel):
    _id_field: ClassVar[str] = "observation_id"

    schema_version: Literal["0.1"]
    test_id: Identifier
    harness_digest: Digest
    source_fingerprint_id: Digest
    destination_fingerprint_id: Digest
    workload_digest: Digest
    input_digest: Digest
    policy_id: Digest
    transform_id: Identifier
    dependency_map: Mapping[
        Identifier,
        Annotated[
            tuple[Identifier, ...],
            BeforeValidator(_as_tuple),
            Field(min_length=1, max_length=64),
        ],
    ] = Field(max_length=256)
    status: Literal["qualified", "rejected", "inconclusive"]
    metrics: EvidenceMetrics | None = None
    error_code: ReasonCode | None = None
    timing: Timing
    provenance: ExecutionProvenance
    reason_codes: _immutable(ReasonCode, maximum=32)
    origin: Literal["fresh", "inherited"]
    origin_observation_id: Digest | None = None
    origin_run_id: Identifier | None = None
    observation_id: Digest

    @field_validator("dependency_map")
    @classmethod
    def _check_dependency_values(cls, value):
        for values in value.values():
            if len(set(values)) != len(values):
                raise ValueError("Dependency values must be unique")
        # Own a defensive copy: frozen models alone do not freeze nested dicts.
        return MappingProxyType(dict(value))

    @field_serializer("dependency_map")
    def _serialize_dependency_map(self, value: Mapping[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
        # Preserve the version-0.1 JSON object contract and existing digest IDs.
        return dict(value)

    @model_validator(mode="after")
    def _check_evidence_state(self):
        if self.status == "qualified":
            if self.metrics is None:
                raise ValueError("Qualified evidence requires metrics")
            if self.error_code is not None or self.reason_codes:
                raise ValueError("Qualified evidence cannot carry errors or reasons")
        elif self.metrics is None and self.error_code is None:
            raise ValueError("Non-qualified evidence needs metrics or an error code")
        if self.origin == "fresh":
            if self.origin_observation_id is not None or self.origin_run_id is not None:
                raise ValueError("Fresh evidence cannot carry origin identifiers")
        elif self.origin_observation_id is None or self.origin_run_id is None:
            raise ValueError("Inherited evidence requires origin identifiers")
        return self


class QualificationScope(StrictModel):
    source_fingerprint_id: Digest
    destination_fingerprint_id: Digest
    policy_id: Digest
    transform_id: Identifier
    workload_digest: Digest
    harness_digest: Digest


class AggregateReport(_IdentifiedModel):
    _id_field: ClassVar[str] = "report_id"

    schema_version: Literal["0.1"]
    scope: QualificationScope
    fresh_observation_ids: _immutable(Digest, maximum=1024)
    inherited_observation_ids: _immutable(Digest, maximum=1024)
    required_test_ids: _immutable(Identifier, minimum=1, maximum=256)
    completed_test_ids: _immutable(Identifier, maximum=256)
    verdict: Literal["qualified", "rejected", "inconclusive"]
    reason_codes: _immutable(ReasonCode, maximum=32)
    limitations: _immutable(Identifier, maximum=64)
    created_at_utc: UtcTimestamp
    report_id: Digest

    @field_validator("created_at_utc")
    @classmethod
    def _real_utc_timestamp(cls, value: str) -> str:
        return _utc_timestamp(value)

    @model_validator(mode="after")
    def _check_report_state(self):
        fresh = set(self.fresh_observation_ids)
        inherited = set(self.inherited_observation_ids)
        if len(fresh) != len(self.fresh_observation_ids):
            raise ValueError("Fresh observation IDs must be unique")
        if len(inherited) != len(self.inherited_observation_ids):
            raise ValueError("Inherited observation IDs must be unique")
        if fresh & inherited:
            raise ValueError("Fresh and inherited observation IDs must be disjoint")
        required = set(self.required_test_ids)
        completed = set(self.completed_test_ids)
        if len(required) != len(self.required_test_ids):
            raise ValueError("Required test IDs must be unique")
        if len(completed) != len(self.completed_test_ids):
            raise ValueError("Completed test IDs must be unique")
        if not completed <= required:
            raise ValueError("Completed tests must be a subset of required tests")
        if self.verdict == "qualified":
            if not required <= completed:
                raise ValueError("Qualified reports require all mandatory evidence")
            if self.reason_codes:
                raise ValueError("Qualified reports cannot carry reason codes")
            if not fresh and not inherited:
                raise ValueError("Qualified reports require at least one observation")
        return self


SCHEMA_MODELS: dict[str, type[StrictModel]] = {
    "aggregate-report": AggregateReport,
    "environment-fingerprint": EnvironmentFingerprint,
    "evidence": Evidence,
    "policy": Policy,
    "state-manifest": StateManifest,
}


def canonical_model_bytes(model: StrictModel) -> bytes:
    """Canonical JSON bytes for a model, omitting optional null fields."""
    return canonical_bytes(model.model_dump(mode="json", exclude_none=True))


def load_canonical_model(model_type: type[_T], raw: str | bytes) -> _T:
    """Load a model from restricted canonical JSON (no duplicates, floats or null)."""
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", errors="strict")
    if type(raw) is not str:
        raise ValueError("Expected canonical JSON text")
    return model_type.model_validate(strict_loads(raw))


def json_schema(name: str) -> dict[str, Any]:
    """Return a deterministic JSON Schema document for a named metadata model."""
    try:
        model = SCHEMA_MODELS[name]
    except KeyError as error:
        raise ValueError(f"Unknown schema: {name}") from error
    schema = model.model_json_schema()
    return {
        **schema,
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"urn:stateabi:schema:{SCHEMA_VERSION}:{name}",
    }


def export_schemas(directory: str | Path) -> tuple[Path, ...]:
    """Write all named schema files and return their paths."""
    destination = Path(directory)
    destination.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in sorted(SCHEMA_MODELS):
        content = json.dumps(
            json_schema(name), sort_keys=True, indent=2, ensure_ascii=False,
            allow_nan=False,
        ) + "\n"
        path = destination / f"{name}.schema.json"
        path.write_text(content, encoding="utf-8", newline="\n")
        paths.append(path)
    return tuple(paths)
