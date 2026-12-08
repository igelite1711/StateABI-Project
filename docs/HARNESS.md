# T06 identity-gated numerical harness

T06 connects the T05 checked artifact import to the existing numerical engine.
The supported scope remains the trusted, quiescent native Windows reference
environment: the tiny untrained CPU FP32 transformer, explicit token IDs and
local files. A `qualified` diagnostic applies only to the supplied experiment.
It is not production authorization or a T07 immutable policy/evidence report.

## Run a case

Capture a new artifact with the current source and matching execution settings:

```python
import torch
from stateabi.artifacts import capture_artifact, write_artifact
from stateabi.harness import verify_artifact
from stateabi.reference import TinyTransformer

torch.set_num_threads(1)
model = TinyTransformer(seed=42)
prefix = [1, 3, 5, 7]
artifact = capture_artifact(model, prefix)
write_artifact("artifacts/t06-example", artifact)  # refuses an existing directory
diagnostic = verify_artifact(
    model, "artifacts/t06-example", prefix, [2, 4, 6],
    tolerance=1e-4, kl_limit=1e-7,
)
print(diagnostic["verdict"], diagnostic["reason"])
```

Then, from the same environment and project root:

```powershell
.\.venv-lock-check-t04\Scripts\python.exe -m stateabi artifact-verify --path artifacts/t06-example --prefix 1 3 5 7 --continuation 2 4 6 --tolerance 1e-4 --kl-limit 1e-7 --threads 1
.\.venv-lock-check-t04\Scripts\python.exe scripts/check.py
.\.venv-lock-check-t04\Scripts\python.exe scripts/check_harness.py --lock locks/windows-cp312-amd64.txt
```

Use your installed environment's interpreter if it has a different directory
name. The API accepts `dependency_lock=PATH`; the CLI accepts `--lock PATH`.
Both default to the accepted lock in the source checkout. Seed, thread counts,
environment flags, source and other measured identity fields must match capture.
`--threads` is optional; when supplied, the CLI restores the previous count on
return. Old T05 captures need recapture because T06 changes the adapter's measured
source digest. Do not edit identity metadata to bypass a mismatch.

The new CLI emits JSON to stdout, with exit 0 qualified, 2 rejected, 3
inconclusive, 4 invalid configuration/usage, and 5 unexpected internal failure.
Argument-parser usage errors go to stderr. API configuration errors raise
`ValueError` before artifact IO. This is a diagnostic command; the proposed
general `verify --policy ... --out ...` workflow remains T07 work.

## Protocol and ordering

1. Validate token IDs (integers 0–63), 1–256 cached-prefix tokens, 1–16
   continuation tokens, finite positive explicit thresholds and 2–10 clean
   repeats (`clean_repeat_count`, CLI `--clean-repeat-count`; default 2).
2. Call `load_artifact_for_model`: validate bounded metadata, measure candidate
   identity, check producer/model/prefix/position/mask/layout bindings, then
   validate and import the exact payload bytes. No numerical execution occurs
   on a failed preflight.
3. For every continuation step j, repeat clean full-sequence execution of
   P+c1+...+cj. Require finite CPU FP32 full-vocabulary outputs and exact repeated
   equality. All clean controls finish before candidate continuation starts.
   A failed later control cannot be hidden by an earlier candidate failure.
4. Starting from the imported cache, feed each fixed continuation token once.
   Compare its 64 logits against the clean final-position logits after consuming
   that same token. There is no stochastic sampling or prefill/post-token shift.
5. Require one incremental call and zero full calls for each candidate step.
   Check exact cache-length growth, shape/dtype, finite values, unchanged imported
   prefix K/V and no mutation of the input cache. Counters are per-model and
   measured as deltas, so capture and clean-control calls are excluded.
6. Measure identity again after numerical work. Any changed or unavailable
   identity makes the run inconclusive, even if its numerical comparison passed.

The reference model's counters are instrumentation, not adversarial attestation.
Their implementation is included in the adapter digest; instance replacement
of the counter method is rejected by identity validation. Trusted class-level
fault injection in tests is explicitly outside the production trust guarantee.
Fresh artifact tensors are imported on every API call; numerical runs never
write back to the saved artifact.

The separate `first-token-boundary` protocol needs an artifact for P[:-1] and a
single continuation token P[-1]. For example, capture `[1, 3, 5]`, then verify
with that cached prefix, continuation `[7]` and
`protocol="first-token-boundary"` (CLI `--protocol first-token-boundary`). It
compares the distribution after the full prefix `[1, 3, 5, 7]`. Empty caches are
unsupported, so a one-token full-prefix boundary case is unavailable. A regular
continuation case is not automatically evidence for the first-token boundary.

## Metrics and diagnostics

