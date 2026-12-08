"""Pinned GPT-2 research workflows, with frozen designs and native identities."""
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path
import random

from .canonical import digest
from .policy import Case, suite_digest
from .schemas import Policy, PolicyLimits
from .workflow_io import write_record, read_record, portable

DESIGN = {'version':'gpt2-calibration-design.v1','seed':91210,'development_count':6,
          'holdout_count':8,'clean_repeat_count':3,'margin':'8','centered_floor':'0.00001',
          'kl_floor':'0.0000000001','centered_ceiling':'0.01','kl_ceiling':'0.000001',
          'faults':['valid','roundtrip','value_shift','swap_kv','swap_heads','tiny_shift'],
          'scope':'CPU FP32 eager; synthetic token histories; pinned pretrained GPT-2'}


def cases():
    rng=random.Random(DESIGN['seed']); splits=[]; seen=set()
    for split,count in (('development',6),('holdout',8)):
        rows=[]
        for i in range(count):
            length=(1,8,32,128,255,256)[i%6]
            prefix=[rng.randrange(50257) for _ in range(length)]
            if i%3==1: prefix=[rng.randrange(50257)]*length
            if tuple(prefix) in seen: raise ValueError('Duplicate prefix cluster')
            seen.add(tuple(prefix)); boundary=i%3==2
            rows.append(Case(schema_version='0.1',test_id=f'gpt2.{split}.{i:02}',prefix=prefix,
                continuation=[rng.randrange(50257) for _ in range(1 if boundary else 2)],
                protocol='first-token-boundary' if boundary else 'continuation',model_contract='gpt2.v1'))
        splits.append(tuple(rows))
    return tuple(splits)


def policy_for(workload,centered,kl):
    return Policy.create(schema_version='0.1',suite_digest=suite_digest(c.descriptor() for c in workload),
        mandatory_test_ids=tuple(c.test_id for c in workload),centered_max_error=centered,max_kl=kl,
        top1_rule='require_equal',clean_repeat_count=3,supported_transformations=('identity.v1',),
        limits=PolicyLimits(max_prefix_tokens=256,max_continuation_tokens=16,max_layers=12,
                            max_kv_heads=12,max_head_dim=64,max_payload_bytes=18874368))


def calibrated_limits(rows):
    from .study import _up_decade
    if len(rows)!=DESIGN['development_count'] or len({r['test_id'] for r in rows})!=len(rows):
        raise ValueError('Complete distinct development observations required')
    expected={c.test_id:len(c.continuation) for c in cases()[0]}
    for r in rows:
        n=expected.get(r['test_id'])
        if (not n or r['split']!='development' or r['fault']!='valid' or r['verdict']!='qualified'
                or not r['clean_controls_valid'] or not r['import_proven']
                or r['compared_steps']!=n or r['cached_steps']!=n or r['clean_runs']!=3*n
                or r['candidate_full_calls']!=0 or r['candidate_step_calls']!=n
                or not r['metrics']['top1_equal']):
            raise ValueError('Invalid development controls')
    result={}
    for name,field in (('centered','max_centered_error'),('kl','kl')):
        values=[Decimal(r['metrics'][field]) for r in rows]
        if any(not v.is_finite() or v<0 for v in values): raise ValueError('Invalid metric')
        selected=_up_decade(max(max(values)*Decimal(DESIGN['margin']),Decimal(DESIGN[name+'_floor'])))
        if selected>Decimal(DESIGN[name+'_ceiling']): raise ValueError('Predeclared ceiling exceeded')
        result[name]=format(selected.normalize(),'f')
    return result


