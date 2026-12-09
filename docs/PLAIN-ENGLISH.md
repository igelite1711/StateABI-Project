# StateABI in plain English

## Windows v8 follow-up — 2026-12-09

We made StateABI do less repeated work. It now checks shared information once for a group of results, avoids rebuilding the same test instructions, and stops the remaining steps of a damaged case once the damage is confirmed. It still checks every required case and rechecks the software files at the end.

The new Windows comparison saved **27.15%** against running every check. That does not meet the **30% goal**. It caught every planted failure in this comparison: 25 out of 25. These are repeated small test cases, not 25 separate real-world bugs.

The new stop-early feature did not save time in this particular trial: the damaged cases already had only one step to check. We kept the agreed test set unchanged.

The complete test suite passed 720 tests; 21 tests were skipped because their optional model or platform requirements were not available in this run.

**Keep running the full checks by default.** We still need to measure the time a person spends reviewing the results and understand more real software changes. Unknown changes still cause a full recheck. This Windows result does not predict the saving on Ubuntu; Ubuntu needs its own new run. [The measurements and remaining work are recorded here](results/2026-12-09-t10-v8-native.txt).

## Consolidated specification v0.2 — 2026-12-08

We combined the useful parts of the supplied plan with what StateABI already
does. The [updated specification](SA-004-engineering-spec-v0.2.md) keeps the
working file formats and evidence checks. It adds a clear plan for two
independently written model implementations to exchange saved calculations,
stronger malformed-file/resource checks and fairer comparisons with existing
tools. We already have a separate scalar calculation checker; the proposed new
experiment expands that capability. The new plans have not been implemented.

The Ubuntu results are now part of the baseline. They show the recorded CPU
checks working on that host, but do not approve reuse across Windows and Linux.
Selective retesting saved 17.39% on Ubuntu and 24.601% on Windows under each
campaign's cost calculation. Both are below the 30% goal, neither showed memory
savings, and human review time remains unknown. Running all checks stays the
default. The production-engine trial and customer interviews still need doing.

## Ubuntu result — 2026-12-08

StateABI now also runs on Ubuntu 26.04 with a separately pinned Python 3.12.16
environment. The Ubuntu computer is treated as a different machine, not as a
copy of the Windows result. All local checks passed: 690 tests passed (15
optional real-model tests were skipped in this environment), the demo caught
all four expected good and damaged cases, and the separate real GPT-2 suite
passed all 15 tests. The saved-state check qualified matching calculations and
rejected the deliberately damaged cache.

A fresh speed comparison on Ubuntu found that selective retesting saved 17.39%
under the project's allocated cost accounting, compared with always retesting
everything. It was faster in every repeated run but below the unchanged 30% target; Windows measured 24.601%
on different hardware. The two percentages are not a like-for-like operating
system comparison. No Ubuntu result approves Windows state, and no Windows
result approves Ubuntu state. Human review time was still not measured, and full
retesting remains the safe default. See
[the Ubuntu setup and checks](results/2026-12-08-ubuntu-lock-and-native.txt) and
[the Ubuntu speed result](results/2026-12-08-t10-v6-linux.txt).

## T10–T12 review — 2026-12-08

We have finished building and evaluating the current T10 experiment. It caught
the failures in its test set. The newer v6 run saved about 25% of software time against a 30%
target, so the project still recommends running the full checks.

We also ran a separate small CPU experiment, T11a, with two different tiny
Llama implementations. All 96 planned comparison cases and eight longer greedy
checks agreed, and saved state created by one implementation could be used by
the other in both directions. Deliberately damaged state was rejected. This is
useful narrow evidence, but it does not prove pretrained Llama, half precision
or production-engine behavior.

For T11, the test plan and local checks are ready. This PC cannot run the chosen
production-engine experiment, and important engine connections still need to
be built. Passing the small local tests does not prove that different serving
engines can share saved calculations.

For T12, we reviewed related public work and prepared interview questions. No
customers have been interviewed. Similar ideas and naming leads exist, so the
name, legal position, license and customer demand remain unconfirmed. Keep the
project private and experimental while these checks are pending. See
[the review](T12-REVIEW.md) and [actual results](results/2026-12-08-t10-t12-review.txt).

On 2026-12-09 we also read public bug reports, papers and pricing pages about
KV-cache reuse. They describe real silent failures and close prior art, but they
are not customer interviews. The interview questions now probe those failure
patterns and costs. Nobody has been contacted, and the 0/3 interview count is
unchanged. See [the desk research](T12-DESK-RESEARCH.md).

We also prepared a controlled, invite-only way for outside teams to send
redacted evidence without uploading raw caches, prompts or customer data. Nobody
has been invited yet, and the validator only checks the package shape. See
[external validation](EXTERNAL-VALIDATION.md).

## Latest cold-process result — 2026-12-08

The newest comparison ran each testing strategy in its own fresh process. It
still caught all 25 deliberate failures with no misses or uncertain observations.
The selection strategy saved 24.601% of software time after setup, short of the
unchanged 30% target, and was faster in every paired run. Memory peaks were about
the same (roughly 488 MiB each), so separate processes did not show a memory
saving. Human review time was not recorded and is not counted; the deliberately
unknown dependency also remains unresolved. Full retesting remains the default.
See [the v6 record](results/2026-12-08-t10-v6-native.txt).

## Previous runtime-change result — 2026-12-07

Previously, changing the number of CPU threads caused StateABI to stop and say
it could not establish compatibility. It now has a separate, narrowly defined
test for changing from one thread to two: it records both environments and
compares saved calculations with fresh calculations. It also tests damaged
saved state under the changed setting, so a runtime change cannot hide that fault.
Other changes still need their own reviewed tests.

