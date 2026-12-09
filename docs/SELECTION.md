# T10: selection versus full retesting

## Windows v8 follow-up — 2026-12-09

The new Windows CPU comparison measured **27.154% allocated software savings**: 626.227 s full versus 456.181 s selected. This does not meet the unchanged 30% software target. Selection caught all 25 rejection observations, with zero misses, false rejections or unclear observations. Human review remains unmeasured and five deliberate unknown-dependency trials remain unresolved; **H2 is unsupported and full retesting remains the default**.

The CLI now also accepts `--version v8`; the default remains v5. V8 is a distinct frozen protocol with `reference.study.probe.v3`, fresh disjoint prefixes and explicit within-case failure stopping. V5/v6/v7 routing and historical results remain available. The earlier feature description below predates v8.

[V8 behavior, accounting and reproduction](SELECTION-V8.md); [measured result](results/2026-12-09-t10-v8-native.txt).

The current native script supports selection-reference-study.v5 (the default),
v6 and v7. v6 uses measured input coverage, fresh directional runtime-transition
evidence and one fresh arm process per holdout campaign sample; v7 is v6 with
identity measurements reused inside each process. See [the runtime
contract](SELECTION-RUNTIME.md) and [coverage contract](SELECTION-COVERAGE.md).
Historical v2/v3/v4/v5 readback remains supported; v1 does not satisfy this
protocol.

## Actual v6 native results — 2026-12-08

The full native v6 comparison completed with the same detection protocol and
frozen scenarios as v5. Development arms remained owner-process controls; each
holdout arm ran in a fresh worker interpreter, once per arm per campaign sample
(12 worker processes for six samples). Experimental controls met: True. Selection
caught 25 of 25 full-rejection observations with 0 misses and 0 inconclusive
observations. The deliberately unregistered field still leaves 5 unknown
dependency trials.

Setup-inclusive software wall samples were 219.983s, 215.729s, 259.146s, 273.312s
and 261.930s full versus 186.337s, 163.746s, 186.824s, 188.032s and 202.533s
selected. Aggregate signed reduction was **24.601%** against the unchanged 30%
target, though faster in every paired sample. No review records were supplied;
review effort is unknown and excluded. Strict H2 supported: False; retain full
retesting: True.

Cold process-lifetime peak medians were 487.64 MiB full and 488.71 MiB selected
(maxima 488.38/490.55 MiB). Separate processes isolated the arm measurements but
did not demonstrate lower memory for selection. Regression: 661 passed, 16
skipped, 42 subtests passed in 200.64s; the demo passed. Native readback exited 0,
reproduced the retained result exactly and verified 272 registered files.

See [the full v6 execution record](results/2026-12-08-t10-v6-native.txt) for
commands, process walls, setup charges, per-family counts, peaks and limitations.

## Ubuntu x86_64 v6 native results — 2026-12-08

A fresh v6 campaign ran on the accepted Ubuntu x86_64 CPython 3.12 lock, not on
transferred Windows evidence. The frozen design ID is unchanged, but the source
harness digest differs because the Linux native measurement branches changed the
tree. Controls were met: selection caught 25 of 25 full-rejection observations
with 0 misses and 0 unclear observations; the unregistered field still leaves 5
unknown dependency trials.

Allocated setup-inclusive cold walls were 407.953s full and 337.011s selected,
a **17.39%** reduction. Every paired sample was faster, but the result is below
the unchanged 30% target and below the Windows v6 result of 24.601%. Per-arm process-lifetime
peaks were 267.40 MiB full and 271.40 MiB selected, so no memory saving was
observed. No review records were supplied. Strict H2 remains unsupported; retain
full retesting. The Windows/Ubuntu difference reflects different hosts and setup
charges and is not a causal OS comparison. See [the Ubuntu v6
record](results/2026-12-08-t10-v6-linux.txt).

## Ubuntu x86_64 v7 identity reuse — 2026-12-08

