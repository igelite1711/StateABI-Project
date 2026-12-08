"""Local synthetic failure recipes. Never execute a command from a bundle.

Run: python -m stateabi.reproduce record|replay|reduce --help
Recipes contain token IDs and must remain private. No tensors or weights copied.
"""
import argparse
from dataclasses import asdict, dataclass, replace
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from .canonical import canonical_bytes, digest, strict_loads

FAULTS = ('valid', 'roundtrip', 'value_shift', 'swap_kv', 'swap_layers', 'swap_heads', 'tiny_shift')


@dataclass(frozen=True)
class Recipe:
    version: str
    seed: int
    prefix: tuple
    continuation: tuple
    protocol: str
    fault: str
    tolerance: str
    kl_limit: str
    clean_repeats: int

    def __post_init__(self):
        if self.version != 'synthetic-recipe.v1' or type(self.seed) is not int or not 0 <= self.seed < 2**32:
            raise ValueError('Invalid recipe version/seed')
        for name, maximum in (('prefix', 256), ('continuation', 16)):
            seq = getattr(self, name)
            if not isinstance(seq, (list, tuple)) or not 1 <= len(seq) <= maximum or any(
                    type(t) is not int or not 0 <= t < 64 for t in seq):
                raise ValueError('Invalid recipe tokens')
            object.__setattr__(self, name, tuple(seq))
        if (self.protocol not in ('continuation', 'first-token-boundary')
                or (self.protocol == 'first-token-boundary' and len(self.continuation) != 1)
                or self.fault not in FAULTS or type(self.clean_repeats) is not int
                or not 2 <= self.clean_repeats <= 10):
            raise ValueError('Invalid recipe controls/fault')
        for value in (self.tolerance, self.kl_limit):
            try:
                import math
                if (type(value) is not str or len(value) > 128 or not Decimal(value).is_finite()
                        or not math.isfinite(float(value)) or float(value) <= 0):
                    raise ValueError('Invalid frozen limit')
            except (InvalidOperation, OverflowError) as error:
                raise ValueError('Invalid frozen limit') from error

    def data(self):
        values = asdict(self)
        values.update(prefix=list(self.prefix), continuation=list(self.continuation))
        return values


def source_digest():
    return digest({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted(Path(__file__).parent.glob('*.py'))})


def run_recipe(recipe, lock):
    """Fresh model, fresh prefill and reinjected fault for EVERY attempted recipe."""
    from .assurance import compare_continuation
    from .fingerprint import fingerprint_producer
    from .reference import TinyTransformer
    from .study import change_cache
    model = TinyTransformer(seed=recipe.seed)
    before = fingerprint_producer(model, dependency_lock=lock)
    _, cache = model.full(recipe.prefix)
    cache = change_cache(cache, recipe.fault)
    result = compare_continuation(model, cache, recipe.prefix, recipe.continuation,
        tolerance=float(recipe.tolerance), kl_limit=float(recipe.kl_limit),
        clean_repeat_count=recipe.clean_repeats, prove_reuse=True)
    after = fingerprint_producer(model, dependency_lock=lock)
    if after != before:
        result.update(verdict='inconclusive', reason='E_DEP_UNKNOWN')
    return result, before.fingerprint_id


def signature(result):
    """Preserve verdict/reason; first step may move as the input shrinks."""
    pair = (result.get('verdict'), result.get('reason'))
    from .research_tools import STEPS
    if pair[0] not in ('qualified', 'rejected', 'inconclusive') or pair[1] not in STEPS:
        raise ValueError('Invalid outcome')
    if (pair[0] == 'qualified') != (pair[1] == 'OK'):
        raise ValueError('Inconsistent outcome and reason')
    return pair


def reduce_recipe(recipe, oracle, *, max_evaluations=64):
    """Deterministic bounded greedy deletion; no claim of global minimality.

    oracle must run a fresh prefill and reinject the same fault per attempt.
    Preserve the original recipe and every attempted outcome/hash. No oracle
    exception becomes a failure match. Baseline is rerun; only rejections reduce.
    """
    if type(max_evaluations) is not int or not 1 <= max_evaluations <= 1024:
        raise ValueError('Invalid reduction budget')
    original = signature(oracle(recipe))
    if original[0] != 'rejected':
        raise ValueError('Reduction requires a reproduced rejection')
    trace = [{'recipe_id': digest(recipe.data()), 'outcome': list(original)}]
    current = recipe
    for field in ('prefix', 'continuation'):
        index = 0
        while len(getattr(current, field)) > 1 and index < len(getattr(current, field)):
            if len(trace) >= max_evaluations:
                return current, trace
            seq = getattr(current, field)
            candidate = replace(current, **{field: seq[:index] + seq[index + 1:]})
            outcome = signature(oracle(candidate))
            trace.append({'recipe_id': digest(candidate.data()), 'outcome': list(outcome)})
            if outcome == original:
                current = candidate
            else:
                index += 1
    return current, trace


def _read(path, limit=1024 * 1024):
    path = Path(path)
    expected = path.lstat()
    if not stat.S_ISREG(expected.st_mode) or path.is_symlink():
        raise ValueError('Expected a regular local file')
    with path.open('rb') as stream:
        actual = os.fstat(stream.fileno())
        if (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino):
            raise ValueError('File changed during open')
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('Recipe file too large')
    return raw


