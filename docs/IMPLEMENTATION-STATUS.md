# Implementation status â€” experimental starter 0.1.0.dev1

## Repository quality and CI repair — 2026-12-09

Local validation: **850 passed, 33 skipped, 42 subtests in 228.71 s**;
the demo passed. Documentation checks passed for 14 maintained Markdown
files and 106 local links, with six checker tests. Hosted confirmation is pending.

Repository navigation, contribution files, editor settings and locked
documentation checks are prepared. The latest inspected hosted CI run failed;
fresh virtual environments and a tiny-Llama record-integrity fix address the
observed causes locally. A new hosted run is still required. The v2 tiny-Llama
record envelope includes a content digest; legacy v1 reading requires an
externally retained expected file ID. Historical study bytes and numerical
results are unchanged and have not been rerun as new qualification.

See [repository standards](REPOSITORY-STANDARDS.md) and
[actual validation](results/2026-12-09-repository-quality.txt).

## T12 public-source desk research — 2026-12-09

Completed a bounded public-source scan of KV-cache reuse operations: nine
vLLM/LMCache issue reports, cache observability documentation, NVIDIA Dynamo
KVBM material, three 2026 papers and three vendor cache-pricing pages. The
reports describe silent correctness failures across block boundaries, stale
cache identities, store ordering, cross-request contamination, restarts, hybrid
recurrent state and transfer completion; inspected monitoring is mainly
hit-rate and latency based. Cross-version reuse papers report large
time-to-first-token gains with task-dependent fidelity loss. **Interviews remain
0/3.** These are self-reported public sources, not interviews, reproductions or
customer evidence, and they change no gate. arXiv 2609.38706 is the closest
prior art because it combines provenance binding with a differential checker in
vLLM and SGLang. See [T12 desk research](T12-DESK-RESEARCH.md) and the refined
probes in [CUSTOMER-DISCOVERY.md](CUSTOMER-DISCOVERY.md).

## T12 external validation intake — 2026-12-09

Added an owner-invited external validation program and a redacted evidence
bundle validator (`scripts/check_external_bundle.py`). It defines four tracks:
native hardware/engine run, adapter code, incident report, and interview or
operator trial. The validator rejects raw-state keys, apparent secrets in
commands, non-local artifacts and bundles without the required non-claims. It
does not authenticate, verify or qualify supplied evidence. **No external
evidence has been received, no outreach occurred, no partner has repository
access, and no gate changed.** The T11 external-engine gap and the T12 0/3
interview count remain. An unsent partner brief and owner-only review checklist
are in [EXTERNAL-PARTNER-BRIEF.md](EXTERNAL-PARTNER-BRIEF.md) and
[EXTERNAL-EVIDENCE-REVIEW.md](EXTERNAL-EVIDENCE-REVIEW.md). See
[EXTERNAL-VALIDATION.md](EXTERNAL-VALIDATION.md).

## T11a independent tiny Llama — 2026-12-09

Implemented the proposed CPU-only T11a prerequisite experiment: one pinned
Transformers/PyTorch tiny-Llama path and a separately written NumPy path sharing
only immutable weight bytes. The frozen 32-development / 64-disjoint-holdout
schedule, one-step boundaries, up to 16 teacher-forced continuation steps and
eight separate 16-step greedy diagnostics all passed. Every case exercised actual
A-to-B and B-to-A cache import, the approved `B,H,T,D`/`B,T,H,D` transform,
wrong-axis rejection, cache ownership, immutable readback and GQA/RoPE/position
faults. The calibrated policy was applied unchanged to holdout; holdout maximum
centered error was 0.1297 of its limit.

Record identity is
`sha256:7487ef95e524028b09b61bc50384e9d66f686d763f97a6a07546559d017a875e`
and the local raw record is `.check-runs/t11a-20261209/study.json`. The
reference-lock suite passed **823 tests, with 33 skips and 42 subtests, in
165.68 s**; the demo met all four expected outcomes. The 12 additional skips
relative to v8 are the opt-in Transformers T11a mechanics tests, which passed
separately in the T11a environment (16 passed); the 99 frozen schedule and
calibration tests ran in the reference lock. This is narrow independent CPU
implementation evidence only; it does not satisfy native T11, pretrained Llama,
half-precision or production-engine requirements. See
[T11a details](T11A-LLAMA.md) and the local sealed record.

## Windows v8 follow-up — 2026-12-09

