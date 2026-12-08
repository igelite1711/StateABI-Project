# SA-003 — Proof-of-Concept Engineering Blueprint

## Consolidated specification v0.2 — 2026-12-08

Historical specification preserved below. [SA-004](SA-004-engineering-spec-v0.2.md)
is the current consolidated target design; this document retains its original
research/requirement/milestone IDs. [Implementation status](IMPLEMENTATION-STATUS.md)
and dated results determine actual capability. Do not infer support from a
historical proposed interface, dependency or milestone ordering.

**StateABI Verify 0.1 | Revision 0.1 | 2026-12-06 | Implementation plan**

## 1. Architecture and decisions

Use a Python package with a minimal core, isolated adapters, offline artifact storage and a deterministic test harness. PyTorch and NumPy for CPU tensor work, Hugging Face Transformers for one real-model path, safetensors for bounded tensor files, Pydantic for schemas, Typer for CLI, pytest and Hypothesis for tests. Pin compatible dependency versions only after smoke tests. SQLite is deferred: immutable JSON files suffice for the first prototype. No network server, dashboard, Rust, Docker orchestration or GPU requirement. GitHub Actions CPU tests after local stability. Proposed open-source license Apache-2.0 only after IP and dependency review; do not publish a package under an unverified name.

```
CLI / Python API
    |
    +-- fingerprint + manifest + bounded artifact IO
    +-- adapter registry (allowlisted, local)
    |       +-- reference attention implementation
    |       +-- Transformers adapter
    +-- clean/imported continuation harness
    +-- metrics + policy + immutable report
    +-- experimental dependency diff / selector (later)
```

## 2. Repository layout

```
stateabi/
  pyproject.toml
  README.md
  .gitignore
  docs/
    SA-001-research.md
    SA-002-requirements.md
    SA-003-blueprint.md
  src/stateabi/
    __init__.py
    cli.py
    schemas.py
    canonical.py
    fingerprint.py
    artifacts.py
    errors.py
    adapters/
      base.py
      reference.py
      transformers.py
    transforms.py
    harness.py
    metrics.py
    policy.py
    evidence.py
    selection.py
  tests/
    unit/
    integration/
    faults/
    regression/
  fixtures/
    synthetic/
    cases/
  configs/
  benchmarks/
  .github/workflows/ci.yml
```

Keep raw model weights, generated cache files, temporary evidence, secrets and private prompts out of source control. Record dependency lockfile and fixture generator seed. Files are proposed; no repository has been created by this document.

## 3. API boundaries

```python
# Proposed interfaces, not implemented code.
class RuntimeAdapter(Protocol):
    def inspect(self) -> EnvironmentFingerprint: ...
    def prefill(self, case: PrefixCase) -> NativeState: ...
    def export_state(self, native: NativeState) -> StateArtifact: ...
    def import_state(self, artifact: ValidatedArtifact) -> NativeState: ...
    def step(self, native: NativeState, token_id: int) -> StepResult: ...
    def close(self) -> None: ...
```

`StepResult` contains the updated state handle and a full vocabulary logit vector plus actual execution counters; adapter contract specifies cache ownership, clone/copy semantics, expected sequence length and position update. `ValidatedArtifact` is produced only by trusted preflight logic, not directly from arbitrary user input. Native handles are never serialized. The harness owns and closes handles even on failure; do not share mutable cache across reference and candidate branches. A `Transform` maps known layouts with explicit axis semantics, bounded output, registered version and lossless guarantee tested by exact round-trip. Unsupported conversions are rejected.

## 4. Build the reference in two levels

Level A: tiny deterministic decoder-only PyTorch model with learned embeddings, causal attention, fixed positional encoding, 2 layers, 2 heads, hidden size 32, vocabulary 64. Seed weights; record actual tensor digest. Implement two separate attention paths: full sequence causal attention and incremental cached attention, ideally with independent formulas/code paths. This validates harness mechanics and fault injection but is not independent production engines. Unit tests check full-vs-step alignment and state shape. Use deterministic CPU FP32, eval mode, no dropout.

