"""Exercise real native identity capture/import; no runtime test substitutes."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import time

import torch

from stateabi.artifacts import capture_artifact, load_artifact_for_model, write_artifact
from stateabi.fingerprint import IdentityError
from stateabi.reference import TinyTransformer

_SCOPE = ('native_windows' if sys.platform == 'win32'
          else 'native_linux' if sys.platform == 'linux' else 'native_unsupported')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lock', help='Native hash-pinned dependency lock')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    storage = root / '.check-runs'
    if storage.resolve() != storage:
        raise ValueError('Identity scratch storage must not be redirected')
    storage.mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix='identity-', dir=storage))
    previous_threads = torch.get_num_threads()
    start = time.perf_counter()
    try:
        torch.set_num_threads(1)
        model = TinyTransformer(42)
        prefix = [1, 3, 5, 7]
        item = capture_artifact(model, prefix, dependency_lock=args.lock)
        destination = write_artifact(scratch / 'artifact', item)
        restored = load_artifact_for_model(destination, model, prefix, dependency_lock=args.lock)
        assert restored.producer == item.producer
        for (ka, va), (kb, vb) in zip(restored.cache.layers, item.cache.layers):
            assert torch.equal(ka, kb) and torch.equal(va, vb)
        clean, _ = model.full(prefix + [2])
        resumed, _ = model.step(2, restored.cache)
        torch.testing.assert_close(resumed, clean[-1], atol=1e-5, rtol=1e-5)
        for bad_prefix, expected in (([2, 3, 5, 7], 'E_PREFIX'), (prefix, 'E_MODEL')):
            if expected == 'E_MODEL':
                with torch.no_grad():
                    model.tokens.weight[0, 0] += 0.5
            try:
                load_artifact_for_model(destination, model, bad_prefix, dependency_lock=args.lock)
            except IdentityError as error:
                assert error.code == expected, (error.code, expected)
            else:
                raise AssertionError(f'Expected {expected}')
        print(json.dumps({'scope': f'{_SCOPE}_reference_identity_only',
                          'expected_outcomes_met': True, 'artifact': str(destination),
                          'fingerprint_id': item.producer.fingerprint_id,
                          'manifest_id': item.manifest.manifest_id,
                          'negative_reasons': ['E_PREFIX', 'E_MODEL'],
                          'elapsed_seconds': time.perf_counter() - start}, indent=2))
        return 0
    finally:
        torch.set_num_threads(previous_threads)


if __name__ == '__main__':
    raise SystemExit(main())
