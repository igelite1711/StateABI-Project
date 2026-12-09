# T10 delivery review — 2026-12-08

## Windows v8 follow-up — 2026-12-09

The new Windows CPU comparison measured **27.154% allocated software savings**: 626.227 s full versus 456.181 s selected. This does not meet the unchanged 30% software target. Selection caught all 25 rejection observations, with zero misses, false rejections or unclear observations. Human review remains unmeasured and five deliberate unknown-dependency trials remain unresolved; **H2 is unsupported and full retesting remains the default**.

The later owner request authorized a new optimization experiment after the historical v7 closeout. This adds v8 evidence without rewriting the earlier decision, design or result. T10 remains delivered/evaluated with the stronger H2 gate unsupported. T11 execution and T12 customer/legal gates are unchanged.

See [v8 protocol](SELECTION-V8.md) and [actual run](results/2026-12-09-t10-v8-native.txt).

## Native v6 assessment

At integration time the copy guard found a newer completed v6 campaign and its
implementation. That work was preserved. The latest assessment uses the v6
semantic reader, covering all 272 registered evidence files, instead of treating
the earlier v5 result as current. The v6 record reports 25/25 caught rejection
observations, zero misses/false rejections/inconclusive observations, and five
unknown-field fallback trials. Its setup-inclusive aggregate software totals are
1230.0995314 s full and 927.4723846 s selected: **24.600789% savings**, below 30%.
Human review effort remains unknown. Separate process peak medians were
487.64 MiB full and 488.71 MiB selected; no memory saving was observed.

V6 uses fresh holdout arm processes and a newly frozen seed/length schedule.
Its timings are compared against its own full-retesting arm, not interpreted as
a causal speedup over v5. Power/standby state was not recorded for v6. See
[the retained v6 execution record](results/2026-12-08-t10-v6-native.txt).
This integration revalidates that completed campaign; it does not claim to have
executed a new v6 benchmark. The immutable new assessment records the actual
v6 result/marker hashes; the v5 assessment is retained separately.

## Ubuntu v6 result — 2026-12-08

A second v6 campaign ran natively on the accepted Ubuntu x86_64 CPython 3.12
lock. It completed with controls met and caught 25 of 25 rejection observations
with zero misses, zero false rejections and zero unclear observations; the
unregistered field still leaves five unknown dependency trials.
Allocated setup-inclusive walls were 407.953s full and 337.011s selected, a
**17.39%** aggregate software reduction and faster in every paired sample, but
below the unchanged 30% target. Per-arm process peaks were 267.40 MiB full and 271.40 MiB
selected; no memory saving was observed. Review effort remains unmeasured and
excluded. H2 remains unsupported and full retesting remains the default. This is
a separate host/target result, not a reuse of Windows evidence and not a causal
Windows-versus-Ubuntu comparison. See
[the Ubuntu v6 execution record](results/2026-12-08-t10-v6-linux.txt).

## Ubuntu v7 identity-reuse result and T10 closure — 2026-12-08

v7 was an additive implementation optimization of the same v6 protocol with its
own frozen seeds and design ID: identity measurements are reused inside each
process. It is a fresh experiment, not comparable sample-for-sample to v6, and
the v6 module and readback remain untouched. Three Ubuntu executions completed
with controls met and 25 of 25 rejections caught, 0 misses and 0 unclear
observations. Their setup-inclusive allocated reductions were **-6.96%, 20.71%
and 8.13%** (median 8.13%), all below the unchanged 30% target. Review records
were again absent, so H2 remains unsupported. The same design's spread shows the
shared-host measurement is noisy; no run may be cherry-picked.

The owner decided to **close T10 with the negative H2 result** rather than spend
further runs on this workload. The 30% target, the qualification rules and the
full-retesting default are unchanged. See
[the Ubuntu v7 execution record](results/2026-12-08-t10-v7-linux.txt).

## Earlier v5 delivery evidence (historical)

The experimental selector is implemented and evaluated against full retesting.
This closes the blueprint's T10 delivery work for the tested reference scope;
it does **not** meet the stronger H2 savings/coverage gate. Keep full retesting
as the default. The 30% target and qualification rules are unchanged.

| Requirement | Observed evidence | Limit |
|---|---|---|
| AT-11: unknown runtime dependency triggers full retesting | Five of five unknown-field trials used verified full fallback | Dependency coverage stays unresolved; fallback is not compatibility evidence |
| AT-12: selected/full holdout comparison records misses and time | 25 of 25 rejection observations caught, zero misses; timings retained | Repeated synthetic faults, not 25 independent production failures |
| H2: complete coverage and meaningful total savings | Unsupported; 12.9866669% software wall reduction | Below 30%; human review costs unknown; five unknown-field trials |

The completed v5 campaign used 32 development and 64 holdout numerical cases,
plus rendering, in 72 paired trials (12 warmups, 60 measured). It recorded zero
false rejections and zero inconclusive observations. For the exact reference
CPU FP32 one-to-two-thread change, both arms ran all affected tests freshly;
the changed-runtime corruption control caught all five measured rejections.
This does not validate arbitrary package, kernel, device or reverse transitions.

Setup-inclusive wall medians were 167.3836287 s full and 145.7633318 s selected.
Aggregate times were 838.1506892 s and 729.3028511 s. Software setup was measured
once, not independently repeated as a cold process each time. Do not describe
these figures as production latency, independent cold-start distributions or
total engineering savings. The separate 58.498% fingerprint component reduction
does not imply that much whole-campaign improvement.

## Retained evidence

- Campaign: `.check-runs/t10-v5-native-20261207-ac-retry2`.
- `result.json` SHA-256: `32fc8d02165ed4dba05e7df3193371fa7fac1b3f6c4d60210fb80a33ce166d3f`.
- `COMPLETE.json` SHA-256: `f7d1c3fdbd34464efa7a3fc63365e844c51d6a993457fe4288476c9389b33b40`.
- [Actual native run and exclusions](results/2026-12-07-t10-v5-native.txt).
- [Runtime rule](SELECTION-RUNTIME.md), [coverage contract](SELECTION-COVERAGE.md),
  [selection protocol](SELECTION.md).

The closeout tool calls the appropriate existing v5/v6 semantic campaign reader, which recomputes
plans, outcomes, provenance and cost gates, and checks the two top-level evidence
hashes before and after reading. It preserves H2=false in the new assessment.
No campaign record is edited. This review does not rerun the 72 pairs: this
change adds a review script, tests and documentation without changing the
selection implementation, runtime lock, thresholds or model inputs.

## Still needed

Broader natural changes and models, independent runtime implementations,
reviewed dependency semantics, measured preparation/review effort and a new
predeclared comparison are needed before changing the default. The owner has
deferred broader GPT-2 selection work until this T10–T12 review. Neither this
closeout nor the existing local multitarget experiment supplies that evidence.
