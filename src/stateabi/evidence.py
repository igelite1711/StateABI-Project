"""Fresh-only evidence aggregation; no DBSQ inheritance or authentication."""
import sys
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field

from .canonical import digest
from .policy import CaseDescriptor, TRANSFORM, TEST_DEFINITION, metrics_pass, suite_digest, validate_policy
from .schemas import (StrictModel, Digest, Identifier, UtcTimestamp, Evidence,
                      QualificationScope, AggregateReport, _as_tuple)


class Binding(StrictModel):
    case: CaseDescriptor
    manifest_id: Digest
    layer_count: int = Field(ge=1, le=64)
    kv_heads: int = Field(ge=1, le=64)
    head_dim: int = Field(ge=1, le=256)
    payload_bytes: int = Field(ge=1, le=256 * 1024 * 1024)


class Checks(StrictModel):
    identity_checked: bool
    identity_stable: bool
    import_proven: bool
    clean_controls_valid: bool
    expected_steps: int = Field(ge=1, le=16)
    compared_steps: int = Field(ge=0, le=16)
    cached_steps: int = Field(ge=0, le=16)
    clean_runs: int = Field(ge=0, le=160)
    candidate_full_calls: int = Field(ge=0)
    candidate_step_calls: int = Field(ge=0)
    first_failing_step: int | None = Field(default=None, ge=1, le=16)


class Observation(StrictModel):
    evidence: Evidence
    checks: Checks


class RunContext(StrictModel):
    schema_version: Literal['0.1']
    scope: QualificationScope
    run_id: Identifier
    created_at_utc: UtcTimestamp
    bindings: Annotated[tuple[Binding, ...], BeforeValidator(_as_tuple), Field(min_length=1, max_length=256)]
    model_contract: Literal['reference.v1', 'gpt2.v1'] = 'reference.v1'


_PLATFORM = {"win32": "Windows", "linux": "Linux"}.get(sys.platform, "unsupported-platform")
LIMITATIONS = (f'synthetic {_PLATFORM} CPU FP32 reference only', 'trusted local host and storage; hashes are not authentication',
               'provisional thresholds; no calibrated production policy', 'fresh observations only; no inherited evidence',
               'peak_memory_bytes measures traced Python allocations, excluding native tensor memory')


def dependency_map(scope, binding, checks, model_contract='reference.v1'):
    return {'*': (scope.source_fingerprint_id, ) if scope.source_fingerprint_id == scope.destination_fingerprint_id
            else (scope.source_fingerprint_id, scope.destination_fingerprint_id),
            'policy': (scope.policy_id,), 'harness': (scope.harness_digest,),
            'suite': (scope.workload_digest,), 'definition': (TEST_DEFINITION,),
            'input': (digest(binding.model_dump(mode='json')),),
            'checks': (digest(checks.model_dump(mode='json', exclude_none=True)),),
            **({'contract': (digest({'model_contract': model_contract}),)}
               if model_contract != 'reference.v1' else {})}


def within_limits(policy, binding):
    limits = policy.limits
    return (binding.case.prefix_length <= limits.max_prefix_tokens
            and binding.case.steps <= limits.max_continuation_tokens
            and binding.layer_count <= limits.max_layers and binding.kv_heads <= limits.max_kv_heads
            and binding.head_dim <= limits.max_head_dim and binding.payload_bytes <= limits.max_payload_bytes)


def aggregate(policy, context, observations):
    """Revalidate and evaluate evidence against the caller's exact expected scope.

    Incomplete, duplicate, inherited, mixed-run or wrong-scope evidence yields
    inconclusive E_EVIDENCE. Complete valid failures reject; controls and identity
    uncertainty remain inconclusive. No vacuous qualification is possible.
    """
    policy = validate_policy(policy)
    context = RunContext.model_validate(context.model_dump(mode='json'))
    scope = context.scope
    bindings = {b.case.test_id: b for b in context.bindings}
    if (len(bindings) != len(context.bindings) or set(bindings) != set(policy.mandatory_test_ids)
            or suite_digest(b.case for b in context.bindings) != policy.suite_digest
            or scope.policy_id != policy.policy_id or scope.workload_digest != policy.suite_digest
            or scope.transform_id != TRANSFORM):
        raise ValueError('Policy, suite and run context disagree')
    if len(observations) > 256:
        raise ValueError('Too many observations')
    accepted, statuses, reasons, seen = [], [], set(), set()
    invalid = False
    for raw in observations:
        try:
            obs = Observation.model_validate(raw.model_dump(mode='json'))
            item, checks = obs.evidence, obs.checks
            binding = bindings[item.test_id]
            if item.test_id in seen:
                raise ValueError('Duplicate test')
            seen.add(item.test_id)
            if (item.origin != 'fresh' or item.provenance.run_id != context.run_id
                    or item.provenance.executed_at_utc != context.created_at_utc
                    or any(getattr(item, field) != getattr(scope, field) for field in
                           ('source_fingerprint_id', 'destination_fingerprint_id', 'policy_id',
                            'transform_id', 'workload_digest', 'harness_digest'))
                    or item.input_digest != digest(binding.model_dump(mode='json'))
                    or dict(item.dependency_map) != dependency_map(scope, binding, checks, context.model_contract)
                    or checks.expected_steps != binding.case.steps):
                raise ValueError('Evidence binding mismatch')
            accepted.append(item)
            if not within_limits(policy, binding):
                statuses.append('rejected'); reasons.add('E_LIMIT')
            elif item.status != 'qualified':
                statuses.append(item.status)
                reasons.update(item.reason_codes)
                reasons.add(item.error_code or 'E_EVIDENCE')
            elif not (checks.identity_checked and checks.identity_stable and checks.import_proven
                      and checks.clean_controls_valid and checks.first_failing_step is None
                      and checks.compared_steps == checks.cached_steps == binding.case.steps
                      and checks.candidate_step_calls == binding.case.steps and checks.candidate_full_calls == 0
                      and checks.clean_runs == policy.clean_repeat_count * binding.case.steps):
                statuses.append('inconclusive'); reasons.add('E_EVIDENCE')
            elif not metrics_pass(policy, item.metrics):
                statuses.append('rejected'); reasons.add('E_NUMERIC')
            else:
                statuses.append('qualified')
        except (ValueError, KeyError, AttributeError, TypeError):
            invalid = True
    if invalid or {item.test_id for item in accepted} != set(bindings):
        verdict = 'inconclusive'; reasons.add('E_EVIDENCE')
    elif 'rejected' in statuses:
        verdict = 'rejected'
    elif 'inconclusive' in statuses:
        verdict = 'inconclusive'
    else:
        verdict = 'qualified'
    return AggregateReport.create(schema_version='0.1', scope=scope,
        fresh_observation_ids=tuple(sorted({e.observation_id for e in accepted})), inherited_observation_ids=(),
        required_test_ids=tuple(sorted(policy.mandatory_test_ids)),
        completed_test_ids=tuple(sorted({e.test_id for e in accepted})), verdict=verdict,
        reason_codes=tuple(sorted(reasons)), limitations=(LIMITATIONS if context.model_contract == 'reference.v1' else
            (f'pinned GPT-2 {_PLATFORM} CPU FP32; shared Transformers implementation, not cross-engine validation', *LIMITATIONS[1:])),
        created_at_utc=context.created_at_utc)
