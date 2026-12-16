# Decision log

## Repository quality and CI repair — 2026-12-09

- Replace the long README chronology with a concise entry point and dedicated
  setup/index/architecture guides. Existing dated evidence remains unchanged.
- Add development-only locked Node tooling and explicit maintained-document
  scope. Keep Python runtime locks, numerical thresholds and qualification gates.
- Use fresh CI virtual environments instead of hosted global packages; keep
  strict dependency-set checking. Upgrade action pins to reviewed v6 commits.
- Version tiny-Llama records as v2 with a content seal. Legacy v1 remains
  readable only with a retained expected file ID. Correct the regression to
  edit canonical bytes, removing the Windows newline false assurance.
- No new model campaign, performance claim, license decision, publication,
  access grant or outreach is implied. Hosted CI remains pending a new run.
- See [repository standards](REPOSITORY-STANDARDS.md) and
  [actual validation](results/2026-12-09-repository-quality.txt).

## Repository presentation — 2026-12-09

- Strengthen the README opening with a concise scope statement, verified evidence
  table, explicit project boundaries and direct links to authoritative documents.
- Use badges only for continuously verifiable repository state or neutral
  environment labels; do not add marketing, commercial, license or certification
  badges before the underlying gates are closed.
- Publish the GitHub About description and topics only with factual, scope-bound
  wording. Describe StateABI as an experimental Python research toolkit for
  inference-state qualification, and preserve the no-production-use boundary.
- Keep current implementation, validation counts and unresolved limitations
  unchanged; presentation updates do not alter runtime, schemas, policies or
  historical evidence.

## External evidence intake — 2026-12-09

- Keep external contributions **owner-invited only**. Do not open public issues
  or pull requests, recruit broadly or imply that contributions are open before
  a license and CLA/DCO process exist.
- Accept four bounded tracks: native hardware/engine run, adapter code,
  de-identified incident report, and consented interview or operator trial.
- Require redacted JSON bundles with version pins, commands, hashes and explicit
  non-claims; keep raw model state, caches, prompts, logs and customer data
  local. Validate structure with `scripts/check_external_bundle.py`.
- Treat every bundle as self-reported. Structural validation is not
  authentication, reproduction, qualification or demand evidence. Owner review
  and an independent rerun are required before any result is cited.
- Do not merge code, publish bundles or grant credit until contribution terms,
  legal/name review and owner approval exist. See
  [EXTERNAL-VALIDATION.md](EXTERNAL-VALIDATION.md).

## T12 public-source desk research — 2026-12-09

- Perform only bounded public-source desk research after the owner authorized an
  online search; do not contact issue authors, conduct simulated interviews or
  count public reports as customer evidence.
- Inspect engine/cache issue reports, observability documentation, KVBM material,
  three 2026 papers and vendor cache pricing. Treat every failure, performance
  and pricing statement as reported and mutable; do not reproduce it.
- Record recurring public reports of silent KV-reuse failures and hit-rate-centric
  monitoring as problem-class evidence. Do not infer demand, buyer role, budget,
  novelty or legal clearance.
- Treat arXiv 2609.38706 (provenance binding plus differential checker) as the
  closest operational prior art; require a specific comparison in any future
  differentiation claim.
- Refine interview probes around high-risk configurations, detection, mitigation
  cost, change control and evidence requirements. Keep T12 at 0/3, all gates
  unchanged and public/commercial release on hold. See
  [T12-DESK-RESEARCH.md](T12-DESK-RESEARCH.md).

## T11a independent tiny Llama — 2026-12-09

- Implement the proposed T11a experiment as a narrow CPU prerequisite, not as
  native T11. Use one pinned Transformers/PyTorch path and a separately written
  NumPy path that share only immutable weight bytes; do not reuse the same
  forward or cache routine twice.
- Freeze the profile, schedule, seeds and allocation before calibration: 32
  development cases, 64 disjoint holdout cases, one-step boundaries, up to 16
  teacher-forced steps and eight separate 16-step greedy diagnostics.
- Calibrate the numeric policy once from complete development clean agreement
  using `centered=max(1e-6,8*dev_max)` and `kl=max(1e-12,100*dev_max)`, then
  apply it unchanged to holdout. Keep top-1 equality required.
- Retain actual A-to-B and B-to-A cache import, the approved `B,H,T,D` to
  `B,T,H,D` transform, wrong-axis rejection, GQA/RoPE/position faults, cache
  ownership, immutable weight readback and a sealed record.
- Record the qualified result as narrow independent CPU evidence. It does not
  validate pretrained Llama, half precision, production engines, the v6 corpus
  or native T11. See [T11a details](T11A-LLAMA.md).

## Windows v8 follow-up — 2026-12-09

- Preserve the separately completed Ubuntu v7 identity-reuse experiment and its negative H2 closeout. Use v8, new seeds and a fresh holdout for this later authorized work.
- Give both arms the same valid short-circuit rule: run every clean control first; after a confirmed numerical failure skip only that candidate suffix. Preserve all required case-level observations; a partial rejected trace cannot become complete positive import evidence.
- Reuse measured identities only inside a batch, then remeasure installed bytes for the original and reviewed thread scope. Abort on drift; charge the scans. No cross-run path/mtime digest cache.
- Cache only bounded immutable deterministic input recipes, return fresh owned case objects, and retain every observation seal, scope and byte witness check. No cached outcomes or hidden baseline cost.
- Retain the v6 allocation formula, five measured pairs and one warmup for this explicitly limited follow-up. This does not satisfy SA-004's prospective larger precision study. Do not repeat until a favorable result appears.
- Full fixture-only laziness and measured human review were not completed. Unknown fields remain unknown and trigger full fallback; software timing alone cannot close H2.

The new case-local early-stop rule saved no candidate suffix steps in this native holdout: the frozen fault target is `holdout.063`, a one-step boundary case. Its reduction in executed steps for longer cases is demonstrated by unit and separate mechanics checks, not by these native speed numbers. The workload was not changed after observing this limitation.

The new Windows CPU comparison measured **27.154% allocated software savings**: 626.227 s full versus 456.181 s selected. This does not meet the unchanged 30% software target. Selection caught all 25 rejection observations, with zero misses, false rejections or unclear observations. Human review remains unmeasured and five deliberate unknown-dependency trials remain unresolved; **H2 is unsupported and full retesting remains the default**. See [the run record](results/2026-12-09-t10-v8-native.txt).

## Consolidated specification v0.2 — 2026-12-08

- Adopt SA-004 as the current target-design baseline while actual implementation
  status/source/results remain authoritative about capability. Preserve SA-001
  through SA-003, FR/AT/H/G/T IDs and historical experiment bytes.
- Keep the implemented artifact names, state type, four-dimensional layout,
  canonical hashes, limits, three-way verdicts and CLI exits. Version future
  changes explicitly; document version 0.2 is not a schema/package bump.
- Preserve measured producer identity, policy/suite/harness provenance,
  immutable readback, development/holdout separation and conservative selection.
- Keep the existing independent scalar oracle. Adopt a separate proposed T11a
  HF/NumPy tiny-Llama transfer experiment, explicit adapter lifecycle, parser
  hardening, bounded allocation planning and upstream-tool comparisons. None is
  implemented by this documentation task; the later 2026-12-09 T11a entry records
  its implementation, and T11a does not satisfy native T11.
- Incorporate the supplied Ubuntu evidence now present locally. Its raw campaign
  is not replayed here. Preserve both platform locks and all Ubuntu code/tests.
  Keep 17.39% Ubuntu and 24.601% Windows as separate allocated-cost results;
  neither establishes 30% or a causal OS effect. Review effort remains unknown.
- Keep full retesting as the default. Any new performance campaign must declare
  direct/allocated/amortized costs and preserve meaningful negative controls.
- Incorporate the owner's proposed v7 diagnosis without claiming execution:
  real lazy preparation, cheaper selective setup, protocol-safe early exit and
  measured review on a fresh holdout. Keep the current primary cost accounting,
  30% target and negative cases. Required observations and a fair full baseline
  cannot be removed to manufacture savings; see SA-004 Section 12.1.
- Keep the three-interview discovery stage; ten teams/two pilots/one benefit is
  a prospective later stage, not completed demand evidence. Legal/name/license
  gates remain open. No publication, outreach or final license choice occurred.
- Documentation validation and unchanged-file checks are appropriate for this
  update; do not claim new runtime test results. See
  [the review record](results/2026-12-08-spec-v0.2-review.txt).

## Ubuntu native target — 2026-12-08

- Treat Ubuntu x86_64 CPython 3.12 as a **second native target**, not as a
  translation of the Windows environment. Windows evidence and fingerprints do
  not approve Ubuntu state; each platform gets its own lock, identity and fresh
  evidence.
- Add only platform branches for measurement that is inherently native:
  `/proc/self/maps` for loaded Torch/NumPy/interpreter/CRT images, `/proc/cpuinfo`
  for CPU identity, `/proc/self/status` `VmHWM` for process-lifetime peak memory,
  and a distinct `linux-cpython-installed-runtime-v2` contract label. The Windows
  code path, digest field structure and numerical rules are unchanged.