Level B: choose one small licensed open-weight checkpoint using an architecture with explicit K/V support (candidate GPT-2 small; exact checkpoint revision and library compatibility to be verified before coding the adapter). First use Transformers clean and cached paths; use a separate reference implementation of the selected architecture only if weight mapping and positional/mask semantics are demonstrably correct. Do not label two calls into the same implementation as cross-engine validation. Pin the model repository revision, validate license and load with remote code disabled. No model download is required for Level A. Real cross-engine work with vLLM/SGLang/LMCache is a later gate requiring GPU access and observable cache hits, pinned versions and actual comparable logits.

## 5. Core algorithms

### 5.1 Verification run (pseudocode)

```
verify(artifact, candidate, case, policy):
    validate_policy_and_case_bounds()
    destination = candidate.inspect()
    validate_manifest_and_payload_before_import()
    verify_scope_and_hard_compatibility(destination, case)
    for each required case:
        clean_runs = repeat_destination_clean_control(case)
        if controls_invalid_or_unstable: mark_inconclusive(); continue
        imported = candidate.import_state(validated_artifact_for_case)
        confirm_state_length_and_actual_import()
        for token in fixed_continuation:
            reference_logits = clean.step(token)
            candidate_logits = imported.step(token)
            assert_equal_token_history_and_position()
            compare_full_logits_and_record_metrics()
        verify_no_unexpected_prefix_recomputation()
        release_both_states()
    run_separate_first_token_boundary_cases()
    verdict = aggregate_mandatory_evidence()
    commit_report_atomically(verdict)
```

The one-case `verify` CLI receives a matching artifact and case. A suite runner generates separate artifacts for each prefix; it must never reuse one prefix artifact for unrelated cases. Full sequence computation at each step is preferred as Level A reference; destination cache-only continuation may share defects with imported execution and is a secondary comparison. Keep teacher-forced token histories identical. If real runtime access exposes only top-k logprobs, mark full-logit checks unavailable; do not claim equivalent coverage.

### 5.2 Metrics

Use float64 comparison with stable log-softmax. For centered logits a and b, metric = max(abs(a - mean(a) - b + mean(b))). KL uses reference probabilities and the log-probability difference, with tiny negative floating-point artifacts handled only via a documented tolerance. Store raw error, centered error, KL, top-1 equality, first failing token index, and case timing. Aggregate max across required tokens/cases and record denominators. NaN/Inf or incompatible vocabulary dimensions are failures, not missing metrics silently dropped.

Initial synthetic debugging thresholds may use centered max 1e-4 and KL 1e-6 as explicitly provisional values, with exact top-1 required. Calibrate using clean controls for the real model, freeze before holdout, and document observed variability. No empirical thresholds have been established yet.

### 5.3 Experimental dependency selector

```
select_tests(old_snapshot, new_snapshot, catalog, evidence):
    if schema_or_policy_or_harness_changed: return ALL
    if unknown_fields_or_missing_dependency_coverage: return ALL
    changed = diff_canonical_fields(old_snapshot, new_snapshot)
    if any_shared_executable_dependency_changed: return ALL
    selected = mandatory_smoke_controls if changed else empty_set
    for test in catalog:
        if test.has_wildcard_dependency and changed: select(test)
        if test.dependencies intersects changed: select(test)
        if not valid_original_evidence(test): select(test)
    return selected
```

Candidate-specific narrower dependency rules need review and comparison against full retesting. Evidence includes source and target scopes; inheritance is allowed only for unchanged observed dependency values with explicit contract. Report inherited evidence separately and keep the full-suite oracle as a prerequisite for experimental claims. If savings are absent on meaningful changes, ship full retest or abandon selector; never loosen coverage simply to meet a target.

## 6. Implementation backlog and gates

| Task | Deliverable | Depends on | Done when |
|---|---|---|---|
| T01 | Python scaffold, lockfile, test runner, docs | none | clean install and one passing smoke test |
| T02 | Canonical encoding and strict schemas | T01 | golden hashes, duplicate-key/unknown-field tests |
| T03 | Tiny model full and cached paths | T01 | clean teacher-forced alignment, tested first-token boundary |
| T04 | State capture, safetensors IO, preflight limits | T02,T03 | exact round trip, invalid payload rejected |
| T05 | Fingerprints and hard identity rules | T02,T03 | AT-01/02/05 |
| T06 | Harness and metrics | T03–05 | valid state passes; shape-valid fault detected with valid digest |
| T07 | Policies, evidence, immutable reports and exit codes | T06 | AT-07–10 and AT-13 |
| T08 | Fault matrix, property tests and CPU benchmark | T07 | all P0 synthetic gates pass; results saved |
| T09 | Pinned real-model Transformers adapter | T08 | real cache restore and controls measured |
| T10 | Experimental dependency selector | T07 | AT-11/12, full-suite comparison on holdout |
| T11 | Production cross-engine experiment design/execution | T09,T10 | actual import, pinned environments and comparable observations |
| T12 | Customer interviews, prior-art/IP/name review | parallel | documented findings and go/no-go decision |

