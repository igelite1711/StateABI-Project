"""Explicit pair-scoped full retest for reference runtime transitions.

Opt-in research, not a bypass for T05/T07 and not inherited evidence. Uses the
existing hard-binding validator, artifact reader and continuation engine.
"""
from pathlib import Path

from .artifacts import _read_producer, load_artifact, read_manifest
from .assurance import compare_continuation
from .canonical import digest
from .fingerprint import IdentityError, MODEL_ID, check_identity, fingerprint_producer
from .policy import Case, metrics_pass, validate_policy, suite_digest
from .qualification import harness_digest
from .schemas import EvidenceMetrics
from .policy import decimal_string


# Runtime/adapter names, model semantics, precision and contract stay fixed.
REVIEWABLE = frozenset({'runtime_version', 'runtime_build_digest', 'adapter_digest',
                       'dependency_lock_digest', 'execution_digest', 'device_identity'})


def transition_preflight(manifest, producer, candidate, prefix, *, contract, policy_id):
    """Validate exact directional reviewed contract BEFORE tensor import."""
    # Original validator checks schema, producer binding, model, prefix and layout.
    check_identity(manifest, producer, producer, prefix)
    from .contracts import for_identity
    for_identity(producer.model_id)
    # Force validation even when supplied objects were made with model_construct.
    candidate = type(producer).model_validate(candidate.model_dump(mode='json'))
    expected = {'version', 'source_fingerprint_id', 'destination_fingerprint_id',
                'policy_id', 'allowed_changes'}
    versions = ('reference-transition.v1',) if producer.model_id == MODEL_ID else ('gpt2-transition.v1',)
    if (set(contract) != expected or contract['version'] not in versions
            or contract['source_fingerprint_id'] != producer.fingerprint_id
            or contract['destination_fingerprint_id'] != candidate.fingerprint_id
            or contract['policy_id'] != policy_id):
        raise IdentityError('E_EVIDENCE', 'Transition contract does not bind this exact pair and policy')
    fields = contract['allowed_changes']
    if (type(fields) is not list or any(type(f) is not str for f in fields)
            or len(fields) != len(set(fields)) or not set(fields) <= REVIEWABLE):
        raise IdentityError('E_DEP_UNKNOWN', 'Unsupported transition allowance')
    changes = {k for k in producer.model_dump() if k != 'fingerprint_id'
               and getattr(producer, k) != getattr(candidate, k)}
    if changes & {'weights_digest', 'config_digest', 'tokenizer_digest', 'model_id', 'model_revision'}:
        raise IdentityError('E_MODEL', 'Model semantics differ')
    if changes & {'dtype', 'device_type'}:
        raise IdentityError('E_LAYOUT', 'Unsupported precision/device transition')
    if changes != set(fields):
        raise IdentityError('E_DEP_UNKNOWN', 'Observed changes differ from reviewed transition')
    return sorted(changes)


def run_transition_suite(model, cases, artifacts, policy, *, contract, dependency_lock=None):
    """Fresh full mandatory suite with bracketing candidate measurements.

    No auto-approved transition catalog: caller explicitly supplies both measured
    identities and exactly reviewed changes. A pass remains experimental data.
    Operational errors propagate; they cannot become a successful report.
    """
    from .contracts import for_model, REFERENCE
    model_contract = 'reference.v1' if for_model(model)==REFERENCE else 'gpt2.v1'
    policy = validate_policy(policy)
    cases = tuple(Case.model_validate(c.model_dump(mode='json')) for c in cases)
    if (any(getattr(c, 'model_contract', 'reference.v1') != model_contract for c in cases)
            or suite_digest(c.descriptor() for c in cases) != policy.suite_digest
            or set(artifacts) != set(policy.mandatory_test_ids)
            or {c.test_id for c in cases} != set(policy.mandatory_test_ids)):
        raise ValueError('Full policy workload and artifacts required')
    # Own caller contract before execution; canonical serialization rejects exotic data.
    from .canonical import canonical_bytes, strict_loads
    contract = strict_loads(canonical_bytes(contract).decode('utf-8'))
    candidate = fingerprint_producer(model, dependency_lock=dependency_lock)
    code_id = harness_digest()
    rows = []
    for case in cases:
        path = Path(artifacts[case.test_id])
        manifest = read_manifest(path)
        producer = _read_producer(path, manifest)
        if producer is None:
            raise IdentityError('E_DEP_UNKNOWN', 'Measured producer required')
        changes = transition_preflight(manifest, producer, candidate, case.prefix,
                                       contract=contract, policy_id=policy.policy_id)
        from .evidence import Binding, within_limits
        binding = Binding(case=case.descriptor(), manifest_id=manifest.manifest_id,
            **{k: getattr(manifest, k) for k in ('layer_count', 'kv_heads', 'head_dim', 'payload_bytes')})
        if not within_limits(policy, binding):
            raise IdentityError('E_LIMIT', 'Policy resource limit exceeded')
        artifact = load_artifact(path)
        if artifact.manifest != manifest or artifact.producer != producer:
            raise IdentityError('E_INTEGRITY', 'Artifact changed during preflight')
        result = compare_continuation(model, artifact.cache, case.prefix, case.continuation,
            tolerance=float(policy.centered_max_error), kl_limit=float(policy.max_kl),
            clean_repeat_count=policy.clean_repeat_count, prove_reuse=True)
        if result.get('metrics'):
            values = result['metrics']
            measured = EvidenceMetrics(top1_equal=values['top1_equal'], **{
                k: decimal_string(values[k]) for k in ('max_raw_error', 'max_centered_error', 'kl')})
            if result['verdict'] == 'qualified' and not metrics_pass(policy, measured):
                result.update(verdict='rejected', reason='E_NUMERIC')
        complete = (result['compared_steps'] == result['cached_steps'] == len(case.continuation)
                    and result['clean_runs'] == policy.clean_repeat_count * len(case.continuation)
                    and result['candidate_full_calls'] == 0
                    and result['candidate_step_calls'] == len(case.continuation)
                    and result['first_failing_step'] is None
                    and bool(result.get('metrics'))
                    and result['import_proven'] and result['clean_controls_valid'])
        if result['verdict'] == 'qualified' and not complete:
            result.update(verdict='inconclusive', reason='E_EVIDENCE')
        rows.append({'test_id': case.test_id, 'manifest_id': manifest.manifest_id,
                     'input_digest': digest(case.model_dump(mode='json')), 'result': result})
    after = fingerprint_producer(model, dependency_lock=dependency_lock)
    stable = after == candidate and harness_digest() == code_id
    outcome = ('inconclusive' if not stable or any(r['result']['verdict'] == 'inconclusive' for r in rows)
               else 'rejected' if any(r['result']['verdict'] == 'rejected' for r in rows) else 'passed')
    return {'version': 'transition-study.v1', 'contract': contract, 'contract_id': digest(contract),
            'harness_digest': code_id, 'workload_digest': policy.suite_digest,
            'changed_fields': changes, 'candidate_stable': stable, 'observations': rows,
            'outcome': outcome, 'qualification_authority': False, 'evidence_inherited': False}
