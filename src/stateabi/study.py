"""Reproducible synthetic calibration/fault research; not an admission API.

The batch is bracketed by real identity measurements. Normal T05/T07 APIs are
unchanged and still measure identity on every call. Batch observations are study
data, never represented as fresh T07 qualification evidence.
"""
from decimal import Decimal
import hashlib
from pathlib import Path
import random
import shutil

import torch
from safetensors.torch import load, save

from .artifacts import (Artifact, ArtifactError, _build_manifest, load_artifact, read_manifest,
                        _read_producer, write_artifact)
from .assurance import compare_continuation, model_digest
from .canonical import canonical_bytes, digest
from .fingerprint import IdentityError, check_identity, fingerprint_producer
from .policy import Case, decimal_string, metrics_pass, suite_digest
from .qualification import harness_digest
from .reference import Cache, TinyTransformer
from .schemas import EvidenceMetrics, Policy, PolicyLimits, StateManifest, canonical_model_bytes

DESIGN = {
    'version': 'reference-study.v1', 'development_seed': 81207, 'holdout_seed': 91207,
    'development_count': 32, 'holdout_count': 64, 'model_seed': 42,
    'lengths': [1, 8, 32, 64, 128, 256], 'continuation_length': 8,
    'clean_repeat_count': 3, 'margin': '8', 'centered_floor': '0.000001',
    'kl_floor': '0.000000000001', 'centered_ceiling': '0.0001', 'kl_ceiling': '0.0000001',
    'rounding': 'up to next power of ten; never widen after holdout',
    'boundary_rule': 'every eighth case; minimum cached prefix length two',
    'pattern_rule': 'every fourth prefix repeats one token; otherwise seeded random',
}
NUMERICAL_FAULTS = ('valid', 'roundtrip', 'value_shift', 'swap_kv', 'swap_layers', 'swap_heads', 'tiny_shift')
EXPECTED = {'valid': 'qualified', 'roundtrip': 'qualified', 'value_shift': 'rejected',
            'swap_kv': 'rejected', 'swap_layers': 'rejected', 'swap_heads': 'rejected', 'tiny_shift': 'characterize'}
FILE_FAULTS = {'stale_digest': 'E_INTEGRITY', 'truncated': 'E_INTEGRITY', 'nan': 'E_NUMERIC',
    'inf': 'E_NUMERIC', 'wrong_dtype': 'E_LAYOUT', 'wrong_shape': 'E_LAYOUT', 'extra_tensor': 'E_LAYOUT',
    'axis_without_inverse': 'E_LAYOUT', 'prefix': 'E_PREFIX', 'positions': 'E_PREFIX', 'mask': 'E_PREFIX',
    'producer_binding': 'E_INTEGRITY', 'schema_version': 'E_SCHEMA', 'oversized_manifest': 'E_LIMIT'}


def datasets(development_count=32, holdout_count=64):
    if any(type(n) is not int or not 1 <= n <= 128 for n in (development_count, holdout_count)):
        raise ValueError('Expected 1–128 cases per split')
    seen, splits = set(), []
    for name, count in (('development', development_count), ('holdout', holdout_count)):
        rng = random.Random(DESIGN[name + '_seed'])
        cases = []
        for i in range(count):
            length = DESIGN['lengths'][i % len(DESIGN['lengths'])]
            boundary = i % 8 == 7
            if boundary:
                length = max(2, length)
            for attempt in range(10000):
                prefix = (rng.randrange(64),) * length if i % 4 == 0 else tuple(rng.randrange(64) for _ in range(length))
                if prefix not in seen:
                    break
            else:
                raise ValueError('Unable to generate distinct prefixes')
            seen.add(prefix)
            tail = tuple(rng.randrange(64) for _ in range(1 if boundary else DESIGN['continuation_length']))
            cases.append(Case(schema_version='0.1', test_id=f'{name}.{i:03d}', prefix=prefix,
                              continuation=tail, protocol='first-token-boundary' if boundary else 'continuation'))
        splits.append(tuple(cases))
    return tuple(splits)


