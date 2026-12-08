"""Trusted-local measurement boundary for research selection.

The runner owns the input bindings; advisory observers cannot replace measured
bytes. This is not a signature, hostile-host defense or proof of undeclared
dependencies. Unavailable inputs abort; conflicting reports force full retest.
"""
from dataclasses import dataclass
import hashlib
from pathlib import Path

from .canonical import canonical_bytes, digest, strict_loads
from .selection import CRITICAL, _keys, _name, _own, snapshot, validate_snapshot

MEASUREMENT_VERSION = 'selection-input-measurement.v1'
GUARD_VERSION = 'selection-input-guard.v1'
FILES = ('manifest.json', 'producer.json', 'state.safetensors')
MARKER = 'unobserved.input_guard'


@dataclass(frozen=True, init=False)
class BoundInputs:
    """Owned immutable paths/descriptors shared by measurement and execution."""
    bindings: tuple

    def __init__(self, descriptors, paths):
        descriptors = _own(descriptors)
        if not 1 <= len(descriptors) <= 128:
            raise ValueError('Expected 1-128 bound numerical inputs')
        ids = [d['test_id'] for d in descriptors]
        if len(set(ids)) != len(ids) or set(paths) != set(ids):
            raise ValueError('Input binding coverage differs')
        entries = []
        for descriptor in descriptors:
            test_id = descriptor['test_id']
            _name(test_id)
            path = Path(paths[test_id]).absolute()
            entries.append((test_id, path, canonical_bytes(descriptor)))
        object.__setattr__(self, 'bindings', tuple(sorted(entries)))

    def path_for(self, test_id):
        for name, path, _ in self.bindings:
            if name == test_id:
                return path
        raise ValueError('Unbound execution input')

    def path_for_case(self, case):
        """Bind execution to the same immutable descriptor that was measured."""
        descriptor = canonical_bytes(case.descriptor().model_dump(mode='json'))
        for name, path, expected in self.bindings:
            if name == case.test_id:
                if descriptor != expected:
                    raise ValueError('Execution case differs from measured input binding')
                return path
        raise ValueError('Unbound execution case')

    def measure(self, scope):
        from .artifacts import _read_bounded
        scope = _own(scope)
        if not CRITICAL <= scope.keys() or any(k.startswith('input.') or k == MARKER for k in scope):
            raise ValueError('Incomplete or overridden measured scope')
        inputs = {}
        for test_id, path, descriptor in self.bindings:
            if path.resolve() != path or not path.is_dir():
                raise ValueError('Unavailable or redirected bound input')
            files = {}
            for name in FILES:
                file = path / name
                if file.resolve() != file:
                    raise ValueError('Redirected bound input file')
                files[name] = hashlib.sha256(_read_bounded(file, 1024 * 1024)).hexdigest()
            inputs[test_id] = {'case': strict_loads(descriptor.decode('utf-8')), 'files': files}
        values = {**scope, **{'input.' + t: digest(w) for t, w in inputs.items()}}
        body = {'version': MEASUREMENT_VERSION, 'snapshot': snapshot(values), 'inputs': inputs}
        return {**body, 'measurement_id': digest(body)}


def validate_measurement(value):
    value = _own(value)
    _keys(value, ('version', 'snapshot', 'inputs', 'measurement_id'))
    body = {k: v for k, v in value.items() if k != 'measurement_id'}
    if value['version'] != MEASUREMENT_VERSION or value['measurement_id'] != digest(body):
        raise ValueError('Invalid input measurement seal')
    snap = validate_snapshot(value['snapshot'])
    inputs = value['inputs']
    if type(inputs) is not dict or not 1 <= len(inputs) <= 128 or not CRITICAL <= snap['values'].keys():
        raise ValueError('Incomplete input measurement')
    if MARKER in snap['values'] or {k for k in snap['values'] if k.startswith('input.')} != {'input.' + t for t in inputs}:
        raise ValueError('Input measurement coverage differs')
    for test_id, witness in inputs.items():
        _name(test_id)
        _keys(witness, ('case', 'files'))
        _keys(witness['files'], FILES)
        if witness['case']['test_id'] != test_id or any(
                type(h) is not str or len(h) != 64 or any(c not in '0123456789abcdef' for c in h)
                for h in witness['files'].values()):
            raise ValueError('Invalid input witness')
        if snap['values']['input.' + test_id] != digest(witness):
            raise ValueError('Input measurement differs from byte witness')
    return value


def guard_report(measurement, reported):
    """Pure comparison; never sees numerical outcomes. Invalid records abort."""
    measurement = validate_measurement(measurement)
    reported = validate_snapshot(reported)
    actual = measurement['snapshot']['values']
    claimed = reported['values']
    conflicts = sorted(k for k in actual.keys() | claimed.keys() if actual.get(k) != claimed.get(k))
    values = dict(actual)
    if conflicts:
        values[MARKER] = digest({'measurement_id': measurement['measurement_id'],
                               'reported_snapshot_id': reported['snapshot_id'], 'conflicts': conflicts})
    body = {'version': GUARD_VERSION, 'measurement': measurement, 'reported': reported,
            'conflicts': conflicts, 'effective_snapshot': snapshot(values),
            'requires_full_retest': bool(conflicts), 'qualification_authority': False}
    return {**body, 'guard_id': digest(body)}


def validate_guard(value):
    value = _own(value)
    if type(value) is not dict:
        raise ValueError('Expected an input guard object')
    if value.get('version') == 'selection-input-guard.v2':
        from .selection_coverage import validate_covered_guard
        return validate_covered_guard(value)
    _keys(value, ('version', 'measurement', 'reported', 'conflicts', 'effective_snapshot',
                  'requires_full_retest', 'qualification_authority', 'guard_id'))
    if value != guard_report(value['measurement'], value['reported']):
        raise ValueError('Input guard differs from measured/report comparison')
    return value
