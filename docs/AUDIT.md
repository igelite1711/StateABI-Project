# Audit - current status through 2026-12-09

## Repository quality and CI repair — 2026-12-09

Local validation: **850 passed, 33 skipped, 42 subtests in 228.71 s**;
the demo passed. Documentation checks passed for 14 maintained Markdown
files and 106 local links, with six checker tests. Hosted confirmation is pending.

Inspected GitHub run 48280492230: Windows failed strict dependency-set checks
in the global hosted environment; Ubuntu exposed the tiny-Llama canonical-edit
integrity defect. The Windows test previously rewrote CRLF and therefore tested
canonicalization rather than coherent tampering. The corrected regression uses
exact UTF-8 bytes. New v2 envelopes validate a stored content digest; v1 requires
a retained expected ID. This is local integrity, not authentication.

Repository presentation, contribution guidance and quality automation are
updated without changing native locks, thresholds or historical records.
Hosted administration and publication were not performed. See
[the update record](results/2026-12-09-repository-quality.txt).

## External evidence intake — 2026-12-09

Added an owner-invited external validation program, a synthetic example bundle
and a local redacted-bundle validator with tests. The validator rejects
raw-state keys, apparent command secrets, non-local artifacts, invalid pins and
bundles without a production-qualification non-claim. It cannot authenticate a
contributor or qualify state. No external evidence, outreach, partner access or
gate change exists; T12 remains 0/3 and T11 native remains blocked. An unsent
partner brief and an owner-only review checklist are prepared. See
[EXTERNAL-VALIDATION.md](EXTERNAL-VALIDATION.md).

## T12 public-source desk research — 2026-12-09

Completed a bounded public-source scan of KV-cache reuse operations. Inspected
nine vLLM/LMCache issue reports, cache observability documentation, NVIDIA
Dynamo KVBM material, three 2026 papers and three vendor cache-pricing pages.
Public reports describe silent correctness failures at block boundaries, stale
cache identities, store ordering, cross-request contamination, restarts, hybrid
recurrent state and transfer completion; inspected monitoring is mainly
hit-rate/latency based. Cross-version reuse papers report large TTFT gains with
task-dependent fidelity loss. All statements remain self-reported and were not
reproduced. **Interviews remain 0/3**, no outreach occurred, and no T12 gate
changed. arXiv 2609.38706 is the closest prior art (provenance binding plus a
differential checker in vLLM and SGLang). See
[T12 desk research](T12-DESK-RESEARCH.md) and the refined
[discovery probes](CUSTOMER-DISCOVERY.md).

## T11a independent tiny Llama — 2026-12-09

Implemented and ran the proposed CPU-only T11a experiment. A pinned
Transformers/PyTorch path and a separately written NumPy path share immutable
weight bytes but implement attention, causal masking, RMSNorm, RoPE, GQA, SwiGLU
and cache logic separately. The 32-development / 64-disjoint-holdout schedule was
frozen before calibration. All 96 cases passed clean A/B agreement, actual A-to-B
and B-to-A cache import, the approved layout roundtrip, wrong-axis rejection,
cache ownership and GQA/RoPE/position fault rejection. Eight separate 16-step
greedy diagnostics passed. The development-calibrated policy was applied
unchanged to holdout; holdout maximum centered error was 0.1297 of its limit.

The sealed local record identity is
`sha256:7487ef95e524028b09b61bc50384e9d66f686d763f97a6a07546559d017a875e`;
a second script run reproduced the same identity. The raw record is local at
`.check-runs/t11a-20261209/study.json`. The reference-lock suite passed **823
tests, with 33 skips and 42 subtests, in 165.68 s**, and the demo met all four
expected outcomes. The 12 additional skips relative to v8 are the opt-in
Transformers T11a mechanics tests, which passed separately in the T11a
environment (16 passed); the 99 schedule/calibration tests ran in the reference
lock. This is narrow independent CPU implementation evidence on one host. It
does not establish pretrained Llama, half precision, production-engine,
hostile-host or native T11 behavior. See [T11a](T11A-LLAMA.md) and
[the run record](results/2026-12-09-t11a-llama.txt).

## Windows v8 follow-up — 2026-12-09

The new Windows CPU comparison measured **27.154% allocated software savings**: 626.227 s full versus 456.181 s selected. This does not meet the unchanged 30% software target. Selection caught all 25 rejection observations, with zero misses, false rejections or unclear observations. Human review remains unmeasured and five deliberate unknown-dependency trials remain unresolved; **H2 is unsupported and full retesting remains the default**.

