"""Opt-in research summaries and selector experiments; never admission evidence.

No tensor dependency, file access or mutation of supplied observations. These
views describe supplied records; they do not authenticate or qualify them.
"""
import math
import re
import time

from .canonical import digest


STEPS = {
    'OK': 'Review the exact tested scope and unresolved checks before extending it.',
    'E_MODEL': 'Compare measured weights, configuration and token-contract identities.',
    'E_PREFIX': 'Check token-history, position and mask bindings against the capture.',
    'E_LAYOUT': 'Check declared axes, geometry and dtype; use only supported transforms.',
    'E_INTEGRITY': 'Preserve the original files; compare payload and manifest digests.',
    'E_NUMERIC': 'Inspect the first failing step with the frozen limits and clean controls.',
    'E_CLEAN_UNSTABLE': 'Repeat clean controls in a fixed environment before interpreting candidate errors.',
    'E_IMPORT_UNPROVEN': 'Inspect full/step counters and cache-prefix preservation.',
    'E_DEP_UNKNOWN': 'Measure missing dependencies and run fresh full directional qualification.',
    'E_EVIDENCE': 'Check mandatory cases, direction, policy and run bindings for completeness.',
    'E_SCHEMA': 'Validate versioned metadata without repairing the original evidence.',
    'E_LIMIT': 'Check the declared resource bounds; do not silently raise them.',
    'E_IO': 'Check local file availability and permissions; retain the failed run.',
}


def explain(result):
    """A privacy-preserving view of T06 diagnostics; no inferred root cause."""
    code = result.get('reason', 'E_EVIDENCE')
    if code not in STEPS:
        code = 'E_EVIDENCE'
    facts = {}
    for key in ('expected_steps', 'compared_steps', 'cached_steps', 'clean_runs',
                'candidate_full_calls', 'candidate_step_calls', 'first_failing_step'):
        value = result.get(key)
        if type(value) is int and value >= (1 if key == 'first_failing_step' else 0):
            facts[key] = value
    for key in ('identity_checked', 'identity_stable', 'clean_controls_valid', 'import_proven'):
        if type(result.get(key)) is bool:
            facts[key] = result[key]
    # Whitelist numeric aggregates: never copy arbitrary report text or raw inputs.
    metrics = result.get('metrics', {})
    for key in ('max_raw_error', 'max_centered_error', 'kl'):
        value = metrics.get(key) if isinstance(metrics, dict) else None
        if type(value) in (int, float) and math.isfinite(value) and value >= 0:
            facts[key] = value
    return {'version': 'diagnostic-view.v1', 'reason': code, 'observed': facts,
            'suspected_causes': [], 'next_checks': [STEPS[code]],
            'root_cause_established': False}