- Keep unsupported platforms and missing/mismatched locks fail-closed with
  `E_DEP_UNKNOWN`; do not fall back to another platform's lock or silently skip
  a check.
- Generate `locks/linux-cp312-x86_64.txt` and
  `locks/linux-cp312-x86_64-gpt2.txt` from native pip resolution reports through
  the existing converter. Locks remain candidates until a hash-checked install
  from a local wheelhouse, `pip check`, the complete suite and the demo pass.
- Do not compare Windows and Ubuntu fingerprints or claim a causal performance
  difference between them. Campaign savings are computed against each host's own
  full-retesting arm; hardware, VM topology and background load differ.
- This session does not provide OS-level network isolation, hosted CI execution,
  Linux GPT-2 threshold calibration or production qualification. Raw campaign
  data stays local; only summaries and evidence records enter the repository.
- Tests that assumed the Windows lock header now substitute the running
  interpreter version instead. No test assertion, tolerance, threshold or
  fail-closed condition was relaxed.
- Accepted reference lock `locks/linux-cp312-x86_64.txt` (23 wheels,
  sha256:5879f8ba...) and GPT-2 lock `locks/linux-cp312-x86_64-gpt2.txt` (35
  wheels, sha256:aa6ac02d...). Both were installed offline from local
  wheelhouses into fresh venvs; `pip check` passed.
- Ubuntu regression: 690 passed, 15 skipped (GPT-2 opt-ins), 42 subtests in
  93.20s; demo all four outcomes. Native harness and immutable-report checks
  passed with `native_linux` scope; the separate pinned GPT-2 suite passed 15
  tests in 133.86s.
- Fresh Ubuntu v6 campaign: controls met, 25/25 rejections caught, 0 misses and
  0 unclear observations. Allocated setup-inclusive walls were 407.953s full and 337.011s
  selected, a 17.39% reduction, faster in every paired sample but below the 30%
  target and the Windows 24.601%. Per-arm peaks were 267.40/271.40 MiB, so no
  memory saving. No review records were supplied; strict H2 unsupported and full
  retesting retained.
- The Windows/Ubuntu savings difference is descriptive only: hosts and measured
  setup charges differ. No OS speedup, cross-platform state reuse or fingerprint
  equality is claimed. Hosted CI, OS-level network isolation, macOS, GPT-2
  calibration and Linux threshold calibration remain unvalidated.

## T10–T12 review — 2026-12-08

- Separate T10 implementation/evaluation delivery from H2 success. AT-11/12
  evidence closes the scoped delivery task; H2=false and full-retest default
  remain. The unchanged core does not warrant repeating the 72-pair campaign
  merely to add documentation; semantic readback verifies the retained result.
  The copy guard detected newer v6 source and evidence; preserve all of it,
  integrate these additions into that version, and rerun the combined suite.
- Honor the owner's Windows-only scope. Prepare a pinned native target and
  rigorous execution design, and record blocked prerequisites. Do not install
  Linux, start services, download Qwen or impersonate an engine with a CPU test.
- Treat full-prefix versus chunked partial import, unsupported target geometry,
  native dtype calibration and independently observed cache use as real work.
  Keep the current strict external intake and qualification boundary unchanged.
- Use synthetic tests to exercise supplied-evidence rejection paths. They prove
  those paths only; file counters and process labels are not engine attestation.
- Record zero customer interviews and prepare a concrete three-interview plan.
  Additional discovery criteria are prospective decisions, not observed demand.
  No outreach or operator trial has taken place.
- Record public-source overlaps and patent/name leads without claiming novelty,
  infringement or clearance. Continue private research; hold public/commercial
  readiness pending engineering, customer, legal and owner decisions. No final
  project license has been selected.
- Defer the broader GPT-2 selection campaign as requested. Preserve independent
  multitarget files and all previous campaign evidence. Current results are in
  results/2026-12-08-t10-t12-review.txt; T11-CROSS-ENGINE.md and T12-REVIEW.md
  specify what remains rather than marking unfinished gates complete.

## T10 v6 cold-process measurement decision - 2026-12-08

- Continue T10 as a **new frozen v6 design** rather than relabeling v5 evidence.
  Keep the v5 detection protocol, scenarios and holdout interventions unchanged.
  Run each holdout arm in one fresh worker interpreter per campaign sample;
  development trials remain owner-process controls. This changes cost and memory
  measurement only, not the numerical comparison rules or thresholds.
- Freeze v6 seeds 6113207/8113207 and mechanics seeds 6413207/8413207; use length
  schedule 2/8/16/32/64/128/256/2/8/32/128/64 because earlier versions exhaust
  the 64-token vocabulary at one-token prefixes. Exclude prior native and
  mechanics prefixes. Preserve historical v2-v5 readback.
- Charge each sample: parent common startup/fixtures/scenario preparation + warmup
  arm process + measured arm process + selected-only baseline preparation +
  recorded operator review. Warmups are charged per campaign sample, never
  amortized. The selected-only baseline charge preserves v5's conservative rule.
- Measure per-arm process-lifetime peak working set in isolated child processes.
  Report peaks as isolated arm measurements, not as a memory saving unless the
  selected values are actually lower.
- Operator review records are declarations, not program-measured time. Persist
  only a notes digest. Omission means unknown, not zero. Do not invent durations.
- Actual native v6 run: controls met, 25/25 rejections caught, 0 misses and 0
  unclear observations. Setup-inclusive software walls were 1230.100s full and
  927.472s selected, a 24.601% reduction, below the unchanged 30% target though
  faster in every paired sample. Unknown-field coverage still leaves 5 unresolved
  trials; no review records were supplied. Strict H2 unsupported; retain full
  retesting.
- Cold process peaks were effectively equal (median 487.64 MiB full, 488.71 MiB
  selected; selected max 490.55 MiB). Separate processes isolated the samples but
  did not demonstrate lower memory.
- Full regression `scripts/check.py`: 661 passed, 16 skipped, 42 subtests in
  200.64s, demo outcomes met. Native readback exit 0 and exact result equality
  over 272 registered files. Review records, natural changes, real-model
  selection, serving engines and production qualification remain open.
- See [the v6 execution record](results/2026-12-08-t10-v6-native.txt). No v5,
  v4, v3 or v2 result, threshold, lock or historical record changed.

## T10 v7 identity-reuse experiment - 2026-12-08

- The owner approved trying the proposed v7 levers; v7 was frozen before
  execution as an **implementation optimization** of the same v6 protocol,
  scenarios, thresholds and cold-process accounting, not a new detection rule or
  workload. It reuses the producer fingerprint inside a process and the reviewed
  threads-1-to-2 candidate across the two thread scenarios.
- v7 has its own frozen seeds (native 9113207/10113207; mechanics
  9413207/10413207), case pools, design ID and reservation. It is not comparable
  sample-for-sample to v6 and is not a relabel of v6 evidence.
- v7 is additive: `selection_cold_v7.py` with its own job/worker/process versions.
  The v6 module, v6 records and v6 readback are untouched; the CLI default
  remains v5. Old readback was re-checked after the addition.
- Three Ubuntu executions of the frozen design, all with controls met and 25/25
  rejections caught (0 misses, 0 unclear): **-6.96%, 20.71% and 8.13%** allocated
  reduction, median 8.13%. All are below the unchanged 30% target. The repeat
  runs assess variance on a loaded shared host; they do not supersede the first
  run and none may be cherry-picked. Strict H2 remains unsupported and full
  retesting remains the default.
- Measured identity reuse did remove real work: holdout parent scenario
  preparation fell from about 29.2s in v6 to about 4.3s, and selected-only
  baseline preparation from about 3.4s to 1.3-2.5s. Common preparation is charged
  to every sample of both arms, so removing it keeps the absolute gap but shrinks
  the denominator and can raise the percentage; the noisy runs could not show
  that reliably. The first (warmup) worker process and executed branches remain
  the dominant terms.
- Do not lower the target, drop negative cases, move work outside the timers, or
  re-run until a passing sample appears. Review records remain absent, so review
  effort is unknown, not zero. See [the v7 execution
  record](results/2026-12-08-t10-v7-linux.txt).
- Owner decision 2026-12-08: close T10 with the negative H2 result and do not
  spend further runs on this workload. The 30% target and full-retesting default
  are unchanged.

## T11 external-engine gap and T12 validation plan - 2026-12-08

- Keep the full-prefix external intake rule unchanged for now. The reviewed
  LMCache cross-engine example reuses only part of the prompt cache and does not
  supply `imported_prefix_tokens == len(prefix)`, `prefill_tokens == 0` and the
  complete full-vocabulary evidence required by
  `src/stateabi/external_serving.py:31-35`. Do not relax the rule until an
  adapter normalizes a partial hit into a full-prefix, no-recompute observation
  or the contract is explicitly extended with auditable partial-reuse counters
  and tests.
- Record T11 as blocked on this PC, not failed or passed. No Linux inference
  host, WSL/Docker/NVIDIA stack, audited import hook or pinned engine is
  available. Evidence requirements are in `docs/T11-EXTERNAL-ENGINE-GAP.md`.
- Record T12 as planned, not run: three prospective design-partner interviews
  and an independent operator trial on the operator's pinned host. No outreach,
  interview, trial, upload, publication, IP search or name clearance occurred.
  The plan and acceptance criteria are in `docs/T12-VALIDATION-PLAN.md`.