def make_policy(cases, centered, kl):
    return Policy.create(schema_version='0.1', suite_digest=suite_digest(c.descriptor() for c in cases),
        mandatory_test_ids=tuple(c.test_id for c in cases), centered_max_error=centered, max_kl=kl,
        top1_rule='require_equal', clean_repeat_count=DESIGN['clean_repeat_count'],
        supported_transformations=('identity.v1',), limits=PolicyLimits(max_prefix_tokens=256,
        max_continuation_tokens=16, max_layers=2, max_kv_heads=2, max_head_dim=16, max_payload_bytes=131072))


def _up_decade(value):
    exponent = value.adjusted()
    unit = Decimal(10) ** exponent
    return unit if value == unit else unit * 10


def calibrate(observations):
    """Development-only formula; refuses bad controls and values above old ceilings."""
    if not observations or any(o['split'] != 'development' or o['fault'] != 'valid'
                               or o['verdict'] != 'qualified' or not o['clean_controls_valid']
                               or not o['import_proven'] or o['compared_steps'] != o['expected_steps']
                               or o['cached_steps'] != o['expected_steps']
                               or o['clean_runs'] != DESIGN['clean_repeat_count'] * o['expected_steps']
                               for o in observations):
        raise ValueError('Calibration requires complete valid development controls')
    if len({o['test_id'] for o in observations}) != len(observations):
        raise ValueError('Duplicate calibration observations')
    result = {}
    for row in observations:
        if not EvidenceMetrics.model_validate(row['metrics']).top1_equal:
            raise ValueError('Development top-1 control failed')
    for key, field in (('centered', 'max_centered_error'), ('kl', 'kl')):
        measured = max(Decimal(o['metrics'][field]) for o in observations)
        if not measured.is_finite() or measured < 0:
            raise ValueError('Invalid calibration metric')
        selected = _up_decade(max(measured * Decimal(DESIGN['margin']), Decimal(DESIGN[key + '_floor'])))
        if selected > Decimal(DESIGN[key + '_ceiling']):
            raise ValueError('Development variability exceeds predeclared ceiling; study invalid')
        result[key] = format(selected.normalize(), 'f')
    return result


def change_cache(cache, fault):
    pairs = [(k.clone(), v.clone()) for k, v in cache.layers]
    if fault == 'roundtrip':
        pairs = [tuple(t.transpose(1, 2).contiguous().transpose(1, 2).contiguous() for t in pair) for pair in pairs]
    elif fault in ('value_shift', 'tiny_shift'):
        pairs[0] = pairs[0][0], pairs[0][1] + (3 if fault == 'value_shift' else 1e-6)
    elif fault == 'swap_kv':
        pairs = [(v, k) for k, v in pairs]
    elif fault == 'swap_layers':
        pairs.reverse()
    elif fault == 'swap_heads':
        pairs = [(k.flip(1), v.flip(1)) for k, v in pairs]
    elif fault != 'valid':
        raise ValueError('Unknown fault')
    return Cache(tuple(pairs), cache.length)


def write_cache(path, cache, case, producer):
    manifest, _ = _build_manifest(cache, case.prefix, producer)
    return write_artifact(path, Artifact(manifest, cache, producer))


def _measured_metrics(metrics):
    return EvidenceMetrics(top1_equal=metrics['top1_equal'], **{
        key: decimal_string(metrics[key]) for key in ('max_raw_error', 'max_centered_error', 'kl')})