Suggested order: T01–T03 first; do not build T10 before the numerical harness is credible. T11 may be blocked by GPU access, runtime hooks or full-logit visibility. Record blocked and inconclusive experiments explicitly. No schedule is guaranteed.

## 7. Test and fault matrix

| Fault | Metadata / integrity expectation | Behavioral expectation |
|---|---|---|
| Wrong prefix, position or model identity | reject | not executed |
| Truncated bytes, stale checksum | reject | not executed |
| Valid layout transpose with inverse | pass | pass clean policy |
| Swapped same-shape K/V or layer tensors, new valid digest | may pass | detect meaningful divergence |
| Cache derived from wrong prefix but falsified metadata | may pass trusted-local checks | detect meaningful divergence; no adversarial guarantee |
| Tiny coherent perturbation | may pass | characterize detection boundary; may be within policy |
| NaN in candidate state/output | reject if seen | reject if clean valid |
| Changed unknown dependency | full retest | no inherited approval |
| Interrupted write | no complete report | no qualification |
| Clean baseline unstable | identity may pass | inconclusive |

Holdout cases, thresholds, expected labels and seeds are frozen after calibration; test failures do not get edited away. Verify that a valid import actually avoids prefix computation using instrumentation rather than merely matching output. Compare against metadata-only and full-suite baselines. Report actual timings and machine details, not hypothetical speedups.

## 8. CI and operational safety

CI runs unit tests, schema validation, golden fingerprints, deterministic tiny model, fault injection and CLI integration on CPU. Real model tests are opt-in with local pinned artifacts. Separate benchmark jobs from functional tests; record performance rather than failing on noisy wall-clock thresholds until stable. Do not permit tests to fetch arbitrary model code. Validate symlinks/paths, constrain input sizes, avoid pickle, use fresh process or cleanup for isolation, and never trust externally supplied metadata without an explicit trust model. Maintain an artifact retention policy. CI reports on P0 test status, not on real production certification.

## 9. Tool-independent implementation handoff

Use these three files as reference documentation. Suggested development instruction:

> Implement StateABI Verify 0.1 in the supplied local Python repository; preserve existing tested implementation. Read SA-001, SA-002 and SA-003 before creating code. Treat SA-002 P0 requirements as acceptance criteria and SA-003 tasks as execution order. Start only with T01–T03: repository scaffold, canonical schemas and a deterministic tiny CPU transformer with full and cached attention paths. Add tests demonstrating correct token/position alignment and first-token boundary. Use pinned compatible dependencies, no external model downloads for the first stage, and no production or security claims. Report files created, commands executed, test counts, failures and assumptions. Do not proceed to T04 or introduce a web service, GPU requirement, distributed cache or new protocol until the initial tests pass and are reviewed.

Subsequent instructions should request one dependency-complete milestone at a time, require passing acceptance tests, and reject mock results presented as actual experiments. Keep a decision log for any deviations from these specifications.

## 10. First demonstration and go/no-go

Demonstrate three cases side by side: (1) real valid synthetic KV import compared against clean full-sequence reference, (2) wrong prefix rejected before import, (3) shape-valid but wrong KV with recomputed digest detected by logits if perturbation exceeds frozen policy. Capture JSON reports and actual reuse counters. Once this works, prove it with a real pinned checkpoint and later an independently implemented production runtime. If H1 or H2 fails, revise the thesis rather than claiming a breakthrough.

All architecture choices, candidate models, limits and thresholds are proposals. This specification is a proposed design. See IMPLEMENTATION-STATUS.md and results/ for the actual starter code and test results; no production benchmarks, patent search, name clearance or customer interviews have been completed.