- Post-assessment regression: a fresh captured `scripts/check.py` run exited 0
  with 639 passed, 16 skipped, 42 subtests in 675.64s; the demo passed. The T10
  v5 assessment retry2 record remains unchanged at 637 passed, 16 skipped, 42
  subtests in 223.49s. The earlier `.check-runs/run-s63a4sxg` finalized its
  pytest cache without a retained stdout and is superseded by the captured run.
  See `docs/results/2026-12-08-post-assessment-regression.txt`.
- No T10 result, threshold, policy or historical outcome changed. The 16 skips
  remain the directory-symlink and local GPT-2 opt-in cases.

## T10 v5 runtime-transition checks and performance — 2026-12-07

V5 performs fresh directional numerical checks for the exact reference CPU
change from one to two threads. The full campaign caught
25 of 25 rejection observations with
0 misses and 0 inconclusive observations.
Unknown-field coverage remains unresolved in five deliberate negative-control
trials. Setup-inclusive software savings were 12.987% against full retesting;
the target remains 30%, and manual review costs remain unknown. Strict H2 is
unsupported; full retesting remains the default.

- Integrate existing directional transition preflight with the shared batch probe.
  Support reference CPU FP32 intra-op threads 1 to 2 only, binding both measured
  identities, profiles and exact policy. No other fingerprint field may change.
  Strict T05/T06/T07 checks remain; unsupported or reverse pairs cannot use this rule.
- Force every runtime-transition test fresh via a shared state-contract dependency.
  Check complete counters, controls and metrics for positive results and during
  readback. Preserve actual artifact checks and fresh before/after identity scans.
- Add a corrupted-cache runtime-transition control, rather than removing the
  old uncertainty scenario. Include all eight holdout changes in the cost and
  acceptance calculation. Earlier v2/v3/v4 designs remain readable unchanged.
- Use bounded reusable read buffers; hash actual bytes each scan. Remove only
  the redundant initial scenario fingerprint, retaining both timed-arm scans.
  Component comparisons preserved runtime identity and record IDs. Metadata
  timings, including negative reductions, remain in the result record.
- Freeze v5 seeds 5113207/7113207 and separate mechanics seeds 5413207/7413207.
  Exclude old native and v4 mechanics prefixes. Because the finite vocabulary
  lacks enough unused one-token inputs for the old frequency, predeclare the
  12-position length schedule in SELECTION-RUNTIME.md; retain one-token coverage.
  Do not infer a causal whole-campaign v4/v5 speedup across differing designs.
- Full regression: 637 passed, 16 skipped, 42 subtests. Native execution and
  semantic readback, all three historical readers, demo, dependencies, GPT-2
  fingerprint collection and capsule validation passed. No competing tests ran
  during timing. No thresholds, locks, review costs or negative outcomes were altered.
- Broader runtime upgrades, unknown semantic dependencies, operator effort,
  independent natural changes, cold-process/per-arm measurements, real-model
  selection and serving-engine integration remain open. These local records
  provide no hostile-host attestation or production permission.
- Preserve both incomplete attempts (33 and 26 pairs) and exclude them entirely
  from the final result. The second stopped after detecting a concurrent study.
  After the owner paused other work, rerun all 72 pairs from the same frozen
  source and inputs. Preserve the separately added multitarget script and test;
  its two tests passed separately and its study is outside this campaign.

Five paired native component checks measured producer fingerprinting medians
of 9.049s in v4 and 3.756s in v5 (58.498% reduction),
with identical runtime-build identities. This is a component measurement;
whole-campaign savings are measured against v5's own full-retesting arm.

See [the full execution record](results/2026-12-07-t10-v5-native.txt).

## T10 v4 dependency coverage and performance — 2026-12-07

The v4 campaign caught 20 of 20 full-rejection observations,
with 0 misses. The five hidden-report conflicts were reconciled against the
reviewed reference contract and fully retested. Only the five deliberately
unregistered-field trials retain unknown coverage; v3 had ten unknown trials.
Thread-change outcomes remain inconclusive. Strict H2 remains unsupported, so
full retesting remains the default. Setup-inclusive software reduction was
8.860% against the unchanged 30% target; manual review costs remain unknown.

- Add an executable closed reference-consumer contract: exact definitions,
  membership, own-input mappings, shared fields and smoke rules. Bind execution
  to the same owned case descriptor; incomplete baselines cannot be reused.
- Reconcile known advisory-report conflicts only against retained actual
  measurement with a valid contract, and force all tests fresh via the shared
  coverage dependency. Do not automatically promote conflicted candidates to
  reusable baselines. Unregistered fields remain unknown and fail acceptance.
- Parse installed wheel RECORD membership directly; require declared code and
  hash actual bytes. Bind membership text; reject escaping executable paths.
  Version runtime identity to windows-cpython-installed-runtime-v2. Preserve
  historical records; older identity-bound artifacts need appropriate recapture.
- Hash bytes freshly every inspection. Reuse duplicate paths only inside one
  scan, checking file metadata for drift. This is not hostile ABA protection.
  Validate shared record scope once per operation and preserve all record IDs.
- Freeze selection-reference-study.v4 with seeds 2113207/4113207, excluding
  prior native v2/v3 prefixes. Separate mechanics seeds 2413207/4413207 also
  exclude default native v4. Cap v4 at 64 cases per split for short-prefix
  uniqueness. Keep all controls, limits, setup charges and the 30% criterion.
- Full regression: 613 passed, 16 skipped, 42 subtests. Full native execution,
  v4/v3/v2 semantic readback, demo, dependency consistency and capsule check
  passed. No concurrent test suites ran during timed work. All measured inputs
  and negative results remain recorded; review costs were not invented.
- Five paired native component checks found median reductions of 92.15% for planning, 92.48% for 65-observation creation, 3.87% for producer fingerprinting. Planning/observation IDs were unchanged. These are component results, not a production speedup claim.
- Coverage claims are limited to the reviewed trusted-local reference consumer.
  Independent dependency review/natural changes, recorded operator effort,
  cold-process/per-arm measurements, real-model selection and serving engines
  remain open. Do not claim open-world completeness or production qualification.

See [the actual result](results/2026-12-07-t10-v4-native.txt). Original v2/v3 evidence is preserved.

## T10 v3 change-detection fix and native evaluation — 2026-12-07

The guarded v3 campaign caught 20 of 20 full-rejection observations,
with 0 misses. The five hidden-change repetitions that v2 missed now
trigger full retesting. Strict H2 remains unsupported: unclear results, unknown
coverage and unrecorded review costs still prevent acceptance. Full retesting
remains the default. Setup-inclusive software reduction was 5.588%
against the 30% target; this is not a total-cost or production claim.

- Separate runner-owned byte measurements from advisory reports. Disagreements
  force fresh full retesting and retain unknown coverage; unavailable bytes abort.
  Keep before/after remeasurement and original observation provenance.
- Version the revised protocol as selection-reference-study.v3; new seeds
  1313207/3313207 exclude all 96 default v2 prefixes and remain disjoint between
  new splits. Keep all seven holdout mechanisms, negative/unclear outcomes,
  thresholds, model seed, setup charges and 30% cost criterion.
- Charge guard planning/persistence and initial observer/context creation to
  selection. Both arms retain actual scope/input inspection. Preserve unknown
  manual costs, correlated same-process samples and process-lifetime memory limits.
- Retain v2 readback/history. Require explicit --allow-unmeasured-research for
  snapshot-only CLI plans. Raw APIs and the older selection_campaign workflow
  remain research helpers, without the new native runner measurement guarantee.
- Full regression passed (588 tests, 16 skips, 42 subtests). V3 default native
  execution and semantic readback, historical v2 readback, demo, dependency check
  and frozen capsule validation passed. No concurrent tests ran during timing.
- Do not infer completeness beyond the closed trusted-local contract. Independent
  dependency review/natural changes, measured review effort, independent cold
  runs/per-arm memory, real-model selection and serving-engine validation remain.

See [the actual result](results/2026-12-07-t10-v3-native.txt) for measured costs and exact evidence.
The v2 miss remains in history; it was not relabelled or removed from a denominator.

## T10 v2 native decision — 2026-12-07

The owner authorized the complete native comparison. Executed the unchanged
default protocol from capsule
`sha256:c28a5a971909ab01e6e117d7702761989509d58114bc1f4e9da7766bff2be56a`
using the existing Windows reference environment. Native access succeeded; the
older implementation-session startup restriction is historical.

- Retain full retesting: H2 was not supported. Preserve 5 missed rejection
  observations, 320 unclear observations and the unresolved dependency trials.
  Expected negative-control behavior does not override the acceptance gate.
- Preserve the measured signed software reduction (10.971%) and all paired
  samples. No manual review time was available; it remains unknown, not zero.
  Interpreter startup/imports precede the protocol clock. Setup is allocated once
  to every seven-change sample; these are not independent cold starts.
- Keep source, thresholds, locks, T07 rules and campaign records unchanged.
  Semantic readback and full native regression passed. The complete default run
  supersedes the need for a separate reduced mechanics run in this session.
