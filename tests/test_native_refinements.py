"""Native integration regressions. Runtime stub tests are NOT runtime attestation."""
import pytest
import torch

from stateabi.artifacts import capture_artifact, write_artifact
from stateabi.assurance import compare_logits
from stateabi.fingerprint import IdentityError, fingerprint_producer, check_identity
from stateabi.harness import verify_artifact
from stateabi.policy import Case
from stateabi.reference import TinyTransformer
from stateabi.scalar_reference import snapshot, full, metrics
from stateabi.study import make_policy
from stateabi.transition_study import transition_preflight, run_transition_suite
from stateabi.reproduce import Recipe, run_recipe, reduce_recipe


@pytest.fixture(autouse=True)
def single_thread():
    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(previous)


@pytest.mark.parametrize('seed', [0, 42, 91])
@pytest.mark.parametrize('tokens', [[1], [1, 3, 5], [7, 7, 2, 4, 1, 6, 9, 3]])
def test_independent_scalar_agrees_at_all_positions(seed, tokens):
    model = TinyTransformer(seed)
    oracle = full(snapshot(model), tokens)
    logits, _ = model.full(tokens)
    cache = None
    for i, token in enumerate(tokens):
        resumed, cache = model.step(token, cache)
        for observed in (logits[i].tolist(), resumed.tolist()):
            result = metrics(oracle[i], observed)
            assert result['max_centered_error'] < 1e-5
            assert result['kl'] < 1e-10
            assert result['top1_equal']


def test_scalar_detects_common_full_and_step_output_defect(monkeypatch):
    model = TinyTransformer()
    oracle = full(snapshot(model), [1, 3, 5])[-1]
    original = torch.nn.Linear.forward
    def faulty(layer, value):
        result = original(layer, value)
        if layer is model.output[1]:
            result = result + torch.arange(64, dtype=result.dtype)
        return result
    monkeypatch.setattr(torch.nn.Linear, 'forward', faulty)
    logits, _ = model.full([1, 3, 5])
    assert metrics(oracle, logits[-1].tolist())['max_centered_error'] > 1


@pytest.mark.parametrize('a,b', [([0., 0., 2.], [0., 1., 2.]),
    ([100., -100., 0.], [99., -100., 1.]), ([1., 2., 3.], [11., 12., 13.]),
    ([0., 0.], [0., 0.])])
def test_verifier_metrics_against_independent_formula(a, b):
    expected = metrics(a, b)
    actual = compare_logits(torch.tensor(a, dtype=torch.float32), torch.tensor(b, dtype=torch.float32))
    assert actual['top1_equal'] == expected['top1_equal']
    for name in ('max_centered_error', 'max_raw_error', 'kl'):
        assert actual[name] == pytest.approx(expected[name], abs=1e-12)


@pytest.fixture
def transition(tmp_path, identity_runtime_stub):
    model = TinyTransformer()
    case = Case(schema_version='0.1', test_id='one', prefix=(1, 3, 5), continuation=(2, 4), protocol='continuation')
    policy = make_policy([case], '0.0001', '0.0000001')
    artifact = capture_artifact(model, case.prefix)
    path = write_artifact(tmp_path / 'capture', artifact)
    return model, case, policy, artifact, path


def contract_for(artifact, candidate, policy, fields):
    return {'version': 'reference-transition.v1', 'source_fingerprint_id': artifact.producer.fingerprint_id,
            'destination_fingerprint_id': candidate.fingerprint_id, 'policy_id': policy.policy_id,
            'allowed_changes': fields}


def test_reviewed_runtime_pair_retests_without_weakening_strict_gate(transition, monkeypatch):
    model, case, policy, artifact, path = transition
    monkeypatch.setattr('stateabi.fingerprint._runtime_identity', lambda _: 'sha256:' + 'b' * 64)
    candidate = fingerprint_producer(model)
    contract = contract_for(artifact, candidate, policy, ['runtime_build_digest'])
    strict = verify_artifact(model, path, case.prefix, case.continuation, tolerance=1e-4, kl_limit=1e-7)
    assert (strict['verdict'], strict['reason']) == ('inconclusive', 'E_DEP_UNKNOWN')
    report = run_transition_suite(model, [case], {'one': path}, policy, contract=contract)
    assert report['outcome'] == 'passed'
    assert report['candidate_stable'] and not report['qualification_authority']
    assert not report['evidence_inherited']
    result = report['observations'][0]['result']
    assert result['candidate_full_calls'] == 0 and result['candidate_step_calls'] == 2
    assert result['clean_runs'] == 6 and result['import_proven']
    with pytest.raises(IdentityError):
        check_identity(artifact.manifest, artifact.producer, candidate, case.prefix)


