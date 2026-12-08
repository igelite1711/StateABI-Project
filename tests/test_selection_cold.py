"""v6 cold-process records are checked without running workers or models here."""
from copy import deepcopy

import pytest

from stateabi.canonical import digest
from stateabi.selection_cold import (BRANCHES, JOB_VERSION, PROCESS_VERSION,
    WORKER_VERSION, _expected_files, _peak_summary, _verify_payload,
    cold_research_gate, validate_cold_setup, validate_job,
    validate_process_record, validate_worker_summary)
from stateabi.selection_protocol import COLD_VERSION, make_design, scenarios_for


def clock(n):
    return {'wall_ns': n, 'cpu_ns': n}


N = 5
DESIGN = make_design(2, 2, N, version=COLD_VERSION, case_pool='mechanics')
FAMILIES = scenarios_for(COLD_VERSION)['holdout']


def family_summary(full=1000, selected=400):
    paired = [{'full': clock(full), 'selected': clock(selected)} for _ in range(N)]
    cost = {branch: {name: {'total': sum(p[branch][name] for p in paired)}
                     for name in ('wall_ns', 'cpu_ns')} for branch in BRANCHES}
    return {'repetitions': N, 'paired_costs': paired, 'cost': cost,
            'missed_nonpasses': 0, 'disagreements': 0,
            'incomplete_or_unknown_trials': 0, 'missed_rejections': 0,
            'unclear_tests': 0, 'unresolved_dependency_trials': 0,
            'expected_oracle_outcomes_met': True, 'cost_denominator_available': True,
            'full_rejections': 0, 'caught_rejections': 0}


def families_fixture():
    families = {name: family_summary() for name in FAMILIES}
    families['kv_swap']['full_rejections'] = N
    families['kv_swap']['caught_rejections'] = N
    return families


def process_record(*, branch='full', repeat=0):
    return {'version': PROCESS_VERSION, 'branch': branch, 'split': 'holdout',
            'repeat': repeat, 'command': ['python', '-m', 'stateabi.selection_cold'],
            'started_utc': '2026-12-08T10:00:00Z', 'ended_utc': '2026-12-08T10:00:01Z',
            'wall_ns': 100, 'exit_code': 0,
            'worker_summary_digest': digest({'summary': branch, 'repeat': repeat}),
            'peak_bytes': 123, 'qualification_authority': False}


def setup_fixture(*, review=False):
    zero = clock(0)
    setup = {'version': COLD_VERSION, 'design_id': digest(DESIGN), 'common_startup': zero,
             'review': {}, 'review_wall_ns': {'full': 0, 'selected': 0} if review else {},
             'splits': {split: {'common_fixtures': zero, 'selected_baseline': zero,
                                'scenarios': {name: zero for name in scenarios_for(COLD_VERSION)[split]}}
                        for split in ('development', 'holdout')},
             'warmup_process': {branch: process_record(branch=branch) for branch in BRANCHES},
             'process_samples': {branch: [process_record(branch=branch, repeat=i)
                                          for i in range(1, N + 1)] for branch in BRANCHES}}
    for branch in BRANCHES:
        setup['process_samples'][branch] = [dict(record, wall_ns=100 + i, peak_bytes=200 + i)
                                            for i, record in enumerate(setup['process_samples'][branch], 1)]
        for record in setup['process_samples'][branch]:
            record['worker_summary_digest'] = digest({'summary': branch, 'repeat': record['repeat']})
    return setup


def timing_setup():
    zero = clock(0)
    setup = setup_fixture(review=True)
    setup['common_startup'] = zero
    for branch, base in (('full', 2100), ('selected', 100)):
        for i, record in enumerate(setup['process_samples'][branch]):
            record['wall_ns'] = base + i
        setup['warmup_process'][branch]['wall_ns'] = 10
    return setup