v7 is an additive implementation optimization of the same v6 protocol: it
reuses the producer fingerprint inside a process and the reviewed
threads-1-to-2 candidate across the two thread scenarios, with unchanged
scenarios, thresholds, gates and arm accounting. It has its own frozen seeds
(native 9113207/10113207) and design ID, so it is a fresh experiment and not
comparable sample-for-sample to v6. The v6 module and readback are untouched;
the CLI default remains v5.

Three Ubuntu executions of the frozen design all met their controls and caught
25 of 25 rejections with 0 misses and 0 unclear observations. Setup-inclusive
allocated reductions were **-6.96%, 20.71% and 8.13%** (median 8.13%), all below
the unchanged 30% target. The repeats assess variance on a loaded shared host;
they do not supersede the first run. Measured preparation did fall: holdout
parent scenario setup dropped from about 29.2s in v6 to about 4.3s, and
selected-only baseline preparation from about 3.4s to 1.3-2.5s. Common
preparation is charged to every sample of both arms, so reducing it keeps the
absolute gap but shrinks the denominator and can raise the percentage; the noisy
runs could not show that reliably. Arm-process first-run cost and executed
branches still dominate. No review records were supplied, so strict H2 remains
unsupported and full retesting remains the default. See [the Ubuntu v7
record](results/2026-12-08-t10-v7-linux.txt).

## Historical v5 native results — 2026-12-07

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

See [the full execution record](results/2026-12-07-t10-v5-native.txt) for per-scenario costs,
commands, raw timing samples, provenance, power records and remaining work.
Different prefix/length schedules and scenario counts prevent a causal v4/v5
whole-campaign speedup claim. Compare v5 with its own full-retesting arm.

## Historical v4 native results — 2026-12-07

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

See [the full execution record](results/2026-12-07-t10-v4-native.txt) for commands, per-scenario
costs, integrity IDs, power observations and remaining work. Whole-campaign
timing is v4 against its own full-retesting arm; different prefixes prevent a
causal v3/v4 whole-campaign speedup claim.

## Historical v3 native results — 2026-12-07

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

See [the full execution record](results/2026-12-07-t10-v3-native.txt) for commands, timing samples,
integrity identifiers, power observations and remaining work. V2 and v3 use
different reserved prefixes; the measured cost comparison is v3 versus its own
full-retesting arm, not a causal latency comparison between protocol versions.

## Frozen changes and failures

The campaign writes `design.json` and `holdout-reservation.json` **before any
development observations**. The reservation binds source identity, holdout
inputs, interventions and supplied review costs. After development, `freeze.json`
binds its summary and that reservation. Each trial checks source/design/reservation
stability; drift aborts without a completed result. Plans are computed before
either arm observes outcomes, using dependency measurements, never oracle labels.

| Split | Interventions |
|---|---|
| Development | Unchanged control; render option; coherent value shift; invalid original observation seal |
| Holdout | Reversible cache layout roundtrip; K/V swap; layer swap; truncated payload; fresh CPU thread transition; unknown dependency field; deliberately omitted head-swap dependency; corrupted cache across the thread transition |

Intervention names are disjoint across splits; primitive fault mechanisms can
be shared. The new runtime-corruption control combines a known value shift with
a thread change. Prefixes are also
distinct: 32 development / 64 holdout, separate fixed seeds, lengths
1/2/8/16/32/64/128/256/2/8/32/128, four continuation tokens and a boundary case every eighth input.
The lower one-token frequency preserves fresh prefixes in the finite vocabulary.
The fault target is the final numerical case, never the first mandatory smoke.
There are five paired timing repetitions plus one retained warmup per scenario,
with alternating full-first/selected-first execution.

These are **reserved realizations of known synthetic failure mechanisms**.
Several primitives were used in T08. They are unseen by this campaign's development
runs, not independently blinded or previously unknown faults. An independent
operator's frozen natural-change set remains necessary for that stronger claim.
Do not tune on holdout; revisions need a new protocol/version and fresh inputs.

