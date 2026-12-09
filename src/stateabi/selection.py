"""T10 dependency-bound research selection and provenance, never admission.

Versioned JSON records use the existing restricted canonical encoding. The
default T07 aggregator remains fresh-only. A catalog is an explicit local review
contract, not proof that its dependency declarations are scientifically complete.
"""
from datetime import datetime
import re

from .canonical import canonical_bytes, digest, strict_loads
from .research_tools import select_shadow

VERSION = 'selection.v1'
# All executable/semantic/directional scope changes are shared in this version.
CRITICAL = frozenset({'schema', 'policy', 'harness', 'runtime', 'adapter', 'weights',
    'config', 'tokenizer', 'execution', 'device', 'lock', 'state_contract', 'suite',
    'source', 'destination', 'trust_domain'})
VERDICTS = ('qualified', 'rejected', 'inconclusive')
MAX_TESTS = 256


def _own(value):
    raw = canonical_bytes(value)
    if len(raw) > 8 * 1024 * 1024:
        raise ValueError('Selection record exceeds 8 MiB')
    return strict_loads(raw.decode('utf-8'))


def _keys(value, expected):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError('Missing or unknown selection fields')


def _name(value):
    if type(value) is not str or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,128}', value):
        raise ValueError('Invalid selection identifier')


def _digest(value):
    if type(value) is not str or not re.fullmatch('sha256:[0-9a-f]{64}', value):
        raise ValueError('Invalid content identity')


def _sealed(body, field):
    body = _own(body)
    return {**body, field: digest(body)}


def _validate_seal(value, field, fields):
    value = _own(value)
    _keys(value, {*fields, field})
    _digest(value[field])
    if value['version'] != VERSION or digest({k: v for k, v in value.items() if k != field}) != value[field]:
        raise ValueError('Unsupported version or content identity mismatch')
    return value


def snapshot(values):
    """Missing identities may be represented, but can never support inheritance."""
    if type(values) is not dict or not 1 <= len(values) <= 512:
        raise ValueError('Expected bounded dependency values')
    for key, value in values.items():
        _name(key)
        _digest(value)
    return _sealed({'version': VERSION, 'values': values}, 'snapshot_id')


def validate_snapshot(value):
    data = _validate_seal(value, 'snapshot_id', ('version', 'values'))
    if snapshot(data['values']) != data:
        raise ValueError('Invalid snapshot')
    return data


def catalog(tests, *, review_id):
    """tests maps test ID to definition_id, dependencies, mandatory.

    Dependencies include all CRITICAL fields automatically. '*' additionally
    binds every observed field. Empty/unknown declarations force full retesting.
    review_id binds a documented local review; this API does not certify it.
    """
    _digest(review_id)
    if type(tests) is not dict or not 1 <= len(tests) <= MAX_TESTS:
        raise ValueError('Expected 1–256 tests')
    tests = _own(tests)
    for key, item in tests.items():
        _name(key)
        _keys(item, ('definition_id', 'dependencies', 'mandatory'))
        _digest(item['definition_id'])
        deps = item['dependencies']
        if type(deps) is not list or len(deps) > 512 or any(type(d) is not str for d in deps):
            raise ValueError('Invalid dependency declaration')
        if len(set(deps)) != len(deps) or type(item['mandatory']) is not bool:
            raise ValueError('Duplicate dependencies or invalid control flag')
        for dep in deps:
            if dep != '*':
                _name(dep)
        item['dependencies'] = sorted(deps)
    if not any(t['mandatory'] for t in tests.values()):
        raise ValueError('At least one mandatory control required')
    return _sealed({'version': VERSION, 'tests': tests, 'review_id': review_id}, 'catalog_id')


def validate_catalog(value):
    data = _validate_seal(value, 'catalog_id', ('version', 'tests', 'review_id'))
    if catalog(data['tests'], review_id=data['review_id']) != data:
        raise ValueError('Noncanonical catalog')
    return data


def dependencies(cat, test_id, snap):
    declared = set(cat['tests'][test_id]['dependencies'])
    return (set(snap['values']) if '*' in declared else declared) | CRITICAL


def observation(cat, snap, test_id, *, run_id, executed_at_utc, verdict, result_id):
    """Bind an actual callback result to its original run and observed values.

    The caller must have obtained verdict from the validated harness; result_id
    links its retained full result. These records are research observations,
    not cryptographically authenticated T07 evidence. Original records are fresh.
    """
    cat, snap = validate_catalog(cat), validate_snapshot(snap)
    return _observation(cat, snap, test_id, run_id=run_id, executed_at_utc=executed_at_utc,
                        verdict=verdict, result_id=result_id)


