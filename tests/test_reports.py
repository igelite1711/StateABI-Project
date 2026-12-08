"""Synthetic aggregation/storage fixtures plus explicitly isolated runner tests."""
from dataclasses import replace
from decimal import Decimal
import hashlib
import json
import os
import subprocess
import sys

import pytest
import torch

from stateabi.artifacts import capture_artifact, write_artifact
from stateabi.canonical import canonical_bytes, digest
from stateabi.evidence import Binding, Checks, Observation, RunContext, aggregate, dependency_map
from stateabi.policy import Case, TRANSFORM, decimal_string, load_policy, suite_digest, validate_policy
from stateabi.qualification import run_suite
from stateabi.reference import TinyTransformer
from stateabi.reports import ReportBundle, load_report, write_report
from stateabi.schemas import (Policy, PolicyLimits, QualificationScope, Evidence, EvidenceMetrics,
                             ExecutionProvenance, Timing, canonical_model_bytes)

D = 'sha256:' + '1' * 64
OTHER = 'sha256:' + '2' * 64


def case(test_id='continuation', **changes):
    return Case(**{'schema_version': '0.1', 'test_id': test_id, 'prefix': (1, 3, 5),
                   'continuation': (2, 4), 'protocol': 'continuation', **changes})


def policy(cases=None, **changes):
    cases = cases or [case()]
    return Policy.create(**{'schema_version': '0.1', 'suite_digest': suite_digest(c.descriptor() for c in cases),
        'mandatory_test_ids': tuple(c.test_id for c in cases), 'centered_max_error': '0.0001',
        'max_kl': '0.0000001', 'top1_rule': 'require_equal', 'clean_repeat_count': 2,
        'supported_transformations': (TRANSFORM,), 'limits': PolicyLimits(max_prefix_tokens=256,
            max_continuation_tokens=16, max_layers=2, max_kv_heads=2, max_head_dim=16, max_payload_bytes=131072),
        **changes})


def reseal(item, **changes):
    data = item.model_dump(mode='python')
    data.pop(item._id_field)
    return type(item).create(**{**data, **changes})


def test_model_contract_label_is_bound_to_evidence(bundle):
    changed = bundle.context.model_copy(update={'model_contract': 'gpt2.v1'})
    result = aggregate(bundle.policy, changed, bundle.observations)
    assert result.verdict == 'inconclusive' and 'E_EVIDENCE' in result.reason_codes


def test_historical_reference_context_without_contract_remains_readable(bundle, tmp_path):
    destination = write_report(tmp_path/'historical', bundle)
    context = destination/'context.json'
    data = json.loads(context.read_text())
    del data['model_contract']
    context.write_bytes(canonical_bytes(data))
    marker = destination/'COMPLETE.json'
    completion = json.loads(marker.read_text())
    completion['files']['context.json'] = 'sha256:' + hashlib.sha256(context.read_bytes()).hexdigest()
    marker.write_bytes(canonical_bytes(completion))
    assert load_report(destination) == bundle


@pytest.fixture
def bundle():
    """Declared synthetic inputs for aggregator tests, not measured runtime results."""
    pol = policy()
    scope = QualificationScope(source_fingerprint_id=D, destination_fingerprint_id=OTHER,
        policy_id=pol.policy_id, transform_id=TRANSFORM, workload_digest=pol.suite_digest, harness_digest=D)
    binding = Binding(case=case().descriptor(), manifest_id=D, layer_count=2, kv_heads=2,
                      head_dim=16, payload_bytes=1536)
    ctx = RunContext(schema_version='0.1', scope=scope, run_id='test-run',
                     created_at_utc='2026-12-07T00:00:00Z', bindings=(binding,))
    checks = Checks(identity_checked=True, identity_stable=True, import_proven=True, clean_controls_valid=True,
                    expected_steps=2, compared_steps=2, cached_steps=2, clean_runs=4,
                    candidate_full_calls=0, candidate_step_calls=2)
    ev = Evidence.create(schema_version='0.1', test_id='continuation', **scope.model_dump(),
        input_digest=digest(binding.model_dump(mode='json')), dependency_map=dependency_map(scope, binding, checks),
        status='qualified', metrics=EvidenceMetrics(max_raw_error='0', max_centered_error='0', kl='0', top1_equal=True),
        timing=Timing(wall_time_ns=100, cpu_time_ns=90, peak_memory_bytes=1234),
        provenance=ExecutionProvenance(run_id=ctx.run_id, executed_at_utc=ctx.created_at_utc,
            host_id='synthetic-host', harness_name='synthetic', harness_version='0.1'), reason_codes=(), origin='fresh')
    obs = (Observation(evidence=ev, checks=checks),)
    return ReportBundle(pol, ctx, obs, aggregate(pol, ctx, obs))


