"""T10 v8: bounded identity reuse, batched validation and case-local stopping.

All scenarios, clean controls, required cases and v6 cost allocation remain.
Both arms receive the same stopping and shared-validation optimizations.
Fresh runtime-byte measurements bracket each process/split; no persistent
identity cache. Partial rejected traces are explicitly labelled. No admission.
"""
from datetime import datetime, timezone
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import uuid

import torch

from .benchmark import process_peak_working_set
from .canonical import canonical_bytes, digest, strict_loads
from .fingerprint import execution_profile, fingerprint_producer
from .policy import validate_policy
from .qualification import harness_digest
from .reference import TinyTransformer
from .reproduce import _read
from .schemas import EnvironmentFingerprint, Policy
from .selection import (VERSION, _own, _keys, assemble, catalog, compare_full,
                        observations, plan_selection, snapshot, validate_catalog,
                        validate_observation, validate_observations, validate_snapshot)
from .selection_coverage import FIELD, baseline_guard, covered_guard
from .selection_guard import BoundInputs, validate_guard, validate_measurement
from .selection_protocol import (V8_DESIGN as COLD_DESIGN, V8_VERSION as COLD_VERSION,
                                 expected_outcomes, make_design, scenarios_for,
                                 validate_design)
from .selection_reference import bound_measurement
from .selection_runtime import complete_result, thread_transition, validate_scope
from .selection_study import measure_trial, summarize
from .study import change_cache, file_fault, make_policy, probe as _probe, write_cache, write_new


def probe(*args, **kwargs):
    """V8 only; legacy callers retain the complete candidate trace."""
    return _probe(*args, **kwargs, stop_on_failure=True)


def _execution_plan(branch, state, cat):
    if branch == 'full':
        return None
    if branch != 'selected':
        raise ValueError('Unknown comparison arm')
    return plan_selection(state['old'], state['new'], cat, state['prior'])


def _validate_probe_result(result, descriptor, policy):
    """Partial rejection can never masquerade as complete qualification."""
    if (result.get('probe_protocol') != 'reference.study.probe.v3'
            or result.get('evaluation_mode') != 'confirmed-numeric-failure.v1'
            or result.get('test_id') != descriptor['test_id']):
        raise ValueError('Probe protocol or case binding differs')
    steps = descriptor['steps']
    if (type(result.get('expected_steps')) is not int or result['expected_steps'] != steps
            or type(result.get('compared_steps')) is not int
            or not 0 <= result['compared_steps'] <= steps
            or type(result.get('uncompared_steps')) is not int
            or result['uncompared_steps'] != steps - result['compared_steps']
            or type(result.get('stopped_after_failure')) is not bool):
        raise ValueError('Incomplete or contradictory probe trace')
    if result.get('clean_controls_valid') is True:
        if (type(result.get('clean_runs')) is not int
                or result['clean_runs'] != policy.clean_repeat_count * steps):
            raise ValueError('Clean controls were skipped')
    if result['stopped_after_failure']:
        from .policy import metrics_pass
        from .schemas import EvidenceMetrics
        metrics = EvidenceMetrics.model_validate(result.get('metrics'))
        if (result.get('verdict') != 'rejected' or result.get('reason') != 'E_NUMERIC'
                or result.get('clean_controls_valid') is not True
                or result.get('metadata_passed') is not True
                or result.get('import_proven') is not False
                or not 0 < result['compared_steps'] < steps
                or type(result.get('first_failing_step')) is not int
                or result['first_failing_step'] != result['compared_steps']
                or any(type(result.get(k)) is not int for k in
                       ('candidate_full_calls', 'candidate_step_calls', 'cached_steps'))
                or result.get('candidate_full_calls') != 0
                or result.get('candidate_step_calls') != result['compared_steps']
                or result.get('cached_steps') != result['compared_steps']
                or metrics_pass(policy, metrics)):
            raise ValueError('Unproved or mislabeled early rejection')
    if result.get('verdict') == 'qualified':
        if result['stopped_after_failure'] or not complete_result(result, policy, steps):
            raise ValueError('Incomplete qualified trace')


def _recheck_identities(model, producer, thread_identity, dependency_lock):
    """Fresh byte measurements after the batch; failure prevents completion."""
    previous = torch.get_num_threads()
    try:
        thread_id = ''
        if thread_identity is not None:
            torch.set_num_threads(2)
            actual = fingerprint_producer(model, dependency_lock=dependency_lock)
            if actual != thread_identity:
                raise ValueError('Thread candidate identity drifted during batch')
            thread_id = actual.fingerprint_id
        torch.set_num_threads(1)
        actual = fingerprint_producer(model, dependency_lock=dependency_lock)
        if actual != producer:
            raise ValueError('Producer identity drifted during batch')
        return {'source_id': actual.fingerprint_id, 'thread_id': thread_id}
    finally:
        torch.set_num_threads(previous)


def _validate_recheck(value, *, require_thread=True):
    _keys(value, ('source_id', 'thread_id'))
    _digest(value['source_id'])
    if require_thread or value['thread_id']:
        _digest(value['thread_id'])
    elif value['thread_id'] != '':
        raise ValueError('Invalid absent thread identity')
    return _own(value)


def _check_recheck_binding(value, producer, transition=None):
    _validate_recheck(value, require_thread=transition is not None)
    thread_id = '' if transition is None else transition['candidate']['fingerprint_id']
    if value != {'source_id': producer['fingerprint_id'], 'thread_id': thread_id}:
        raise ValueError('Identity recheck does not bind the recorded scope')


JOB_VERSION = 'selection-cold-job.v3'
WORKER_VERSION = 'selection-cold-worker.v3'
PROCESS_VERSION = 'selection-cold-process.v3'
BRANCHES = ('full', 'selected')
COLD_ACTIONS = ('value_shift', 'roundtrip', 'swap_kv', 'swap_layers',
                'hidden_swap_heads', 'threads_fault', 'truncated')


def _read_json(path, limit=8 * 1024 * 1024):
    return strict_loads(_read(path, limit).decode('utf-8'))


def _digest(value):
    if type(value) is not str or not __import__('re').fullmatch(r'sha256:[0-9a-f]{64}', value):
        raise ValueError('Invalid content identity')
    return value


def _stamp():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _clock(start):
    return {'wall_ns': time.perf_counter_ns() - start[0],
            'cpu_ns': time.process_time_ns() - start[1]}


def _start():
    return time.perf_counter_ns(), time.process_time_ns()


def _validate_clock(value):
    _keys(value, ('wall_ns', 'cpu_ns'))
    if any(type(v) is not int or v < 0 for v in value.values()):
        raise ValueError('Invalid measured clock')
    return _own(value)


def reviewed_catalog_v8(cases):
    tests = {c.test_id: {'definition_id': digest({'probe': 'reference.study.probe.v3',
                 'case': c.descriptor().model_dump(mode='json')}),
                 'dependencies': [FIELD, 'input.' + c.test_id], 'mandatory': index == 0}
             for index, c in enumerate(cases)}
    tests['render'] = {'definition_id': digest({'render': 'canonical-summary-option.v1'}),
                       'dependencies': [FIELD, 'render'], 'mandatory': False}
    return catalog(tests, review_id=digest({'design': COLD_DESIGN, 'dependency_rule':
        'all executable/scope fields shared; payload bytes and case descriptor per test; render option isolated'}))


def _baseline_paths(directory, cases):
    return {case.test_id: directory / case.test_id for case in cases}


def _active_paths(directory, cases, family, action):
    paths = _baseline_paths(directory, cases)
    if action in COLD_ACTIONS:
        paths[cases[-1].test_id] = directory / (family + '.artifact')
    return paths


def _case_descriptors(cases):
    return [c.descriptor().model_dump(mode='json') for c in cases]


def _verify_catalog(cat, descriptors):
    if type(descriptors) is not list or not 1 <= len(descriptors) <= 64:
        raise ValueError('Invalid case descriptor list')
    if {d['test_id'] for d in descriptors} != set(cat['tests']) - {'render'}:
        raise ValueError('Catalog/case coverage differs')
    for descriptor in descriptors:
        _keys(descriptor, ('test_id', 'prefix_digest', 'prefix_length', 'continuation_digest', 'steps', 'protocol'))
        expected = digest({'probe': 'reference.study.probe.v3', 'case': descriptor})
        if cat['tests'][descriptor['test_id']]['definition_id'] != expected:
            raise ValueError('Case definition differs from reviewed catalog')