- Preserve the standby-interrupted attempt and completed mixed-power run. The
  primary comparison repeats the entire unchanged protocol on external power;
  that decision preceded inspection of the mixed run's aggregate costs. All 82
  power samples reported external power, with no standby entries during the
  primary run. The earlier attempts are not pooled into its statistics.
- A revised observer/selector needs fresh holdout inputs and a new frozen study.
  Independent natural changes, multiple fault targets, measured review effort,
  separate-process timing/memory and real-engine integration remain necessary.

Exact results and limitations: [native execution record](results/2026-12-07-t10-v2-native.txt).

## T10 v2: strict full-retest comparison, 2026-12-07

The owner explicitly requires frozen unseen changes/failures, comparison against
full retesting, costs after setup, and failure for every missed or unclear result.
This tightens the previous relative-agreement interpretation of SA-001 H2/AT-12.
V1 prefix-only holdout, excluded setup and acceptance of matched inconclusive
outcomes do not meet that request; v1 campaigns cannot be relabeled v2.

- Reserve different intervention operators plus distinct inputs before development.
  Freeze source, fixed limits, review-time declarations, reservation and development
  summary before holdout. Known T08 primitives are not independently unseen faults;
  independently blinded natural changes require an operator's separate study.
- Reuse T08 artifact probes and the existing numerical comparison engine. Preserve
  all numerical limits, T07 fresh-only admission, T09 adapters and dependency locks.
  Original snapshot/catalog/observation/plan formats remain `selection.v1`; the
  changed evaluation explicitly declares `full-retest-comparison.v2`.
- Count only rejected/rejected as catching a full rejection. Missing/inconclusive
  outcomes, disagreements and unknown coverage fail. Full fallback agreement is
  diagnostic only. Expected control labels do not override scientific failure.
  Include the deliberately hidden dependency in the final holdout decision; this
  broad adversarial protocol is expected to refute an unconditional benefit claim.
- Measure common model/fixture/scenario preparation, selected-only original baseline
  and provenance setup, each arm's warmups, inspections and persisted outputs.
  Charge setup once per paired seven-change campaign sample; repetitions are not
  additional deployment changes for amortization. Unknown manual review costs
  block a positive claim. Operator-supplied times are not machine attestations.
- Retain signed costs and all failures. H2 needs actual full-suite rejections,
  no misses/unclear scope, at least 30% aggregate setup-inclusive wall reduction,
  and positive savings in every repetition. Run CLI returns 1 for a completed
  negative experiment. Readback success only validates the record, never H2.
- Setup is measured once, arms share a process, and memory is process-lifetime
  peak. These are not independent cold-process trials or risk bounds. Preinstalled
  dependencies, general engineering and ground-truth research overhead are outside
  the software-run model. No total ownership-cost or production claim is supported.
- Native interpreter startup is blocked in this session. Do not substitute fake
  model outcomes or callback timings for detection/performance evidence. Added
  pure-record tests are explicitly fixtures. Preserve concurrent workflow work and
  its separately frozen results; global inventory reconciliation requires review
  of the whole stable tree. T11 is not advanced by this revision.

Exact attempts and remaining acceptance: `results/2026-12-07-t10-v2.txt` and
`SELECTION.md`.

## Owner-authorized workflow validation — 2026-12-07

**Final live-folder check:** 566 passed, 16 skipped, 39 subtests passed in 200.40s;
demo passed, exit 0 (`.check-runs/run-nj7n4q6j`). This includes the later concurrent
selection/protocol changes. The native qualification below belongs to its frozen
revision; the regression pass does not transfer that qualification to changed code.

Implemented frozen/offline input capsules, pinned GPT-2 calibration and directional
transition studies, report explanations and real-model replay/reduction, measured
full-versus-selected campaigns, a local disk-cache worker, and authenticated local
evidence lifecycle records. See WORKFLOWS.md for commands and boundaries.

- Final frozen combined source: **549 passed, 16 skipped, 39 subtests passed in
  171.51s**. The skips are one Windows symlink limitation and 15 optional GPT-2
  tests; the latter all ran in the real environment.
- Real-model/contract suite: **35 passed in 171.43s** in an environment rebuilt
  entirely from the frozen local wheelhouse. Demo and native reference refinement
  checks passed; the latter include the independent scalar oracle.
- Complete offline reconstruction passed, including pip consistency and unchanged
  capsule checks. No new package versions, downloads or global OS changes.
- GPT-2: six development cases, eight distinct holdout prefixes and 48 fault-family
  observations. Frozen limits: centered **0.001**, KL
  **0.00000001**, three clean repeats. **24/24 declared corruptions rejected;
  0 false approvals and 0 false rejects** among declared controls. Tiny shifts are
  characterization cases, not counted as required rejections.
- All **eight** mandatory holdout cases then passed fresh T07 qualification.
  The separately declared threads 1→2 transition passed its complete suite;
  the ordinary strict gate still returned E_DEP_UNKNOWN for that changed pair.
- A coherent GPT-2 fault reproduced, replayed and underwent four bounded reduction
  evaluations. A fresh worker restored real cache state with **zero prefill calls**;
  full-vocabulary logits matched three independent clean runs under the frozen
  limits. Wrong-namespace lookup failed before model execution.
- Local HMAC lifecycle registration and verifier-withdrawal drill passed while
  immutable report bytes remained unchanged. This is operator authentication,
  not public-key producer attestation.
- Final registry hardening rejects oversized/non-string reasons and non-string
  expiry values and capacity overflow before appending; seven regressions verify
  the head remains readable.
- A three-scenario CPU selection campaign ran one warmup plus five measured repeats
  per scenario, alternating arm order. Its deliberate incorrect-catalog control
  exposed the omitted fault. It does not establish a general speedup or T10 H2.

Frozen capsule: `sha256:863b7382ed4061c1d71e4e56ad796ae5d7b487b22ec6b6e2eef99c2a7acab6d1`. Source differences from the live folder at
documentation time: **src/stateabi/selection.py, src/stateabi/selection_protocol.py, src/stateabi/selection_reference.py, src/stateabi/selection_study.py**. Tests use
that fixed snapshot for native acceptance; the later live regression check is recorded
above. Earlier mutable-folder attempts were retained as inconclusive,
without weakening identity checks. Results and exact commands are recorded in
results/2026-12-07-workflows-windows.txt.

Remaining: actual vLLM/LMCache KV import integration and independent operator trial
on a suitable host, natural workloads, real library upgrades, other native platforms,
independent per-arm memory distributions, managed/public-key trust and production
qualification. The external serving module is a strict intake contract only.
The concurrent T10 original-provenance 32/64 campaign is separate: combined unit
tests are covered here, but its default native campaign/H2 acceptance is not claimed.

## Earlier implementation records (historical)

## 2026-12-07 — T10 selector and research inheritance

- Owner authorized T10 after confirming T09. Added selection.py, selection_study.py
  and selection_reference.py on top of the existing select_shadow/probe/harness.
  Existing strict gates, T07 fresh-only aggregation, numerical limits, T09 adapter,
  locks and five metadata schemas were not modified. Source identity changes
  require fresh captures; old artifacts/reports are not automatically resealed.
- Reconciled proposed inheritance with current fresh-only qualification by keeping
  T10 records in a separate selection.v1 research contract. Strict canonical
  validators plus a separate JSON Schema bind snapshots, reviewed catalogs,
  original observations and plans. No inherited record is relabeled fresh or fed
  into normal T07 approval. Original run/timestamp/result identities are preserved.
- Shared executable and scope dependencies cannot be narrowed by a caller's
  catalog. Unknown/missing dependencies and invalid prior records select all;
  only equal observed dependencies with valid original qualified records support
  research inheritance. Unknown coverage is still unresolved even when a fresh
  full fallback matches the oracle; that agreement is not scope qualification.
- Frozen reference campaign: 32 development/64 holdout prefixes, seven change
  families, retained warmup plus five repetitions, alternating branch order,
  measured identity/input hashes, signed cost differences and explicit misses.
  Numerical work uses the existing probe/continuation engine. The deliberately
  faulty observer is a negative control, excluded from H2 benefit evidence.
- The proposed diff interface is a separate `python -m stateabi.selection` command
  to preserve the current CLI. Core T07 schemas remain unchanged. JSON Schema
  checks structure; runtime validators check hashes, reviewed scope and provenance.
- Cost accounting includes per-branch fingerprint/input inspection, planning for
  selected execution and provenance assembly. Initial setup, full-oracle comparison
  and persistence are separately excluded research overhead. Process memory is a
  lifetime high-water mark, not isolated branch memory. No performance claim is
  made before native measurement. Missing the 30% H2 target or missing any failure
  preserves full retesting; report-only savings cannot establish the hypothesis.
- Baseline check.py and demo attempts exited 1 before Python startup. The native
  campaign attempt also exited 1 at startup. Python 3.13.18 is available only for
  dependency-free validation here. Record actual final commands/results in
  results/2026-12-07-t10-implementation.txt. No interpreter/permission workaround,
  dependency/model download, network service, upload or publication was performed.
- Native acceptance, full regression, actual holdout costs and owner review remain
  required. T10 is not marked complete; T11 is not started. See SELECTION.md.