The new Windows CPU comparison measured **27.154% allocated software savings**: 626.227 s full versus 456.181 s selected. This does not meet the unchanged 30% software target. Selection caught all 25 rejection observations, with zero misses, false rejections or unclear observations. Human review remains unmeasured and five deliberate unknown-dependency trials remain unresolved; **H2 is unsupported and full retesting remains the default**.

Implemented additive `selection-reference-study.v8` / `reference.study.probe.v3`: bounded batch validation, immutable synthetic input-recipe memoization, selected-only planning, same-arm case-local failure stopping and fresh closing identity measurements. Default assurance behavior and older campaign protocols are retained. Package/schema versions, numerical limits and dependency locks are unchanged.

The Windows suite passed **720 tests, with 21 skips and 42 subtests, in 135.54 s**; the demo met all four expected outcomes. The 21 skips cover 15 opt-in GPT-2 tests, five Linux-specific tests and one Windows directory-symlink test. No new GPT-2, Ubuntu, GPU or native serving-engine result is claimed. Fresh-process semantic readback matched and checked 272 registered files.

Required baseline evidence, witnesses and scenario fixtures are still prepared and charged; this is not a completed selected-fixture-only lazy preparation implementation. The 2/2 mechanics check is preliminary correctness evidence, not a native performance result. Five paired measured samples do not support precise tails or cross-host inference.

The new case-local early-stop rule saved no candidate suffix steps in this native holdout: the frozen fault target is `holdout.063`, a one-step boundary case. Its reduction in executed steps for longer cases is demonstrated by unit and separate mechanics checks, not by these native speed numbers. The workload was not changed after observing this limitation.

See [v8 details](SELECTION-V8.md) and [the actual run](results/2026-12-09-t10-v8-native.txt). Historical entries below retain their dated scope.

## Consolidated specification v0.2 — 2026-12-08

Added [SA-004](SA-004-engineering-spec-v0.2.md), an
[adoption comparison](SPEC-COMPARISON-v0.2.md) and a
[primary-source research ledger](SPEC-RESEARCH-v0.2.md). This is documentation
only. Package 0.1.0.dev1, schemas 0.1, source, tests, policies, native locks and
all historical result bytes are preserved. No new numerical tests or campaigns
were run for this review; its actual checks are in
[the review record](results/2026-12-08-spec-v0.2-review.txt).

The local Ubuntu records report 690 passes, 15 skips, 42 subtests, successful
native checks and a separate 15-pass GPT-2 suite. Their summaries and source/lock
inventory were inspected here; excluded Ubuntu raw campaigns were not replayed.
The historical Windows 684-test review predates the Ubuntu source extension.
Both v6 results remain below 30%: Windows 24.601%, Ubuntu 17.39%, under their
allocated cost accounting. Three Ubuntu v7 identity-reuse runs of one frozen
design were -6.96%, 20.71% and 8.13% (median 8.13%), also below target, with
controls met and 25/25 rejections caught each time. The v7 optimization removed
real repeated preparation but cannot widen the relative arm gap that the target
measures. Full retesting remains the default; strict H2 remains unsupported.
See [the v7 record](results/2026-12-08-t10-v7-linux.txt). The owner decided to
close T10 with this negative H2 result; the 30% target and qualification rules
are unchanged.

New target requirements are not new capabilities. The existing independent
scalar oracle is retained; the bidirectional independent Llama CPU pair is now
locally qualified (T11a), while explicit parser/header and allocation acceptance
work, general pair profiles, native serving hooks and further customer validation
remain planned or blocked. Historical entries below keep their original scope.

## T10–T12 review — 2026-12-08

- **T10 delivery:** implemented and evaluated for the reference scope. AT-11
  observed five full fallbacks; AT-12 compared holdout with zero missed rejection
  observations. H2 remains false (v6: 24.601% software savings, unknown review cost
  and deliberate unknown dependencies). Full retesting remains the default.
- **T11:** pinned design and read-only local preflight added; synthetic intake
  boundary tests added. No production-engine execution, target Qwen contract,
  audited import hook or native policy calibration. The available Windows and
  CPU-only Ubuntu hosts lack the chosen example's two 80 GB NVIDIA GPUs.
- **T12:** preliminary public-source/IP/name screen and a documented release hold,
  plus three-interview and independent-operator protocols. Interviews 0/3;
  official clearance, final license and market validation remain incomplete.