The Windows suite passed **720 tests, with 21 skips and 42 subtests, in 135.54 s**; the demo met all four expected outcomes. The 21 skips cover 15 opt-in GPT-2 tests, five Linux-specific tests and one Windows directory-symlink test. No new GPT-2, Ubuntu, GPU or native serving-engine result is claimed.

The source freeze contains 186 files, inventory SHA-256 `24a3fb9fc53d0943dec25b803e90ea59da0c4c44a407b050d796c55dbe99f766`. The campaign used 32 development and 64 fresh holdout cases, all eight holdout families, one warmup and five measured repetitions per arm, and 12 fresh holdout worker processes. The frozen v6 cost formula and 30% gate are retained; closing identity checks are charged. Independent process readback checked 272 registered evidence files and matched the result.

The preserved Windows v6 campaign also passed semantic readback using the new code; it was not rerun.

Power was sampled every 15 seconds; all samples showed external power and no battery saver. A temporary sleep-prevention request was cleared at completion. No competing Python test job was visible immediately before launch. Whole-host utilization was recorded, but does not isolate unrelated background load. Preparation tests overlapped only the preliminary mechanics run, never the final timed campaign.

No human review, independent operator, Ubuntu v8, OS firewall isolation, GPU experiment or hosted CI execution was supplied by this task. Older v7 module and historical result bytes were preserved. [Evidence and exact commands](results/2026-12-09-t10-v8-native.txt).

## Consolidated specification v0.2 — 2026-12-08

Compared the supplied proposal against the actual local contracts, native result
records and public primary sources. Added a consolidated target specification,
adoption matrix and research ledger; preserved the newer 174-file Ubuntu input
baseline rather than replacing it with the earlier Windows snapshot. The
documentation review does not independently replay the Ubuntu raw campaign or
revalidate its host. No runtime files, tests, locks, thresholds or old results
are changed by this documentation integration.

[The review record](results/2026-12-08-spec-v0.2-review.txt) records actual
documentation/inventory checks. [SA-004](SA-004-engineering-spec-v0.2.md)
explicitly retains the independent scalar oracle, the full-retest default,
separate platform evidence, T11 hardware/hook gaps and zero interviews. Public
research is not comparative performance evidence or legal clearance.

## Ubuntu native target — 2026-12-08

An Ubuntu 26.04 x86_64 CPython 3.12.16 target is locally validated for the
reference CPU scope. New accepted locks are `locks/linux-cp312-x86_64.txt`
(23 wheels, sha256 `5879f8ba...`) and the optional GPT-2 variant
`locks/linux-cp312-x86_64-gpt2.txt` (35 wheels, sha256 `aa6ac02d...`). They were
resolved from native pip reports, hash-checked, installed offline into fresh
venvs and passed `pip check`. The full suite passed 690 tests with 15 GPT-2
opt-in skips and 42 subtests; the demo, native harness, immutable reports and
the separate pinned GPT-2 suite (15 tests) passed. The platform branches use
`/proc/self/maps`, `/proc/cpuinfo`, `VmHWM` and a distinct Linux contract label;
the Windows code path and numerical rules are unchanged.

A fresh Ubuntu v6 campaign met its controls (25/25 rejection observations caught,
0 misses, 0 unclear) and allocated 407.953s full versus 337.011s selected, a
17.39% setup-inclusive software reduction. That is below the unchanged 30%
target and the separate Windows 24.601% result; per-arm peaks were 267.40 MiB
full and 271.40 MiB selected, so no memory saving was observed. Review time was
not measured. H2 remains unsupported and full retesting remains the default.
Windows and Ubuntu are separate targets with distinct fingerprints; neither
approves the other. See
[the Ubuntu lock/native record](results/2026-12-08-ubuntu-lock-and-native.txt)
and [the Ubuntu v6 record](results/2026-12-08-t10-v6-linux.txt). macOS, hosted
CI, OS-level network isolation and Linux threshold calibration remain open.

## T10–T12 review — 2026-12-08

Added a read-only semantic T10 closeout/preflight script, a versioned design-only
T11 target, synthetic external-intake regression coverage, and T10–T12 review
documents. The assessment uses immutable local workflow records and cannot
assert native execution or qualification. Matching package/hardware labels do
not remove the explicit missing implementation gates. No new serving adapter
or target model support is claimed.

The owner chose Windows only at that review and confirmed zero interviews. A
CPU-only Ubuntu native target was validated later the same day (see above); it
does not relieve the T11 GPU or engine-hook blockers. Native T11 and T12
customer/legal gates therefore remain open. Public-source research found
substantial overlap and unresolved name/patent leads; it is not legal clearance.
Existing source, dependency locks, thresholds and immutable T10 evidence are
preserved. [The validation record](results/2026-12-08-t10-t12-review.txt) records
the actual tests, assessment, copy checks and limitations.