## 2026-12-07 — Owner-requested optional refinements (native validation pending)

- Added separate research_tools, reproduce, scalar_reference and transition_study
  modules, tests, a synthetic recipe and a native smoke script. Existing source
  modules, policy thresholds and qualification/evidence wire formats were not
  edited by this refinement work. Concurrent T09 changes are separate.
- Kept strict identity equality as the default. An explicitly reviewed exact
  directional pair may run an opt-in full reference transition study using the
  existing hard-binding checks, bounded artifact IO and numerical engine. No
  inherited evidence or T07 qualification is issued by that study. Unknown or
  unreviewed differences cannot pass. Tiny reference only; no GPT-2/GPU extension.
- Added factual diagnostic and coverage views, local synthetic-only reproduction
  and bounded greedy reduction, a separate Python scalar forward/metric oracle,
  and a conservative shadow selector evaluated against a fresh full-suite run.
  Shadow timings include measured selection cost when using measure_shadow;
  no meaningful savings or T10 acceptance claim is established.
- Raw synthetic tokens are opt-in local recipe contents; ordinary diagnostic and
  coverage views exclude raw tokens/logits/tensors. No upload, download, network
  service, publication, dependency change or external model execution was done
  by this assignment. Existing in-memory and artifact harnesses are reused.
- Source additions change measured adapter identity: old artifacts require
  recapture for strict qualification. This is an unavoidable compatibility effect
  of preserving identity checks, not a promise that every existing capture still
  qualifies. Historical reports/artifacts are never resealed automatically.
- Native baseline runner, direct pytest and demo attempts each exited 1 before
  Python startup: the venv's configured Python 3.12 executable was unavailable.
  Python 3.13.18 ran the dependency-free tests; this is not validation of the
  pinned torch environment. Exact commands/results and remaining checks are in
  results/2026-12-07-refinements.txt and REFINEMENTS.md.
- Native integration validation, genuine measured thread-transition smoke,
  end-to-end native replay/reduction and representative frozen DBSQ experiments
  remain outstanding. These additions do not close T09/T10 or production gates.

- Starter uses Python + PyTorch, CPU FP32, synthetic untrained 2-layer transformer. No external checkpoint.
- Minimal CLI uses standard-library argparse; the blueprint proposes Typer, which can be adopted later if justified.
- Restricted canonical JSON is implemented; strict typed schemas are now implemented with Pydantic v2 under schema version 0.1.
- Initial starter was in-memory only. T04 now adds a bounded local disk artifact format (see below), but still no signed evidence, deployment gate or compatibility claim.
- No final license or public publication until IP/name review. Working title StateABI is not cleared.
- Dependencies are range-constrained; a hash-pinned Windows CPython 3.12 AMD64 lock is accepted. Linux and macOS locks remain to be created and checked.

## Audited revision dev1

- Neutral handoff: START-PROMPT.md and AGENTS.md replace editor-specific instructions.
- Added bounded toy-model in-memory capture and verification, actual weight digest and prefix binding, cache digest, strict tensor geometry and finite checks, teacher-forced full-logit comparison and repeated clean controls. These are exploratory T05/T06 capabilities, not complete requirements.
- Added NumPy dependency explicitly; restricted supported Python metadata to 3.11â€“3.13 pending platform testing.
- Canonical JSON uses valid UTF-8 and interoperable safe integers, not RFC 8785.
- Toy thresholds (centered max error 1e-4, KL 1e-7, top-1 agreement) are fixed demo defaults, not calibrated for real models. Clean controls require exact repeatability in the current environment; no global determinism guarantee.
- No disk import of untrusted state, signature, deployment permission, or dependency-selection algorithm added. CapturedState is a frozen container but tensor contents remain mutable; digest checks detect unexpected changes in the trusted single-process setting, not malicious replacement or concurrent mutation.

## 2026-12-07 â€” T01 environment blocker and milestone order

- Read the required guidance, all source and tests before attempting the baseline. No source, tests, thresholds or dependency declarations were changed. This directory has no Git repository; changes cannot be described as a Git diff or commit.
- The documented `.venv` did not exist and neither `python` nor `py` was on PATH. An accessible local Python 3.13.18 interpreter was found. This is within the declared 3.11â€“3.13 range, but differs from both the proposed Python 3.11 target and the historical Linux Python 3.13.5 audit. Creating `.venv` failed at `ensurepip`; the partial environment can execute Python but has no pip or project dependencies.
- A request for public pip package metadata could not connect. The local pip cache contained 33 wheels but no PyTorch or NumPy wheel. A separate existing Python 3.12 environment could not start its base interpreter; it was not modified. Its pure-Python pytest packages were used only for an explicitly recorded diagnostic source-tree run, not as a reproducible installation.
- Full pytest collection exited 2 with two missing-PyTorch errors; the demo exited 1 with missing PyTorch. The dependency-independent canonical tests and invalid-command CLI test passed (12 tests, exit 0). These results do not replace the historical audit or demonstrate T01 completion. Exact process exit codes, output, versions and `PYTHONPATH` are in `results/2026-12-07-t01-environment.json`.
- Preserve dependency order: T01 is blocked pending a usable local environment/wheelhouse or dependency-download access. Do not invent transitive pins, wheel hashes or successful clean installs. Do not begin T02 or T03 implementation until a working baseline and the T01 installation gate can be tested. T04 remains explicitly outside this assignment until owner review.
- Reconcile the proposed blueprint with tested behavior: retain the existing harness and its KL limit of `1e-7`, despite the blueprint's illustrative `1e-6`. Retain argparse for this assignment. The existing in-memory `CapturedState` is not a disk manifest or validated artifact; later schemas must integrate with the harness rather than duplicate it. Current positional embeddings are seeded learned embeddings, fixed during inference; the blueprint's â€œfixed positional encodingâ€ does not justify replacing the validated model during T03.
- Next task: establish a clean CPU environment, rerun the complete untouched baseline, then resolve exact platform/Python-specific dependency sets (including build/test dependencies and artifact hashes). Distinguish resolution from native installation/runtime validation; Windows evidence cannot certify macOS or Linux. Only after T01 passes, implement strict metadata/schema validation and deterministic model tests sequentially. No new production, security, performance or research claim is supported by this diagnostic attempt.
- The original `SHA256SUMS.txt` is an archive inventory, not a current workspace attestation. Documentation additions make it stale for edited files; it was not regenerated to imply a new audited distribution.

## 2026-12-07 â€” resumed T01 offline lock preparation

- The owner requested continuation. Rechecked environment and dependency access;
  PyTorch/NumPy/pip remain absent from the partial `.venv`, and the public pip
  metadata request still failed. No permission boundary was bypassed.
- Progress within T01 while its install gate is blocked: implement a converter
  from trusted native pip v1 resolution reports to deterministic hash-pinned
  requirements. This is preparation, not completion of dependency resolution.
  Added packaging to dev dependencies for standard requirement/version/marker/tag
  semantics instead of implementing these standards locally.
- Validate all project runtime/dev/build roots plus pip and wheel, transitive
  closure with extras/markers, wheel identity/native tags, Python compatibility,
  official public wheel sources, non-yanked status and SHA-256 availability.
  Require the explicit official +cpu torch wheel on Windows/Linux. Refuse local,
  VCS/source distributions, unsupported sources and overwriting existing locks.
- A resolution report is not proof of installed bytes or behavior. Metadata can
  be incomplete or fabricated; actual hash-checked download/install, `pip check`,
  full tests and demo remain required. Strict native-environment matching avoids
  presenting cross-resolution as native validation. Lock headers record environment
  but pip requirements files do not enforce those headers.
- Tests use synthetic report/wheel metadata, including a deliberately fake
  pure-Python torch wheel. They validate converter behavior only. 37 new tests plus
  12 unchanged dependency-independent tests passed (49 total, exit 0).
- No accepted lock is checked in. The native procedures in `DEPENDENCIES.md` have
  not completed here. CI remains the original proposed, unexecuted workflow until
  real locks and native runtime evidence are available. Existing runtime source,
  original tests and thresholds are preserved; T02/T03 and T04 have not begun.

## 2026-12-07 â€” dependency access still blocked after continuation

- Rechecked the partial `.venv`: Python 3.13.18 runs, but pip, torch, numpy and
  pytest module specs are still absent (inspection exit 0). The public pip
  metadata request again failed to connect (shell exit 1).
- An attempt to request elevated permission for that exact public metadata
  download was rejected by the tool's approval policy: `sandbox_approval: false`.
  The command did not run with elevated permission. This was a permission-policy
  rejection, not a dependency-resolution or test failure. No alternative tool
  was used to bypass it.
- Further dependency resolution requires an accessible prepared environment or
  dependency setup by the owner in a normal local terminal. Do not repeatedly
  retry unchanged downloads, fabricate lock results, or bypass the T01 baseline
  gate by beginning T02/T03. The previous 49-test utility/subset result remains
  the latest test result; tests were not rerun without a relevant code change.

## 2026-12-07 â€” T01â€“T03 closure on native Windows

- T01 proceeded with Python 3.12.10 AMD64 after the documented `py -3.11` target
  was unavailable. The accepted lock is Windows/CPython-3.12 specific; it is not
  evidence for Linux or macOS.
