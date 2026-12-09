"""V8 invariants; substituted identity tests are not native runtime evidence."""
from copy import deepcopy
from types import SimpleNamespace

import pytest
import torch

from stateabi.assurance import compare_continuation
from stateabi.canonical import digest
from stateabi.policy import Case
from stateabi.reference import TinyTransformer
from stateabi.selection import (CRITICAL, catalog, observation, snapshot,
    validate_observation, validate_observations)
from stateabi.selection_cold_v8 import (_check_recheck_binding, _execution_plan,
    _recheck_identities, _validate_probe_result, reviewed_catalog_v8)
from stateabi.selection_protocol import COLD_DESIGN, V8_DESIGN, V8_VERSION, make_design
from stateabi.study import change_cache, make_policy


@pytest.fixture(autouse=True)
def single_thread():
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(previous)


def records():
    cat = catalog({str(i): {'definition_id': digest(i), 'dependencies': ['payload'],
                           'mandatory': i == 0} for i in range(4)}, review_id=digest('review'))
    scope = snapshot({**{key: digest(key) for key in CRITICAL}, 'payload': digest('payload')})
    prior = [observation(cat, scope, key, run_id='baseline',
             executed_at_utc='2026-12-08T00:00:00Z', verdict='qualified',
             result_id=digest({'result': key})) for key in cat['tests']]
    return cat, scope, prior


def test_batch_validation_equivalent_and_owns_records():
    cat, scope, prior = records()
    expected = [validate_observation(row, cat, scope) for row in prior]
    actual = validate_observations(prior, cat, scope)
    assert actual == expected
    prior[0]['dependency_values']['weights'] = digest('changed')
    assert actual == expected


@pytest.mark.parametrize('field', ['observation_id','result_id','definition_id','snapshot_id'])
def test_batch_validation_never_ignores_a_bad_record(field):
    cat, scope, prior = records()
    prior[-1][field] = digest('tampered')
    with pytest.raises(ValueError):
        validate_observations(prior, cat, scope)


def test_batch_scope_is_validated_once_without_ignoring_each_seal(monkeypatch):
    import stateabi.selection as selection
    cat, scope, prior = records()
    calls = {'catalog': 0, 'snapshot': 0}
    for name in calls:
        original = getattr(selection, 'validate_' + name)
        def wrapped(value, *, key=name, original=original):
            calls[key] += 1
            return original(value)
        monkeypatch.setattr(selection, 'validate_' + name, wrapped)
    assert selection.validate_observations(prior, cat, scope) == prior
    assert calls == {'catalog': 1, 'snapshot': 1}


def comparison(fault='valid', stop=False, model=None):
    model = TinyTransformer() if model is None else model
    prefix, tail = [1, 3, 5], [2, 4, 6, 8]
    _, cache = model.full(prefix)
    result = compare_continuation(model, change_cache(cache, fault), prefix, tail,
        tolerance=1e-4, kl_limit=1e-7, clean_repeat_count=3,
        prove_reuse=True, stop_on_failure=stop)
    return result


def test_confirmed_failure_skips_only_candidate_suffix_and_keeps_all_clean_checks():
    original = comparison('value_shift')
    stopped = comparison('value_shift', stop=True)
    assert original['verdict'] == stopped['verdict'] == 'rejected'
    assert original['clean_runs'] == stopped['clean_runs'] == 12
    assert original['candidate_step_calls'] == 4
    assert stopped['candidate_step_calls'] == stopped['compared_steps'] == 1
    assert stopped['uncompared_steps'] == 3 and stopped['stopped_after_failure']
    assert stopped['clean_controls_valid'] and not stopped['import_proven']
    assert 'evaluation_mode' not in original


def test_valid_candidate_never_short_circuits():
    result = comparison(stop=True)
    assert result['verdict'] == 'qualified' and result['import_proven']
    assert result['compared_steps'] == result['cached_steps'] == 4
    assert result['clean_runs'] == 12 and result['uncompared_steps'] == 0
    assert not result['stopped_after_failure']


def test_later_unstable_clean_control_cannot_be_hidden_by_early_candidate_failure(monkeypatch):
    model = TinyTransformer()
    prefix, tail = [1, 3, 5], [2, 4, 6, 8]
    _, cache = model.full(prefix)
    cache = change_cache(cache, 'value_shift')
    original = model.full
    calls = []
    def unstable(tokens):
        logits, live = original(tokens)
        calls.append(tuple(tokens))
        if len(calls) == 12:
            logits = logits.clone()
            logits[-1, 0] += 1
        return logits, live
    monkeypatch.setattr(model, 'full', unstable)
    result = compare_continuation(model, cache, prefix, tail, tolerance=1e-4,
        kl_limit=1e-7, clean_repeat_count=3, prove_reuse=True, stop_on_failure=True)
    assert result['verdict'] == 'inconclusive' and result['reason'] == 'E_CLEAN_UNSTABLE'
    assert result['candidate_step_calls'] == 0 and len(calls) == 12
    assert not result['stopped_after_failure']


