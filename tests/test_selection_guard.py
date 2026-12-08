"""Actual local byte mutations; synthetic verdicts here are not benchmark data."""
from copy import deepcopy
from dataclasses import FrozenInstanceError

import pytest

from stateabi.canonical import canonical_bytes, digest
from stateabi.selection import CRITICAL, catalog, main, observation, plan_selection, snapshot
from stateabi.selection_guard import BoundInputs, FILES, guard_report, validate_guard, validate_measurement
from stateabi.selection_study import measure_trial


@pytest.fixture
def bound(tmp_path):
    paths = {}
    descriptors = [{'test_id': t, 'case_value': t} for t in ('first', 'target')]
    for d in descriptors:
        p = tmp_path / d['test_id']
        p.mkdir()
        for name in FILES:
            (p / name).write_bytes(b'original input')
        paths[d['test_id']] = p
    inputs = BoundInputs(descriptors, paths)
    scope = {k: digest(k) for k in CRITICAL}
    old = inputs.measure(scope)
    cat = catalog({t: {'definition_id': digest(t), 'dependencies': ['input.' + t], 'mandatory': t == 'first'}
                   for t in paths}, review_id=digest('unit fixture'))
    prior = [observation(cat, old['snapshot'], t, run_id='original', executed_at_utc='2026-12-07T00:00:00Z',
                         verdict='qualified', result_id=digest(t)) for t in paths]
    return inputs, scope, old, cat, prior


@pytest.mark.parametrize('name', FILES)
def test_hidden_same_size_byte_mutation_forces_full_retest(bound, name):
    inputs, scope, old, cat, prior = bound
    (inputs.path_for('target') / name).write_bytes(b'modified input')
    measured = inputs.measure(scope)
    # The advisory observer claims every field stayed the same.
    guard = guard_report(measured, old['snapshot'])
    assert guard['conflicts'] == ['input.target']
    assert guard['requires_full_retest']
    plan = plan_selection(old['snapshot'], guard['effective_snapshot'], cat, prior)
    assert plan['selected'] == ['first', 'target']
    assert not plan['inherited'] and not plan['coverage_complete']
    assert validate_guard(guard) == guard


def test_unchanged_inputs_can_inherit_and_visible_change_selects(bound):
    inputs, scope, old, cat, prior = bound
    guard = guard_report(inputs.measure(scope), old['snapshot'])
    plan = plan_selection(old['snapshot'], guard['effective_snapshot'], cat, prior)
    assert plan['selected'] == [] and set(plan['inherited']) == {'first', 'target'}
    (inputs.path_for('target') / FILES[0]).write_bytes(b'changed')
    new = inputs.measure(scope)
    guard = guard_report(new, new['snapshot'])
    plan = plan_selection(old['snapshot'], guard['effective_snapshot'], cat, prior)
    assert plan['selected'] == ['first', 'target'] and plan['coverage_complete']


@pytest.mark.parametrize('mutation', ['drop_input', 'drop_scope', 'unknown', 'hide_runtime'])
def test_observer_coverage_disagreements_fail_closed(bound, mutation):
    _, _, old, cat, prior = bound
    values = dict(old['snapshot']['values'])
    if mutation == 'drop_input': del values['input.target']
    if mutation == 'drop_scope': del values['weights']
    if mutation == 'unknown': values['unknown.extension'] = digest('new')
    if mutation == 'hide_runtime': values['runtime'] = digest('other runtime')
    guard = guard_report(old, snapshot(values))
    plan = plan_selection(old['snapshot'], guard['effective_snapshot'], cat, prior)
    assert guard['requires_full_retest'] and not plan['coverage_complete'] and not plan['inherited']


def test_bindings_own_descriptors_and_paths(bound):
    inputs, scope, old, _, _ = bound
    descriptors = [deepcopy(w['case']) for w in old['inputs'].values()]
    paths = {d['test_id']: inputs.path_for(d['test_id']) for d in descriptors}
    owned = BoundInputs(descriptors, paths)
    paths['target'] = paths['first']
    descriptors[-1]['case_value'] = 'rewritten'
    assert owned.measure(scope) == old
    with pytest.raises(FrozenInstanceError): owned.bindings = ()
    with pytest.raises(ValueError, match='Unbound'): owned.path_for('unreviewed')
    with pytest.raises(ValueError, match='coverage'): BoundInputs(descriptors, {'first': paths['first']})


@pytest.mark.parametrize('fault', ['missing', 'directory', 'oversized'])
def test_unavailable_inputs_abort_instead_of_reusing_passes(bound, fault):
    inputs, scope, _, _, _ = bound
    file = inputs.path_for('target') / FILES[-1]
    if fault == 'missing': file.unlink()
    if fault == 'directory':
        file.unlink()
        file.mkdir()
    if fault == 'oversized': file.write_bytes(b'x' * (1024 * 1024 + 1))
    with pytest.raises(ValueError): inputs.measure(scope)


def test_changed_descriptor_and_execution_scope_are_measured(bound):
    inputs, scope, old, _, _ = bound
    descriptors = [deepcopy(w['case']) for w in old['inputs'].values()]
    descriptors[-1]['case_value'] = 'new descriptor'
    changed = BoundInputs(descriptors, {d['test_id']: inputs.path_for(d['test_id']) for d in descriptors})
    assert changed.measure(scope)['snapshot'] != old['snapshot']
    scope['execution'] = digest('new execution mode')
    assert inputs.measure(scope)['snapshot'] != old['snapshot']
    scope['input.target'] = digest('forged input')
    with pytest.raises(ValueError, match='overridden'): inputs.measure(scope)


def test_witness_and_guard_tampering_rejected_even_with_new_outer_hash(bound):
    _, _, old, _, _ = bound
    tampered = deepcopy(old)
    tampered['inputs']['target']['files'][FILES[-1]] = '0' * 64
    tampered['measurement_id'] = digest({k: v for k, v in tampered.items() if k != 'measurement_id'})
    with pytest.raises(ValueError, match='byte witness'): validate_measurement(tampered)
    guard = guard_report(old, snapshot({**old['snapshot']['values'], 'unknown': digest('new')}))
    guard['conflicts'] = []
    guard['requires_full_retest'] = False
    guard['guard_id'] = digest({k: v for k, v in guard.items() if k != 'guard_id'})
    with pytest.raises(ValueError, match='guard differs'): validate_guard(guard)


@pytest.mark.parametrize('when', ['before', 'during'])
def test_persistent_input_drift_aborts_trial(bound, when):
    inputs, scope, old, cat, prior = bound
    guard = guard_report(old, old['snapshot'])
    def mutate(): (inputs.path_for('target') / FILES[-1]).write_bytes(b'new bytes')
    def execute(test_id):
        if when == 'during': mutate()
        return {'verdict': 'qualified'}
    if when == 'before': mutate()
    with pytest.raises(ValueError, match='Candidate changed'):
        measure_trial(old['snapshot'], old['snapshot'], cat, prior, execute, lambda: inputs.measure(scope),
                      guard_factory=lambda: guard)


def test_snapshot_only_cli_requires_explicit_research_opt_in(tmp_path):
    out = tmp_path / 'plan.json'
    with pytest.raises(SystemExit) as error:
        main(['--request', str(tmp_path / 'unread.json'), '--out', str(out)])
    assert error.value.code == 2 and not out.exists()
