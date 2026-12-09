# Selection v8: less repeated work, unchanged conservative fallback

V8 is an additive experiment for the tiny reference CPU FP32 model. The earlier
v7 identity-reuse implementation and Ubuntu records are preserved. This new
experiment uses different holdout inputs and is compared with its own optimized
full-retesting arm. Differences from older runs are not causal speedup estimates.

## Implemented behavior

- Validate shared catalog/snapshot context once for a bounded batch, while still
  validating every observation's seal and scope. Caller-owned inputs cannot mutate
  the validated result; duplicate/completeness checks remain at their existing boundary.
- Memoize at most 256 immutable synthetic input recipes per process. Return fresh
  cases; do not cache model output, byte witnesses, installed-file digests or evidence.
  This removes repeated expansion of all older prefix-exclusion pools. Cold workers
  start without this cache and pay the generation cost they actually execute.
- The full arm does not build an unused selection plan. The selected arm pays for
  its plans, required baseline observations, dependency discovery and fallback work.
- Under `reference.study.probe.v3`, execute all clean controls first. Once a candidate
  has a confirmed numerical failure, stop its remaining continuation steps. Record
  `stopped_after_failure` and `uncompared_steps`; partial rejection is not positive
  proof of a complete import. Never stop the entire required suite at its first failure.
  Qualified cases still need every expected step. Both arms use this same rule.
- Reuse producer and the reviewed one-to-two-thread candidate identities only within
  the measured batch. Fresh installed-byte scans close each batch and bind the original
  scope; drift prevents completion. The same thread setting is restored even on error.
  Closing parent scans are included in common-fixture cost; closing worker scans are
  inside process elapsed time. This is trusted-local checking, not hostile-host attestation.

The ordinary assurance API defaults to the previous complete trace behavior.
The opt-in `stop_on_failure` flag requires a real boolean. New readback checks
reject altered counters, omitted clean controls, incomplete positive traces,
false full-import claims and mismatched identity scopes. Policies, package/schema
versions, dependency locks and artifact formats are unchanged.

## Frozen population and cost

Native seeds are 12113207 (32 development cases) and 14113207 (64 holdout cases).
Mechanics seeds are 13113207/15113207 for a separate 2/2 preliminary pool. Prefixes
exclude all earlier native/default and relevant mechanics pools; development and
holdout are disjoint. Boundary frequency, length schedule, all eight holdout fault
families, centered 1e-4 / KL 1e-7 limits and exact top-1 gate are unchanged from v6.

One warmup and five measured samples per arm use 12 fresh holdout processes, with
alternating full-first/selected-first order. Each sample's primary allocated cost is:

`common parent startup + holdout fixtures + holdout scenario preparation + arm warmup process + measured arm process + supplied arm review time`

The selected arm additionally pays its baseline preparation. Common setup and
warmup are measured once and charged to every sample, exactly as in v6. These
allocated totals are not the campaign's directly elapsed wall time or production
inference latency. The final record reports both separately. Five measurements
do not provide precise tail estimates or independent fault-population evidence.

The 30% target, no-missed-failure requirement, full fallback for unknown dependencies,
and requirement for actual operator review records remain. Missing review is unknown,
never zero. Five deliberate unknown-field trials keep H2 unsupported even if the
software-only arithmetic meets its target.

## Reproduction

Use the accepted native lock/interpreter and a new local output directory:

```text
python -m pytest -q
python -m stateabi demo
python scripts/run_selection_study.py --version v8 --out .check-runs/my-v8 --lock locks/windows-cp312-amd64.txt
python scripts/run_selection_study.py --read .check-runs/my-v8
```

Use the matching Linux lock only for a separate native Linux experiment. This task
does not provide Ubuntu v8 measurements. A completed campaign with H2 unsupported
returns exit 1; readback success returns 0. Check `COMPLETE.json` and the semantic
reader rather than treating exit 1 alone as a crash. Optional paired review records
must be real completed operator records, not estimates or automated-agent time.

The recorded run used an immutable local source copy under
`.check-runs/v8-capsule-20261209/project` with `PYTHONPATH` set to that copy's `src`.
Raw artifacts and timing records remain under `.check-runs/t10-v8-native-20261209`.
Documentation changes afterward have a new source identity; old evidence is not
automatically qualification for the edited tree.

## Remaining work

Required fixture/witness preparation is still eager and charged. Selected-only lazy
fixture preparation would need a new provenance design and frozen comparison.
Measure real operator review, review natural dependency classes, add representative
workloads and an independent implementation before broadening claims. Any larger
precision study or different workload needs a new declared design and fresh holdout;
do not rerun this design until a preferred percentage appears. Native serving engines,
GPU work, customer interviews and licensing/IP review are separate open tasks.

## Actual Windows result — 2026-12-09

The new Windows CPU comparison measured **27.154% allocated software savings**: 626.227 s full versus 456.181 s selected. This does not meet the unchanged 30% software target. Selection caught all 25 rejection observations, with zero misses, false rejections or unclear observations. Human review remains unmeasured and five deliberate unknown-dependency trials remain unresolved; **H2 is unsupported and full retesting remains the default**.

The new case-local early-stop rule saved no candidate suffix steps in this native holdout: the frozen fault target is `holdout.063`, a one-step boundary case. Its reduction in executed steps for longer cases is demonstrated by unit and separate mechanics checks, not by these native speed numbers. The workload was not changed after observing this limitation.

The Windows suite passed **720 tests, with 21 skips and 42 subtests, in 135.54 s**; the demo met all four expected outcomes. The 21 skips cover 15 opt-in GPT-2 tests, five Linux-specific tests and one Windows directory-symlink test. No new GPT-2, Ubuntu, GPU or native serving-engine result is claimed. See [the complete record](results/2026-12-09-t10-v8-native.txt).
