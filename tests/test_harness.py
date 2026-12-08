"""T06 mechanics with explicit runtime-byte substitution; native smoke is separate."""
import json
import sys

import pytest
import torch

from stateabi.artifacts import Artifact, _build_manifest, capture_artifact, write_artifact
from stateabi.canonical import digest
from stateabi.harness import verify_artifact
from stateabi.reference import Cache, TinyTransformer


@pytest.fixture
def case(tmp_path, identity_runtime_stub):
    old_threads = torch.get_num_threads()
    torch.set_num_threads(1)
    model = TinyTransformer()
    prefix = [1, 3, 5]
    artifact = capture_artifact(model, prefix)
    path = write_artifact(tmp_path / 'valid', artifact)
    yield model, prefix, artifact, path
    torch.set_num_threads(old_threads)


def run(case, continuation=None, **kwargs):
    model, prefix, _, path = case
    return verify_artifact(model, path, prefix, [2, 4, 6] if continuation is None else continuation,
                           **{'tolerance': 1e-4, 'kl_limit': 1e-7, **kwargs})


def test_valid_identity_import_and_aggregates(case):
    model, prefix, artifact, _ = case
    before_full, before_step = model.execution_counts()
    result = run(case)
    assert (result['verdict'], result['reason']) == ('qualified', 'OK')
    assert result['identity_checked'] and result['identity_stable'] and result['import_proven']
    assert result['clean_controls_valid'] and result['clean_runs'] == 6
    assert result['candidate_full_calls'] == 0 and result['candidate_step_calls'] == 3
    assert model.execution_counts() == (before_full + 6, before_step + 3)
    assert result['compared_steps'] == result['cached_steps'] == result['expected_steps'] == 3
    assert result['first_failing_step'] is None
    assert result['manifest_id'] == artifact.manifest.manifest_id
    assert result['producer_fingerprint_id'] == result['candidate_fingerprint_id'] == artifact.producer.fingerprint_id
    assert result['prefix_digest'] == digest(prefix)
    assert result['continuation_digest'] == digest([2, 4, 6])
    assert result['metrics']['max_centered_error'] < 1e-4
    assert result['metrics']['kl'] < 1e-7 and result['metrics']['top1_equal']
    assert result['wall_seconds'] >= 0 and result['cpu_seconds'] >= 0
    encoded = json.dumps(result, allow_nan=False)
    assert str(prefix) not in encoded and '[2, 4, 6]' not in encoded
    assert not any(isinstance(value, (list, tuple, torch.Tensor)) for value in result.values())


@pytest.mark.parametrize('fault,reason,verdict', [
    ('prefix', 'E_PREFIX', 'rejected'), ('weights', 'E_MODEL', 'rejected'),
    ('runtime', 'E_DEP_UNKNOWN', 'inconclusive'), ('legacy', 'E_DEP_UNKNOWN', 'inconclusive'),
    ('stale', 'E_INTEGRITY', 'rejected'), ('manifest', 'E_SCHEMA', 'rejected'),
    ('missing', 'E_IO', 'inconclusive'),
])
def test_preflight_never_executes_model(case, monkeypatch, fault, reason, verdict):
    model, prefix, artifact, path = case
    if fault == 'prefix':
        prefix[0] = 2
    elif fault == 'weights':
        with torch.no_grad():
            model.tokens.weight[0, 0] += 1
    elif fault == 'runtime':
        monkeypatch.setattr('stateabi.fingerprint._runtime_identity', lambda versions: 'sha256:' + 'b' * 64)
    elif fault == 'legacy':
        (path / 'producer.json').unlink()
    elif fault == 'stale':
        payload = path / 'state.safetensors'
        payload.write_bytes(payload.read_bytes() + b'fault')
    elif fault == 'manifest':
        (path / 'manifest.json').write_text('{}')
    elif fault == 'missing':
        (path / 'state.safetensors').unlink()
    before = model.execution_counts()
    result = run(case)
    assert (result['verdict'], result['reason']) == (verdict, reason)
    assert model.execution_counts() == before
    assert result['compared_steps'] == result['cached_steps'] == result['clean_runs'] == 0
    assert not result['identity_checked'] and not result['import_proven']