def _load_split(root, split):
    baseline = _read_json(root / split / 'baseline.json')
    _keys(baseline, ('snapshot', 'catalog', 'prior', 'results', 'policy', 'measurement',
                     'guard', 'case_descriptors'))
    old = validate_snapshot(baseline['snapshot'])
    cat = validate_catalog(baseline['catalog'])
    measurement = validate_measurement(baseline['measurement'])
    guard = validate_guard(baseline['guard'])
    if baseline_guard(measurement, cat) != guard or guard['effective_snapshot'] != old:
        raise ValueError('Baseline guard differs from measured inputs')
    _verify_catalog(cat, baseline['case_descriptors'])
    if set(baseline['results']) != set(cat['tests']) or len(baseline['prior']) != len(cat['tests']):
        raise ValueError('Incomplete baseline')
    seen = set()
    for item in validate_observations(baseline['prior'], cat, old):
        test_id = item['test_id']
        if (test_id in seen or item['verdict'] != 'qualified'
                or item['result_id'] != digest(baseline['results'][test_id])
                or baseline['results'][test_id]['verdict'] != 'qualified'):
            raise ValueError('Invalid baseline result binding')
        seen.add(test_id)
    policy = validate_policy(Policy.model_validate(baseline['policy']))
    for descriptor in baseline['case_descriptors']:
        _validate_probe_result(baseline['results'][descriptor['test_id']], descriptor, policy)
    return baseline, old, cat, measurement, guard, policy


def _load_context(root, split, family):
    context = _read_json(root / split / (family + '.context.json'))
    _keys(context, ('snapshot', 'prior', 'guard', 'transition'))
    new = validate_snapshot(context['snapshot'])
    guard = validate_guard(context['guard'])
    if guard['effective_snapshot'] != new:
        raise ValueError('Scenario guard differs from its snapshot')
    return context, new, guard


def _validate_prior(prior, baseline_prior, cat, old, family):
    expected = _own(baseline_prior)
    if family == 'invalid_prior':
        expected[-1]['result_id'] = digest('corrupt prior seal')
    if prior != expected:
        raise ValueError('Scenario rewrote original provenance')
    if family == 'invalid_prior':
        return _own(prior)
    return validate_observations(prior, cat, old)


def _scenario_state(model, producer, source_execution, dependency_lock, baseline,
                    context, family, action, cases, cat, policy, directory,
                    *, thread_identity=None, thread_transition_value=None,
                    make_plan=True):
    """Rebuild one frozen scenario in this process and verify every binding."""
    old = validate_snapshot(baseline['snapshot'])
    prior = _own(context['prior'])
    _validate_prior(prior, baseline['prior'], cat, old, family)
    new = validate_snapshot(context['snapshot'])
    guard = validate_guard(context['guard'])
    transition = context.get('transition', {})
    if transition:
        transition = validate_scope(transition, new['values'], policy.policy_id)
    mode = 'pretty' if action == 'render' else 'compact'
    descriptors = baseline['case_descriptors']
    active_inputs = BoundInputs(descriptors, _active_paths(directory, cases, family, action))
    identity = producer
    if action in ('threads', 'threads_fault'):
        if thread_identity is None or thread_transition_value is None:
            raise ValueError('Cold worker lacks its reviewed thread candidate')
        if thread_transition_value != transition:
            raise ValueError('Cold process transition differs from the reviewed candidate')
        identity = thread_identity
        if identity.model_dump(mode='json') != transition['candidate']:
            raise ValueError('Cold process measured a different thread-change candidate')
    measured = bound_measurement(producer, active_inputs, policy, identity,
                                 render_mode=mode, transition=transition or None)
    guarded = covered_guard(measured, guard['reported'], cat)
    if guarded != guard:
        raise ValueError('Cold process measured different scenario inputs')
    by_id = {c.test_id: c for c in cases}

    def inspect():
        return bound_measurement(producer, active_inputs, policy, identity,
                                 render_mode=mode, transition=transition or None)

    def execute(test_id):
        if test_id == 'render':
            text = json.dumps({'scope': 'selection-research'}, sort_keys=True,
                              indent=2 if mode == 'pretty' else None)
            return {'verdict': 'qualified', 'reason': 'OK', 'render_digest': digest(text)}
        return probe(model, active_inputs.path_for_case(by_id[test_id]), by_id[test_id],
                     identity, policy, transition=transition or None)

    plan = plan_selection(old, new, cat, prior) if make_plan else None
    return {'old': old, 'new': new, 'prior': prior, 'guard': guard, 'transition': transition,
            'plan': plan, 'execute': execute, 'inspect': inspect,
            'expected_measurement': guard['measurement']}


def _verify_worker_scope(model, producer, source_execution, dependency_lock, root, design,
                         code_id, reservation_id, freeze_id):
    if design.get('version') != COLD_VERSION:
        raise ValueError('Cold worker requires the v8 design')
    if harness_digest() != code_id:
        raise ValueError('Cold worker source changed before execution')
    if digest(_read_json(root / 'holdout-reservation.json')) != reservation_id:
        raise ValueError('Cold worker reservation differs')
    if digest(_read_json(root / 'freeze.json')) != freeze_id:
        raise ValueError('Cold worker freeze differs')
    frozen_producer = _read_json(root / 'producer.json')
    if producer.model_dump(mode='json') != frozen_producer:
        raise ValueError('Cold worker measured a different producer identity')
    if digest(source_execution) != producer.execution_digest:
        raise ValueError('Cold worker execution profile differs')


def _worker_entry(job_path, out_path):
    entry = _start()
    job = _read_json(job_path, 1024 * 1024)
    _keys(job, ('version', 'campaign', 'split', 'repeat', 'branch', 'families',
                'design_id', 'harness_digest', 'reservation_id', 'freeze_id',
                'dependency_lock', 'repetitions'))
    if job['version'] != JOB_VERSION or job['split'] != 'holdout':
        raise ValueError('Unsupported cold worker job')
    if job['branch'] not in BRANCHES or type(job['repeat']) is not int or job['repeat'] < 0:
        raise ValueError('Invalid cold worker arm/repeat')
    root = Path(job['campaign']).absolute()
    if root.resolve() != root or not root.is_dir():
        raise ValueError('Cold worker campaign must be a real local directory')
    design = _read_json(root / 'design.json')
    if design.get('version') != COLD_VERSION or digest(design) != job['design_id']:
        raise ValueError('Cold worker design differs')
    families = scenarios_for(COLD_VERSION)['holdout']
    if job['families'] != list(families):
        raise ValueError('Cold worker family coverage differs')
    design = make_design(design['development_count'], design['holdout_count'],
                         design['repetitions'], version=COLD_VERSION,
                         case_pool=design.get('case_pool', 'native'))
    lock = None if not job['dependency_lock'] else Path(job['dependency_lock'])
    previous_threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        model = TinyTransformer(COLD_DESIGN['model_seed'])
        producer = fingerprint_producer(model, dependency_lock=lock)
        source_execution = execution_profile()
        _verify_worker_scope(model, producer, source_execution, lock, root, design,
                             job['harness_digest'], job['reservation_id'], job['freeze_id'])
        split_cases = _holdout_cases(design)
        baseline, old, cat, _, _, policy = _load_split(root, 'holdout')
        if [c.descriptor().model_dump(mode='json') for c in split_cases] != baseline['case_descriptors']:
            raise ValueError('Cold worker cases differ from the frozen baseline')
        cold_setup = _clock(entry)
        timings = {'scenario_setup': {}, 'planning': {}, 'branch': {}}
        outputs = {}
        run_id = str(uuid.uuid4())
        timestamp = _stamp()
        # Measure the reviewed threads-1-to-2 candidate once. Both thread
        # scenarios use the same candidate identity and transition contract.
        torch.set_num_threads(2)
        thread_identity = fingerprint_producer(model, dependency_lock=lock)
        thread_transition_value = thread_transition(
            producer, thread_identity, source_execution, execution_profile(),
            policy.policy_id)
        torch.set_num_threads(1)
        for family in families:
            action = families[family]['action']
            torch.set_num_threads(2 if action in ('threads', 'threads_fault') else 1)
            scenario_start = _start()
            context, new, guard = _load_context(root, 'holdout', family)
            state = _scenario_state(model, producer, source_execution, lock, baseline,
                                    context, family, action, split_cases, cat, policy,
                                    root / 'holdout',
                                    thread_identity=thread_identity,
                                    thread_transition_value=thread_transition_value,
                                    make_plan=False)
            timings['scenario_setup'][family] = _clock(scenario_start)
            plan_start = _start()
            # Full retesting needs no selection plan. Charge real planning
            # only to the selected arm, within its own cold process.
            plan = _execution_plan(job['branch'], state, cat)
            timings['planning'][family] = _clock(plan_start)
            if job['branch'] == 'full':
                tests = sorted(cat['tests'])
            else:
                tests = plan['selected']
            branch_start = _start()
            if state['inspect']() != state['expected_measurement']:
                raise ValueError('Candidate changed before cold branch')
            results = {}
            for test_id in tests:
                result = _own(state['execute'](test_id))
                if type(result) is not dict or 'verdict' not in result:
                    raise ValueError('Cold worker callback did not return a measured verdict')
                results[test_id] = result
            records = observations(cat, state['new'], results, run_id=run_id,
                                   executed_at_utc=timestamp)
            payload = {'results': results, 'observations': records}
            if job['branch'] == 'selected':
                payload['bundle'] = assemble(plan, state['old'], state['new'], cat,
                                             state['prior'], records, run_id=run_id)
                payload['input_guard'] = guard
            if state['inspect']() != state['expected_measurement']:
                raise ValueError('Candidate changed during cold branch')
            name = f'{family}.{job["repeat"]}.{job["branch"]}.json'
            write_new(root / 'holdout' / name, payload)
            outputs[family] = digest(payload)
            timings['branch'][family] = _clock(branch_start)
        identity_recheck = _recheck_identities(model, producer, thread_identity, lock)
        process_total = _clock(entry)
        summary = {'version': WORKER_VERSION, 'job_id': digest(job),
                   'split': 'holdout', 'repeat': job['repeat'], 'branch': job['branch'],
                   'families': list(families), 'cold_setup': cold_setup,
                   'timings': timings, 'process_total': process_total,
                   'process_lifetime_peak_bytes': process_peak_working_set(),
                   'branch_outputs': outputs, 'identity_recheck': identity_recheck,
                   'qualification_authority': False}
        write_new(out_path, summary)
        return 0
    finally:
        torch.set_num_threads(previous_threads)


