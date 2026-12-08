"""Execute fresh policy-bound reference evidence; retain T06 numerical controls."""
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import time
import tracemalloc
import uuid

from .artifacts import read_manifest
from .canonical import digest
from .evidence import Binding, Checks, Observation, RunContext, aggregate, dependency_map, within_limits
from .fingerprint import fingerprint_producer
from .harness import verify_artifact
from .policy import Case, TRANSFORM, decimal_string, suite_digest, validate_policy
from .schemas import Evidence, EvidenceMetrics, ExecutionProvenance, QualificationScope, Timing


def harness_digest():
    return digest({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted(Path(__file__).parent.glob('*.py'))})


def run_suite(model, cases, artifacts, policy, *, dependency_lock=None):
    """Return (context, fresh observations, evaluated report); no files written.

    Cases and artifact map must exactly match the policy's mandatory suite.
    Missing/unreadable metadata or initial identity is an operational error,
    never fabricated fingerprint evidence. One producer/destination pair per run.
    """
    policy = validate_policy(policy)
    cases = tuple(Case.model_validate(c.model_dump(mode='json')) for c in cases)
    from .contracts import for_model, REFERENCE
    expected_contract = 'reference.v1' if for_model(model) == REFERENCE else 'gpt2.v1'
    if any(c.model_contract != expected_contract for c in cases):
        raise ValueError('Case contract does not match the model adapter')
    if (suite_digest(c.descriptor() for c in cases) != policy.suite_digest
            or {c.test_id for c in cases} != set(policy.mandatory_test_ids)
            or set(artifacts) != set(policy.mandatory_test_ids)):
        raise ValueError('Cases/artifacts must exactly match the mandatory policy suite')
    if tracemalloc.is_tracing():
        raise ValueError('Reference runner requires ownership of Python allocation tracing')
    manifests = {c.test_id: read_manifest(artifacts[c.test_id]) for c in cases}
    source_ids = {m.producer_fingerprint_id for m in manifests.values()}
    if len(source_ids) != 1:
        raise ValueError('One producer identity is required per suite')
    candidate = fingerprint_producer(model, dependency_lock=dependency_lock)
    scope = QualificationScope(source_fingerprint_id=next(iter(source_ids)),
        destination_fingerprint_id=candidate.fingerprint_id, policy_id=policy.policy_id,
        transform_id=TRANSFORM, workload_digest=policy.suite_digest, harness_digest=harness_digest())
    bindings = tuple(Binding(case=c.descriptor(), manifest_id=manifests[c.test_id].manifest_id,
        **{key: getattr(manifests[c.test_id], key) for key in ('layer_count', 'kv_heads', 'head_dim', 'payload_bytes')})
        for c in sorted(cases, key=lambda c: c.test_id))
    context = RunContext(schema_version='0.1', scope=scope, run_id=str(uuid.uuid4()),
        created_at_utc=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), bindings=bindings,
        model_contract=expected_contract)
    by_id = {c.test_id: c for c in cases}
    observations = []
    for binding in bindings:
        case = by_id[binding.case.test_id]
        wall, cpu = time.perf_counter_ns(), time.process_time_ns()
        tracemalloc.start()
        try:
            if not within_limits(policy, binding):
                result = {'verdict': 'rejected', 'reason': 'E_LIMIT'}
            else:
                result = verify_artifact(model, artifacts[case.test_id], case.prefix, case.continuation,
                    tolerance=float(policy.centered_max_error), kl_limit=float(policy.max_kl),
                    clean_repeat_count=policy.clean_repeat_count, protocol=case.protocol,
                    dependency_lock=dependency_lock)
            if (harness_digest() != scope.harness_digest or (result.get('identity_checked') and
                    (result.get('manifest_id') != binding.manifest_id
                     or result.get('producer_fingerprint_id') != scope.source_fingerprint_id
                     or result.get('candidate_fingerprint_id') != scope.destination_fingerprint_id))):
                result.update(verdict='inconclusive', reason='E_DEP_UNKNOWN', identity_stable=False)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        timing = Timing(wall_time_ns=time.perf_counter_ns() - wall,
                        cpu_time_ns=time.process_time_ns() - cpu, peak_memory_bytes=peak)
        checks = Checks(expected_steps=binding.case.steps, **{
            key: result.get(key, False) for key in
            ('identity_checked', 'identity_stable', 'import_proven', 'clean_controls_valid')}, **{
            key: result.get(key, 0) for key in
            ('compared_steps', 'cached_steps', 'clean_runs', 'candidate_full_calls', 'candidate_step_calls')},
            first_failing_step=result.get('first_failing_step'))
        metrics = result.get('metrics')
        if metrics is not None:
            metrics = EvidenceMetrics(top1_equal=metrics['top1_equal'],
                **{key: decimal_string(metrics[key]) for key in ('max_raw_error', 'max_centered_error', 'kl')})
        reason = result['reason'] if result['verdict'] != 'qualified' else None
        evidence = Evidence.create(schema_version='0.1', test_id=case.test_id,
            **scope.model_dump(mode='json'), input_digest=digest(binding.model_dump(mode='json')),
            dependency_map=dependency_map(scope, binding, checks, expected_contract), status=result['verdict'], metrics=metrics,
            error_code=reason, reason_codes=() if reason is None else (reason,), timing=timing,
            provenance=ExecutionProvenance(run_id=context.run_id, executed_at_utc=context.created_at_utc,
                host_id=candidate.device_identity, harness_name='stateabi.reference.policy', harness_version='0.1'),
            origin='fresh')
        observations.append(Observation(evidence=evidence, checks=checks))
    observations = tuple(observations)
    return context, observations, aggregate(policy, context, observations)
