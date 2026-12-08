"""Seeded property sweeps and isolated calibration/fault/benchmark contract tests."""
from copy import deepcopy
import json

import pytest
import torch

from stateabi.artifacts import capture_artifact, write_artifact
from stateabi.assurance import cache_digest, compare_continuation
from stateabi.benchmark import read_study, summarize_samples, worker
from stateabi.policy import Case
from stateabi.reference import TinyTransformer
from stateabi.study import (DESIGN, FILE_FAULTS, NUMERICAL_FAULTS, calibrate, change_cache, datasets,
                            file_fault, make_policy, probe, run_study, summarize)


@pytest.fixture(autouse=True)
def one_thread():
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(previous)


def test_frozen_split_reproducibility_and_disjointness():
    dev, holdout = datasets()
    assert (dev, holdout) == datasets()
    assert len(dev) == 32 and len(holdout) == 64
    assert not {c.prefix for c in dev} & {c.prefix for c in holdout}
    assert len({c.prefix for c in dev + holdout}) == 96
    assert {len(c.prefix) for c in dev} >= {1, 8, 32, 64, 128, 256}
    assert sum(c.protocol == 'first-token-boundary' for c in holdout) == 8


@pytest.mark.parametrize('count', [0, -1, 129, True, 3.5])
def test_invalid_case_counts(count):
    with pytest.raises(ValueError): datasets(count, 4)


def control(value='0.0000002', kl='0.00000000000001'):
    return {'test_id': 'development.000', 'split': 'development', 'fault': 'valid',
            'verdict': 'qualified', 'clean_controls_valid': True, 'import_proven': True,
            'expected_steps': 8, 'compared_steps': 8, 'cached_steps': 8, 'clean_runs': 24,
            'metrics': {'max_raw_error': value, 'max_centered_error': value, 'kl': kl, 'top1_equal': True}}


def test_predeclared_margin_rounding_and_floors():
    assert calibrate([control()]) == {'centered': '0.00001', 'kl': '0.000000000001'}
    assert calibrate([control('0', '0')]) == {'centered': DESIGN['centered_floor'], 'kl': DESIGN['kl_floor']}


@pytest.mark.parametrize('fault', ['holdout', 'bad_control', 'missing_steps', 'missing_repeat',
                                 'duplicate', 'nonfinite', 'top1', 'above_ceiling', 'no_rows'])
def test_invalid_calibration_is_not_silently_widened(fault):
    row = control()
    if fault == 'holdout': row['split'] = 'holdout'
    if fault == 'bad_control': row['clean_controls_valid'] = False
    if fault == 'missing_steps': row['compared_steps'] = 7
    if fault == 'missing_repeat': row['clean_runs'] = 16
    if fault == 'nonfinite': row['metrics']['kl'] = 'NaN'
    if fault == 'top1': row['metrics']['top1_equal'] = False
    if fault == 'above_ceiling': row['metrics']['max_centered_error'] = '0.01'
    rows = [] if fault == 'no_rows' else [row, row] if fault == 'duplicate' else [row]
    with pytest.raises(ValueError): calibrate(rows)


@pytest.mark.parametrize('seed', [42, 43, 44])
@pytest.mark.parametrize('length', [1, 2, 7, 16, 31, 128, 256])
def test_seeded_cache_roundtrip_and_alignment_properties(seed, length):
    generator = torch.Generator().manual_seed(seed + length)
    model = TinyTransformer(seed)
    prefix = torch.randint(0, 64, (length,), generator=generator).tolist()
    continuation = torch.randint(0, 64, (4,), generator=generator).tolist()
    _, cache = model.full(prefix)
    before = cache_digest(cache)
    altered = change_cache(cache, 'roundtrip')
    assert cache_digest(altered) == before
    result = compare_continuation(model, altered, prefix, continuation,
                                   tolerance=1e-4, kl_limit=1e-7, prove_reuse=True)
    assert result['verdict'] == 'qualified' and result['import_proven']
    assert result['candidate_full_calls'] == 0 and result['candidate_step_calls'] == 4
    assert cache_digest(cache) == before


@pytest.fixture
def artifact(tmp_path, identity_runtime_stub):
    model = TinyTransformer()
    case = Case(schema_version='0.1', test_id='test', prefix=(1,), continuation=(2, 4), protocol='continuation')
    captured = capture_artifact(model, case.prefix)
    path = write_artifact(tmp_path / 'valid', captured)
    return model, case, captured, path