def test_gate_charges_selected_baseline_to_selected_only():
    families, setup = families_fixture(), timing_setup()
    clean = cold_research_gate(families, setup)
    assert clean['h2_supported_in_study'] is True
    assert clean['full_wall_ns_total'] == 5 * 10 + sum(range(2100, 2105))
    assert clean['selected_wall_ns_total'] == 5 * 10 + sum(range(100, 105))
    setup['splits']['holdout']['selected_baseline'] = clock(1000)
    charged = cold_research_gate(families, setup)
    assert charged['full_wall_ns_total'] == clean['full_wall_ns_total']
    assert charged['selected_wall_ns_total'] == clean['selected_wall_ns_total'] + 5 * 1000
    assert charged['h2_supported_in_study'] is True
    setup['splits']['holdout']['selected_baseline'] = clock(3000)
    assert cold_research_gate(families, setup)['h2_supported_in_study'] is False


def test_unknown_review_cost_or_setup_cannot_support_h2():
    families, setup = families_fixture(), timing_setup()
    setup['review_wall_ns'] = {}
    actual = cold_research_gate(families, setup)
    assert actual['h2_supported_in_study'] is False and actual['review_cost_known'] is False
    assert cold_research_gate(families, None)['h2_supported_in_study'] is False
    assert cold_research_gate(families, setup, version='selection-reference-study.v4')['h2_supported_in_study'] is False


def test_gate_uses_every_frozen_scenario_and_recomputes_paired_totals():
    families, setup = families_fixture(), timing_setup()
    for name in ('observer_omission', 'unknown_field', 'thread_change_fault'):
        changed = deepcopy(families)
        del changed[name]
        assert cold_research_gate(changed, setup)['h2_supported_in_study'] is False
    changed = deepcopy(families)
    changed['kv_swap']['full_rejections'] = 0
    assert cold_research_gate(changed, setup)['h2_supported_in_study'] is False
    changed = deepcopy(families)
    changed['kv_swap']['unresolved_dependency_trials'] = 1
    actual = cold_research_gate(changed, setup)
    assert actual['h2_supported_in_study'] is False and actual['no_observed_misses_and_complete'] is False
    changed = deepcopy(families)
    changed['kv_swap']['cost']['full']['wall_ns']['total'] += 1
    with pytest.raises(ValueError):
        cold_research_gate(changed, setup)


def test_peak_summary_reports_isolated_process_lifetime_peaks():
    actual = _peak_summary(setup_fixture())
    assert actual['full']['samples'] == list(range(201, 206))
    assert actual['full']['median'] == 203
    assert actual['selected']['warmup'] == 123
    assert actual['selected']['scope'] == 'worker process lifetime peak working set'


def test_job_scope_is_closed_over_frozen_families_design_and_hashes(tmp_path):
    job = {'version': JOB_VERSION, 'campaign': str(tmp_path), 'split': 'holdout',
           'repeat': 0, 'branch': 'full', 'families': list(FAMILIES),
           'design_id': digest(DESIGN), 'harness_digest': digest('harness'),
           'reservation_id': digest('reservation'), 'freeze_id': digest('freeze'),
           'dependency_lock': '', 'repetitions': N}
    assert validate_job(job) == job
    for key, value in (('version', 'selection-cold-job.v0'), ('branch', 'both'),
                       ('families', list(FAMILIES)[:-1]), ('repeat', True),
                       ('repetitions', 4), ('design_id', 'sha256:' + 'x' * 64),
                       ('dependency_lock', None)):
        changed = deepcopy(job)
        changed[key] = value
        with pytest.raises(ValueError):
            validate_job(changed)
    with pytest.raises(ValueError):
        validate_job({k: v for k, v in job.items() if k != 'freeze_id'})


def test_worker_summary_binds_its_job_families_and_nonqualification(tmp_path):
    job = {'version': JOB_VERSION, 'campaign': str(tmp_path), 'split': 'holdout',
           'repeat': 0, 'branch': 'full', 'families': list(FAMILIES),
           'design_id': digest(DESIGN), 'harness_digest': digest('harness'),
           'reservation_id': digest('reservation'), 'freeze_id': digest('freeze'),
           'dependency_lock': '', 'repetitions': N}
    zero = clock(0)
    summary = {'version': WORKER_VERSION, 'job_id': digest(job), 'split': 'holdout',
               'repeat': 0, 'branch': 'full', 'families': list(FAMILIES),
               'cold_setup': zero, 'timings': {group: {name: zero for name in FAMILIES}
                                               for group in ('scenario_setup', 'planning', 'branch')},
               'process_total': clock(10), 'process_lifetime_peak_bytes': 123,
               'branch_outputs': {name: digest(name) for name in FAMILIES},
               'qualification_authority': False}
    assert validate_worker_summary(summary, job=job, families=FAMILIES) == summary
    for key, value in (('job_id', digest('other job')), ('branch', 'selected'),
                       ('repeat', 1), ('process_lifetime_peak_bytes', 0),
                       ('qualification_authority', True)):
        changed = deepcopy(summary)
        changed[key] = value
        with pytest.raises(ValueError):
            validate_worker_summary(changed, job=job, families=FAMILIES)
    changed = deepcopy(summary)
    changed['timings']['branch'].pop(next(iter(FAMILIES)))
    with pytest.raises(ValueError):
        validate_worker_summary(changed, job=job, families=FAMILIES)