## T10 v6 cold-process measurement - 2026-12-08

- The full native v6 comparison completed with controls met: 32 development and
  64 holdout cases plus rendering, 72 paired trials including 12 warmups, and 12
  fresh holdout arm processes. Selection caught 25 of 25 rejection observations
  with 0 misses and 0 inconclusive observations. The deliberately unregistered
  field still leaves 5 unknown dependency trials.
- Setup-inclusive software walls were 1230.100s full and 927.472s selected, a
  24.601% reduction against the unchanged 30% target; every paired sample was
  faster. No review records were supplied, so review effort is unknown and
  excluded. Strict H2 is unsupported and full retesting remains the default.
- Isolated process-lifetime peak medians were 487.64 MiB full and 488.71 MiB
  selected (maxima 488.38/490.55 MiB). Separate processes isolated the samples
  but did not show lower memory for selection. Warmup and measured process walls
  and all setup charges are retained in the result record.
- Native `--read` exited 0, reproduced the retained result exactly and verified
  all 272 registered files. Fresh `scripts/check.py` exited 0 with 661 passed,
  16 skipped, 42 subtests in 200.64s and all four demo outcomes met. The v5 and
  historical v2/v3/v4 readbacks and regressions passed.
- No v5 or earlier result, threshold, lock or negative outcome changed. Review
  records, natural changes, real-model selection, serving engines and production
  qualification remain open. T11 remains blocked; T12 remains planned/not run.
  Exact record: `results/2026-12-08-t10-v6-native.txt`.

## Post-assessment rerun, T11 blocker and T12 plan - 2026-12-08

- Fresh `scripts/check.py` run: exit 0, **639 passed, 16 skipped, 42 subtests
  passed in 675.64s**, and all four demo outcomes met. The T10 v5 assessment
  retry2 records finalized at 06:13:02 and still show 637 passed, 16 skipped,
  42 subtests in 223.49s. No source, schema, lock or threshold was changed.
  Exact record: `results/2026-12-08-post-assessment-regression.txt`.
- T11 remains blocked. The reviewed upstream LMCache cross-engine example reuses
  only part of the prompt cache, which does not satisfy the full-prefix counters
  required by `src/stateabi/external_serving.py:31-35`. No external engine,
  adapter or import hook ran. Gap and evidence checklist:
  `T11-EXTERNAL-ENGINE-GAP.md`.
- T12 is planned, not run. Three prospective design-partner interviews and an
  independent operator trial are defined in `T12-VALIDATION-PLAN.md`. No
  outreach, interview, trial, upload, publication, IP search or name clearance
  occurred. No demand or production conclusion follows.
- The fresh suite had no Windows path-length failure. The 16 skips are the
  existing directory-symlink and local GPT-2 opt-in cases.

## T10 v5 runtime-transition checks and performance — 2026-12-07

The full native v5 comparison completed: 32 development and 64 holdout numerical
cases plus rendering, 72 paired trials including 12 warmups. Experimental controls
met: True. Selection caught 25 of
25 full-rejection observations, with 0 misses
and 0 false rejections.

For the reviewed one-to-two-thread transition, fresh numerical checks qualified
320 full-arm and 320 selected-arm numerical observations.
All 5 measured transition trials ran every test freshly. The added corrupted-cache
transition control caught 5 of 5 rejections.
There were 0 inconclusive observations overall; v4 had 320 from its identity-only
thread-change control. This supports only the exact tested directional reference
transition. Unknown dependency coverage remains in 5 deliberately unregistered-field trials.

Setup-inclusive software wall medians were 167.384s full and
145.763s selected. Aggregate signed reduction was 12.987% against
the unchanged 30% target. Manual preparation/review costs remain unknown.
Strict H2 supported: False; retain full retesting: True.
Regression: 637 passed, 16 skipped, 42 subtests passed in 223.49s.
V5 and historical v2/v3/v4 readbacks, demo, dependency consistency, real GPT-2
fingerprint collection and capsule integrity passed.

Five paired native component checks measured producer fingerprinting medians
of 9.049s in v4 and 3.756s in v5 (58.498% reduction),
with identical runtime-build identities. This is a component measurement;
whole-campaign savings are measured against v5's own full-retesting arm.

See [actual results](results/2026-12-07-t10-v5-native.txt) and [the runtime contract](SELECTION-RUNTIME.md).

Earlier entries retain their historical scope and results.

## T10 v4 dependency coverage and performance — 2026-12-07

