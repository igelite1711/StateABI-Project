"""T10 measured full-oracle comparisons; stdlib orchestration, no new harness."""
from datetime import datetime, timezone
import math
import statistics
import time
import uuid

from .canonical import digest
from .selection import (VERSION, _own, assemble, compare_full, observations,
                        plan_selection, validate_catalog, validate_snapshot)
from .selection_guard import validate_guard, validate_measurement
from .selection_protocol import (STUDY_VERSION, GUARDED_VERSION, COVERED_VERSION, RUNTIME_VERSION, SCENARIOS, scenarios_for, validate_design,
    expected_outcomes, holdout_setup, clock_cost)


def measure_trial(old, new, cat, prior, run_test, inspect, *, order='full-first', peak_memory=None,
                  persist=None, guard_factory=None):
    """Execute a frozen plan against fresh full and selected branches.

    run_test must freshly reconstruct test state and return a canonical result
    with a verdict; inspect must remeasure the supplied candidate snapshot.
    Selection validation, provenance assembly and both identity inspections count
    toward selected cost. The full oracle is separately timed. Exceptions abort
    the trial, never become passes. Input plans cannot be chosen after outcomes.
    """
    if order not in ('full-first', 'selected-first'):
        raise ValueError('Invalid execution order')
    start, cpu = time.perf_counter_ns(), time.process_time_ns()
    old, new, cat, prior = _own(old), _own(new), validate_catalog(cat), _own(prior)
    guard = None if guard_factory is None else validate_guard(guard_factory())
    if guard is not None and guard['effective_snapshot'] != new:
        raise ValueError('Guard snapshot differs from requested plan')
    if guard is not None and guard.get('catalog', cat) != cat:
        raise ValueError('Guard catalog differs from execution catalog')
    expected_inspection = new if guard is None else guard['measurement']
    plan = plan_selection(old, new, cat, prior)
    planning_wall, planning_cpu = time.perf_counter_ns() - start, time.process_time_ns() - cpu
    ids = {name: str(uuid.uuid4()) for name in ('selected', 'full')}
    timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    records, timings, results = {}, {}, {}
    for branch in (('full', 'selected') if order == 'full-first' else ('selected', 'full')):
        start, cpu = time.perf_counter_ns(), time.process_time_ns()
        if (validate_snapshot(inspect()) if guard is None else validate_measurement(inspect())) != expected_inspection:
            raise ValueError('Candidate changed before branch')
        tests = sorted(cat['tests']) if branch == 'full' else plan['selected']
        records[branch], results[branch] = [], {}
        for test_id in tests:
            result = _own(run_test(test_id))
            if type(result) is not dict or 'verdict' not in result:
                raise ValueError('Callback did not return a measured verdict')
            results[branch][test_id] = result
        records[branch] = observations(cat, new, results[branch], run_id=ids[branch], executed_at_utc=timestamp)
        if branch == 'selected':
            bundle = assemble(plan, old, new, cat, prior, records[branch], run_id=ids[branch])
        if (validate_snapshot(inspect()) if guard is None else validate_measurement(inspect())) != expected_inspection:
            raise ValueError('Candidate changed during branch')
        if persist is not None:
            payload = {'results': results[branch], 'observations': records[branch]}
            if branch == 'selected':
                payload['bundle'] = bundle
                if guard is not None:
                    payload['input_guard'] = guard
            persist(branch, payload)
        timings[branch] = {'wall_ns': time.perf_counter_ns() - start,
                           'cpu_ns': time.process_time_ns() - cpu}
        if peak_memory is not None:
            peak = peak_memory()
            if type(peak) is not int or peak <= 0:
                raise ValueError('Invalid process peak memory observation')
            timings[branch]['process_lifetime_peak_bytes'] = peak
    timings['selected']['wall_ns'] += planning_wall
    timings['selected']['cpu_ns'] += planning_cpu
    comparison = compare_full(plan, old, new, cat, prior, records['selected'], records['full'],
                             selected_run_id=ids['selected'], full_run_id=ids['full'])
    return {'version': VERSION, 'plan': plan, 'comparison': comparison, 'order': order,
            'timings': timings, 'planning_wall_ns': planning_wall, 'planning_cpu_ns': planning_cpu,
            'results': results, 'qualification_authority': False,
            **({} if guard is None else {'input_guard': guard})}


