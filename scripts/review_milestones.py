"""Read-only T10 evidence review and T11 local preflight; no engine execution.

Exit 0 means the assessment was saved/read, never that T11 or H2 passed.
The selected target is a documented upstream example, not an installed adapter.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess

from stateabi.artifacts import _read_bounded
from stateabi.canonical import digest, strict_loads
from stateabi.selection_study import load_campaign
from stateabi.workflow_io import read_record, write_record

MISSING_ACCEPTANCE = frozenset((
    'target-model-state-contract', 'audited-native-import-hook',
    'independent-import-and-recomputation-instrumentation',
    'full-vocabulary-teacher-forced-observations',
    'target-dtype-calibration-and-frozen-policy',
    'native-hash-locks-and-hardware-capacity-validation',
))


def keys(value, expected):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError('Unexpected plan fields')


def validate_plan(value):
    keys(value, ('version', 'status', 'source_reference', 'engines', 'model',
                 'requirements', 'unimplemented_acceptance', 'qualification_authority'))
    if (value['version'] != 'cross-engine-experiment-plan.v1'
            or value['status'] != 'design-only'
            or value['qualification_authority'] is not False):
        raise ValueError('This plan cannot assert execution or qualification')
    source = value['source_reference']
    keys(source, ('url', 'readme_git_blob', 'verifier_git_blob'))
    if source['url'] != 'https://github.com/LMCache/LMCache/tree/dev/examples/kv_cache_reuse/share_across_engines':
        raise ValueError('Unsupported source reference')
    for field in ('readme_git_blob', 'verifier_git_blob'):
        if type(source[field]) is not str or not re.fullmatch('[0-9a-f]{40}', source[field]) or set(source[field]) == {'0'}:
            raise ValueError('Immutable source blob required')
    keys(value['engines'], ('producer', 'consumer', 'cache'))
    for role, name in (('producer', 'sglang'), ('consumer', 'vllm'), ('cache', 'lmcache')):
        engine = value['engines'][role]
        keys(engine, ('name', 'version'))
        if (engine['name'] != name or type(engine['version']) is not str
                or not re.fullmatch(r'\d+\.\d+\.\d+(?:\.post\d+)?', engine['version'])):
            raise ValueError('Exact engine direction and release pins required')
    model = value['model']
    keys(model, ('repository', 'revision'))
    if (model['repository'] != 'Qwen/Qwen2.5-32B-Instruct' or type(model['revision']) is not str
            or not re.fullmatch('[0-9a-f]{40}', model['revision']) or set(model['revision']) == {'0'}):
        raise ValueError('Exact target model revision required')
    requirement = value['requirements']
    keys(requirement, ('system', 'minimum_nvidia_devices'))
    if (requirement['system'] != 'Linux' or type(requirement['minimum_nvidia_devices']) is not int
            or requirement['minimum_nvidia_devices'] != 2):
        raise ValueError('The chosen upstream target requirements cannot be relaxed')
    missing = value['unimplemented_acceptance']
    if type(missing) is not list or any(type(item) is not str for item in missing) or len(missing) != len(MISSING_ACCEPTANCE) or set(missing) != MISSING_ACCEPTANCE:
        raise ValueError('Unimplemented acceptance work cannot be omitted')
    return value


def inspect_host():
    installed = {}
    for name in ('sglang', 'vllm', 'lmcache'):
        try:
            installed[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            installed[name] = 'not-installed-in-this-interpreter'
    gpu_tool = shutil.which('nvidia-smi')
    gpu = {'status': 'unavailable', 'device_count': 0, 'memory_mib': []}
    if gpu_tool:
        try:
            result = subprocess.run([gpu_tool, '--query-gpu=memory.total', '--format=csv,noheader,nounits'],
                                    capture_output=True, text=True, timeout=10, check=True)
            lines = result.stdout.splitlines()
            if not 1 <= len(lines) <= 64 or any(not re.fullmatch(r'\d+', line.strip()) for line in lines):
                raise ValueError('Unexpected GPU inventory')
            gpu = {'status': 'observed', 'device_count': len(lines), 'memory_mib': [int(line) for line in lines]}
        except (OSError, ValueError, subprocess.SubprocessError):
            gpu['status'] = 'unverified'
    return {'system': platform.system(), 'release': platform.release(),
            'machine': platform.machine(), 'python_version': platform.python_version(),
            'installed_packages': installed, 'gpu': gpu,
            'scope': 'current host and Python interpreter; no remote host inspected'}


def preflight(plan, host):
    plan = validate_plan(plan)
    checks = {'native_linux': host['system'] == 'Linux',
              'nvidia_device_count': host['gpu']['status'] == 'observed'
                  and type(host['gpu']['device_count']) is int and host['gpu']['device_count'] >= 2}
    for engine in plan['engines'].values():
        checks[engine['name'] + '_release'] = host['installed_packages'].get(engine['name']) == engine['version']
    blockers = [name for name, passed in checks.items() if not passed]
    blockers.extend(sorted(MISSING_ACCEPTANCE))
    return {'status': 'blocked', 'design_id': digest(plan), 'checks': checks,
            'blockers': blockers, 'native_experiment_executed': False,
            'ready_for_native_experiment': False, 'qualification_authority': False}


def t10_review(campaign):
    root = Path(campaign).absolute()
    tracked = ('COMPLETE.json', 'result.json')
    before = {name: hashlib.sha256(_read_bounded(root/name, 32*1024*1024)).hexdigest() for name in tracked}
    marker = strict_loads(_read_bounded(root/'COMPLETE.json', 1024*1024).decode('utf-8'))
    if type(marker) is not dict or type(marker.get('version')) is not str:
        raise ValueError('Campaign marker has no supported version')
    if marker['version'] == 'selection-reference-study.v6':
        from stateabi.selection_cold import load_campaign_v6
        result = load_campaign_v6(root)
    else:
        result = load_campaign(root)
    # Both existing readers recompute plans, outcomes, provenance and cost gates.
    after = {name: hashlib.sha256(_read_bounded(root/name, 32*1024*1024)).hexdigest() for name in tracked}
    if before != after:
        raise ValueError('Campaign changed while reviewing')
    h2 = result['h2']
    repetitions = len(h2['cold_campaign_wall_ns']['full'])
    unknown = result['summaries']['holdout']['unknown_field']
    at11 = (repetitions >= 5 and unknown['verified_full_fallback_trials'] == repetitions
            and unknown['unresolved_dependency_trials'] == repetitions)
    at12 = (result['native_default_design_completed'] is True and result['experimental_controls_met'] is True
            and h2['full_rejection_observations'] > 0 and h2['missed_rejection_observations'] == 0)
    return {'status': 'implemented-and-evaluated' if at11 and at12 else 'not-delivered',
            'campaign': str(root), 'version': result['version'], 'evidence_sha256': after,
            'AT-11_full_fallback_observed': at11, 'AT-12_holdout_compared_without_misses': at12,
            'h2_supported': h2['h2_supported_in_study'], 'retain_full_retest': h2['retain_full_retest'],
            'full_rejections': h2['full_rejection_observations'], 'caught_rejections': h2['caught_rejection_observations'],
            'missed_rejections': h2['missed_rejection_observations'], 'inconclusive_observations': h2['unclear_observations'],
            'wall_reduction_basis_points': h2['wall_reduction_basis_points'],
            'full_wall_ns_total': h2['full_wall_ns_total'],
            'selected_wall_ns_total': h2['selected_wall_ns_total'], 'qualification_authority': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign')
    parser.add_argument('--plan', default=str(Path(__file__).resolve().parents[1]/'configs/t11-cross-engine-plan-v1.json'))
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--out')
    action.add_argument('--read')
    args = parser.parse_args()
    if args.read:
        print(json.dumps(read_record(args.read), indent=2))
        return 0
    if not args.campaign:
        parser.error('--campaign is required with --out')
    plan = validate_plan(strict_loads(_read_bounded(Path(args.plan), 64*1024).decode('utf-8')))
    host = inspect_host()
    record = {'version': 'milestone-assessment.v1', 'created_utc': datetime.now(timezone.utc).isoformat(),
              't10': t10_review(args.campaign), 't11': preflight(plan, host),
              't11_plan': plan, 'host_observations': host, 'qualification_authority': False,
              'limitations': ['T11 was not executed', 'T12 interviews and legal clearance require separate evidence']}
    path = write_record(args.out, record)
    print(json.dumps(read_record(path), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