def test_coherent_fault_passes_identity_but_fails_numerically(case):
    model, prefix, artifact, path = case
    pairs = list(artifact.cache.layers)
    key, value = pairs[0]
    pairs[0] = key, value + 3
    wrong = Cache(tuple(pairs), len(prefix))
    manifest, _ = _build_manifest(wrong, prefix, artifact.producer)
    path = write_artifact(path.parent / 'coherent', Artifact(manifest, wrong, artifact.producer))
    result = run((model, prefix, artifact, path))
    assert (result['verdict'], result['reason']) == ('rejected', 'E_NUMERIC')
    assert result['identity_checked'] and result['identity_stable'] and result['import_proven']
    assert result['compared_steps'] == result['cached_steps'] == 3
    assert result['first_failing_step'] == 1
    assert result['metrics']['max_centered_error'] > 1e-4


@pytest.mark.parametrize('fault', ['nan', 'inf', 'shape', 'unstable', 'exception'])
def test_invalid_clean_controls_prevent_candidate_execution(case, monkeypatch, fault):
    original = TinyTransformer.full
    calls = 0
    def broken(model, ids):
        nonlocal calls
        calls += 1
        logits, cache = original(model, ids)
        if fault == 'nan': logits = logits * float('nan')
        if fault == 'inf': logits = logits * float('inf')
        if fault == 'shape': logits = logits[:, :-1]
        if fault == 'unstable': logits = logits + calls
        if fault == 'exception': raise RuntimeError('control failed')
        return logits, cache
    monkeypatch.setattr(TinyTransformer, 'full', broken)
    before = case[0].execution_counts()
    result = run(case)
    assert (result['verdict'], result['reason']) == ('inconclusive', 'E_CLEAN_UNSTABLE')
    assert result['cached_steps'] == result['compared_steps'] == 0
    assert case[0].execution_counts()[1] == before[1]
    assert not result['clean_controls_valid'] and not result['import_proven']


def test_later_clean_failure_is_not_hidden_by_earlier_candidate_failure(case, monkeypatch):
    original = TinyTransformer.full
    def broken(model, ids):
        logits, cache = original(model, ids)
        return (logits * float('nan') if len(ids) == 5 else logits), cache
    monkeypatch.setattr(TinyTransformer, 'full', broken)
    result = run(case)
    assert result['reason'] == 'E_CLEAN_UNSTABLE' and result['cached_steps'] == 0


@pytest.mark.parametrize('fault', ['nan', 'inf', 'shape', 'exception', 'threshold'])
def test_candidate_numeric_faults(case, monkeypatch, fault):
    original = TinyTransformer.step
    count = 0
    def broken(model, token, cache=None):
        nonlocal count
        count += 1
        logits, updated = original(model, token, cache)
        if count == 2:
            if fault == 'nan': logits = logits * float('nan')
            if fault == 'inf': logits = logits * float('inf')
            if fault == 'shape': logits = logits[:-1]
            if fault == 'exception': raise ValueError('candidate failed')
            if fault == 'threshold':
                logits = logits.clone()
                logits[0] += 2
        return logits, updated
    monkeypatch.setattr(TinyTransformer, 'step', broken)
    result = run(case)
    assert (result['verdict'], result['reason']) == ('rejected', 'E_NUMERIC')
    assert result['first_failing_step'] == 2
    assert result['clean_controls_valid'] and result['identity_stable']
    assert result['candidate_step_calls'] == (3 if fault == 'threshold' else 2)


@pytest.mark.parametrize('fault', ['fallback', 'no_extension', 'changed_prefix', 'mutates_input'])
def test_cache_use_must_be_proven(case, monkeypatch, fault):
    original = TinyTransformer.step
    prefix = case[1]
    def broken(model, token, cache=None):
        if fault == 'fallback':
            logits, updated = model.full(prefix + [token])
            return logits[-1], updated
        logits, updated = original(model, token, cache)
        if fault == 'no_extension': updated = cache
        if fault == 'changed_prefix':
            pairs = list(updated.layers)
            pairs[0] = pairs[0][0] + 1, pairs[0][1]
            updated = Cache(tuple(pairs), updated.length)
        if fault == 'mutates_input':
            with torch.inference_mode(): cache.layers[0][0].add_(1)
        return logits, updated
    monkeypatch.setattr(TinyTransformer, 'step', broken)
    result = run(case)
    assert (result['verdict'], result['reason']) == ('inconclusive', 'E_IMPORT_UNPROVEN')
    assert not result['import_proven'] and result['first_failing_step'] == 1
    if fault == 'fallback': assert result['candidate_full_calls'] == 1


