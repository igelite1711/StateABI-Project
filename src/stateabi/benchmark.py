"""Isolated Windows CPU workers; timing observations, not speedup guarantees."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time

import torch

from .artifacts import _read_bounded, load_artifact
from .assurance import compare_continuation
from .canonical import digest, strict_loads
from .fingerprint import fingerprint_producer
from .policy import suite_digest
from .qualification import harness_digest, run_suite
from .reference import TinyTransformer
from .reports import ReportBundle, write_report, load_report
from .schemas import Policy
from .study import datasets, make_policy, write_new

MODES = ('metadata_only', 'numerical_only', 'fingerprint_only', 'full_policy_report')


def _linux_peak_working_set():
    """Linux process-lifetime resident high-water mark (VmHWM, including native memory)."""
    try:
        with open('/proc/self/status', encoding='ascii') as stream:
            for line in stream:
                if line.startswith('VmHWM:'):
                    value = int(line.split()[1]) * 1024
                    if value > 0:
                        return value
                    break
    except (OSError, ValueError) as error:
        raise OSError('Process memory measurement failed') from error
    raise OSError('Invalid process peak memory')


def process_peak_working_set():
    """Supported-host process-lifetime resident high-water mark, including native memory."""
    if sys.platform == 'linux':
        return _linux_peak_working_set()
    if sys.platform != 'win32':
        raise OSError('Native process-memory measurement currently requires Windows or Linux')
    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in ('PeakWorkingSetSize', 'WorkingSetSize',
            'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage', 'QuotaPeakNonPagedPoolUsage',
            'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise OSError(ctypes.get_last_error(), 'Process memory measurement failed')
    if counters.PeakWorkingSetSize <= 0:
        raise OSError('Invalid process peak memory')
    return counters.PeakWorkingSetSize


def summarize_samples(samples):
    if len(samples) < 5 or any(type(s[k]) is not int or s[k] < 0 for s in samples for k in ('wall_ns', 'cpu_ns')):
        raise ValueError('At least five valid measured repetitions are required')
    result = {'repetitions': len(samples)}
    for key in ('wall_ns', 'cpu_ns'):
        ordered = sorted(s[key] for s in samples)
        result[key] = {'median': int(statistics.median(ordered)),
                       'p95_nearest_rank': ordered[math.ceil(0.95 * len(ordered)) - 1],
                       'min': ordered[0], 'max': ordered[-1]}
    return result


def read_study(directory):
    root = Path(directory)
    if root.resolve() != root.absolute():
        raise ValueError('Redirected study')
    marker = strict_loads(_read_bounded(root / 'COMPLETE.json', 16384).decode())
    required = {'plan.json', 'producer.json', 'development.json', 'calibration.json', 'policy.json',
                'observations.json', 'result.json'}
    if set(marker) != {'files'} or set(marker['files']) != required:
        raise ValueError('Incomplete study marker')
    loaded = {}
    for name in sorted(required):
        raw = _read_bounded(root / name, 8 * 1024 * 1024)
        if hashlib.sha256(raw).hexdigest() != marker['files'][name]:
            raise ValueError('Study digest mismatch')
        loaded[name] = strict_loads(raw.decode())
    plan, frozen, result = loaded['plan.json'], loaded['calibration.json'], loaded['result.json']
    ident = frozen['calibration_id']
    if (digest({k: v for k, v in frozen.items() if k != 'calibration_id'}) != ident
            or frozen['plan_id'] != digest(plan) or frozen['development_id'] != digest(loaded['development.json']['observations'])
            or result['calibration_id'] != ident or not result['identity_stable']):
        raise ValueError('Invalid study/calibration binding')
    policy = Policy.model_validate(loaded['policy.json'])
    if policy.policy_id != frozen['policy_id'] or policy.policy_id != result['policy_id']:
        raise ValueError('Policy binding mismatch')
    if plan['harness_digest'] != harness_digest():
        raise ValueError('Study harness changed; rerun calibration')
    development, holdout = datasets(plan['development_count'], plan['holdout_count'])
    if (plan['development'] != [c.descriptor().model_dump(mode='json') for c in development]
            or plan['holdout'] != [c.descriptor().model_dump(mode='json') for c in holdout]
            or policy.suite_digest != suite_digest(c.descriptor() for c in holdout)
            or policy.centered_max_error != frozen['thresholds']['centered']
            or policy.max_kl != frozen['thresholds']['kl']
            or not result['expected_outcomes_met']):
        raise ValueError('Study failed or does not match its frozen suite/thresholds')
    return loaded, policy


def worker(study_directory, mode, output, repeats=5, dependency_lock=None):
    if mode not in MODES or type(repeats) is not int or not 5 <= repeats <= 30:
        raise ValueError('Invalid benchmark mode/repetition count')
    loaded, frozen_policy = read_study(study_directory)
    plan = loaded['plan.json']
    _, holdout = datasets(plan['development_count'], plan['holdout_count'])
    # Predetermined representative length 128, or longest case in a reduced test run.
    case = next((c for c in holdout if len(c.prefix) == 128 and c.protocol == 'continuation'),
                max(holdout, key=lambda c: len(c.prefix)))
    state = Path(study_directory) / 'states' / case.test_id / 'valid'
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    previous_threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        model = TinyTransformer(42)
        before = fingerprint_producer(model, dependency_lock=dependency_lock)
        if before.fingerprint_id != loaded['producer.json']['fingerprint_id']:
            raise ValueError('Benchmark environment differs from calibrated producer')
        policy = make_policy([case], frozen_policy.centered_max_error, frozen_policy.max_kl)
        write_new(output / 'policy.json', policy.model_dump(mode='json'))
        artifact = load_artifact(state)
        samples = []
        for i in range(repeats + 1):  # first iteration is a discarded in-worker warmup
            wall, cpu = time.perf_counter_ns(), time.process_time_ns()
            if mode == 'metadata_only':
                assert load_artifact(state).manifest == artifact.manifest
            elif mode == 'numerical_only':
                result = compare_continuation(model, artifact.cache, case.prefix, case.continuation,
                    tolerance=float(policy.centered_max_error), kl_limit=float(policy.max_kl),
                    clean_repeat_count=policy.clean_repeat_count, prove_reuse=True)
                if result['verdict'] != 'qualified':
                    raise ValueError('Numerical benchmark control failed')
            elif mode == 'fingerprint_only':
                if fingerprint_producer(model, dependency_lock=dependency_lock) != before:
                    raise ValueError('Fingerprint changed in benchmark')
            else:
                ctx, obs, report = run_suite(model, [case], {case.test_id: state}, policy, dependency_lock=dependency_lock)
                if report.verdict != 'qualified':
                    raise ValueError('Full benchmark control failed')
                target = write_report(output / f'run-{i}', ReportBundle(policy, ctx, obs, report))
                if load_report(target).report != report:
                    raise ValueError('Report roundtrip failed')
            sample = {'wall_ns': time.perf_counter_ns() - wall, 'cpu_ns': time.process_time_ns() - cpu}
            if i:
                samples.append(sample)
            print(f'{mode}: {"warmup" if i == 0 else str(i) + "/" + str(repeats)} complete', file=sys.stderr, flush=True)
        after = fingerprint_producer(model, dependency_lock=dependency_lock)
        if after != before:
            raise ValueError('Benchmark identity changed')
        result = {'mode': mode, 'samples': samples, 'statistics': summarize_samples(samples),
            'process_peak_working_set_bytes': process_peak_working_set(), 'warmups': 1,
            'memory_scope': 'worker lifetime resident peak; includes interpreter, imports, setup and warmup; not per-call allocation',
            'timing_scope': 'warm worker operation only; excludes process startup, setup and bracketing identity scans',
            'fingerprint_id': before.fingerprint_id, 'calibration_id': loaded['calibration.json']['calibration_id'],
            'case': case.descriptor().model_dump(mode='json'), 'policy_id': policy.policy_id,
            'python': platform.python_version(), 'platform': platform.platform(), 'torch': str(torch.__version__),
            'threads': torch.get_num_threads(), 'processor': platform.processor(), 'logical_cpu_count': os.cpu_count(),
            'device_identity': before.device_identity, 'runtime_build_digest': before.runtime_build_digest,
            'dependency_lock_digest': before.dependency_lock_digest}
        write_new(output / 'result.json', result)
        return result
    finally:
        torch.set_num_threads(previous_threads)


def run_benchmarks(study_directory, output, *, repeats=5, dependency_lock=None):
    if type(repeats) is not int or not 5 <= repeats <= 30:
        raise ValueError('Expected 5–30 repeats')
    read_study(study_directory)
    output = Path(output)
    if output.resolve() != output.absolute():
        raise ValueError('Redirected benchmark output')
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for mode in MODES:  # sequential: no simultaneous benchmark/test workloads
        command = [sys.executable, '-m', 'stateabi.benchmark', '--study', str(Path(study_directory).resolve()),
                   '--out', str((output / mode).resolve()), '--mode', mode, '--repeats', str(repeats)]
        if dependency_lock:
            command += ['--lock', str(Path(dependency_lock).resolve())]
        completed = subprocess.run(command, capture_output=False, timeout=3600)
        if completed.returncode:
            raise RuntimeError(f'Benchmark worker {mode} failed with exit {completed.returncode}')
        results.append(strict_loads(_read_bounded(output / mode / 'result.json', 1024 * 1024).decode()))
    result = {'scope': 'native_windows_single_thread_reference', 'results': results,
              'limitations': ['not a DBSQ speedup comparison', 'warm filesystem effects are not controlled cold-cache measurements',
                              'five repetitions are descriptive, not a stable tail-latency estimate',
                              'no constant-time, memory-isolation or production-performance guarantee']}
    write_new(output / 'result.json', result)
    write_new(output / 'COMPLETE.json', {'result_digest': digest(result)})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--mode', choices=MODES, required=True)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--lock')
    args = parser.parse_args()
    worker(args.study, args.mode, args.out, args.repeats, args.lock)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
