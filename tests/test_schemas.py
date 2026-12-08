import json

import pytest
from pydantic import ValidationError

from stateabi.schemas import (
    AggregateReport,
    EnvironmentFingerprint,
    Evidence,
    EvidenceMetrics,
    ExecutionProvenance,
    MAX_PAYLOAD_BYTES,
    Policy,
    PolicyLimits,
    QualificationScope,
    StateManifest,
    TensorDescriptor,
    Timing,
    canonical_model_bytes,
    export_schemas,
    json_schema,
    load_canonical_model,
)


D = "sha256:" + "1" * 64
WRONG = "sha256:" + "2" * 64


def fingerprint(**changes):
    values = dict(
        schema_version="0.1", model_id="tiny", model_revision="seed-42",
        weights_digest=D, config_digest=D, tokenizer_digest=D,
        runtime_name="torch", runtime_version="2.9.1+cpu",
        runtime_build_digest=D, adapter_id="reference", adapter_digest=D,
        dependency_lock_digest=D, device_type="cpu", device_identity="cpu:test",
        dtype="float32", execution_digest=D,
    )
    values.update(changes)
    return EnvironmentFingerprint.create(**values)


def descriptors(layers=2, heads=2, length=3, dim=16):
    return [
        TensorDescriptor(
            name=f"{layer}.{kind}", shape=(1, heads, length, dim),
            dtype="float32", nbytes=4 * heads * length * dim,
        )
        for layer in range(layers) for kind in ("key", "value")
    ]


def manifest(fp=None, **changes):
    fp = fp or fingerprint()
    items = descriptors()
    values = dict(
        schema_version="0.1", state_type="transformer.kv_cache",
        producer_fingerprint_id=fp.fingerprint_id, weights_digest=D,
        config_digest=D, tokenizer_digest=D, prefix_digest=D, prefix_length=3,
        positions_digest=D, mask_digest=D, layer_count=2, kv_heads=2, head_dim=16,
        layout="B,H,T,D", dtype="float32", tensor_descriptors=items,
        payload_digest=D, payload_bytes=sum(item.nbytes for item in items),
    )
    values.update(changes)
    if "payload_bytes" not in changes:
        values["payload_bytes"] = sum(item.nbytes for item in values["tensor_descriptors"])
    return StateManifest.create(**values)


def limits(**changes):
    values = dict(
        max_prefix_tokens=256, max_continuation_tokens=16, max_layers=64,
        max_kv_heads=64, max_head_dim=256, max_payload_bytes=MAX_PAYLOAD_BYTES,
    )
    values.update(changes)
    return PolicyLimits(**values)


def policy(**changes):
    values = dict(
        schema_version="0.1", suite_digest=D, mandatory_test_ids=("smoke",),
        centered_max_error="0.0001", max_kl="0.0000001",
        top1_rule="require_equal", clean_repeat_count=2,
        supported_transformations=("identity",), limits=limits(),
    )
    values.update(changes)
    return Policy.create(**values)


def evidence(fp=None, pol=None, **changes):
    fp = fp or fingerprint()
    pol = pol or policy()
    values = dict(
        schema_version="0.1", test_id="smoke", harness_digest=D,
        source_fingerprint_id=fp.fingerprint_id,
        destination_fingerprint_id=fp.fingerprint_id, workload_digest=D,
        input_digest=D, policy_id=pol.policy_id, transform_id="identity",
        dependency_map={"runtime": ("2.9.1",)}, status="qualified",
        metrics=EvidenceMetrics(
            max_raw_error="0", max_centered_error="0.0001",
            kl="0.0000001", top1_equal=True,
        ),
        timing=Timing(wall_time_ns=1, cpu_time_ns=1, peak_memory_bytes=1),
        provenance=ExecutionProvenance(
            run_id="run-1", executed_at_utc="2026-12-07T00:00:00Z",
            host_id="host", harness_name="toy", harness_version="0.1",
        ),
        reason_codes=(), origin="fresh",
    )
    values.update(changes)
    return Evidence.create(**values)


