"""Coverage contracts tested with real files; no benchmark claims from fixtures."""
from copy import deepcopy
import pytest

from stateabi.canonical import digest
from stateabi.policy import Case
from stateabi.selection import CRITICAL, catalog, observation, observations, plan_selection, snapshot
from stateabi.selection_coverage import audit_coverage, baseline_guard, covered_guard
from stateabi.selection_guard import BoundInputs, FILES, validate_guard
from stateabi.selection_reference import reviewed_catalog
from stateabi.selection_study import measure_trial


@pytest.fixture
def scope(tmp_path):
    cases = tuple(Case(schema_version='0.1', test_id=t, prefix=(i,), continuation=(3, 4), protocol='continuation')
                  for i, t in enumerate(('case.0', 'case.1')))
    paths = {}
    for case in cases:
        path = tmp_path / case.test_id
        path.mkdir()
        for name in FILES: (path / name).write_bytes(b'clean')
        paths[case.test_id] = path
    bound = BoundInputs([c.descriptor().model_dump(mode='json') for c in cases], paths)
    values = {k: digest(k) for k in CRITICAL | {'render'}}
    measured = bound.measure(values)
    cat = reviewed_catalog(cases)
    old = baseline_guard(measured, cat)['effective_snapshot']
    results = {t: {'verdict': 'qualified'} for t in cat['tests']}
    prior = observations(cat, old, results, run_id='original', executed_at_utc='2026-12-07T00:00:00Z')
    return cases, bound, values, measured, cat, old, prior


@pytest.mark.parametrize('mutation', ['wrong_input', 'omitted_coverage', 'wildcard', 'wrong_definition', 'wrong_mandatory'])
def test_resealed_wrong_catalog_is_not_covered(scope, mutation):
    _, _, _, measured, cat, old, prior = scope
    tests = deepcopy(cat['tests'])
    row = tests['case.1']
    if mutation == 'wrong_input': row['dependencies'] = ['coverage', 'input.case.0']
    if mutation == 'omitted_coverage': row['dependencies'] = ['input.case.1']
    if mutation == 'wildcard': row['dependencies'] = ['*']
    if mutation == 'wrong_definition': row['definition_id'] = digest('unreviewed probe')
    if mutation == 'wrong_mandatory': row['mandatory'] = True
    wrong = catalog(tests, review_id=cat['review_id'])
    audit = audit_coverage(measured, wrong)
    assert not audit['complete'] and audit['issues']
    with pytest.raises(ValueError, match='Baseline lacks'): baseline_guard(measured, wrong)
    guard = covered_guard(measured, measured['snapshot'], wrong)
    plan = plan_selection(old, guard['effective_snapshot'], wrong, prior)
    assert not plan['coverage_complete'] and not plan['inherited']
    assert set(plan['selected']) == set(wrong['tests'])


@pytest.mark.parametrize('field', ['input.case.1', 'runtime', 'render'])
def test_known_report_error_is_reconciled_with_mandatory_full_retest(scope, field):
    _, _, _, measured, cat, old, prior = scope
    reported = snapshot({**measured['snapshot']['values'], field: digest('incorrect report')})
    guard = covered_guard(measured, reported, cat)
    assert guard['reconciled'] and guard['coverage']['complete'] and guard['requires_full_retest']
    assert guard['conflicts'] == [field] and guard['unknown_report_fields'] == []
    plan = plan_selection(old, guard['effective_snapshot'], cat, prior)
    assert plan['coverage_complete'] and not plan['inherited']
    assert set(plan['selected']) == set(cat['tests'])
    assert validate_guard(guard) == guard


def test_omitted_known_field_and_truly_unknown_field_are_distinct(scope):
    _, _, _, measured, cat, old, prior = scope
    values = dict(measured['snapshot']['values'])
    del values['input.case.1']
    assert covered_guard(measured, snapshot(values), cat)['reconciled']
    values['unregistered.extension'] = digest('unknown influence')
    guard = covered_guard(measured, snapshot(values), cat)
    plan = plan_selection(old, guard['effective_snapshot'], cat, prior)
    assert not guard['reconciled'] and guard['unknown_report_fields'] == ['unregistered.extension']
    assert not plan['coverage_complete'] and not plan['inherited']


def test_actual_hidden_bytes_are_caught_by_fresh_execution(scope):
    _, bound, values, old_measurement, cat, old, prior = scope
    (bound.path_for('case.1') / FILES[-1]).write_bytes(b'fault')
    measured = bound.measure(values)
    guard = covered_guard(measured, old_measurement['snapshot'], cat)
    def execute(t):
        bad = t != 'render' and (bound.path_for(t) / FILES[-1]).read_bytes() == b'fault'
        return {'verdict': 'rejected' if bad else 'qualified', 'fixture_only': True}
    trial = measure_trial(old, guard['effective_snapshot'], cat, prior, execute, lambda: bound.measure(values),
                          guard_factory=lambda: guard)
    assert trial['comparison']['caught_rejections'] == ['case.1']
    assert trial['comparison']['missed_rejections'] == []
    assert trial['comparison']['dependency_coverage_complete']
    assert not trial['plan']['inherited']


def test_guard_cannot_borrow_another_catalog_or_fabricate_coverage(scope):
    _, bound, values, measured, cat, old, prior = scope
    guard = baseline_guard(measured, cat)
    other = catalog(cat['tests'], review_id=digest('different review'))
    with pytest.raises(ValueError, match='catalog differs'):
        measure_trial(old, old, other, prior, lambda t: {'verdict': 'qualified'}, lambda: bound.measure(values),
                      guard_factory=lambda: guard)
    tampered = deepcopy(guard)
    tampered['coverage']['registry']['tests']['case.1']['dependencies'] = ['input.case.0']
    tampered['guard_id'] = digest({k:v for k,v in tampered.items() if k != 'guard_id'})
    with pytest.raises(ValueError, match='guard differs'): validate_guard(tampered)


def test_execution_case_must_match_owned_descriptor(scope):
    cases, bound, _, _, _, _, _ = scope
    assert bound.path_for_case(cases[1]) == bound.path_for('case.1')
    changed = cases[1].model_copy(update={'prefix': (9,)})
    with pytest.raises(ValueError, match='Execution case differs'): bound.path_for_case(changed)


def test_batch_observation_validation_preserves_wire_ids_and_ownership(scope):
    _, _, _, _, cat, old, _ = scope
    results = {t: {'verdict': 'qualified', 'data': [1,2]} for t in cat['tests']}
    args = dict(run_id='run', executed_at_utc='2026-12-07T00:00:00Z')
    batch = observations(cat, old, results, **args)
    assert batch == [observation(cat, old, t, verdict=results[t]['verdict'], result_id=digest(results[t]), **args)
                     for t in sorted(results)]
    original = deepcopy(batch)
    results['case.1']['data'].append(3)
    cat['tests']['case.1']['dependencies'] = ['input.case.0']
    old['values']['runtime'] = digest('changed')
    assert batch == original
    with pytest.raises(ValueError): observations(cat, old, results, **args)
