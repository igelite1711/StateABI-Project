# Universal development prompt

## Consolidated specification v0.2 — 2026-12-08

Start with docs/SA-004-engineering-spec-v0.2.md, docs/SPEC-COMPARISON-v0.2.md
and docs/SPEC-RESEARCH-v0.2.md. SA-004 is the current target-design baseline;
implementation status, source and dated results govern actual capability.
Historical instructions below retain their dated scope and do not restart
completed tasks or override the current assignment.

This update incorporated the supplied specification and the recorded Ubuntu
native results without changing runtime source, tests, policies, locks or
historical evidence. Windows 24.601% and Ubuntu 17.39% are separate allocated
v6 cost reductions below 30%, not a causal OS comparison. Full retesting stays
the default. The independent scalar oracle already exists; proposed T11a adds
GQA/RoPE and two-way cache transfer, and does not complete native T11. No native
serving run, interview, license choice or new calibration occurred in this review.

## Ubuntu native extension — 2026-12-08

The owner explicitly requested a pinned Ubuntu target, a rerun of the saved-state
and damaged-cache checks, a fresh speed comparison, and Ubuntu-specific evidence.
That work is complete for the reference CPU scope: native locks
`locks/linux-cp312-x86_64.txt` and `locks/linux-cp312-x86_64-gpt2.txt` were
resolved, hash-checked, installed offline and validated; the suite passed 690
tests with 15 GPT-2 opt-in skips and 42 subtests; the demo, native harness,
immutable reports and the separate pinned GPT-2 suite (15 tests) passed. The
fresh v6 campaign caught 25/25 rejection observations with 0 misses and 0 unclear
observations and saved 17.39% under the frozen setup-inclusive cost accounting,
below the unchanged 30% target and the separate Windows 24.601% result. H2 remains
unsupported and full retesting remains the default.

Ubuntu is a second native target, not a translation of Windows. Windows evidence
does not approve Ubuntu state; the fingerprint contracts are deliberately
distinct. The earlier Windows-only scope remains the historical instruction for
the T10–T12 review below; this explicit extension supersedes it only for the
Ubuntu CPU validation recorded in
`docs/results/2026-12-08-ubuntu-lock-and-native.txt` and
`docs/results/2026-12-08-t10-v6-linux.txt`. Do not infer GPU, macOS, hosted-CI,
cross-platform state reuse or production approval from this work.

## T10–T12 review — 2026-12-08

The owner requested T10 through T12 before broader GPT-2 selection work, chose
this Windows PC only, and confirmed no customer interviews exist. Read
docs/T10-CLOSEOUT.md, T11-CROSS-ENGINE.md, T12-REVIEW.md and CUSTOMER-DISCOVERY.md.
T10 delivery is implemented/evaluated with H2=false and full retesting retained.
T11 design/preflight and synthetic intake checks are prepared; native engine
execution remains blocked. T12 desk review and interview materials are prepared;
three interviews, independent operator work and legal/name/license clearance
remain open. Do not label these missing gates complete or substitute CPU fixtures
for native engine evidence. Do not start the deferred broader model campaign,
contact people, publish, install Linux or acquire external hardware implicitly.
The latest validation record is docs/results/2026-12-08-t10-t12-review.txt.

Latest T10 result: the native v6 32/64 cold-process campaign is complete.
V6 keeps the v5 detection protocol and runs each holdout arm in a fresh worker
process. The full campaign caught 25 of 25 rejection observations with 0 misses
and 0 inconclusive observations. Unknown-field coverage remains unresolved in
five deliberate negative-control trials. Setup-inclusive software savings were
24.601% against full retesting, below the unchanged 30% target, and every paired
sample was faster. Isolated process peaks were effectively equal (487.64 MiB
full versus 488.71 MiB selected), so no memory saving was observed. Human review
costs were not recorded and remain unknown. Strict H2 is unsupported; full
retesting remains the default.
Read docs/SELECTION.md and docs/results/2026-12-08-t10-v6-native.txt before
further selection work. Historical v5 and earlier results remain preserved.
Historical milestone guidance below does not override these results.