- The native resolver used a direct official torch CPU wheel URL. This forced
  non-torch packages through PyPI with SHA-256 metadata; resolving torch through
  the CPU index selected mirror packages without archive hashes. The converter
  now accepts the official `download-r2.pytorch.org` CDN host, with tests.
- Adding `pydantic>=2.12,<3` made the T01 lock stale. The lock was regenerated,
  hash-checked, downloaded into a fresh wheelhouse and validated by a fresh
  `--no-index` install, `pip check`, 131 tests, schema export and the demo. The
  prior lock is superseded, not silently edited.
- The host's old System32 MSVCP140 runtime required a disposable venv-local
  preload for torch. This is host remediation only; `msvc-runtime` is not a
  project dependency and is not in the lock. A host with a current Microsoft
  VC++ 2015â€“2022 redistributable should not need the preload.
- T02 uses Pydantic v2 strict models rather than the standard library: the
  project already needs typed parsing, canonical decimal/timestamp constraints,
  recursive validation and JSON Schema export. Models are frozen and forbid
  unknown fields; schema version is the literal `0.1`.
- Model IDs are recomputed by `create()` and checked by `_check_digest_id`.
  Canonical hashing omits optional `None` fields; canonical decimal text forbids
  exponents, signs and trailing zeros; policy thresholds must be positive while
  metrics may be zero. JSON Schema is draft 2020-12 with
  `urn:stateabi:schema:0.1:<name>` identifiers and deterministic file export.
- T03 retains the seeded learned positional embeddings, the existing model,
  the 1e-4 centered-error limit and the 1e-7 KL limit. It adds tests rather than
  changing the validated numerical implementation. The first-token boundary is
  tested separately: cache state is captured for `P[:-1]`, then `P[-1]` is fed to
  both restored and clean paths.
- The schemas are metadata validation only. They do not create a signed evidence
  store or deployment authorization. At that point T04 had not started; the owner
  later approved it, and the T04 section below records the bounded local artifact
  format.
- Remaining T01 scope gaps are explicit: Linux/macOS locks, hosted CI execution
  and OS-level network isolation. The no-index install proves local package
  acquisition, not a network-disabled runtime process.
- No final license, publication, production qualification, security
  certification or commercial/performance claim was established.

## 2026-12-07 â€” T04 bounded artifact IO

- The owner explicitly approved starting T04 with â€œgoâ€, superseding the earlier
  stop-before-T04 instruction for this session. T01â€“T03 remained closed.
- Chose `safetensors` 0.8.0 for tensor payloads rather than pickle or an ad hoc
  binary layout. The project now declares `safetensors>=0.5,<1`; the accepted
  Windows lock was regenerated with safetensors and revalidated. Lock SHA-256:
  `546BAF54328020A5F85311644808D75D275BC91F0E2DEB21867669EE49BDAC82`;
  native report SHA-256:
  `B1CFF42A36DFF95E6B9756E7CBF7B1923F128171670C481A19FE258E6AB802A2`.
  The prior T02 lock (`16850FFB...1075CD`) and its accepted copy are superseded.
- Artifact layout is an immutable-by-convention directory containing
  `manifest.json` and `state.safetensors`. `manifest.payload_bytes` is the exact
  logical tensor byte count; `manifest.payload_digest` is SHA-256 over the whole
  serialized safetensors file, including its header. Prefix, positions and causal
  mask bindings use canonical digests (`positions = range(length)`, mask
  `{"kind":"causal","prefix_length":length}`).
- The writer validates the manifest/cache bundle before touching disk, stages a
  sibling temporary directory, fsyncs files and directory, uses `os.replace`,
  refuses an existing destination and cleans staging on failure. Destination-
  parent creation is allowed. This prevents a partially written final directory,
  not power-loss durability of the underlying filesystem.
- Import is bounded and strict: 1 MiB manifest, 256 MiB logical payload, 1 MiB
  safetensors overhead allowance; canonical manifest bytes; recomputed IDs;
  exact descriptor geometry/names/count; whole-file digest; no symlinked root or
  non-regular files; `safe_open` instead of unpickling; exact keys, shapes,
  float32 dtype, contiguity and finite values. Tensors are cloned before use.
  Symlinked parent directories and caller path trust are not resolved; fixed child
  names prevent manifest-controlled path traversal.
- `capture_artifact` currently receives an `EnvironmentFingerprint` from the
  caller and embeds its ID. It does not yet derive full environment/config/
  runtime/tokenizer identity; that remains T05. The artifact is not signed and
  does not authenticate the producer.
- Added `artifact-inspect` rather than a dump command. It loads and validates the
  complete artifact, then prints only summary metadata; it never prints raw
  tokens, logits or tensor contents.
- T04 tests: 19 passed, 1 skipped (directory symlink creation unavailable on this
  host). The skip does not relax root-symlink rejection code; it means that one
  platform behavior was not exercised. Full suite in the fresh T04 lock venv:
  152 passed, 1 skipped.
- T04 is local experimental IO, not a signed evidence store, retention system,
  deployment authorization or production security boundary. No production,
  compatibility or security certification claim follows.

## 2026-12-07 — current environment recheck from this session

- The workspace now contains the native Windows T01–T04 implementation and
  saved successful run records. Earlier messages about missing dependencies are
  superseded by this on-disk state; no implementation was recreated or removed.
- Independently checked the accepted lock hash, all 24 local T04 wheel hashes,
  and all 24 installed distribution metadata versions: every check matched.
  The inspection used the accessible Python 3.13.18 standard library only; it
  did not import or execute the CPython 3.12 native dependencies.
- Fresh pytest and demo commands through `.venv-lock-check-t04` both exited 103
  before Python started. Direct inspection of the configured Python312 base
  executable reported Access is denied in this session. This is an interpreter
  access limitation, not missing dependency wheels or a test assertion failure.
- The existing 152 passed/1 skipped and successful demo remain prior-run
  evidence. They were not independently rerun here. Do not reinstall or replace
  the existing environments merely to address this session's access boundary.
  Restore permitted access to the configured base interpreter, then rerun the
  full checks. No further milestone implementation was undertaken.
- Exact recheck facts are recorded in
  `results/2026-12-07-current-environment-recheck.json`; existing source, lock and
  historical result files were preserved.

## 2026-12-07 — review fixes and fresh local regression

- The owner requested fixes to the inspection findings, tests, and documentation.
  This maintenance scope repairs T01/T02/T04 issues; it does not authorize or
  claim completion of T05–T12. START-PROMPT now reflects the current milestone
  state instead of instructing developers to recreate T01–T03 or stop before T04.
- Evidence dependency maps use a defensive `MappingProxyType` around validated
  tuple values and an explicit field serializer. Caller dictionaries/lists and
  serialized dictionaries do not alias the sealed data. The five JSON Schemas
  and a canonical evidence fixture are byte/structure compatible with baseline.
  This is normal Python API immutability, not protection against arbitrary Python
  code bypassing validation or an immutable evidence storage implementation.
- Artifact payloads are read once with a strict limit, checked through the open
  file descriptor, hashed, and passed as the same immutable bytes to
  `safetensors.torch.load`. The file is not reopened after hashing. This trades
  mmap-based loading for extra bounded buffer memory; logical payload remains
  limited to 256 MiB plus 1 MiB serialized overhead, not a peak RSS guarantee.
  Trusted local roots/parents remain required, as does trusted manifest origin.
  Symlinked-parent protection, hostile filesystem races, concurrent-writer and
  power-loss guarantees, signatures and resource isolation remain future work.
- Windows setup and CI use the accepted CPython 3.12 AMD64 lock without changing
  its contents. The prior unpinned Linux CI is replaced by a Windows 3.12.10 job.
  Native Linux/macOS locks and hosted CI results remain outstanding. The existing
  lock is a Windows functional baseline; OS-level offline isolation is a separate
  unfulfilled acceptance condition, not implied by lock acceptance or CI setup.
- Preserve the old archive SHA256 inventory at `docs/results/SHA256SUMS-original.txt`.
  `scripts/checksums.py` owns the current inventory and detects changed, missing
  or newly added source files in its declared directories. The checksum manifest
  excludes itself; the verification script is included. Environments,
  wheelhouses, scratch files and bytecode are excluded. `.gitattributes` disables
  checkout newline conversion to preserve existing exact bytes. `.tmp/` is ignored.
- Baseline: 152 passed/1 skipped and successful demo. A first staged test attempt
  caught an incorrect field-serializer signature; it was fixed before deployment.
  Targeted result: 43 passed/1 skipped. Final original-folder result: 157 passed/
  1 skipped; dependency check, demo and schema export succeeded. Thresholds were
  unchanged. Exact commands/results are in `results/2026-12-07-review-fixes.txt`.
- The normal restricted interpreter launch failed; elevated local access allowed
  the existing Python 3.12.10 environment to run. No reinstall, alternate runtime,
  or DLL change was needed. Tests used a workspace temp directory and disabled
  pytest caching. The directory-symlink test remains unexercised on this host.

## 2026-12-07 — verification runner owns its temporary directories

- The owner supplied a fresh pytest output: 124 passed, 29 setup errors, two
  warnings, 9.05 seconds. The displayed errors all originate in pytest's
  temporary-directory setup with WinError 5 on the per-user temp directory.
  Cache writes also failed. The owner did not provide a process exit code.
