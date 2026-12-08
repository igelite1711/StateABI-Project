# T08 reproducible reference fault study and calibration

T08 adds a reproducible, local synthetic study and separate CPU benchmarks. It
does not change T05 identity rules, T06 numerical checks, T07 report evaluation,
the original example policy, or dependency versions. The scope is the seed-42
tiny untrained Windows CPU FP32 reference model with one CPU thread. It is not
real-model calibration, independent-engine validation or production approval.

## Run the study

From the project root, use the existing matching environment:

```powershell
.\.venv-lock-check-t04\Scripts\python.exe scripts/run_study.py --out .check-runs/my-t08-study --lock locks/windows-cp312-amd64.txt
```

Add `--benchmarks` to run the four sequential CPU workers after a successful
study. Use a **new** output directory for each run. Existing outputs are refused.
The default study always uses 32 development and 64 holdout cases; smaller Python
API runs exist for unit tests and clearly record their actual case counts.
Progress is sent to stderr; the study summary is JSON on stdout. Failure exits
nonzero and retains diagnostic files. A complete but failed holdout study retains
its results and completion marker; it does not recalibrate or start benchmarks.

The workflow creates `plan.json`, measured `producer.json`, `development.json`,
`calibration.json`, frozen `policy.json`, `observations.json`, `result.json` and a
checksum `COMPLETE.json`. Actual local artifact fixtures are retained beneath
`states/` and `file-faults/`. Benchmark workers create their own new directories;
full-policy workers retain real T07 immutable reports for every warmup/sample.
No telemetry or external model downloads are introduced. Scratch storage is
ignored by version control and has no automatic retention deletion.

## Freeze development and holdout independently

The versioned design in `stateabi.study.DESIGN` specifies all seeds, lengths,
patterns, labels and calibration rules before execution:

- Model seed 42; development generator seed 81207; holdout seed 91207.
- 32 development and 64 holdout prefixes; no prefix is duplicated across either
  split. The deterministic generator uses a local RNG and preserves global RNG
  state. Prefix lengths cycle through 1, 8, 32, 64, 128 and 256.
- Every fourth prefix repeats one token; others are seeded random token IDs.
- Most cases use eight fixed continuation tokens. Every eighth case uses the
  explicit first-token-boundary protocol, with one final token and an artifact
  for the shortened prefix. Empty caches remain unsupported. The cached prefix
  is at least two tokens for these generated boundary cases.
- Three exact repeated clean full-sequence controls per continuation step, then
  full-vocabulary comparison with the imported cache. Actual cache-use counters
  and retained-prefix checks are required. No stochastic sampling occurs.

The plan records case descriptors and their hashes, never raw token sequences.
Tokens can be regenerated locally using `datasets()`. The holdout is excluded from threshold fitting, not independently blinded to developers: reduced regression studies exercise a subset of the same versioned cases. No numerical formula or expected fault label was changed after those observations. A future tuning study should declare a new evaluation set. The case IDs and workload
digest bind the split, protocol and inputs. All caches are independently captured
from their own prefix; every numerical variant uses freshly deserialized tensors.

Development uses only valid states with the unchanged provisional ceilings
centered `0.0001`, KL `0.0000001`, exact top-1 equality. For each metric, calibration
takes the maximum observed development error, multiplies by eight, applies a
floor (centered `0.000001`, KL `0.000000000001`) and selects the **smallest power
of ten at least that value**. A limit above the existing ceiling aborts the study. Invalid,
unstable, incomplete or nonfinite controls also abort. The safety factor/floors
are declared engineering choices, not statistically established universal bounds.

The calibration certificate binds the design/plan, development observations,
producer fingerprint, selected thresholds and holdout policy ID. It and the policy
are written and flushed **before the first holdout execution**. Holdout results
never enter the formula. The certificate's exact bytes are checked again at the
end. Failed holdout labels are preserved, not used to widen the limits.

The resulting `configs/reference-calibrated-t08-v1.json` is a separate policy for
the exact 64-case holdout workload; the original `reference-policy-v1.json` and
demo defaults remain unchanged. Calibration applies only to the measured model,
software, source and execution identity recorded with the study. A policy alone
is not a calibration certificate for another model/environment; recalibrate after
identity changes. Benchmarks enforce equality with the measured study identity.

## Fault matrix and honest denominators

Every holdout prefix receives these seven variants (448 observations total):

