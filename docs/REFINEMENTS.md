# Opt-in research refinements

The subsequent owner-authorized integration is documented in **WORKFLOWS.md**.
It adds GPT-2 transitions/calibration/reproduction, frozen run inputs, a repeated
native selection campaign, a fresh-process cache worker and authenticated local
lifecycle records. The initial implementation/validation limitations below are
historical; current executed results are in IMPLEMENTATION-STATUS.md and
results/2026-12-07-workflows-windows.txt.

These additions implement the owner's six refinement requests without modifying
the existing numerical harness, strict identity gate, policy/evidence formats or
thresholds. They are experimental tools, not production qualification. The native
integration tests and smoke command still require validation in the documented
environment; see `results/2026-12-07-refinements.txt` for actual local results.

Adding Python source changes the existing measured adapter/harness identity.
Historical artifacts and reports are preserved, but a newly measured strict run
requires recapture. This protection is intentional. No automatic resealing,
relabeling of evidence, downloads, uploads, telemetry or GPU dependency is added.
Concurrent T09 work is separate and is not claimed as part of these refinements.

## 1. Separate hard incompatibility from a change needing an experiment

`stateabi.transition_study.run_transition_suite` accepts the complete mandatory
policy workload, artifacts and an explicit `reference-transition.v1` contract:

```python
contract = {
    'version': 'reference-transition.v1',
    'source_fingerprint_id': producer.fingerprint_id,
    'destination_fingerprint_id': candidate.fingerprint_id,
    'policy_id': policy.policy_id,
    'allowed_changes': ['execution_digest'],
}
result = run_transition_suite(model, cases, artifact_paths, policy,
                              contract=contract, dependency_lock=lock)
```

This contract is a local declaration of the exact pair selected for research; it
does not prove that a runtime change is safe. The tiny CPU FP32 reference and
pinned GPT-2 model are supported, with distinct contract versions. Model weights/configuration/token contract/history/positions/
mask/layout remain hard requirements. Reviewable differences are runtime version,
runtime build bytes, adapter bytes, dependency lock, CPU identity and execution
settings. Runtime/adapter names and model semantics cannot be changed. Observed
differences must equal the named allowances exactly; there is no wildcard or
inferred A-to-C transfer from A-to-B and B-to-C.

Every case imports a validated artifact and executes the existing full-vocabulary
continuation engine with repeated clean controls and cache-use instrumentation.
Policy limits and exact decimal numerical limits are checked again. Candidate
identity and harness bytes are measured around the full suite. Results bind the
direction, contract, policy, workload, harness, manifests and case digests.
Missing/malformed inputs raise an error; incomplete numerical results or changed
identity cannot pass. Results say `passed`, `rejected` or `inconclusive`, always
with `qualification_authority=false` and `evidence_inherited=false`. They are not
T07 evidence and cannot enter its normal qualification path.

The existing `check_identity`, `verify_artifact` and T07 `run_suite` continue to
reject or return inconclusive on identity mismatches. The experimental path does
not install overrides or change those functions. A reviewed native smoke compares
one CPU thread to two, measuring the actual execution-setting change; this is not
a real runtime-version upgrade or cross-engine test. Other runtime transitions
still require their own experiment design and observed results.

## 2. Actionable diagnostics

`research_tools.explain(result)` creates a separate view of T06 comparison facts:
reason code, available counters, first failing step, identity/control/import
flags and finite aggregate errors. It supplies a next diagnostic check for each
existing reason code. It never labels a suspected implementation cause as proven.
Raw tokens, arbitrary exception text, logits and tensors are not copied into the
view, and the original result is not changed. Unavailable facts remain absent.

## 3. Local reproducer and bounded reduction

Use a new local directory for every bundle; parent directories must already exist.
The `--synthetic` flag explicitly declares that input IDs are synthetic. Private
prompts are not supported by this interface. The recipe uses seed, explicit
tokens, protocol, a fixed allowlisted fault, frozen limits and repeat count.

```powershell
python -m stateabi.reproduce record --recipe configs/reference-reproducer-v1.json --bundle .check-runs/my-reproducer --lock locks/windows-cp312-amd64.txt --synthetic
python -m stateabi.reproduce replay --bundle .check-runs/my-reproducer --lock locks/windows-cp312-amd64.txt
python -m stateabi.reproduce reduce --bundle .check-runs/my-reproducer --out .check-runs/my-reduced-reproducer --lock locks/windows-cp312-amd64.txt
```