V5 uses seeds 5113207/7113207 and excludes prior v2/v3/v4 native and v4 mechanics
prefixes. Separate mechanics seeds 5413207/7413207 also exclude default native
v5 inputs. The reviewed coverage contract still binds exact tests to measured
inputs, reconciles known report conflicts with full fresh testing, and retains
unknown coverage for unregistered fields. See SELECTION-COVERAGE.md.

For threads 1 to 2, a versioned directional contract binds full source/destination
fingerprints and execution profiles. Only the intra-op thread count may differ.
Every test runs freshly using existing transition preflight and the numerical
engine. A further corruption control verifies rejection under that transition.
See SELECTION-RUNTIME.md; strict identity and T07 admission remain unchanged.

The CPU FP32 seed-42 model retains provisional limits: centered error 0.0001,
KL 0.0000001, exact top-1 and three repeated clean controls. Both arms use existing
T08 `probe`, safe artifact IO and the shared continuation engine. Both inspect
the same candidate and actual manifest/producer/payload bytes before and after
execution. The full baseline executes every test freshly with configuration
hashing and record persistence. Selection executes its frozen subset and retains
unchanged original provenance for inherited observations.

## Detection decision

Each comparison reports full rejections, matching selected rejections, missed
rejections, disagreements, false rejections, missing/unclear tests and unresolved
dependency coverage. Per-scenario counts and unique test IDs are retained;
repeated observations are not independent failures.

- A full rejection is caught only by a selected rejection of the same test.
  Selected inconclusive or missing results are misses, not detections.
- Matching inconclusive results still fail. Equal labels alone are insufficient.
- Unknown coverage triggers full fallback. `full_fallback_verified` can record
  matching complete outcomes, but unresolved coverage still fails acceptance.
- **Every holdout scenario counts**, including the deliberately omitted dependency.
  It is not removed from the denominator or the final decision.
- Expected negative/unclear controls have a separate diagnostic label. Correctly
  producing an expected inconclusive result does not establish success.
- No observed full-suite rejections means no positive detection evidence.

V2 exposed a miss under observer omission; v3 used unknown-coverage fallback.
V4/v5 require a valid reference contract and reconciled full fresh retests with
matching rejections. The unknown-field control retains unknown coverage and still
fails acceptance. V5 replaces the thread-change identity-only stop with fresh
directional numerical evidence, including a corrupted-state control. No numerical
threshold or overall failure criterion is relaxed. Unsupported transitions cannot
use this rule; reverse/transitive compatibility is never inferred.

Comparison records declare `full-retest-comparison.v2`. Snapshot, catalog,
observation and plan formats retain `selection.v1`; their wire formats are unchanged.
Runtime validation checks exact fields, versions, content IDs, dependencies,
original run IDs/timestamps and result bindings. Only original qualified records
with unchanged reviewed dependencies can be inherited. Unknown or malformed scope
forces retesting. No A-to-C result is inferred from A-to-B plus B-to-C.

## Setup-inclusive cost

`setup.json` records actual wall/CPU nanoseconds for common startup (including
model construction and fingerprinting), per-split fixture preparation, selected
catalog/original-baseline creation and persistence, and scenario preparation.
Each arm also pays its own warmups. Initial full-suite observations needed for
inheritance are charged **only to selection**, never treated as free evidence.
Common preparation is charged equally to both arms. This clock begins inside
`run_campaign`, after interpreter startup and module imports; those are outside
the strategy totals. Whole-process experiment elapsed time is recorded separately.

Branch timings include inspection, probes, observation construction and exclusive
output persistence with fsync. Selection also pays planning, inheritance validation
and bundle persistence. Both outputs are retained and checked against each trial.
Separate oracle comparison and research summary bookkeeping are measurement
overhead excluded from both strategies.

Each v6 sample represents **one eight-change holdout campaign**:

`cost = common parent setup + parent scenario preparation + warmup arm process
      + measured arm process + selected-only baseline preparation
      + recorded operator review`

