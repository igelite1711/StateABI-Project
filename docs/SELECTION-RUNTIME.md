# T10 v5: fresh runtime-transition evidence and bounded-buffer hashing

V6 retains this transition rule and detection protocol, but executes each holdout
arm in a fresh worker process and measures per-arm process lifetime peaks. See
[the v6 execution record](results/2026-12-08-t10-v6-native.txt). The transition
contract below is unchanged.

V4's thread-change control stopped at strict identity comparison, producing 320
inconclusive observations without running the numerical comparison. V5 integrates
the existing directional transition preflight with the reference batch probe.
The ordinary T05/T06/T07 identity gate remains strict; it is not relaxed.

## Exact supported transition

The closed rule `reference-cpu-fp32-threads-1-to-2.v1` supports only the reference
CPU FP32 model changing from one to two intra-op threads. Both full measured
fingerprints and their execution profiles are retained. The profiles must hash
to the fingerprints, differ only in that thread count, and all other fingerprint
fields must remain equal. Different binaries, locks, devices, model semantics,
precision, settings or the reverse direction cannot use this rule.

The `reference-thread-transition.v1` record binds source, destination, exact
policy and the reviewed change. It carries the existing `reference-transition.v1`
preflight contract. Manifest/producer binding, prefix, geometry, payload integrity
and actual tensor loading are checked before the shared continuation engine runs.
Repeated clean controls, complete comparisons, cache-use counters, full-logit
metrics and existing numerical limits remain mandatory. A passing label without
complete numerical evidence cannot qualify this research observation.

The transition ID changes the shared state-contract dependency. Every test runs
freshly; no prior result is inherited for either runtime-change scenario. Both
arms independently remeasure identity and artifact bytes before and after their
work. Persistent drift aborts. Readback reconstructs the pair/profile contract,
checks scope and fresh coverage, and verifies positive-result counters/metrics.
No A-to-C, reverse-direction or future-input qualification is inferred. These
unsigned local records remain research evidence, outside T07 admission.

## Performance changes

File hashing uses a bounded reusable buffer sized to small files, avoiding a
large temporary read allocation for every small source file. Actual bytes are
still read freshly on every scan, with the same open-file, length and drift
checks. No digest cache survives an inspection. Runtime identity content remains
`windows-cpython-installed-runtime-v2`. Source identity changes with this revision.

Scenario setup now uses the candidate fingerprint it has just measured instead
of immediately repeating the same scan. The initial input measurement is tied
to that identity; both before/after scans in each timed branch are retained.
Both strategies receive the same optimization and actual setup charges.

Threaded hashing was investigated locally; the simpler bounded-buffer serial
path was retained. Diagnostic timings are not the final paired performance claim.

## Frozen full comparison

`selection-reference-study.v5` uses 32 development and 64 holdout numerical cases,
plus rendering. It retains all prior controls, with thread-change results now
determined by fresh directional numerical tests. An additional
`thread_change_fault` control supplies a coherently corrupted source cache to the
changed runtime; it must reject the final numerical target. This is a known
synthetic corruption combined with a runtime change, not an independent natural
failure. Four development and eight holdout scenarios produce 72 paired trials:
12 warmups and 60 measured pairs, with alternating order and five repetitions.

Native seeds are 5113207/7113207. Mechanics seeds are 5413207/7413207 with a separate
2/2 pool. Default v2/v3/v4 native prefixes and v4 mechanics prefixes are excluded;
new development, holdout and mechanics pools are disjoint. The finite 64-token
vocabulary has too few unused one-token prefixes for the old length schedule.
V5 uses the fixed schedule 1/2/8/16/32/64/128/256/2/8/32/128, preserving one-token
coverage while reducing its frequency. Limits, seed-42 model, four-token ordinary
continuations, boundary every eighth input and three clean repeats are unchanged.
The eight-change cost sample includes the new corruption control and all setup.

Unknown-field coverage still forces full fallback and fails acceptance. Any miss,
inconclusive observation or disagreement still fails. The cost target remains
30%, with positive savings in every repetition and measured review costs required.
Absent human review times remain unknown. Earlier v2/v3/v4 records keep their
original designs and verdicts; the current reader supports each version.

The full native v6 cold-process campaign and semantic readback are complete.
The v6 run kept this detection protocol, caught 25 of 25 rejection observations
with 0 misses and 0 inconclusive observations, and recorded 24.601% setup-inclusive
software savings before unknown review effort. Isolated process peaks were
effectively equal, so no memory saving was observed. Final observations, exact
commands, peaks and remaining work are recorded in
[the v6 execution record](results/2026-12-08-t10-v6-native.txt). The historical
[v5 execution record](results/2026-12-07-t10-v5-native.txt) retains its 12.987%
result and component measurements.

## Remaining scope

This addresses the specific thread-change uncertainty in the reference campaign.
Other runtime upgrades require separate reviewed directional contracts and fresh
evidence. General dependency completeness, unknown fields, operator effort,
independent natural changes, real-model selection and actual serving engines
remain open. Cold-process/per-arm measurement is now implemented for the local
reference campaign, but it is not an independent host study. Trusted quiescent
files are required; this is not hostile-host attestation or production
authorization.