def _holdout_cases(design):
    from .selection_reference import cases_for
    development = cases_for('development', design['development_count'],
                            version=COLD_VERSION, case_pool=design.get('case_pool', 'native'))
    return cases_for('holdout', design['holdout_count'],
                     excluded=[c.prefix for c in development], version=COLD_VERSION,
                     case_pool=design.get('case_pool', 'native'))


def validate_job(value):
    _keys(value, ('version', 'campaign', 'split', 'repeat', 'branch', 'families',
                  'design_id', 'harness_digest', 'reservation_id', 'freeze_id',
                  'dependency_lock', 'repetitions'))
    if value['version'] != JOB_VERSION or value['split'] != 'holdout':
        raise ValueError('Unsupported cold job')
    if value['branch'] not in BRANCHES or type(value['repeat']) is not int or value['repeat'] < 0:
        raise ValueError('Invalid cold job arm/repeat')
    if value['families'] != list(scenarios_for(COLD_VERSION)['holdout']):
        raise ValueError('Cold job family coverage differs')
    for key in ('design_id', 'harness_digest', 'reservation_id', 'freeze_id'):
        _digest(value[key])
    if type(value['dependency_lock']) is not str:
        raise ValueError('Cold job dependency lock must be encoded as text')
    if type(value['repetitions']) is not int or not 5 <= value['repetitions'] <= 20:
        raise ValueError('Invalid cold job repetitions')
    return _own(value)


def validate_worker_summary(value, *, job, families):
    _keys(value, ('version', 'job_id', 'split', 'repeat', 'branch', 'families',
                  'cold_setup', 'timings', 'process_total',
                  'process_lifetime_peak_bytes', 'branch_outputs', 'identity_recheck',
                  'qualification_authority'))
    if value['version'] != WORKER_VERSION or value['job_id'] != digest(job):
        raise ValueError('Cold worker summary belongs to another job')
    if (value['split'] != 'holdout' or value['repeat'] != job['repeat']
            or value['branch'] != job['branch'] or value['families'] != list(families)):
        raise ValueError('Cold worker summary scope differs')
    _validate_clock(value['cold_setup'])
    _validate_clock(value['process_total'])
    _validate_recheck(value['identity_recheck'])
    _keys(value['timings'], ('scenario_setup', 'planning', 'branch'))
    for group in ('scenario_setup', 'planning', 'branch'):
        _keys(value['timings'][group], families)
        for cost in value['timings'][group].values():
            _validate_clock(cost)
    if type(value['process_lifetime_peak_bytes']) is not int or value['process_lifetime_peak_bytes'] <= 0:
        raise ValueError('Invalid cold worker peak memory')
    _keys(value['branch_outputs'], families)
    for name in value['branch_outputs'].values():
        _digest(name)
    if value['qualification_authority'] is not False:
        raise ValueError('Cold worker cannot issue qualification')
    return _own(value)


def validate_process_record(value, *, branch, repeat):
    _keys(value, ('version', 'branch', 'split', 'repeat', 'command', 'started_utc',
                  'ended_utc', 'wall_ns', 'exit_code', 'worker_summary_digest',
                  'peak_bytes', 'qualification_authority'))
    if (value['version'] != PROCESS_VERSION or value['branch'] != branch
            or value['split'] != 'holdout' or value['repeat'] != repeat):
        raise ValueError('Cold process record scope differs')
    if type(value['command']) is not list or not value['command'] or any(type(v) is not str for v in value['command']):
        raise ValueError('Invalid cold process command')
    if type(value['wall_ns']) is not int or value['wall_ns'] <= 0:
        raise ValueError('Invalid cold process wall time')
    if type(value['peak_bytes']) is not int or value['peak_bytes'] <= 0:
        raise ValueError('Invalid cold process peak memory')
    if value['exit_code'] != 0 or value['qualification_authority'] is not False:
        raise ValueError('Cold process did not complete successfully')
    _digest(value['worker_summary_digest'])
    for key in ('started_utc', 'ended_utc'):
        if type(value[key]) is not str or len(value[key]) != 20:
            raise ValueError('Invalid cold process timestamp')
    return _own(value)


def _validate_review(review, wall):
    if review == {} and wall == {}:
        return {}
    if set(review) != set(BRANCHES) or set(wall) != set(BRANCHES):
        raise ValueError('Supply both complete review records or neither')
    from .review import validate as validate_review
    records = {}
    for branch in BRANCHES:
        record = validate_review(review[branch])
        if record['arm'] != branch or record['duration_ns'] != wall[branch]:
            raise ValueError('Review record arm/duration differs')
        records[branch] = record
    return records


def validate_cold_setup(setup, design):
    _keys(setup, ('version', 'design_id', 'common_startup', 'splits', 'review',
                  'review_wall_ns', 'warmup_process', 'process_samples', 'identity_rechecks'))
    if setup['version'] != design['version'] or setup['design_id'] != digest(design):
        raise ValueError('Cold setup belongs to another design')
    _validate_clock(setup['common_startup'])
    _keys(setup['identity_rechecks'], ('development', 'holdout'))
    for split, entry in setup['identity_rechecks'].items():
        _keys(entry, ('identity', 'cost'))
        _validate_recheck(entry['identity'], require_thread=split == 'holdout')
        _validate_clock(entry['cost'])
        if any(entry['cost'][clock] > setup['splits'][split]['common_fixtures'][clock]
               for clock in ('wall_ns', 'cpu_ns')):
            raise ValueError('Identity verification is not included in common preparation')
    _keys(setup['splits'], ('development', 'holdout'))
    scenarios = scenarios_for(COLD_VERSION)
    for split, costs in setup['splits'].items():
        _keys(costs, ('common_fixtures', 'selected_baseline', 'scenarios'))
        _validate_clock(costs['common_fixtures'])
        _validate_clock(costs['selected_baseline'])
        _keys(costs['scenarios'], scenarios[split])
        for value in costs['scenarios'].values():
            _validate_clock(value)
    _validate_review(setup['review'], setup['review_wall_ns'])
    _keys(setup['warmup_process'], BRANCHES)
    for branch in BRANCHES:
        validate_process_record(setup['warmup_process'][branch], branch=branch, repeat=0)
    _keys(setup['process_samples'], BRANCHES)
    for branch in BRANCHES:
        records = setup['process_samples'][branch]
        if type(records) is not list or len(records) != design['repetitions']:
            raise ValueError('Invalid cold process sample count')
        for index, record in enumerate(records, start=1):
            validate_process_record(record, branch=branch, repeat=index)
    return _own(setup)