def summarize(trials):
    """At least five measured samples, all raw failures retained by the caller."""
    if type(trials) is not list or len(trials) < 5:
        raise ValueError('Five measured repetitions required')
    counts, cost = {}, {}
    for branch in ('full', 'selected'):
        cost[branch] = {}
        for clock in ('wall_ns', 'cpu_ns'):
            values = [trial['timings'][branch][clock] for trial in trials]
            if any(type(v) is not int or v < 0 for v in values):
                raise ValueError('Invalid measured cost')
            ordered = sorted(values)
            cost[branch][clock] = {'median': int(statistics.median(values)),
                                   'p95': ordered[math.ceil(.95 * len(values)) - 1],
                                   'total': sum(values)}
    for name in ('missed_nonpasses', 'disagreements', 'full_rejections', 'caught_rejections',
                 'missed_rejections', 'unclear_tests', 'false_rejections'):
        counts[name] = sum(len(t['comparison'].get(name, [])) for t in trials)
    full = cost['full']['wall_ns']['total']
    selected = cost['selected']['wall_ns']['total']
    counts['incomplete_or_unknown_trials'] = sum(not t['comparison']['shadow_gate_met'] for t in trials)
    counts['unresolved_dependency_trials'] = sum(not t['comparison'].get('dependency_coverage_complete', False) for t in trials)
    counts['verified_full_fallback_trials'] = sum(t['comparison'].get('full_fallback_verified', False) for t in trials)
    extra = {}
    if all(t.get('input_guard', {}).get('version') == 'selection-input-guard.v2' for t in trials):
        extra['reconciled_full_retest_trials'] = sum(t['input_guard']['reconciled']
            and t['comparison']['dependency_coverage_complete'] and t['comparison']['outcomes_agree']
            and not t['plan']['inherited'] and set(t['plan']['selected']) == set(t['input_guard']['catalog']['tests'])
            for t in trials)
    return {'repetitions': len(trials), 'cost': cost, **counts, **extra,
            'paired_costs': [{b: clock_cost({k: t['timings'][b][k] for k in ('wall_ns', 'cpu_ns')})
                              for b in ('full', 'selected')} for t in trials],
            'unique_full_rejection_tests': sorted({case for t in trials for case in t['comparison'].get('full_rejections', [])}),
            'unique_missed_rejection_tests': sorted({case for t in trials for case in t['comparison'].get('missed_rejections', [])}),
            'wall_delta_ns': full - selected,
            'wall_reduction_basis_points': (10000 * (full - selected) // full) if full else 0,
            'cost_denominator_available': full > 0,
            'qualification_authority': False, 'independent_trial_claim': False}


def research_gate(families, setup=None, *, version=STUDY_VERSION):
    """Every frozen holdout scenario counts, including the observer defect.

    Repetitions estimate cost variation; they are NOT extra changes over which to
    amortize baseline setup. Each sample pays setup plus one run of every change.
    Unknown review costs and any unclear result prevent a positive conclusion.
    """
    if set(families) != set(scenarios_for(version)['holdout']):
        return {'h2_supported_in_study': False, 'retain_full_retest': True,
                'reason': 'exact frozen holdout scenarios required'}
    if setup is None:
        return {'h2_supported_in_study': False, 'retain_full_retest': True,
                'reason': 'setup costs unavailable'}
    repetitions = {v['repetitions'] for v in families.values()}
    if len(repetitions) != 1 or next(iter(repetitions)) < 5:
        raise ValueError('Mismatched/insufficient repetitions')
    n = next(iter(repetitions))
    for v in families.values():
        if len(v['paired_costs']) != n:
            raise ValueError('Missing paired cost observations')
        for branch in ('full', 'selected'):
            for clock in ('wall_ns', 'cpu_ns'):
                if sum(clock_cost(t[branch])[clock] for t in v['paired_costs']) != v['cost'][branch][clock]['total']:
                    raise ValueError('Cost summary differs from paired observations')
    samples = {b: [clock_cost(setup['branches'][b])['wall_ns'] +
                   sum(v['paired_costs'][i][b]['wall_ns'] for v in families.values())
                   for i in range(n)] for b in ('full', 'selected')}
    full, selected = sum(samples['full']), sum(samples['selected'])
    deltas = [a - b for a, b in zip(samples['full'], samples['selected'])]
    safe = all(v['missed_nonpasses'] == v['disagreements'] == v['incomplete_or_unknown_trials']
               == v['missed_rejections'] == v['unclear_tests'] == v['unresolved_dependency_trials'] == 0
               and v['expected_oracle_outcomes_met'] and v['cost_denominator_available']
               for v in families.values())
    tested = sum(v['full_rejections'] for v in families.values())
    caught = sum(v['caught_rejections'] for v in families.values())
    met = (safe and tested > 0 and setup['review_cost_known'] is True and full > 0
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
            'qualification_authority': False}


def load_campaign(directory):
    """Bounded readback with file hashes AND recomputed plans/provenance/results.

    This detects inconsistent local records, not hostile rewriting of all files.
    Original measurements cannot be authenticated by an unsigned local checksum.
    """
    import hashlib
    from pathlib import Path
    from .canonical import strict_loads
    from .reproduce import _read
    from .selection import _keys, validate_observation
    root = Path(directory)
    if root.resolve() != root.absolute() or not root.is_dir():
        raise ValueError('Expected a real local campaign directory')
    marker = strict_loads(_read(root / 'COMPLETE.json', 1024 * 1024).decode('utf-8'))
    _keys(marker, ('version', 'files'))
    version = marker['version']
    runtime = version == RUNTIME_VERSION
    covered = version in (COVERED_VERSION, RUNTIME_VERSION)
    guarded = version in (GUARDED_VERSION, COVERED_VERSION, RUNTIME_VERSION)
    if version not in (STUDY_VERSION, GUARDED_VERSION, COVERED_VERSION, RUNTIME_VERSION) or type(marker['files']) is not dict:
        raise ValueError('Unsupported campaign marker')
    # Read fixed filename first. Never follow filenames supplied by a marker.
    design = strict_loads(_read(root / 'design.json').decode('utf-8'))
    if type(design) is not dict or design.get('version') != version:
        raise ValueError('Unsupported campaign design')
    design = validate_design(design)
    scenarios = scenarios_for(version)
    repetitions = design.get('repetitions')
    if type(repetitions) is not int or not 5 <= repetitions <= 20:
        raise ValueError('Invalid campaign repetitions')
    for key in ('development_count', 'holdout_count'):
        if type(design.get(key)) is not int or not 2 <= design[key] <= 128:
            raise ValueError('Invalid campaign case count')
    if design.get('reduced_scope') is not ((design['development_count'], design['holdout_count']) != (32, 64) or design.get('case_pool', 'native') != 'native'):
        raise ValueError('Misstated campaign scope')
    names = {'design.json', 'producer.json', 'freeze.json', 'result.json', 'setup.json', 'holdout-reservation.json'}
    for split in ('development', 'holdout'):
        names.add(f'{split}/baseline.json')
        for family in scenarios[split]:
            names.add(f'{split}/{family}.context.json')
            names.update(f'{split}/{family}.{i}.json' for i in range(repetitions + 1))
            names.update(f'{split}/{family}.{i}.{b}.json' for i in range(repetitions + 1)
                         for b in ('full', 'selected'))
    if set(marker['files']) != names:
        raise ValueError('Missing or unexpected campaign files')
    data = {}
    for name in sorted(names):
        path = root / name
        if path.resolve() != path.absolute():
            raise ValueError('Redirected campaign file')
        raw = _read(path, 8 * 1024 * 1024)
        if hashlib.sha256(raw).hexdigest() != marker['files'][name]:
            raise ValueError('Campaign file hash differs')
        data[name] = strict_loads(raw.decode('utf-8'))
    if data['design.json'] != design:
        raise ValueError('Design changed during read')
    summaries, warmups = {}, {}
    for split in ('development', 'holdout'):
        baseline = data[f'{split}/baseline.json']
        _keys(baseline, ('snapshot', 'catalog', 'prior', 'results', 'policy', 'case_descriptors') + (('measurement',) if guarded else ()) + (('guard',) if covered else ()))
        old, cat = validate_snapshot(baseline['snapshot']), validate_catalog(baseline['catalog'])
        if len(cat['tests']) != design[split + '_count'] + 1:
            raise ValueError('Catalog case count differs from design')
        descriptors = baseline['case_descriptors']
        if (type(descriptors) is not list or len(descriptors) != design[split + '_count']
                or {d['test_id'] for d in descriptors} != set(cat['tests']) - {'render'}):
            raise ValueError('Invalid case coverage')
        for descriptor in descriptors:
            _keys(descriptor, ('test_id', 'prefix_digest', 'prefix_length', 'continuation_digest', 'steps', 'protocol'))
            if cat['tests'][descriptor['test_id']]['definition_id'] != digest(
                    {'probe': 'reference.study.probe.v2' if runtime else 'reference.study.probe.v1', 'case': descriptor}):
                raise ValueError('Case definition differs from reviewed catalog')
        if guarded:
            measurement = validate_measurement(baseline['measurement'])
            measured_snapshot = measurement['snapshot']
            if covered:
                from .selection_coverage import baseline_guard
                expected_guard = baseline_guard(measurement, cat)
                if baseline['guard'] != expected_guard:
                    raise ValueError('Baseline coverage proof differs')
                measured_snapshot = expected_guard['effective_snapshot']
            if measured_snapshot != old or sorted(
                    [w['case'] for w in measurement['inputs'].values()], key=lambda d: d['test_id']) != sorted(descriptors, key=lambda d: d['test_id']):
                raise ValueError('Baseline input binding differs')
        if set(baseline['results']) != set(cat['tests']) or len(baseline['prior']) != len(cat['tests']):
            raise ValueError('Incomplete baseline')
        seen = set()
        for item in baseline['prior']:
            item = validate_observation(item, cat, old)
            t = item['test_id']
            if (t in seen or item['verdict'] != 'qualified'
                    or item['result_id'] != digest(baseline['results'][t])
                    or baseline['results'][t]['verdict'] != 'qualified'):
                raise ValueError('Invalid baseline result binding')
            seen.add(t)
        summaries[split] = {}
        for family in scenarios[split]:
            context = data[f'{split}/{family}.context.json']
            _keys(context, ('snapshot', 'prior') + (('guard',) if guarded else ()) + (('transition',) if runtime else ()))
            new = validate_snapshot(context['snapshot'])
            if guarded:
                guard = validate_guard(context['guard'])
                if guard.get('catalog', cat) != cat:
                    raise ValueError('Scenario coverage catalog differs')
                if guard['effective_snapshot'] != new or sorted(
                        [w['case'] for w in guard['measurement']['inputs'].values()], key=lambda d: d['test_id']) != sorted(descriptors, key=lambda d: d['test_id']):
                    raise ValueError('Scenario input binding differs')
            transition = context.get('transition', {})
            if runtime:
                from .selection_runtime import validate_scope, complete_result
                from .policy import validate_policy
                from .schemas import Policy
                transition_family = family in ('thread_change', 'thread_change_fault')
                if bool(transition) != transition_family:
                    raise ValueError('Missing or unexpected runtime transition')
                if transition:
                    transition = validate_scope(transition, new['values'], baseline['policy']['policy_id'])
                    if transition['producer'] != data['producer.json']:
                        raise ValueError('Transition producer differs from captured source')
                    transition_policy = validate_policy(Policy.model_validate(baseline['policy']))
            expected_prior = _own(baseline['prior'])
            if family == 'invalid_prior':
                expected_prior[-1]['result_id'] = digest('corrupt prior seal')
            if context['prior'] != expected_prior:
                raise ValueError('Scenario rewrote original provenance')
            trials = []
            for repeat in range(repetitions + 1):
                trial = data[f'{split}/{family}.{repeat}.json']
                if guarded and validate_guard(trial['input_guard']) != guard:
                    raise ValueError('Trial input guard differs from context')
                if transition and (trial['plan']['inherited'] or
                        set(trial['plan']['selected']) != set(cat['tests'])):
                    raise ValueError('Runtime transition requires a full fresh retest')
                comparison = trial['comparison']
                actual = compare_full(trial['plan'], old, new, cat, context['prior'],
                    comparison['bundle']['fresh'], comparison['full_observations'],
                    selected_run_id=comparison['bundle']['run_id'],
                    full_run_id=comparison['full_observations'][0]['run_id'])
                if (actual != comparison or trial['warmup'] is not (repeat == 0)
                        or trial['order'] != ('full-first' if repeat % 2 == 0 else 'selected-first')
                        or trial.get('qualification_authority') is not False):
                    raise ValueError('Trial evaluation/order differs')
                for branch in ('full', 'selected'):
                    timing = trial['timings'][branch]
                    if any(type(timing.get(k)) is not int or timing[k] < 0 for k in ('wall_ns', 'cpu_ns')):
                        raise ValueError('Invalid trial timing')
                    if type(timing.get('process_lifetime_peak_bytes')) is not int or timing['process_lifetime_peak_bytes'] <= 0:
                        raise ValueError('Invalid native process peak')
                for clock in ('wall', 'cpu'):
                    cost = trial['planning_' + clock + '_ns']
                    if type(cost) is not int or not 0 <= cost <= trial['timings']['selected'][clock + '_ns']:
                        raise ValueError('Invalid selection overhead')
                for branch, observations in (('full', comparison['full_observations']),
                                             ('selected', comparison['bundle']['fresh'])):
                    results = trial['results'][branch]
                    if set(results) != {o['test_id'] for o in observations}:
                        raise ValueError('Trial result coverage differs')
                    for item in observations:
                        result = results[item['test_id']]
                        if digest(result) != item['result_id'] or result['verdict'] != item['verdict']:
                            raise ValueError('Result/provenance mismatch')
                    if transition:
                        steps = {d['test_id']: d['steps'] for d in descriptors}
                        for t, result in results.items():
                            if t == 'render': continue
                            if result.get('transition_id') != transition['transition_id']:
                                raise ValueError('Runtime result lacks directional transition binding')
                            if result['verdict'] == 'qualified' and not complete_result(result, transition_policy, steps[t]):
                                raise ValueError('Runtime result lacks complete numerical evidence')
                    saved = {'results': results, 'observations': observations}
                    if branch == 'selected':
                        saved['bundle'] = comparison['bundle']
                        if guarded:
                            saved['input_guard'] = guard
                    if data[f'{split}/{family}.{repeat}.{branch}.json'] != saved:
                        raise ValueError('Timed branch output differs from trial')
                expected = expected_outcomes(split, family, cat['tests'], version=version)
                met = all(trial['results']['full'][t]['verdict'] == v for t, v in expected.items())
                if trial['expected_oracle_outcomes_met'] is not met:
                    raise ValueError('Expected-outcome summary differs')
                if repeat:
                    trials.append(trial)
                elif split == 'holdout':
                    warmups[family] = {b: {k: trial['timings'][b][k] for k in ('wall_ns', 'cpu_ns')}
                                       for b in ('full', 'selected')}
            summary = summarize(trials)
            summary['expected_oracle_outcomes_met'] = all(t['expected_oracle_outcomes_met'] for t in trials)
            summaries[split][family] = summary
    frozen = data['freeze.json']
    if (frozen['design_id'] != digest(design)
            or frozen['development_summary_id'] != digest(summaries['development'])
            or frozen['holdout_cases_id'] != digest(data['holdout/baseline.json']['case_descriptors'])
            or frozen['reservation_id'] != digest(data['holdout-reservation.json'])
            or frozen['review_wall_ns'] != data['setup.json']['review_wall_ns']
            or frozen['limits'] != [design['centered_limit'], design['kl_limit']]
            or frozen['harness_digest'] != data['holdout/baseline.json']['snapshot']['values']['harness']):
        raise ValueError('Holdout freeze disagrees with observed scope')
    reservation = {'version': version, 'design_id': digest(design),
        'harness_digest': frozen['harness_digest'],
        'case_descriptors': data['holdout/baseline.json']['case_descriptors'],
        'scenarios': scenarios['holdout'], 'review_wall_ns': frozen['review_wall_ns']}
    if reservation != data['holdout-reservation.json']:
        raise ValueError('Reserved holdout differs')
    prefixes = [d['prefix_digest'] for split in ('development', 'holdout')
                for d in data[split + '/baseline.json']['case_descriptors']]
    if len(set(prefixes)) != len(prefixes):
        raise ValueError('Repeated development/holdout prefix')
    if guarded:
        from .selection_reference import cases_for
        dev = cases_for('development', design['development_count'], version=version, case_pool=design.get('case_pool', 'native'))
        hold = cases_for('holdout', design['holdout_count'], excluded=[c.prefix for c in dev], version=version, case_pool=design.get('case_pool', 'native'))
        for split, cases in (('development', dev), ('holdout', hold)):
            if [c.descriptor().model_dump(mode='json') for c in cases] != data[split + '/baseline.json']['case_descriptors']:
                raise ValueError('Input cases differ from reserved versioned generation')
    result = data['result.json']
    holdout = summaries['holdout']
    controls = (all(v['expected_oracle_outcomes_met'] for groups in summaries.values() for v in groups.values())
                and (holdout['observer_omission']['missed_rejections'] == repetitions if not guarded else
                     holdout['observer_omission']['missed_rejections'] == 0
                     and holdout['observer_omission']['caught_rejections'] == repetitions
                     and holdout['observer_omission']['reconciled_full_retest_trials' if covered else 'verified_full_fallback_trials'] == repetitions))
    setup = holdout_setup(data['setup.json'], design, warmups)
    expected = {'version': version, 'design_id': digest(design), 'summaries': summaries,
        'experimental_controls_met': controls, 'h2': research_gate(holdout, setup, version=version),
        'native_default_design_completed': not design['reduced_scope'],
        'qualification_authority': False, 'scope': 'tiny reference; trusted batch measurements, not T07 evidence'}
    if result != expected:
        raise ValueError('Campaign summary differs from observations')
    return result