The full native v4 Windows comparison completed: 32 development and 64 holdout
numerical cases, plus one render test in each suite; 66 paired trials including
11 warmups. All experimental controls were met. Selection caught
20 of 20 full-rejection observations, with
0 misses and 0 false rejections.

The observer-omission control produced 5 reconciled full retests under the
reviewed reference contract. Unresolved coverage occurred in 5 trials,
all from the deliberately unregistered-field control; v3 had 10 unresolved
trials, including its five observer conflicts. There were still
320 inconclusive observations from the thread-change control.
The strict H2 gate remains unsupported; full retesting remains the default.

Setup-inclusive software campaign wall medians were 349.773s full
and 318.721s selected. Aggregate signed reduction was 8.860%
against the unchanged 30% target. Manual preparation/review costs remain unknown.
Regression: 613 passed, 16 skipped, 42 subtests passed in 189.23s.
V4 semantic readback, historical v2/v3 readback, demo, dependency consistency and
capsule integrity passed. Real GPT-2 fingerprint collection also passed in its
existing local environment. The selection study is the tiny CPU reference scope,
not GPT-2 selection, a serving engine or production qualification.

Five paired native component checks found median reductions of 92.15% for planning, 92.48% for 65-observation creation, 3.87% for producer fingerprinting. Planning/observation IDs were unchanged. These are component results, not a production speedup claim.

See [the actual execution record](results/2026-12-07-t10-v4-native.txt) and [the coverage contract](SELECTION-COVERAGE.md).

Earlier entries below are historical and retain their original scope/results.

## T10 v3 change-detection fix and native evaluation — 2026-12-07

The full native v3 Windows comparison completed: 32 development and 64 holdout
numerical cases, plus one render test in each suite; 66 paired trials including
11 warmups. All experimental controls were met. Selection caught
20 of 20 full-rejection observations and missed
0. The hidden-change scenario triggered full retesting in all five measured
repetitions. V2 had missed all five repetitions of that known fault mechanism.

The strict H2 gate remains unsupported; retain full retesting.
There were 320 unclear observations from the thread-change control and 10 trials
with unresolved coverage (five unknown-field and five observer conflicts).
There were 0 false rejections. Full fallback caught the faults but did not
turn unknown coverage into a successful qualification claim.

Setup-inclusive software campaign wall medians were 456.668s full
and 430.975s selected. Aggregate signed reduction was 5.588%
against the 30% target. Manual preparation/review costs remain unknown.
Regression: 588 passed, 16 skipped, 42 subtests passed in 170.48s.
V3 semantic readback, historical v2 readback, demo, dependency consistency and
capsule integrity passed. These results apply to the tiny trusted-local CPU
reference experiment, not GPT-2 selection, a serving engine or production.

See [the actual execution record](results/2026-12-07-t10-v3-native.txt) and [the measurement contract](SELECTION-GUARD.md).

Earlier entries below are historical and retain their original scope/results.

## T10 v2 native evaluation — 2026-12-07

The full native Windows campaign completed on the frozen default **32 development /
64 holdout** design: 66 paired trials including 11 warmups. All expected control
outcomes were observed. The strict H2 acceptance gate failed; **retain full
retesting**.

Across five measured repetitions, selection caught **15 of 20 full-rejection
observations** and missed **5** under the deliberately omitted dependency. The
thread-change scenario produced **320 unclear test observations**; unknown dependency
coverage remained unresolved in **5 trials**. These correlated repeats are not
independent failures. None of these scenarios was removed from the decision.

Measured software cost, with setup and warmups allocated to each seven-change
sample, had wall medians of **368.472s full / 329.155s selected**;
aggregate signed reduction was **10.971%**, below the 30% target. Manual preparation/review
costs remain unknown, so these figures do not establish total costs or positive H2.
The primary comparison uses a complete replication on external power. A standby-
interrupted attempt and a completed mixed-power run are preserved separately;
neither is pooled into these figures. Source, cases and thresholds were unchanged.

Recorded regression: **571 passed, 16 skipped, 42 subtests passed in 149.44s (0:02:29)**. Demo, dependency consistency,
semantic campaign readback and capsule-integrity checks passed. Campaign exit 1
records the completed negative comparison; readback exit 0 validates its records.
See the [native execution record](results/2026-12-07-t10-v2-native.txt) for exact commands, per-scenario costs and limits.

The earlier implementation-session interpreter restriction is superseded by this
local native execution. Runtime source, tests, configuration and locks matched
the frozen copy at documentation preparation. Only documentation and the source
checksum inventory were updated; numerical limits and T07 fresh-only rules remain
unchanged. Remaining work: audited dependency coverage, a new independent
natural-change holdout, recorded review effort, cold-process/per-arm measurements
and real-engine validation. T11 and production qualification remain open.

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

