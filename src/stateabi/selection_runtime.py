"""Closed, directional CPU thread transition for fresh reference research tests.

No identity equality claim, no inherited qualification, no arbitrary runtime
allowance. Both measured identities and execution profiles remain in the record.
"""
from .canonical import digest
from .fingerprint import IdentityError, MODEL_ID
from .schemas import EnvironmentFingerprint, EvidenceMetrics
from .selection import _own, _keys

VERSION = 'reference-thread-transition.v1'
RULE = 'reference-cpu-fp32-threads-1-to-2.v1'
PROFILE_FIELDS = frozenset(('contract', 'threads', 'interop_threads', 'deterministic',
    'deterministic_warn_only', 'default_dtype', 'matmul_precision', 'mkldnn',
    'mkldnn_deterministic', 'cpu_autocast', 'cpu_autocast_dtype',
    'fp32_subnormal_preserved', 'attention', 'inference_mode', 'environment'))


def thread_transition(producer, candidate, source_execution, destination_execution, policy_id):
    producer = EnvironmentFingerprint.model_validate(producer.model_dump(mode='json'))
    candidate = EnvironmentFingerprint.model_validate(candidate.model_dump(mode='json'))
    source, destination = _own(source_execution), _own(destination_execution)
    changes = {k for k in producer.model_dump() if k != 'fingerprint_id'
               and getattr(producer, k) != getattr(candidate, k)}
    if (producer.model_id != MODEL_ID or candidate.model_id != MODEL_ID
            or producer.dtype != 'float32' or producer.device_type != 'cpu'
            or changes != {'execution_digest'}):
        raise IdentityError('E_DEP_UNKNOWN', 'Only the reviewed reference execution change is supported')
    if (type(source) is not dict or type(destination) is not dict
            or set(source) != PROFILE_FIELDS or set(destination) != PROFILE_FIELDS
            or source['contract'] != 'tiny-cpu-execution-v1'
            or type(source['threads']) is not int or source['threads'] != 1
            or type(destination['threads']) is not int or destination['threads'] != 2
            or {**source, 'threads': 2} != destination
            or digest(source) != producer.execution_digest
            or digest(destination) != candidate.execution_digest):
        raise IdentityError('E_DEP_UNKNOWN', 'Measured execution profiles do not prove threads 1 to 2 only')
    # Reuse the existing transition preflight contract, never alter fingerprints.
    contract = {'version': 'reference-transition.v1',
        'source_fingerprint_id': producer.fingerprint_id,
        'destination_fingerprint_id': candidate.fingerprint_id,
        'policy_id': policy_id, 'allowed_changes': ['execution_digest']}
    body = {'version': VERSION, 'rule': RULE, 'producer': producer.model_dump(mode='json'),
        'candidate': candidate.model_dump(mode='json'), 'source_execution': source,
        'destination_execution': destination, 'contract': contract,
        'qualification_authority': False}
    return {**body, 'transition_id': digest(body)}


def validate_transition(value):
    value = _own(value)
    _keys(value, ('version', 'rule', 'producer', 'candidate', 'source_execution',
                  'destination_execution', 'contract', 'qualification_authority', 'transition_id'))
    expected = thread_transition(EnvironmentFingerprint.model_validate(value['producer']),
        EnvironmentFingerprint.model_validate(value['candidate']), value['source_execution'],
        value['destination_execution'], value['contract']['policy_id'])
    if value != expected:
        raise ValueError('Thread transition record differs from reviewed pair')
    return value


def state_contract(transition=None):
    value = {'contract': 'reference.v1', 'transform': 'identity.v1'}
    if transition is not None:
        value['transition_id'] = validate_transition(transition)['transition_id']
    return digest(value)


def validate_scope(transition, values, policy_id):
    transition = validate_transition(transition)
    candidate = EnvironmentFingerprint.model_validate(transition['candidate'])
    expected = {'source': transition['producer']['fingerprint_id'],
        'destination': candidate.fingerprint_id, 'execution': candidate.execution_digest,
        'runtime': digest({'name': candidate.runtime_name, 'version': candidate.runtime_version,
                           'build': candidate.runtime_build_digest}),
        'adapter': candidate.adapter_digest, 'weights': candidate.weights_digest,
        'config': candidate.config_digest, 'tokenizer': candidate.tokenizer_digest,
        'device': digest({'device': candidate.device_identity}),
        'lock': candidate.dependency_lock_digest, 'policy': policy_id,
        'state_contract': state_contract(transition)}
    if (transition['contract']['policy_id'] != policy_id
            or any(values.get(k) != v for k, v in expected.items())):
        raise ValueError('Thread transition differs from measured scope')
    return transition


def complete_result(result, policy, steps):
    """A label alone cannot establish fresh directional numerical evidence."""
    from .policy import metrics_pass
    try:
        metrics = EvidenceMetrics.model_validate(result['metrics'])
        counters = ('compared_steps', 'cached_steps', 'clean_runs', 'candidate_full_calls', 'candidate_step_calls')
        return (all(type(result[k]) is int for k in counters)
            and result['metadata_passed'] is True and result['import_proven'] is True
            and result['clean_controls_valid'] is True
            and result['compared_steps'] == result['cached_steps'] == steps
            and result['clean_runs'] == policy.clean_repeat_count * steps
            and result['candidate_full_calls'] == 0 and result['candidate_step_calls'] == steps
            and result.get('first_failing_step') is None and metrics_pass(policy, metrics))
    except (KeyError, ValueError, TypeError):
        return False
