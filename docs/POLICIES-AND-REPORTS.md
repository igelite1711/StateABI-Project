# T07 policies, evidence and immutable reports

T07 implements fresh policy evaluation and report storage for the existing tiny
Windows CPU FP32 reference adapter. It uses the unchanged Policy, Evidence and
AggregateReport schema version `0.1`. Content-derived IDs version the exact
policy, workload, evidence and report; changing thresholds or cases changes IDs.
The example policy is explicitly provisional, not a calibrated production policy.

## Execute and inspect

The checked-in `configs/reference-case-v1.json` defines a synthetic continuation
case. `configs/reference-policy-v1.json` binds that exact workload, requires two
clean repeats and exact top-1 equality, and uses the existing centered-error
limit `0.0001` and KL limit `0.0000001`. No default policy is silently selected.
These example token IDs are synthetic and public within this local project.

Capture new state with matching threads and the current source:

```python
import torch
from stateabi.artifacts import capture_artifact, write_artifact
from stateabi.policy import load_case
from stateabi.reference import TinyTransformer

torch.set_num_threads(1)
case = load_case("configs/reference-case-v1.json")
write_artifact("artifacts/t07-example", capture_artifact(TinyTransformer(42), case.prefix))
```

Then run with the same environment:

```powershell
python -m stateabi verify --state artifacts/t07-example --case configs/reference-case-v1.json --policy configs/reference-policy-v1.json --out reports/t07-example --threads 1
python -m stateabi report --input reports/t07-example --format json
python scripts/check.py
python scripts/check_reports.py --lock locks/windows-cp312-amd64.txt
```

Use the existing `.venv-lock-check-t04\Scripts\python.exe` on the validated host,
or your installed matching interpreter. `verify` also accepts `--seed` (42 by
default) and `--lock`. It restores the previous thread count on return. The CLI
implements the blueprint's one-case verification interface. The Python suite API
supports 1–256 distinct cases, each with its own explicitly mapped artifact.
Do not use one prefix's artifact for an unrelated case. Boundary cases use the
separate T06 protocol and a corresponding artifact for the shortened prefix.

The `--out` path is a **new directory**, not a mutable JSON file. Exit codes:

| Code | `verify` outcome |
|---|---|
| 0 | Qualified within the synthetic scope; report committed |
| 2 | Rejected; a complete report is committed when scope is available |
| 3 | Inconclusive or operational IO failure; no qualification |
| 4 | Usage, policy or case configuration invalid |
| 5 | Unexpected internal failure before report creation |

An output-storage failure never prints a successful report. Errors before a
scope can be measured emit `committed: false` JSON instead of inventing source
or destination fingerprints. Argument-parser errors go to stderr. Existing output
directories are refused. `report` returns 0 for successful **historical inspection**,
even for a rejected report, or 3 for an invalid/incomplete bundle. Reading an old
report does not measure the current runtime or authorize a new reuse attempt.
The older `artifact-verify` diagnostic command and demo remain supported.

## Python API and policy rules

```python
from stateabi.policy import load_case, load_policy
from stateabi.qualification import run_suite
from stateabi.reports import ReportBundle, write_report, load_report

case = load_case("configs/reference-case-v1.json")
policy = load_policy("configs/reference-policy-v1.json")
context, observations, report = run_suite(
    model, [case], {case.test_id: "artifacts/t07-example"}, policy,
)
bundle = ReportBundle(policy, context, observations, report)
write_report("reports/another-new-run", bundle)
historical = load_report("reports/another-new-run", expected_scope=context.scope)
```

`model` above is a live `TinyTransformer` with matching execution settings. A
suite must exactly match the mandatory test IDs and workload digest, with no
missing, duplicate or extra cases. All cases must share one producer identity;
one measured candidate identity defines the directional destination. Only
`identity.v1` transformation is allowlisted. Non-identity layouts/transforms
remain future work. Policy schema versions other than `0.1` are rejected.

Construct a new policy with `Policy.create(...)`, specifying the suite digest
from `suite_digest(case.descriptor() for case in cases)`, explicit thresholds,
limits and mandatory cases. Serialize using `canonical_model_bytes`. Do not edit
JSON and retain the old policy ID. Decimal thresholds must be positive canonical
strings, at most 128 characters and representable as finite positive float64
inputs to T06. Exponents, NaN, zero, underflow and unknown fields are rejected.
The workload digest binds sorted case IDs, prefix/continuation hashes, lengths,
protocol and the versioned test definition. Artifact paths are not workload IDs.

Policy limits are enforced for prefix/continuation lengths, layers, KV heads,
head dimension and payload bytes before numerical execution. The artifact layer
retains its own independent bounds and checks. T06 performs exact repeated clean
controls, actual cache-use instrumentation and before/after identity checks.

## Evidence binding and aggregation

Each fresh observation contains the measured metrics and timing plus:

- The exact policy, workload, harness-source and test-definition digests.
- Directional producer/destination fingerprints and identity transform.
- An input digest binding the artifact manifest ID and case/geometry descriptor.
- A UUID run ID, UTC run-start timestamp and measured device identity.
- Checks for identity stability, clean controls, cache reuse, step counts and the
  one-based first failing candidate step. Their digest is bound into Evidence.