| Variant | Construction | Predeclared expectation |
|---|---|---|
| Valid | Unmodified serialized/imported cache | Qualified in the study |
| Reversible roundtrip | Swap H/T axes, make contiguous, invert, then export | Bit-exact cache and qualified |
| Value shift | Add 3 to layer 0 values, recompute manifest/payload hashes | Numerical rejection |
| Swap K/V | Exchange keys and values in both layers, reseal | Numerical rejection |
| Swap layers | Reverse the two same-shape layers, reseal | Numerical rejection |
| Swap heads | Reverse both heads in K/V, reseal | Numerical rejection |
| Tiny shift | Add 1e-6 to layer 0 values, reseal | Characterization only; no assumed failure |

The reversible fixture is returned to the identity representation before import.
This tests a roundtrip property; it does not enable an unimplemented transform in
T07's allowlist. Generalized layout conversion remains future adapter work.

Fourteen additional file/metadata faults run against the first holdout artifact:
stale checksum, truncation, NaN, Infinity, wrong dtype, wrong shape, extra tensor,
non-inverted axis permutation, prefix/position/mask mismatches, producer binding,
unsupported schema version and oversized manifest. Each has a declared reason
code and must fail before numerical execution. This is bounded malformed-input
testing, not a claim that every malicious file can be safely processed.

Four explicit fingerprint-field mismatch injections cover candidate weights,
configuration, tokenizer and runtime identity. The first three must reject;
unknown runtime identity must be inconclusive. These are labeled metadata
injections, not actual runtime upgrades or claims of changed installed binaries.
Existing T05 tests separately exercise actual model/configuration changes.

The complete native matrix has 466 observations: 128 expected positives, 273
expected rejections, one expected inconclusive runtime mismatch and 64 tiny-shift
characterizations. Counts are recorded by fault and all per-case observations are
retained. Tiny shifts do not inflate the negative denominator. Missing/unstable
controls, cold fallback, stale reports, mixed evidence and interrupted writes
remain covered by the existing T06/T07 tests and run in the full regression suite.

Reports compare metadata/checksum acceptance with numerical detection and count
rejected variants whose top-1 agrees at **all teacher-forced steps**. This is not
a free-running greedy-text experiment. Cases share weights and related prefix
patterns, so they are correlated; no independent-trial false-approval confidence
bound or universal failure-detection claim is inferred from zero observed misses.

## Identity and evidence boundary

The study measures the actual installed producer identity before and after the
batch, checks source stability, and binds each serialized artifact to that
identity. Its batch probe checks metadata identity and imports/hash-validates
actual tensors, then uses the existing numerical comparison engine. It deliberately
uses the measured batch snapshot rather than rereading every installed binary
hundreds of times. This makes the experiment practical on the trusted, quiescent
host, but cannot detect a dependency change that occurs and is undone between
the two measurements.

No normal identity or qualification API is bypassed or changed. Batch observations
are explicitly labeled `bracketed_identity_synthetic_batch_not_T07_evidence` and
are **not** T07 fresh qualification records. The full-policy benchmark separately
executes unchanged `run_suite`, with all per-call identity scans, exact policy
aggregation and real immutable report write/read validation. Its derived one-case
policy uses the frozen limits but does not claim to qualify the entire holdout suite.

For a fresh T07 evaluation of the full calibrated workload, regenerate the cases
with `datasets()`, load the frozen policy, and pass all 64 matching artifact paths
to `run_suite`. This repeats normal per-case identity measurement and can be slow.
The one-case `verify` CLI cannot consume a 64-case policy as if one case completed it.

## Tests and remaining gates

T08 adds deterministic property sweeps across model seeds 42–44 and cache lengths
1, 2, 7, 16, 31, 128 and 256; exact reversible transforms, clean/cached alignment
and input-cache preservation are checked without installing another dependency.
Other tests cover split reproducibility/disjointness, calibration floors/ceilings,
holdout exclusion, freeze ordering, failure retention, every declared file fault,
statistics, counts, output immutability and invalid benchmark configuration.
Unit artifact studies explicitly substitute runtime-byte scanning; actual native
study/benchmark runs use real measurements with no such substitute.

See `BENCHMARKS.md` and `results/2026-12-07-t08-windows.txt` for actual outcomes,
hardware/scope, raw samples and validation commands. The CI workflow runs the
study without performance benchmarks; hosted execution remains unverified.

T09 pinned real-model work is next if authorized. Independent engines, real
runtime upgrades, non-Windows identities/locks, DBSQ selection/inheritance,
OS-enforced offline validation, signatures, process isolation and production
qualification remain outstanding. T08 supplies a reference research study,
not proof that every proposed P0 gate or the DBSQ hypothesis has been satisfied.