@pytest.mark.parametrize('fault', list(FILE_FAULTS))
def test_file_faults_have_specific_preflight_failures(artifact, tmp_path, fault):
    model, case, captured, path = artifact
    destination = tmp_path / fault
    file_fault(path, destination, fault)
    before = model.execution_counts()
    result = probe(model, destination, case, captured.producer, make_policy([case], '0.0001', '0.0000001'))
    assert (result['verdict'], result['reason']) == ('rejected', FILE_FAULTS[fault])
    assert model.execution_counts() == before and not result['metadata_passed']


def test_fault_factory_does_not_mutate_original(artifact):
    _, _, captured, _ = artifact
    before = cache_digest(captured.cache)
    for fault in NUMERICAL_FAULTS:
        change_cache(captured.cache, fault)
        assert cache_digest(captured.cache) == before
    with pytest.raises(ValueError): change_cache(captured.cache, 'unknown')


def test_reduced_study_freezes_before_holdout_and_roundtrips(tmp_path, identity_runtime_stub):
    path = tmp_path / 'study'
    snapshots = []
    def progress(message):
        if message.startswith('Calibration frozen'):
            snapshots.append((path / 'calibration.json').read_bytes())
            assert not (path / 'states/holdout.000').exists()
    result = run_study(TinyTransformer(), path, development_count=6, holdout_count=6, progress=progress)
    assert result['expected_outcomes_met']
    assert result['summary']['false_approvals'] == result['summary']['false_rejects'] == 0
    assert snapshots == [(path / 'calibration.json').read_bytes()]
    loaded, policy = read_study(path)
    assert policy.policy_id == result['policy_id']
    rows = loaded['observations.json']['observations']
    assert len(rows) == 6 * len(NUMERICAL_FAULTS) + len(FILE_FAULTS) + 4
    descriptors = loaded['plan.json']['development'] + loaded['plan.json']['holdout']
    assert all('prefix' not in item and 'continuation' not in item for item in descriptors)
    assert all(set(item) == {'test_id', 'prefix_digest', 'prefix_length', 'continuation_digest', 'steps', 'protocol'}
               for item in descriptors)
    with pytest.raises(FileExistsError): run_study(TinyTransformer(), path, development_count=2, holdout_count=2)
    (path / 'calibration.json').write_bytes(b'{}')
    with pytest.raises(ValueError): read_study(path)


def test_holdout_failure_is_retained_without_recalibration(tmp_path, identity_runtime_stub, monkeypatch):
    from stateabi import study
    original = study.probe
    def fail(model, path, case, candidate, policy):
        result = original(model, path, case, candidate, policy)
        if case.test_id.startswith('holdout') and path.name == 'valid':
            result.update(verdict='rejected', reason='E_NUMERIC')
        return result
    monkeypatch.setattr(study, 'probe', fail)
    output = tmp_path / 'failed'
    result = run_study(TinyTransformer(), output, development_count=2, holdout_count=2)
    assert not result['expected_outcomes_met'] and result['summary']['false_rejects'] == 2
    assert (output / 'COMPLETE.json').is_file()
    frozen = json.loads((output / 'calibration.json').read_text())
    assert result['thresholds'] == frozen['thresholds']
    with pytest.raises(ValueError): read_study(output)


def test_wrong_study_model_is_not_mislabeled(tmp_path):
    with pytest.raises(ValueError): run_study(TinyTransformer(43), tmp_path / 'wrong')
    assert not (tmp_path / 'wrong').exists()


def test_benchmark_statistics_include_all_five_observations():
    samples = [{'wall_ns': x, 'cpu_ns': x * 2} for x in (1, 2, 3, 4, 100)]
    result = summarize_samples(samples)
    assert result['wall_ns'] == {'median': 3, 'p95_nearest_rank': 100, 'min': 1, 'max': 100}
    assert result['cpu_ns']['median'] == 6
    with pytest.raises(ValueError): summarize_samples(samples[:4])
    bad = deepcopy(samples); bad[0]['wall_ns'] = -1
    with pytest.raises(ValueError): summarize_samples(bad)


def test_summary_denominators_do_not_count_characterization_as_negative():
    rows = [{'fault': 'strong', 'expected': 'rejected', 'verdict': 'qualified', 'reason': 'OK', 'metadata_passed': True},
            {'fault': 'tiny', 'expected': 'characterize', 'verdict': 'qualified', 'reason': 'OK', 'metadata_passed': True}]
    summary = summarize(rows)
    assert summary['negative_cases'] == summary['false_approvals'] == 1
    assert summary['by_fault']['tiny']['unexpected'] == 0


@pytest.mark.parametrize('mode,repeats', [('unknown', 5), ('metadata_only', 4), ('metadata_only', True)])
def test_worker_rejects_invalid_configuration_before_io(tmp_path, mode, repeats):
    with pytest.raises(ValueError): worker(tmp_path / 'missing', mode, tmp_path / 'output', repeats)
    assert not (tmp_path / 'output').exists()
