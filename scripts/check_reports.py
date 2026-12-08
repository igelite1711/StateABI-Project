"""Native T07 policy/evidence/report acceptance, without runtime test substitutes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import torch

from stateabi.artifacts import Artifact, _build_manifest, capture_artifact, write_artifact
from stateabi.policy import load_case, load_policy
from stateabi.qualification import run_suite
from stateabi.reference import Cache, TinyTransformer
from stateabi.reports import ReportBundle, load_report, write_report

_SCOPE = ('native_windows' if sys.platform == 'win32'
          else 'native_linux' if sys.platform == 'linux' else 'native_unsupported')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lock')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    storage = root / '.check-runs'
    if storage.resolve() != storage:
        raise ValueError('Redirected scratch storage')
    storage.mkdir(exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix='reports-', dir=storage))
    previous = torch.get_num_threads()
    start = time.perf_counter()
    try:
        torch.set_num_threads(1)
        model = TinyTransformer()
        case_path, policy_path = root / 'configs/reference-case-v1.json', root / 'configs/reference-policy-v1.json'
        case, policy = load_case(case_path), load_policy(policy_path)
        captured = capture_artifact(model, case.prefix, dependency_lock=args.lock)
        valid_path = write_artifact(scratch / 'state', captured)
        ctx, observations, report = run_suite(model, [case], {case.test_id: valid_path}, policy, dependency_lock=args.lock)
        assert report.verdict == 'qualified'
        bundle = ReportBundle(policy, ctx, observations, report)
        committed = write_report(scratch / 'valid', bundle)
        assert load_report(committed, expected_scope=ctx.scope) == bundle
        try:
            write_report(committed, bundle)
        except FileExistsError:
            pass
        else:
            raise AssertionError('Overwrite was accepted')
        changed = ctx.scope.model_copy(update={'policy_id': 'sha256:' + '0' * 64})
        try:
            load_report(committed, expected_scope=changed)
        except ValueError:
            pass
        else:
            raise AssertionError('Stale scope was accepted')
        pairs = list(captured.cache.layers)
        pairs[0] = pairs[0][0], pairs[0][1] + 3
        wrong_cache = Cache(tuple(pairs), captured.cache.length)
        manifest, _ = _build_manifest(wrong_cache, case.prefix, captured.producer)
        wrong_path = write_artifact(scratch / 'wrong-state', Artifact(manifest, wrong_cache, captured.producer))
        bad_ctx, bad_obs, bad_report = run_suite(model, [case], {case.test_id: wrong_path}, policy, dependency_lock=args.lock)
        assert bad_report.verdict == 'rejected' and 'E_NUMERIC' in bad_report.reason_codes
        write_report(scratch / 'rejected', ReportBundle(policy, bad_ctx, bad_obs, bad_report))
        command = [sys.executable, '-m', 'stateabi', 'verify', '--state', str(valid_path),
                   '--case', str(case_path), '--policy', str(policy_path), '--out', str(scratch / 'cli'), '--threads', '1']
        if args.lock:
            command += ['--lock', str(Path(args.lock).resolve())]
        proc = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=600)
        assert proc.returncode == 0, (proc.returncode, proc.stdout, proc.stderr)
        cli_report = load_report(scratch / 'cli').report
        assert cli_report.verdict == 'qualified' and cli_report.report_id != report.report_id
        read = subprocess.run([sys.executable, '-m', 'stateabi', 'report', '--input', str(scratch / 'cli')],
                              cwd=root, capture_output=True, text=True, timeout=60)
        assert read.returncode == 0 and json.loads(read.stdout)['report_id'] == cli_report.report_id
        result = {'expected_outcomes_met': True, 'scope': f'{_SCOPE}_reference_only', 'scratch': str(scratch),
                  'policy_id': policy.policy_id, 'valid': report.model_dump(mode='json'),
                  'coherent_fault': bad_report.model_dump(mode='json'), 'cli_report_id': cli_report.report_id,
                  'valid_checks': observations[0].checks.model_dump(mode='json'),
                  'valid_metrics': observations[0].evidence.metrics.model_dump(mode='json'),
                  'timing': observations[0].evidence.timing.model_dump(mode='json'),
                  'elapsed_seconds': time.perf_counter() - start}
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    finally:
        torch.set_num_threads(previous)


if __name__ == '__main__':
    raise SystemExit(main())
