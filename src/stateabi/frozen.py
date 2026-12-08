"""Copy-once experiment inputs and offline environment reconstruction.

Copies, never links. This is a verified local capsule, not OS-enforced immutability.
The host Python/OS remain external dependencies and are checked on replay.
"""
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile

from .canonical import canonical_bytes, digest, strict_loads
from .artifacts import _read_bounded, _write_bytes

MAX_FILE=1024*1024*1024
MAX_TOTAL=4*1024*1024*1024


def file_hash(path):
    p=Path(path)
    if p.is_symlink() or p.absolute()!=p.resolve() or not p.is_file() or p.stat().st_size>MAX_FILE:
        raise ValueError('Expected bounded regular input')
    h=hashlib.sha256()
    with p.open('rb') as f:
        while chunk:=f.read(1024*1024): h.update(chunk)
    return h.hexdigest()


def _safe_name(name):
    if type(name) is not str: raise ValueError('Unsafe capsule path')
    p=PurePosixPath(name)
    if (type(name) is not str or '\\' in name or ':' in name or p.is_absolute()
            or '..' in p.parts or '.' in p.parts or p.as_posix()!=name or not p.parts):
        raise ValueError('Unsafe capsule path')
    return p


def create_capsule(project, destination, *, lock, wheelhouse=None, model_directory=None):
    project=Path(project).resolve()
    dest=Path(destination).absolute()
    if dest.exists() or dest.is_symlink(): raise FileExistsError(dest)
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.parent.resolve()!=dest.parent: raise ValueError('Redirected capsule parent')
    inputs={}
    for directory in ('src/stateabi','scripts','configs','locks','tests','docs'):
        for p in (project/directory).rglob('*'):
            if '__pycache__' in p.parts or p.suffix in ('.pyc','.pyo'): continue
            if p.is_symlink(): raise ValueError('Symlinked source')
            if p.is_file(): inputs['project/'+p.relative_to(project).as_posix()]=p
    for name in ('pyproject.toml','README.md','AGENTS.md','START-PROMPT.md'):
        inputs['project/'+name]=project/name
    inputs['inputs/dependencies.txt']=Path(lock).resolve()
    if 'sitecustomize' in sys.modules:
        inputs['runtime/sitecustomize.py']=Path(sys.modules['sitecustomize'].__file__)
    for p in Path(sys.executable).parent.glob('*.dll'):
        inputs['runtime/dll/'+p.name]=p
    expected_wheels=set(re.findall(r'--hash=sha256:([0-9a-f]{64})',Path(lock).read_text(encoding='utf-8')))
    if not expected_wheels: raise ValueError('Hashed dependency lock required')
    if wheelhouse:
        found=set()
        for p in sorted(Path(wheelhouse).glob('*.whl')):
            h=file_hash(p)
            if h in expected_wheels:
                inputs['wheels/'+p.name]=p; found.add(h)
        if found!=expected_wheels: raise ValueError('Wheelhouse does not cover exact lock')
    if model_directory:
        from .gpt2 import read_pin, verified_bytes
        for name,spec in read_pin()['files'].items():
            verified_bytes(model_directory,name,spec)
            inputs['model/'+name]=Path(model_directory)/name
    if len(inputs)>30000: raise ValueError('Too many input files')
    stage=Path(tempfile.mkdtemp(prefix='.capsule-',dir=dest.parent))
    manifest={}; total=0
    try:
        for name,source in sorted(inputs.items()):
            _safe_name(name)
            before=file_hash(source); size=source.stat().st_size; total+=size
            if total>MAX_TOTAL: raise ValueError('Capsule exceeds size limit')
            target=stage/name; target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(source,target)
            if file_hash(target)!=before or file_hash(source)!=before:
                raise ValueError('Input changed during freezing')
            manifest[name]={'sha256':before,'bytes':size}
        # Detect changes elsewhere in the input set while it was copied.
        if any(file_hash(p)!=manifest[n]['sha256'] for n,p in inputs.items()):
            raise ValueError('Inputs changed during freezing')
        current={p.relative_to(project).as_posix() for d in ('src/stateabi','scripts','configs','locks','tests','docs')
                 for p in (project/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix not in ('.pyc','.pyo')}
        if current != {n[8:] for n in inputs if n.startswith('project/') and n[8:] not in ('pyproject.toml','README.md','AGENTS.md','START-PROMPT.md')}:
            raise ValueError('Source inventory changed during freezing')
        body={'version':'run-capsule.v1','files':manifest,'offline_wheels_complete':bool(wheelhouse),
              'python_version':sys.version,'python_executable_sha256':file_hash(sys.executable),
              'base_executable_sha256':file_hash(sys._base_executable),
              'host_os_is_external':True,'qualification_authority':False}
        body['capsule_id']=digest(body)
        _write_bytes(stage/'CAPSULE.json',canonical_bytes(body))
        os.rename(stage,dest)
    except BaseException:
        # Retain partial staging inputs for diagnosis; no valid capsule is exposed.
        raise
    return body


def validate_capsule(root, *, check_interpreter=True, expected_id=None):
    root=Path(root).absolute()
    if root.resolve()!=root or root.is_symlink(): raise ValueError('Redirected capsule')
    body=strict_loads(_read_bounded(root/'CAPSULE.json',16*1024*1024).decode('utf-8'))
    data={k:v for k,v in body.items() if k!='capsule_id'}
    if body.get('version')!='run-capsule.v1' or digest(data)!=body.get('capsule_id'):
        raise ValueError('Invalid capsule identity')
    if expected_id is not None and body['capsule_id']!=expected_id: raise ValueError('Capsule differs from pinned identity')
    expected=set(body['files'])|{'CAPSULE.json'}
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if actual!=expected or any(p.is_symlink() for p in root.rglob('*')): raise ValueError('Capsule inventory mismatch')
    total=0
    for name,spec in body['files'].items():
        _safe_name(name); p=root/name
        total+=p.stat().st_size
        if total>MAX_TOTAL or p.stat().st_size!=spec['bytes'] or file_hash(p)!=spec['sha256']:
            raise ValueError('Capsule input changed')
    if check_interpreter and (body['python_version']!=sys.version or body['python_executable_sha256']!=file_hash(sys.executable)
                             or body['base_executable_sha256']!=file_hash(sys._base_executable)):
        raise ValueError('Host Python differs from frozen identity')
    return body


def run_frozen(root, module, arguments, *, python=None, expected_id=None):
    """Run an allowlisted operation from the frozen source, with before/after checks.

    Output and temporary files must live outside the input capsule. No stored
    command is executed. Dependencies are remeasured by ordinary native APIs.
    """
    if module not in ('stateabi','stateabi.workflows','stateabi.reproduce'):
        raise ValueError('Unsupported frozen entry point')
    if not isinstance(arguments,list) or any(type(a) is not str for a in arguments): raise ValueError('Invalid arguments')
    root=Path(root).absolute(); body=validate_capsule(root,expected_id=expected_id)
    env={**os.environ,'PYTHONPATH':str(root/'project/src'),'PYTHONDONTWRITEBYTECODE':'1',
         'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_HUB_DISABLE_TELEMETRY':'1'}
    target=str(python or sys.executable)
    probe="import sys,hashlib,json; print(json.dumps([sys.version,hashlib.sha256(open(sys.executable,'rb').read()).hexdigest(),hashlib.sha256(open(sys._base_executable,'rb').read()).hexdigest()]))"
    import json
    observed=json.loads(subprocess.check_output([target,'-c',probe],env=env,text=True))
    if observed!=[body['python_version'],body['python_executable_sha256'],body['base_executable_sha256']]:
        raise ValueError('Selected Python differs from frozen identity')
    proc=subprocess.run([target,'-m',module,*arguments],env=env,check=False)
    if validate_capsule(root)!=body: raise ValueError('Frozen inputs changed during execution')
    return proc.returncode


def materialize_environment(root, destination):
    root=Path(root).absolute(); body=validate_capsule(root)
    if not body['offline_wheels_complete']: raise ValueError('A complete frozen wheelhouse is required')
    dest=Path(destination).absolute()
    if dest.exists() or dest.is_relative_to(root): raise ValueError('Use a new environment outside frozen inputs')
    subprocess.run([sys._base_executable,'-m','venv',str(dest)],check=True)
    executable=dest/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    subprocess.run([str(executable),'-m','pip','install','--no-index','--no-compile','--find-links',str(root/'wheels'),
                    '-r',str(root/'inputs/dependencies.txt')],check=True)
    if os.name=='nt':
        for p in (root/'runtime/dll').glob('*.dll'): shutil.copyfile(p,dest/'Scripts'/p.name)
        if (root/'runtime/sitecustomize.py').exists():
            shutil.copyfile(root/'runtime/sitecustomize.py',dest/'Lib/site-packages/sitecustomize.py')
    # Import frozen source through PYTHONPATH; editable installs can mutate it.
    subprocess.run([str(executable),'-m','pip','check'],check=True)
    validate_capsule(root)
    return executable