def evaluate(bundle, observations):
    return aggregate(bundle.policy, bundle.context, observations)


def test_policy_hash_and_roundtrip(tmp_path):
    pol = policy()
    path = tmp_path / 'policy.json'
    path.write_bytes(canonical_model_bytes(pol))
    assert load_policy(path) == pol
    assert policy(centered_max_error='0.0002').policy_id != pol.policy_id
    assert policy(cases=[case(continuation=(2, 6))]).policy_id != pol.policy_id


@pytest.mark.parametrize('changes', [{'schema_version': '0.2'}, {'centered_max_error': '0'},
    {'centered_max_error': '1e-4'}, {'max_kl': 'NaN'}, {'clean_repeat_count': 1},
    {'top1_rule': 'ignore'}, {'mandatory_test_ids': ()}])
def test_invalid_policy(changes):
    with pytest.raises(ValueError): policy(**changes)


@pytest.mark.parametrize('value', ['0.' + '0' * 200 + '1', '9' * 400])
def test_unrepresentable_threshold(value):
    with pytest.raises(ValueError): validate_policy(policy(centered_max_error=value))


def test_transform_allowlist():
    with pytest.raises(ValueError): validate_policy(policy(supported_transformations=('transpose',)))


def test_decimal_conversion_preserves_binary_measurement():
    for value in (0., 1e-7, 0.0001, 10., 0.1):
        assert Decimal(decimal_string(value)) == Decimal.from_float(value)
    with pytest.raises(ValueError): decimal_string(float('nan'))


def test_complete_aggregate_and_immutable_inputs(bundle):
    assert bundle.report.verdict == 'qualified'
    assert bundle.report == evaluate(bundle, bundle.observations)
    with pytest.raises(TypeError): bundle.observations[0].evidence.dependency_map['policy'] = (D,)


@pytest.mark.parametrize('fault', ['missing', 'duplicate', 'policy', 'harness', 'suite', 'direction',
                                 'input', 'test', 'dependency', 'run', 'inherited', 'unsealed'])
def test_wrong_or_incomplete_evidence_never_qualifies(bundle, fault):
    obs = bundle.observations[0]
    ev = obs.evidence
    if fault == 'missing': records = ()
    elif fault == 'duplicate': records = (obs, obs)
    else:
        changes = {'policy': {'policy_id': OTHER}, 'harness': {'harness_digest': OTHER},
            'suite': {'workload_digest': OTHER},
            'direction': {'source_fingerprint_id': OTHER, 'destination_fingerprint_id': D},
            'input': {'input_digest': OTHER}, 'test': {'test_id': 'unknown'},
            'dependency': {'dependency_map': {}},
            'run': {'provenance': ev.provenance.model_copy(update={'run_id': 'different'})},
            'inherited': {'origin': 'inherited', 'origin_observation_id': D, 'origin_run_id': 'old'}}
        ev = ev.model_copy(update={'input_digest': OTHER}) if fault == 'unsealed' else reseal(ev, **changes[fault])
        records = (obs.model_copy(update={'evidence': ev}),)
    result = evaluate(bundle, records)
    assert result.verdict == 'inconclusive' and 'E_EVIDENCE' in result.reason_codes


@pytest.mark.parametrize('field,value', [('identity_stable', False), ('clean_controls_valid', False),
    ('import_proven', False), ('cached_steps', 1), ('compared_steps', 0), ('candidate_full_calls', 1),
    ('candidate_step_calls', 1), ('clean_runs', 2), ('first_failing_step', 1)])
def test_resealed_missing_controls_never_qualify(bundle, field, value):
    obs = bundle.observations[0]
    checks = obs.checks.model_copy(update={field: value})
    ev = reseal(obs.evidence, dependency_map=dependency_map(bundle.context.scope, bundle.context.bindings[0], checks))
    result = evaluate(bundle, (Observation(evidence=ev, checks=checks),))
    assert result.verdict == 'inconclusive'


@pytest.mark.parametrize('field,value', [('max_centered_error', '0.00010000000000000001'),
    ('kl', '0.000000100000000000001'), ('top1_equal', False)])
def test_aggregate_rechecks_metrics_despite_claimed_pass(bundle, field, value):
    obs = bundle.observations[0]
    ev = reseal(obs.evidence, metrics=obs.evidence.metrics.model_copy(update={field: value}))
    result = evaluate(bundle, (Observation(evidence=ev, checks=obs.checks),))
    assert result.verdict == 'rejected' and result.reason_codes == ('E_NUMERIC',)