See [T10](T10-CLOSEOUT.md), [T11](T11-CROSS-ENGINE.md), [T12](T12-REVIEW.md) and
[actual validation](results/2026-12-08-t10-t12-review.txt). No runtime package,
selection implementation, thresholds, locks or prior campaign bytes changed
by this integration. Newer v6 work discovered at copy time was preserved.
Historical entries below retain their original dates and scope.

## Ubuntu x86_64 native target — 2026-12-08

A second native target is locally validated for the reference CPU scope. New
lock `locks/linux-cp312-x86_64.txt` (23 wheels, sha256
`5879f8ba4daea36f0e49f61f26e299afd269b96e174111563d81c515ea2f6ede`) and the
optional GPT-2 lock `locks/linux-cp312-x86_64-gpt2.txt` (35 wheels,
`aa6ac02d3fae3d92fb699ce41406cdc5c4aeef2bd0de54cb30362ba1c82cbaad`) were
resolved natively, downloaded with hash checking, installed offline from local
wheelhouses, and passed `pip check`.

Platform branches add Linux `/proc/self/maps` native-image measurement,
`/proc/cpuinfo` CPU identity, `VmHWM` process-peak measurement and a distinct
`linux-cpython-installed-runtime-v2` contract label. The Windows code path and
numerical rules were not changed. Unsupported platforms and mismatched locks
remain fail-closed.

Regression: **690 passed, 15 skipped, 42 subtests passed in 93.20s**; the demo
met all four expected outcomes. The 15 skips are the GPT-2 opt-ins in the
reference environment. Native harness exit 0: valid qualified, wrong prefix
`E_PREFIX`, coherent damaged cache `E_NUMERIC`, boundary and CLI qualified.
Immutable report check exit 0: valid qualified, coherent fault rejected,
overwrite/stale scope refused, fresh-process readback matched. The separate
pinned GPT-2 suite passed **15 tests in 133.86s**.

The fresh Ubuntu v6 campaign met its controls: 25 of 25 rejections caught with
0 misses and 0 unclear observations. Allocated setup-inclusive walls were 407.953s full
and 337.011s selected, a **17.39%** software reduction (below the unchanged 30%
target and the Windows 24.601%, but faster in every paired sample). Peaks were
267.40 MiB full and 271.40 MiB selected, so no memory saving. No review records
were supplied; strict H2 remains unsupported and full retesting remains the
default. See
[the lock/native record](results/2026-12-08-ubuntu-lock-and-native.txt) and
[the Ubuntu v6 record](results/2026-12-08-t10-v6-linux.txt).

Hosted CI, OS-level network isolation, macOS, Linux threshold calibration and
cross-platform state reuse remain unvalidated. No Windows result was reused and
no cross-platform fingerprint comparison is claimed.

## T10 v6 cold-process measurement - 2026-12-08

The full native v6 comparison completed: the v5 detection protocol and frozen
scenarios with holdout arms executed in one fresh worker process per arm per
campaign sample. Development arms remained owner-process controls. The campaign
completed all 32 development and 64 holdout cases plus rendering, 72 paired trials
including 12 warmups, and 12 holdout worker processes (two arms for six samples).
Experimental controls met: True. Selection caught 25 of 25 full-rejection
observations with 0 misses and 0 inconclusive observations.

Setup-inclusive cold-process software samples were 219.983s, 215.729s, 259.146s,
273.312s and 261.930s full versus 186.337s, 163.746s, 186.824s, 188.032s and
202.533s selected. Aggregate signed reduction was **24.601%** against the
unchanged 30% target and was faster in every paired sample. Manual review records
were not supplied, so review time is unknown and excluded; the deliberately
unregistered field also leaves 5 unknown dependency trials. Strict H2 supported:
False; retain full retesting: True.

Separate worker processes isolated the arm measurements. Process-lifetime peak
medians were 487.64 MiB full and 488.71 MiB selected (maxima 488.38/490.55 MiB),
so this run shows no memory saving for selection. Warmup process wall was 101.328s
full and 54.724s selected; measured process-wall medians were 114.418s and
70.651s. Parent common charge was 43.400s per sample and selected-only baseline
preparation added 18.049s.