- The previous successful runs explicitly set TEMP/TMP; the one-command runner
  did not. Fix that usability gap in `scripts/check.py`: allocate a unique run
  directory under `.check-runs`, set TEMP/TMP/TMPDIR for children, and explicitly
  set pytest basetemp/cache_dir within the new run. Retain scratch for diagnosis;
  no existing temp/cache directories are deleted or have permissions changed.
- Redirected scratch storage is rejected. All tests still run; original failure
  exit codes propagate, and a failing pytest run still prevents the demo.
  Numerical thresholds, runtime code and original tests are unchanged.
- Added four stdlib-only subprocess regression tests using explicitly labeled
  child test doubles. They cover unusable inherited temp/cache paths, failure
  propagation, stopping before the demo and distinct repeated-run directories.
  They validate runner behavior, not the StateABI numerical experiment.
- Actual verification: four regression tests passed on accessible Python
  3.13.18, exit 0. Attempting the full runner through `.venv-lock-check-t04`
  still exited 103 before startup due to base-interpreter access. Full native
  validation of the fix remains pending in the owner's working terminal.

## 2026-12-07 — combined maintenance validation supersedes access-only records

- The copy guard detected concurrent changes to the runner, README, ignore list,
  implementation status and decisions before overwriting any of them. Preserved
  that runner implementation, its four tests and its original result record;
  merged the documentation. Backups of both original and concurrent versions
  remain local in this chat's work directory.
- Ran the actual combined project with the existing CPython 3.12.10 venv and
  elevated local access: `python scripts/check.py`, no manual temp/cache overrides,
  **161 passed, 1 skipped in 16.01s**, successful four-case demo, exit 0. The runner
  allocated `.check-runs/run-v5gg94o1`. This closes the runner-fix validation gap
  recorded immediately above; its failed interpreter attempts remain historical.
- The current source checksum inventory includes the concurrent runner tests and
  result record. Hosted CI, cross-platform validation and later milestones remain
  outstanding. No source or dependency changes followed this combined test run.

## 2026-12-07 — T05 measured producer identity

- Owner explicitly requested T05. Implemented the dependency-complete reference
  adapter scope, without beginning real-model adapters, policy evaluation or a
  generalized qualification CLI. Existing in-memory demo/harness behavior and
  numerical thresholds remain unchanged; T06 will integrate the identity gate.
- `fingerprint_producer` derives every field. Model revision is actual weight
  identity, not a seed assertion. Configuration comes from supported live modules;
  tokenizer identity is the explicit token-ID contract, since no text tokenizer
  exists in this reference model. Source adapter bytes and runtime file bytes are
  measured afresh. Exact native lock headers/pins and the installed distribution
  set (excluding this editable project) must agree. Unknown identity is inconclusive.
- Runtime identity binds Python/base executable, build configuration, installed
  executable package files and selected actual loaded numerical/CPython/MSVC
  images, including sitecustomize and the host's dual CRT preload. An initial
  real probe failed closed because two different vcruntime140.dll files shared a
  basename; corrected the inventory to bind all distinct hashes per basename.
  It now measures the actual environment instead of discarding one image.
- Execution identity includes thread/determinism/backend settings, relevant
  environment flags and observed FP32 subnormal handling. Active CPU autocast,
  unsupported model structures/training/hooks/dtypes and nonfinite weights are
  rejected. Unavailable device/runtime data is never fabricated.
- New captures derive identity before and after prefill, reject stale optional
  caller claims and attach a canonical bounded `producer.json`. Existing schema
  version 0.1 and all five exported schemas remain unchanged. Legacy two-file
  artifacts remain structurally readable but checked import rejects missing
  producer metadata. This is an additive format extension with intentionally
  stronger capture-API semantics; old synthetic fingerprints must be replaced
  by real measurement or omitted, not silently accepted.
- `load_artifact_for_model` verifies producer binding, hard model/tokenizer/config
  equality, prefix/position/mask and reference geometry before loading tensors.
  Other identity changes yield E_DEP_UNKNOWN and require requalification.
  Structural artifact inspection and identity-gate success are not numerical
  qualification or deployment authorization. No signature/authentication is added.
- New acceptance tests use real model/config/lock/device/execution observations
  and a named runtime-digest substitute for repeated corruption cases. Native
  smoke validation and `scripts/check_identity.py` use the actual collector with
  no substitute. This distinction is recorded in the result file and docs.
- Baseline 161 passed/1 skipped; final 209 passed/1 skipped, successful demo,
  pip check and schema export. Native capture/restoration and CLI measurement
  passed. No dependencies were installed or replaced; lock bytes are unchanged.
  Original files remain backed up locally under work/t05-before.
- Runtime file hashing is uncached; measurements can be slow. The supported
  model/process must be trusted and quiescent. Arbitrary Python monkeypatching,
  hostile installers/filesystems, full stdlib/OS/firmware attestation, external
  tokenizers, real-model adapters, cross-platform identity and signed provenance
  remain outside this reference milestone. No production security claim follows.

## 2026-12-07 — T06 identity-gated numerical harness

- Owner requested T06. Integrated `load_artifact_for_model` with a single shared
  comparison engine rather than duplicating the demo. All clean controls now run
  before candidate continuation, so a later invalid control cannot be hidden by
  an earlier candidate failure. The legacy demo keeps its report shape, defaults
  and successful metrics; no threshold or original assertion was relaxed.
- Added per-model full/step execution counters, exact retained-prefix checks,
  cache growth validation and input-cache mutation detection. These instrument
  the trusted reference implementation, not a hostile Python process. Counter
  values are operational state rather than producer identity; counter-method
  source is hashed and instance override is rejected. Cold fallback yields
  E_IMPORT_UNPROVEN rather than qualification even when its logits match.
- Added `verify_artifact`, a separate first-token-boundary protocol, one-based
  first failing candidate step, aggregate metrics/counts and total CPU/wall time.
  Identity is checked before tensor deserialization and measured again after
  execution. Any post-run identity drift/unavailability makes the run inconclusive.
  Each call loads fresh state; no evidence is inherited and no artifact is mutated.
- The artifact API/CLI require explicit finite positive thresholds. Examples keep
  centered error 1e-4 and KL 1e-7, the existing stricter demo value rather than
  changing it to the blueprint's provisional 1e-6. Exact top-1 remains required.
  Calibration, frozen holdout policies and versioned policy evaluation are pending.
- Added a deliberately narrow `artifact-verify` diagnostic CLI with JSON and
  0/2/3/4/5 outcomes. This is not the proposed T07 `verify --policy --out` workflow;
  no mutable diagnostic is represented as immutable Evidence or AggregateReport.
  Argument errors go to stderr; runtime diagnostics omit raw tokens/logits/tensors.
- Typed artifact integrity, layout, nonfinite and bound errors preserve their
  reason codes in the new harness. Other malformed data remains E_SCHEMA;
  filesystem operational causes are E_IO. Existing ValueError compatibility remains.
- Native acceptance detected a shape-valid +3 value-cache fault whose payload
  and manifest hashes were recomputed. It passed identity/import checks but failed
  numerically at continuation step 1. Valid state and a separate boundary artifact
  passed, with actual incremental execution counters. A fresh CLI process also
  passed against the native artifact. This demonstrates the selected T06 fault,
  not a general false-approval bound or research hypothesis proof.
- Baseline 209 passed/1 skipped; final 260 passed/1 skipped in 62.28s, demo passed;
  pip check passed and all five schemas/lock bytes are unchanged. Actual native
  checker took 133.50s without test substitutes. Unit tests explicitly substitute
  runtime bytes to keep repeated faults practical, while measuring other fields.
- Changes were staged, reviewed and copied with original-byte/concurrent-edit
  guards; originals remain in work/t06-before. Source checksums were regenerated
  after documentation review. Existing runner scratch handling was preserved.
- T06 changes adapter source identity, so old captures must be recaptured.
  Remaining: T07 policies/evidence/report commits, T08 calibration/fault matrix/
  timing and memory studies, real models, independent engines, other native
  platforms, hosted CI, OS-enforced offline validation, signatures, resource
  isolation and retention rules. First-token-boundary with an empty cache is
  unsupported. Current `qualified` means only the supplied synthetic experiment.
- Final review corrected failed-call counter reporting before result
  construction; added an assertion that exception paths retain attempted-step
  counts. Full tests and native capture/verification were rerun against the
  final adapter digest. Intermediate records remain in the local work folder.

## 2026-12-07 — T07 versioned policies, evidence and reports

- Owner authorized T07. Retained the existing five schema-0.1 contracts and T06
  engine; added policy.py, evidence.py, qualification.py and reports.py. Example
  case/policy JSON uses content-derived IDs; its values remain provisional.
- Policies require exact mandatory suites and one allowlisted identity.v1
  transform. Case descriptors bind token hashes, lengths, protocol and a versioned
  test definition. Runtime limits are applied before numerical execution. The CLI
  supports the blueprint's single case; run_suite supports up to 256 cases and
  one producer/destination pair, with explicit per-case artifacts.