def write_bundle(path, recipe, result, fingerprint, lock_digest, *, synthetic, reduction=None):
    """Exclusive local directory + completion hash; interrupted directories refused.

    Supplied observations are diagnostic records, not authenticated evidence.
    Explicit synthetic attestation required because this stores raw token IDs.
    """
    if synthetic is not True:
        raise ValueError('Only explicitly synthetic inputs may be bundled')
    for value in (fingerprint, lock_digest):
        if type(value) is not str or not re.fullmatch('sha256:[0-9a-f]{64}', value):
            raise ValueError('Invalid identity digest')
    recipe = Recipe(**recipe.data())
    outcome = signature(result)
    body = {'version': 'synthetic-reproducer.v1', 'recipe': recipe.data(),
            'expected_outcome': list(outcome), 'source_digest': source_digest(),
            'fingerprint_id': fingerprint, 'lock_digest': lock_digest,
            'replay_argv': ['python', '-m', 'stateabi.reproduce', 'replay', '--bundle', '.', '--lock', '<local-lock>'],
            'synthetic': True, 'qualification_authority': False,
            'reduction': {} if reduction is None else reduction}
    data = canonical_bytes(body)
    if len(data) > 1024 * 1024:
        raise ValueError('Bundle metadata exceeds bound')
    destination = Path(path)
    if destination.absolute().parent.resolve() != destination.absolute().parent:
        raise ValueError('Bundle parent must not be redirected')
    destination.mkdir()  # Exclusive. Never replace or remove an existing directory.
    with (destination / 'recipe.json').open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    with (destination / 'COMPLETE').open('x', encoding='ascii') as stream:
        stream.write(hashlib.sha256(data).hexdigest())
        stream.flush()
        os.fsync(stream.fileno())
    return destination


def load_bundle(path):
    root = Path(path)
    if (root.is_symlink() or root.resolve() != root.absolute() or not root.is_dir()
            or {p.name for p in root.iterdir()} != {'recipe.json', 'COMPLETE'}):
        raise ValueError('Incomplete or unexpected bundle contents')
    raw = _read(root / 'recipe.json')
    if _read(root / 'COMPLETE', 64) != hashlib.sha256(raw).hexdigest().encode('ascii'):
        raise ValueError('Bundle checksum mismatch')
    body = strict_loads(raw.decode('utf-8'))
    expected = {'version', 'recipe', 'expected_outcome', 'source_digest', 'fingerprint_id',
                'lock_digest', 'replay_argv', 'synthetic', 'qualification_authority', 'reduction'}
    if (set(body) != expected or body['version'] != 'synthetic-reproducer.v1'
            or body['synthetic'] is not True or body['qualification_authority'] is not False):
        raise ValueError('Invalid bundle schema')
    Recipe(**body['recipe'])
    if type(body['expected_outcome']) is not list or len(body['expected_outcome']) != 2:
        raise ValueError('Invalid expected outcome')
    signature(dict(zip(('verdict', 'reason'), body['expected_outcome'])))
    for field in ('source_digest', 'fingerprint_id', 'lock_digest'):
        if type(body[field]) is not str or not re.fullmatch('sha256:[0-9a-f]{64}', body[field]):
            raise ValueError('Invalid identity digest')
    return body


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('record', 'replay', 'reduce'))
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--lock', required=True, type=Path)
    parser.add_argument('--recipe', type=Path, help='Strict synthetic-recipe.v1 JSON for record')
    parser.add_argument('--out', type=Path, help='New destination for reduce')
    parser.add_argument('--synthetic', action='store_true', help='Attest recipe inputs are synthetic')
    args = parser.parse_args(argv)
    try:
        lock_digest = 'sha256:' + hashlib.sha256(_read(args.lock)).hexdigest()
        if args.action == 'record':
            if args.recipe is None or not args.synthetic:
                raise ValueError('Record requires --recipe and --synthetic')
            recipe = Recipe(**strict_loads(_read(args.recipe).decode('utf-8')))
            result, fingerprint = run_recipe(recipe, args.lock)
            write_bundle(args.bundle, recipe, result, fingerprint, lock_digest, synthetic=True)
        else:
            body = load_bundle(args.bundle)
            if body['source_digest'] != source_digest() or body['lock_digest'] != lock_digest:
                raise ValueError('Source/lock changed; this is not an exact reproduction')
            recipe = Recipe(**body['recipe'])
            def oracle(candidate):
                result, fingerprint = run_recipe(candidate, args.lock)
                if fingerprint != body['fingerprint_id']:
                    raise ValueError('Measured environment changed')
                return result
            result = oracle(recipe)
            if list(signature(result)) != body['expected_outcome']:
                raise ValueError('Original outcome did not reproduce')
            if args.action == 'reduce':
                if args.out is None:
                    raise ValueError('Reduction requires a new --out directory')
                reduced, trace = reduce_recipe(recipe, oracle)
                result = oracle(reduced)
                write_bundle(args.out, reduced, result, body['fingerprint_id'], lock_digest,
                    synthetic=True, reduction={'original_recipe_id': digest(recipe.data()),
                                                'trace': trace, 'global_minimum_proven': False})
        from .research_tools import explain
        print(json.dumps(explain(result), sort_keys=True, allow_nan=False))
        return 0  # Successful reproduction can reproduce a rejection.
    except (ValueError, TypeError, OSError) as error:
        parser.exit(2, f'Reproducer failed: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