Regression: `scripts/check.py` exited 0 with **661 passed, 16 skipped, 42
subtests passed in 200.64s**, and the demo met all four expected outcomes. Native
readback returned exit 0, reproduced the retained result exactly and verified all
272 registered files. New `review.py` records operator-declared review effort;
no duration was invented for this run. See
[actual results](results/2026-12-08-t10-v6-native.txt).

## Post-assessment rerun, T11 blocker and T12 plan - 2026-12-08

The T10 v5 assessment artifacts (`t10-v5-native-20261207-ac-retry2.*`)
finalized at 06:13:02 local. Their retained `pytest.log` still reports
**637 passed, 16 skipped, 42 subtests passed in 223.49s**. No T10 result,
threshold, policy or historical record was changed.

A fresh post-assessment check then completed with exit 0: `scripts/check.py`
using `.check-runs/run-67y516ru` reported **639 passed, 16 skipped, 42 subtests
passed in 675.64s**, and the demo met all four expected outcomes. The two
additional passes are the separately preserved multitarget tests. An earlier
rerun (`.check-runs/run-s63a4sxg`) had finalized its pytest cache at 06:31:03
with 657 node IDs and no `lastfailed`, but its stdout was not retained; the
captured run supersedes it. See
[the regression record](results/2026-12-08-post-assessment-regression.txt).

T11 is **blocked on this PC**, not failed or passed. Review found that the
upstream LMCache cross-engine example reuses only part of the prompt cache,
while `external_serving.inspect_exchange()` requires the complete prefix to be
imported with zero prefill and exact cache-growth counters. No external engine,
adapter or KV import hook has been run. The mismatch and required evidence are
recorded in [the T11 gap record](T11-EXTERNAL-ENGINE-GAP.md); the full-prefix
intake rule is unchanged.

T12 now has a [validation plan](T12-VALIDATION-PLAN.md): three prospective
design-partner interviews and an independent operator trial on the operator's
pinned host. Both are marked **not run**. No outreach, interview, trial, upload,
publication, IP search or name clearance has occurred. These plans do not
establish customer demand or production qualification.

The fresh suite completed with no Windows path-length failure; `scripts/check.py`
used its short project-local scratch directory. The 16 skips remain the existing
directory-symlink and local GPT-2 opt-in cases.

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

## T10 v4 dependency coverage and performance â€” 2026-12-07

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

## T10 v3 change-detection fix and native evaluation â€” 2026-12-07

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

## T10 v2 native evaluation â€” 2026-12-07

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

## Owner-authorized workflow validation â€” 2026-12-07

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
  The separately declared threads 1â†’2 transition passed its complete suite;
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

## Current T09 validation â€” 2026-12-07

T10 was subsequently authorized and its experimental selector, original-provenance
inheritance, full-oracle comparison, separate research schema/CLI and frozen native
reference campaign have been implemented. **T10 acceptance is still pending:**
the current implementation session cannot start the documented Python 3.12 venv.
Dependency-free tests run on Python 3.13.18; no new native holdout, performance or
full-suite pass is claimed. See SELECTION.md and results/2026-12-07-t10-implementation.txt.
The T09 results below predate these T10 source additions. T07 remains fresh-only;
T10 research inheritance does not authorize reuse. T11 has not begun.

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

## Historical T08 validation â€” 2026-12-07

Separate owner-requested refinements were added after this recorded baseline:
optional reference transition studies, diagnostic/coverage views, local synthetic
reproduction/reduction, an independent scalar reference and shadow selection
measurement. **Native validation of these additions is pending.** In their
implementation session, 24 dependency-free tests and four existing runner tests
passed on Python 3.13.18; the documented Python 3.12 venv could not start, so no
new full-suite/demo/native-smoke pass is claimed. Existing qualification paths
and thresholds were not edited by this refinement work. Source additions change
adapter identity and require recapture for strict qualification. Concurrent T09
changes are separately owned. See REFINEMENTS.md and
results/2026-12-07-refinements.txt; the T08 results below remain historical evidence.

T08 now implements a reproducible reference fault/calibration study and separate
CPU benchmarks. The study freezes development-derived thresholds before holdout,
preserves every observation and validates source/runtime identity around the batch.
The batch is research data, not T07 fresh qualification evidence; the full-policy
benchmark separately uses normal per-call identity and immutable report APIs.
See `FAULT-STUDY.md` and `BENCHMARKS.md` for the complete protocol and scope.

- Baseline: **327 passed, 1 skipped in 57.81s**, demo passed.
- Final original-folder suite: **387 passed, 1 skipped in 82.19s**, demo passed.
  All 60 new T08 tests passed; original assertions and thresholds were preserved.