The full comparison caught 25 of 25 rejection observations,
with 0 misses and 0 uncertain observations. These are repeated
synthetic tests, not independent real-world bugs. Five deliberately unknown
dependency trials still cannot establish complete coverage.

Software fingerprinting took about 58.5% less time in paired checks.
The whole comparison recorded 12.987% software savings against full retesting,
including setup. The target remains 30%, and human review time is unmeasured.
Full retesting remains the default. See [actual results](results/2026-12-07-t10-v5-native.txt) for
scope, measurements and remaining work.

The latest local workflows make an experiment easier to repeat and inspect.
They can freeze its files, calibrate limits on separate GPT-2 development and
holdout inputs, explain a failed check, reproduce and shrink a synthetic failure,
compare full and selected retesting, restore a saved cache in another local
process, and withdraw an old report without changing it. See WORKFLOWS.md for
commands and IMPLEMENTATION-STATUS.md for measured results. These are research
tools on this Windows CPU machine; an independent production-engine trial still
needs a suitable host and operator.

AI systems perform calculations to respond to questions. Some of that work can be saved as a KV cache so they do not need to repeat all the calculations. If the software, model or hardware changes, saved calculations may become unsuitable for reuse. StateABI aims to help engineers test that saved work before relying on it.

Think of it as an inspection system, not a new AI chatbot, chip or cache storage service. It would compare a clean calculation with one that continues from previously saved work. If the results differ beyond an agreed tolerance, it would flag the issue. If evidence is missing, it should say it cannot establish compatibility rather than guess.

The proposed research idea, Dependency-Bound State Qualification (DBSQ), asks whether engineers can avoid repeating unaffected tests when something changes, while still detecting the failures that a full test suite would detect. The reference experiments now compare test selection with full retesting, but the strict acceptance criteria remain unmet.

Potential users are engineering teams running AI systems. They may benefit from lower testing effort, fewer mistakes, and safer upgrades. The proposed business model is free open-source core software and paid enterprise automation and integration services. These customers, savings and revenue are not confirmed.

## Why three documents?

- SA-001 is the WHY: the problem, competing work, research questions and how we plan to prove our idea.
- SA-002 is the WHAT: required features, rules and acceptance tests.
- SA-003 is the HOW: architecture, tools, development tasks and experiments.

The reference prototype uses a tiny untrained CPU model and checks whether a deliberately modified cache changes results. It saves that cache in a bounded local folder with a manifest and a `safetensors` file, then validates and reloads it. T10 adds experimental test selection for this reference model. Transferred state between real serving engines and production certification remain outside this result.

T01–T08 have reference implementations for the tested Windows reference environment: dependency locking, metadata schemas, deterministic model checks, local artifacts and measured producer identity. T09 now adds one pinned pretrained GPT-2 model using the same local checks. Its tolerances still need broader calibration; the project remains experimental. We can start on a normal computer without a dedicated GPU. Later real-engine experiments may require GPU access and technical collaborators.

The 2026-12-07 maintenance review made saved evidence harder to change accidentally,
ensured that artifact loading uses the exact bytes whose checksum was checked,
and aligned Windows installation and automated-test setup with the validated
dependency versions. The updated combined local suite passed 161 tests, with one skipped
because Windows directory-symlink creation was unavailable. T05 below completes
reference producer identity; calibrated policies and real-engine integration still need work.

## T05: identifying who produced saved state

The reference prototype now measures the loaded model, its settings, the local
software and CPU environment instead of accepting identity labels supplied by a
caller. It saves that identity beside each new cache and checks it before loading
state for a candidate model. A changed model or prefix is rejected; other changes
require new qualification work. Old caches without producer identity can still be
inspected but must be recaptured for this check. The Windows suite now passes
209 tests, with one existing symlink skip. This is identity checking for the tiny
reference model, not a certificate that real AI engines can safely share state.

T06 now checks saved state through one connected experiment: it checks producer
identity, repeats clean calculations, continues from the imported cache, compares
matching outputs, and checks identity again. It detects the tested wrong cache
even when that cache has a newly valid checksum. The final suite passes 260 tests
with one existing skip. These results cover the tiny local reference model only;
threshold calibration, formal policies and immutable reports remain future work.
See HARNESS.md and the T06 result record for the exact scope.

T07 now saves each experiment with the exact rules used, its measured evidence
and a report that the program refuses to overwrite. Changing a rule or input
changes its identity. Missing, mixed or stale evidence cannot produce a pass.
Reports are checked again when read, and interrupted writes cannot masquerade as
completed reports. This still assumes trusted local files; it is not a signed
certificate or permission to deploy. The current example rules are provisional.
See POLICIES-AND-REPORTS.md for the supported workflow and remaining work.

T08 now measures the tiny model on separate development and evaluation cases.
It fixes the acceptance limits before evaluation, tries deliberately damaged
caches and records both successes and failures. The native study observed no
false approvals among 273 declared negative cases and no false rejections among
128 positive controls. Tiny changes are reported separately, rather than assumed
to be failures. This is a narrow synthetic experiment, not a guarantee about real
models. CPU benchmarks now show the cost of checking files, comparing numbers,
measuring software identity and writing a complete report; see BENCHMARKS.md.


## T09: checking saved calculations from a pretrained model



The project now also supports one exact downloaded GPT-2 model. It verifies the

model files before loading, saves its real K/V calculations and checks continued

results against a fresh calculation. Model files stay on this computer. Tests

cover unchanged state, deliberate damage, wrong input and saved report readback.

The same software runs both paths, so this does not establish compatibility

between different engines. Its explicit provisional tolerances still need a

separate real-model calibration study. See REAL-MODEL.md for reproducible setup.