def cold_research_gate(families, setup, *, version=COLD_VERSION):
    """The v5 detection decision plus per-arm cold-process campaign costs."""
    if set(families) != set(scenarios_for(version)['holdout']):
        return {'h2_supported_in_study': False, 'retain_full_retest': True,
                'reason': 'exact frozen holdout scenarios required'}
    if setup is None:
        return {'h2_supported_in_study': False, 'retain_full_retest': True,
                'reason': 'cold setup costs unavailable'}
    repetitions = {v['repetitions'] for v in families.values()}
    if len(repetitions) != 1 or next(iter(repetitions)) < 5:
        raise ValueError('Mismatched/insufficient repetitions')
    n = next(iter(repetitions))
    for value in families.values():
        if len(value['paired_costs']) != n:
            raise ValueError('Missing paired cost observations')
        for branch in BRANCHES:
            for clock in ('wall_ns', 'cpu_ns'):
                from .selection_protocol import clock_cost
                if sum(clock_cost(t[branch])[clock] for t in value['paired_costs']) != value['cost'][branch][clock]['total']:
                    raise ValueError('Cost summary differs from paired observations')
    costs = setup['splits']['holdout']
    common = {clock: setup['common_startup'][clock] + costs['common_fixtures'][clock]
              + sum(c[clock] for c in costs['scenarios'].values()) for clock in ('wall_ns', 'cpu_ns')}
    review_known = bool(setup['review_wall_ns'])
    samples = {branch: [] for branch in BRANCHES}
    for index in range(n):
        for branch in BRANCHES:
            wall = common['wall_ns'] + setup['warmup_process'][branch]['wall_ns']
            wall += setup['process_samples'][branch][index]['wall_ns']
            if branch == 'selected':
                wall += costs['selected_baseline']['wall_ns']
            if review_known:
                wall += setup['review_wall_ns'][branch]
            samples[branch].append(wall)
    full, selected = sum(samples['full']), sum(samples['selected'])
    deltas = [a - b for a, b in zip(samples['full'], samples['selected'])]
    safe = all(v['missed_nonpasses'] == v['disagreements'] == v['incomplete_or_unknown_trials']
               == v['missed_rejections'] == v['unclear_tests'] == v['unresolved_dependency_trials'] == 0
               and v['expected_oracle_outcomes_met'] and v['cost_denominator_available']
               for v in families.values())
    tested = sum(v['full_rejections'] for v in families.values())
    caught = sum(v['caught_rejections'] for v in families.values())
    met = (safe and tested > 0 and review_known and full > 0
           and 10 * (full - selected) >= 3 * full and min(deltas) > 0)
    return {'h2_supported_in_study': met, 'no_observed_misses_and_complete': safe,
            'full_rejection_observations': tested, 'caught_rejection_observations': caught,
            'missed_rejection_observations': tested - caught,
            'unclear_observations': sum(v['unclear_tests'] for v in families.values()),
            'setup': setup, 'cold_campaign_wall_ns': samples,
            'full_wall_ns_total': full, 'selected_wall_ns_total': selected,
            'wall_delta_ns': full - selected, 'paired_wall_delta_ns': deltas,
            'wall_reduction_basis_points': 10000 * (full - selected) // full if full else 0,
            'faster_in_every_repetition': min(deltas) > 0,
            'required_reduction_percent': 30, 'retain_full_retest': not met,
            'cold_process_measurement': True, 'per_arm_isolated_peak_memory': True,
            'review_cost_known': review_known, 'qualification_authority': False}


def _peak_summary(setup):
    result = {}
    for branch in BRANCHES:
        warmup = setup['warmup_process'][branch]['peak_bytes']
        peaks = [record['peak_bytes'] for record in setup['process_samples'][branch]]
        result[branch] = {'samples': peaks, 'warmup': warmup,
                          'median': int(statistics.median(peaks)), 'max': max(peaks),
                          'unit': 'bytes',
                          'scope': 'worker process lifetime peak working set'}
    return result


def _process_record(branch, repeat, command, started, wall, summary, summary_digest):
    return {'version': PROCESS_VERSION, 'branch': branch, 'split': 'holdout',
            'repeat': repeat, 'command': command, 'started_utc': started,
            'ended_utc': _stamp(), 'wall_ns': wall, 'exit_code': 0,
            'worker_summary_digest': summary_digest,
            'peak_bytes': summary['process_lifetime_peak_bytes'],
            'qualification_authority': False}


def _verify_payload(payload, *, selected, guard, policy):
    _keys(payload, ('results', 'observations') + (('bundle', 'input_guard') if selected else ()))
    results, records = payload['results'], payload['observations']
    if (type(results) is not dict or type(records) is not list
            or any(type(item) is not dict for item in records)):
        raise ValueError('Invalid cold branch payload')
    if set(results) != {item.get('test_id') for item in records} or len(records) != len(results):
        raise ValueError('Cold branch result coverage differs')
    for item in records:
        test_id = item['test_id']
        result = results[test_id]
        if test_id != 'render':
            descriptor = guard['measurement']['inputs'][test_id]['case']
            _validate_probe_result(result, descriptor, policy)
        if digest(result) != item['result_id'] or result.get('verdict') != item['verdict']:
            raise ValueError('Cold worker result/provenance mismatch')
    if selected and payload['input_guard'] != guard:
        raise ValueError('Cold worker guard differs from its context')
    return payload


