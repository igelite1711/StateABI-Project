"""Local synthetic state verification; not a production admission mechanism.

Only in-memory, trusted Python objects are supported. Hashes establish equality,
not authenticity. The toy model's CPU FP32 representation is the entire scope.
"""
from dataclasses import dataclass
import hashlib
import math
import struct
import torch
from .canonical import digest
from .reference import Cache, TinyTransformer


def _tensor_bytes(t):
    # Canonical little-endian FP32 bytes; no pickle or arbitrary object decoding.
    if t.dtype != torch.float32 or t.device.type != 'cpu' or t.layout != torch.strided:
        raise ValueError('Unsupported tensor representation')
    return t.detach().contiguous().numpy().astype('<f4', copy=False).tobytes()


def _hash_tensors(items):
    h = hashlib.sha256()
    from .canonical import canonical_bytes
    for name, tensor in items:
        meta = canonical_bytes({'name': name, 'shape': list(tensor.shape), 'dtype': 'float32-le'})
        data = _tensor_bytes(tensor)
        for part in (meta, data):
            h.update(struct.pack('>Q', len(part)))
            h.update(part)
    return 'sha256:' + h.hexdigest()


def model_digest(model):
    return _hash_tensors(sorted(model.state_dict().items()))


def cache_digest(cache):
    return _hash_tensors((f'{i}.{kind}', t) for i, pair in enumerate(cache.layers)
                         for kind, t in zip(('key', 'value'), pair))


@dataclass(frozen=True)
class CapturedState:
    cache: Cache
    model_id: str
    prefix_id: str
    prefix_length: int
    payload_id: str


def capture(model: TinyTransformer, prefix):
    model._validate(prefix)
    if len(prefix) > 256:
        raise ValueError('Prefix exceeds synthetic experiment limit')
    _, cache = model.full(prefix)
    return CapturedState(cache, model_digest(model), digest(list(prefix)), len(prefix), cache_digest(cache))


def compare_logits(reference, candidate):
    if reference.shape != candidate.shape or not reference.numel():
        raise ValueError('Logit shape mismatch')
    a, b = reference.double(), candidate.double()
    if not torch.isfinite(a).all() or not torch.isfinite(b).all():
        raise ValueError('Nonfinite logits')
    p, q = a.log_softmax(-1), b.log_softmax(-1)
    kl = float((p.exp() * (p-q)).sum())
    if kl < -1e-12:
        raise ValueError('Invalid KL calculation')
    return {'max_raw_error': float((a-b).abs().max()),
            'max_centered_error': float(((a-a.mean())-(b-b.mean())).abs().max()),
            'kl': max(0.0, kl), 'top1_equal': bool(a.argmax() == b.argmax())}


def verify(model, state, prefix, continuation, *, tolerance=1e-4, kl_limit=1e-7):
    """Compare clean and restored toy-model paths with explicit fixed tokens.

    Reports only aggregates. A pass is scoped to this experiment; no deployment
    permission is issued. Invalid caller configuration raises ValueError.
    """
    model._validate(prefix)
    model._validate(continuation)
    if len(prefix) > 256 or len(continuation) > 16:
        raise ValueError('Experiment exceeds prefix/continuation bounds')
    if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0 for v in (tolerance, kl_limit)):
        raise ValueError('Expected finite positive thresholds')
    base = {'scope': 'synthetic_in_memory_only', 'tolerance': tolerance, 'kl_limit': kl_limit,
            'compared_steps': 0, 'cached_steps': 0}
    def result(verdict, reason, **kw):
        return {**base, **kw, 'verdict': verdict, 'reason': reason}
    if not isinstance(state, CapturedState):
        return result('rejected', 'E_SCHEMA')
    if model_digest(model) != state.model_id:
        return result('rejected', 'E_MODEL')
    if type(state.prefix_length) is not int or state.prefix_length != len(prefix) or state.prefix_id != digest(list(prefix)):
        return result('rejected', 'E_PREFIX')
    cache = state.cache
    # Validate before hashing: bounded shape and finite tensors, no arbitrary file input.
    if not isinstance(cache, Cache) or type(cache.length) is not int or cache.length != len(prefix) or type(cache.layers) is not tuple or len(cache.layers) != 2:
        return result('rejected', 'E_LAYOUT')
    for pair in cache.layers:
        if type(pair) is not tuple or len(pair) != 2:
            return result('rejected', 'E_LAYOUT')
        for t in pair:
            if not isinstance(t, torch.Tensor) or t.layout != torch.strided or t.device.type != 'cpu' or t.dtype != torch.float32 or t.shape != (1, 2, len(prefix), 16):
                return result('rejected', 'E_LAYOUT')
            if not torch.isfinite(t).all():
                return result('rejected', 'E_NUMERIC')
    if cache_digest(cache) != state.payload_id:
        return result('rejected', 'E_INTEGRITY')
    comparison = compare_continuation(model, cache, prefix, continuation,
                                      tolerance=tolerance, kl_limit=kl_limit)
    # Preserve the stable, timing-free legacy demo report shape.
    return {**base, **{key: value for key, value in comparison.items()
                      if key in ('verdict', 'reason', 'compared_steps', 'cached_steps', 'metrics')}}