def report(fp=None, pol=None, ev=None, **changes):
    fp = fp or fingerprint()
    pol = pol or policy()
    ev = ev or evidence(fp=fp, pol=pol)
    values = dict(
        schema_version="0.1",
        scope=QualificationScope(
            source_fingerprint_id=fp.fingerprint_id,
            destination_fingerprint_id=fp.fingerprint_id,
            policy_id=pol.policy_id, transform_id="identity",
            workload_digest=D, harness_digest=D,
        ),
        fresh_observation_ids=(ev.observation_id,),
        inherited_observation_ids=(), required_test_ids=("smoke",),
        completed_test_ids=("smoke",), verdict="qualified", reason_codes=(),
        limitations=(), created_at_utc="2026-12-07T00:00:00Z",
    )
    values.update(changes)
    return AggregateReport.create(**values)


def test_environment_fingerprint_seal_and_determinism():
    first = fingerprint()
    second = fingerprint()
    assert first == second
    assert first.fingerprint_id == first.computed_id()
    assert fingerprint(runtime_version="other").fingerprint_id != first.fingerprint_id
    assert load_canonical_model(EnvironmentFingerprint, canonical_model_bytes(first)) == first


def test_environment_fingerprint_rejects_wrong_id_and_fields():
    values = fingerprint().model_dump(mode="json")
    with pytest.raises(ValidationError):
        EnvironmentFingerprint.model_validate({**values, "fingerprint_id": WRONG})
    with pytest.raises(ValidationError):
        EnvironmentFingerprint.model_validate({**values, "extra": 1})
    with pytest.raises(ValidationError):
        fingerprint(schema_version="0.2")
    with pytest.raises(ValidationError):
        fingerprint(device_type="cuda")
    with pytest.raises(ValidationError):
        fingerprint(dtype="float16")
    with pytest.raises(ValidationError):
        fingerprint(weights_digest="sha256:ABC")
    with pytest.raises(ValidationError):
        fingerprint(model_id="bad\nname")


def test_manifest_geometry_and_round_trip():
    item = manifest()
    assert load_canonical_model(StateManifest, canonical_model_bytes(item)) == item
    assert manifest(prefix_length=4, tensor_descriptors=descriptors(length=4)).manifest_id != item.manifest_id
    with pytest.raises(ValidationError):
        manifest(tensor_descriptors=list(reversed(item.tensor_descriptors)))
    with pytest.raises(ValidationError):
        manifest(tensor_descriptors=descriptors(heads=3))
    with pytest.raises(ValidationError):
        manifest(payload_bytes=1)
    with pytest.raises(ValidationError):
        manifest(tensor_descriptors=descriptors()[:1])
    with pytest.raises(ValidationError):
        manifest(prefix_length=257)
    with pytest.raises(ValidationError):
        manifest(layer_count=65)
    with pytest.raises(ValidationError):
        manifest(head_dim=257)


def test_tensor_descriptor_rejects_bad_byte_count():
    with pytest.raises(ValidationError):
        TensorDescriptor(name="0.key", shape=(1, 2, 3, 16), dtype="float32", nbytes=1)
    with pytest.raises(ValidationError):
        TensorDescriptor(name="0.key", shape=(1, 0, 3, 16), dtype="float32", nbytes=0)


@pytest.mark.parametrize("value", ["0", "0.0", "00.1", "01", "1.", "1.0", "1e-4", "-1", "+1", "1,0"])
def test_policy_rejects_noncanonical_or_nonpositive_thresholds(value):
    with pytest.raises(ValidationError):
        policy(centered_max_error=value)


def test_policy_rules_and_identity():
    baseline = policy()
    assert baseline.policy_id == baseline.computed_id()
    assert policy(max_kl="0.0000002").policy_id != baseline.policy_id
    with pytest.raises(ValidationError):
        policy(mandatory_test_ids=("smoke", "smoke"))
    with pytest.raises(ValidationError):
        policy(clean_repeat_count=1)
    with pytest.raises(ValidationError):
        policy(clean_repeat_count=11)
    with pytest.raises(ValidationError):
        policy(extra="field")
    assert load_canonical_model(Policy, canonical_model_bytes(baseline)) == baseline