def run_campaign_v8(output, *, dependency_lock=None, development_count=32, holdout_count=64,
                    repetitions=5, progress=None, review_records=None, case_pool='native',
                    worker_timeout=3600):
    startup = _start()
    design = make_design(development_count, holdout_count, repetitions,
                         version=COLD_VERSION, case_pool=case_pool)
    review = {} if review_records is None else _validate_review(review_records,
        {branch: review_records[branch]['duration_ns'] for branch in BRANCHES})
    review_wall = {} if not review else {branch: review[branch]['duration_ns'] for branch in BRANCHES}
    development = _cases(design, 'development')
    cases = {'development': development,
             'holdout': _cases(design, 'holdout', excluded=[c.prefix for c in development])}
    all_prefixes = [c.prefix for split in cases.values() for c in split]
    if len(set(all_prefixes)) != len(all_prefixes):
        raise ValueError('Development/holdout prefix overlap; revise a new design version')
    root = Path(output).absolute()
    if root.parent.resolve() != root.parent:
        raise ValueError('Redirected campaign output')
    root.mkdir()
    code_id = harness_digest()
    write_new(root / 'design.json', design)
    reservation = {'version': COLD_VERSION, 'design_id': digest(design),
        'harness_digest': code_id,
        'case_descriptors': _case_descriptors(cases['holdout']),
        'scenarios': scenarios_for(COLD_VERSION)['holdout'],
        'review': review, 'review_wall_ns': review_wall}
    write_new(root / 'holdout-reservation.json', reservation)
    previous_threads = torch.get_num_threads()
    files = ['design.json', 'holdout-reservation.json']
    summaries, warmup_process = {}, {}
    process_samples = {branch: [] for branch in BRANCHES}
    setup = {'version': COLD_VERSION, 'design_id': digest(design),
             'splits': {}, 'review': review, 'review_wall_ns': review_wall,
             'warmup_process': {}, 'process_samples': process_samples,
             'identity_rechecks': {}}
    try:
        torch.set_num_threads(1)
        model = TinyTransformer(COLD_DESIGN['model_seed'])
        producer = fingerprint_producer(model, dependency_lock=dependency_lock)
        source_execution = execution_profile()
        if digest(source_execution) != producer.execution_digest:
            raise ValueError('Producer execution profile drifted')
        write_new(root / 'producer.json', producer.model_dump(mode='json'))
        files.append('producer.json')
        setup['common_startup'] = _clock(startup)
        for split, split_cases in cases.items():
            if split == 'holdout':
                frozen = {'design_id': digest(design), 'harness_digest': code_id,
                          'development_summary_id': digest(summaries['development']),
                          'holdout_cases_id': digest(_case_descriptors(split_cases)),
                          'reservation_id': digest(reservation), 'review_wall_ns': review_wall,
                          'limits': [design['centered_limit'], design['kl_limit']]}
                write_new(root / 'freeze.json', frozen)
                files.append('freeze.json')
            fixture_start = _start()
            directory = root / split
            directory.mkdir()
            policy = make_policy(split_cases, design['centered_limit'], design['kl_limit'])
            paths = {}
            for case in split_cases:
                _, cache = model.full(case.prefix)
                paths[case.test_id] = write_cache(directory / case.test_id, cache, case, producer)
            setup['splits'][split] = {'common_fixtures': _clock(fixture_start), 'scenarios': {}}
            baseline_start = _start()
            cat = reviewed_catalog_v8(split_cases)
            descriptors = _case_descriptors(split_cases)
            baseline_inputs = BoundInputs(descriptors, paths)
            def observe(inputs=baseline_inputs, render_mode='compact', transition=None):
                return bound_measurement(producer, inputs, policy, producer,
                                         render_mode=render_mode, transition=transition)
            old_measurement = observe()
            old_guard = baseline_guard(old_measurement, cat)
            old = old_guard['effective_snapshot']
            by_id = {c.test_id: c for c in split_cases}
            def execute(test_id, inputs=baseline_inputs, render_mode='compact',
                        identity=producer, transition=None):
                if test_id == 'render':
                    text = json.dumps({'scope': 'selection-research'}, sort_keys=True,
                                      indent=2 if render_mode == 'pretty' else None)
                    return {'verdict': 'qualified', 'reason': 'OK', 'render_digest': digest(text)}
                return probe(model, inputs.path_for_case(by_id[test_id]), by_id[test_id],
                             identity, policy, transition=transition)
            baseline_results = {test_id: execute(test_id) for test_id in sorted(cat['tests'])}
            if any(r['verdict'] != 'qualified' for r in baseline_results.values()):
                raise ValueError('Baseline controls failed')
            stamp = _stamp()
            baseline_run = str(uuid.uuid4())
            prior = observations(cat, old, baseline_results, run_id=baseline_run,
                                 executed_at_utc=stamp)
            write_new(root / (split + '/baseline.json'), {
                'snapshot': old, 'catalog': cat, 'prior': prior,
                'results': baseline_results, 'policy': policy.model_dump(mode='json'),
                'measurement': old_measurement, 'guard': old_guard,
                'case_descriptors': descriptors})
            files.append(split + '/baseline.json')
            setup['splits'][split]['selected_baseline'] = _clock(baseline_start)
            summaries[split] = {}
            target = split_cases[-1]
            if len(split_cases) < 2:
                raise ValueError('Study requires at least two cases per split')
            thread_identity = None
            thread_transition_value = None
            for family, spec in scenarios_for(COLD_VERSION)[split].items():
                if progress:
                    progress(f'{split}: {family}')
                scenario_start = _start()
                action = spec['action']
                torch.set_num_threads(2 if action in ('threads', 'threads_fault') else 1)
                active_paths, active_prior = dict(paths), _own(prior)
                mode = 'pretty' if action == 'render' else 'compact'
                if action in ('value_shift', 'roundtrip', 'swap_kv', 'swap_layers',
                              'hidden_swap_heads', 'threads_fault'):
                    if action == 'threads_fault':
                        torch.set_num_threads(1)
                    _, cache = model.full(target.prefix)
                    if action == 'threads_fault':
                        torch.set_num_threads(2)
                    active_paths[target.test_id] = write_cache(
                        directory / (family + '.artifact'),
                        change_cache(cache, 'swap_heads' if action == 'hidden_swap_heads'
                                     else 'value_shift' if action == 'threads_fault' else action),
                        target, producer)
                if action == 'truncated':
                    destination = directory / (family + '.artifact')
                    file_fault(paths[target.test_id], destination, 'truncated')
                    active_paths[target.test_id] = destination
                if action == 'invalid_prior':
                    active_prior[-1]['result_id'] = digest('corrupt prior seal')
                active_inputs = BoundInputs(descriptors, active_paths)
                identity = producer
                transition = None
                if action in ('threads', 'threads_fault'):
                    if thread_identity is None:
                        thread_identity = fingerprint_producer(model, dependency_lock=dependency_lock)
                        thread_transition_value = thread_transition(
                            producer, thread_identity, source_execution,
                            execution_profile(), policy.policy_id)
                    identity = thread_identity
                    transition = thread_transition_value
                def inspect(inputs=active_inputs, render_mode=mode, candidate=identity,
                            transition_value=transition):
                    return bound_measurement(producer, inputs, policy, candidate,
                                             render_mode=render_mode, transition=transition_value)
                measured = inspect()
                def report(measurement=measured, action=action, target=target):
                    values = dict(measurement['snapshot']['values'])
                    if action == 'unknown':
                        values['unobserved.extension'] = digest('explicit unknown dependency injection')
                    if action == 'hidden_swap_heads':
                        values['input.' + target.test_id] = old['values']['input.' + target.test_id]
                    return snapshot(values)
                guard_start = _start()
                guarded = covered_guard(measured, report(), cat)
                new = guarded['effective_snapshot']
                write_new(root / (split + '/' + family + '.context.json'),
                          {'snapshot': new, 'prior': active_prior, 'guard': guarded,
                           'transition': transition or {}})
                files.append(split + '/' + family + '.context.json')
                guard_setup = _clock(guard_start)
                setup['splits'][split]['scenarios'][family] = _clock(scenario_start)
                for clock, cost in guard_setup.items():
                    setup['splits'][split]['scenarios'][family][clock] -= cost
                    setup['splits'][split]['selected_baseline'][clock] += cost
                if split == 'holdout':
                    continue
                trial_records = []
                for repeat in range(repetitions + 1):
                    if harness_digest() != code_id or (root / 'design.json').read_bytes() != canonical_bytes(design):
                        raise ValueError('Frozen design/source changed')
                    def persist(branch, payload, repeat=repeat, family=family):
                        name = f'{split}/{family}.{repeat}.{branch}.json'
                        write_new(root / name, payload)
                        files.append(name)
                    trial = measure_trial(old, new, cat, active_prior,
                        lambda test_id, inputs=active_inputs, render_mode=mode,
                               candidate=identity, transition_value=transition:
                            execute(test_id, inputs, render_mode, candidate, transition_value),
                        inspect,
                        guard_factory=lambda measurement=measured, action=action, target=target:
                            covered_guard(measurement, report(measurement, action, target), cat),
                        order='full-first' if repeat % 2 == 0 else 'selected-first',
                        peak_memory=process_peak_working_set, persist=persist)
                    expected = expected_outcomes(split, family, cat['tests'], version=COLD_VERSION)
                    trial['expected_oracle_outcomes_met'] = all(
                        trial['results']['full'][t]['verdict'] == v for t, v in expected.items())
                    trial['warmup'] = repeat == 0
                    write_new(root / f'{split}/{family}.{repeat}.json', trial)
                    files.append(f'{split}/{family}.{repeat}.json')
                    if repeat:
                        trial_records.append(trial)
                summary = summarize(trial_records)
                summary['expected_oracle_outcomes_met'] = all(
                    t['expected_oracle_outcomes_met'] for t in trial_records)
                summaries[split][family] = summary
            torch.set_num_threads(1)
            recheck_start = _start()
            recheck = _recheck_identities(model, producer, thread_identity, dependency_lock)
            recheck_cost = _clock(recheck_start)
            setup['identity_rechecks'][split] = {'identity': recheck, 'cost': recheck_cost}
            # Keep the same additive cost formula and include the new closing
            # verification in the common preparation charge, never off-timer.
            for clock, cost in recheck_cost.items():
                setup['splits'][split]['common_fixtures'][clock] += cost
            if split == 'holdout':
                families = scenarios_for(COLD_VERSION)['holdout']
                holdout_trials = {family: [] for family in families}
                for repeat in range(repetitions + 1):
                    order = ('full', 'selected') if repeat % 2 == 0 else ('selected', 'full')
                    worker_summaries = {}
                    for branch in order:
                        if progress:
                            progress(f'holdout sample {repeat}: {branch}')
                        job = {'version': JOB_VERSION, 'campaign': str(root),
                               'split': 'holdout', 'repeat': repeat, 'branch': branch,
                               'families': list(families),
                               'design_id': digest(design), 'harness_digest': code_id,
                               'reservation_id': digest(reservation), 'freeze_id': digest(frozen),
                               'dependency_lock': '' if dependency_lock is None
                                   else str(Path(dependency_lock).absolute()),
                               'repetitions': repetitions}
                        job_path = root / 'holdout' / f'{repeat}.{branch}.job.json'
                        worker_path = root / 'holdout' / f'{repeat}.{branch}.worker.json'
                        log_path = root / 'holdout' / f'{repeat}.{branch}.log'
                        write_new(job_path, job)
                        files.append(str(job_path.relative_to(root)).replace('\\', '/'))
                        command = [sys.executable, '-m', 'stateabi.selection_cold_v8',
                                   '--job', str(job_path), '--out', str(worker_path)]
                        started = _stamp()
                        wall_start = time.perf_counter_ns()
                        with log_path.open('xb') as log:
                            process = subprocess.Popen(command, cwd=str(Path.cwd()),
                                                       stdout=log, stderr=subprocess.STDOUT)
                            try:
                                exit_code = process.wait(timeout=worker_timeout)
                            except subprocess.TimeoutExpired:
                                process.kill()
                                process.wait()
                                raise ValueError('Cold worker timed out')
                        wall = time.perf_counter_ns() - wall_start
                        if exit_code != 0:
                            raise ValueError(f'Cold worker failed with exit {exit_code}; see {log_path}')
                        summary = _read_json(worker_path)
                        summary = validate_worker_summary(summary, job=job, families=families)
                        _check_recheck_binding(summary['identity_recheck'],
                            producer.model_dump(mode='json'), thread_transition_value)
                        summary_digest = digest(summary)
                        record = _process_record(branch, repeat, command, started, wall,
                                                 summary, summary_digest)
                        write_new(root / 'holdout' / f'{repeat}.{branch}.process.json', record)
                        files.append(f'holdout/{repeat}.{branch}.process.json')
                        files.append(f'holdout/{repeat}.{branch}.worker.json')
                        worker_summaries[branch] = summary
                        if repeat == 0:
                            warmup_process[branch] = record
                        else:
                            process_samples[branch].append(record)
                        for family in families:
                            branch_name = f'holdout/{family}.{repeat}.{branch}.json'
                            branch_payload = _read_json(root / branch_name)
                            if digest(branch_payload) != summary['branch_outputs'][family]:
                                raise ValueError('Cold branch output differs from worker summary')
                            files.append(branch_name)
                    setup['warmup_process'] = warmup_process
                    for family in families:
                        context, new, guard = _load_context(root, 'holdout', family)
                        context_prior = _own(context['prior'])
                        plan = plan_selection(old, new, cat, context_prior)
                        full_payload = _read_json(root / 'holdout' / f'{family}.{repeat}.full.json')
                        selected_payload = _read_json(root / 'holdout' / f'{family}.{repeat}.selected.json')
                        _verify_payload(full_payload, selected=False, guard=guard, policy=policy)
                        _verify_payload(selected_payload, selected=True, guard=guard, policy=policy)
                        comparison = compare_full(plan, old, new, cat, context_prior,
                            selected_payload['bundle']['fresh'], full_payload['observations'],
                            selected_run_id=selected_payload['bundle']['run_id'],
                            full_run_id=full_payload['observations'][0]['run_id'])
                        if comparison['bundle'] != selected_payload['bundle']:
                            raise ValueError('Cold selected bundle differs from recomputed comparison')
                        trial = {'version': VERSION, 'plan': plan, 'comparison': comparison,
                                 'order': 'full-first' if repeat % 2 == 0 else 'selected-first',
                                 'timings': {
                                     'full': {**worker_summaries['full']['timings']['branch'][family],
                                              'process_lifetime_peak_bytes': worker_summaries['full']['process_lifetime_peak_bytes']},
                                     'selected': {**worker_summaries['selected']['timings']['branch'][family],
                                                  'process_lifetime_peak_bytes': worker_summaries['selected']['process_lifetime_peak_bytes']}},
                                 'planning_wall_ns': worker_summaries['selected']['timings']['planning'][family]['wall_ns'],
                                 'planning_cpu_ns': worker_summaries['selected']['timings']['planning'][family]['cpu_ns'],
                                 'results': {'full': full_payload['results'],
                                             'selected': selected_payload['results']},
                                 'qualification_authority': False,
                                 'input_guard': guard, 'measurement_mode': 'cold-arm-process'}
                        expected = expected_outcomes('holdout', family, cat['tests'],
                                                     version=COLD_VERSION)
                        trial['expected_oracle_outcomes_met'] = all(
                            trial['results']['full'][t]['verdict'] == v for t, v in expected.items())
                        trial['warmup'] = repeat == 0
                        write_new(root / f'holdout/{family}.{repeat}.json', trial)
                        files.append(f'holdout/{family}.{repeat}.json')
                        if repeat:
                            holdout_trials[family].append(trial)
                for family in families:
                    summary = summarize(holdout_trials[family])
                    summary['expected_oracle_outcomes_met'] = all(
                        t['expected_oracle_outcomes_met'] for t in holdout_trials[family])
                    summaries['holdout'][family] = summary
        holdout = summaries['holdout']
        controls = (all(v['expected_oracle_outcomes_met']
                        for groups in summaries.values() for v in groups.values())
                    and holdout['observer_omission']['missed_rejections'] == 0
                    and holdout['observer_omission']['caught_rejections'] == repetitions
                    and holdout['observer_omission']['reconciled_full_retest_trials'] == repetitions)
        write_new(root / 'setup.json', setup)
        files.append('setup.json')
        result = {'version': COLD_VERSION, 'design_id': digest(design), 'summaries': summaries,
            'experimental_controls_met': controls,
            'h2': cold_research_gate(holdout, setup),
            'native_default_design_completed': not design['reduced_scope'],
            'cold_process_measurement': True, 'per_arm_isolated_peak_memory': True,
            'peak_memory': _peak_summary(setup),
            'qualification_authority': False,
            'scope': 'tiny reference; cold-process research measurements, not T07 evidence'}
        write_new(root / 'result.json', result)
        files.append('result.json')
        write_new(root / 'COMPLETE.json', {'version': COLD_VERSION,
            'files': {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in files}})
        return result
    finally:
        torch.set_num_threads(previous_threads)


