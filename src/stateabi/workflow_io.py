"""Bounded, create-once research records. No qualification or authentication."""
import hashlib
import os
from pathlib import Path
import tempfile

from .artifacts import _read_bounded, _write_bytes, _fsync_directory
from .canonical import canonical_bytes, strict_loads
from .policy import decimal_string

LIMIT = 32 * 1024 * 1024


def portable(value):
    """Exact decimal strings for floats; omit unavailable dictionary values."""
    if type(value) is float:
        return decimal_string(value) if value >= 0 else '-' + decimal_string(-value)
    if isinstance(value, dict):
        return {str(k): portable(v) for k,v in value.items() if v is not None}
    if isinstance(value, (tuple, list)):
        return [portable(v) for v in value]
    return value


def write_record(directory, body):
    raw = canonical_bytes(portable(body))
    if len(raw) > LIMIT:
        raise ValueError('Research record exceeds bound')
    dest = Path(directory).absolute()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.parent.resolve() != dest.parent or dest.name.startswith('.'):
        raise ValueError('Expected a trusted visible destination')
    lock = dest.parent / ('.'+dest.name+'.lock')
    with lock.open('xb'): pass
    try:
        if dest.exists() or dest.is_symlink():
            raise FileExistsError(dest)
        stage = Path(tempfile.mkdtemp(prefix='.workflow-',dir=dest.parent))
        _write_bytes(stage/'record.json',raw)
        _write_bytes(stage/'COMPLETE',hashlib.sha256(raw).hexdigest().encode('ascii'))
        os.rename(stage,dest)
        _fsync_directory(dest.parent)
    finally:
        lock.unlink()
    return dest


def read_record(directory):
    root=Path(directory).absolute()
    if root.resolve()!=root or root.is_symlink() or {p.name for p in root.iterdir()}!={'record.json','COMPLETE'}:
        raise ValueError('Incomplete or redirected research record')
    raw=_read_bounded(root/'record.json',LIMIT)
    if _read_bounded(root/'COMPLETE',64)!=hashlib.sha256(raw).hexdigest().encode('ascii'):
        raise ValueError('Research record checksum mismatch')
    return strict_loads(raw.decode('utf-8'))