## T09 acceptance review

Subsequent T10 implementation is not yet accepted: the experimental selection and
original-provenance inheritance path is separate from T07, with a frozen reference
campaign and semantic readback. Native execution was blocked before interpreter
startup in that session. See SELECTION.md and results/2026-12-07-t10-implementation.txt
for exact tests and limits. The T09 native results below predate T10 source changes;
they must not be reused as T10 regression or performance evidence.

T09 implements the exact pinned GPT-2 adapter, using verified local safetensors,
CPU FP32 eager attention and the existing identity/numerical/report pipeline.
The separate 35-wheel native lock preserves the reference environment. See
`REAL-MODEL.md` for checkpoint/license pins, setup, APIs and limitations.

- Original baseline: **387 passed, 1 skipped in 87.16s**, demo passed.
- Isolated T09 source: **409 passed, 16 skipped in 110.93s**, demo passed;
  real-model/contract tests: **35 passed in 114.01s**.
- Final original folder, including preserved concurrent additions:
  **464 passed, 16 skipped, 15 subtests passed in 104.02s**, demo passed.
  Real-model/contract tests there: **35 passed in 143.61s**.
- The 16 skips are one existing Windows symlink limitation plus 15 real-model
  opt-ins in the reference environment. All 15 ran and passed in the real env.
- Native real checkpoint: three qualified cases, all clean repeats exact,
  full-vocabulary comparison, imported prefix preserved and zero candidate
  full-prefix calls. A coherent corruption report rejected with E_NUMERIC,
  wrong prefix rejected before execution, overwrite refused and fresh-process
  CLI restore qualified. Actual fingerprints were measured; no runtime stub.
- Both dependency checks passed. Five exported metadata schemas and the
  reference lock are unchanged. A genuine historical T08 report still reads.

Maximum centered error across the three native cases: **0.000112006531**;
maximum KL: **2.25413318e-10**; every compared top-1 agreed. The fixed smoke policy
uses centered 0.001, KL 0.0000001 and three repeats. It was persisted before
execution and is explicitly provisional, not T08 calibration or a fitted real
policy. Native acceptance elapsed 511.19s, which is an
operational check duration, not a performance benchmark.

Concurrent work added unrelated source/tests during this task. Those files were
preserved. Adapter source hashes correctly rejected runs while files changed;
the owner paused that work, queued writes settled and final checks passed.
Final identities bind the whole stable source tree, including those additions.
The larger combined test count does not claim that this T09 task implemented
the other work. Raw artifacts/reports stay under `.check-runs/` and weights
under `.models/`; summaries are in `results/2026-12-07-t09-*`.

Real-model calibration/holdout, broader faults, independent engines, runtime
upgrades, performance distributions, other platforms and OS-enforced offline
execution remain. Hosted real-model CI is unverified. T10 DBSQ is later work
requiring its own authorization; this task adds no production qualification.


## T08 acceptance review

Implemented a versioned study with distinct development/holdout generators,
declared corruption oracles, three clean repeats, a fixed calibration formula
and persisted freeze before holdout. The new calibrated policy is separate from
the old provisional example. Holdout failures are retained without widening.
Sixty new tests include bounded seeded properties across three weight seeds and
seven lengths, every file fault, calibration rejection/freeze, failure retention,
privacy structure and benchmark statistics/configuration.

Actual final native results: **387 passed, 1 skipped in 82.19s**, demo passed;
pip check passed, five schemas/lock/original policy unchanged. The full native
32/64 study completed 466 observations: no false approvals in 273 negatives,
no false rejects in 128 positives; 64 tiny-shift characterizations qualified.
Sixty-six corruptions passed metadata and teacher-forced top-1 agreement but
failed full-logit numerical checks. This demonstrates selected synthetic faults,
not an independent-engine, general detection-rate or DBSQ result.

Four real sequential Windows CPU benchmark workers each ran a discarded warmup
and five samples. Normal T07 policy/report execution qualified every sample.
Native process-resident high-water marks are now recorded separately from T07's
Python allocation peaks. See BENCHMARKS.md and the retained raw sample JSON;
timings are descriptive and include the documented operational work, not claimed
production speedups. No background-load/CPU-frequency isolation is asserted.

The batch uses actual identity measurements before/after the experiment, rather
than replacing per-case identity in T05/T07. It is explicitly not fresh T07
evidence; intermediate changes undone before postflight are outside its guarantee.
Four candidate fingerprint rows are labeled fault injections. Unit reduced-study
fixtures use an explicit runtime substitute; native study/benchmark runs do not.
The holdout is excluded from fitting but is not independently blinded; reduced
tests exercise some of the same frozen cases. No rule/label was tuned afterward.

