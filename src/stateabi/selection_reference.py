"""Frozen T10 native reference campaign using the existing artifact probe.

No numerical harness duplication, no runtime substitute, no inherited T07
qualification. Requires the separately validated Windows CPU environment.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
from functools import lru_cache
import time
import uuid

import torch

from .benchmark import process_peak_working_set
from .canonical import canonical_bytes, digest, strict_loads
from .fingerprint import fingerprint_producer, execution_profile
from .policy import Case
from .qualification import harness_digest
from .reference import TinyTransformer
from .selection import VERSION, catalog, observations, snapshot
from .selection_guard import BoundInputs
from .selection_coverage import FIELD, baseline_guard, covered_guard
from .selection_study import measure_trial, research_gate, summarize
from .selection_runtime import thread_transition, state_contract, validate_scope
from .selection_protocol import DESIGN as LEGACY_DESIGN, GUARDED_DESIGN, COVERED_DESIGN, RUNTIME_DESIGN as DESIGN, STUDY_VERSION, GUARDED_VERSION, COVERED_VERSION, RUNTIME_VERSION, COLD_VERSION, V7_VERSION, V8_VERSION, RUNTIME_SCENARIOS as SCENARIOS, make_design, expected_outcomes, holdout_setup
from .study import change_cache, file_fault, make_policy, probe, write_cache, write_new


def _start():
    return time.perf_counter_ns(), time.process_time_ns()


def _elapsed(start):
    return {'wall_ns': time.perf_counter_ns() - start[0],
            'cpu_ns': time.process_time_ns() - start[1]}


def cases_for(split, count, *, excluded=(), version=RUNTIME_VERSION, case_pool='native'):
    """Own caller inputs and return fresh Case objects from immutable recipes.

    Only deterministic seeded input generation is memoized. No model, observed
    outcome, payload byte witness or runtime fingerprint enters this cache.
    Historical generated cases are unchanged; every native arm starts cold.
    """
    if split not in ('development', 'holdout') or type(count) is not int or not 1 <= count <= 128:
        raise ValueError('Invalid case split/count')
    prefixes = []
    for prefix in excluded:
        if (type(prefix) not in (tuple, list) or not 1 <= len(prefix) <= 256
                or any(type(token) is not int or not 0 <= token < 64 for token in prefix)):
            raise ValueError('Invalid excluded prefix')
        prefixes.append(tuple(prefix))
    recipes = _case_recipes(split, count, tuple(sorted(set(prefixes))), version, case_pool)
    return tuple(Case(schema_version='0.1', test_id=test_id, prefix=prefix,
                      continuation=tail, protocol=protocol)
                 for test_id, prefix, tail, protocol in recipes)


@lru_cache(maxsize=256)
def _case_recipes(split, count, excluded, version, case_pool):
    versions = (STUDY_VERSION, GUARDED_VERSION, COVERED_VERSION, RUNTIME_VERSION, COLD_VERSION, V7_VERSION, V8_VERSION)
    if split not in ('development', 'holdout') or type(count) is not int or not 1 <= count <= 128:
        raise ValueError('Invalid case split/count')
    if version not in versions:
        raise ValueError('Unsupported case version')
    if version in (COVERED_VERSION, RUNTIME_VERSION, COLD_VERSION, V7_VERSION, V8_VERSION):
        template = make_design(2, 2, version=version, case_pool=case_pool)
        if count > 64 or case_pool == 'mechanics' and count > 2:
            raise ValueError('Invalid covered case count')
    else:
        if case_pool != 'native': raise ValueError('Legacy case pool differs')
        template = LEGACY_DESIGN if version == STUDY_VERSION else GUARDED_DESIGN
    seen = set(excluded)
    for prior in versions[:versions.index(version)]:
        prior_dev = cases_for('development', 32, version=prior)
        prior_hold = cases_for('holdout', 64, excluded=[c.prefix for c in prior_dev], version=prior)
        seen.update(c.prefix for c in prior_dev + prior_hold)
    if version in (RUNTIME_VERSION, COLD_VERSION, V7_VERSION, V8_VERSION):
        prior_mechanics = {RUNTIME_VERSION: (COVERED_VERSION,),
                           COLD_VERSION: (COVERED_VERSION, RUNTIME_VERSION),
                           V7_VERSION: (COVERED_VERSION, RUNTIME_VERSION, COLD_VERSION),
                           V8_VERSION: (COVERED_VERSION, RUNTIME_VERSION, COLD_VERSION, V7_VERSION)}[version]
        for prior in prior_mechanics:
            prior_dev = cases_for('development', 2, version=prior, case_pool='mechanics')
            prior_hold = cases_for('holdout', 2, excluded=[c.prefix for c in prior_dev], version=prior, case_pool='mechanics')
            seen.update(c.prefix for c in prior_dev + prior_hold)
    if case_pool == 'mechanics':
        native_dev = cases_for('development', 32, version=version)
        native_hold = cases_for('holdout', 64, excluded=[c.prefix for c in native_dev], version=version)
        seen.update(c.prefix for c in native_dev + native_hold)
    rng = random.Random(template[split + '_seed'])
    result = []
    for i in range(count):
        length = template['lengths'][i % len(template['lengths'])]
        for attempt in range(10000):
            prefix = tuple(rng.randrange(64) for _ in range(length))
            if prefix not in seen:
                break
        else:
            raise ValueError('Distinct prefix generation exhausted')
        seen.add(prefix)
        boundary = i % template['boundary_every'] == template['boundary_every'] - 1
        tail = tuple(rng.randrange(64) for _ in range(1 if boundary else template['continuation_length']))
        result.append(Case(schema_version='0.1', test_id=f'{split}.{i:03d}', prefix=prefix,
                           continuation=tail, protocol='first-token-boundary' if boundary else 'continuation'))
    return tuple((case.test_id, tuple(case.prefix), tuple(case.continuation), case.protocol)
                 for case in result)


def reviewed_catalog(cases):
    tests = {c.test_id: {'definition_id': digest({'probe': 'reference.study.probe.v2',
                 'case': c.descriptor().model_dump(mode='json')}),
                 'dependencies': [FIELD, 'input.' + c.test_id], 'mandatory': index == 0}
             for index, c in enumerate(cases)}
    tests['render'] = {'definition_id': digest({'render': 'canonical-summary-option.v1'}),
                       'dependencies': [FIELD, 'render'], 'mandatory': False}
    return catalog(tests, review_id=digest({'design': DESIGN, 'dependency_rule':
        'all executable/scope fields shared; payload bytes and case descriptor per test; render option isolated'}))


def measured_snapshot(model, producer, inputs, policy, *, lock, render_mode='compact', transition=None):
    candidate = fingerprint_producer(model, dependency_lock=lock)
    return bound_measurement(producer, inputs, policy, candidate, render_mode=render_mode, transition=transition), candidate


def bound_measurement(producer, inputs, policy, candidate, *, render_mode='compact', transition=None):
    # Pure scope assembly from a fresh identity; caller owns its measurement.
    values = {'schema': digest({'selection': VERSION}), 'policy': policy.policy_id,
        'harness': harness_digest(), 'runtime': digest({'name': candidate.runtime_name,
            'version': candidate.runtime_version, 'build': candidate.runtime_build_digest}),
        'adapter': candidate.adapter_digest, 'weights': candidate.weights_digest,
        'config': candidate.config_digest, 'tokenizer': candidate.tokenizer_digest,
        'execution': candidate.execution_digest, 'device': digest({'device': candidate.device_identity}),
        'lock': candidate.dependency_lock_digest,
        'state_contract': state_contract(transition),
        'suite': policy.suite_digest, 'source': producer.fingerprint_id,
        'destination': candidate.fingerprint_id,
        'trust_domain': digest({'trust': 'declared-trusted-local-selection-study.v1'}),
        'render': digest({'mode': render_mode})}
    if transition is not None:
        validate_scope(transition, values, policy.policy_id)
    return inputs.measure(values)


def run_campaign(output, *, dependency_lock=None, development_count=32, holdout_count=64,
                 repetitions=5, progress=None, review_wall_ns=None, case_pool='native'):
    startup = _start()
    design = make_design(development_count, holdout_count, repetitions, version=RUNTIME_VERSION, case_pool=case_pool)
    review = {} if review_wall_ns is None else _copy(review_wall_ns)
    if type(review) is not dict or (review and (set(review) != {'full', 'selected'}
            or any(type(v) is not int or v < 0 for v in review.values()))):
        raise ValueError('Supply both nonnegative operator-measured review times')
    if type(repetitions) is not int or not 5 <= repetitions <= 20:
        raise ValueError('Expected 5â€“20 measured repetitions')
    if any(type(n) is not int or not 2 <= n <= 128 for n in (development_count, holdout_count)):
        raise ValueError('Expected 2â€“128 cases per split')
    development = cases_for('development', development_count, case_pool=case_pool)
    cases = {'development': development, 'holdout': cases_for('holdout', holdout_count,
                                                             excluded=[c.prefix for c in development], case_pool=case_pool)}
    all_prefixes = [c.prefix for split in cases.values() for c in split]
    if len(set(all_prefixes)) != len(all_prefixes):
        raise ValueError('Development/holdout prefix overlap; revise a new design version before execution')
    root = Path(output).absolute()
    if root.parent.resolve() != root.parent:
        raise ValueError('Redirected campaign output')
    root.mkdir()  # Create-once; no cleanup of another run.
    code_id = harness_digest()
    write_new(root / 'design.json', design)  # Persist BEFORE any observations.
    reservation = {'version': DESIGN['version'], 'design_id': digest(design),
        'harness_digest': code_id,
        'case_descriptors': [c.descriptor().model_dump(mode='json') for c in cases['holdout']],
        'scenarios': SCENARIOS['holdout'], 'review_wall_ns': review}
    # Reserve BOTH interventions and inputs before development observes outcomes.
    write_new(root / 'holdout-reservation.json', reservation)
    previous_threads = torch.get_num_threads()
    files = ['design.json', 'holdout-reservation.json']
    summaries, warmups = {}, {}
    setup = {'version': DESIGN['version'], 'design_id': digest(design),
             'splits': {}, 'review_wall_ns': review}
    try:
        torch.set_num_threads(1)
        model = TinyTransformer(DESIGN['model_seed'])
        producer = fingerprint_producer(model, dependency_lock=dependency_lock)
        source_execution = execution_profile()
        if digest(source_execution) != producer.execution_digest:
            raise ValueError('Producer execution profile drifted')
        write_new(root / 'producer.json', producer.model_dump(mode='json'))
        files.append('producer.json')
        setup['common_startup'] = _elapsed(startup)
        for split, split_cases in cases.items():
            if split == 'holdout':
                frozen = {'design_id': digest(design), 'harness_digest': code_id,
                          'development_summary_id': digest(summaries['development']),
                          'holdout_cases_id': digest([c.descriptor().model_dump(mode='json') for c in split_cases]),
                          'reservation_id': digest(reservation), 'review_wall_ns': review,
                          'limits': [DESIGN['centered_limit'], DESIGN['kl_limit']]}
                write_new(root / 'freeze.json', frozen)
                files.append('freeze.json')
            fixture_start = _start()
            directory = root / split
            directory.mkdir()
            policy = make_policy(split_cases, DESIGN['centered_limit'], DESIGN['kl_limit'])
            paths = {}
            for case in split_cases:
                _, cache = model.full(case.prefix)
                paths[case.test_id] = write_cache(directory / case.test_id, cache, case, producer)
            setup['splits'][split] = {'common_fixtures': _elapsed(fixture_start), 'scenarios': {}}
            baseline_start = _start()
            cat = reviewed_catalog(split_cases)
            descriptors = [c.descriptor().model_dump(mode='json') for c in split_cases]
            baseline_inputs = BoundInputs(descriptors, paths)
            def observe(inputs=baseline_inputs, render_mode='compact', transition=None):
                return measured_snapshot(model, producer, inputs, policy,
                                         lock=dependency_lock, render_mode=render_mode, transition=transition)
            old_measurement, candidate = observe()
            old_guard = baseline_guard(old_measurement, cat)
            old = old_guard['effective_snapshot']
            if candidate != producer:
                raise ValueError('Identity changed during fixture setup')
            by_id = {c.test_id: c for c in split_cases}
            def execute(test_id, inputs=baseline_inputs, render_mode='compact', identity=candidate, transition=None):
                if test_id == 'render':
                    text = json.dumps({'scope': 'selection-research'}, sort_keys=True,
                                      indent=2 if render_mode == 'pretty' else None)
                    return {'verdict': 'qualified', 'reason': 'OK', 'render_digest': digest(text)}
                return probe(model, inputs.path_for_case(by_id[test_id]), by_id[test_id], identity, policy, transition=transition)
            baseline_results = {test_id: execute(test_id) for test_id in sorted(cat['tests'])}
            if any(r['verdict'] != 'qualified' for r in baseline_results.values()) or observe()[0] != old_measurement:
                raise ValueError('Baseline controls failed or identity drifted')
            stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            baseline_run = str(uuid.uuid4())
            prior = observations(cat, old, baseline_results, run_id=baseline_run, executed_at_utc=stamp)
            baseline_file = split + '/baseline.json'
            write_new(root / baseline_file, {'snapshot': old, 'catalog': cat, 'prior': prior,
                'results': baseline_results, 'policy': policy.model_dump(mode='json'), 'measurement': old_measurement, 'guard': old_guard,
                'case_descriptors': [c.descriptor().model_dump(mode='json') for c in split_cases]})
            files.append(baseline_file)
            setup['splits'][split]['selected_baseline'] = _elapsed(baseline_start)
            summaries[split] = {}
            # Fault target is deliberately NOT the mandatory smoke case.
            target = split_cases[-1]
            if len(split_cases) < 2:
                raise ValueError('Study requires at least two cases per split')
            for family, spec in SCENARIOS[split].items():
                if progress:
                    progress(f'{split}: {family}')
                scenario_start = _start()
                action = spec['action']
                torch.set_num_threads(2 if action in ('threads', 'threads_fault') else 1)
                active_paths, active_prior = dict(paths), _copy(prior)
                mode = 'pretty' if action == 'render' else 'compact'
                if action in ('value_shift', 'roundtrip', 'swap_kv', 'swap_layers', 'hidden_swap_heads', 'threads_fault'):
                    if action == 'threads_fault': torch.set_num_threads(1)
                    _, cache = model.full(target.prefix)
                    if action == 'threads_fault': torch.set_num_threads(2)
                    active_paths[target.test_id] = write_cache(directory / (family + '.artifact'),
                        change_cache(cache, 'swap_heads' if action == 'hidden_swap_heads' else 'value_shift' if action == 'threads_fault' else action), target, producer)
                if action == 'truncated':
                    destination = directory / (family + '.artifact')
                    file_fault(paths[target.test_id], destination, 'truncated')
                    active_paths[target.test_id] = destination
                if action == 'invalid_prior':
                    active_prior[-1]['result_id'] = digest('corrupt prior seal')
                active_inputs = BoundInputs(descriptors, active_paths)
                identity = fingerprint_producer(model, dependency_lock=dependency_lock)
                transition = (thread_transition(producer, identity, source_execution,
                    execution_profile(), policy.policy_id) if action in ('threads', 'threads_fault') else None)
                def inspect():
                    measured, _ = observe(active_inputs, mode, transition)
                    return measured
                # Avoid a redundant second fingerprint of this same initial scope.
                # Each timed branch still freshly measures before AND after execution.
                measured = bound_measurement(producer, active_inputs, policy, identity,
                    render_mode=mode, transition=transition)
                def report():
                    values = dict(measured['snapshot']['values'])
                    if action == 'unknown':
                        values['unobserved.extension'] = digest('explicit unknown dependency injection')
                    if action == 'hidden_swap_heads':
                        values['input.' + target.test_id] = old['values']['input.' + target.test_id]
                    return snapshot(values)
                guard_start = _start()
                reported = report()
                guarded = covered_guard(measured, reported, cat)
                new = guarded['effective_snapshot']
                context_file = f'{split}/{family}.context.json'
                write_new(root / context_file, {'snapshot': new, 'prior': active_prior, 'guard': guarded, 'transition': transition or {}})
                files.append(context_file)
                guard_setup = _elapsed(guard_start)
                setup['splits'][split]['scenarios'][family] = _elapsed(scenario_start)
                # Observer reconciliation/context records are selection-only setup.
                for clock, cost in guard_setup.items():
                    setup['splits'][split]['scenarios'][family][clock] -= cost
                    setup['splits'][split]['selected_baseline'][clock] += cost
                trial_records = []
                for repeat in range(repetitions + 1):
                    if harness_digest() != code_id or (root / 'design.json').read_bytes() != canonical_bytes(design):
                        raise ValueError('Frozen design/source changed')
                    if (root / 'holdout-reservation.json').read_bytes() != canonical_bytes(reservation):
                        raise ValueError('Reserved holdout changed')
                    if split == 'holdout' and (root / 'freeze.json').read_bytes() != canonical_bytes(frozen):
                        raise ValueError('Holdout freeze changed')
                    def persist(branch, payload):
                        name = f'{split}/{family}.{repeat}.{branch}.json'
                        write_new(root / name, payload)
                        files.append(name)
                    trial = measure_trial(old, new, cat, active_prior,
                        lambda test_id: execute(test_id, active_inputs, mode, identity, transition), inspect,
                        guard_factory=lambda: covered_guard(measured, report(), cat),
                        order='full-first' if repeat % 2 == 0 else 'selected-first',
                        peak_memory=process_peak_working_set, persist=persist)
                    expected = expected_outcomes(split, family, cat['tests'], version=RUNTIME_VERSION)
                    trial['expected_oracle_outcomes_met'] = all(
                        trial['results']['full'][t]['verdict'] == v for t, v in expected.items())
                    trial['warmup'] = repeat == 0
                    filename = f'{split}/{family}.{repeat}.json'
                    write_new(root / filename, trial)
                    files.append(filename)
                    if repeat:
                        trial_records.append(trial)
                    elif split == 'holdout':
                        warmups[family] = {b: {k: trial['timings'][b][k] for k in ('wall_ns', 'cpu_ns')}
                                           for b in ('full', 'selected')}
                summary = summarize(trial_records)
                summary['expected_oracle_outcomes_met'] = all(t['expected_oracle_outcomes_met'] for t in trial_records)
                summaries[split][family] = summary
            torch.set_num_threads(1)
            if fingerprint_producer(model, dependency_lock=dependency_lock) != producer:
                raise ValueError('Producer changed during campaign')
        holdout = summaries['holdout']
        controls = (all(v['expected_oracle_outcomes_met'] for groups in summaries.values() for v in groups.values())
                    and holdout['observer_omission']['missed_rejections'] == 0
                    and holdout['observer_omission']['caught_rejections'] == repetitions
                    and holdout['observer_omission']['reconciled_full_retest_trials'] == repetitions)
        charged_setup = holdout_setup(setup, design, warmups)
        write_new(root / 'setup.json', setup)
        files.append('setup.json')
        result = {'version': DESIGN['version'], 'design_id': digest(design), 'summaries': summaries,
            'experimental_controls_met': controls, 'h2': research_gate(holdout, charged_setup, version=RUNTIME_VERSION),
            'native_default_design_completed': not design['reduced_scope'],
            'qualification_authority': False, 'scope': 'tiny reference; trusted batch measurements, not T07 evidence'}
        write_new(root / 'result.json', result)
        files.append('result.json')
        write_new(root / 'COMPLETE.json', {'version': DESIGN['version'],
            'files': {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in files}})
        return result
    finally:
        torch.set_num_threads(previous_threads)


def _copy(value):
    return strict_loads(canonical_bytes(value).decode('utf-8'))