def probe(model, path, case, candidate, policy, *, transition=None, stop_on_failure=False):
    """Batch-only probe with an explicitly supplied measured identity snapshot."""
    if type(stop_on_failure) is not bool:
        raise ValueError('Expected an explicit boolean stopping rule')
    record = {'test_id': case.test_id, 'verdict': 'inconclusive', 'reason': 'E_EVIDENCE',
              'expected_steps': len(case.continuation),
              'metadata_passed': False, 'compared_steps': 0, 'cached_steps': 0,
              'clean_controls_valid': False, 'import_proven': False}
    if stop_on_failure:
        record.update(probe_protocol='reference.study.probe.v3',
                      evaluation_mode='confirmed-numeric-failure.v1',
                      stopped_after_failure=False,
                      uncompared_steps=len(case.continuation))
    try:
        manifest = read_manifest(path)
        producer = _read_producer(Path(path), manifest)
        if producer is None:
            raise IdentityError('E_DEP_UNKNOWN', 'Missing producer')
        if transition is None:
            check_identity(manifest, producer, candidate, case.prefix)
        else:
            from .selection_runtime import validate_transition
            from .transition_study import transition_preflight
            transition = validate_transition(transition)
            transition_preflight(manifest, producer, candidate, case.prefix,
                contract=transition['contract'], policy_id=policy.policy_id)
            record['transition_id'] = transition['transition_id']
        imported = load_artifact(path)
        # Ensure the second read did not substitute another manifest/producer.
        if imported.manifest != manifest or imported.producer != producer:
            raise IdentityError('E_DEP_UNKNOWN', 'Batch artifact changed')
        record['metadata_passed'] = True
        result = compare_continuation(model, imported.cache, case.prefix, case.continuation,
            tolerance=float(policy.centered_max_error), kl_limit=float(policy.max_kl),
            clean_repeat_count=policy.clean_repeat_count, prove_reuse=True,
            stop_on_failure=stop_on_failure)
        record.update(result)
        if 'metrics' in result:
            metrics = _measured_metrics(result['metrics'])
            record['metrics'] = metrics.model_dump(mode='json')
            if result['verdict'] == 'qualified' and not metrics_pass(policy, metrics):
                record.update(verdict='rejected', reason='E_NUMERIC')
        if transition is not None and record['verdict'] == 'qualified':
            from .selection_runtime import complete_result
            if not complete_result(record, policy, len(case.continuation)):
                record.update(verdict='inconclusive', reason='E_EVIDENCE')
    except IdentityError as error:
        record.update(verdict=error.verdict, reason=error.code)
    except ArtifactError as error:
        record.update(verdict='rejected', reason=error.code)
    except ValueError:
        record.update(verdict='rejected', reason='E_SCHEMA')
    except OSError:
        record.update(verdict='inconclusive', reason='E_IO')
    return {key: value for key, value in record.items() if value is not None}


def file_fault(source, destination, fault):
    """Create a named local corrupt fixture, leaving the original untouched."""
    if fault not in FILE_FAULTS:
        raise ValueError('Unknown file fault')
    shutil.copytree(source, destination)
    destination = Path(destination)
    manifest_path, payload_path = destination / 'manifest.json', destination / 'state.safetensors'
    manifest = read_manifest(destination)
    if fault == 'stale_digest':
        payload_path.write_bytes(payload_path.read_bytes() + b'fault')
        return
    if fault == 'truncated':
        payload_path.write_bytes(payload_path.read_bytes()[:10])
        return
    if fault == 'oversized_manifest':
        manifest_path.write_bytes(b' ' * (1024 * 1024 + 1))
        return
    values = manifest.model_dump(mode='python')
    values.pop('manifest_id')
    fields = {'prefix': 'prefix_digest', 'positions': 'positions_digest', 'mask': 'mask_digest',
              'producer_binding': 'producer_fingerprint_id'}
    if fault in fields:
        values[fields[fault]] = 'sha256:' + '0' * 64
    elif fault == 'schema_version':
        raw = manifest.model_dump(mode='json')
        raw['schema_version'] = '99'
        manifest_path.write_bytes(canonical_bytes(raw))
        return
    else:
        tensors = load(payload_path.read_bytes())
        name = '0.value'
        if fault in ('nan', 'inf'):
            tensors[name] = torch.full_like(tensors[name], float(fault))
        elif fault == 'wrong_dtype':
            tensors[name] = tensors[name].double()
        elif fault == 'wrong_shape':
            tensors[name] = tensors[name][..., :-1].contiguous()
        elif fault == 'extra_tensor':
            tensors['extra'] = tensors[name].clone()
        elif fault == 'axis_without_inverse':
            tensors[name] = tensors[name].transpose(1, 2).contiguous()
        raw = save(tensors)
        payload_path.write_bytes(raw)
        values['payload_digest'] = 'sha256:' + hashlib.sha256(raw).hexdigest()
    manifest_path.write_bytes(canonical_model_bytes(StateManifest.create(**values)))


