"""Workflow safety/semantics. Native attestation is tested separately by scripts."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys

import pytest
import torch

from stateabi.canonical import canonical_bytes,digest
from stateabi.workflow_io import write_record,read_record
from stateabi.frozen import create_capsule,validate_capsule,run_frozen,materialize_environment
from stateabi.lifecycle import new_key,register,read_events,append_event,applicability,ZERO
from stateabi.model_workflows import RealRecipe,cases,calibrated_limits,DESIGN
from test_reports import bundle,reseal


@pytest.fixture
def capsule(tmp_path,monkeypatch):
    project=tmp_path/'project'; (project/'src/stateabi').mkdir(parents=True)
    for name in ('pyproject.toml','README.md','AGENTS.md','START-PROMPT.md','src/stateabi/a.py'):
        (project/name).write_text('original',encoding='utf-8')
    executable=tmp_path/'python.exe'; executable.write_bytes(b'test interpreter')
    monkeypatch.setattr(sys,'executable',str(executable)); monkeypatch.setattr(sys,'_base_executable',str(executable))
    lock=tmp_path/'lock'; lock.write_text('--hash=sha256:'+'a'*64)
    out=tmp_path/'capsule'; body=create_capsule(project,out,lock=lock)
    return project,out,body


def test_capsule_detached_and_pinned(capsule):
    project,out,body=capsule
    (project/'src/stateabi/a.py').write_text('later edit')
    assert validate_capsule(out,expected_id=body['capsule_id'])==body
    assert (out/'project/src/stateabi/a.py').read_text()=='original'
    with pytest.raises(ValueError,match='pinned'): validate_capsule(out,expected_id=ZERO)


@pytest.mark.parametrize('fault',['edit','add','delete','path','id'])
def test_capsule_corruption(capsule,fault):
    _,out,body=capsule
    source=out/'project/src/stateabi/a.py'
    if fault=='edit': source.write_text('changed')
    elif fault=='add': (out/'unlisted').write_text('extra')
    elif fault=='delete': source.unlink()
    elif fault=='path':
        body['files']['../escape']=body['files'].pop('project/src/stateabi/a.py')
        body['capsule_id']=digest({k:v for k,v in body.items() if k!='capsule_id'})
        (out/'CAPSULE.json').write_bytes(canonical_bytes(body))
    else:
        body['capsule_id']=ZERO; (out/'CAPSULE.json').write_bytes(canonical_bytes(body))
    with pytest.raises(ValueError): validate_capsule(out)


def test_frozen_runner_checks_after_execution(capsule,monkeypatch):
    _,out,body=capsule
    from stateabi import frozen
    monkeypatch.setattr(frozen.subprocess,'check_output',lambda *a,**k:json.dumps([
        body['python_version'],body['python_executable_sha256'],body['base_executable_sha256']]))
    def mutate(*a,**kw):
        (out/'project/src/stateabi/a.py').write_text('changed')
        return type('Result',(),{'returncode':0})()
    monkeypatch.setattr(frozen.subprocess,'run',mutate)
    with pytest.raises(ValueError): run_frozen(out,'stateabi',['demo'])
    with pytest.raises(ValueError): run_frozen(out,'os',[])


def test_offline_restore_requires_complete_wheels(capsule,tmp_path):
    with pytest.raises(ValueError,match='wheelhouse'): materialize_environment(capsule[1],tmp_path/'env')


def test_runner_refuses_other_interpreter(capsule,monkeypatch):
    from stateabi import frozen
    monkeypatch.setattr(frozen.subprocess,'check_output',lambda *a,**k:'["other", "other", "other"]')
    monkeypatch.setattr(frozen.subprocess,'run',lambda *a,**k:pytest.fail('must not execute'))
    with pytest.raises(ValueError,match='Python differs'): run_frozen(capsule[1],'stateabi',['demo'])


@pytest.mark.parametrize('fault',['tamper','extra','missing'])
def test_record_integrity(tmp_path,fault):
    out=write_record(tmp_path/'record',{'elapsed':0.25,'missing':None})
    assert read_record(out)=={'elapsed':'0.25'}
    with pytest.raises(FileExistsError): write_record(out,{})
    if fault=='tamper': (out/'record.json').write_bytes(b'{}')
    elif fault=='extra': (out/'other').touch()
    else: (out/'COMPLETE').unlink()
    with pytest.raises(ValueError): read_record(out)


@pytest.fixture
def registered(tmp_path,bundle):
    from stateabi.reports import write_report
    path=write_report(tmp_path/'report',bundle); key=tmp_path/'operator.key'; new_key(key)
    root=tmp_path/'registry'; head=register(root,key,path,expected_head=ZERO,expires_at_utc='2027-01-01T00:00:00Z')
    return root,key,path,head,bundle


def test_lifecycle_scope_expiry_and_report_immutability(registered):
    root,key,path,head,b=registered
    before={p.name:p.read_bytes() for p in path.iterdir()}
    assert applicability(root,key,path,b.context.scope,expected_head=head,now='2026-12-07T00:00:00Z')['status']=='applicable'
    assert applicability(root,key,path,b.context.scope,expected_head=head,now='2027-01-01T00:00:00Z')['status']=='expired'
    wrong=b.context.scope.model_copy(update={'destination_fingerprint_id':ZERO})
    assert applicability(root,key,path,wrong,expected_head=head,now='2026-12-07T00:00:00Z')['status']=='scope-mismatch'
    head=append_event(root,key,'withdraw',{'report_id':b.report.report_id,'reason':'operator drill'},expected_head=head)
    assert applicability(root,key,path,b.context.scope,expected_head=head)['status']=='withdrawn'
    assert before=={p.name:p.read_bytes() for p in path.iterdir()}
    with pytest.raises(ValueError): append_event(root,key,'withdraw',{'report_id':b.report.report_id,'reason':'twice'},expected_head=head)


@pytest.mark.parametrize('fault',['tamper','wrong-key','rollback','gap','stale-writer'])
def test_lifecycle_fail_closed(registered,tmp_path,fault):
    root,key,path,head,b=registered
    if fault=='tamper':
        event=root/'00000001.json'; data=json.loads(event.read_text()); data['payload']['expires_at_utc']=''
        event.write_bytes(canonical_bytes(data))
    elif fault=='wrong-key': key=tmp_path/'wrong.key'; new_key(key)
    elif fault=='rollback': (root/'00000001.json').unlink()
    elif fault=='gap': (root/'00000001.json').rename(root/'00000002.json')
    else:
        with pytest.raises(ValueError): register(root,key,path,expected_head=ZERO)
        return
    with pytest.raises(ValueError): read_events(root,key,expected_head=head)


def test_verifier_withdrawal_and_registration_binding(registered):
    root,key,path,head,b=registered
    head=append_event(root,key,'withdraw-verifier',{'harness_digest':b.context.scope.harness_digest,'reason':'bug'},expected_head=head)
    assert applicability(root,key,path,b.context.scope,expected_head=head)['status']=='verifier-withdrawn'


@pytest.mark.parametrize('reason',[True,{'text':'nested'},'', 'x'*4097, 'x'*(1024*1024)])
def test_invalid_reason_cannot_poison_registry(registered,reason):
    root,key,path,head,b=registered
    with pytest.raises(ValueError): append_event(root,key,'withdraw',{'report_id':b.report.report_id,'reason':reason},expected_head=head)
    assert read_events(root,key,expected_head=head)[1]==head
    assert not (root/'.write.lock').exists()


def test_invalid_expiry_cannot_poison_registry(registered):
    root,key,path,head,b=registered
    with pytest.raises(ValueError): append_event(root,key,'register',{'report_id':ZERO,'scope':b.context.scope.model_dump(mode='json'),
        'verdict':'qualified','expires_at_utc':False},expected_head=head)
    assert read_events(root,key,expected_head=head)[1]==head


def test_registry_limit_refuses_append_without_poisoning_head(registered,monkeypatch):
    root,key,path,head,b=registered
    monkeypatch.setattr('stateabi.lifecycle.MAX_EVENTS',1)
    with pytest.raises(ValueError,match='limit reached'): append_event(root,key,'withdraw',
        {'report_id':b.report.report_id,'reason':'bounded'},expected_head=head)
    assert read_events(root,key,expected_head=head)[1]==head


def test_authenticated_record_cannot_override_report_scope(registered,tmp_path):
    root,key,path,head,b=registered
    other=tmp_path/'registry2'; scope=b.context.scope.model_dump(mode='json'); scope['destination_fingerprint_id']=ZERO
    head=append_event(other,key,'register',{'report_id':b.report.report_id,'scope':scope,'verdict':'qualified','expires_at_utc':''},expected_head=ZERO)
    with pytest.raises(ValueError,match='differs from validated report'): applicability(other,key,path,b.context.scope,expected_head=head)


@pytest.mark.parametrize('changed',['direction','verdict'])
def test_supersedence_refuses_incompatible_replacement(registered,changed):
    root,key,path,head,b=registered; scope=b.context.scope.model_dump(mode='json')
    if changed=='direction': scope['destination_fingerprint_id']=ZERO
    replacement='sha256:'+'4'*64
    head=append_event(root,key,'register',{'report_id':replacement,'scope':scope,
        'verdict':'rejected' if changed=='verdict' else 'qualified','expires_at_utc':''},expected_head=head)
    with pytest.raises(ValueError): append_event(root,key,'supersede',{'report_id':b.report.report_id,
        'replacement_report_id':replacement,'reason':'test'},expected_head=head)


def test_supersedence_requires_qualified_same_direction(registered):
    root,key,path,head,b=registered
    replacement='sha256:'+'3'*64
    payload={'report_id':replacement,'scope':b.context.scope.model_dump(mode='json'),'verdict':'qualified','expires_at_utc':''}
    head=append_event(root,key,'register',payload,expected_head=head)
    head=append_event(root,key,'supersede',{'report_id':b.report.report_id,'replacement_report_id':replacement,'reason':'new policy'},expected_head=head)
    assert applicability(root,key,path,b.context.scope,expected_head=head)['status']=='superseded'


def development_rows():
    return [{'test_id':c.test_id,'split':'development','fault':'valid','verdict':'qualified','clean_controls_valid':True,
        'import_proven':True,'compared_steps':len(c.continuation),'cached_steps':len(c.continuation),'clean_runs':3*len(c.continuation),
        'candidate_full_calls':0,'candidate_step_calls':len(c.continuation),
        'metrics':{'max_centered_error':'0.0001','kl':'0.0000000002','top1_equal':True}} for c in cases()[0]]


def test_real_calibration_split_and_formula():
    a,b=cases(); assert len(a)==6 and len(b)==8
    assert len({tuple(c.prefix) for c in (*a,*b)})==14
    assert calibrated_limits(development_rows())=={'centered':'0.001','kl':'0.00000001'}


@pytest.mark.parametrize('field,value',[('split','holdout'),('fault','value_shift'),('verdict','inconclusive'),
    ('clean_controls_valid',False),('import_proven',False),('candidate_full_calls',1),('clean_runs',1),('test_id','unknown')])
def test_calibration_rejects_bad_controls(field,value):
    rows=development_rows(); rows[0][field]=value
    with pytest.raises(ValueError): calibrated_limits(rows)


def test_calibration_never_raises_ceiling():
    rows=development_rows(); rows[0]['metrics']['max_centered_error']='1'
    with pytest.raises(ValueError,match='ceiling'): calibrated_limits(rows)


@pytest.mark.parametrize('changes',[{'prefix':(50257,)},{'prefix':(True,)},{'version':'anything'},
    {'tolerance':'nan'},{'clean_repeats':1},{'protocol':'first-token-boundary','continuation':(1,2)}])
def test_real_recipe_invalid(changes):
    with pytest.raises(ValueError): RealRecipe(**{'version':'gpt2-synthetic-recipe.v1','prefix':(1,),
        'continuation':(2,),'protocol':'continuation','fault':'value_shift','tolerance':'0.001','kl_limit':'0.000001',**changes})


@pytest.mark.parametrize('budget',[0,-1,True,1025])
def test_real_reproduction_budget_checked_before_execution(budget,tmp_path):
    from stateabi.model_workflows import reproduce_real
    with pytest.raises(ValueError,match='budget'): reproduce_real(None,None,tmp_path/'out',lock=tmp_path/'lock',synthetic=True,max_evaluations=budget)


def test_measured_campaign_detects_omissions_and_counts_setup(tmp_path):
    from stateabi.selection_campaign import run_campaign
    old={'a':'old','b':'old','schema':'1','harness':'1','policy':'1'}
    scenario={'name':'wrong-map','old':old,'new':{**old,'a':'new'},'catalog':{'a':['a'],'b':['b']},
              'mandatory':['a'],'prior_valid':['a','b'],'shared':[]}
    calls=[]
    def arm(s,ids):
        assert read_record(tmp_path/'campaign/design')['plans']['wrong-map']['selected']==['a']
        calls.append(tuple(ids)); return {i:'rejected' if i=='b' else 'qualified' for i in ids}
    result=run_campaign([scenario],arm,tmp_path/'campaign',repeats=3)
    assert len(calls)==8 and calls[:4]==[('a',),('a','b'),('a','b'),('a',)]
    assert result['summaries']['wrong-map']['missed_nonpasses']==['b']
    assert result['selection_overhead_included'] and not result['qualification_authority']


def test_serving_worker_real_cache_controls(tmp_path,identity_runtime_stub):
    from stateabi.reference import TinyTransformer
    from stateabi.serving import capture,resume
    model=TinyTransformer(); root=tmp_path/'cache'
    record=capture(model,[1,3],root,'tenant')
    logits,proof=resume(model,[1,3],[5,7],root,'tenant',key=record['key'])
    assert logits.shape==(2,64) and proof['prefill_calls']==0 and proof['step_calls']==2
    clean,_=model.full([1,3,5,7]); assert torch.allclose(logits,clean[-2:],atol=1e-5)
    for prefix,namespace in (([1,3],'wrong'),([3,1],'tenant')):
        counts=model.execution_counts()
        with pytest.raises(ValueError): resume(model,prefix,[5],root,namespace,key=record['key'])
        assert model.execution_counts()==counts


def test_report_diagnostics_are_derived_and_private(registered):
    from stateabi.workflows import diagnostic_report
    result=diagnostic_report(registered[2])
    assert result['cases'][0]['diagnostics']['reason']=='OK'
    assert 'prefix' not in json.dumps(result) and not result['qualification_authority']


def test_external_exchange_requires_full_vocab(tmp_path):
    from safetensors.torch import save
    from test_reports import case,policy
    from stateabi.external_serving import inspect_exchange
    c=case(); pol=policy(); raw=save({'clean.0':torch.zeros(2,5),'clean.1':torch.zeros(2,5),'restored':torch.zeros(2,5)})
    (tmp_path/'logits.safetensors').write_bytes(raw)
    adapter='sha256:'+'a'*64
    write_record(tmp_path/'observation',{'version':'external-serving-observation.v1','engine_pin':'test-pin',
        'adapter_digest':adapter,'case':c.descriptor().model_dump(mode='json'),'policy_id':pol.policy_id,
        'cache_use':{'imported_prefix_tokens':3,'prefill_tokens':0,'decode_tokens':2,'prefix_preserved':True,'cache_growth_tokens':2},
        'producer_process_id':'producer','consumer_process_id':'consumer','logits_sha256':hashlib.sha256(raw).hexdigest()})
    with pytest.raises(ValueError,match='vocabulary'): inspect_exchange(tmp_path,c,pol,engine_pin='test-pin',adapter_digest=adapter)
