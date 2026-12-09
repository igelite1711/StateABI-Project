# Versioned reference policies

`reference-case-v1.json` and `reference-policy-v1.json` are the unchanged T07
single-case example with provisional centered 0.0001 / KL 0.0000001 limits.

`reference-calibrated-t08-v1.json` is a separate frozen policy from the T08 study:
centered 0.00001 / KL 0.000000000001, three clean repeats and exact top-1. It binds
all 64 generated holdout cases, not the single example. Regenerate those cases
using stateabi.study.datasets() and supply all matching artifacts to run_suite
for fresh T07 evidence. The one-case CLI cannot silently satisfy this policy.

The calibration applies only to the reference identity recorded in
../docs/results/2026-12-07-t08-calibration.json. Recalibrate after model/runtime/
source/execution changes; a generic policy file does not establish calibration
on a different environment. Use Policy.create rather than editing sealed IDs.
See ../docs/FAULT-STUDY.md and ../docs/POLICIES-AND-REPORTS.md for the full scope.

`external-evidence-bundle-v1.example.json` is a synthetic, non-evidence template
for the owner-invited external validation process in
../docs/EXTERNAL-VALIDATION.md. Validate it with
`python scripts/check_external_bundle.py --bundle configs/external-evidence-bundle-v1.example.json`.