Hosted CI was configured, not executed. OS-enforced offline validation, real
runtime upgrades, independent engines, other platforms, DBSQ, signatures and
isolation remain outstanding. T09 is the next proposed milestone, requiring
explicit authorization and pinned model/license/dependency choices. All proposed
P0 gates and production compatibility have not been established.


## Historical T07 acceptance review

The local reference implementation now executes explicit content-addressed version
0.1 policies, seals fresh observations and re-evaluates complete evidence into
AggregateReports. Policy/suite/input/direction/harness/run mismatches, missing or
duplicate tests, inherited records and missing controls cannot qualify. Numerical
limits are checked again using exact decimal metrics, rather than trusted pass
labels. The 0.0001 / 0.0000001 provisional example thresholds are unchanged.

Create-once report directories use a cooperative exclusive reservation, flushed
staging files, completion checksums and atomic rename. Readers require exact file
membership, valid hashes/IDs and equality with a freshly evaluated aggregate.
Tests cover normal interruption and actual subprocess exit after the marker but
before rename; the abandoned staging directory cannot be read as a report.
This is trusted-local immutability, not signed or filesystem-enforced WORM storage.

Final original-folder suite: **327 passed, 1 skipped in 70.93s**; demo passed.
Dependency check passed, all five existing schemas/lock bytes unchanged. Pure
aggregation fixtures are labeled synthetic; runner tests explicitly substitute
runtime hashing. A separate actual native check passed in 154.65s: valid API and
fresh CLI reports committed and round-tripped; coherent corruption rejected;
overwrite and stale-scope reads refused. Exact results are retained in
`results/2026-12-07-t07-windows.txt`.

This implements reference-scope AT-07–10 mechanics and CLI exit behavior. It does
not establish all P0 gates, OS-enforced offline AT-13 compliance, calibrated
real-model policies, hostile storage security or independent engines. Memory
metrics are traced Python allocation peaks, not total/native process peaks.
Reading an old report is historical inspection, not present-day qualification.
T08 broader fault/holdout and benchmarking work remains next. Hosted CI was
configured but not executed; no network service, dependency install or model
download occurred. Original project files remain backed up locally.


## Historical T06 acceptance review

T06 now connects measured identity and checked artifact import to the existing
comparison engine. Clean full-vocabulary controls run before cached continuation;
full/step counters and cache-extension checks demonstrate imported prefix reuse.
A second identity scan prevents changed producer settings from qualifying.
The new API and diagnostic CLI require explicit provisional numerical thresholds.
The original demo thresholds and successful numerical results are unchanged.

Final original-folder verification: **260 passed, one skipped in 62.28s**;
demo and dependency check passed. Five schemas and dependency lock bytes match
the T05 backup. The 51 added cases exercise identity/preflight gates, coherent
corruption, unstable controls, nonfinite/shape outputs, fallback, cache mutation,
identity drift, boundary alignment, repeatability, bounds and CLI outcomes.

A separate native checker used actual installed runtime bytes, with no unit-test
runtime substitute. Valid artifact and fresh-process CLI verification qualified;
wrong prefix was rejected with zero clean/cached steps; a same-shape cache with
recomputed valid hashes passed identity but failed numerical comparison at step 1;
the separately captured first-token-boundary case qualified. See
`results/2026-12-07-t06-windows.txt` for aggregate metrics and complete output.

This closes the narrow T06 backlog acceptance and adds reference-scope AT-03,
AT-06/07 mechanics. It does not claim calibrated AT-06 policy compliance, all
P0 gates, full AT-13 offline validation, adversarial attestation or independent
engines. Reports are mutable diagnostics, not T07 evidence records. T07 policy,
immutable report and stale/wrong-scope evidence checks remain next; broader fault
matrices, calibration and benchmarking remain T08 work. Runtime hashing is
uncached and the native check took 133.50s; this is not a performance benchmark.
Hosted CI was configured, not executed. No external models or network services
were used. Source originals remain backed up in the local chat work directory.

## Historical T05 acceptance review

The native Windows reference producer now measures all schema fields, binds
identity to new captures, preserves a bounded producer sidecar and enforces hard
identity checks before tensor loading. AT-01/02/05 cases cover actual weight and
configuration changes, runtime-build changes, token/position/mask faults, stale
claims, unsupported model/dtype/autocast, legacy missing identity, and sidecar
tampering. Runtime changes require requalification rather than automatic approval.

