# T08 CPU benchmark results — 2026-12-07

These are actual local functional benchmark observations, not projected speedups
or production latency guarantees. The full test suite finished before benchmark
workers started. Workers ran sequentially, one separate process per mode, on the
same fixed reference artifact. Each discarded one warmup and retained five samples.

## Environment and input

- Windows-11-10.0.26300-SP0; Python 3.12.10; torch 2.9.1+cpu.
- Processor identification: `Intel64 Family 6 Model 140 Stepping 1, GenuineIntel`; 8 logical CPUs reported.
- One PyTorch CPU thread; CPU FP32 seed-42 tiny model; 128-token repeated prefix,
  eight fixed continuation tokens and three clean repeats per step.
- Same measured identity for study and all workers:
  `sha256:ba7b45383c4a7598e20ef9123dde844ebaadc9e35bd1bcda2b5f2cce7e976909`.
- Calibrated centered limit `0.00001`, KL `0.000000000001`; exact top-1 equality.
  Derived one-case benchmark policies retain these limits and bind that one case.
  They do not claim to qualify the entire 64-case holdout workload.
- Calibration certificate: `sha256:9fae0a8748a25916e8a7f1f3149ac40185de0e96464913f24cfce99f91d78d6e`.

## Observed results

| Mode | Median wall (ms) | p95 wall (ms) | Median CPU (ms) | p95 CPU (ms) | Worker peak resident (MiB) |
|---|---:|---:|---:|---:|---:|
| metadata_only | 116.526 | 136.246 | 109.375 | 125.000 | 467.34 |
| numerical_only | 62.679 | 66.825 | 62.500 | 62.500 | 467.37 |
| fingerprint_only | 8911.355 | 9372.929 | 8703.125 | 9031.250 | 467.59 |
| full_policy_report | 44399.304 | 49551.335 | 42765.625 | 47906.250 | 487.61 |

The p95 is the nearest-rank statistic (with five samples, the maximum). Five
observations are descriptive, not a reliable tail-latency or confidence estimate.
All raw nanosecond samples, minima/maxima and environment identities are retained
in `results/2026-12-07-t08-benchmarks.json`. No sample was discarded after warmup.

## What each measurement includes

`metadata_only` reads and validates the complete artifact, sidecar, digest and
payload. It does not freshly fingerprint the candidate or compare numerical
behavior. `numerical_only` starts from already loaded cache state and runs the
shared clean/cached comparison with reuse checks. `fingerprint_only` measures
the actual producer, including uncached runtime file hashing. None of these
component measurements alone is a qualification decision.

`full_policy_report` uses unchanged T07 `run_suite`: initial candidate measurement,
per-case before/after identity checks, numerical controls, policy aggregation,
Python allocation tracing, a new immutable report commit and validated report
readback. Every warmup and sample qualified and retained a distinct committed
report. This mode includes its normal identity overhead; component timings are
not additive because the full path also performs allocation tracing and storage.

Wall time uses `perf_counter_ns`; CPU time uses `process_time_ns`. Timing covers
the operation inside a warm worker, excluding interpreter startup, fixture setup,
one warmup and the extra identity scans bracketing the whole worker. All those
excluded steps really ran; they are not reported as per-operation latency.
The full-policy sample still includes all identity scans normally required by T07.

The memory column is Windows `GetProcessMemoryInfo.PeakWorkingSetSize`: one
process-lifetime resident high-water mark per worker, measured after all samples.
It includes Python, native PyTorch/library pages, imports, identity setup, warmup
and measured work. It is neither incremental per-call allocation nor a memory
limit, and the similar component peaks largely reflect shared setup costs.
T07 Evidence.Timing retains its separately labeled Python-tracemalloc peak;
the new native resident measurement does not reinterpret that older field.

Filesystem caches are warm/uncontrolled. No CPU affinity, frequency/power-state
pinning or whole-machine background-load isolation is claimed. Modes perform
different amounts of work, so their ratios are not optimization speedups. This
is not a DBSQ selector benchmark. Identity hashing dominates this host's checked
workflow; reusing hashes would need a separately reviewed correctness contract.

## Reproduce

```powershell
python scripts/run_study.py --out .check-runs/new-t08-run --lock locks/windows-cp312-amd64.txt --benchmarks
```

Use the validated local interpreter and a new directory. The benchmark reader
requires a complete, intact, successful study with matching source, regenerated
cases and frozen limits. A changed runtime/source identity refuses the benchmark;
rerun development calibration and holdout evaluation. Reusing an existing output
directory is refused. Worker failure or missing native memory measurements stops
the run rather than inventing observations. Raw output/report retention is local.

CI runs the functional study without benchmarks; no noisy wall-clock threshold
is asserted. Hosted CI, cold-cache/long-run statistics, other workload lengths,
thread counts/CPUs/platforms, per-operation native allocations and real-model
performance remain future work. No benchmark result authorizes production reuse.
