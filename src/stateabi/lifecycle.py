"""Authenticated append-only local evidence lifecycle, separate from reports.

HMAC authenticates possession of an explicitly trusted operator key, not a
producer's real-world identity or correctness. Pin head_id to detect rollback.
"""
from datetime import datetime, timezone
import hashlib
import hmac
import os
from pathlib import Path
import re
import secrets

from .artifacts import _read_bounded, _write_bytes
from .canonical import canonical_bytes, digest, strict_loads
from .reports import load_report

ZERO='sha256:'+'0'*64
MAX_EVENT_BYTES=1024*1024
MAX_EVENTS=10000


def _reason(value):
    return type(value) is str and 1<=len(value)<=4096


def new_key(path):
    path=Path(path)
    with path.open('xb') as f:
        f.write(secrets.token_bytes(32)); f.flush(); os.fsync(f.fileno())
    os.chmod(path,0o600)


def _key(path):
    raw=_read_bounded(Path(path),64)
    if len(raw)!=32: raise ValueError('Expected a 256-bit local operator key')
    return raw


def _timestamp(value):
    if type(value) is not str or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',value):
        raise ValueError('Expected a UTC timestamp')
    return datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def read_events(directory,key_path,*,expected_head=None):
    root=Path(directory).absolute()
    if root.resolve()!=root or root.is_symlink(): raise ValueError('Redirected registry')
    key=_key(key_path); events=[]; head=ZERO
    files=sorted(root.glob('*.json')) if root.exists() else []
    if len(files)>MAX_EVENTS: raise ValueError('Registry event limit exceeded')
    if root.exists() and any(p.name!='.write.lock' and p not in files for p in root.iterdir()):
        raise ValueError('Unexpected registry file')
    for i,p in enumerate(files,1):
        if p.name!=f'{i:08d}.json': raise ValueError('Registry gap or reordering')
        event=strict_loads(_read_bounded(p,MAX_EVENT_BYTES).decode('utf-8'))
        signature=event.get('authentication'); body={k:v for k,v in event.items() if k!='authentication'}
        if (set(body)!={'version','sequence','previous','created_at_utc','key_id','action','payload'}
                or body['version']!='evidence-lifecycle.v1' or body['sequence']!=i or body['previous']!=head
                or body['key_id']!=hashlib.sha256(key).hexdigest()
                or not isinstance(signature,str) or not hmac.compare_digest(signature,hmac.new(key,canonical_bytes(body),'sha256').hexdigest())):
            raise ValueError('Invalid authenticated lifecycle chain')
        _timestamp(body['created_at_utc'])
        events.append(event); head=digest(event)
    if expected_head is not None and head!=expected_head: raise ValueError('Registry head differs from trusted checkpoint')
    _states(events)
    return events,head


def _states(events):
    states={}; bad_harness=set()
    for event in events:
        p=event['payload']; action=event['action']
        if type(p) is not dict or type(action) is not str: raise ValueError('Invalid lifecycle event types')
        if action=='register':
            if set(p)!={'report_id','scope','verdict','expires_at_utc'} or p['report_id'] in states:
                raise ValueError('Invalid/duplicate registration')
            from .schemas import QualificationScope
            QualificationScope.model_validate(p['scope'])
            if not re.fullmatch('sha256:[0-9a-f]{64}',p['report_id']) or p['verdict'] not in ('qualified','rejected','inconclusive'):
                raise ValueError('Invalid report registration')
            if type(p['expires_at_utc']) is not str: raise ValueError('Invalid expiry')
            if p['expires_at_utc']: _timestamp(p['expires_at_utc'])
            states[p['report_id']]={**p,'status':'active'}
        elif action in ('withdraw','supersede'):
            keys={'report_id','reason'}|({'replacement_report_id'} if action=='supersede' else set())
            if set(p)!=keys or p['report_id'] not in states or not _reason(p['reason']):
                raise ValueError('Unknown report or invalid lifecycle event')
            current=states[p['report_id']]
            if current['status']!='active': raise ValueError('Report already inactive')
            if action=='supersede':
                replacement=states.get(p['replacement_report_id'])
                if not replacement or replacement is current or replacement['status']!='active' or replacement['verdict']!='qualified':
                    raise ValueError('Expected a distinct active qualified replacement')
                for k in ('source_fingerprint_id','destination_fingerprint_id','workload_digest','transform_id'):
                    if replacement['scope'][k]!=current['scope'][k]: raise ValueError('Replacement scope differs')
            current['status']='withdrawn' if action=='withdraw' else 'superseded'
            current['reason']=p['reason']
        elif action=='withdraw-verifier':
            if set(p)!={'harness_digest','reason'} or not re.fullmatch('sha256:[0-9a-f]{64}',p['harness_digest']) or not _reason(p['reason']):
                raise ValueError('Invalid verifier withdrawal')
            bad_harness.add(p['harness_digest'])
        else: raise ValueError('Unknown lifecycle action')
    return states,bad_harness


def append_event(directory,key_path,action,payload,*,expected_head):
    root=Path(directory).absolute(); root.mkdir(parents=True,exist_ok=True)
    if root.resolve()!=root: raise ValueError('Redirected registry')
    lock=root/'.write.lock'
    with lock.open('xb'): pass
    try:
        events,head=read_events(root,key_path,expected_head=expected_head)
        if len(events)>=MAX_EVENTS: raise ValueError('Registry event limit reached')
        key=_key(key_path)
        body={'version':'evidence-lifecycle.v1','sequence':len(events)+1,'previous':head,
              'created_at_utc':datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
              'key_id':hashlib.sha256(key).hexdigest(),'action':action,'payload':payload}
        event={**body,'authentication':hmac.new(key,canonical_bytes(body),'sha256').hexdigest()}
        _states([*events,event])
        raw=canonical_bytes(event)
        if len(raw)>MAX_EVENT_BYTES: raise ValueError('Lifecycle event exceeds read bound')
        _write_bytes(root/f'{len(events)+1:08d}.json',raw)
        return digest(event)
    finally: lock.unlink()


def register(directory,key_path,report_directory,*,expected_head,expires_at_utc=''):
    report=load_report(report_directory).report
    return append_event(directory,key_path,'register',{'report_id':report.report_id,
        'scope':report.scope.model_dump(mode='json'),'verdict':report.verdict,'expires_at_utc':expires_at_utc},expected_head=expected_head)


def applicability(directory,key_path,report_directory,expected_scope,*,expected_head,now=None):
    bundle=load_report(report_directory)
    events,head=read_events(directory,key_path,expected_head=expected_head)
    states,bad=_states(events); item=states.get(bundle.report.report_id)
    if item and (item['scope']!=bundle.report.scope.model_dump(mode='json') or item['verdict']!=bundle.report.verdict):
        raise ValueError('Registration differs from validated report')
    current=now or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    _timestamp(current)
    if not item: status='unregistered'
    elif item['status']!='active': status=item['status']
    elif item['scope']['harness_digest'] in bad: status='verifier-withdrawn'
    elif item['expires_at_utc'] and _timestamp(current)>=_timestamp(item['expires_at_utc']): status='expired'
    elif item['verdict']!='qualified': status='not-qualified'
    elif item['scope']!=expected_scope.model_dump(mode='json'): status='scope-mismatch'
    else: status='applicable'
    return {'version':'evidence-applicability.v1','report_id':bundle.report.report_id,'status':status,
            'head_id':head,'authenticated_operator_record':True,'new_qualification':False}