def test_process_record_requires_positive_wall_peak_and_zero_exit():
    record = process_record()
    assert validate_process_record(record, branch='full', repeat=0) == record
    for key, value in (('peak_bytes', 0), ('wall_ns', 0), ('exit_code', 1),
                       ('qualification_authority', True), ('branch', 'selected'),
                       ('repeat', 1), ('worker_summary_digest', 'sha256:' + 'x' * 64)):
        changed = deepcopy(record)
        changed[key] = value
        with pytest.raises(ValueError):
            validate_process_record(changed, branch='full', repeat=0)
    changed = deepcopy(record)
    changed['started_utc'] = '2026-12-08T10:00:00'
    with pytest.raises(ValueError):
        validate_process_record(changed, branch='full', repeat=0)


def test_cold_setup_requires_both_splits_reviews_and_exact_process_samples():
    setup = setup_fixture()
    assert validate_cold_setup(setup, DESIGN) == setup
    for mutate in (
        lambda d: d.update(design_id=digest('other design')),
        lambda d: d.update(version='selection-reference-study.v5'),
        lambda d: d['splits'].pop('development'),
        lambda d: d['splits']['development']['scenarios'].pop('invalid_prior'),
        lambda d: d['process_samples']['full'].pop(),
        lambda d: d['process_samples']['selected'][0].update(repeat=2),
        lambda d: d['warmup_process']['full'].update(peak_bytes=0),
        lambda d: d.update(review_wall_ns={'full': 0}),
    ):
        changed = deepcopy(setup)
        mutate(changed)
        with pytest.raises(ValueError):
            validate_cold_setup(changed, DESIGN)


def test_expected_file_set_is_exact_and_excludes_logs_and_artifact_caches():
    names = _expected_files(DESIGN)
    assert len(names) == 272
    assert {'design.json', 'producer.json', 'freeze.json', 'setup.json', 'result.json',
            'holdout-reservation.json', 'development/baseline.json', 'holdout/baseline.json',
            'holdout/0.full.job.json', 'holdout/5.selected.worker.json',
            'holdout/5.selected.process.json'} <= names
    assert not any(name.endswith(('.log', '.safetensors')) for name in names)
    assert not any('.artifact/' in name or name.startswith('development/development.') for name in names)


def test_payload_verification_rejects_unbound_or_extra_results():
    result = {'verdict': 'qualified', 'reason': 'OK'}
    payload = {'results': {'case': result},
               'observations': [{'test_id': 'case', 'result_id': digest(result),
                                 'verdict': 'qualified'}]}
    assert _verify_payload(payload, selected=False, guard=None) is payload
    selected = {**payload, 'bundle': {}, 'input_guard': {'guard': 1}}
    assert _verify_payload(selected, selected=True, guard={'guard': 1}) is selected
    changed = deepcopy(payload)
    changed['results']['case']['reason'] = 'changed'
    with pytest.raises(ValueError):
        _verify_payload(changed, selected=False, guard=None)
    changed = deepcopy(payload)
    changed['observations'].append({'test_id': 'extra', 'result_id': digest('x'), 'verdict': 'qualified'})
    with pytest.raises(ValueError):
        _verify_payload(changed, selected=False, guard=None)
    changed = deepcopy(selected)
    changed['input_guard'] = {'guard': 2}
    with pytest.raises(ValueError):
        _verify_payload(changed, selected=True, guard={'guard': 1})