@pytest.mark.parametrize('status,reason', [('rejected', 'E_NUMERIC'), ('inconclusive', 'E_CLEAN_UNSTABLE')])
def test_failure_statuses_propagate(bundle, status, reason):
    obs = bundle.observations[0]
    ev = reseal(obs.evidence, status=status, metrics=None, error_code=reason, reason_codes=(reason,))
    assert evaluate(bundle, (Observation(evidence=ev, checks=obs.checks),)).verdict == status


def test_changed_policy_cannot_reuse_old_evidence(bundle):
    pol = policy(centered_max_error='0.0002')
    scope = bundle.context.scope.model_copy(update={'policy_id': pol.policy_id})
    ctx = bundle.context.model_copy(update={'scope': scope})
    assert aggregate(pol, ctx, bundle.observations).verdict == 'inconclusive'


def test_report_roundtrip_and_overwrite_refusal(bundle, tmp_path):
    path = write_report(tmp_path / 'report', bundle)
    loaded = load_report(path, expected_scope=bundle.context.scope)
    assert loaded == bundle
    original = {p.name: p.read_bytes() for p in path.iterdir()}
    with pytest.raises(FileExistsError): write_report(path, bundle)
    assert original == {p.name: p.read_bytes() for p in path.iterdir()}
    with pytest.raises(ValueError): load_report(path, expected_scope=bundle.context.scope.model_copy(update={'policy_id': OTHER}))
    assert b'"prefix":' not in b''.join(original.values())
    assert b'"continuation":' not in b''.join(original.values())


@pytest.mark.parametrize('fault', ['missing_marker', 'missing_evidence', 'extra', 'tamper', 'marker', 'semantic'])
def test_invalid_stores_refused(bundle, tmp_path, fault):
    path = write_report(tmp_path / 'report', bundle)
    if fault == 'missing_marker': (path / 'COMPLETE.json').unlink()
    if fault == 'missing_evidence': (path / 'observations.json').unlink()
    if fault == 'extra': (path / 'extra').write_text('extra')
    if fault == 'tamper': (path / 'report.json').write_bytes(b'{}')
    if fault == 'marker': (path / 'COMPLETE.json').write_text('{}')
    if fault == 'semantic':
        # Even a fresh checksum/ID cannot conceal a report inconsistent with its evidence.
        changed = reseal(bundle.report, completed_test_ids=(), verdict='inconclusive', reason_codes=('E_EVIDENCE',))
        raw = canonical_model_bytes(changed)
        (path / 'report.json').write_bytes(raw)
        marker = json.loads((path / 'COMPLETE.json').read_text())
        marker['files']['report.json'] = 'sha256:' + hashlib.sha256(raw).hexdigest()
        marker['report_id'] = changed.report_id
        (path / 'COMPLETE.json').write_bytes(canonical_bytes(marker))
    with pytest.raises(ValueError): load_report(path)


@pytest.mark.parametrize('phase', ['write', 'rename'])
def test_interrupted_commit_never_appears(bundle, tmp_path, monkeypatch, phase):
    import stateabi.reports as storage
    def fail(*args): raise OSError('simulated interruption')
    monkeypatch.setattr(storage if phase == 'write' else storage.os, '_write_bytes' if phase == 'write' else 'rename', fail)
    path = tmp_path / 'report'
    with pytest.raises(OSError): write_report(path, bundle)
    assert not path.exists()
    assert list(tmp_path.iterdir()) == []


def test_abrupt_process_exit_before_commit(bundle, tmp_path):
    source = write_report(tmp_path / 'source', bundle)
    target = tmp_path / 'interrupted'
    script = ('import os,sys; import stateabi.reports as r; '
              'b=r.load_report(sys.argv[1]); r.os.rename=lambda *args: os._exit(77); '
              'r.write_report(sys.argv[2],b)')
    proc = subprocess.run([sys.executable, '-c', script, str(source), str(target)], timeout=60)
    assert proc.returncode == 77 and not target.exists()
    stages = list(tmp_path.glob('.stateabi-report-*'))
    assert len(stages) == 1
    with pytest.raises(ValueError): load_report(stages[0])
    # A stale reservation must not be silently reused after an abrupt exit.
    with pytest.raises(FileExistsError): write_report(target, bundle)


@pytest.fixture
def runtime(tmp_path, identity_runtime_stub):
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    model = TinyTransformer()
    c = case()
    path = write_artifact(tmp_path / 'state', capture_artifact(model, c.prefix))
    yield model, c, path
    torch.set_num_threads(previous)