@pytest.mark.parametrize('fault', ['direction', 'policy', 'wildcard', 'unreviewed', 'wrong_prefix', 'weights'])
def test_transition_refuses_invalid_scope_before_execution(transition, monkeypatch, fault):
    model, case, policy, artifact, path = transition
    monkeypatch.setattr('stateabi.fingerprint._runtime_identity', lambda _: 'sha256:' + 'b' * 64)
    candidate = fingerprint_producer(model)
    contract = contract_for(artifact, candidate, policy, ['runtime_build_digest'])
    if fault == 'direction':
        contract['source_fingerprint_id'], contract['destination_fingerprint_id'] = (
            contract['destination_fingerprint_id'], contract['source_fingerprint_id'])
    if fault == 'policy': contract['policy_id'] = 'sha256:' + 'c' * 64
    if fault == 'wildcard': contract['allowed_changes'] = ['*']
    if fault == 'unreviewed': contract['allowed_changes'] = []
    prefix = [9] if fault == 'wrong_prefix' else case.prefix
    if fault == 'weights':
        with torch.no_grad(): model.tokens.weight[0, 0] += 1
        candidate = fingerprint_producer(model)
        contract = contract_for(artifact, candidate, policy, ['runtime_build_digest'])
    before = model.execution_counts()
    with pytest.raises(IdentityError):
        transition_preflight(artifact.manifest, artifact.producer, candidate, prefix,
                             contract=contract, policy_id=policy.policy_id)
    assert model.execution_counts() == before


def test_transition_requires_full_policy_and_stable_candidate(transition, monkeypatch):
    model, case, policy, artifact, path = transition
    contract = contract_for(artifact, artifact.producer, policy, [])
    with pytest.raises(ValueError):
        run_transition_suite(model, [case], {}, policy, contract=contract)
    original = TinyTransformer.step
    def drifting(model, token, cache=None):
        result = original(model, token, cache)
        monkeypatch.setattr('stateabi.fingerprint._runtime_identity', lambda _: 'sha256:' + 'd' * 64)
        return result
    monkeypatch.setattr(TinyTransformer, 'step', drifting)
    result = run_transition_suite(model, [case], {'one': path}, policy, contract=contract)
    assert result['outcome'] == 'inconclusive' and not result['candidate_stable']


def test_reproduction_rebuilds_each_candidate(identity_runtime_stub):
    recipe = Recipe('synthetic-recipe.v1', 42, (1, 3, 5), (2, 4), 'continuation',
                    'value_shift', '0.0001', '0.0000001', 2)
    calls = []
    def oracle(value):
        result, fingerprint = run_recipe(value, None)
        calls.append((value, fingerprint))
        return result
    reduced, trace = reduce_recipe(recipe, oracle, max_evaluations=6)
    assert len(calls) == len(trace) and len(calls) > 1
    assert oracle(reduced)['verdict'] == 'rejected'
    assert recipe.prefix == (1, 3, 5)


def test_scalar_refuses_nondefault_activation():
    model = TinyTransformer()
    model.blocks[0].ff[2].approximate = 'tanh'
    with pytest.raises(ValueError): snapshot(model)


def test_coverage_integrates_validated_report_without_mutation(transition):
    from stateabi.qualification import run_suite
    from stateabi.reports import ReportBundle
    from stateabi.research_tools import report_coverage
    model, case, policy, artifact, path = transition
    context, observations, report = run_suite(model, [case], {'one': path}, policy)
    bundle = ReportBundle(policy, context, observations, report)
    before = report.model_dump_json()
    view = report_coverage(bundle, artifact.producer, fingerprint_producer(model), unresolved=['cross-engine'])
    assert view['observed_count'] == view['required_count'] == 1
    assert view['observations'][0]['fault'] == 'undeclared'
    assert view['missing_test_ids'] == []
    assert report.model_dump_json() == before
    changed = artifact.producer.model_dump(mode='json')
    changed.pop('fingerprint_id')
    changed['runtime_version'] = 'different'
    candidate = type(artifact.producer).create(**changed)
    with pytest.raises(ValueError): report_coverage(bundle, artifact.producer, candidate, unresolved=[])


@pytest.mark.parametrize('defect', ['metrics', 'completeness', 'fallback', 'missing_metrics', 'counters'])
def test_transition_rechecks_qualified_label(transition, monkeypatch, defect):
    model, case, policy, artifact, path = transition
    original = __import__('stateabi.transition_study', fromlist=['compare_continuation']).compare_continuation
    def buggy_comparison(*args, **kwargs):
        result = original(*args, **kwargs)
        assert result['verdict'] == 'qualified'
        if defect == 'metrics': result['metrics']['max_centered_error'] = 1.0
        if defect == 'completeness': result['compared_steps'] = 1
        if defect == 'fallback': result['import_proven'] = False
        if defect == 'missing_metrics': result.pop('metrics')
        if defect == 'counters': result['candidate_full_calls'] = 1
        return result
    monkeypatch.setattr('stateabi.transition_study.compare_continuation', buggy_comparison)
    contract = contract_for(artifact, artifact.producer, policy, [])
    result = run_transition_suite(model, [case], {'one': path}, policy, contract=contract)
    assert result['outcome'] == ('rejected' if defect == 'metrics' else 'inconclusive')


def test_verifier_detects_token_position_misalignment():
    from stateabi.assurance import compare_continuation
    model = TinyTransformer()
    prefix, tail = [1, 3, 5], [2, 4]
    _, cache = model.full(prefix)
    original = model.full
    def shifted(ids):
        logits, state = original(ids)
        return logits.roll(1, dims=0), state
    model.full = shifted  # Deliberate local verifier fault; no identity claim.
    result = compare_continuation(model, cache, prefix, tail, tolerance=1e-4,
                                  kl_limit=1e-7, prove_reuse=True)
    assert (result['verdict'], result['reason']) == ('rejected', 'E_NUMERIC')
    assert result['first_failing_step'] == 1