def _cache_extends(previous, current, contract=None):
    from .contracts import REFERENCE
    contract = contract or REFERENCE
    if (not isinstance(current, Cache) or type(current.length) is not int
            or current.length != previous.length + 1
            or type(current.layers) is not tuple or len(current.layers) != contract.layers):
        return False
    for old_pair, new_pair in zip(previous.layers, current.layers):
        if type(new_pair) is not tuple or len(new_pair) != 2:
            return False
        for old, new in zip(old_pair, new_pair):
            if (not isinstance(new, torch.Tensor) or new.layout != torch.strided
                    or new.device.type != 'cpu' or new.dtype != torch.float32
                    or new.shape != (1, contract.heads, current.length, contract.head_dim)
                    or not bool(torch.isfinite(new).all())
                    or not torch.equal(old, new[:, :, :previous.length, :])):
                return False
    return True


def compare_continuation(model, cache, prefix, continuation, *, tolerance,
                         kl_limit, clean_repeat_count=2, prove_reuse=False,
                         stop_on_failure=False):
    """Shared numerical engine; callers validate case, identity and initial cache.

    Run all clean controls before using the imported state, so an invalid later
    control cannot be hidden by an earlier candidate failure. Each comparison is
    the full vocabulary after consuming the same fixed continuation token.
    """
    from .contracts import for_model
    if type(stop_on_failure) is not bool:
        raise ValueError('Expected an explicit boolean stopping rule')
    contract = for_model(model)
    observations = []
    report = {'compared_steps': 0, 'cached_steps': 0, 'clean_runs': 0,
              'clean_controls_valid': False, 'first_failing_step': None,
              'candidate_full_calls': 0, 'candidate_step_calls': 0,
              'import_proven': False}

    if stop_on_failure:
        report.update(evaluation_mode='confirmed-numeric-failure.v1',
                      stopped_after_failure=False)

    def finish(verdict, reason):
        if stop_on_failure:
            report['uncompared_steps'] = len(continuation) - report['compared_steps']
        return {**report, 'verdict': verdict, 'reason': reason}

    if not continuation:
        return finish('inconclusive', 'E_EVIDENCE')
    references = []
    for i in range(len(continuation)):
        seq = list(prefix) + list(continuation[:i+1])
        clean = None
        for _ in range(clean_repeat_count):
            report['clean_runs'] += 1
            try:
                logits, _ = model.full(seq)
                if (not isinstance(logits, torch.Tensor) or logits.shape != (len(seq), contract.vocabulary)
                        or logits.dtype != torch.float32 or logits.device.type != 'cpu'
                        or logits.layout != torch.strided
                        or not bool(torch.isfinite(logits).all())
                        or (clean is not None and not torch.equal(logits, clean))):
                    return finish('inconclusive', 'E_CLEAN_UNSTABLE')
                clean = logits.detach().clone()
            except (ValueError, RuntimeError):
                return finish('inconclusive', 'E_CLEAN_UNSTABLE')
        if clean is None:
            return finish('inconclusive', 'E_EVIDENCE')
        references.append(clean[-1])
    report['clean_controls_valid'] = True
    for i, token in enumerate(continuation):
        if prove_reuse:
            previous = Cache(tuple(tuple(t.clone() for t in pair) for pair in cache.layers), cache.length)
            before_full, before_step = model.execution_counts()
        candidate_failed = False
        try:
            restored, updated = model.step(token, cache)
        except (ValueError, RuntimeError):
            candidate_failed = True
        if prove_reuse:
            after_full, after_step = model.execution_counts()
            report['candidate_full_calls'] += after_full - before_full
            report['candidate_step_calls'] += after_step - before_step
        if candidate_failed:
            if report['first_failing_step'] is None:
                report['first_failing_step'] = i + 1
            return finish('rejected', 'E_NUMERIC')
        if prove_reuse:
            if ((after_full - before_full, after_step - before_step) != (0, 1)
                    or not _cache_extends(previous, updated, contract)
                    or any(not torch.equal(old, live) for pair, live_pair in
                           zip(previous.layers, cache.layers) for old, live in zip(pair, live_pair))):
                if report['first_failing_step'] is None:
                    report['first_failing_step'] = i + 1
                return finish('inconclusive', 'E_IMPORT_UNPROVEN')
        cache = updated
        report['cached_steps'] += 1
        try:
            if (not isinstance(restored, torch.Tensor) or restored.shape != (contract.vocabulary,)
                    or restored.dtype != torch.float32 or restored.device.type != 'cpu'
                    or restored.layout != torch.strided):
                raise ValueError('Expected full-vocabulary logits')
            obs = compare_logits(references[i], restored)
        except ValueError:
            if report['first_failing_step'] is None:
                report['first_failing_step'] = i + 1
            return finish('rejected', 'E_NUMERIC')
        observations.append(obs)
        report['compared_steps'] += 1
        if (obs['max_centered_error'] > tolerance or obs['kl'] > kl_limit
                or not obs['top1_equal']):
            if report['first_failing_step'] is None:
                report['first_failing_step'] = i + 1
            if stop_on_failure and i + 1 < len(continuation):
                # Every clean control has already passed. Only the remainder
                # of this failed candidate is omitted, never another case.
                # Its partial trace cannot claim complete imported-state use.
                report['stopped_after_failure'] = True
                break
    report['metrics'] = {key: max(o[key] for o in observations)
                         for key in ('max_raw_error', 'max_centered_error', 'kl')}
    report['metrics']['top1_equal'] = all(o['top1_equal'] for o in observations)
    report['import_proven'] = prove_reuse and report['cached_steps'] == len(continuation)
    passed = report['first_failing_step'] is None
    return finish('qualified' if passed else 'rejected', 'OK' if passed else 'E_NUMERIC')