def observations(cat, snap, results, *, run_id, executed_at_utc):
    """Own/validate shared scope once; every individual result still gets sealed."""
    cat, snap, results = validate_catalog(cat), validate_snapshot(snap), _own(results)
    if type(results) is not dict or len(results) > MAX_TESTS:
        raise ValueError('Expected bounded batch results')
    return [_observation(cat, snap, t, run_id=run_id, executed_at_utc=executed_at_utc,
                         verdict=r['verdict'], result_id=digest(r)) for t, r in sorted(results.items())]


def _observation(cat, snap, test_id, *, run_id, executed_at_utc, verdict, result_id):
    # Private: callers have validated and own these scope dictionaries.
    _name(run_id)
    _digest(result_id)
    if test_id not in cat['tests'] or verdict not in VERDICTS:
        raise ValueError('Unknown test or verdict')
    if type(executed_at_utc) is not str or not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', executed_at_utc):
        raise ValueError('Expected UTC execution timestamp')
    datetime.strptime(executed_at_utc, '%Y-%m-%dT%H:%M:%SZ')
    dep_values = {k: snap['values'][k] for k in sorted(dependencies(cat, test_id, snap)) if k in snap['values']}
    return _sealed({'version': VERSION, 'catalog_id': cat['catalog_id'], 'snapshot_id': snap['snapshot_id'],
        'test_id': test_id, 'definition_id': cat['tests'][test_id]['definition_id'],
        'dependency_values': dep_values, 'run_id': run_id, 'executed_at_utc': executed_at_utc,
        'verdict': verdict, 'result_id': result_id, 'origin': 'fresh'}, 'observation_id')


def validate_observation(value, cat, snap):
    return _validate_observation(value, validate_catalog(cat), validate_snapshot(snap))


def validate_observations(values, cat, snap):
    """Validate shared scope once while checking every original record seal.

    This owns its inputs and returns new records. It is not a cross-run cache,
    and does not infer execution, ignore malformed records or deduplicate them.
    """
    cat, snap = validate_catalog(cat), validate_snapshot(snap)
    if type(values) is not list or len(values) > MAX_TESTS:
        raise ValueError('Expected bounded observation records')
    return [_validate_observation(value, cat, snap) for value in values]


def _validate_observation(value, cat, snap):
    data = _validate_seal(value, 'observation_id', ('version', 'catalog_id', 'snapshot_id', 'test_id',
        'definition_id', 'dependency_values', 'run_id', 'executed_at_utc', 'verdict', 'result_id', 'origin'))
    expected = _observation(cat, snap, data['test_id'], **{k: data[k] for k in
        ('run_id', 'executed_at_utc', 'verdict', 'result_id')})
    if expected != data:
        raise ValueError('Observation provenance or dependency values differ')
    return data


def plan_selection(old, new, cat, prior):
    """Malformed/stale/duplicate prior observations cause fresh retesting.

    Snapshot/catalog parse errors are usage failures. A structurally valid but
    incomplete dependency map selects ALL and cannot pass the research gate.
    """
    old, new, cat = validate_snapshot(old), validate_snapshot(new), validate_catalog(cat)
    if type(prior) is not list or len(prior) > MAX_TESTS:
        raise ValueError('Expected bounded prior records')
    records, duplicated, invalid = {}, set(), []
    for index, raw in enumerate(prior):
        try:
            record = _validate_observation(raw, cat, old)
            test_id = record['test_id']
            if test_id in records:
                duplicated.add(test_id)
            records[test_id] = record
        except (ValueError, KeyError, TypeError):
            invalid.append(index)
    for test_id in duplicated:
        records.pop(test_id, None)
    values = old['values'].keys() | new['values'].keys()
    declared = set().union(*(set(t['dependencies']) - {'*'} for t in cat['tests'].values()))
    complete = (old['values'].keys() == new['values'].keys() and CRITICAL <= set(old['values'])
                and values <= declared | CRITICAL and declared <= values
                and all(t['dependencies'] for t in cat['tests'].values()))
    eligible = {key: record for key, record in records.items() if record['verdict'] == 'qualified'
        and record['dependency_values'] == {d: new['values'][d] for d in dependencies(cat, key, new)
                                           if d in new['values']}}
    # Reuse the starter's conservative selection algorithm, with the review
    # contract's global dependencies enforced rather than supplied by callers.
    shadow = select_shadow(old['values'], new['values'],
        {t: sorted(dependencies(cat, t, old) | dependencies(cat, t, new)) for t in cat['tests']},
        mandatory=[t for t, v in cat['tests'].items() if v['mandatory']],
        prior_valid=list(eligible), shared=CRITICAL)
    selected = sorted(cat['tests']) if not complete or invalid else shadow['selected']
    inherited = {t: eligible[t]['observation_id'] for t in sorted(set(cat['tests']) - set(selected))}
    return _sealed({'version': VERSION, 'old_snapshot_id': old['snapshot_id'],
        'new_snapshot_id': new['snapshot_id'], 'catalog_id': cat['catalog_id'],
        'selected': selected, 'inherited': inherited, 'coverage_complete': complete,
        'invalid_prior_indices': invalid, 'duplicate_prior_tests': sorted(duplicated),
        'qualification_authority': False}, 'plan_id')


