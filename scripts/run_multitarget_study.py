"""Compare full retesting with selection across multiple known synthetic faults.

This local follow-up is research evidence only. It does not establish independent
natural-change coverage or authorize skipping production tests.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import random
import statistics
import time
from pathlib import Path

import torch

from stateabi.canonical import canonical_bytes, digest, strict_loads
from stateabi.fingerprint import fingerprint_producer
from stateabi.policy import Case
from stateabi.qualification import harness_digest
from stateabi.reference import TinyTransformer
from stateabi.selection import compare_full, observations
from stateabi.selection_coverage import baseline_guard, covered_guard
from stateabi.selection_guard import BoundInputs
from stateabi.selection_reference import cases_for, measured_snapshot, reviewed_catalog
from stateabi.selection_protocol import RUNTIME_VERSION
from stateabi.selection_study import measure_trial
from stateabi.study import change_cache, file_fault, make_policy, probe, write_cache, write_new
from stateabi.benchmark import process_peak_working_set


VERSION = 'known-multitarget-reference-study.v1'
MODEL_SEED = 42
SEED = 8313207
LENGTHS = (2, 8, 16, 32, 64, 128, 256)
FAULTS = ('truncated', 'swap_kv', 'swap_layers')
TARGETS_PER_FAULT = 8
REPETITIONS = 5
WARMUPS = 1
CENTERED_LIMIT = '0.0001'
KL_LIMIT = '0.0000001'


def build_cases():
    """Make a fresh deterministic pool disjoint from the frozen v2-v5 pools."""
    old_development = cases_for('development', 32, version=RUNTIME_VERSION)
    old_holdout = cases_for(
        'holdout', 64, excluded=[case.prefix for case in old_development],
        version=RUNTIME_VERSION,
    )
    used = {case.prefix for case in old_development + old_holdout}
    rng = random.Random(SEED)
    cases = []
    for index in range(1 + TARGETS_PER_FAULT * len(FAULTS)):
        length = LENGTHS[index % len(LENGTHS)]
        boundary = index % 8 == 7
        for _ in range(10000):
            if index % 4 == 0:
                token = rng.randrange(64)
                prefix = (token,) * length
            else:
                prefix = tuple(rng.randrange(64) for _ in range(length))
            if prefix not in used:
                break
        else:
            raise ValueError('Unable to generate disjoint synthetic prefixes')
        used.add(prefix)
        continuation = tuple(rng.randrange(64) for _ in range(1 if boundary else 4))
        cases.append(Case(
            schema_version='0.1',
            test_id=f'mt.{index:03d}',
            prefix=prefix,
            continuation=continuation,
            protocol='first-token-boundary' if boundary else 'continuation',
        ))
    return tuple(cases)


def target_groups(cases):
    expected_count = 1 + TARGETS_PER_FAULT * len(FAULTS)
    if len(cases) != expected_count or cases[0].test_id != 'mt.000':
        raise ValueError('Unexpected multi-target case pool')
    return {
        fault: tuple(cases[1 + i * TARGETS_PER_FAULT:1 + (i + 1) * TARGETS_PER_FAULT])
        for i, fault in enumerate(FAULTS)
    }


def make_design(cases, *, source_digest, runner_digest):
    groups = target_groups(cases)
    body = {
        'version': VERSION,
        'model_seed': MODEL_SEED,
        'input_seed': SEED,
        'length_schedule': list(LENGTHS),
        'numerical_limits': {
            'centered_max_error': CENTERED_LIMIT,
            'max_kl': KL_LIMIT,
            'top1_rule': 'require_equal',
            'clean_repeat_count': 3,
        },
        'faults': {
            fault: {
                'operation': fault,
                'expected_verdict': 'rejected',
                'target_test_ids': [case.test_id for case in groups[fault]],
            }
            for fault in FAULTS
        },
        'control_test_id': cases[0].test_id,
        'case_descriptors': [
            case.descriptor().model_dump(mode='json') for case in cases
        ],
        'repetitions': REPETITIONS,
        'warmups': WARMUPS,
        'arm_order': 'alternate full-first and selected-first',
        'selection_contract': 'current reviewed trusted-local reference consumer',
        'source_harness_digest': source_digest,
        'runner_sha256': runner_digest,
        'scope_limit': (
            'synthetic local reference only; known cache-file/value/layout faults; '
            'not independent natural changes or serving-engine validation'
        ),
    }
    return {**body, 'design_id': digest(body)}


def _clock():
    return time.perf_counter_ns(), time.process_time_ns()


def _elapsed(start):
    return {
        'wall_ns': time.perf_counter_ns() - start[0],
        'cpu_ns': time.process_time_ns() - start[1],
    }


def _seconds(nanoseconds):
    return f'{nanoseconds / 1e9:.9f}'


def _render_result():
    rendered = json.dumps({'scope': 'multi-target-known-fault-study'},
                          sort_keys=True, separators=(',', ':'))
    return {'verdict': 'qualified', 'reason': 'OK', 'render_digest': digest(rendered)}


def _percent_saved(full, selected):
    return f'{(100 * (full - selected) / full) if full else 0.0:.6f}'


def _summarize(design, setup, scenarios):
    per_fault = {}
    full_rejections = caught_rejections = missed_rejections = unclear = 0
    expected_ok = True
    selection_ok = True
    for fault, rows in scenarios.items():
        measured = [row for row in rows if not row['warmup']]
        full_times = [row['trial']['timings']['full']['wall_ns'] for row in measured]
        selected_times = [row['trial']['timings']['selected']['wall_ns'] for row in measured]
        rejected = sum(len(row['trial']['comparison']['full_rejections'])
                       for row in measured)
        caught = sum(len(row['trial']['comparison']['caught_rejections'])
                     for row in measured)
        missed = sum(len(row['trial']['comparison']['missed_rejections'])
                     for row in measured)
        unclear_count = sum(len(row['trial']['comparison']['unclear_tests'])
                            for row in measured)
        full_rejections += rejected
        caught_rejections += caught
        missed_rejections += missed
        unclear += unclear_count
        outcomes = all(row['expected_outcomes_met'] for row in measured)
        expected_ok = expected_ok and outcomes
        fault_selection_ok = all(
            row['expected_selection_met']
            and row['target_rejections_caught']
            and row['trial']['comparison']['dependency_coverage_complete']
            and not row['trial']['comparison']['missed_nonpasses']
            and not row['trial']['comparison']['disagreements']
            and not row['trial']['comparison']['unclear_tests']
            and not row['trial']['comparison']['false_rejections']
            for row in measured
        )
        selection_ok = selection_ok and fault_selection_ok
        full_median = int(statistics.median(full_times))
        selected_median = int(statistics.median(selected_times))
        per_fault[fault] = {
            'distinct_target_prefixes': len(design['faults'][fault]['target_test_ids']),
            'full_rejection_observations': rejected,
            'caught_rejection_observations': caught,
            'missed_rejection_observations': missed,
            'unclear_test_observations': unclear_count,
            'expected_outcomes_met': outcomes,
            'expected_selection_and_comparison_met': fault_selection_ok,
            'full_median_seconds': _seconds(full_median),
            'selected_median_seconds': _seconds(selected_median),
            'measured_trial_reduction_percent': _percent_saved(full_median, selected_median),
            'selected_test_counts': [
                len(row['trial']['plan']['selected']) for row in measured
            ],
        }

    sample_totals = {'full': [], 'selected': []}
    for repetition in range(REPETITIONS):
        for branch in ('full', 'selected'):
            setup_ns = setup['common']['total']['wall_ns']
            if branch == 'selected':
                setup_ns += setup['selected_baseline']['wall_ns']
            warmup_ns = sum(
                rows[0]['trial']['timings'][branch]['wall_ns']
                for rows in scenarios.values()
            )
            measured_ns = sum(
                rows[repetition + 1]['trial']['timings'][branch]['wall_ns']
                for rows in scenarios.values()
            )
            sample_totals[branch].append(setup_ns + warmup_ns + measured_ns)

    full_total = sum(sample_totals['full'])
    selected_total = sum(sample_totals['selected'])
    distinct_targets = {
        test_id for item in design['faults'].values()
        for test_id in item['target_test_ids']
    }
    no_misses = missed_rejections == 0 and unclear == 0
    return {
        'version': VERSION,
        'design_id': design['design_id'],
        'faults': per_fault,
        'distinct_faulted_prefixes': len(distinct_targets),
        'full_rejection_observations': full_rejections,
        'caught_rejection_observations': caught_rejections,
        'missed_rejection_observations': missed_rejections,
        'unclear_test_observations': unclear,
        'all_expected_outcomes_met': expected_ok,
        'known_subset_no_misses_or_unclear': no_misses and expected_ok and selection_ok,
        'setup_inclusive_software_cost': {
            'full_wall_seconds_by_repeat': [_seconds(v) for v in sample_totals['full']],
            'selected_wall_seconds_by_repeat': [_seconds(v) for v in sample_totals['selected']],
            'full_wall_median_seconds': _seconds(statistics.median(sample_totals['full'])),
            'selected_wall_median_seconds': _seconds(statistics.median(sample_totals['selected'])),
            'wall_reduction_percent': _percent_saved(full_total, selected_total),
            'setup_charged_once_per_paired_campaign': True,
            'baseline_evidence_cost_charged_to_selection': True,
            'human_review_cost': 'unknown and excluded',
        },
        'overall_h2_supported': False,
        'qualification_authority': False,
        'scope': design['scope_limit'],
    }


def _run_test(model, inputs, by_id, identity, policy, test_id):
    if test_id == 'render':
        return _render_result()
    case = by_id[test_id]
    return probe(
        model, inputs.path_for_case(case), case, identity, policy,
    )


def run(output, lock):
    cases = build_cases()
    groups = target_groups(cases)
    runner_path = Path(__file__).resolve()
    runner_digest = hashlib.sha256(runner_path.read_bytes()).hexdigest()
    code_digest = harness_digest()
    design = make_design(cases, source_digest=code_digest, runner_digest=runner_digest)

    root = Path(output).absolute()
    if root.parent.resolve() != root.parent or root.exists() or root.is_symlink():
        raise ValueError('Expected a new local output directory with a trusted parent')
    root.mkdir()
    write_new(root / 'design.json', design)

    previous_threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        common_start = _clock()
        model = TinyTransformer(MODEL_SEED)
        producer = fingerprint_producer(model, dependency_lock=lock)
        policy = make_policy(cases, CENTERED_LIMIT, KL_LIMIT)
        catalog = reviewed_catalog(cases)
        descriptors = [case.descriptor().model_dump(mode='json') for case in cases]
        by_id = {case.test_id: case for case in cases}

        baseline_paths = {}
        baseline_state_root = root / 'states' / 'baseline'
        baseline_state_root.mkdir(parents=True)
        for case in cases:
            _, cache = model.full(case.prefix)
            path = baseline_state_root / case.test_id
            write_cache(path, cache, case, producer)
            baseline_paths[case.test_id] = path
        baseline_inputs = BoundInputs(descriptors, baseline_paths)
        old_measurement, candidate = measured_snapshot(
            model, producer, baseline_inputs, policy, lock=lock,
        )
        if candidate != producer:
            raise ValueError('Candidate identity changed during baseline setup')
        original_guard = baseline_guard(old_measurement, catalog)
        old = original_guard['effective_snapshot']
        common_setup = _elapsed(common_start)

        baseline_start = _clock()
        baseline_results = {
            test_id: _run_test(
                model, baseline_inputs, by_id, producer, policy, test_id,
            )
            for test_id in sorted(catalog['tests'])
        }
        baseline_valid = all(
            result['verdict'] == 'qualified' for result in baseline_results.values()
        )
        if not baseline_valid:
            raise ValueError('Clean baseline failed; no fault study was run')
        baseline_records = observations(
            catalog, old, baseline_results,
            run_id='multitarget-baseline',
            executed_at_utc=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        )
        baseline_doc = {
            'snapshot': old,
            'catalog': catalog,
            'prior': baseline_records,
            'results': baseline_results,
            'measurement': old_measurement,
            'guard': original_guard,
            'policy': policy.model_dump(mode='json'),
        }
        write_new(root / 'baseline.json', baseline_doc)
        baseline_setup = _elapsed(baseline_start)

        scenario_rows = {}
        setup = {'common': {}, 'selected_baseline': baseline_setup}
        total_scenarios = {}
        for fault, target_cases in groups.items():
            scenario_start = _clock()
            scenario_root = root / 'states' / fault
            scenario_root.mkdir(parents=True)
            active_paths = dict(baseline_paths)
            for case in target_cases:
                destination = scenario_root / case.test_id
                if fault == 'truncated':
                    file_fault(baseline_paths[case.test_id], destination, 'truncated')
                else:
                    _, cache = model.full(case.prefix)
                    altered = change_cache(cache, fault)
                    write_cache(destination, altered, case, producer)
                active_paths[case.test_id] = destination

            active_inputs = BoundInputs(descriptors, active_paths)
            measurement, scenario_identity = measured_snapshot(
                model, producer, active_inputs, policy, lock=lock,
            )
            if scenario_identity != producer:
                raise ValueError('Producer identity changed during fault preparation')
            guard = covered_guard(measurement, measurement['snapshot'], catalog)
            if guard['conflicts'] or not guard['coverage']['complete']:
                raise ValueError('Known-case coverage contract did not validate')
            new = guard['effective_snapshot']
            expected_selected = sorted(
                {cases[0].test_id} | {case.test_id for case in target_cases}
            )
            expected_other = set(catalog['tests']) - set(expected_selected)
            context = {
                'fault': fault,
                'target_test_ids': [case.test_id for case in target_cases],
                'target_prefix_digests': [
                    case.descriptor().prefix_digest for case in target_cases
                ],
                'expected_selected_test_ids': expected_selected,
                'measurement': measurement,
                'guard': guard,
                'snapshot': new,
            }
            context_dir = root / 'scenarios' / fault
            context_dir.mkdir(parents=True)
            write_new(context_dir / 'context.json', context)
            scenario_setup = _elapsed(scenario_start)
            setup['common'][fault] = scenario_setup

            def inspect(inputs=active_inputs):
                return measured_snapshot(
                    model, producer, inputs, policy, lock=lock,
                )[0]

            def execute(test_id, inputs=active_inputs, identity=scenario_identity):
                return _run_test(
                    model, inputs, by_id, identity, policy, test_id,
                )

            def guard_factory(measured=measurement):
                return covered_guard(measured, measured['snapshot'], catalog)

            rows = []
            for repetition in range(REPETITIONS + WARMUPS):
                trial_dir = context_dir / f'repeat-{repetition:02d}'
                trial_dir.mkdir()

                def persist(branch, payload, output_dir=trial_dir):
                    write_new(output_dir / f'{branch}.json', payload)

                trial = measure_trial(
                    old, new, catalog, baseline_records, execute, inspect,
                    order='full-first' if repetition % 2 == 0 else 'selected-first',
                    peak_memory=process_peak_working_set,
                    persist=persist,
                    guard_factory=guard_factory,
                )
                expected_results = {
                    test_id: (
                        'rejected' if test_id in context['target_test_ids']
                        else 'qualified'
                    )
                    for test_id in catalog['tests']
                }
                expected_ok = all(
                    trial['results']['full'][test_id]['verdict'] == verdict
                    for test_id, verdict in expected_results.items()
                )
                selected_exact = trial['plan']['selected'] == expected_selected
                targets_caught = all(
                    trial['comparison']['bundle']['outcomes'].get(test_id) == 'rejected'
                    for test_id in context['target_test_ids']
                )
                trial_record = {
                    'repetition': repetition,
                    'warmup': repetition < WARMUPS,
                    'expected_full_outcomes': expected_results,
                    'expected_outcomes_met': expected_ok,
                    'expected_selection_met': selected_exact,
                    'target_rejections_caught': targets_caught,
                    'trial': trial,
                }
                write_new(trial_dir / 'trial.json', trial_record)
                rows.append(trial_record)
            scenario_rows[fault] = rows

        setup['common']['total'] = {
            key: common_setup[key] + sum(item[key] for name, item in setup['common'].items()
                                         if name != 'total')
            for key in ('wall_ns', 'cpu_ns')
        }
        result = _summarize(design, setup, scenario_rows)
        result['setup_inclusive_software_cost']['common_setup_seconds'] = {
            'wall': _seconds(setup['common']['total']['wall_ns']),
            'cpu': _seconds(setup['common']['total']['cpu_ns']),
        }
        result['setup_inclusive_software_cost']['selected_baseline_seconds'] = {
            'wall': _seconds(baseline_setup['wall_ns']),
            'cpu': _seconds(baseline_setup['cpu_ns']),
        }
        result_body = result
        result_record = {**result_body, 'result_id': digest(result_body)}
        write_new(root / 'result.json', result_record)
        file_hashes = {
            path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob('*')) if path.is_file()
        }
        write_new(root / 'COMPLETE.json', {
            'version': VERSION,
            'files': file_hashes,
            'result_id': result_record['result_id'],
        })
        validated = read_result(root)
        return validated
    finally:
        torch.set_num_threads(previous_threads)


def read_result(directory):
    root = Path(directory).absolute()
    if root.resolve() != root or root.is_symlink() or not root.is_dir():
        raise ValueError('Expected a real local study directory')
    marker = strict_loads((root / 'COMPLETE.json').read_text(encoding='utf-8'))
    if set(marker) != {'version', 'files', 'result_id'} or marker['version'] != VERSION:
        raise ValueError('Unsupported or incomplete study marker')
    expected_files = set(marker['files'])
    actual_files = {
        path.relative_to(root).as_posix()
        for path in root.rglob('*') if path.is_file() and path.name != 'COMPLETE.json'
    }
    if expected_files != actual_files:
        raise ValueError('Study file inventory differs')
    for relative, expected_hash in marker['files'].items():
        path = root / Path(relative)
        if path.resolve() != path.absolute():
            raise ValueError('Redirected study file')
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
            raise ValueError('Study file checksum differs')
    record = strict_loads((root / 'result.json').read_text(encoding='utf-8'))
    body = {key: value for key, value in record.items() if key != 'result_id'}
    if record.get('result_id') != marker['result_id'] or digest(body) != marker['result_id']:
        raise ValueError('Study result identity differs')
    design = strict_loads((root / 'design.json').read_text(encoding='utf-8'))
    if design['design_id'] != body['design_id']:
        raise ValueError('Study result does not match frozen design')
    return body


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--out', help='New local output directory')
    action.add_argument('--read', help='Validate a completed local study')
    parser.add_argument('--lock', default='locks/windows-cp312-amd64.txt')
    args = parser.parse_args(argv)
    if args.read:
        print(json.dumps(read_result(args.read), indent=2, allow_nan=False))
        return 0
    result = run(args.out, args.lock)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['known_subset_no_misses_or_unclear'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
