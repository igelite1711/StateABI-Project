# T10 v4: dependency coverage and validation performance

This document preserves the v4 coverage design and results. The current
[v5 runtime extension](SELECTION-RUNTIME.md) retains these coverage checks and
adds fresh numerical evidence for one exact CPU thread transition. V4's recorded
inconclusive outcomes remain historical; they are not rewritten as passes.

V3 prevented the known hidden-file miss, but it conflated a false advisory report
about a measured dependency with an actually unknown dependency. Its generic
catalog validator also checked set consistency without proving that a test was
mapped to its own input. A wrong but internally consistent mapping could evade
that structural check. V4 adds an executable contract for the reviewed reference
consumer and preserves a conservative full retest on report disagreements.

## Reviewed reference contract

The runner's immutable input bindings supply each case descriptor and artifact
path. Execution now checks the actual case against that same owned descriptor
before obtaining its path. `selection_coverage.audit_coverage` verifies:

- Exact numerical/render test membership and definitions.
- The shared model, runtime, code, policy, device, execution and trust fields.
- Each numerical test's own artifact/case dependency, plus the shared coverage
  field; the render test's render dependency and shared coverage field.
- The designated smoke test and the three measured artifact filenames.
- Exact measured field membership and a recorded consumer/source identity.

A resealed catalog with wrong input assignments, missing dependencies, unrelated
definitions or changed smoke rules cannot claim complete coverage. A new original
baseline must have an uncontested, complete contract; an invalid baseline aborts.
Changing a known report field, or omitting it from the advisory report, can be
reconciled against the independently retained measurement only when this contract
is valid. The conflicts remain in the record and change a dependency shared by
every test, forcing a fresh full retest. The runner does not promote those
conflicted candidate observations into a reusable baseline automatically.

An extra unregistered report field is still unknown. It retains the unknown marker
and forces full retesting with incomplete coverage. An actual unmeasured field,
bad catalog or missing input also cannot support inheritance. In particular, the
deliberately unknown-field holdout remains a negative acceptance control. No
numerical outcome is used to decide that a dependency is covered.

The new `selection-input-guard.v2` carries a `selection-reference-coverage.v1`
registry/audit. Readback reconstructs the audit, reconciled conflicts, effective
snapshot, catalog binding, plans and observations. V2/v3 campaign readback and
their original guard behavior remain supported. These are unsigned local research
records, not T07 qualification or a proof of all possible Python/host effects.

## Performance and runtime inventory

Public record operations still validate their inputs. Within an operation, shared
catalog/snapshot data is validated and owned once, instead of revalidating the
whole catalog for every observation. Batch observation creation preserves the
same wire IDs and original provenance as individual creation. Every record seal,
result binding, definition and dependency value remains checked.

Runtime identity now parses installed wheel RECORD membership directly. The
metadata library's previous file enumeration performed existence probes for all
wheel entries and could silently omit a missing file. Every declared executable
entry must now be available; wheel claims do not replace actual byte hashing.
The membership text is also bound into the versioned runtime identity. Executable
members escaping the environment are rejected. Runtime identity uses
`windows-cpython-installed-runtime-v2`; old identity-dependent artifacts/reports
are not silently treated as current qualification evidence.

Every new runtime inspection hashes actual bytes afresh. Within that single
quiescent scan, duplicate paths (such as a DLL appearing in both the wheel list
and the loaded-image list) reuse the already measured digest after checking file
identity, size and timestamps for drift. This cache never survives a scan.
Same-size edits with restored modification times between scans are rehashed.
This is not an adversarial in-place change-and-restore defense. Source/model/
runtime checks before and after each timed arm remain enabled for both methods.

## Frozen experiment

The native script now runs `selection-reference-study.v4`: 32 development and
64 holdout numerical cases, plus rendering, with the original four development
and seven holdout interventions. It retains one warmup and five measured paired
repetitions per scenario, alternating execution order. All previous numerical
limits, model seed 42, negative controls, setup charges and the 30% cost target
remain. Truly unknown coverage, any missed rejection and inconclusive results
still fail the overall acceptance gate. Unknown manual review costs are not zero.

Native seeds are 2113207/4113207. All default v2 and v3 prefixes are excluded.
Development/holdout inputs remain disjoint. V4 caps each split at 64 cases to keep
distinct short-prefix generation within the reference vocabulary. Reduced unit
mechanics use a separate 2/2 pool with seeds 2413207/4413207, excluding the default
native v4 pool as well. The full native holdout is not numerically exercised by
those mechanics tests. Fault operators are still known synthetic mechanisms,
not independently blinded natural changes.

The observer-omission control must now show five reconciled full retests, matching
rejections and zero misses under the valid reference contract. Unknown-field
trials must still report unknown coverage and execute all tests. The thread-change
control remains inconclusive under the identity rules; it is not relabelled a
pass. Original T07 fresh-only admission and the five metadata schemas are unchanged.

The full default native v4 campaign and semantic readback are complete. Actual
execution, component timings, test counts and remaining work are recorded in
[the execution record](results/2026-12-07-t10-v4-native.txt). The five known-report conflicts were
reconciled and fully retested; five unregistered-field trials remain unknown.
All 20 rejection observations were caught; strict H2 remains unsupported.
The old snapshots-only CLI and older selection_campaign
workflow remain unmeasured research helpers, without this coverage guarantee.

## Remaining limits

Wheel RECORD covers declared members; it does not discover arbitrary unlisted
code, dynamic imports or data-file dependencies. Those require explicit scope
review and measurement before any inheritance claim.

This is a reviewed contract for this pinned reference consumer, not automatic
discovery of arbitrary semantic dependencies. New inputs/consumer behavior need
an updated, reviewed contract and fresh evaluation. Unregistered dependencies
must remain fail-closed until measured and justified. A compromised host can
falsify unsigned records; file quiescence and trusted local execution are required.
Independent natural changes, measured operator effort, independent cold-process
and per-arm resource measurements, real-model selection and actual serving-engine
integration remain necessary before broader claims.