def _expected_files(design):
    repetitions, scenarios = design['repetitions'], scenarios_for(COLD_VERSION)
    names = {'design.json', 'producer.json', 'freeze.json', 'result.json',
             'setup.json', 'holdout-reservation.json'}
    for split in ('development', 'holdout'):
        names.add(f'{split}/baseline.json')
        for family in scenarios[split]:
            names.add(f'{split}/{family}.context.json')
            names.update(f'{split}/{family}.{i}.json' for i in range(repetitions + 1))
            names.update(f'{split}/{family}.{i}.{b}.json' for i in range(repetitions + 1)
                         for b in BRANCHES)
    for repeat in range(repetitions + 1):
        for branch in BRANCHES:
            names.update({f'holdout/{repeat}.{branch}.job.json',
                          f'holdout/{repeat}.{branch}.worker.json',
                          f'holdout/{repeat}.{branch}.process.json'})
    return names


def _expected_order(repeat):
    return 'full-first' if repeat % 2 == 0 else 'selected-first'


def _validate_trial_binding(trial, plan, comparison, guard, payloads, expected,
                            split, family, repeat, *, cold):
    if trial.get('version') != VERSION or trial.get('plan') != plan:
        raise ValueError('Cold trial plan differs from its context')
    if trial.get('comparison') != comparison:
        raise ValueError('Cold trial comparison differs from retained branches')
    if trial.get('order') != _expected_order(repeat) or trial.get('warmup') is not (repeat == 0):
        raise ValueError('Cold trial order/warmup differs')
    if trial.get('qualification_authority') is not False:
        raise ValueError('Cold trial misstates qualification authority')
    if trial.get('results') != {'full': payloads['full']['results'],
                                'selected': payloads['selected']['results']}:
        raise ValueError('Cold trial results differ from branch payloads')
    if validate_guard(trial.get('input_guard')) != guard:
        raise ValueError('Cold trial guard differs from its context')
    if set(payloads['full']['results']) != set(expected):
        raise ValueError('Cold full branch coverage differs')
    met = all(payloads['full']['results'][test_id]['verdict'] == verdict
              for test_id, verdict in expected.items())
    if trial.get('expected_oracle_outcomes_met') is not met:
        raise ValueError('Cold expected-outcome summary differs')
    for branch in BRANCHES:
        timing = trial.get('timings', {}).get(branch)
        if type(timing) is not dict or any(type(timing.get(key)) is not int or timing[key] < 0
                                           for key in ('wall_ns', 'cpu_ns')):
            raise ValueError('Invalid cold trial timing')
        if (type(timing.get('process_lifetime_peak_bytes')) is not int
                or timing['process_lifetime_peak_bytes'] <= 0):
            raise ValueError('Invalid cold trial peak memory')
    for clock in ('wall', 'cpu'):
        cost = trial.get('planning_' + clock + '_ns')
        if type(cost) is not int or cost < 0:
            raise ValueError('Invalid cold selection overhead')
        if not cold and cost > trial['timings']['selected'][clock + '_ns']:
            raise ValueError('Owner-process planning exceeds its selected timing')
    if cold and trial.get('measurement_mode') != 'cold-arm-process':
        raise ValueError('Cold trial lacks its measurement mode')