def test_stopping_rule_requires_a_real_boolean():
    model = TinyTransformer()
    _, cache = model.full([1, 3])
    with pytest.raises(ValueError):
        compare_continuation(model, cache, [1,3], [2], tolerance=1e-4, kl_limit=1e-7,
                             stop_on_failure=1)


def probe_record(fault='value_shift'):
    case = Case(schema_version='0.1', test_id='one', prefix=(1,3,5),
                continuation=(2,4,6,8), protocol='continuation')
    policy = make_policy([case], '0.0001', '0.0000001')
    result = comparison(fault, stop=True)
    from stateabi.study import _measured_metrics
    result['metrics'] = _measured_metrics(result['metrics']).model_dump(mode='json')
    result.update(test_id='one', expected_steps=4, metadata_passed=True,
                  probe_protocol='reference.study.probe.v3')
    return result, case.descriptor().model_dump(mode='json'), policy


def test_reader_accepts_honest_partial_rejection_and_complete_positive():
    for fault in ('valid','value_shift'):
        result, descriptor, policy = probe_record(fault)
        _validate_probe_result(result, descriptor, policy)


@pytest.mark.parametrize('change', [
    {'verdict':'qualified'}, {'import_proven':True}, {'uncompared_steps':0},
    {'clean_runs':3}, {'stopped_after_failure':True,'compared_steps':0},
    {'first_failing_step':2}, {'expected_steps':3}, {'probe_protocol':'other'},
    {'candidate_full_calls':1}, {'candidate_step_calls':True}, {'candidate_full_calls':False},
])
def test_reader_rejects_relabelled_or_incomplete_short_trace(change):
    result, descriptor, policy = probe_record()
    result.update(change)
    with pytest.raises(ValueError):
        _validate_probe_result(result, descriptor, policy)


def test_full_arm_never_pays_for_a_selection_plan(monkeypatch):
    import stateabi.selection_cold_v8 as module
    seen=[]
    monkeypatch.setattr(module,'plan_selection',lambda *args:seen.append(args) or 'plan')
    state={'old':'old','new':'new','prior':'prior'}
    assert _execution_plan('full',state,'catalog') is None and not seen
    assert _execution_plan('selected',state,'catalog') == 'plan'
    assert seen == [('old','new','catalog','prior')]


def test_identity_recheck_measures_both_native_scopes_and_restores_threads(monkeypatch):
    import stateabi.selection_cold_v8 as module
    producer=SimpleNamespace(fingerprint_id=digest('producer'))
    candidate=SimpleNamespace(fingerprint_id=digest('candidate'))
    calls=[]
    def capture(model,dependency_lock):
        calls.append(torch.get_num_threads())
        return candidate if torch.get_num_threads()==2 else producer
    monkeypatch.setattr(module,'fingerprint_producer',capture)
    result=_recheck_identities(None,producer,candidate,'lock')
    assert calls == [2,1] and torch.get_num_threads()==1
    assert result == {'source_id':producer.fingerprint_id,'thread_id':candidate.fingerprint_id}


@pytest.mark.parametrize('changed_thread', [1,2])
def test_identity_drift_refuses_completion(monkeypatch,changed_thread):
    import stateabi.selection_cold_v8 as module
    producer=SimpleNamespace(fingerprint_id=digest('producer'))
    candidate=SimpleNamespace(fingerprint_id=digest('candidate'))
    def capture(model,dependency_lock):
        if torch.get_num_threads()==changed_thread:
            return SimpleNamespace(fingerprint_id=digest('changed'))
        return candidate if torch.get_num_threads()==2 else producer
    monkeypatch.setattr(module,'fingerprint_producer',capture)
    with pytest.raises(ValueError,match='drifted'):
        _recheck_identities(None,producer,candidate,'lock')
    assert torch.get_num_threads()==1


def test_readback_recheck_cannot_bind_another_identity():
    producer={'fingerprint_id':digest('producer')}
    transition={'candidate':{'fingerprint_id':digest('candidate')}}
    with pytest.raises(ValueError):
        _check_recheck_binding({'source_id':digest('other'),'thread_id':digest('candidate')},
                              producer,transition)