The full original-folder suite passed **209 tests, one skipped**; dependency
validation, demo and schema exports passed. The runtime-digest substitute in unit
artifact tests is explicit; a separate real native check measures the installed
bytes, captures/restores actual tensors, checks continuation alignment and hard
negative cases. See `results/2026-12-07-t05-windows.txt` for exact commands/results.
All five schema files and the accepted dependency lock are unchanged.

No model/config/runtime assertions were silently filled with placeholders. The
collector records both loaded CRT images when Windows has a system library and
a venv-local preload. Missing native measurements fail inconclusive. Runtime byte
hashing is deliberately uncached and can be expensive on a cold filesystem.

The guarantee remains trusted-local, quiescent Windows CPU reference scope.
Measured disk bytes are not authenticated provenance or an in-memory attestation;
the entire Python standard library, arbitrary plugins, kernel/firmware and hostile
concurrent changes are not attested. This scope is explicit in `FINGERPRINTS.md`.
At that checkpoint, T06/T07 integration, real adapters, broader platform validation and hosted CI
evidence remain outstanding. No numerical threshold was changed.

## Historical review and validation

Five new regression tests cover sealed evidence mutation/aliasing, payload
replacement after hashing, rejection before tensor parsing on digest failure,
file replacement between inspection and opening, and growth beyond the read
bound. Full tests against the updated original Windows folder: **161 passed,
1 skipped**; `pip check`, the four-case demo and five-schema export passed.
All original schema documents and canonical evidence fixture bytes are unchanged.
No numerical threshold or existing assertion was relaxed.

Evidence dependency maps are read-only defensive copies. Artifact deserialization
uses the same immutable bounded bytes that passed digest verification, closing
the separate hash/reopen race. Opened-file identity is checked as an additional
guard. This does not authenticate an attacker-controlled manifest, secure a
hostile parent directory, or provide process-level memory/resource isolation.

Windows setup and CI now consume the accepted hash-pinned lock instead of
independently resolving ranges. CI is configured for CPython 3.12.10 / Windows
x64 but has not been run on GitHub. At that checkpoint, Linux/macOS setup was
explicitly exploratory; Ubuntu later received its own accepted lock (see the
current Ubuntu section above).
The root `SHA256SUMS.txt` is regenerated for current source; the original archive
inventory is retained in `docs/results/SHA256SUMS-original.txt`. Git attributes
preserve exact file bytes across checkouts, including historical mixed newlines.

The existing venv and host runtime preload were retained. Concurrent runner
maintenance and its four tests were preserved and included in the final 161-pass
run. The runner now supplies fresh local temporary/cache directories without
manual overrides; the earlier 157-pass run disabled caching explicitly.
Directory-symlink creation is still skipped. No new install, network-disabled
runtime demonstration, publication, or production validation was performed.
See `results/2026-12-07-review-fixes.txt` for exact commands and observations.

## Historical T01–T04 validation

The following records describe the earlier 152-test baseline, before these fixes.

## Scope

Audited the current starter source, tests and documentation after closing T01â€“T04
on native Windows CPython 3.12 AMD64. The evidence is a fresh venv installed from
a 24-wheel hash-checked local wheelhouse with `--no-index`, followed by `pip
check`, the complete test suite, artifact write/load/inspect, schema export, the
four-case demo and `scripts/check.py`. No production, security, performance,
patent, compatibility or commercial claim is supported.

## T01 â€” dependency lock

- The accepted lock includes torch 2.9.1+cpu, numpy 2.3.5, pydantic 2.14.4,
  safetensors 0.8.0 and transitive dependencies, pytest 9.2.0, packaging 26.4,
  setuptools 84.2.1, pip 26.3 and wheel 0.48.0.
- The report was resolved natively; the lock was generated from it and retained
  with SHA-256
  `546BAF54328020A5F85311644808D75D275BC91F0E2DEB21867669EE49BDAC82`.
- 24 hash-checked wheels were downloaded. A fresh venv installed only from that
  wheelhouse; `pip check` and the full regression passed. The previous T01 lock
  without pydantic and the T02 lock without safetensors are superseded.
- The converter's synthetic tests are utility tests, not substitutes for native
  installation evidence. `tests/test_dependency_locks.py`: 40 passed.
- Remaining at this checkpoint: Linux/macOS locks, hosted CI execution and
  OS-level network isolation. (The Ubuntu lock was accepted later on 2026-12-08;
  see the current Ubuntu section above.) The no-index install does not by itself
  prove offline runtime.

## T02 â€” strict metadata schemas

- Added strict, frozen Pydantic models with `extra="forbid"`, literal schema
  version `0.1`, bounded geometry, digest-ID recomputation and canonical
  decimal/timestamp validation.