def test_postflight_identity_change_cannot_qualify(case, monkeypatch):
    original = TinyTransformer.step
    def changed(model, token, cache=None):
        output = original(model, token, cache)
        with torch.no_grad(): model.tokens.weight[63, 0] += 1
        return output
    monkeypatch.setattr(TinyTransformer, 'step', changed)
    result = run(case)
    assert result['identity_checked'] and not result['identity_stable']
    assert (result['verdict'], result['reason']) == ('inconclusive', 'E_DEP_UNKNOWN')


def test_first_token_boundary(case):
    result = run(case, continuation=[7], protocol='first-token-boundary')
    assert result['verdict'] == 'qualified'
    assert result['protocol'] == 'first-token-boundary' and result['compared_steps'] == 1


def test_repeated_verification_uses_fresh_imports(case):
    first, second = run(case), run(case)
    for key in ('wall_seconds', 'cpu_seconds'):
        first.pop(key)
        second.pop(key)
    assert first == second and second['verdict'] == 'qualified'


def test_counter_override_is_not_accepted(case, monkeypatch):
    monkeypatch.setattr(case[0], 'execution_counts', lambda: (0, 0))
    result = run(case)
    assert result['verdict'] == 'rejected' and result['reason'] == 'E_MODEL'
    assert result['clean_runs'] == 0


def test_prefix_bound_is_checked_before_io(case):
    model, _, _, path = case
    before = model.execution_counts()
    with pytest.raises(ValueError):
        verify_artifact(model, path, [1] * 257, [2], tolerance=1e-4, kl_limit=1e-7)
    assert model.execution_counts() == before


@pytest.mark.parametrize('kwargs', [
    {'tolerance': 0}, {'kl_limit': -1}, {'tolerance': float('nan')},
    {'kl_limit': float('inf')}, {'tolerance': True}, {'tolerance': '1e-4'},
    {'clean_repeat_count': 1}, {'clean_repeat_count': 11}, {'clean_repeat_count': True},
    {'protocol': 'other'}, {'protocol': 'first-token-boundary'}, {'continuation': []},
    {'continuation': [2] * 17}, {'continuation': [True]},
])
def test_invalid_configuration_does_not_run(case, kwargs):
    before = case[0].execution_counts()
    with pytest.raises(ValueError): run(case, **kwargs)
    assert case[0].execution_counts() == before


def test_repeat_count_and_maximum_bounds(case):
    model, _, _, path = case
    prefix = [1] * 256
    artifact = capture_artifact(model, prefix)
    path = write_artifact(path.parent / 'long', artifact)
    result = run((model, prefix, artifact, path), continuation=[2] * 16, clean_repeat_count=3)
    assert result['verdict'] == 'qualified' and result['clean_runs'] == 48
    assert result['cached_steps'] == 16


@pytest.mark.parametrize('variant,exit_code,reason', [
    ('valid', 0, 'OK'), ('prefix', 2, 'E_PREFIX'), ('legacy', 3, 'E_DEP_UNKNOWN'),
    ('threshold', 4, 'E_CONFIG'), ('threads', 4, 'E_CONFIG'), ('internal', 5, 'E_INTERNAL'),
])
def test_cli_artifact_verify(case, monkeypatch, capsys, variant, exit_code, reason):
    from stateabi.cli import main
    model, prefix, _, path = case
    if variant == 'prefix': prefix = [2, 3, 5]
    if variant == 'legacy': (path / 'producer.json').unlink()
    if variant == 'internal':
        def fail(*args, **kwargs): raise RuntimeError('private diagnostic')
        monkeypatch.setattr('stateabi.harness.verify_artifact', fail)
    args = ['stateabi', 'artifact-verify', '--path', str(path), '--prefix', *map(str, prefix),
            '--continuation', '2', '4', '--tolerance', '0' if variant == 'threshold' else '1e-4',
            '--kl-limit', '1e-7', '--threads', '0' if variant == 'threads' else '1']
    monkeypatch.setattr(sys, 'argv', args)
    previous_threads = torch.get_num_threads()
    assert main() == exit_code
    assert torch.get_num_threads() == previous_threads
    result = json.loads(capsys.readouterr().out)
    assert result['reason'] == reason


def test_cli_requires_explicit_thresholds(monkeypatch):
    from stateabi.cli import main
    monkeypatch.setattr(sys, 'argv', ['stateabi', 'artifact-verify', '--path', 'unused',
                                    '--prefix', '1', '--continuation', '2'])
    with pytest.raises(SystemExit) as error: main()
    assert error.value.code == 4