def test_evidence_state_and_origin_rules():
    good = evidence()
    assert load_canonical_model(Evidence, canonical_model_bytes(good)) == good
    assert b'"metrics":null' not in canonical_model_bytes(
        evidence(status="rejected", metrics=None, error_code="E_NUMERIC")
    )
    with pytest.raises(ValidationError):
        evidence(metrics=None)
    with pytest.raises(ValidationError):
        evidence(error_code="E_NUMERIC")
    with pytest.raises(ValidationError):
        evidence(status="rejected", metrics=None, error_code=None)
    with pytest.raises(ValidationError):
        evidence(origin_observation_id=WRONG)
    with pytest.raises(ValidationError):
        evidence(origin="inherited")
    inherited = evidence(
        origin="inherited", origin_observation_id=WRONG, origin_run_id="run-0",
        metrics=None, status="rejected", error_code="E_NUMERIC",
    )
    assert inherited.origin_run_id == "run-0"
    with pytest.raises(ValidationError):
        evidence(dependency_map={"runtime": ("2.9.1", "2.9.1")})


def test_evidence_dependency_map_cannot_change_after_sealing():
    supplied = {"runtime": ["2.9.1"]}
    item = evidence(dependency_map=supplied)
    original_bytes = canonical_model_bytes(item)
    original_id = item.observation_id
    supplied["runtime"].append("changed")
    supplied["new"] = ["value"]
    with pytest.raises(TypeError):
        item.dependency_map["runtime"] = ("changed",)
    with pytest.raises(TypeError):
        del item.dependency_map["runtime"]
    with pytest.raises(AttributeError):
        item.dependency_map.clear()
    with pytest.raises(ValidationError):
        item.dependency_map = {}
    dumped = item.model_dump(mode="json")
    dumped["dependency_map"]["runtime"].append("changed")
    assert canonical_model_bytes(item) == original_bytes
    assert item.computed_id() == original_id
    restored = load_canonical_model(Evidence, original_bytes)
    assert restored == item
    with pytest.raises(TypeError):
        restored.dependency_map["new"] = ("value",)
    assert json.loads(item.model_dump_json())["dependency_map"] == {"runtime": ["2.9.1"]}


def test_aggregate_report_rules_without_partial_qualification():
    good = report()
    assert load_canonical_model(AggregateReport, canonical_model_bytes(good)) == good
    with pytest.raises(ValidationError):
        report(completed_test_ids=())
    with pytest.raises(ValidationError):
        report(reason_codes=("E_NUMERIC",))
    with pytest.raises(ValidationError):
        report(fresh_observation_ids=())
    with pytest.raises(ValidationError):
        report(completed_test_ids=("smoke", "extra"))
    with pytest.raises(ValidationError):
        report(inherited_observation_ids=(good.fresh_observation_ids[0],))
    changed = report(verdict="inconclusive", reason_codes=("E_EVIDENCE",))
    assert changed.report_id != good.report_id


def test_canonical_loader_rejects_noncanonical_content():
    raw = canonical_model_bytes(fingerprint())
    duplicate = raw.replace(b"{", b'{"schema_version":"0.1",', 1)
    with pytest.raises(ValueError):
        load_canonical_model(EnvironmentFingerprint, duplicate)
    data = json.loads(raw)
    data["weights_digest"] = 1.5
    with pytest.raises(ValueError):
        load_canonical_model(EnvironmentFingerprint, json.dumps(data).encode())
    data["weights_digest"] = D
    data["optional"] = None
    with pytest.raises(ValueError):
        load_canonical_model(EnvironmentFingerprint, json.dumps(data).encode())
    with pytest.raises(ValueError):
        load_canonical_model(EnvironmentFingerprint, b"\xff")


def test_json_schema_exports_are_complete_and_deterministic(tmp_path):
    paths = export_schemas(tmp_path)
    assert {path.name for path in paths} == {
        "aggregate-report.schema.json", "environment-fingerprint.schema.json",
        "evidence.schema.json", "policy.schema.json", "state-manifest.schema.json",
    }
    first = {path.name: path.read_bytes() for path in paths}
    assert first == {path.name: path.read_bytes() for path in export_schemas(tmp_path)}
    schema = json_schema("environment-fingerprint")
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["$id"] == "urn:stateabi:schema:0.1:environment-fingerprint"
    assert schema["additionalProperties"] is False
    assert {"schema_version", "fingerprint_id", "model_id"} <= set(schema["required"])
    assert schema["properties"]["schema_version"]["const"] == "0.1"
    assert schema["properties"]["weights_digest"]["pattern"].startswith("^sha256:")
    with pytest.raises(ValueError):
        json_schema("unknown")
