"""Executable reference-runner dependency contract, not open-world completeness.

The allowlisted probe reads exactly the bound artifact/case and measured shared
scope. This registry checks that its catalog actually expresses that contract.
Unknown fields remain unresolved. A wrong report of a covered field can be
reconciled against owned byte measurements, with a mandatory fresh full retest.
"""
from .canonical import digest
from .selection import CRITICAL, _own, snapshot, validate_catalog, validate_snapshot
from .selection_guard import MARKER, validate_measurement

VERSION = 'selection-reference-coverage.v1'
GUARD_VERSION = 'selection-input-guard.v2'
FIELD = 'coverage'


def audit_coverage(measurement, cat):
    measurement, cat = validate_measurement(measurement), validate_catalog(cat)
    values, inputs = measurement['snapshot']['values'], measurement['inputs']
    # v3 adds the explicit within-case stopping rule, retaining all clean
    # controls and all mandatory cases. Mixed definitions still fail the audit.
    probe = next((name for name in ('reference.study.probe.v3', 'reference.study.probe.v2')
        if all(t in cat['tests'] and cat['tests'][t]['definition_id'] ==
               digest({'probe': name, 'case': w['case']}) for t, w in inputs.items())),
        'reference.study.probe.v1')
    expected = {t: {'definition_id': digest({'probe': probe, 'case': w['case']}),
                    'dependencies': [FIELD, 'input.' + t], 'mandatory': t == min(inputs)}
                for t, w in inputs.items()}
    expected['render'] = {'definition_id': digest({'render': 'canonical-summary-option.v1'}),
                          'dependencies': [FIELD, 'render'], 'mandatory': False}
    registry = {'version': VERSION, 'consumer': probe.replace('study', 'batch'),
        'harness': values['harness'], 'shared_fields': sorted(CRITICAL | {FIELD}),
        'tests': expected, 'artifact_files': ['manifest.json', 'producer.json', 'state.safetensors'],
        'measurement_version': measurement['version']}
    issues = []
    expected_fields = CRITICAL | {'render'} | {'input.' + t for t in inputs}
    if set(values) != expected_fields:
        issues.append('scope.field_membership')
    if set(cat['tests']) != set(expected):
        issues.append('catalog.test_membership')
    for t in sorted(set(cat['tests']) & set(expected)):
        actual = cat['tests'][t]
        if actual['definition_id'] != expected[t]['definition_id']:
            issues.append(t + '.definition')
        if set(actual['dependencies']) | CRITICAL != set(expected[t]['dependencies']) | CRITICAL:
            issues.append(t + '.dependencies')
        if actual['mandatory'] != expected[t]['mandatory']:
            issues.append(t + '.mandatory')
    return {'version': VERSION, 'contract_id': digest(registry), 'catalog_id': cat['catalog_id'],
            'registry': registry, 'issues': issues, 'complete': not issues,
            'scope': 'closed trusted-local reference consumer; not arbitrary Python effects'}


def covered_guard(measurement, reported, cat):
    measurement, reported, cat = validate_measurement(measurement), validate_snapshot(reported), validate_catalog(cat)
    audit = audit_coverage(measurement, cat)
    actual, claimed = measurement['snapshot']['values'], reported['values']
    conflicts = sorted(k for k in actual.keys() | claimed.keys() if actual.get(k) != claimed.get(k))
    unknown = sorted(set(claimed) - set(actual))
    # This field is declared by EVERY test. A report conflict changes it and
    # hence selects the entire catalog. Only uncontested baselines may be reused.
    values = {**actual, FIELD: digest({'contract_id': audit['contract_id'],
        'conflicts': conflicts, 'report_id': reported['snapshot_id'] if conflicts else ''})}
    if unknown or not audit['complete']:
        values[MARKER] = digest({'unknown_fields': unknown, 'coverage_issues': audit['issues'],
                                'reported': reported['snapshot_id']})
    body = {'version': GUARD_VERSION, 'measurement': measurement, 'reported': reported, 'catalog': cat,
            'coverage': audit, 'conflicts': conflicts, 'unknown_report_fields': unknown,
            'reconciled': bool(conflicts) and not unknown and audit['complete'],
            'effective_snapshot': snapshot(values),
            'requires_full_retest': bool(conflicts) or not audit['complete'],
            'qualification_authority': False}
    return {**body, 'guard_id': digest(body)}


def validate_covered_guard(value):
    value = _own(value)
    if value != covered_guard(value['measurement'], value['reported'], value['catalog']):
        raise ValueError('Covered input guard differs from measured contract')
    return value


def baseline_guard(measurement, cat):
    guard = covered_guard(measurement, measurement['snapshot'], cat)
    if not guard['coverage']['complete'] or guard['requires_full_retest']:
        raise ValueError('Baseline lacks a complete uncontested reference contract')
    return guard
