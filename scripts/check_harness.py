"""Exercise T06 with actual native fingerprints, artifact tensors and CLI execution."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import torch

from stateabi.artifacts import Artifact, _build_manifest, capture_artifact, write_artifact
from stateabi.harness import verify_artifact
from stateabi.reference import Cache, TinyTransformer

_SCOPE = ('native_windows' if sys.platform == 'win32'
          else 'native_linux' if sys.platform == 'linux' else 'native_unsupported')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lock', help='Native hash-pinned dependency lock')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    storage = root / '.check-runs'
    if storage.resolve() != storage:
        raise ValueError('Harness scratch storage must not be redirected')
    storage.mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix='harness-', dir=storage))
    previous_threads = torch.get_num_threads()
    start = time.perf_counter()
    try:
        torch.set_num_threads(1)
        model = TinyTransformer(42)
        prefix, continuation = [1, 3, 5, 7], [2, 4, 6]
        artifact = capture_artifact(model, prefix, dependency_lock=args.lock)
        valid_path = write_artifact(scratch / 'valid', artifact)
        reports = {}

        def check(name, path, tokens, expected, tail=continuation, protocol='continuation'):
            result = verify_artifact(model, path, tokens, tail, tolerance=1e-4,
                                     kl_limit=1e-7, dependency_lock=args.lock, protocol=protocol)
            reports[name] = result
            assert (result['verdict'], result['reason']) == expected, result
            return result

        valid = check('valid', valid_path, prefix, ('qualified', 'OK'))
        assert valid['import_proven'] and valid['candidate_full_calls'] == 0
        assert valid['candidate_step_calls'] == valid['compared_steps'] == 3
        wrong = check('wrong_prefix', valid_path, [2, 3, 5, 7], ('rejected', 'E_PREFIX'))
        assert wrong['cached_steps'] == wrong['clean_runs'] == 0
        pairs = list(artifact.cache.layers)
        pairs[0] = pairs[0][0], pairs[0][1] + 3
        cache = Cache(tuple(pairs), len(prefix))
        manifest, _ = _build_manifest(cache, prefix, artifact.producer)
        corrupt_path = write_artifact(scratch / 'coherent-fault', Artifact(manifest, cache, artifact.producer))
        corrupt = check('coherent_fault', corrupt_path, prefix, ('rejected', 'E_NUMERIC'))
        assert corrupt['identity_checked'] and corrupt['identity_stable'] and corrupt['import_proven']
        assert corrupt['first_failing_step'] == 1 and corrupt['compared_steps'] == 3
        boundary_artifact = capture_artifact(model, prefix[:-1], dependency_lock=args.lock)
        boundary_path = write_artifact(scratch / 'boundary', boundary_artifact)
        check('first_token_boundary', boundary_path, prefix[:-1], ('qualified', 'OK'),
              tail=[prefix[-1]], protocol='first-token-boundary')
        command = [sys.executable, '-m', 'stateabi', 'artifact-verify', '--path', str(valid_path),
                   '--prefix', *map(str, prefix), '--continuation', *map(str, continuation),
                   '--tolerance', '1e-4', '--kl-limit', '1e-7', '--threads', '1']
        if args.lock:
            command += ['--lock', str(Path(args.lock).resolve())]
        completed = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=600)
        assert completed.returncode == 0, (completed.returncode, completed.stdout, completed.stderr)
        reports['cli_valid'] = json.loads(completed.stdout)
        assert reports['cli_valid']['import_proven'] and reports['cli_valid']['identity_stable']
        output = {'scope': f'{_SCOPE}_reference_harness_only', 'expected_outcomes_met': True,
                  'scratch': str(scratch), 'reports': reports,
                  'elapsed_seconds': time.perf_counter() - start}
        encoded = json.dumps(output, indent=2, allow_nan=False)
        (scratch / 'diagnostics.json').write_text(encoded + '\n', encoding='utf-8')
        print(encoded)
        return 0
    finally:
        torch.set_num_threads(previous_threads)


if __name__ == '__main__':
    raise SystemExit(main())
