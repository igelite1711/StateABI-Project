"""Offline intake contract for an independently instrumented serving engine.

This checks supplied observations; it cannot authenticate an engine's counters
or substitute for implementing/testing its KV import hook on the target host.
"""
from pathlib import Path
import hashlib
import re

from .artifacts import _read_bounded
from .assurance import compare_logits
from .policy import Case,metrics_pass,decimal_string
from .schemas import EvidenceMetrics
from .workflow_io import read_record


def inspect_exchange(directory,case,policy,*,engine_pin,adapter_digest):
    import torch
    from safetensors.torch import load
    root=Path(directory); record=read_record(root/'observation')
    case=Case.model_validate(case.model_dump(mode='json'))
    if (record.get('version')!='external-serving-observation.v1' or record.get('engine_pin')!=engine_pin
            or record.get('adapter_digest')!=adapter_digest or not re.fullmatch('sha256:[0-9a-f]{64}',adapter_digest)
            or record.get('case')!=case.descriptor().model_dump(mode='json')
            or record.get('policy_id')!=policy.policy_id):
        raise ValueError('External observation binding mismatch')
    from .policy import validate_policy
    policy=validate_policy(policy)
    if case.test_id not in policy.mandatory_test_ids: raise ValueError('Case is outside policy')
    # The exchange is evidence intake only. Supplied execution counters are claims.
    proof=record.get('cache_use',{})
    required={'imported_prefix_tokens':len(case.prefix),'prefill_tokens':0,'decode_tokens':len(case.continuation),
              'prefix_preserved':True,'cache_growth_tokens':len(case.continuation)}
    if proof!=required or any(type(proof.get(k)) is not type(v) for k,v in required.items()):
        raise ValueError('Missing complete cache-use observation')
    if (not record.get('producer_process_id') or not record.get('consumer_process_id')
            or record['producer_process_id']==record['consumer_process_id']):
        raise ValueError('Distinct process observations required')
    raw=_read_bounded(root/'logits.safetensors',128*1024*1024)
    if hashlib.sha256(raw).hexdigest()!=record.get('logits_sha256'): raise ValueError('Logits checksum mismatch')
    tensors=load(raw); expected={'restored'}|{f'clean.{i}' for i in range(policy.clean_repeat_count)}
    if set(tensors)!=expected: raise ValueError('Complete clean repeats and restored logits required')
    from .contracts import GPT2,REFERENCE
    vocabulary=GPT2.vocabulary if case.model_contract=='gpt2.v1' else REFERENCE.vocabulary
    for t in tensors.values():
        if t.shape!=(len(case.continuation),vocabulary) or t.dtype!=torch.float32 or not torch.isfinite(t).all():
            raise ValueError('Full finite FP32 vocabulary required; top-k is insufficient')
    clean=tensors['clean.0']
    if any(not torch.equal(clean,tensors[f'clean.{i}']) for i in range(1,policy.clean_repeat_count)):
        return {'status':'inconclusive','reason':'E_CLEAN_UNSTABLE','qualification_authority':False}
    metrics=[]
    for a,b in zip(clean,tensors['restored'],strict=True):
        m=compare_logits(a,b)
        metrics.append(EvidenceMetrics(top1_equal=m['top1_equal'],**{k:decimal_string(m[k]) for k in ('max_raw_error','max_centered_error','kl')}))
    return {'version':'external-serving-intake.v1','status':'numerically-consistent' if all(metrics_pass(policy,m) for m in metrics) else 'rejected',
        'metrics':[m.model_dump(mode='json') for m in metrics],'engine_claims_authenticated':False,
        'cache_import_independently_observed':False,'qualification_authority':False,
        'required_next_step':'Run and audit an instrumented engine import hook on the pinned target host'}