def assemble(plan, old, new, cat, prior, fresh, *, run_id):
    """Keep original observation/run IDs; inheritance is a separate reference."""
    old, new, cat = validate_snapshot(old), validate_snapshot(new), validate_catalog(cat)
    plan = _own(plan)
    if plan_selection(old, new, cat, prior) != plan:
        raise ValueError('Plan differs from current scope/evidence')
    _name(run_id)
    if type(fresh) is not list or len(fresh) > MAX_TESTS:
        raise ValueError('Expected bounded fresh observations')
    if any(type(v) is dict and v.get('run_id') == run_id for v in prior):
        raise ValueError('Candidate run must have new provenance')
    prior_by_id = {}
    for raw in prior:
        try:
            valid = _validate_observation(raw, cat, old)
            prior_by_id[valid['observation_id']] = valid
        except (ValueError, KeyError, TypeError):
            continue
    fresh_by_test = {}
    for item in fresh:
        item = _validate_observation(item, cat, new)
        if (item['run_id'] != run_id or item['test_id'] not in plan['selected']
                or item['test_id'] in fresh_by_test):
            raise ValueError('Duplicate, stale, unselected or wrong-run fresh observation')
        fresh_by_test[item['test_id']] = item
    inherited = []
    outcomes = {k: v['verdict'] for k, v in fresh_by_test.items()}
    for test_id, observation_id in plan['inherited'].items():
        original = prior_by_id[observation_id]
        inherited.append({'test_id': test_id, 'original': original})
        outcomes[test_id] = original['verdict']
    missing = sorted(set(cat['tests']) - set(outcomes))
    return _sealed({'version': VERSION, 'plan_id': plan['plan_id'], 'run_id': run_id,
        'fresh': [fresh_by_test[k] for k in sorted(fresh_by_test)], 'inherited': inherited,
        'outcomes': outcomes, 'missing_tests': missing, 'qualification_authority': False}, 'bundle_id')


def compare_full(plan, old, new, cat, prior, fresh, full, *, selected_run_id, full_run_id):
    """Full retest required; incomplete or divergent experiments never pass."""
    if full_run_id == selected_run_id or any(type(v) is dict and v.get('run_id') == full_run_id for v in prior):
        raise ValueError('Full oracle must have independent fresh run provenance')
    old, new, cat = validate_snapshot(old), validate_snapshot(new), validate_catalog(cat)
    bundle = assemble(plan, old, new, cat, prior, fresh, run_id=selected_run_id)
    if type(full) is not list or len(full) > MAX_TESTS:
        raise ValueError('Expected bounded full oracle')
    oracle = {}
    for item in full:
        item = _validate_observation(item, cat, new)
        if item['run_id'] != full_run_id or item['test_id'] in oracle:
            raise ValueError('Wrong-run or duplicate oracle observation')
        oracle[item['test_id']] = item
    missing = sorted(set(cat['tests']) - set(oracle))
    differences = sorted(t for t in oracle if bundle['outcomes'].get(t) != oracle[t]['verdict'])
    missed = sorted(t for t in oracle if oracle[t]['verdict'] != 'qualified'
                    and bundle['outcomes'].get(t) != oracle[t]['verdict'])
    rejected = sorted(t for t in oracle if oracle[t]['verdict'] == 'rejected')
    caught = sorted(t for t in rejected if bundle['outcomes'].get(t) == 'rejected')
    unclear = sorted(t for t in cat['tests'] if t not in oracle or t not in bundle['outcomes']
                     or oracle[t]['verdict'] == 'inconclusive'
                     or bundle['outcomes'][t] == 'inconclusive')
    consistent = not (missing or bundle['missing_tests'] or differences)
    full_fallback = (consistent and not plan['coverage_complete']
                     and set(plan['selected']) == set(cat['tests']) and not bundle['inherited'])
    return {'version': VERSION, 'bundle': bundle, 'full_observations': [oracle[k] for k in sorted(oracle)],
        'missing_oracle_tests': missing, 'disagreements': differences, 'missed_nonpasses': missed,
        'evaluation_version': 'full-retest-comparison.v2',
        'full_rejections': rejected, 'caught_rejections': caught,
        'missed_rejections': sorted(set(rejected) - set(caught)), 'unclear_tests': unclear,
        'false_rejections': sorted(t for t in oracle if oracle[t]['verdict'] == 'qualified'
                                   and bundle['outcomes'].get(t) == 'rejected'),
        'outcomes_agree': consistent,
        'dependency_coverage_complete': plan['coverage_complete'], 'full_fallback_verified': full_fallback,
        'shadow_gate_met': consistent and plan['coverage_complete'] and not unclear,
        'qualification_authority': False}