def coverage(scope, rows, *, required_ids, unresolved):
    """Summarize explicit per-case metadata, preserving correlations and holes.

    rows: test_id, prefix_digest, prefix_length, steps, protocol, fault, verdict.
    scope must identify model revision, directional pair, precision, policy and
    harness. A cross-product of displayed lengths/protocols is NOT implied.
    """
    keys = {'model_revision', 'source_fingerprint_id', 'destination_fingerprint_id',
            'dtype', 'policy_id', 'harness_digest'}
    if set(scope) != keys or any(type(v) is not str or not v for v in scope.values()):
        raise ValueError('Expected complete explicit coverage scope')
    if scope['dtype'] != 'float32' or any(not re.fullmatch('sha256:[0-9a-f]{64}', scope[k])
            for k in ('source_fingerprint_id', 'destination_fingerprint_id', 'policy_id', 'harness_digest')):
        raise ValueError('Invalid coverage precision/identity')
    required = tuple(required_ids)
    if not required or len(set(required)) != len(required) or any(type(v) is not str or not v for v in required):
        raise ValueError('Required test IDs must be distinct')
    records = []
    expected = {'test_id', 'prefix_digest', 'prefix_length', 'steps', 'protocol', 'fault', 'verdict'}
    for row in rows:
        if set(row) != expected or row['test_id'] not in required:
            raise ValueError('Unexpected coverage row')
        if any(type(row[k]) is not str or not row[k] for k in ('test_id', 'prefix_digest', 'fault')):
            raise ValueError('Invalid coverage identifier')
        if not re.fullmatch('sha256:[0-9a-f]{64}', row['prefix_digest']):
            raise ValueError('Expected a prefix digest, not raw input')
        if (type(row['prefix_length']) is not int or not 1 <= row['prefix_length'] <= 256
                or type(row['steps']) is not int or not 1 <= row['steps'] <= 16
                or row['protocol'] not in ('continuation', 'first-token-boundary')
                or (row['protocol'] == 'first-token-boundary' and row['steps'] != 1)
                or row['verdict'] not in ('qualified', 'rejected', 'inconclusive')):
            raise ValueError('Invalid coverage observation')
        records.append(dict(row))
    if len({r['test_id'] for r in records}) != len(records):
        raise ValueError('Duplicate coverage test IDs')
    unresolved = list(unresolved)
    if any(type(v) is not str or not v for v in unresolved):
        raise ValueError('Unresolved checks must be named')
    missing = sorted(set(required) - {r['test_id'] for r in records})
    return {'version': 'coverage-view.v1', 'scope': dict(scope),
            'observations': sorted(records, key=lambda r: r['test_id']),
            'required_count': len(required), 'observed_count': len(records),
            'distinct_prefix_clusters': len({r['prefix_digest'] for r in records}),
            'missing_test_ids': missing, 'unresolved_checks': unresolved,
            'independent_trial_count_established': False, 'qualification_authority': False}


def report_coverage(bundle, producer, candidate, *, unresolved):
    """Coverage view of a revalidated T07 report, without modifying stored bytes.

    Ordinary case records do not declare fault injection: report it as undeclared
    rather than inventing fault-family coverage. Caller supplies the measured
    fingerprint records; both IDs must match the stored directional scope.
    """
    from .reports import _validated
    from .schemas import EnvironmentFingerprint
    bundle = _validated(bundle)
    producer = EnvironmentFingerprint.model_validate(producer.model_dump(mode='json'))
    candidate = EnvironmentFingerprint.model_validate(candidate.model_dump(mode='json'))
    scope = bundle.context.scope
    if (producer.fingerprint_id != scope.source_fingerprint_id
            or candidate.fingerprint_id != scope.destination_fingerprint_id):
        raise ValueError('Coverage fingerprints do not match report direction')
    bindings = {b.case.test_id: b.case for b in bundle.context.bindings}
    rows = []
    for observation in bundle.observations:
        ev = observation.evidence
        case = bindings[ev.test_id]
        rows.append({'test_id': ev.test_id, 'prefix_digest': case.prefix_digest,
                     'prefix_length': case.prefix_length, 'steps': case.steps,
                     'protocol': case.protocol, 'fault': 'undeclared', 'verdict': ev.status})
    view = coverage({'model_revision': candidate.model_revision,
        'source_fingerprint_id': producer.fingerprint_id,
        'destination_fingerprint_id': candidate.fingerprint_id, 'dtype': candidate.dtype,
        'policy_id': scope.policy_id, 'harness_digest': scope.harness_digest}, rows,
        required_ids=bundle.policy.mandatory_test_ids,
        unresolved=[*unresolved, 'fault families are not declared by ordinary policy evidence'])
    return {**view, 'report_id': bundle.report.report_id}


