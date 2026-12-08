"""Local research workflows. Run python -m stateabi.workflows --help."""
import argparse
import json
from pathlib import Path

from .artifacts import _read_bounded
from .canonical import strict_loads
from .workflow_io import portable,write_record,read_record


def _json(path):
    return strict_loads(_read_bounded(Path(path),1024*1024).decode('utf-8'))


def diagnostic_report(path):
    from .reports import load_report
    from .research_tools import explain
    bundle=load_report(path); rows=[]
    for observation in bundle.observations:
        ev=observation.evidence
        result={**observation.checks.model_dump(),'reason':ev.reason_codes[0] if ev.reason_codes else 'OK'}
        if ev.metrics:
            result['metrics']={k:float(v) if k!='top1_equal' else v for k,v in ev.metrics.model_dump().items()}
        rows.append({'test_id':ev.test_id,'verdict':ev.status,'diagnostics':explain(result)})
    return {'version':'report-diagnostics.v1','report_id':bundle.report.report_id,
            'scope':bundle.context.scope.model_dump(mode='json'),'cases':rows,'qualification_authority':False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='command',required=True)
    f=sub.add_parser('freeze'); f.add_argument('--project',type=Path,required=True); f.add_argument('--out',type=Path,required=True)
    f.add_argument('--lock',type=Path,required=True); f.add_argument('--wheelhouse',type=Path); f.add_argument('--model-dir',type=Path)
    for name in ('check-capsule','restore-env','run-frozen'):
        c=sub.add_parser(name); c.add_argument('--capsule',type=Path,required=True)
        if name=='check-capsule': c.add_argument('--expected-id')
        if name=='restore-env': c.add_argument('--out',type=Path,required=True)
        if name=='run-frozen':
            c.add_argument('--python',type=Path); c.add_argument('--expected-id',required=True)
            c.add_argument('--module',choices=['stateabi','stateabi.workflows','stateabi.reproduce'],required=True)
            c.add_argument('arguments',nargs=argparse.REMAINDER)
    e=sub.add_parser('explain'); e.add_argument('--report',type=Path,required=True)
    c=sub.add_parser('selection-campaign'); c.add_argument('--out',type=Path,required=True)
    c.add_argument('--lock',type=Path,required=True); c.add_argument('--repeats',type=int,default=5)
    for name in ('calibrate-gpt2','reproduce-gpt2','replay-gpt2','transition','cache-capture','cache-resume'):
        c=sub.add_parser(name); c.add_argument('--model-dir',type=Path); c.add_argument('--lock',type=Path,required=True)
        c.add_argument('--threads',type=int,choices=[1,2],default=1)
        if name in ('calibrate-gpt2','reproduce-gpt2','transition','cache-resume'): c.add_argument('--out',type=Path,required=True)
        if name=='reproduce-gpt2':
            c.add_argument('--recipe',type=Path,required=True); c.add_argument('--synthetic',action='store_true')
            c.add_argument('--max-evaluations',type=int,default=1)
        if name=='replay-gpt2': c.add_argument('--bundle',type=Path,required=True)
        if name=='transition':
            for item in ('cases','artifacts','policy','contract'): c.add_argument('--'+item,type=Path,required=True)
        if name.startswith('cache-'):
            c.add_argument('--request',type=Path,required=True); c.add_argument('--cache',type=Path,required=True)
    k=sub.add_parser('new-key'); k.add_argument('--out',type=Path,required=True)
    for name in ('register','applicability','withdraw','supersede','withdraw-verifier'):
        c=sub.add_parser(name); c.add_argument('--registry',type=Path,required=True); c.add_argument('--key',type=Path,required=True)
        c.add_argument('--head',required=True)
        if name in ('register','applicability'): c.add_argument('--report',type=Path,required=True)
        if name=='register': c.add_argument('--expires',default='')
        if name=='applicability': c.add_argument('--scope',type=Path,required=True)
        if name in ('withdraw','supersede','withdraw-verifier'): c.add_argument('--payload',type=Path,required=True)
    a=p.parse_args(argv); result={}
    if a.command=='freeze':
        from .frozen import create_capsule
        result=create_capsule(a.project,a.out,lock=a.lock,wheelhouse=a.wheelhouse,model_directory=a.model_dir)
        result={k:v for k,v in result.items() if k!='files'}
    elif a.command=='check-capsule':
        from .frozen import validate_capsule
        r=validate_capsule(a.capsule,expected_id=a.expected_id); result={'capsule_id':r['capsule_id'],'files':len(r['files'])}
    elif a.command=='restore-env':
        from .frozen import materialize_environment
        result={'python':str(materialize_environment(a.capsule,a.out))}
    elif a.command=='run-frozen':
        from .frozen import run_frozen
        arguments=a.arguments[1:] if a.arguments[:1]==['--'] else a.arguments
        return run_frozen(a.capsule,a.module,arguments,python=a.python,expected_id=a.expected_id)
    elif a.command=='explain': result=diagnostic_report(a.report)
    elif a.command=='selection-campaign':
        from .selection_campaign import native_campaign
        result=native_campaign(a.out,lock=a.lock,repeats=a.repeats)['summaries']
    elif a.command=='new-key':
        from .lifecycle import new_key,ZERO
        new_key(a.out); result={'head_id':ZERO}
    elif a.command in ('register','applicability','withdraw','supersede','withdraw-verifier'):
        from .lifecycle import register,applicability,append_event
        from .schemas import QualificationScope
        if a.command=='register': result={'head_id':register(a.registry,a.key,a.report,expected_head=a.head,expires_at_utc=a.expires)}
        elif a.command=='applicability': result=applicability(a.registry,a.key,a.report,QualificationScope.model_validate(_json(a.scope)),expected_head=a.head)
        else: result={'head_id':append_event(a.registry,a.key,a.command,_json(a.payload),expected_head=a.head)}
    else:
        import os
        os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1')
        import torch
        torch.set_num_threads(a.threads)
        if a.model_dir:
            from .gpt2 import PinnedGPT2
            model=PinnedGPT2(a.model_dir)
        else:
            if a.command.endswith('gpt2'): p.error('--model-dir is required for GPT-2 workflows')
            from .reference import TinyTransformer
            model=TinyTransformer()
        if a.command=='calibrate-gpt2':
            from .model_workflows import calibrate_gpt2
            r=calibrate_gpt2(model,a.out,lock=a.lock); result={k:v for k,v in r.items() if k!='observations'}
        elif a.command=='reproduce-gpt2':
            from .model_workflows import RealRecipe,reproduce_real
            r=reproduce_real(model,RealRecipe(**_json(a.recipe)),a.out,lock=a.lock,synthetic=a.synthetic,max_evaluations=a.max_evaluations)
            result={'outcome':r['result']['verdict'],'reason':r['result']['reason'],'reduction_evaluations':len(r['trace'])}
        elif a.command=='replay-gpt2':
            from .model_workflows import replay_real
            result=replay_real(model,a.bundle,lock=a.lock)
        elif a.command=='transition':
            from .transition_study import run_transition_suite
            from .policy import Case
            from .schemas import Policy
            result=run_transition_suite(model,[Case.model_validate(c) for c in _json(a.cases)],_json(a.artifacts),
                Policy.model_validate(_json(a.policy)),contract=_json(a.contract),dependency_lock=a.lock)
            write_record(a.out,result)
        elif a.command=='cache-capture':
            from .serving import capture
            request=_json(a.request)
            result=capture(model,request['prefix'],a.cache,request['namespace'],lock=a.lock)
        elif a.command=='cache-resume':
            from .serving import resume
            from .artifacts import _write_bytes
            from safetensors.torch import save
            request=_json(a.request)
            logits,result=resume(model,request['prefix'],request['continuation'],a.cache,request['namespace'],key=request['key'],lock=a.lock)
            a.out.mkdir(parents=True,exist_ok=False)
            raw=save({'logits':logits.contiguous()}); import hashlib
            _write_bytes(a.out/'logits.safetensors',raw)
            result={**result,'logits_sha256':hashlib.sha256(raw).hexdigest()}
            write_record(a.out/'observation',result)
    print(json.dumps(portable(result),sort_keys=True,allow_nan=False))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
