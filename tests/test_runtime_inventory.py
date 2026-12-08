"""Runtime scan optimizations must still read actual bytes on every new scan."""
import os
from pathlib import Path
import hashlib
import pytest
from stateabi import fingerprint as identity


class Distribution:
    def __init__(self, root, record): self.root, self.record = root, record
    def read_text(self, name):
        assert name == 'RECORD'
        return self.record
    def locate_file(self, entry): return self.root / entry


def test_each_new_scan_rehashes_same_size_same_timestamp_mutations(tmp_path):
    path = tmp_path/'runtime.dll'
    path.write_bytes(b'build-a')
    stamp = path.stat()
    first = identity._MeasurementFiles()
    original = first.digest(path)
    assert first.digest(path) == original
    path.write_bytes(b'build-b')
    os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    assert identity._MeasurementFiles().digest(path) != original


def test_duplicate_file_drift_inside_scan_aborts(tmp_path):
    path = tmp_path/'runtime.dll'; path.write_bytes(b'one')
    scan = identity._MeasurementFiles(); scan.digest(path)
    path.write_bytes(b'changed-length')
    with pytest.raises(identity.IdentityError, match='changed'): scan.digest(path)
    path.unlink()
    with pytest.raises(identity.IdentityError, match='unavailable'): scan.digest(path)


def test_record_lists_missing_code_instead_of_silently_filtering_it(tmp_path, monkeypatch):
    monkeypatch.setattr(identity.sys, 'prefix', str(tmp_path))
    d = Distribution(tmp_path, 'missing.py,,\nignored.txt,,\n')
    entries, record_id = identity._record_code_entries(d)
    assert entries == [('missing.py', tmp_path/'missing.py')]
    assert record_id.startswith('sha256:')
    with pytest.raises(identity.IdentityError): identity._MeasurementFiles().digest(entries[0][1])


@pytest.mark.parametrize('raw', [None, '', 'file.py,,\nfile.py,,\n', 'file.py,\n', '/file.py,,\n',
                                'C:/outside.py,,\n', '../outside.py,,\n', 'bad\\path.py,,\n'])
def test_invalid_or_escaping_record_is_rejected(tmp_path, monkeypatch, raw):
    monkeypatch.setattr(identity.sys, 'prefix', str(tmp_path))
    with pytest.raises(identity.IdentityError): identity._record_code_entries(Distribution(tmp_path, raw))


def test_record_claims_do_not_replace_actual_hashes(tmp_path, monkeypatch):
    monkeypatch.setattr(identity.sys, 'prefix', str(tmp_path))
    path = tmp_path/'runtime.py'; path.write_bytes(b'actual-code')
    entries, _ = identity._record_code_entries(Distribution(tmp_path, 'runtime.py,sha256=forged,1\n'))
    assert identity._MeasurementFiles().digest(entries[0][1]) == identity._file_digest(path)


@pytest.mark.parametrize('size', [0, 1, 1023, 1024*1024, 1024*1024+37])
def test_bounded_readinto_hashes_all_bytes(tmp_path, size):
    path = tmp_path/'code.bin'
    value = bytes(range(256)) * (size//256) + bytes(range(size%256))
    path.write_bytes(value)
    assert identity._file_digest(path) == 'sha256:' + hashlib.sha256(value).hexdigest()


@pytest.mark.parametrize('mutation', ['grow', 'truncate'])
def test_hashing_detects_midread_size_changes(tmp_path, monkeypatch, mutation):
    path = tmp_path/'code.bin'; path.write_bytes(b'a'*100)
    original = Path.open
    class ChangingReader:
        def __init__(self, stream): self.stream = stream; self.changed = False
        def __enter__(self): return self
        def __exit__(self, *args): self.stream.close()
        def fileno(self): return self.stream.fileno()
        def readinto(self, buffer):
            count = self.stream.readinto(buffer)
            if not self.changed:
                self.changed = True
                with original(path, 'ab' if mutation == 'grow' else 'wb') as other:
                    other.write(b'changed')
            return count
    monkeypatch.setattr(Path, 'open', lambda p,*a,**k: ChangingReader(original(p,*a,**k)))
    with pytest.raises(identity.IdentityError, match='changed'):
        identity._file_digest(path)