- Evidence records exact policy/workload/input/directional/harness identities,
  run-start UTC/UUID provenance, timing, metrics and conservative wildcard
  dependencies. Typed envelopes retain measured control counters; their digest
  is sealed in the Evidence dependency map. No raw tokens/logits/tensors are
  written to report bundles. Hashes are not privacy or authentication guarantees.
- Aggregation revalidates content IDs, complete expected scope and controls,
  requires same-run fresh evidence, and recomputes thresholds. Inheritance is
  deliberately refused until T10. Missing or malformed evidence is inconclusive;
  complete valid hard/numerical failures reject. Original observations are never
  relabeled to conceal an aggregation failure.
- Exact float-to-decimal metric conversion plus Decimal policy comparisons avoid
  silently widening a declared threshold. Existing 1e-4 / 1e-7 values and top-1
  rule remain unchanged; calibration and holdout freezing belong to later work.
- Timing.peak_memory_bytes now contains a real tracemalloc peak for each T07
  case, explicitly limited to Python allocations. Native tensor/process memory
  is not claimed. The runner owns tracing and refuses an already active tracer.
- Report output is a create-once directory rather than the proposed single JSON
  pathname: policy, context, observations, aggregate and final completion marker
  are committed together. Readers bound each file, hash/parse the same snapshot,
  validate IDs and reaggregate. Existing destinations/reservations are refused.
  Cooperative locks and hidden staging protect normal/abrupt interruptions; stale
  locks require diagnosis/manual cleanup. Parent paths must be trusted. Directory
  fsync is best-effort. No automatic retention, resume, WORM or signature added.
- New verify CLI returns 0/2/3/4/5; it cannot print success if commit fails. Unknown
  initial identity/scope yields an uncommitted error, not fabricated evidence.
  report validates historical storage and returns inspection success, which is
  not current qualification. Expected-scope checks do not remeasure an environment
  or validate a new artifact; use expected RunContext aggregation or execute anew.
- Baseline 260 passed/1 skipped. First staged run: 318 passed/1 skipped/1 failure;
  the unsealed-evidence fixture was rejected by the envelope constructor before
  reaching aggregation. Changed that test to use a deliberately unvalidated copy
  so the aggregator boundary is exercised; no assertion or threshold was weakened.
  Added eight further limit/storage cases. Final 327 passed/1 skipped in 70.93s,
  demo/pip check passed; five schemas and the dependency lock are unchanged.
  Native report checker passed in 154.65s without identity substitutes.
- Source changes invalidate old artifact adapter fingerprints; recapture is
  required. Original bytes are retained under work/t07-before, with guarded copy
  deployment. Checksums regenerated after documentation review. T08 fault/holdout,
  calibration and benchmarks remain next. Real/independent engines, cross-platform
  identity, hosted CI, OS-enforced offline proof, DBSQ inheritance, authentication
  and production qualification remain outstanding.

## 2026-12-07 — T08 fault matrix, calibration and CPU benchmarks

- Owner authorized T08 only. Added study.py, benchmark.py and run_study.py without
  modifying normal T05/T06/T07 behavior, schemas, dependencies or original example
  policy. Explicit reference scope: seed-42 tiny CPU FP32 model, one thread,
  trusted/quiescent Windows process. New source requires older artifact recapture.
- The frozen design uses 32 development and 64 holdout prefixes from distinct
  RNG seeds, no shared prefixes, lengths 1–256, repeated/random inputs, fixed
  continuation and separate boundary cases. Reduced unit studies use some of
  the same versioned cases; this is exclusion from fitting, not independent
  blinding. No formula, expected label or ceiling was changed after observations.
- Calibration uses only valid development measurements: maximum error times eight,
  predefined floors, rounded upward to a power of ten, capped at old ceilings.
  Bad/incomplete controls abort. Certificate/policy bytes are frozen before holdout
  and checked afterward. Actual selected limits: centered 1e-5, KL 1e-12; top-1
  remains exact. They apply to the recorded reference identity, not real models.
- Seven numeric variants per holdout prefix, fourteen file/metadata faults and
  four explicitly injected candidate identity mismatches form 466 observations.
  Tiny 1e-6 value shifts are characterization, not assumed failing negatives.
  H/T inverse-transform properties are tested after returning to the identity
  layout; no generalized T07 transform allowlist was added.
- Batch artifacts bind an actual fingerprint measured before/after the study.
  This avoids hundreds of redundant binary scans but is deliberately a separate
  research API, not qualification evidence. Normal per-call identity checks are
  unchanged. Full-policy benchmarks use those normal checks and immutable reports.
  Hashes do not authenticate hostile storage or attest undone concurrent changes.
- Benchmarks use sequential isolated workers, one warmup plus five measured
  samples per mode; no concurrent test suite runs. Timings use nanosecond monotonic
  wall/process CPU clocks. Median and nearest-rank p95 preserve all samples.
  Setup/bracketing scans are excluded from operation timings; normal full-policy
  scans/tracing/report IO are included. Mode ratios are not claimed speedups.
- Memory is actual Windows process-lifetime peak resident working set, including
  interpreter/import/setup/warmup/native pages, not incremental per-call memory.
  T07's existing Python-tracemalloc field is unchanged. Cold caches, affinity,
  power/frequency and whole-machine background load are not controlled.
- Baseline 327 passed/1 skipped. Initial staged run: 384 passed/1 skipped/3 failed
  in 70.33s due to a trailing-zero decimal generated by decade rounding. Fixed
  canonical formatting without changing numeric values/formula/limits. Focused
  rerun: 59 passed/1 failed in 24.38s; a substring privacy assertion confused a
  fault category named prefix with raw tokens. Replaced it with exact structural
  checks on case descriptors, preserving the privacy requirement. Final full run:
  387 passed/1 skipped in 82.19s, demo passed. Schema/lock/pip checks passed.
- Native study had zero false approvals among 273 negatives, zero false rejects
  among 128 positives, one intended inconclusive runtime mismatch and 64 passing
  tiny-shift characterizations. Full-logit metrics exposed 66 corruptions missed
  by teacher-forced top-1 equality. Correlated variants do not justify an
  independent-trial risk bound or broad H1/DBSQ proof.
- Native benchmark samples and calibration/result IDs are retained in docs/results;
  the separate frozen 64-case policy is under configs. Raw caches and per-case
  observations remain in ignored .check-runs/t08-native-20261207. Original source
  bytes remain in work/t08-before, protected by guarded deployment. Source
  checksums were regenerated after documentation and result inventory updates.
- T09 pinned real-model work remains next if authorized. Hosted CI, OS-enforced
  offline proof, realistic upgrades, independent engines/platforms, calibrated
  production policies, DBSQ and authentication/isolation remain outstanding.

## 2026-12-07 — T09 pinned real model

- Owner explicitly authorized T09 implementation, tests and documentation, including

  the required local model setup. Downloaded only the pinned GPT-2 data files;

  no remote model code, service, GPU, publishing or later milestone was introduced.

- Selected GPT-2 revision 607a30d783dfa663caf39e06633721c8d4cfcd7e and Transformers

  4.57.3. Reviewed model-card MIT and upstream Modified MIT notices. This does not

  select the project license or authorize redistribution. Exact model file bytes

  and native wheel closure are separately pinned.

- Separate real environment preserves reference exact-installed-set identity.

  Generalize only the two closed vocab/geometry contracts, preserve numerical

  formulas and reference limits, and reuse artifact/identity/report APIs.

- Explicit classes and verified safetensors bytes avoid all remote-code and pickle

  loading. The actual checkpoint stores base-model keys, so the adapter maps

  their transformer prefix explicitly, verifies deterministic buffers and strictly

  loads/ties weights. The first real-test run caught and corrected this mapping.

- Run context has an optional model contract, defaulting to the historical

  reference value. Real evidence binds this contract; historical report labels

  and reaggregation remain supported. Five exported metadata schemas are unchanged.

- GPT-2 smoke policy fixes centered 0.001, KL 0.0000001, exact top-1 and three

  repeats before model execution. These are provisional, not development-fitted

  or transferred from T08; no threshold was changed after numerical observations.

- One staged regression run detected a real source-identity change while files

  were being edited during the run. Subsequent identity tests hold source fixed.

  No identity check was weakened to hide that diagnostic.

- Remaining: GPT-2 calibration/holdout and broad faults, native performance

  distributions, independent engines, other platforms, hosted real CI, OS-level

  isolation/offline enforcement, authentication and T10 DBSQ. No production gate

  or general compatibility conclusion follows from this checkpoint experiment.

### T09 final concurrency and validation record

The other refinement work continued writing source after a requested pause, so
strict source-identity gates correctly retained inconclusive attempts. No check
was relaxed. Once those writes settled, the final original-folder acceptance
completed with genuine identity measurements and immutable reports. A separate
frozen copy committed a qualified three-case report; its duplicate remaining checks were stopped to free memory for the original-folder run. The combined original-folder suite passed
464 tests and 15 subtests, plus 35 real-model/contract tests in the separate
environment; the other work's additions were preserved. This validates those
executed tests, not unexecuted native research experiments or production claims.
Current status/audit updates merge the other work's text instead of replacing it.
Exact attempts and limits are in results/2026-12-07-t09-windows.txt.