def test_measured_runner_and_suite(runtime, tmp_path):
    model, c, path = runtime
    second = case('boundary', continuation=(7,), protocol='first-token-boundary')
    pol = policy([c, second])
    ctx, observations, report = run_suite(model, [c, second], {c.test_id: path, second.test_id: path}, pol)
    assert report.verdict == 'qualified' and len(observations) == 2
    assert all(o.evidence.timing.peak_memory_bytes > 0 for o in observations)
    assert all(o.checks.import_proven for o in observations)
    bundle = ReportBundle(pol, ctx, observations, report)
    assert load_report(write_report(tmp_path / 'result', bundle)) == bundle


def test_policy_limits_checked_before_numerical_execution(runtime):
    model, c, path = runtime
    pol = policy(limits=policy().limits.model_copy(update={'max_prefix_tokens': 2}))
    before = model.execution_counts()
    _, observations, report = run_suite(model, [c], {c.test_id: path}, pol)
    assert report.verdict == 'rejected' and report.reason_codes == ('E_LIMIT',)
    assert model.execution_counts() == before and not observations[0].checks.import_proven


def test_wrong_suite_prevents_execution(runtime):
    model, c, path = runtime
    with pytest.raises(ValueError): run_suite(model, [c], {c.test_id: path}, policy([case(continuation=(2, 6))]))


@pytest.mark.parametrize('field,value', [('max_prefix_tokens', 2), ('max_continuation_tokens', 1),
    ('max_layers', 1), ('max_kv_heads', 1), ('max_head_dim', 8), ('max_payload_bytes', 1024)])
def test_all_policy_limits_rechecked_in_aggregation(bundle, field, value):
    pol = policy(limits=bundle.policy.limits.model_copy(update={field: value}))
    scope = bundle.context.scope.model_copy(update={'policy_id': pol.policy_id})
    ctx = bundle.context.model_copy(update={'scope': scope})
    obs = bundle.observations[0]
    ev = reseal(obs.evidence, policy_id=pol.policy_id,
        dependency_map=dependency_map(scope, ctx.bindings[0], obs.checks))
    report = aggregate(pol, ctx, (Observation(evidence=ev, checks=obs.checks),))
    assert report.verdict == 'rejected' and report.reason_codes == ('E_LIMIT',)


def test_report_size_bounds(bundle, tmp_path, monkeypatch):
    path = write_report(tmp_path / 'report', bundle)
    monkeypatch.setattr('stateabi.reports.MAX_REPORT_FILE', 100)
    with pytest.raises(ValueError): load_report(path)
    with pytest.raises(ValueError): write_report(tmp_path / 'too-large', bundle)
    assert not (tmp_path / 'too-large').exists()


def test_malformed_marker_and_untrusted_policy(bundle, tmp_path):
    path = write_report(tmp_path / 'report', bundle)
    (path / 'COMPLETE.json').write_text('[]')
    with pytest.raises(ValueError): load_report(path)
    data = bundle.policy.model_dump(mode='json')
    data['centered_max_error'] = '0.2'
    policy_path = tmp_path / 'policy.json'
    policy_path.write_bytes(canonical_bytes(data))
    with pytest.raises(ValueError): load_policy(policy_path)


@pytest.mark.parametrize('variant,expected', [('valid', 0), ('wrong_prefix', 2), ('unstable', 3),
                                         ('config', 4), ('internal', 5), ('existing', 3)])
def test_policy_cli(runtime, tmp_path, monkeypatch, capsys, variant, expected):
    from stateabi.cli import main
    model, c, path = runtime
    if variant == 'wrong_prefix': c = case(prefix=(2, 3, 5))
    pol = policy([c])
    if variant == 'config': pol = policy([case('different')])
    if variant == 'unstable':
        original = TinyTransformer.full
        def unstable(self, ids):
            logits, cache = original(self, ids)
            return logits * float('nan'), cache
        monkeypatch.setattr(TinyTransformer, 'full', unstable)
    if variant == 'internal':
        def fail(*args, **kwargs): raise RuntimeError('internal')
        monkeypatch.setattr('stateabi.qualification.run_suite', fail)
    pol_path, case_path, output = tmp_path / 'policy.json', tmp_path / 'case.json', tmp_path / 'report'
    pol_path.write_bytes(canonical_model_bytes(pol))
    case_path.write_bytes(canonical_model_bytes(c))
    if variant == 'existing': output.mkdir()
    monkeypatch.setattr(sys, 'argv', ['stateabi', 'verify', '--state', str(path), '--case', str(case_path),
        '--policy', str(pol_path), '--out', str(output), '--threads', '1'])
    assert main() == expected
    result = json.loads(capsys.readouterr().out)
    if variant in ('valid', 'wrong_prefix', 'unstable'):
        assert load_report(output).report.verdict == result['verdict']
    elif variant != 'existing': assert not output.exists()
