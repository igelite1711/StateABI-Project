"""Real reference calculations; only installed runtime hashing is stubbed here."""
from copy import deepcopy
import pytest
import torch
from stateabi.artifacts import capture_artifact, write_artifact
from stateabi.canonical import digest
from stateabi.fingerprint import IdentityError, execution_profile, fingerprint_producer
from stateabi.policy import Case
from stateabi.reference import TinyTransformer
from stateabi.schemas import EnvironmentFingerprint
from stateabi.selection_runtime import thread_transition, validate_transition, complete_result
from stateabi.study import probe, make_policy, write_cache, change_cache


@pytest.fixture
def thread_pair(tmp_path, identity_runtime_stub):
    old = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        model = TinyTransformer(42)
        case = Case(schema_version='0.1', test_id='thread.case', prefix=(1, 3, 5, 7),
                    continuation=(2, 4), protocol='continuation')
        policy = make_policy([case], '0.0001', '0.0000001')
        artifact = capture_artifact(model, case.prefix)
        path = write_artifact(tmp_path/'clean', artifact)
        bad = write_cache(tmp_path/'bad', change_cache(artifact.cache, 'value_shift'), case, artifact.producer)
        source = execution_profile()
        torch.set_num_threads(2)
        candidate = fingerprint_producer(model)
        destination = execution_profile()
        transition = thread_transition(artifact.producer, candidate, source, destination, policy.policy_id)
        yield model, case, policy, artifact.producer, candidate, source, destination, transition, path, bad
    finally:
        torch.set_num_threads(old)


def test_thread_transition_performs_fresh_comparison_without_changing_strict_gate(thread_pair):
    model, case, policy, _, candidate, _, _, transition, path, bad = thread_pair
    strict = probe(model, path, case, candidate, policy)
    assert (strict['verdict'], strict['reason']) == ('inconclusive', 'E_DEP_UNKNOWN')
    fresh = probe(model, path, case, candidate, policy, transition=transition)
    assert fresh['verdict'] == 'qualified'
    assert fresh['transition_id'] == transition['transition_id']
    assert complete_result(fresh, policy, 2)
    damaged = probe(model, bad, case, candidate, policy, transition=transition)
    assert (damaged['verdict'], damaged['reason']) == ('rejected', 'E_NUMERIC')
    assert damaged['transition_id'] == transition['transition_id']
    assert validate_transition(transition) == transition


@pytest.mark.parametrize('fault', ['reverse', 'threads', 'profile', 'runtime', 'device', 'weights', 'lock'])
def test_unreviewed_pair_or_forged_profile_cannot_get_thread_contract(thread_pair, fault):
    _, _, policy, producer, candidate, source, destination, *_ = thread_pair
    source, destination = deepcopy(source), deepcopy(destination)
    if fault == 'reverse':
        producer, candidate, source, destination = candidate, producer, destination, source
    elif fault == 'threads': destination['threads'] = 3
    elif fault == 'profile': destination['mkldnn'] = not source['mkldnn']
    else:
        field = {'runtime':'runtime_build_digest', 'device':'device_identity',
                 'weights':'weights_digest', 'lock':'dependency_lock_digest'}[fault]
        data = candidate.model_dump(mode='json'); data.pop('fingerprint_id')
        data[field] = digest('different')
        candidate = EnvironmentFingerprint.create(**data)
    with pytest.raises(IdentityError):
        thread_transition(producer, candidate, source, destination, policy.policy_id)


@pytest.mark.parametrize('fault', ['policy', 'pair', 'seal', 'allowance'])
def test_resealed_transition_cannot_change_scope(thread_pair, fault):
    model, case, policy, _, candidate, _, _, transition, path, _ = thread_pair
    value = deepcopy(transition)
    if fault == 'policy': value['contract']['policy_id'] = digest('other policy')
    if fault == 'pair': value['contract']['destination_fingerprint_id'] = digest('other pair')
    if fault == 'allowance': value['contract']['allowed_changes'] = ['*']
    value['transition_id'] = digest({k:v for k,v in value.items() if k != 'transition_id'})
    if fault == 'seal': value['transition_id'] = digest('bad seal')
    result = probe(model, path, case, candidate, policy, transition=value)
    assert result['verdict'] != 'qualified' and not result['metadata_passed']


@pytest.mark.parametrize('field,value', [('candidate_full_calls',1), ('clean_runs',0),
    ('candidate_step_calls',True), ('import_proven',False), ('clean_controls_valid',False)])
def test_transition_rechecks_numerical_evidence(thread_pair, monkeypatch, field, value):
    from stateabi import study
    model, case, policy, _, candidate, _, _, transition, path, _ = thread_pair
    original = study.compare_continuation
    def incomplete(*args, **kwargs):
        result = original(*args, **kwargs)
        result[field] = value
        return result
    monkeypatch.setattr(study, 'compare_continuation', incomplete)
    result = probe(model, path, case, candidate, policy, transition=transition)
    assert result['verdict'] != 'qualified'