def summarize(records):
    groups = {}
    for fault in sorted({r['fault'] for r in records}):
        rows = [r for r in records if r['fault'] == fault]
        expected = rows[0]['expected']
        groups[fault] = {'total': len(rows), 'qualified': sum(r['verdict'] == 'qualified' for r in rows),
            'rejected': sum(r['verdict'] == 'rejected' for r in rows),
            'inconclusive': sum(r['verdict'] == 'inconclusive' for r in rows),
            'unexpected': sum(r['verdict'] != expected for r in rows) if expected != 'characterize' else 0,
            'metadata_passed': sum(r['metadata_passed'] for r in rows),
            'top1_equal_but_numeric_rejected': sum(r['reason'] == 'E_NUMERIC' and
                r.get('metrics', {}).get('top1_equal', False) for r in rows)}
    negatives = [r for r in records if r['expected'] == 'rejected']
    positives = [r for r in records if r['expected'] == 'qualified']
    return {'by_fault': groups, 'negative_cases': len(negatives),
            'false_approvals': sum(r['verdict'] == 'qualified' for r in negatives),
            'positive_cases': len(positives), 'false_rejects': sum(r['verdict'] == 'rejected' for r in positives),
            'positive_inconclusive': sum(r['verdict'] == 'inconclusive' for r in positives),
            'unexpected': sum(g['unexpected'] for g in groups.values()),
            'uncertainty': 'correlated synthetic variants; no independent-trial risk bound claimed'}


def write_new(path, value):
    raw = canonical_bytes(value)
    with Path(path).open('xb') as stream:
        stream.write(raw)
        stream.flush()
        import os
        os.fsync(stream.fileno())


