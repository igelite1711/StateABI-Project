"""Local CPU disk-cache worker. No HTTP service or external engine certification.

Namespaces prevent accidental cross-tenant lookup, not hostile OS-level access.
Only identity-gated imported state can serve a cache hit; misses never recompute.
"""
from pathlib import Path
import os

from .canonical import digest
from .contracts import for_model, REFERENCE
from .fingerprint import fingerprint_producer
from .artifacts import load_artifact_for_model
from .policy import Case
from .workflow_io import write_record,read_record


def _namespace(value):
    if type(value) is not str or not 1<=len(value)<=128: raise ValueError('Invalid private namespace')
    return digest({'namespace':value})


def cache_key(identity,prefix,namespace):
    return digest({'producer':identity,'prefix':list(prefix),'namespace':_namespace(namespace)})


def _root(path):
    root=Path(path).absolute()
    if root.resolve()!=root or root.is_symlink(): raise ValueError('Redirected cache root')
    # Python's tempfile creation can still encounter MAX_PATH on this Windows
    # host. Extended absolute paths preserve the full 256-bit cache key.
    text=str(root)
    if os.name=='nt' and not text.startswith('\\\\?\\'):
        text='\\\\?\\UNC\\'+text[2:] if text.startswith('\\\\') else '\\\\?\\'+text
        root=Path(text)
    return root


def capture(model,prefix,root,namespace,*,lock=None):
    from .artifacts import capture_artifact,write_artifact
    artifact=capture_artifact(model,prefix,dependency_lock=lock)
    key=cache_key(artifact.producer.fingerprint_id,prefix,namespace)
    root=_root(root); entry=root/key[7:]; entry.mkdir(parents=True,exist_ok=False)
    write_artifact(entry/'artifact',artifact)
    write_record(entry/'index',{'version':'local-cache-entry.v1','key':key,'namespace_digest':_namespace(namespace),
        'producer_fingerprint_id':artifact.producer.fingerprint_id,'manifest_id':artifact.manifest.manifest_id})
    return {'key':key,'manifest_id':artifact.manifest.manifest_id,'producer_fingerprint_id':artifact.producer.fingerprint_id}


def resume(model,prefix,continuation,root,namespace,*,key,lock=None):
    """Return local full-vocabulary logits and measured cache counters.

    No clean prefill here: a separate consumer process compares these logits to
    independently computed clean logits. Failure propagates; no silent fallback.
    """
    import re
    import torch
    if type(key) is not str or not re.fullmatch('sha256:[0-9a-f]{64}',key): raise ValueError('Invalid cache key')
    contract=for_model(model)
    Case(schema_version='0.1',test_id='serve',prefix=prefix,continuation=continuation,
         protocol='continuation',model_contract='reference.v1' if contract==REFERENCE else 'gpt2.v1')
    root=_root(root)
    entry=root/key[7:]; record=read_record(entry/'index')
    identity=fingerprint_producer(model,dependency_lock=lock)
    if (record.get('version')!='local-cache-entry.v1' or record['key']!=key
            or record['namespace_digest']!=_namespace(namespace)
            or cache_key(identity.fingerprint_id,prefix,namespace)!=key):
        raise ValueError('Cache scope mismatch; no fallback')
    imported=load_artifact_for_model(entry/'artifact',model,prefix,dependency_lock=lock)
    if imported.manifest.manifest_id!=record['manifest_id'] or imported.producer!=identity:
        raise ValueError('Cache entry changed')
    full0,step0=model.execution_counts()
    cache=imported.cache; logits=[]
    for token in continuation:
        old=[(k.clone(),v.clone()) for k,v in cache.layers]; length=cache.length
        values,next_cache=model.step(token,cache)
        if (next_cache.length!=length+1 or values.shape!=(contract.vocabulary,) or not torch.isfinite(values).all()
                or values.dtype!=torch.float32 or values.device.type!='cpu'):
            raise ValueError('Invalid cache continuation')
        for (k,v),(nk,nv),(ok,ov) in zip(cache.layers,next_cache.layers,old,strict=True):
            if not (torch.equal(k,ok) and torch.equal(v,ov) and torch.equal(nk[...,:length,:],ok) and torch.equal(nv[...,:length,:],ov)):
                raise ValueError('Cache prefix changed')
        logits.append(values.clone()); cache=next_cache
    full1,step1=model.execution_counts()
    if full1!=full0 or step1-step0!=len(continuation): raise ValueError('Cache reuse unproven')
    if fingerprint_producer(model,dependency_lock=lock)!=identity: raise ValueError('Identity changed during serving')
    return torch.stack(logits),{'version':'local-cache-use.v1','key':key,'manifest_id':record['manifest_id'],
        'fingerprint_id':identity.fingerprint_id,'imported_prefix_tokens':len(prefix),'prefill_calls':0,
        'step_calls':len(continuation),'observed_cache_growth':len(continuation),'qualification_authority':False}