Record performs a fresh measured experiment. Replay refuses changed source,
lock bytes or measured runtime identity and requires the original verdict/reason.
A successful replay exits zero even when it successfully reproduces a rejection;
that is reproduction success, not reuse permission. Failure/invalid input exits 2.
The stored `replay_argv` is documentation only; it is never executed from the file.

Reduction runs a fresh model/prefill and reinjects the same fault for each
candidate, including a fresh original baseline. It greedily deletes tokens while
retaining the same rejected verdict/reason, preserving at least one prefix and
continuation token. It preserves thresholds and protocol, has a 64-evaluation
default budget, and records every attempted recipe hash/outcome. First failure
position may change. This is a smaller reproducer, not a proof of global
minimality or identical underlying cause. The reduced bundle links the original
recipe hash; the original directory is never edited. Interrupted bundles without
a valid completion hash are unreadable. Trusted local parents/storage are still
required; hashes do not authenticate hostile files.

Raw synthetic tokens exist only in the explicitly requested local recipe. Weights,
cache tensors and private source code are not copied. Supported faults currently
match T08 numerical cache transformations; arbitrary file, runtime or production
failures are outside this reproducer's scope.

## 4. Explicit coverage

`research_tools.report_coverage(bundle, producer, candidate, unresolved=[...])`
revalidates a T07 bundle and checks that supplied measured fingerprints match its
direction. It reports revision, precision, exact pair, policy, harness and actual
per-case length/protocol observations, mandatory/observed counts, missing IDs and
unresolved checks. Ordinary reports do not label fault injection, so those rows
say `undeclared`, not an invented fault family. `coverage(...)` also accepts
explicit research rows with declared fault families.

Distinct prefix hashes are reported as clusters; correlated variants are not
counted as independent trials. No risk bound is computed. The listed rows do not
establish every combination of lengths, protocols and faults. Neither view writes
to or changes the original report, and neither issues qualification.

## 5. Independent reference and verifier regressions

`scalar_reference.snapshot(model)` owns the default reference model's weights.
`scalar_reference.full(weights, tokens)` implements a separate full causal forward
calculation using Python binary64 scalar arithmetic and `math.erf`. It does not
call PyTorch attention, Linear, LayerNorm, full, step or Block implementations.
It supports only the default architecture, normalization epsilon and exact GELU.
It is deliberately slow and is a diagnostic reference, not the default harness.

Weights, architecture and host arithmetic remain shared assumptions. Binary64
versus FP32 differences need explicit diagnostic tolerances; this does not change
qualification limits. The independent metric formula provides known-answer
comparisons for centered error, KL and top-1. Native tests cover multiple seeds,
positions, full/cached paths, a shared faulty output implementation, shifted
token alignment, incorrect pass labels and incomplete/import-unproven results.
This is not an independent pretrained or production engine.

## 6. Measure experimental selection against full retesting

`select_shadow(old, new, catalog, mandatory=..., prior_valid=..., shared=...)`
requires an explicit reviewed dependency catalog. Changed shared executables,
schema/policy/harness, missing values, unknown fields or incomplete coverage select
everything. Other changes include affected tests, wildcard dependencies, mandatory
controls and tests lacking valid prior observations. No evidence is inherited.

`measure_shadow(..., run_test, ...)` freezes selection before executing both the
full suite and the selected suite. The callback must independently reconstruct
each test and return its actual verdict; exceptions invalidate the experiment.
It reports full/selected outcomes, missed rejected **and inconclusive** cases,
rerun disagreements, actual standalone wall times and selection overhead. Negative
time savings remain negative. Neither partial pass labels nor zero observed
misses create approval. Full retest is always the authoritative comparator.

This utility deliberately does not establish the T10/DBSQ research claim. A
representative frozen development/holdout campaign, at least five measured repeats
after warmup, fingerprint/setup accounting, peak-memory observations, reviewed
dependency contracts and order/cache-effect controls remain required. The current
one-sample utility records measurement mechanics, not a speedup or uncertainty
estimate. Real data must earn any later selection or inheritance feature.

## Validation and next step

```powershell
python scripts/check.py
python scripts/check_refinements.py --out .check-runs/refinement-native --lock locks/windows-cp312-amd64.txt
```

The first command runs all tests and the unchanged demo. The second performs fresh
native fingerprinting, strict policy/report execution, coverage extraction,
independent scalar comparison and the measured one-to-two-thread transition. It
restores the caller's thread setting and retains local artifacts/results. Neither
native command succeeded in this implementation session because the documented
venv could not start its configured Python executable. Do not treat the prior
387-pass T08 record as validation of these additions or concurrent T09 changes.