def select_shadow(old, new, catalog, *, mandatory, prior_valid, shared):
    """Conservative selection for a shadow experiment only.

    Caller supplies a reviewed dependency catalog, never guessed from outcomes.
    Empty/unknown dependency coverage, changed shared executables, schema,
    policy or harness always selects the entire catalog. No evidence inheritance.
    """
    if any(not isinstance(v, dict) for v in (old, new, catalog)) or any(
            type(v) not in (list, tuple, set, frozenset) or any(type(k) is not str for k in v)
            for v in catalog.values()):
        raise ValueError('Expected explicit dependency mappings')
    all_tests = set(catalog)
    if not all_tests or any(type(t) is not str or not t for t in all_tests):
        raise ValueError('Empty/invalid catalog')
    mandatory, prior_valid, shared = set(mandatory), set(prior_valid), set(shared)
    if not mandatory or not mandatory <= all_tests or not prior_valid <= all_tests:
        raise ValueError('Unknown test IDs')
    dependencies = {k: set(v) for k, v in catalog.items()}
    changed = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
    known = set(old) & set(new)
    special = {'schema', 'policy', 'harness'}
    complete = (old.keys() == new.keys() and special <= known and shared <= known
                and all(type(v) is str and v for v in [*old.values(), *new.values()])
                and all(d and d <= known | {'*'} for d in dependencies.values())
                and known <= set().union(*dependencies.values()) | shared | special)
    full = not complete or bool(changed & (shared | special))
    if full:
        selected = all_tests
    else:
        selected = all_tests - prior_valid
        if changed:
            selected |= mandatory | {t for t, d in dependencies.items() if '*' in d or d & changed}
    body = {'version': 'shadow-selection.v1', 'old': dict(old), 'new': dict(new),
            'catalog': {k: sorted(v) for k, v in sorted(dependencies.items())},
            'mandatory': sorted(mandatory), 'prior_valid': sorted(prior_valid), 'shared': sorted(shared),
            'selected': sorted(selected), 'full_retest': full, 'qualification_authority': False}
    return {**body, 'plan_id': digest(body)}


def evaluate_shadow(plan, run_test):
    """Freeze selection, then execute BOTH full and selected suites from fresh state.

    run_test(test_id) must independently reconstruct each test and return a
    verdict string. Exceptions propagate: incomplete experiments have no result.
    Timings are actual standalone calls, not summed historical per-test timings.
    No savings claim or statistical gate is derived from this single sample.
    """
    frozen = {k: v for k, v in plan.items() if k != 'plan_id'}
    if digest(frozen) != plan.get('plan_id'):
        raise ValueError('Selection plan changed')
    recomputed = select_shadow(plan['old'], plan['new'], plan['catalog'],
        mandatory=plan['mandatory'], prior_valid=plan['prior_valid'], shared=plan['shared'])
    if recomputed != plan:
        raise ValueError('Invalid selection plan')
    plan_id, selected = plan['plan_id'], tuple(plan['selected'])
    catalog = tuple(sorted(plan['catalog']))

    def execute(ids):
        start = time.perf_counter_ns()
        outcomes = {}
        for test_id in ids:
            verdict = run_test(test_id)
            if verdict not in ('qualified', 'rejected', 'inconclusive'):
                raise ValueError('Invalid measured verdict')
            outcomes[test_id] = verdict
        return outcomes, time.perf_counter_ns() - start

    full, full_ns = execute(catalog)
    partial, selected_ns = execute(selected)
    missed = sorted(t for t, v in full.items() if v != 'qualified' and t not in partial)
    disagreements = sorted(t for t in partial if partial[t] != full[t])
    return {'version': 'shadow-comparison.v1', 'plan_id': plan_id,
            'full': full, 'selected': partial, 'missed_nonpasses': missed,
            'disagreements': disagreements, 'full_wall_ns': full_ns,
            'selected_wall_ns': selected_ns, 'execution_delta_ns': full_ns - selected_ns,
            'selection_overhead_included': False, 'qualification_authority': False,
            'savings_claim_established': False}


def measure_shadow(old, new, catalog, run_test, *, mandatory, prior_valid, shared):
    """One measured shadow sample including selection cost; repeat externally.

    Caller freezes cases/change family before this call. Full always runs first;
    ordering/cache effects and the cost of this experimental oracle are separate
    from hypothetical selected-only execution. No result authorizes selection.
    """
    start = time.perf_counter_ns()
    plan = select_shadow(old, new, catalog, mandatory=mandatory,
                         prior_valid=prior_valid, shared=shared)
    selection_ns = time.perf_counter_ns() - start
    result = evaluate_shadow(plan, run_test)
    return {**result, 'selection_wall_ns': selection_ns,
            'selected_total_wall_ns': selection_ns + result['selected_wall_ns'],
            'total_delta_ns': result['full_wall_ns'] - selection_ns - result['selected_wall_ns'],
            'selection_overhead_included': True}