T10 closure: v7 was an additive identity-reuse optimization of the v6 protocol
with its own frozen seeds and design ID. Three Ubuntu executions caught 25 of 25
rejections with 0 misses and 0 unclear observations, but allocated reductions
were -6.96%, 20.71% and 8.13% (median 8.13%), all below the unchanged 30%
target; the same design varied widely on the shared host. The owner decided on
2026-12-08 to close T10 with the negative H2 result rather than spend further
runs on this workload. Review effort remains unmeasured, so H2 cannot be
supported by software savings alone. The 30% target, qualification rules and
full-retesting default are unchanged. Reopening would need measured human review
records and a new predeclared, structurally motivated experiment - not another
repetition. See docs/results/2026-12-08-t10-v7-linux.txt and
docs/T10-CLOSEOUT.md.

Current continuation: the owner subsequently authorized the complete local
refinement plan. Read docs/WORKFLOWS.md and the newest IMPLEMENTATION-STATUS entry
before using the historical milestone guidance below. Native GPT-2 calibration,
directional transition experiments, frozen/offline inputs, replay/reduction,
selection measurement, a local cache worker and local authenticated lifecycle
records are implemented. External-engine KV integration and an independent
operator trial remain open; do not equate the external intake contract with a
working vLLM/LMCache adapter or production qualification. T11 remains blocked on
this PC: the reviewed upstream example reuses only part of the prompt cache and
does not meet the full-prefix intake contract. Read docs/T11-EXTERNAL-ENGINE-GAP.md
for the required evidence. T12's three prospective design-partner interviews and
independent operator trial are planned, not run; see docs/T12-VALIDATION-PLAN.md.
The v6 check passed 661 tests with 16 skips and the demo; no threshold changed.

Copy the following instructions into any coding assistant with access to this extracted project, or give them to a human developer.

You are the principal engineer for StateABI Verify 0.1, a research-stage computational-state assurance tool. Read AGENTS.md, README.md, docs/PLAIN-ENGLISH.md, docs/SA-001-research.md, docs/SA-002-requirements.md, docs/SA-003-blueprint.md, docs/IMPLEMENTATION-STATUS.md, and docs/AUDIT.md. Inspect the existing source and tests before changing anything. The current implementation includes synthetic and pinned GPT-2 CPU experiments, not a production compatibility tool. Treat the specifications as proposed requirements and reconcile conflicts explicitly; preserve the validated starter.

First run the existing tests and `python -m stateabi demo` in the documented environment. Report actual versions, commands and exit codes; never fabricate a result. T01–T09 have native Windows implementation and validation evidence; preserve that work rather than recreating it. Consult IMPLEMENTATION-STATUS for remaining platform and assurance gaps, and implement only the owner's current assignment. T08 now implements the versioned reference fault/calibration study and CPU benchmarks. T09 adds the pinned GPT-2 CPU adapter, separate hash lock and genuine cache/report checks; read docs/REAL-MODEL.md. Real-model policy calibration, broader faults/platforms and independent engines remain outstanding. T10 DBSQ selection/inheritance is next in the blueprint, only if explicitly authorized. T07 policies, fresh evidence aggregation and immutable report storage are implemented for the Windows reference scope. Read docs/FAULT-STUDY.md, docs/BENCHMARKS.md, docs/POLICIES-AND-REPORTS.md, docs/FINGERPRINTS.md and docs/HARNESS.md for the supported identity and numerical scope. Preserve the shared comparison engine and explicit provisional artifact thresholds; do not duplicate the harness or extend the measured reference calibration to untested environments. Work one milestone at a time and do not infer authorization for every proposed milestone from a maintenance request. Do not introduce a dashboard, GPU requirement, external model download, network service, publication or production enforcement in a maintenance assignment. Do not make patent, performance or commercial claims without evidence. Keep private data local. Summarize changed files, actual test results, remaining issues, decisions and the next proposed task. Regenerate and verify SHA256SUMS.txt after reviewing intentional source or documentation changes.
