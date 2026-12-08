import json
import os
import subprocess
import sys

from stateabi.artifacts import capture_artifact, write_artifact
from stateabi.artifacts import PAYLOAD_NAME
from stateabi.reference import TinyTransformer
from stateabi.schemas import EnvironmentFingerprint


def test_cli_demo():
    proc = subprocess.run([sys.executable,'-m','stateabi','demo'],capture_output=True,text=True,timeout=60,env={**os.environ,'OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'})
    assert proc.returncode == 0, proc.stderr
    report = json.loads(proc.stdout)
    assert report['expected_outcomes_met']
    assert report['wrong_prefix']['reason'] == 'E_PREFIX'
    assert report['stale_digest']['reason'] == 'E_INTEGRITY'


def test_cli_invalid_command():
    proc = subprocess.run([sys.executable,'-m','stateabi','not-a-command'],capture_output=True,text=True,timeout=30)
    assert proc.returncode != 0


def test_cli_schema_export(tmp_path):
    proc = subprocess.run(
        [sys.executable, '-m', 'stateabi', 'schema', '--out', str(tmp_path)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    assert result['schema_version'] == '0.1'
    assert len(result['exported']) == 5
    assert all((tmp_path / name).is_file() for name in (
        'aggregate-report.schema.json', 'environment-fingerprint.schema.json',
        'evidence.schema.json', 'policy.schema.json', 'state-manifest.schema.json',
    ))


def _write_artifact(tmp_path):
    model = TinyTransformer(seed=42)
    artifact = capture_artifact(model, [1, 2, 3])
    return artifact, write_artifact(tmp_path / 'state', artifact)


def test_cli_artifact_inspect(tmp_path, identity_runtime_stub):
    artifact, destination = _write_artifact(tmp_path)
    proc = subprocess.run(
        [sys.executable, '-m', 'stateabi', 'artifact-inspect', '--path', str(destination)],
        capture_output=True, text=True, timeout=60,
        env={**os.environ, 'OMP_NUM_THREADS': '1', 'MKL_NUM_THREADS': '1'},
    )
    assert proc.returncode == 0, proc.stderr
    result = json.loads(proc.stdout)
    assert result['valid'] is True
    assert result['manifest_id'] == artifact.manifest.manifest_id
    assert result['prefix_length'] == 3
    assert result['layer_count'] == 2
    assert result['payload_bytes'] == artifact.manifest.payload_bytes


def test_cli_artifact_inspect_rejects_tamper(tmp_path, identity_runtime_stub):
    _, destination = _write_artifact(tmp_path)
    payload = destination / PAYLOAD_NAME
    payload.write_bytes(payload.read_bytes() + b'tamper')
    proc = subprocess.run(
        [sys.executable, '-m', 'stateabi', 'artifact-inspect', '--path', str(destination)],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 1
    result = json.loads(proc.stdout)
    assert result['valid'] is False
    assert 'digest' in result['error']


def test_cli_fingerprint_json(identity_runtime_stub, monkeypatch, capsys):
    from stateabi.cli import main
    monkeypatch.setattr(sys, 'argv', ['stateabi', 'fingerprint', '--seed', '42'])
    assert main() == 0
    result = EnvironmentFingerprint.model_validate_json(capsys.readouterr().out)
    assert result.model_id == 'stateabi.tiny-transformer.cpu-fp32.v1'
    assert result.model_revision == result.weights_digest


def test_cli_fingerprint_missing_lock_is_inconclusive(tmp_path):
    proc = subprocess.run(
        [sys.executable, '-m', 'stateabi', 'fingerprint', '--lock', str(tmp_path / 'missing')],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 3, proc.stderr
    report = json.loads(proc.stdout)
    assert report['verdict'] == 'inconclusive'
    assert report['reason'] == 'E_DEP_UNKNOWN'