The existing `assurance.verify` demo and artifact harness share one comparison
engine. Float64 arithmetic calculates raw maximum absolute error, centered
maximum absolute error (subtract each vector's mean), KL(reference || candidate)
using log-softmax, and exact top-1 agreement. Tiny negative KL roundoff down to
-1e-12 is clamped to zero; more negative values fail. Aggregate maxima and all-step
top-1 agreement are reported; raw error is diagnostic rather than an extra gate.
Centered error and KL must be at or below their explicit limits, and every top-1
must match. Thresholds are never widened on failure.

The example values `1e-4` and `1e-7` preserve the existing demo thresholds. They
are provisional synthetic debugging values, not calibrated real-model policy.
Both are required arguments on the artifact API/CLI. Policy freezing, holdout
calibration and versioned policy evaluation are still outstanding.

Diagnostics record the manifest and producer/candidate fingerprint IDs after
successful checked import, prefix/continuation hashes and lengths, protocol,
thresholds, clean-run count, expected/compared/cached steps, cache-use counters,
identity stability, verdict/reason, and total wall/CPU seconds. Timings include
the uncached identity scans and are observations, not performance benchmarks.
`first_failing_step` is a **one-based continuation index** for candidate numerical
or import failure, or null when none was observed. Metrics are present only when
all candidate logits were comparable; incomplete runs never qualify. Successful
preflight establishes candidate fingerprint equality with the producer; the
recorded candidate ID comes from that equality, not an independent assertion.

No raw token IDs, logits, tensors or artifact paths appear in API diagnostics.
Hashes and identities can still be sensitive, especially for low-entropy inputs.
The native smoke wrapper additionally prints its local scratch path. Numerical
diagnostics are ordinary mutable JSON, not sealed evidence or AggregateReport
schema instances. No reuse of prior observations or directional inference occurs.

| Condition | Diagnostic |
|---|---|
| Wrong model/config/tokenizer or prefix/position/mask | rejected, T05 `E_MODEL` / `E_PREFIX` |
| Unknown/changed runtime or missing producer identity | inconclusive, `E_DEP_UNKNOWN` |
| Payload checksum/truncation, geometry, nonfinite tensor or size bound | rejected, `E_INTEGRITY` / `E_LAYOUT` / `E_NUMERIC` / `E_LIMIT` |
| Other malformed metadata/payload | rejected, `E_SCHEMA` |
| Wrapped or direct file operational error | inconclusive, `E_IO` |
| Invalid or unstable clean output | inconclusive, `E_CLEAN_UNSTABLE` |
| Candidate fallback/recompute or unproven cache extension | inconclusive, `E_IMPORT_UNPROVEN` |
| Candidate invalid logits or exceeded thresholds/top-1 disagreement | rejected, `E_NUMERIC` |
| Post-run identity unavailable or changed | inconclusive, `E_DEP_UNKNOWN` |

## Validation and remaining work

`tests/test_harness.py` uses the named runtime-digest fixture for repeated fault
cases; weights, configuration, lock, device, execution settings and source hashes
remain measured. It covers valid import, identity/IO gates, coherent fresh-digest
corruption, clean instability, nonfinite/shape candidate output, cold fallback,
cache mutation, identity drift, boundary alignment, repeatability, bounds and CLI
exits. Existing model, artifact, identity, schema and runner tests remain enabled.

`scripts/check_harness.py` uses actual native runtime measurements without test
substitutes. It captures fresh state, verifies valid continuation, rejects a wrong
prefix before numerical work, detects same-shape corruption with a valid new
digest, runs the separate boundary case, and verifies the valid artifact in a
fresh CLI process. It retains local artifacts and JSON under ignored
`.check-runs/harness-*`. Exact results: `results/2026-12-07-t06-windows.txt`.
The Windows CI workflow includes this command; hosted execution is unverified.

T07 now provides versioned policies, fresh evidence aggregation, immutable report commits and stale/wrong-scope checks; see POLICIES-AND-REPORTS.md. The T06 diagnostic API remains separate. T08 now adds a reference fault matrix,
calibration/holdout study and timing/memory benchmarks in its measured scope.
Real models, independent engines, other native platform locks, authentication,
hostile concurrency, resource isolation, retention policy and OS-enforced offline
validation remain outside this milestone. Full and incremental paths still
share model weights/components; this is not independent cross-engine validation.

T08 update: the reference fault/calibration study and CPU benchmarks are now implemented; see FAULT-STUDY.md and BENCHMARKS.md. The original example limits remain unchanged; the separate calibrated policy has its own workload and identity-bound study certificate. Broader and production validation remains outstanding.

## T09 extension

The reference contract above remains supported. T09 also supports the exact
pinned GPT-2 adapter with its own geometry, vocabulary, model inventory and native
dependency lock. It uses these same identity, numerical and report APIs. Real
cases explicitly select `model_contract: "gpt2.v1"`; real report scope is bound
and labeled separately. Historical reference contexts without that optional
field remain readable. See REAL-MODEL.md for the precise contract, commands and
provisional limits. No reference calibration is transferred to GPT-2.