- Native study: 32 development / 64 holdout prefixes; 466 matrix observations;
  zero false approvals among 273 expected negatives and zero false rejects among
  128 positive controls. All 64 tiny perturbations passed within limits and are
  reported separately. One runtime mismatch was inconclusive as designed.
- Limits frozen from development: centered **1e-5**, KL **1e-12**, exact top-1.
  Numerical checks rejected 66 cases whose teacher-forced top-1 always matched.
- Four sequential CPU workers each completed one warmup plus five measured
  repetitions; wall/CPU median/p95 and native worker resident peaks are recorded.
  The full-policy worker produced six genuine qualified immutable reports.
- Dependency check passed; five schemas, lock bytes and original example policy
  are unchanged. A separate calibrated 64-case policy and result records were
  added. Source checksums were regenerated and verified after documentation.

The native study uses real bracketing fingerprints; four identity mismatch rows
are explicitly injected metadata differences, not real runtime upgrades. Reduced
regression studies exercise a subset of the same cases: holdout is excluded from
fitting, not independently blinded. No numerical rule was tuned after holdout.
Existing Windows symlink skip remains. Hosted CI and OS-enforced offline runs
remain unverified. Benchmark workers used the existing environment; no dependency
installation, external-model download, publication or network service occurred.

At the T08 checkpoint, T09 real-model work remained next; it is now recorded above. T08 is a reference research
implementation, not closure of every proposed P0/production gate. Independent
engines, realistic runtime upgrades, broader platforms, DBSQ selection/inheritance,
authentication, isolation and production calibration remain future work.

## Historical T07 validation â€” 2026-12-07

T07 is implemented for the native Windows CPU FP32 reference adapter. Versioned
policies bind exact workloads and limits; fresh evidence binds artifact inputs,
direction, policy, harness and measured controls. Aggregation rechecks completeness,
bindings and exact numerical thresholds. Reports are committed to create-once
directories with completion markers, content checksums and semantic validation.
See `POLICIES-AND-REPORTS.md` for the full contract and limitations.

- Baseline: **260 passed, 1 skipped in 51.52s**, demo passed.
- Final original-folder suite: **327 passed, 1 skipped in 70.93s**, demo passed.
  All 67 added cases passed, including abrupt process exit before report commit.
- Native checker: actual measured fingerprints, valid report round-trip,
  coherent-corruption rejection, overwrite/stale-scope refusal and fresh-process
  `verify`/`report` all passed; total 154.65s. No runtime test substitute was used.
- Dependency check passed. All five existing schemas and lock bytes are unchanged.
  The source inventory was regenerated and verified after documentation updates.
- Exact commands, staged test correction, native report IDs and observed metrics:
  `results/2026-12-07-t07-windows.txt`.

The existing Windows symlink skip remains. No dependencies were installed, no
external model was downloaded, and hosted CI/OS-enforced offline execution were
not performed. The CI workflow includes the native report checker. Old artifacts
need recapture because the measured source identity changed.

At the T07 checkpoint T08 studies and benchmarks remained next; the reference implementation is now recorded above. Reports are fresh-only, trusted-local synthetic evidence;
they are not signed/WORM storage or production authorization. Memory observations
measure traced Python allocations, excluding native tensor memory. Real models,
independent engines, other platforms, DBSQ inheritance and retention remain future.

## Historical T06 validation â€” 2026-12-07

T06 is implemented for the native Windows CPU FP32 reference adapter. The new
`verify_artifact` API and `artifact-verify` CLI combine T05 identity checks with
the shared numerical engine, repeated full-vocabulary clean controls, measured
cache-use counters, first-token-boundary protocol and post-run identity checks.
Explicit provisional thresholds are required. Details: `HARNESS.md`.

- Baseline: **209 passed, 1 skipped in 28.59s**, demo passed.
- Final original-folder suite: **260 passed, 1 skipped in 62.28s**, demo passed.
  All 51 added T06 cases passed. The existing symlink limitation remains.
- Actual native check (no runtime substitutes): valid artifact and fresh CLI
  verification qualified; wrong prefix rejected before numerical execution;
  coherent same-shape corruption with a recomputed valid digest rejected with
  E_NUMERIC at step 1; separate first-token boundary qualified. Valid candidate
  execution used three incremental calls and zero full calls. Total 133.50s.
