# T10 v3: measured inputs and advisory change reports

This document preserves the historical v3 behavior. The v4/v5 runners add
[an executable coverage contract](SELECTION-COVERAGE.md): known measured-report
conflicts can be reconciled with full fresh retesting, while truly unregistered
fields remain unknown. The byte-binding foundation described below is retained.

The v2 observer-omission control revealed a real boundary weakness: the observer
hashed the changed artifact, then replaced that digest with the old value before
selection. Repeating the same observer before/after execution repeated the lie.
The selector consequently inherited the target's original passing observation.

V3 keeps the runner's actual measurements separate from the advisory report.
`BoundInputs` owns immutable test IDs, canonical case descriptors and artifact
paths. Measurement and numerical execution use the same owned path bindings.
The measurement includes SHA-256 hashes of the actual `manifest.json`,
`producer.json` and `state.safetensors` bytes, plus the existing measured model,
runtime, code, lock, policy, device and execution scope. Each file is bounded to
1 MiB in this tiny reference experiment. Missing, oversized, nonregular or
redirected inputs stop execution; they never fall back to an old pass.

`guard_report` compares that measurement with a separate owned observer report.
A changed, missing or unexpected field adds an unknown-coverage marker and
forces every test to execute freshly. The record preserves both versions and the
exact conflicting fields. Unchanged measured inputs may still inherit original
passing observations under the reviewed dependency catalog. An honestly reported
local input change selects the affected test and the existing mandatory smoke.
The smoke is mandatory when a change is observed, not on an unchanged snapshot.

Both branches remeasure real inputs before and after execution. Persistent drift
aborts without a COMPLETE record. The guard is computed before either branch's
numerical outcomes are available. Its comparison, validation, planning and
selected record persistence are charged to selection. Initial guard/context
creation is also selection-only setup. Shared actual input/configuration
inspection remains charged to both arms. No second full fingerprint pass is
added solely to make the full-retest baseline more expensive.

## Versioned experiment

The script `scripts/run_selection_study.py --out NEW_DIR --lock LOCK` now runs
`selection-reference-study.v3`. V2 records remain readable and historical results
are preserved. The new seeds are 1313207 (development) and 3313207 (holdout).
All 96 default v2 prefixes are excluded, and v3 development/holdout prefixes are
also disjoint. The full design remains 32/64 cases, seven holdout interventions,
one warmup and five measured alternating paired repetitions. Numerical limits,
model seed 42, all negative controls, setup accounting, the 30% savings threshold
and the strict failure rules remain in force. Known synthetic fault operators are
not independently discovered failures. New prefixes do not make them blinded.

The observer-omission control now requires zero misses, five matching rejections
and five verified full fallbacks. Its coverage disagreement still fails the
overall acceptance gate. Matching thread-change inconclusive outcomes still
fail, and unknown manual preparation/review time is not treated as zero.
Repeated observations target the same last numerical case and are correlated.

`selection-input-measurement.v1` and `selection-input-guard.v1` are sealed local
research records. The campaign reader verifies their internal bindings,
recomputes guards/plans/provenance/results and checks reserved v3 case generation.
These are not signatures or T07 qualification evidence. Original five metadata
schemas, numerical thresholds, dependency locks and fresh-only T07 admission
are unchanged.

The low-level `plan_selection` API still operates on caller-asserted snapshots
for legacy record evaluation. It does not measure disk inputs. Its snapshot-only
CLI requires explicit `--allow-unmeasured-research`; schema export is unchanged:

```powershell
python -m stateabi.selection --allow-unmeasured-research --request REQUEST.json --out NEW_PLAN.json
python scripts/run_selection_study.py --out NEW_CAMPAIGN_DIR --lock locks/windows-cp312-amd64.txt
python scripts/run_selection_study.py --read COMPLETED_CAMPAIGN_DIR
```

## Limits and remaining work

This addresses stale/omitted advisory reports inside a closed, trusted-local
runner contract. It does not prove that the reviewed dependency catalog covers
every semantic influence. A compromised runner/host can falsify measurements;
unsigned hashes cannot authenticate a hostile rewrite of all records. Mutable
files must remain quiescent during execution: before/after measurement is not
an adversarial change-and-restore defense. The artifact loader still validates
and parses the same byte snapshot internally.

Independent natural changes, broader dependency review, recorded operator effort,
independent cold-process/per-arm resource measurements and real serving-engine
validation remain necessary. Full retesting remains the default until the strict
acceptance criteria are actually met. The full native v3 run is now complete; see [the actual execution record](results/2026-12-07-t10-v3-native.txt).
Its known hidden-report misses were eliminated, but strict H2 remains unsupported.
The frozen source capsule retains the pre-run version of this document.
Legacy raw APIs and the older selection_campaign workflow do not acquire this
measured-input guarantee automatically.

The reduced unit mechanics campaign uses the beginning of the v3 case generator
with a stubbed runtime identity and a second-case fault target. The full native
holdout is therefore not claimed globally unseen by all validation work. No
numerical limits were tuned on those results. Future blinded work needs separate
mechanics inputs and independently reserved natural changes.