Setup is charged once in **each** of the five samples. Five timing repetitions do
not become 40 changes over which to spread setup. All scenarios are independent
changes from the fixed baseline, not a sequential upgrade chain. Raw per-family
wall/CPU samples, median, p95, paired campaign deltas and signed aggregate savings
are retained. Negative savings stay negative. H2 additionally requires at least
30% aggregate wall reduction and positive savings in every paired repetition.
Historical v5 used one process for both arms and a shared setup charge.

Manual review time cannot be inferred. V6 accepts completed
`operator-review-record.v1` files via `--full-review-record` and
`--selected-review-record`; v5 retains `--full-review-seconds` and
`--selected-review-seconds`. These are operator declarations, not program-measured
time. Omission means **unknown**, not zero, and blocks a positive savings claim.
Do not invent durations. Shared preinstalled Python/package/model download costs,
general engineering time and development/oracle research costs are outside this
software-run model; it does not establish total ownership cost.

V6 holdout arms execute sequentially in separate worker processes, each paying its
own interpreter/model/identity setup. Per-arm memory is the worker process
lifetime resident peak, not a population bound. OS page cache, CPU frequency state
and other machine-level correlation between sequential workers remain. No
population risk or general speedup claim follows from this synthetic matrix.

## Run and inspect

Use the accepted Windows CPU environment and a fresh output directory:

```powershell
.\.venv-lock-check-t04\Scripts\python.exe scripts/check.py
.\.venv-lock-check-t04\Scripts\python.exe scripts/run_selection_study.py --version v6 --out .check-runs/t10-v6-native --lock locks/windows-cp312-amd64.txt
.\.venv-lock-check-t04\Scripts\python.exe scripts/run_selection_study.py --read .check-runs/t10-v6-native
```

For v6, record real operator review sessions with `python -m stateabi.review`
and append `--full-review-record` and `--selected-review-record` only when both
are complete. Historical v5 runs use `--version v5` (the default) and recorded
seconds. The run returns
**1** for misses, unclear outcomes, unknown setup costs, failed controls or
insufficient savings, even when a completed negative experiment is preserved.
Exit **0** requires both controls and the strict H2 gate. Exceptions/incomplete
runs also fail. `--read` exit 0 means successful integrity/semantic validation,
not H2 success; inspect `h2.h2_supported_in_study`.

`COMPLETE.json` is written last. Readback verifies the registered JSON evidence set/hashes,
provenance, plans, full/selected observations, timed outputs, holdout reservation,
setup accounting and recomputed summaries. Rehashing an edited success summary
cannot hide a miss. This is trusted-local integrity, not authentication against
an operator rewriting all evidence.

The low-level selector CLI uses caller-asserted snapshots, without byte measurement.
It requires explicit opt-in for unmeasured research plans; schema export remains:

```powershell
python -m stateabi.selection --schema --out .check-runs/selection-v1.schema.json
python -m stateabi.selection --allow-unmeasured-research --request .check-runs/selection-request.json --out .check-runs/selection-plan.json
```

Its exit 0 means export/planning succeeded, never qualification. Outputs are local,
bounded and create-once. No automatic deployment enforcement follows any result.

## Remaining acceptance

The v6 native cold-process campaign and semantic readback are complete. Fresh
directional evidence addresses the exact reference thread-change control;
other runtime upgrades need separately reviewed contracts and tests. Unknown
dependencies still fail coverage. Full retesting remains the default. The v6
reduction was 24.601% before unknown review effort, so even zero review time would
not meet the unchanged 30% target; isolated per-arm peaks were effectively equal.
Independent semantic dependency review, natural changes with multiple targets,
recorded operator effort and stronger savings evidence remain necessary.
Real-model selection, production engines, broader platforms and T11 remain
outside this result.

The separate selection_campaign.py workflow and its earlier three-scenario
measurements remain legacy research evidence. They do not use this v5/v6
runtime/coverage contract or satisfy the strict v2/v3/v4/v5/v6 acceptance
criteria. Do not relabel them as current validation. Any further observer/selector
revision needs a new frozen study and fresh inputs, with all negative results retained.