- Dependency check passed. Five exported schemas and the accepted lock are
  byte-for-byte unchanged. No dependencies were installed or replaced.
- Exact commands, counts, metrics, scope and limits:
  `results/2026-12-07-t06-windows.txt`. Current source checksums were regenerated
  and verified. Hosted CI remains unexecuted; its native harness step is configured.

At the T06 checkpoint, T07 policy/evidence/report evaluation remained next; it is now implemented above. Threshold calibration, memory/performance studies, broader fault matrices,
real-model and cross-engine/platform validation remain future work. Old captures
need recapture because the measured adapter source changed. No production reuse
permission follows from these synthetic results.

## Historical T05 validation â€” 2026-12-07

T05 is implemented for the existing Windows CPU FP32 reference adapter. Every
EnvironmentFingerprint field is derived from observed model/environment state;
arbitrary caller fingerprints no longer define a capture's identity. New artifacts
persist `producer.json`. Checked import verifies producer/candidate identity,
prefix, positions, mask and layout before tensor import; legacy artifacts require
recapture for this path. Details and bounded guarantees: `FINGERPRINTS.md`.

- Baseline: 161 passed, 1 skipped; existing demo passed.
- Final original-folder suite: **209 passed, 1 skipped in 30.40s**, demo passed,
  dependency check passed, five schema exports unchanged.
- Real native capture/import smoke (no runtime substitutes): exact tensors and
  clean/resumed logits matched. The repeatable native checker also exercises
  wrong-prefix and modified-weight rejection. Exact outputs are in
  `results/2026-12-07-t05-windows.txt`.
- The new `fingerprint` CLI succeeded with real native measurement. Lock and
  dependency versions are unchanged; no installation or external model download.
- The existing directory-symlink skip remains. Windows local execution required
  elevated interpreter access; runner temp/cache handling was preserved.

At the T05 checkpoint, T06 integration and T07 policies/evidence remained next. T05
identity matching does not qualify real state reuse, replace authentication, or
extend the reference adapter to other models/platforms. Hosted CI remains
unexecuted despite adding the real native smoke command to its configuration.

## Historical maintenance validation â€” 2026-12-07

T01â€“T04 remain implemented for the native Windows CPython 3.12 AMD64 scope.
The review fixes were applied to `D:\DEV\StateABI-Project` and validated using
its existing `.venv-lock-check-t04` environment. This was a regression run,
not a new dependency installation or hosted CI run.

- Baseline: 152 passed, 1 skipped; four-case demo passed.
- Final combined run: **161 passed, 1 skipped**, no cache warning; `scripts/check.py`
  passed the complete suite and demo. `pip check` found no broken requirements.
- All five JSON Schemas exported successfully. Comparing every schema and a
  canonical evidence fixture with the original source found no wire-format or
  digest changes.
- `Evidence.dependency_map` now owns a read-only mapping with tuple values;
  mutations of caller inputs or serialized output cannot change sealed evidence.
- Artifact loading reads a bounded byte snapshot, checks the opened file's
  identity and regular-file status, and hashes and deserializes those exact
  bytes. Replacement after hashing cannot substitute other tensor contents.
- README Windows setup and CI now use the accepted hash-pinned Windows lock.
  CI targets Windows x64 / CPython 3.12.10; hosted execution is still unverified.
- `scripts/checksums.py` verifies or explicitly regenerates a complete current
  source inventory. The old archive inventory is preserved separately.

Exact commands, exits, regressions and limitations:
`results/2026-12-07-review-fixes.txt`. The accepted lock remains unchanged:
`546BAF54328020A5F85311644808D75D275BC91F0E2DEB21867669EE49BDAC82`.

The skipped test is directory-symlink creation, unavailable on this host.
Tests required elevated local interpreter access. The final combined run used
the preserved runner fix to manage its own temporary/cache directories, with no
manual TEMP/TMP or pytest-cache overrides. The earlier 157-test review run used
a workspace temp directory and disabled caching. No environment was replaced or reinstalled.
The previous session's interpreter access failure is historical; this session
successfully ran the existing interpreter with the required access.

Still outstanding: macOS lock and validation; hosted CI;
OS-enforced offline runtime; broader producer adapters beyond T05 reference scope;
calibrated policy evaluation (T07); immutable evidence storage;
real-model and cross-engine adapters; signatures/authentication; retention and
production qualification. Trusted parent paths remain required. The byte
snapshot increases peak memory; the payload bound is not a process-memory cap.