def test_v8_keeps_target_scenarios_and_cost_formula_with_new_protocol():
    design=make_design(version=V8_VERSION)
    assert design['scenarios']==COLD_DESIGN['scenarios']
    assert design['sample_cost']==COLD_DESIGN['sample_cost']
    assert design['h2_minimum_aggregate_reduction_percent']==30
    assert (design['centered_limit'],design['kl_limit']) == (
        COLD_DESIGN['centered_limit'],COLD_DESIGN['kl_limit'])
    assert design['development_seed'] != COLD_DESIGN['development_seed']
    assert design['holdout_seed'] != COLD_DESIGN['holdout_seed']
    case=Case(schema_version='0.1',test_id='one',prefix=(1,3),continuation=(2,),protocol='continuation')
    cat=reviewed_catalog_v8([case])
    assert cat['tests']['one']['definition_id']==digest({
        'probe':'reference.study.probe.v3','case':case.descriptor().model_dump(mode='json')})


HISTORICAL_V7_MECHANICS = {'development': [{'continuation_digest': 'sha256:6c1d7bdf3bbef2af439b46b2fe4d5df2b42c3797d61c46b0613bd4e348ab0c28', 'prefix_digest': 'sha256:3668825ef12d4ec46f18a0caf39d11ad672aae7fad60eccfde8864e4544345bf', 'prefix_length': 2, 'protocol': 'continuation', 'steps': 4, 'test_id': 'development.000'}, {'continuation_digest': 'sha256:e6f19fbd6734bd09e035e9993db941b80c4a1390be0b41d0966b6d7ee2c2ea43', 'prefix_digest': 'sha256:b8545e425043f6696d6646a421e9aa46fe256220690474c5054cd6fdb368bd90', 'prefix_length': 8, 'protocol': 'continuation', 'steps': 4, 'test_id': 'development.001'}], 'holdout': [{'continuation_digest': 'sha256:560d2b29baa2acaaf80b648a5b67eb2e53de22dedcdc5b6d873f7fb75c56a51b', 'prefix_digest': 'sha256:7a7352bc8aa5fbce25dcae5c89b3c74af81d41e0a7249f5b193298c5eaca6a6d', 'prefix_length': 2, 'protocol': 'continuation', 'steps': 4, 'test_id': 'holdout.000'}, {'continuation_digest': 'sha256:e232258092405c7750a92c055d63c8714ab4078065f79b829b78b97480934f07', 'prefix_digest': 'sha256:fd6930116f19032823445a657ce1bead504f9ca182b77de91284d48d56be735d', 'prefix_length': 8, 'protocol': 'continuation', 'steps': 4, 'test_id': 'holdout.001'}]}


def test_generated_historical_v7_mechanics_descriptors_are_unchanged():
    from stateabi.selection_reference import cases_for
    from stateabi.selection_protocol import V7_VERSION
    dev = cases_for('development', 2, version=V7_VERSION, case_pool='mechanics')
    hold = cases_for('holdout', 2, version=V7_VERSION, case_pool='mechanics',
                     excluded=[case.prefix for case in dev])
    assert {split:[case.descriptor().model_dump(mode='json') for case in cases]
            for split,cases in [('development',dev),('holdout',hold)]} == HISTORICAL_V7_MECHANICS


def test_recipe_cache_does_not_share_mutable_case_objects_or_results():
    from stateabi.selection_reference import cases_for, _case_recipes
    _case_recipes.cache_clear()
    first = cases_for('development', 2, version=V8_VERSION, case_pool='mechanics')
    expected = [case.model_dump(mode='json') for case in first]
    before = _case_recipes.cache_info()
    # Deliberately bypass Pydantic's normal frozen guard; the cache owns only tuples.
    first[0].__dict__['prefix'] = (63,)
    second = cases_for('development', 2, version=V8_VERSION, case_pool='mechanics')
    assert [case.model_dump(mode='json') for case in second] == expected
    assert first[0] is not second[0]
    after = _case_recipes.cache_info()
    assert after.hits > before.hits and after.maxsize == 256


def test_v8_inputs_are_disjoint_from_v7_and_between_splits():
    from stateabi.selection_reference import cases_for
    from stateabi.selection_protocol import V7_VERSION
    olddev = cases_for('development',32,version=V7_VERSION)
    oldhold = cases_for('holdout',64,version=V7_VERSION,excluded=[c.prefix for c in olddev])
    dev = cases_for('development',32,version=V8_VERSION)
    hold = cases_for('holdout',64,version=V8_VERSION,excluded=[c.prefix for c in dev])
    old = {c.prefix for c in olddev+oldhold}
    assert not old.intersection(c.prefix for c in dev+hold)
    assert len({c.prefix for c in dev+hold}) == 96
