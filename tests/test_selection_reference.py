"""Native campaign mechanics. Runtime/peak stubs here are explicitly unit-only."""
import hashlib

import pytest
import torch

from stateabi.canonical import canonical_bytes, digest, strict_loads
from stateabi.selection_protocol import STUDY_VERSION, GUARDED_VERSION, COVERED_VERSION
from stateabi.selection_reference import cases_for, run_campaign
from stateabi.selection_study import load_campaign


def test_frozen_cases_are_reproducible_and_disjoint():
    dev = cases_for('development', 32)
    hold = cases_for('holdout', 64, excluded=[c.prefix for c in dev])
    assert dev == cases_for('development', 32)
    assert len({c.prefix for c in dev + hold}) == 96
    assert {len(c.prefix) for c in hold} == {1, 2, 8, 16, 32, 64, 128, 256}
    assert sum(c.protocol == 'first-token-boundary' for c in hold) == 8
    legacy_dev = cases_for('development', 32, version=STUDY_VERSION)
    legacy_hold = cases_for('holdout', 64, version=STUDY_VERSION, excluded=[c.prefix for c in legacy_dev])
    assert not {c.prefix for c in dev + hold} & {c.prefix for c in legacy_dev + legacy_hold}
    v3_dev = cases_for('development', 32, version=GUARDED_VERSION)
    v3_hold = cases_for('holdout', 64, version=GUARDED_VERSION, excluded=[c.prefix for c in v3_dev])
    assert not {c.prefix for c in dev + hold} & {c.prefix for c in v3_dev + v3_hold}
    v4_dev = cases_for('development', 32, version=COVERED_VERSION)
    v4_hold = cases_for('holdout', 64, version=COVERED_VERSION, excluded=[c.prefix for c in v4_dev])
    assert not {c.prefix for c in dev + hold} & {c.prefix for c in v4_dev + v4_hold}
    prior_unit_dev = cases_for('development', 2, version=COVERED_VERSION, case_pool='mechanics')
    prior_unit_hold = cases_for('holdout', 2, version=COVERED_VERSION, case_pool='mechanics', excluded=[c.prefix for c in prior_unit_dev])
    assert not {c.prefix for c in dev + hold} & {c.prefix for c in prior_unit_dev + prior_unit_hold}
    mechanics_dev = cases_for('development', 2, case_pool='mechanics')
    mechanics_hold = cases_for('holdout', 2, case_pool='mechanics', excluded=[c.prefix for c in mechanics_dev])
    assert not {c.prefix for c in dev + hold} & {c.prefix for c in mechanics_dev + mechanics_hold}
    assert len({c.prefix for c in mechanics_dev + mechanics_hold}) == 4


@pytest.mark.parametrize('count', [0, True, 129])
def test_invalid_case_count(count):
    with pytest.raises(ValueError): cases_for('holdout', count)


def test_reduced_campaign_and_semantic_readback(tmp_path, identity_runtime_stub, monkeypatch):
    monkeypatch.setattr('stateabi.selection_reference.process_peak_working_set', lambda: 123456)
    threads = torch.get_num_threads()
    output = tmp_path / 'campaign'
    result = run_campaign(output, development_count=2, holdout_count=2, case_pool='mechanics')
    assert torch.get_num_threads() == threads
    assert result['experimental_controls_met']
    assert not result['native_default_design_completed']
    assert not result['h2']['h2_supported_in_study']
    assert result['summaries']['holdout']['observer_omission']['missed_rejections'] == 0
    assert result['summaries']['holdout']['observer_omission']['caught_rejections'] == 5
    assert result['summaries']['holdout']['observer_omission']['reconciled_full_retest_trials'] == 5
    assert result['summaries']['holdout']['observer_omission']['unresolved_dependency_trials'] == 0
    assert result['summaries']['holdout']['unknown_field']['unresolved_dependency_trials'] == 5
    assert result['summaries']['holdout']['thread_change']['unclear_tests'] == 0
    assert result['summaries']['holdout']['thread_change_fault']['caught_rejections'] == 5
    assert result['h2']['unclear_observations'] == 0
    assert result['h2']['full_rejection_observations'] == 25
    assert not result['h2']['no_observed_misses_and_complete']
    assert not result['h2']['setup']['review_cost_known']
    assert result == load_campaign(output)
    transition_path = output/'holdout/thread_change.context.json'
    original_context = strict_loads(transition_path.read_text())
    changed_context = strict_loads(transition_path.read_text())
    changed_context['transition']['destination_execution']['threads'] = 3
    body = {k:v for k,v in changed_context['transition'].items() if k != 'transition_id'}
    changed_context['transition']['transition_id'] = digest(body)
    marker_path = output/'COMPLETE.json'
    marker = strict_loads(marker_path.read_text())
    transition_path.write_bytes(canonical_bytes(changed_context))
    marker['files']['holdout/thread_change.context.json'] = hashlib.sha256(transition_path.read_bytes()).hexdigest()
    marker_path.write_bytes(canonical_bytes(marker))
    with pytest.raises(ValueError, match='execution profiles'): load_campaign(output)
    transition_path.write_bytes(canonical_bytes(original_context))
    marker['files']['holdout/thread_change.context.json'] = hashlib.sha256(transition_path.read_bytes()).hexdigest()
    marker_path.write_bytes(canonical_bytes(marker))
    with pytest.raises(FileExistsError): run_campaign(output, development_count=2, holdout_count=2, case_pool='mechanics')
    # Rehashing a fabricated summary must not turn it into accepted evidence.
    result_path = output / 'result.json'
    tampered = strict_loads(result_path.read_text())
    tampered['h2']['h2_supported_in_study'] = True
    result_path.write_bytes(canonical_bytes(tampered))
    marker_path = output / 'COMPLETE.json'
    marker = strict_loads(marker_path.read_text())
    marker['files']['result.json'] = hashlib.sha256(result_path.read_bytes()).hexdigest()
    marker_path.write_bytes(canonical_bytes(marker))
    with pytest.raises(ValueError, match='summary differs'): load_campaign(output)
    result_path.write_bytes(canonical_bytes(result))
    marker['files']['result.json'] = hashlib.sha256(result_path.read_bytes()).hexdigest()
    context_path = output / 'holdout/observer_omission.context.json'
    context = strict_loads(context_path.read_text())
    guard = context['guard']
    assert guard['conflicts'] == ['input.holdout.001']
    guard['requires_full_retest'] = False
    guard['guard_id'] = digest({k: v for k, v in guard.items() if k != 'guard_id'})
    context_path.write_bytes(canonical_bytes(context))
    marker['files']['holdout/observer_omission.context.json'] = hashlib.sha256(context_path.read_bytes()).hexdigest()
    marker_path.write_bytes(canonical_bytes(marker))
    with pytest.raises(ValueError, match='guard differs'): load_campaign(output)


def test_midrun_source_change_leaves_no_completed_campaign(tmp_path, identity_runtime_stub, monkeypatch):
    from stateabi.selection_reference import harness_digest
    expected = harness_digest()
    calls = 0
    def changing():
        nonlocal calls
        calls += 1
        return expected if calls == 1 else 'sha256:' + '0' * 64
    monkeypatch.setattr('stateabi.selection_reference.harness_digest', changing)
    output = tmp_path / 'interrupted'
    threads = torch.get_num_threads()
    with pytest.raises(ValueError): run_campaign(output, development_count=2, holdout_count=2, case_pool='mechanics')
    assert not (output / 'COMPLETE.json').exists()
    assert torch.get_num_threads() == threads