def calibrate_gpt2(model,out,*,lock=None):
    from .fingerprint import fingerprint_producer
    from .contracts import for_model, GPT2
    from .study import change_cache,write_cache,probe,summarize
    if for_model(model)!=GPT2: raise ValueError('Pinned GPT-2 required')
    out=Path(out); out.mkdir(parents=True,exist_ok=False)
    development,holdout=cases()
    write_record(out/'design',{'design':DESIGN,'development':[c.model_dump(mode='json') for c in development],
                              'holdout':[c.model_dump(mode='json') for c in holdout]})
    before=fingerprint_producer(model,dependency_lock=lock)
    broad=policy_for(development,DESIGN['centered_ceiling'],DESIGN['kl_ceiling'])
    rows=[]
    for c in development:
        _,cache=model.full(c.prefix)
        path=write_cache(out/'artifacts'/c.test_id,cache,c,before)
        row=probe(model,path,c,before,broad)
        rows.append({**row,'split':'development','fault':'valid','expected':'qualified'})
    limits=calibrated_limits(rows)
    policy=policy_for(holdout,limits['centered'],limits['kl'])
    # This record is immutable BEFORE any holdout measurements.
    write_record(out/'frozen-policy',{'policy':policy.model_dump(mode='json'),
        'development':rows,'design_id':digest(DESIGN),'source_fingerprint_id':before.fingerprint_id})
    observations=[]
    for c in holdout:
        _,original=model.full(c.prefix)
        for fault in DESIGN['faults']:
            path=write_cache(out/'artifacts'/f'{c.test_id}.{fault}',change_cache(original,fault),c,before)
            result=probe(model,path,c,before,policy)
            expected='qualified' if fault in ('valid','roundtrip') else 'characterize' if fault=='tiny_shift' else 'rejected'
            observations.append({**result,'split':'holdout','fault':fault,'expected':expected,
                                 'prefix_digest':c.descriptor().prefix_digest})
    after=fingerprint_producer(model,dependency_lock=lock)
    summary=summarize(observations)
    result={'version':'gpt2-calibration.v1','policy_id':policy.policy_id,'design_id':digest(DESIGN),
        'source_fingerprint_id':before.fingerprint_id,'candidate_fingerprint_id':after.fingerprint_id,
        'identity_stable':before==after,'observations':observations,'summary':summary,
        'distinct_holdout_prefix_clusters':len(holdout),'qualification_authority':False,
        'measurement_scope':'batch identities before and after; not fresh per-case T07 qualification',
        'outcome':'passed' if before==after and summary['unexpected']==0 else 'inconclusive' if before!=after else 'failed'}
    write_record(out/'result',result)
    return result


@dataclass(frozen=True)
class RealRecipe:
    version:str
    prefix:tuple
    continuation:tuple
    protocol:str
    fault:str
    tolerance:str
    kl_limit:str
    clean_repeats:int=3

    def __post_init__(self):
        from .reproduce import Recipe
        if self.version!='gpt2-synthetic-recipe.v1': raise ValueError('Invalid real recipe version')
        # Reuse strict numeric/control validation, separately validate real vocabulary.
        Recipe('synthetic-recipe.v1',42,(0,),(0,),self.protocol,self.fault,self.tolerance,self.kl_limit,self.clean_repeats)
        case=Case(schema_version='0.1',test_id='recipe',prefix=self.prefix,continuation=self.continuation,
                  protocol=self.protocol,model_contract='gpt2.v1')
        object.__setattr__(self,'prefix',tuple(case.prefix)); object.__setattr__(self,'continuation',tuple(case.continuation))

    def data(self):
        return portable(asdict(self))


def run_real_recipe(model,recipe,*,lock=None):
    from .contracts import for_model, GPT2
    from .fingerprint import fingerprint_producer
    from .assurance import compare_continuation
    from .study import change_cache
    if for_model(model)!=GPT2: raise ValueError('Pinned GPT-2 required')
    before=fingerprint_producer(model,dependency_lock=lock)
    _,cache=model.full(recipe.prefix)
    result=compare_continuation(model,change_cache(cache,recipe.fault),recipe.prefix,recipe.continuation,
        tolerance=float(recipe.tolerance),kl_limit=float(recipe.kl_limit),clean_repeat_count=recipe.clean_repeats,prove_reuse=True)
    if fingerprint_producer(model,dependency_lock=lock)!=before:
        result.update(verdict='inconclusive',reason='E_DEP_UNKNOWN')
    return result,before.fingerprint_id


def reproduce_real(model,recipe,out,*,lock,synthetic=False,max_evaluations=1):
    from .reproduce import reduce_recipe,source_digest
    from .research_tools import explain
    from .frozen import file_hash
    if not synthetic: raise ValueError('Explicit synthetic input confirmation required')
    if type(max_evaluations) is not int or not 1<=max_evaluations<=1024:
        raise ValueError('Invalid reduction budget')
    original,identity=run_real_recipe(model,recipe,lock=lock)
    reduced,trace=(recipe,[])
    if max_evaluations>1:
        reduced,trace=reduce_recipe(recipe,lambda r:run_real_recipe(model,r,lock=lock)[0],max_evaluations=max_evaluations)
    body={'version':'gpt2-reproduction.v1','recipe':recipe.data(),'source_digest':source_digest(),
          'fingerprint_id':identity,'lock_digest':file_hash(lock),'result':original,'explanation':explain(original),
          'reduced_recipe':reduced.data(),'trace':trace,'qualification_authority':False}
    write_record(out,body)
    return portable(body)


def replay_real(model,bundle,*,lock):
    from .reproduce import source_digest,signature
    from .frozen import file_hash
    record=read_record(bundle)
    if record.get('version')!='gpt2-reproduction.v1' or record['source_digest']!=source_digest() or record['lock_digest']!=file_hash(lock):
        raise ValueError('Reproduction inputs differ')
    result,identity=run_real_recipe(model,RealRecipe(**record['recipe']),lock=lock)
    if identity!=record['fingerprint_id'] or signature(result)!=signature(record['result']):
        raise ValueError('Reproduction outcome or identity differs')
    return result
