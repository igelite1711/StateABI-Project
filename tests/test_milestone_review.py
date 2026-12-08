"""Planning/preflight tests do not execute or qualify any serving engine."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('milestone_review_test_target', ROOT/'scripts/review_milestones.py')
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


@pytest.fixture
def plan():
    return json.loads((ROOT/'configs/t11-cross-engine-plan-v1.json').read_text(encoding='utf-8'))


@pytest.mark.parametrize('fault', ['floating-release', 'model-branch', 'source-branch',
    'reversed-engines', 'omitted-hook', 'qualified', 'executed', 'gpu-bool', 'unknown-field'])
def test_plan_cannot_relax_pins_or_claim_completed_work(plan, fault):
    if fault == 'floating-release': plan['engines']['producer']['version'] = 'latest'
    if fault == 'model-branch': plan['model']['revision'] = 'main'
    if fault == 'source-branch': plan['source_reference']['readme_git_blob'] = 'dev'
    if fault == 'reversed-engines':
        plan['engines']['producer'], plan['engines']['consumer'] = plan['engines']['consumer'], plan['engines']['producer']
    if fault == 'omitted-hook': plan['unimplemented_acceptance'].pop()
    if fault == 'qualified': plan['qualification_authority'] = True
    if fault == 'executed': plan['status'] = 'passed'
    if fault == 'gpu-bool': plan['requirements']['minimum_nvidia_devices'] = True
    if fault == 'unknown-field': plan['run_command'] = 'arbitrary executable'
    with pytest.raises(ValueError):
        review.validate_plan(plan)


def test_even_matching_hardware_and_packages_cannot_replace_native_evidence(plan):
    host = {'system': 'Linux', 'gpu': {'status': 'observed', 'device_count': 2},
            'installed_packages': {e['name']: e['version'] for e in plan['engines'].values()}}
    result = review.preflight(plan, host)
    assert all(result['checks'].values())
    assert set(result['blockers']) == review.MISSING_ACCEPTANCE
    assert not result['ready_for_native_experiment']
    assert not result['native_experiment_executed']
    assert not result['qualification_authority']


def test_current_windows_scope_reports_missing_prerequisites(plan):
    host = {'system': 'Windows', 'gpu': {'status': 'unavailable', 'device_count': 0},
            'installed_packages': {}}
    result = review.preflight(plan, host)
    assert not any(result['checks'].values())
    assert result['status'] == 'blocked'


def test_preflight_preserves_plan_and_records_exact_identity(plan):
    before = deepcopy(plan)
    host = {'system': 'Windows', 'gpu': {'status': 'unavailable', 'device_count': 0},
            'installed_packages': {}}
    original = review.preflight(plan, host)
    assert plan == before
    plan['engines']['consumer']['version'] = '0.25.2'
    assert review.preflight(plan, host)['design_id'] != original['design_id']
