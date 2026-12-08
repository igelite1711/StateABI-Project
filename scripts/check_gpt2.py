"""Native pinned real-model acceptance with fresh identity and immutable reports.

Uses explicit provisional GPT-2 thresholds fixed before running any cases, not
the reference calibration. No download, text encoding, generation or network IO.
"""
import argparse
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time

os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'

import torch

from stateabi.artifacts import Artifact, _build_manifest, capture_artifact, write_artifact
from stateabi.gpt2 import PinnedGPT2, REVISION
from stateabi.harness import verify_artifact
from stateabi.policy import Case, suite_digest
from stateabi.qualification import run_suite
from stateabi.reference import Cache
from stateabi.reports import ReportBundle, load_report, write_report
from stateabi.schemas import Policy, PolicyLimits, canonical_model_bytes


def cases():
    rng = random.Random(91209)
    return (
        Case(schema_version='0.1', test_id='gpt2.single', prefix=[50256], continuation=[15496],
             protocol='continuation', model_contract='gpt2.v1'),
        Case(schema_version='0.1', test_id='gpt2.multi', prefix=[rng.randrange(50257) for _ in range(32)],
             continuation=[rng.randrange(50257) for _ in range(8)], protocol='continuation', model_contract='gpt2.v1'),
        Case(schema_version='0.1', test_id='gpt2.boundary', prefix=[464]*255, continuation=[2068],
             protocol='first-token-boundary', model_contract='gpt2.v1'))


def policy_for(workload):
    return Policy.create(schema_version='0.1', suite_digest=suite_digest(c.descriptor() for c in workload),
        mandatory_test_ids=tuple(c.test_id for c in workload), centered_max_error='0.001', max_kl='0.0000001',
        top1_rule='require_equal', clean_repeat_count=3, supported_transformations=('identity.v1',),
        limits=PolicyLimits(max_prefix_tokens=256, max_continuation_tokens=16, max_layers=12,
                           max_kv_heads=12, max_head_dim=64, max_payload_bytes=18874368))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True, help='New local run directory')
    parser.add_argument('--lock', type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    workload = cases()
    policy = policy_for(workload)
    # Persist protocol and thresholds before loading/running the model.
    (args.out/'policy.json').write_bytes(canonical_model_bytes(policy))
    previous = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        model = PinnedGPT2(args.model_dir)
        paths, captured = {}, {}
        for case in workload:
            print(f'Capturing {case.test_id} with fresh identity', file=sys.stderr, flush=True)
            artifact = capture_artifact(model, case.prefix, dependency_lock=args.lock)
            captured[case.test_id] = artifact
            paths[case.test_id] = write_artifact(args.out/case.test_id, artifact)
        print('Running the three-case identity-gated policy', file=sys.stderr, flush=True)
        ctx, observations, report = run_suite(model, workload, paths, policy, dependency_lock=args.lock)
        bundle = ReportBundle(policy, ctx, observations, report)
        write_report(args.out/'qualified', bundle)
        assert load_report(args.out/'qualified', expected_scope=ctx.scope) == bundle
        assert report.verdict == 'qualified', report
        try:
            write_report(args.out/'qualified', bundle)
        except FileExistsError:
            pass
        else:
            raise AssertionError('Report overwrite accepted')
        case = workload[0]
        original = captured[case.test_id]
        wrong = Cache(tuple((k,v+3) for k,v in original.cache.layers), original.cache.length)
        manifest, _ = _build_manifest(wrong, case.prefix, original.producer)
        bad_path = write_artifact(args.out/'corrupt', Artifact(manifest, wrong, original.producer))
        print('Checking coherent corruption and wrong-prefix gates', file=sys.stderr, flush=True)
        bad_policy = policy_for([case])
        bctx,bobs,breport = run_suite(model,[case],{case.test_id:bad_path},bad_policy,dependency_lock=args.lock)
        write_report(args.out/'rejected', ReportBundle(bad_policy,bctx,bobs,breport))
        assert breport.verdict == 'rejected' and 'E_NUMERIC' in breport.reason_codes
        counts = model.execution_counts()
        wrong_prefix = verify_artifact(model,paths[case.test_id],[1],case.continuation,
                                      tolerance=1e-3,kl_limit=1e-7,dependency_lock=args.lock)
        assert wrong_prefix['reason'] == 'E_PREFIX' and model.execution_counts() == counts
        # Verify a new process can restore the on-disk cache and commit real evidence.
        (args.out/'cli-case.json').write_bytes(canonical_model_bytes(case))
        (args.out/'cli-policy.json').write_bytes(canonical_model_bytes(bad_policy))
        command = [sys.executable,'-m','stateabi','verify','--state',str(paths[case.test_id]),
                   '--case',str(args.out/'cli-case.json'),'--policy',str(args.out/'cli-policy.json'),
                   '--out',str(args.out/'cli'),'--model-dir',str(args.model_dir),'--threads','1']
        if args.lock:
            command += ['--lock',str(args.lock)]
        print('Checking fresh-process CLI restore',file=sys.stderr,flush=True)
        child = subprocess.run(command,capture_output=True,text=True,timeout=600)
        (args.out/'cli-stdout.json').write_text(child.stdout,encoding='utf-8')
        (args.out/'cli-stderr.txt').write_text(child.stderr,encoding='utf-8')
        assert child.returncode == 0, (child.returncode,child.stdout,child.stderr)
        assert load_report(args.out/'cli').report.verdict == 'qualified'
        result = {'scope':'pinned GPT-2, shared Transformers implementation, Windows CPU FP32',
                  'revision':REVISION,'threshold_status':'provisional fixed before measurement; not calibrated',
                  'expected_outcomes_met':True,'valid_report':report.model_dump(mode='json'),
                  'checks':[o.checks.model_dump(mode='json') for o in observations],
                  'metrics':[o.evidence.metrics.model_dump(mode='json') for o in observations],
                  'corruption_report':breport.model_dump(mode='json'), 'wrong_prefix_reason':wrong_prefix['reason'],
                  'cli_report_id':load_report(args.out/'cli').report.report_id,
                  'elapsed_seconds':time.perf_counter()-start}
        (args.out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
        print(json.dumps(result,indent=2,allow_nan=False))
        return 0
    finally:
        torch.set_num_threads(previous)


if __name__ == '__main__':
    raise SystemExit(main())