def main(argv=None):
    """Read a bounded local request and write a new research selection plan."""
    import argparse
    import os
    from pathlib import Path
    from .reproduce import _read
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--request', type=Path)
    action.add_argument('--schema', action='store_true', help='Export the separate T10 research JSON Schema')
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--allow-unmeasured-research', action='store_true',
                        help='Explicitly allow caller-asserted snapshots; not byte-verified change detection')
    args = parser.parse_args(argv)
    try:
        if args.schema:
            plan = json_schema()
        else:
            if not args.allow_unmeasured_research:
                raise ValueError('Snapshot-only plans require --allow-unmeasured-research; use the guarded native campaign for byte-verified inputs')
            request = strict_loads(_read(args.request, 8 * 1024 * 1024).decode('utf-8'))
            _keys(request, ('version', 'old', 'new', 'catalog', 'prior'))
            if request['version'] != VERSION:
                raise ValueError('Unsupported request version')
            plan = plan_selection(request['old'], request['new'], request['catalog'], request['prior'])
        payload = canonical_bytes(plan)
        if args.out.absolute().parent.resolve() != args.out.absolute().parent:
            raise ValueError('Output parent must not be redirected')
        with args.out.open('xb') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        print('selection.v1 JSON Schema exported' if args.schema else plan['plan_id'])
        return 0  # Selection succeeded; no qualification authority.
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f'Selection failed: {error}\n')


def json_schema():
    """Structural schema only; sealed IDs/scope/provenance need runtime validators.

    Separate from the five stable T02 schemas. Never claims that JSON Schema
    alone proves an observation's execution or its dependency coverage.
    """
    ident = {'type': 'string', 'pattern': '^[A-Za-z0-9_.:-]{1,128}$'}
    content_id = {'type': 'string', 'pattern': '^sha256:[0-9a-f]{64}$'}
    def obj(properties):
        return {'type': 'object', 'properties': properties, 'required': sorted(properties), 'additionalProperties': False}
    def array(items, maximum=256):
        return {'type': 'array', 'items': items, 'maxItems': maximum, 'uniqueItems': True}
    def mapping(values, maximum=512):
        return {'type': 'object', 'propertyNames': ident, 'additionalProperties': values, 'maxProperties': maximum}
    version = {'const': VERSION}
    depvalues = mapping(content_id)
    values = {**depvalues, 'minProperties': 1}
    snap = obj({'version': version, 'values': values, 'snapshot_id': content_id})
    definition = obj({'definition_id': content_id,
                      'dependencies': array({'anyOf': [ident, {'const': '*'}]}, 512),
                      'mandatory': {'type': 'boolean'}})
    cat = obj({'version': version, 'tests': {**mapping(definition, 256), 'minProperties': 1},
               'review_id': content_id, 'catalog_id': content_id})
    obs = obj({'version': version, 'catalog_id': content_id, 'snapshot_id': content_id, 'test_id': ident,
        'definition_id': content_id, 'dependency_values': depvalues, 'run_id': ident,
        'executed_at_utc': {'type': 'string', 'pattern': r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$', 'format': 'date-time'},
        'verdict': {'enum': list(VERDICTS)}, 'result_id': content_id, 'origin': {'const': 'fresh'},
        'observation_id': content_id})
    plan = obj({'version': version, 'old_snapshot_id': content_id, 'new_snapshot_id': content_id,
        'catalog_id': content_id, 'selected': array(ident), 'inherited': mapping(content_id, 256),
        'coverage_complete': {'type': 'boolean'}, 'invalid_prior_indices': array({'type': 'integer', 'minimum': 0, 'maximum': 255}),
        'duplicate_prior_tests': array(ident), 'qualification_authority': {'const': False}, 'plan_id': content_id})
    return {'$schema': 'https://json-schema.org/draft/2020-12/schema',
            'title': 'StateABI experimental selection.v1 records',
            '$defs': {'snapshot': snap, 'catalog': cat, 'observation': obs, 'plan': plan},
            'oneOf': [{'$ref': '#/$defs/' + name} for name in ('snapshot', 'catalog', 'observation', 'plan')]}


if __name__ == '__main__':
    raise SystemExit(main())