def load_campaign_v8(directory):
    """Bounded readback of a v6 cold-process campaign.

    Regenerates frozen cases, plans, provenance, worker bindings, process
    samples, summaries and the research gate. This is trusted-local integrity,
    not authentication against an operator rewriting every record.
    """
    import hashlib
    from .schemas import EnvironmentFingerprint
    root = Path(directory)
    if root.resolve() != root.absolute() or not root.is_dir():
        raise ValueError('Expected a real local campaign directory')
    marker = strict_loads(_read(root / 'COMPLETE.json', 1024 * 1024).decode('utf-8'))
    _keys(marker, ('version', 'files'))
    if marker['version'] != COLD_VERSION or type(marker['files']) is not dict:
        raise ValueError('Unsupported cold campaign marker')
    design = strict_loads(_read(root / 'design.json').decode('utf-8'))
    if type(design) is not dict or design.get('version') != COLD_VERSION:
        raise ValueError('Unsupported cold campaign design')
    design = validate_design(design)
    names = _expected_files(design)
    if set(marker['files']) != names:
        raise ValueError('Missing or unexpected cold campaign files')
    data = {}
    for name in sorted(names):
        path = root / name
        if path.resolve() != path.absolute():
            raise ValueError('Redirected cold campaign file')
        raw = _read(path, 8 * 1024 * 1024)
        if hashlib.sha256(raw).hexdigest() != marker['files'][name]:
            raise ValueError('Cold campaign file hash differs')
        data[name] = strict_loads(raw.decode('utf-8'))
    if data['design.json'] != design:
        raise ValueError('Cold design changed during read')
    producer = EnvironmentFingerprint.model_validate(data['producer.json'])
    if producer.model_dump(mode='json') != data['producer.json']:
        raise ValueError('Cold producer record is noncanonical')
    reservation = data['holdout-reservation.json']
    _keys(reservation, ('version', 'design_id', 'harness_digest', 'case_descriptors',
                        'scenarios', 'review', 'review_wall_ns'))
    if reservation['version'] != COLD_VERSION or reservation['design_id'] != digest(design):
        raise ValueError('Cold holdout reservation belongs to another design')
    if reservation['scenarios'] != scenarios_for(COLD_VERSION)['holdout']:
        raise ValueError('Cold reserved holdout differs')
    _validate_review(reservation['review'], reservation['review_wall_ns'])
    baselines = {}
    for split in ('development', 'holdout'):
        baseline, old, cat, measurement, guard, policy = _load_split(root, split)
        if len(baseline['case_descriptors']) != design[split + '_count']:
            raise ValueError('Cold catalog case count differs from design')
        if len(cat['tests']) != design[split + '_count'] + 1:
            raise ValueError('Cold catalog test count differs from design')
        if split == 'holdout':
            if reservation['case_descriptors'] != baseline['case_descriptors']:
                raise ValueError('Cold reservation differs from holdout cases')
        if split == 'development':
            if reservation['harness_digest'] != baseline['snapshot']['values']['harness']:
                raise ValueError('Cold reservation harness differs')
        if (producer.fingerprint_id != baseline['snapshot']['values']['source']
                or baseline['snapshot']['values']['source'] != baseline['snapshot']['values']['destination']):
            raise ValueError('Cold baseline producer differs from the captured producer')
        baselines[split] = (baseline, old, cat, measurement, guard, policy)
    development_cases = _cases(design, 'development')
    holdout_cases = _holdout_cases(design)
    generated = {'development': _case_descriptors(development_cases),
                 'holdout': _case_descriptors(holdout_cases)}
    generated_cases = {'development': development_cases, 'holdout': holdout_cases}
    for split in ('development', 'holdout'):
        expected_policy = make_policy(generated_cases[split], design['centered_limit'], design['kl_limit'])
        if expected_policy.model_dump(mode='json') != data[split + '/baseline.json']['policy']:
            raise ValueError('Policy differs from the frozen design')
        if generated[split] != data[split + '/baseline.json']['case_descriptors']:
            raise ValueError('Cold inputs differ from reserved versioned generation')
    prefixes = [d['prefix_digest'] for split in ('development', 'holdout')
                for d in data[split + '/baseline.json']['case_descriptors']]
    if len(set(prefixes)) != len(prefixes):
        raise ValueError('Repeated development/holdout prefix')
    summaries = {'development': {}, 'holdout': {}}
    contexts = {}
    for split in ('development', 'holdout'):
        baseline, old, cat, _, _, policy = baselines[split]
        scenarios = scenarios_for(COLD_VERSION)[split]
        for family in scenarios:
            context = data[f'{split}/{family}.context.json']
            _keys(context, ('snapshot', 'prior', 'guard', 'transition'))
            new = validate_snapshot(context['snapshot'])
            guard = validate_guard(context['guard'])
            if guard.get('catalog') != cat or guard['effective_snapshot'] != new:
                raise ValueError('Cold scenario guard differs from its catalog/snapshot')
            transition = context.get('transition', {})
            transition_family = family in ('thread_change', 'thread_change_fault')
            if bool(transition) != (split == 'holdout' and transition_family):
                raise ValueError('Missing or unexpected cold runtime transition')
            transition_policy = None
            if transition:
                transition = validate_scope(transition, new['values'],
                                            baseline['policy']['policy_id'])
                if transition['producer'] != data['producer.json']:
                    raise ValueError('Cold transition producer differs from captured source')
                transition_policy = validate_policy(Policy.model_validate(baseline['policy']))
            expected_prior = _own(baseline['prior'])
            if family == 'invalid_prior':
                expected_prior[-1]['result_id'] = digest('corrupt prior seal')
            if context['prior'] != expected_prior:
                raise ValueError('Cold scenario rewrote original provenance')
            contexts[(split, family)] = (new, guard, transition)
        for family in scenarios:
            context = data[f'{split}/{family}.context.json']
            new, guard, transition = contexts[(split, family)]
            prior = _own(context['prior'])
            plan = plan_selection(old, new, cat, prior)
            expected = expected_outcomes(split, family, cat['tests'], version=COLD_VERSION)
            trials = []
            for repeat in range(design['repetitions'] + 1):
                full_payload = data[f'{split}/{family}.{repeat}.full.json']
                selected_payload = data[f'{split}/{family}.{repeat}.selected.json']
                _verify_payload(full_payload, selected=False, guard=guard, policy=policy)
                _verify_payload(selected_payload, selected=True, guard=guard, policy=policy)
                comparison = compare_full(plan, old, new, cat, prior,
                    selected_payload['bundle']['fresh'], full_payload['observations'],
                    selected_run_id=selected_payload['bundle']['run_id'],
                    full_run_id=full_payload['observations'][0]['run_id'])
                if comparison['bundle'] != selected_payload['bundle']:
                    raise ValueError('Cold selected bundle differs from recomputed comparison')
                trial = data[f'{split}/{family}.{repeat}.json']
                if split == 'holdout':
                    summary_full = data[f'holdout/{repeat}.full.worker.json']
                    summary_selected = data[f'holdout/{repeat}.selected.worker.json']
                    saved = {'version': VERSION, 'plan': plan, 'comparison': comparison,
                             'order': _expected_order(repeat),
                             'timings': {
                                 'full': {**summary_full['timings']['branch'][family],
                                          'process_lifetime_peak_bytes': summary_full['process_lifetime_peak_bytes']},
                                 'selected': {**summary_selected['timings']['branch'][family],
                                              'process_lifetime_peak_bytes': summary_selected['process_lifetime_peak_bytes']}},
                             'planning_wall_ns': summary_selected['timings']['planning'][family]['wall_ns'],
                             'planning_cpu_ns': summary_selected['timings']['planning'][family]['cpu_ns'],
                             'results': {'full': full_payload['results'],
                                         'selected': selected_payload['results']},
                             'qualification_authority': False, 'input_guard': guard,
                             'measurement_mode': 'cold-arm-process',
                             'expected_oracle_outcomes_met': all(
                                 full_payload['results'][t]['verdict'] == v
                                 for t, v in expected.items()),
                             'warmup': repeat == 0}
                    if trial != saved:
                        raise ValueError('Cold trial differs from worker records')
                _validate_trial_binding(trial, plan, comparison, guard,
                    {'full': full_payload, 'selected': selected_payload},
                    expected, split, family, repeat, cold=split == 'holdout')
                if transition:
                    if (trial['plan']['inherited'] or set(trial['plan']['selected']) != set(cat['tests'])):
                        raise ValueError('Cold runtime transition requires a full fresh retest')
                    steps = {d['test_id']: d['steps'] for d in baseline['case_descriptors']}
                    for branch in BRANCHES:
                        for test_id, result in trial['results'][branch].items():
                            if test_id == 'render':
                                continue
                            if result.get('transition_id') != transition['transition_id']:
                                raise ValueError('Cold result lacks directional transition binding')
                            if result['verdict'] == 'qualified' and not complete_result(
                                    result, transition_policy, steps[test_id]):
                                raise ValueError('Cold result lacks complete numerical evidence')
                if repeat:
                    trials.append(trial)
            summary = summarize(trials)
            summary['expected_oracle_outcomes_met'] = all(
                t['expected_oracle_outcomes_met'] for t in trials)
            if data[f'{split}/{family}.0.json']['warmup'] is not True:
                raise ValueError('Cold first trial is not marked as warmup')
            summaries[split][family] = summary
    families = scenarios_for(COLD_VERSION)['holdout']
    process = {}
    for repeat in range(design['repetitions'] + 1):
        for branch in BRANCHES:
            job = validate_job(data[f'holdout/{repeat}.{branch}.job.json'])
            if (job['repeat'] != repeat or job['branch'] != branch
                    or job['design_id'] != digest(design)
                    or job['reservation_id'] != digest(reservation)
                    or job['repetitions'] != design['repetitions']
                    or job['families'] != list(families)):
                raise ValueError('Cold job scope differs')
            if job['harness_digest'] != data['holdout/baseline.json']['snapshot']['values']['harness']:
                raise ValueError('Cold job harness differs')
            if type(job['dependency_lock']) is not str:
                raise ValueError('Invalid cold job dependency lock')
            summary = validate_worker_summary(data[f'holdout/{repeat}.{branch}.worker.json'],
                                              job=job, families=families)
            _check_recheck_binding(summary['identity_recheck'], data['producer.json'],
                                  contexts[('holdout', 'thread_change')][2])
            record = validate_process_record(data[f'holdout/{repeat}.{branch}.process.json'],
                                             branch=branch, repeat=repeat)
            if record['worker_summary_digest'] != digest(summary):
                raise ValueError('Cold process record binds another worker summary')
            if record['wall_ns'] < summary['process_total']['wall_ns']:
                raise ValueError('Cold process wall is shorter than its worker clock')
            for family in families:
                payload = data[f'holdout/{family}.{repeat}.{branch}.json']
                if digest(payload) != summary['branch_outputs'][family]:
                    raise ValueError('Cold worker branch output differs')
                _verify_payload(payload, selected=branch == 'selected',
                                guard=contexts[('holdout', family)][1],
                                policy=baselines['holdout'][-1])
            process[(repeat, branch)] = (job, summary, record)
    setup = validate_cold_setup(data['setup.json'], design)
    for split in ('development', 'holdout'):
        transition = contexts[('holdout', 'thread_change')][2] if split == 'holdout' else None
        _check_recheck_binding(setup['identity_rechecks'][split]['identity'],
                              data['producer.json'], transition)
    if (setup['review'] != reservation['review']
            or setup['review_wall_ns'] != reservation['review_wall_ns']):
        raise ValueError('Cold setup review differs from reservation')
    for branch in BRANCHES:
        if setup['warmup_process'][branch] != data[f'holdout/0.{branch}.process.json']:
            raise ValueError('Cold warmup process record differs')
        for index in range(1, design['repetitions'] + 1):
            if setup['process_samples'][branch][index - 1] != data[
                    f'holdout/{index}.{branch}.process.json']:
                raise ValueError('Cold process sample differs')
    for repeat in range(design['repetitions'] + 1):
        for branch in BRANCHES:
            if process[(repeat, branch)][2] != data[f'holdout/{repeat}.{branch}.process.json']:
                raise ValueError('Cold process record was rewritten')
    frozen = data['freeze.json']
    _keys(frozen, ('design_id', 'harness_digest', 'development_summary_id',
                   'holdout_cases_id', 'reservation_id', 'review_wall_ns', 'limits'))
    if (frozen['design_id'] != digest(design)
            or frozen['harness_digest'] != data['holdout/baseline.json']['snapshot']['values']['harness']
            or frozen['development_summary_id'] != digest(summaries['development'])
            or frozen['holdout_cases_id'] != digest(data['holdout/baseline.json']['case_descriptors'])
            or frozen['reservation_id'] != digest(reservation)
            or frozen['review_wall_ns'] != setup['review_wall_ns']
            or frozen['limits'] != [design['centered_limit'], design['kl_limit']]):
        raise ValueError('Cold holdout freeze disagrees with observed scope')
    expected_reservation = {'version': COLD_VERSION, 'design_id': digest(design),
        'harness_digest': frozen['harness_digest'],
        'case_descriptors': data['holdout/baseline.json']['case_descriptors'],
        'scenarios': scenarios_for(COLD_VERSION)['holdout'],
        'review': setup['review'], 'review_wall_ns': setup['review_wall_ns']}
    if expected_reservation != reservation:
        raise ValueError('Cold holdout reservation differs')
    result = data['result.json']
    holdout = summaries['holdout']
    controls = (all(v['expected_oracle_outcomes_met']
                    for groups in summaries.values() for v in groups.values())
                and holdout['observer_omission']['missed_rejections'] == 0
                and holdout['observer_omission']['caught_rejections'] == design['repetitions']
                and holdout['observer_omission']['reconciled_full_retest_trials'] == design['repetitions'])
    expected = {'version': COLD_VERSION, 'design_id': digest(design), 'summaries': summaries,
        'experimental_controls_met': controls,
        'h2': cold_research_gate(holdout, setup),
        'native_default_design_completed': not design['reduced_scope'],
        'cold_process_measurement': True, 'per_arm_isolated_peak_memory': True,
        'peak_memory': _peak_summary(setup),
        'qualification_authority': False,
        'scope': 'tiny reference; cold-process research measurements, not T07 evidence'}
    if result != expected:
        raise ValueError('Cold campaign summary differs from observations')
    return result


def _cases(design, split, excluded=()):
    from .selection_reference import cases_for
    return cases_for(split, design[split + '_count'], excluded=excluded,
                     version=COLD_VERSION, case_pool=design.get('case_pool', 'native'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args(argv)
    return _worker_entry(args.job, args.out)


if __name__ == '__main__':
    raise SystemExit(main())