- Added canonical model serialization/loading and deterministic JSON Schema
  export. `python -m stateabi schema --out DIR` writes five draft 2020-12
  schemas with `urn:stateabi:schema:0.1:<name>` identifiers.
- `tests/test_schemas.py`: 19 passed. Covered unknown fields, wrong IDs/versions,
  invalid digests, decimal canonicalization, manifest geometry, policy rules,
  evidence origin/status rules, aggregate qualification rules, noncanonical
  JSON rejection and deterministic exports.
- Schemas are validation metadata only. They are not a signature, immutable
  evidence store or deployment permission; T04 adds a separate bounded local
  artifact format.

## T03 â€” deterministic model coverage

- `tests/test_determinism.py`: 32 passed. Covered model-digest repeatability and
  seed sensitivity; repeated full/cache equality; the separate first-token
  boundary protocol; step/full alignment at every position for lengths 1â€“127;
  the 272-position boundary; valid/invalid token bounds; empty/overlong
  sequences; malformed cache tensors and geometry; verification across prefix
  lengths; repeatable capture/verify and demo runs; thread-count restoration.
- The model and cached path still share one implementation and one set of
  weights. This is a synthetic CPU determinism test, not evidence of
  cross-engine, cross-platform or production reproducibility.

## T04 â€” bounded artifact IO

- Added `src/stateabi/artifacts.py` with a canonical `manifest.json` and a
  `state.safetensors` payload. The manifest binds producer fingerprint ID,
  tokenizer/config digests, prefix tokens/digest, positions and mask digests,
  cache geometry, exact tensor descriptors, logical payload byte count and the
  SHA-256 of the serialized payload file.
- `capture_artifact` serializes a `TinyTransformer` cache and prefix. The writer
  validates the bundle before touching disk, writes to a sibling staging
  directory, fsyncs and atomically renames, refuses an existing destination and
  cleans up on failure. The reader uses bounded reads, rejects symlinked roots
  and non-regular files, validates canonical metadata and IDs, checks payload
  size/digest, uses `safetensors.safe_open` rather than pickle, and checks exact
  keys, shapes, dtype, contiguity and finite values before cloning tensors.
- `tests/test_artifacts.py`: 19 passed, 1 skipped. Covered exact round-trip,
  manifest-only inspection, carried-forward step/full equality, overwrite
  refusal, interrupted payload write/replace cleanup, manifest/payload tamper,
  truncation, extra tensor, wrong shape, nonfinite tensor, size limits, missing
  files, noncanonical JSON, bad prefixes, bundle mismatch and symlinked roots.
  The directory-symlink test was skipped because this Windows host could not
  create a directory symlink without additional privilege.
- `python -m stateabi artifact-inspect --path DIR` validates the complete payload
  and prints non-sensitive summary metadata. It does not load arbitrary code,
  sign, authenticate the producer or authorize reuse.
- Fixed child names prevent manifest-controlled traversal; the artifact root
  symlink is rejected. Symlinked parent directories and the trustworthiness of
  the caller-supplied path remain caller responsibilities. The artifact has no
  signature/MAC, so hashes detect accidental or in-place changes, not a
  determined attacker who can replace both manifest and payload and recompute
  all digests.

## Regression and distribution

- In `.venv-lock-check-t04`: 152 passed, 1 skipped, 1 cache warning, exit 0.
- `python -m stateabi artifact-inspect --path .dependency-work/t04-smoke-artifact`:
  exit 0, `valid: true`, 3 prefix tokens, 2 layers, 2 KV heads, head dim 16,
  1536 payload bytes.
- `python -m stateabi demo`: exit 0; all four expected outcomes met.
- `python -m stateabi schema`: exit 0; five files exported with unchanged hashes.
- `scripts/check.py`: exit 0; it reran 152 passed, 1 skipped and the demo.
- Host-specific limitations: outdated System32 MSVCP140 required a disposable
  venv-local preload; default user temp is unreadable by pytest; `.pytest_cache`
  is unwritable. These are not project dependencies and do not change test
  results.
- Hosted CI is configured but was not executed here. The original archive inventory is now preserved at
  `docs/results/SHA256SUMS-original.txt`; the root inventory covers current source.

## Historical audits

Earlier audit sections recorded a starter with no working local PyTorch
environment and a blocked T01. They are retained in `results/` and `DECISIONS.md`
as history. They do not describe the current tested state. The current state is
the native Windows T01â€“T04 closure recorded above and in
`results/2026-12-07-t04-windows.txt` and
`results/2026-12-07-t02-t03-windows.txt`.