def run_study(model, output, *, dependency_lock=None, development_count=32, holdout_count=64, progress=None):
    """Freeze development calibration before holdout, preserve every observation."""
    if torch.get_num_threads() != 1 or model_digest(model) != model_digest(TinyTransformer(DESIGN['model_seed'])):
        raise ValueError('Study v1 requires seed-42 reference weights and one CPU thread')
    output = Path(output)
    if output.resolve() != output.absolute():
        raise ValueError('Study output must not be redirected')
    output.mkdir(parents=True, exist_ok=False)
    progress = progress or (lambda message: None)
    development, holdout = datasets(development_count, holdout_count)
    plan = {'design': DESIGN, 'development_count': len(development), 'holdout_count': len(holdout),
        'development': [c.descriptor().model_dump(mode='json') for c in development],
        'holdout': [c.descriptor().model_dump(mode='json') for c in holdout],
        'expected': EXPECTED, 'file_faults': FILE_FAULTS, 'harness_digest': harness_digest()}
    write_new(output / 'plan.json', plan)
    producer = fingerprint_producer(model, dependency_lock=dependency_lock)
    write_new(output / 'producer.json', producer.model_dump(mode='json'))
    controls = []
    initial = make_policy(development, DESIGN['centered_ceiling'], DESIGN['kl_ceiling'])
    for i, case in enumerate(development):
        _, cache = model.full(case.prefix)
        path = write_cache(output / 'states' / case.test_id, cache, case, producer)
        row = probe(model, path, case, producer, initial)
        row.update(split='development', fault='valid')
        controls.append(row)
        if i % 8 == 0:
            progress(f'Development controls {i + 1}/{len(development)}')
    write_new(output / 'development.json', {'observations': controls})
    thresholds = calibrate(controls)
    policy = make_policy(holdout, thresholds['centered'], thresholds['kl'])
    frozen = {'plan_id': digest(plan), 'development_id': digest(controls), 'producer_id': producer.fingerprint_id,
              'thresholds': thresholds, 'policy_id': policy.policy_id, 'formula': DESIGN}
    frozen['calibration_id'] = digest(frozen)
    write_new(output / 'calibration.json', frozen)
    write_new(output / 'policy.json', policy.model_dump(mode='json'))
    frozen_bytes = (output / 'calibration.json').read_bytes()
    progress(f'Calibration frozen: centered={thresholds["centered"]}, KL={thresholds["kl"]}')
    rows = []
    for i, case in enumerate(holdout):
        _, cache = model.full(case.prefix)
        for fault in NUMERICAL_FAULTS:
            altered = change_cache(cache, fault)
            if fault == 'roundtrip' and any(not torch.equal(a, b) for pair, other in zip(cache.layers, altered.layers)
                                           for a, b in zip(pair, other)):
                raise ValueError('Reversible layout roundtrip changed values')
            path = write_cache(output / 'states' / case.test_id / fault, altered, case, producer)
            row = probe(model, path, case, producer, policy)
            row.update(split='holdout', fault=fault, expected=EXPECTED[fault],
                       prefix_length=len(case.prefix), protocol=case.protocol)
            rows.append(row)
        if i % 8 == 0:
            progress(f'Holdout matrix {i + 1}/{len(holdout)}')
    case = holdout[0]  # length 1: non-inverted H/T permutation has incompatible geometry.
    source = output / 'states' / case.test_id / 'valid'
    for fault, reason in FILE_FAULTS.items():
        path = output / 'file-faults' / fault
        file_fault(source, path, fault)
        before = model.execution_counts()
        row = probe(model, path, case, producer, policy)
        row.update(split='holdout', fault=fault, expected='rejected', expected_reason=reason)
        row['preflight_only'] = before == model.execution_counts()
        rows.append(row)
    for fault, field, expected, reason in (
        ('candidate_weights', 'weights_digest', 'rejected', 'E_MODEL'),
        ('candidate_config', 'config_digest', 'rejected', 'E_MODEL'),
        ('candidate_tokenizer', 'tokenizer_digest', 'rejected', 'E_MODEL'),
        ('candidate_runtime', 'runtime_build_digest', 'inconclusive', 'E_DEP_UNKNOWN')):
        # Explicit fingerprint mismatch injection, not a claimed real runtime upgrade.
        values = producer.model_dump(mode='python')
        values.pop('fingerprint_id')
        values[field] = 'sha256:' + '0' * 64
        changed = type(producer).create(**values)
        row = probe(model, source, case, changed, policy)
        row.update(split='holdout', fault=fault, expected=expected, expected_reason=reason,
                   injection='fingerprint-field mismatch')
        rows.append(row)
    after = fingerprint_producer(model, dependency_lock=dependency_lock)
    stable = after == producer and harness_digest() == plan['harness_digest']
    if (output / 'calibration.json').read_bytes() != frozen_bytes:
        raise ValueError('Frozen calibration changed during holdout')
    summary = summarize(rows)
    expected_reasons = all(r['reason'] == r['expected_reason'] for r in rows if 'expected_reason' in r)
    preflight = all(r.get('preflight_only', True) for r in rows)
    result = {'scope': 'bracketed_identity_synthetic_batch_not_T07_evidence', 'plan_id': digest(plan),
        'calibration_id': frozen['calibration_id'], 'policy_id': policy.policy_id, 'thresholds': thresholds,
        'identity_stable': stable, 'development_count': len(development), 'holdout_count': len(holdout),
        'summary': summary, 'expected_reasons_met': expected_reasons, 'preflight_checks_met': preflight,
        'expected_outcomes_met': stable and expected_reasons and preflight and summary['unexpected'] == 0}
    write_new(output / 'observations.json', {'observations': rows})
    write_new(output / 'result.json', result)
    write_new(output / 'COMPLETE.json', {'files': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(output.glob('*.json'))}})
    progress('Study complete; original policy examples remain unchanged')
    return result
