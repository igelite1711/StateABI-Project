"""Native refinement acceptance. All outputs are local and create-once."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model-dir',type=Path,required=True); p.add_argument('--lock',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True); a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False); start=time.perf_counter()
    import torch
    torch.set_num_threads(1)
    from stateabi.gpt2 import PinnedGPT2
    from stateabi.model_workflows import calibrate_gpt2,cases,RealRecipe,reproduce_real,replay_real
    from stateabi.workflow_io import read_record,write_record
    from stateabi.fingerprint import fingerprint_producer
    from stateabi.schemas import Policy,canonical_model_bytes
    from stateabi.qualification import run_suite
    from stateabi.reports import ReportBundle,write_report,load_report
    from stateabi.transition_study import run_transition_suite
    from stateabi.harness import verify_artifact
    from stateabi.serving import capture
    from stateabi.assurance import compare_logits
    from stateabi.policy import metrics_pass,decimal_string
    from stateabi.schemas import EvidenceMetrics
    from stateabi.lifecycle import new_key,register,applicability,append_event,ZERO
    from stateabi.workflows import diagnostic_report
    model=PinnedGPT2(a.model_dir)
    print('Measuring frozen development/holdout calibration',flush=True)
    calibration=calibrate_gpt2(model,a.out/'calibration',lock=a.lock)
    assert calibration['outcome']=='passed', calibration['summary']
    workload=cases()[1]
    policy=Policy.model_validate(read_record(a.out/'calibration/frozen-policy')['policy'])
    paths={c.test_id:a.out/'calibration/artifacts'/f'{c.test_id}.valid' for c in workload}
    print('Running fresh full mandatory holdout qualification',flush=True)
    context,observations,report=run_suite(model,workload,paths,policy,dependency_lock=a.lock)
    bundle=ReportBundle(policy,context,observations,report); write_report(a.out/'strict-report',bundle)
    assert report.verdict=='qualified' and load_report(a.out/'strict-report')==bundle
    write_record(a.out/'diagnostics',diagnostic_report(a.out/'strict-report'))
    print('Measuring explicitly scoped threads 1 to 2 transition',flush=True)
    producer=fingerprint_producer(model,dependency_lock=a.lock)
    torch.set_num_threads(2); candidate=fingerprint_producer(model,dependency_lock=a.lock)
    contract={'version':'gpt2-transition.v1','source_fingerprint_id':producer.fingerprint_id,
        'destination_fingerprint_id':candidate.fingerprint_id,'policy_id':policy.policy_id,'allowed_changes':['execution_digest']}
    write_record(a.out/'transition-contract',contract)
    c=workload[0]
    strict=verify_artifact(model,paths[c.test_id],c.prefix,c.continuation,tolerance=float(policy.centered_max_error),
                          kl_limit=float(policy.max_kl),dependency_lock=a.lock)
    assert strict['verdict']=='inconclusive' and strict['reason']=='E_DEP_UNKNOWN'
    transition=run_transition_suite(model,workload,paths,policy,contract=contract,dependency_lock=a.lock)
    write_record(a.out/'transition',transition); assert transition['outcome']=='passed'
    torch.set_num_threads(1)
    print('Reproducing and reducing a real-model coherent fault',flush=True)
    recipe=RealRecipe('gpt2-synthetic-recipe.v1',(1,3,5,7),(2,4),'continuation','value_shift',policy.centered_max_error,policy.max_kl)
    reproduction=reproduce_real(model,recipe,a.out/'reproduction',lock=a.lock,synthetic=True,max_evaluations=4)
    assert reproduction['result']['verdict']=='rejected'
    assert replay_real(model,a.out/'reproduction',lock=a.lock)['verdict']=='rejected'
    print('Restoring disk cache in a fresh worker process',flush=True)
    c=workload[1]; cache=capture(model,c.prefix,a.out/'cache','native-acceptance',lock=a.lock)
    request={'prefix':list(c.prefix),'continuation':list(c.continuation),'namespace':'native-acceptance','key':cache['key']}
    request_path=a.out/'private-request.json'; request_path.write_text(json.dumps(request),encoding='utf-8')
    cmd=[sys.executable,'-m','stateabi.workflows','cache-resume','--model-dir',str(a.model_dir),
         '--lock',str(a.lock),'--request',str(request_path),'--cache',str(a.out/'cache'),'--out',str(a.out/'worker')]
    subprocess.run(cmd,check=True)
    from safetensors.torch import load
    raw=(a.out/'worker/logits.safetensors').read_bytes(); use=read_record(a.out/'worker/observation')
    assert use['logits_sha256']==hashlib.sha256(raw).hexdigest()
    actual=load(raw)['logits']; worker_metrics=[]
    for i,token in enumerate(c.continuation):
        clean=[]
        for _ in range(3):
            logits,_=model.full([*c.prefix,*c.continuation[:i+1]]); clean.append(logits[-1])
        assert all(torch.equal(clean[0],x) for x in clean[1:])
        m=compare_logits(clean[0],actual[i]); metric=EvidenceMetrics(top1_equal=m['top1_equal'],
            **{k:decimal_string(m[k]) for k in ('max_raw_error','max_centered_error','kl')})
        assert metrics_pass(policy,metric); worker_metrics.append(metric.model_dump(mode='json'))
    assert use['prefill_calls']==0 and use['step_calls']==len(c.continuation)
    # Same cache request in the wrong namespace must fail before model execution.
    from stateabi.serving import resume
    counts=model.execution_counts()
    try: resume(model,c.prefix,c.continuation,a.out/'cache','wrong-tenant',key=cache['key'],lock=a.lock)
    except ValueError: pass
    else: raise AssertionError('Cross-namespace cache hit accepted')
    assert counts==model.execution_counts()
    key=a.out/'operator.key'; registry=a.out/'registry'; new_key(key)
    head=register(registry,key,a.out/'strict-report',expected_head=ZERO)
    assert applicability(registry,key,a.out/'strict-report',context.scope,expected_head=head)['status']=='applicable'
    head=append_event(registry,key,'withdraw-verifier',{'harness_digest':context.scope.harness_digest,'reason':'acceptance withdrawal drill'},expected_head=head)
    assert applicability(registry,key,a.out/'strict-report',context.scope,expected_head=head)['status']=='verifier-withdrawn'
    assert load_report(a.out/'strict-report')==bundle
    result={'version':'native-workflows-acceptance.v1','calibration_policy_id':policy.policy_id,
        'calibration_summary':calibration['summary'],'qualified_cases':len(workload),'transition_outcome':transition['outcome'],
        'strict_transition_blocked':True,'reproduction_rejected':True,'reduction_evaluations':len(reproduction['trace']),
        'worker_metrics':worker_metrics,'worker_prefill_calls':use['prefill_calls'],'lifecycle_drill_passed':True,
        'elapsed_seconds':time.perf_counter()-start,'external_engine_validated':False}
    write_record(a.out/'acceptance',result); print(json.dumps(result,indent=2)); return 0


if __name__=='__main__': raise SystemExit(main())