`Evidence` remains the existing schema. A typed `Observation` envelope stores
the checks alongside it; `RunContext` stores expected bindings without raw tokens.
These envelopes have a documented `0.1` storage format and use strict field
validation. The five existing exported JSON Schemas are unchanged; the envelope
types are additional internal storage contracts, not replacements for Evidence.
The wildcard dependency entry conservatively binds executable identities; T07
does not select tests or reuse inherited observations.

`aggregate(policy, context, observations)` revalidates object IDs and bindings
against the caller's expected context, rather than trusting the recorded verdict.
It requires every mandatory case exactly once from the same run. Missing,
duplicate, inherited, mixed-run, unsealed or wrong-scope evidence gives
inconclusive `E_EVIDENCE`. Complete valid numerical/hard-limit failures reject;
other uncertainty remains inconclusive. A qualified observation must also have
all clean/identity/import flags, exact expected counts, no prefix recomputation,
and no failing step. Aggregation independently compares metrics to policy limits.

Metrics are sealed as canonical decimal strings preserving the exact measured
binary float. Decimal comparison prevents a rounded float threshold from silently
widening the policy. Equality with the exact threshold passes; values above it
fail, even if a rounded T06 comparison had passed. Raw error remains diagnostic;
centered error, KL and top-1 are the gates. Policy changes require a new run.

`load_report(..., expected_scope=...)` additionally checks the supplied direction,
policy, workload, transform and harness identity. It does not check a new artifact
against stored input bindings or remeasure a live host. For explicit comparison
against different expected inputs, use `aggregate` with the expected RunContext;
for a current qualification, execute `run_suite` again. No A-to-C inference or
present-day authorization follows from a historical A-to-B report.

Wall/CPU time is measured per observation. `peak_memory_bytes` records the peak
of **traced Python allocations** during the case, including fingerprint work.
It excludes native PyTorch tensor memory and is not total process peak memory.
The runner owns tracing and refuses an already active tracer. Initial suite
identity/setup and report serialization are outside per-case timing. No latency
or total-memory benchmark is claimed.

## Create-once storage and failure behavior

A committed report directory contains exactly five files:

| File | Purpose |
|---|---|
| `policy.json` | Exact validated policy |
| `context.json` | Expected run/scope and hashed input bindings |
| `observations.json` | Fresh Evidence objects and bound checks |
| `report.json` | Recomputed AggregateReport |
| `COMPLETE.json` | Format version, report ID and all four file checksums |

Before writing, the API revalidates all content and recomputes the aggregate.
It takes an exclusive sibling reservation, writes and flushes a hidden sibling
staging directory, writes the completion marker last, then renames the directory
into place. Existing destinations and competing cooperative reservations are
refused. Readers reject hidden/staging paths, redirected roots/parents, extra or
missing files, checksum/ID mismatches and reports inconsistent with their evidence.
Each payload file is bounded to 8 MiB; the marker is bounded to 16 KiB. The exact
bounded snapshots hashed are also parsed; there is no hash/reopen substitution.

Normal failures clean up their own staging directory and reservation. Abrupt
termination may leave a `.stateabi-report-*` directory and `.<name>.lock`; these
are never accepted as completed reports. The process-exit regression covers an
exit after the marker but before rename. Diagnose abandoned files locally before
manual cleanup or choose a new destination. There is no automatic resume or
retention deletion. A crash after rename can leave a valid committed report;
inspect it before rerunning. Directory fsync is best-effort on this platform.

Immutability means create-once APIs, sealed models and validated committed bytes,
not filesystem WORM enforcement. The owner can still change files externally;
checksums detect changes against the marker, not replacement/resealing of an
entire trusted bundle. Parent paths and the host must remain trusted/quiescent.
No signatures, cross-tenant storage or hostile concurrency guarantee is added.
Default reports contain hashes and aggregates, never raw tokens/logits/tensors;
hashes can still reveal low-entropy inputs. Case input files contain token IDs
and should be handled accordingly.

## Validation and next work

Tests cover stale/wrong-direction evidence, missing controls, metric reevaluation,
all policy limits, CLI outcomes, bounded reads, tampering, overwrite refusal,
normal interruptions and abrupt process exit. Pure aggregation/storage fixtures
are labeled synthetic. Runner integration tests explicitly substitute only the
expensive runtime-byte digest; the native checker uses actual fingerprints.
`scripts/check_reports.py` executes real valid and coherent-corruption cases,
round-trips their immutable reports, refuses overwrite/stale scope and exercises
fresh-process `verify` and `report`. Results: `results/2026-12-07-t07-windows.txt`.

T08 now provides the reference fault/calibration study and CPU/native-memory
benchmarks. Hosted CI and OS-enforced offline execution have not
been demonstrated. Other platforms, real-model/independent-engine adapters,
DBSQ inheritance, authentication and production qualification remain future
work. The new source digest requires recapturing older T05/T06 artifacts.

T08 update: the reference fault/calibration study and CPU benchmarks are now implemented; see FAULT-STUDY.md and BENCHMARKS.md. The original example limits remain unchanged; the separate calibrated policy has its own workload and identity-bound study certificate. Broader and production validation remains outstanding.

## T09 extension

The reference contract above remains supported. T09 also supports the exact
pinned GPT-2 adapter with its own geometry, vocabulary, model inventory and native
dependency lock. It uses these same identity, numerical and report APIs. Real
cases explicitly select `model_contract: "gpt2.v1"`; real report scope is bound
and labeled separately. Historical reference contexts without that optional
field remain readable. See REAL-MODEL.md for the precise contract, commands and
provisional limits. No reference calibration is transferred to GPT-2.