## Concurrent verification-runner maintenance

The separately recorded runner fix was preserved: `scripts/check.py` creates
fresh `.check-runs/run-*` temporary/cache directories and propagates child exits.
Its four standalone regression tests and original result record remain present.
See `results/2026-12-07-check-runner-fix.txt` for that session's history; the latest
combined run is recorded in `results/2026-12-07-review-fixes.txt`.

## Milestone status

| Task | Status | Remaining work |
|---|---|---|
| T01 | Complete (Windows, Ubuntu) | macOS lock; hosted CI; OS-level offline runtime evidence |
| T02 | Complete | T07 now uses the existing versioned policy/evidence/report schemas |
| T03 | Complete | No production or cross-platform determinism claim; T09 adds one pinned adapter, broader engines remain future work |
| T04 | Complete (Windows, Ubuntu) | Local bounded artifact IO; signatures, authenticated producer identity, retention policy and broader fault matrix remain future work |
| T05 | Complete (Windows and Ubuntu reference adapters) | Measured producer identity, persisted sidecar, pre-import hard identity checks; other adapters/platforms and authenticated provenance remain future scope |
| T06 | Complete (Windows and Ubuntu reference adapters) | Identity-gated artifact harness, reuse instrumentation, repeated clean controls, metrics, timing, boundary protocol and coherent-fault detection; calibrated policies and generalized adapters pending |
| T07 | Complete (Windows and Ubuntu reference adapters) | Versioned policies, fresh aggregation and immutable report storage; calibrated thresholds, hosted CI/offline proof and production scope remain future |
| T08 | Implemented and locally validated (Windows reference research scope) | Frozen calibration/fault matrix and CPU benchmarks; full P0/offline gates and broader validation remain outstanding |
| T09 | Implemented for the pinned Windows and Ubuntu GPT-2 scopes | Real cache/identity/report controls; provisional limits, calibration still needed |
| T10 | Delivery implemented and evaluated on Windows and Ubuntu; H2 not supported | Full retesting retained; v6 software savings were 24.601% on Windows and 17.39% on Ubuntu; three v7 identity-reuse runs on Ubuntu were -6.96%, 20.71% and 8.13%, all below target. Broader runtime contracts, natural changes and measured review costs still required |
| T11a | Implemented and locally qualified (Windows CPU) | 32/32 development, 64/64 holdout and 8/8 separate 16-step diagnostics passed; independent reviewer, other hosts and native scope remain open |
| T11 | Design/preflight prepared; native execution blocked | Available Windows/Ubuntu hosts lack the required two 80 GB NVIDIA GPUs; target model contract, audited hooks, full logits, policy calibration and locked native host remain |
| T12 | Desk review, public operator-issue scan (2026-12-09) and interview kit prepared; validation open | Interviews 0/3; independent operator trial, official IP/name clearance, license decision and customer validation remain |

The T06 artifact harness remains intentionally narrow; its synthetic completion
does not establish real-model qualification or later milestones. No production
interoperability, security certification, patent clearance, trademark clearance,
business demand or final license has been established.

## Historical attempts (superseded)

Earlier attempts in this workspace were blocked before the dependency baseline:
network access was unavailable, `py -3.11` was absent, the documented `.venv`
could not be created at first, and full collection failed on missing PyTorch.
Those attempts produced the lock-converter utility, 37 synthetic converter tests,
a diagnostic dependency-independent subset and the host-specific limitations now
documented in `results/2026-12-07-t01-lock-tooling.txt`,
`results/2026-12-07-t01-environment.json`, `results/2026-12-07-t01-setup.txt` and
`DECISIONS.md`.

They are retained as history, not current status. The earlier T04 validation used Python
3.12.10 as the documented supported fallback and recorded the host's old
MSVCP140 runtime, unwritable default temp directory and unwritable
`.pytest_cache` as environment limitations. Venv-local runtime preloading is host
remediation only and is not a project dependency or lock entry.

## Starter scope

The code remains a local synthetic CPU experiment. The specifications describe
future functionality. A synthetic `qualified` verdict is not permission to reuse
any real production state. In-memory inputs and local artifact paths must be
trusted; hashes establish equality, not authenticity. T04 validates structure and
integrity, not who produced an artifact or whether its producer should be trusted.
