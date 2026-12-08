"""Native opt-in reference refinement smoke; no identity substitutes or downloads."""
import argparse
import json
from pathlib import Path

import torch

from stateabi.artifacts import capture_artifact, write_artifact
from stateabi.fingerprint import fingerprint_producer
from stateabi.harness import verify_artifact
from stateabi.policy import Case
from stateabi.qualification import run_suite
from stateabi.reports import ReportBundle, write_report
from stateabi.reference import TinyTransformer
from stateabi.research_tools import explain, report_coverage
from stateabi.scalar_reference import full, snapshot, metrics
from stateabi.study import make_policy
from stateabi.transition_study import run_transition_suite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--lock', required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir()  # Preserve all existing output; require a fresh directory.
    previous = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        model = TinyTransformer()
        cases = [Case(schema_version='0.1', test_id='continuation', prefix=(1, 3, 5),
                      continuation=(2, 4), protocol='continuation'),
                 Case(schema_version='0.1', test_id='boundary', prefix=(1, 3),
                      continuation=(5,), protocol='first-token-boundary')]
        policy = make_policy(cases, '0.0001', '0.0000001')
        artifacts = {}
        for case in cases:
            artifact = capture_artifact(model, case.prefix, dependency_lock=args.lock)
            artifacts[case.test_id] = write_artifact(args.out / case.test_id, artifact)
        producer = artifact.producer
        context, observations, report = run_suite(model, cases, artifacts, policy, dependency_lock=args.lock)
        bundle = ReportBundle(policy, context, observations, report)
        write_report(args.out / 'strict-report', bundle)
        view = report_coverage(bundle, producer, producer,
            unresolved=['real runtime upgrades', 'independent production engines', 'production calibration'])
        scalar = full(snapshot(model), [1, 3, 5, 2, 4])
        actual, _ = model.full([1, 3, 5, 2, 4])
        oracle_metrics = [metrics(row, got.tolist()) for row, got in zip(scalar, actual)]
        # A genuine measured execution-setting change, not a fabricated runtime ID.
        torch.set_num_threads(2)
        candidate = fingerprint_producer(model, dependency_lock=args.lock)
        contract = {'version': 'reference-transition.v1',
                    'source_fingerprint_id': producer.fingerprint_id,
                    'destination_fingerprint_id': candidate.fingerprint_id,
                    'policy_id': policy.policy_id, 'allowed_changes': ['execution_digest']}
        strict = verify_artifact(model, artifacts['continuation'], cases[0].prefix, cases[0].continuation,
                                 tolerance=1e-4, kl_limit=1e-7, dependency_lock=args.lock)
        transition = run_transition_suite(model, cases, artifacts, policy,
                                          contract=contract, dependency_lock=args.lock)
        result = {'version': 'refinement-smoke.v1', 'strict_changed_pair': explain(strict),
                  'coverage': view, 'scalar_metrics': oracle_metrics, 'transition': transition}
        (args.out / 'result.json').write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
        passed = (report.verdict == 'qualified' and strict['verdict'] == 'inconclusive'
                  and strict['reason'] == 'E_DEP_UNKNOWN' and transition['outcome'] == 'passed'
                  and all(r['max_centered_error'] < 1e-5 and r['kl'] < 1e-10 and r['top1_equal']
                          for r in oracle_metrics))
        print(json.dumps({'expected_outcomes_met': passed, 'result': str(args.out / 'result.json')}))
        return 0 if passed else 1
    finally:
        torch.set_num_threads(previous)


if __name__ == '__main__':
    raise SystemExit(main())
