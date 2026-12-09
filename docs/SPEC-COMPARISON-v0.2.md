# StateABI specification comparison and adoption decisions

Reviewed 2026-12-08. Companion to [SA-004 v0.2](SA-004-engineering-spec-v0.2.md).
This is a design review and documentation integration, not a new implementation
or benchmark. See the [research ledger](SPEC-RESEARCH-v0.2.md) for sources and
the [validation record](results/2026-12-08-spec-v0.2-review.txt) for actual checks.

## 1. Assessment

The supplied specification is a useful complementary proposal. It is stronger
than our original plan at describing a small independent-implementation
experiment, explicit adapter lifecycle, production-tool comparison and stopping
conditions. Our current project is substantially further along in measured
producer identity, policy-bound evidence, immutable readback, conservative
selection and actual negative performance findings. The appropriate result is
an evolutionary consolidation, not replacement of the working project.

The most valuable adoption is the tiny independently implemented CPU model.
Our project already has an independent Python binary64 scalar full-forward and
metric oracle for the default tiny model, including a shared-defect regression.
The proposed NumPy/Llama path extends that strength to GQA, RoPE and independent
bidirectional cache import/export. GPT-2's clean and cached paths still share
model logic. The new pair would still share weights and possibly low-level
numerical libraries, and cannot replace the native serving trial.

The largest danger is accidental compatibility inflation. The proposal changes
artifact names, tensor names/layout, state type, hash encoding, size limits,
models, numerical policy and CLI outcomes. Pasting those changes into schema
0.1 would make documentation contradict the tested product. SA-004 preserves
current contracts and puts deliberate extensions behind new profiles/versions.

## 2. What was compared

| Input | Provenance and review boundary |
|---|---|
| Supplied specification | `StateABI_Engineering_Spec_v0.1.md`, 24,773 bytes, SHA-256 `5054ad4bda37296992237826af0b36b8c370edbcf70378a01ce6eb5863c611cb`; treated as a proposal |
| Current local project | `D:\DEV\StateABI-Project`, 174 inventoried files before this documentation update; inventory SHA-256 `ae66fb0ebd2ab678fdac7f6e170b84ae4093b828fbfb6d31f050603a5e0f77d3` |
| Existing specifications | SA-001 research, SA-002 requirements, SA-003 blueprint, current status/decisions and specialist docs |
| Actual implementation | Schemas, canonical encoding, artifact loader, fingerprints, policies, numerical comparison, reports, CLI, selection/runtime checks and current locks |
| Native results | Windows records and newly supplied Ubuntu records present in the local tree; no Ubuntu process or excluded raw campaign replay in this review |
| External research | Primary documentation, selected source files, papers/abstracts and draft status; no external engine installation or comparative execution |

The newer Ubuntu work changed native measurement code and added Linux locks,
tests and records while this review was underway. The baseline was refreshed to
include it. Those files are preserved, not overwritten with the earlier
169-file Windows snapshot. Historical Windows results remain historical; they
are not a fresh Windows rerun of the Linux-extended tree.

## 3. Decision matrix

| Topic in supplied specification | Decision | Reason and incorporation |
|---|---|---|
| Local SDK/conformance runner, transport-neutral | Adopt | Gives a clear product boundary; S2-001/002/034 |
| Independent HF and NumPy tiny Llama | Adopt as next experiment | Strongest new test of independent semantics; T11a, S2-027/028; implemented and locally qualified 2026-12-09 |
| Replace reference/GPT-2 with Llama-only scope | Leave out | Discards working evidence without necessity; add a profile instead |
| Batch 1, full causal contiguous prefix, CPU first | Keep | Compatible initial boundary; preserve current model-specific positions |
| Universal post-RoPE KV | Refine | Valid only for a defined RoPE profile; incorrect for GPT-2 |
| Support FP32/FP16/BF16 | Stage | FP32 remains current; half precision requires separate dtype policies and calibration |
| 4096 prefix, 128 layers/heads, 512 dimension, 1 GiB payload | Defer | No measured resource/scope justification; current ceilings stay unchanged |
| Manifest plus `tensors.safetensors` | Do not paste | Current payload is `state.safetensors` and checked capture needs `producer.json` |
| `transformer.kv_prefix`, HSD/SHD and `layer.000.k/v` | Versioned extension only | Existing state type, 4-D B,H,T,D and `0.key/value` contract must remain readable |
| Bare digests and little-endian prefix token hashing | Leave out of current format | Changes every identity preimage; no demonstrated advantage over our frozen canonical contract |
| Canonical float model configuration | Refine | Define numeric projection and normalization explicitly; preserve existing hexadecimal configuration strings and decimal policy strings; hash metadata forbids floats/null |
| Simple runtime name/version/build ID | Strengthen with ours | Actual loaded files, lock, execution and device identity catch changes labels can miss |
| Different source/destination runtimes allowed | Adopt only in a separate pair contract | Preserve strict existing checked imports; bind both measured identities and direction |
| Explicit `describe/prefill/export/import/step/close` | Adopt facade design | Retain current APIs, specify ownership, errors and lifecycle first |
| Import must reuse cached work | Keep and extend | Preserve counters/boundaries; add native observations, not HTTP output alone |
| One reversible transpose | Adopt as future closed transform | Shapes are insufficient; semantic axes and head grouping must also agree |
| Manifest/header bounds, no executable loading, TOCTOU resistance | Keep and harden | Much exists; explicit independent header/offset tests and allocation accounting remain work |
| Whole-process 512 MiB budget | Refine | Current payload cap is not RSS cap; count weights, snapshots, copies and comparisons |
| Three clean repeats | Keep profile-specific | Current policies permit explicit repeat counts; freeze per new profile |
| Full-vocabulary FP64 KL and top-1 | Keep | Already shared metrics; not a new feature |
| Raw absolute/relative errors as main numerical gate | Refine | Preserve centered/KL gates; raw offset alone can change without changing probabilities |
| Mean absolute error, relative L2, top-1 margin | Adopt as versioned diagnostics | Define edge cases; no automatic change to pass/fail |
| Separate teacher-forced and greedy runs | Adopt/clarify | Teacher forcing aligns predictions; greedy divergence is a separate diagnostic |
| Thirty-two cases without a clearly separate holdout | Strengthen with ours | New profile gets frozen development and disjoint holdout; no post-holdout tuning |
| PASS/FAIL/UNSUPPORTED/ERROR | Refine | Keep three-way empirical verdict; separate execution status, unsupported preflight and reuse outcome in future envelope |
| SAFE_FALLBACK | Adopt as separate outcome | Correct cold recomputation does not prove successful saved-state reuse |
| CLI exit 0/1/2/3 | Leave out | Breaks existing verify 0/2/3/4/5 semantics and experimental commands |
| Immutable reports and reproducibility | Keep stronger implementation | Preserve IDs, original provenance, completion markers and semantic reaggregation |
| Property testing with Hypothesis | Adopt as planned dev work | Add meaningful adversarial/metamorphic tests through native locks; not installed here |
| Independent calculation oracle | Keep our existing scalar oracle | Already separate full-forward and metric code; extend architecture and transfer coverage instead of claiming it is missing |
| Core installation without PyTorch | Adopt as later packaging objective | Requires actual import/dependency refactor and clean minimal install test |
| Five warmups and thirty measurements | Adopt for a new design | Do not rewrite old v6; add uncertainty/precision rules and distinguish workloads from repeats |
| Full end-to-end costs | Adopt and strengthen | Separate wall time, allocated charges, amortization, human effort and inference latency |
| Remove selection from MVP | Keep optional rather than discard | Core must work without DBSQ; preserve the distinctive research question and its negative evidence |
| Existing-tool comparison and stop/pivot gate | Adopt | Added value must be observed against usable upstream checks, not asserted |
| Ten teams, two pilots, one measured benefit | Adopt as later commercial stage | Keep current three-interview discovery stage; no interviews have happened |
| Rename gates G0–G3 | Leave out | Preserve existing G0–G4 and T01–T12 history; new requirements have S2 IDs |
| New repository tree and development restart | Leave out | No user value in replacing established working modules and locks |
| Apache license candidate/public-commercial readiness | Keep undecided | No license choice or legal clearance follows from a technical review |
| Distributed migration, quantized caches, cross-vendor GPUs | Defer | Separate correctness and resource problems beyond the verified scope |

## 4. Where ours is better today

These comparisons are to the supplied document, not claims that StateABI
outperforms every external system.

1. **Measured identity rather than descriptive labels.** The project checks
   actual model/runtime/adapter bytes and execution settings, with drift checks.
   Separate Ubuntu and Windows contracts make platform differences explicit.
2. **Evidence semantics are implemented.** Policies, suites, harness scope,
   mandatory observations and original provenance are bound into immutable
   reports. Readback rechecks meaning, not only file hashes.
3. **Unknowns have a defined outcome.** Inconclusive and full fallback prevent
   missing dependency knowledge from being mistaken for compatibility.
4. **Numerical interpretation is more careful.** Centered logits, stable KL and
   full-vocabulary comparison avoid treating a harmless uniform offset as a
   probability change, while strict top-1 and explicit policies remain visible.
5. **Calibration/holdout separation is stronger.** A policy is an identifiable
   experimental object; thresholds cannot be casually adjusted after failures.
6. **There is actual implementation and measured evidence.** Real GPT-2 cache
   use, coherent fault rejection, native Linux and Windows checks, and paired
   selection campaigns exist. The proposal explicitly does not supply those
   implementation results.
7. **The negative result is preserved.** Both platforms miss the 30% saving
   target. The full-retesting default remains in force despite positive timing
   improvements; documentation does not turn a target into an achieved benefit.

What is still weak in ours: shared GPT-2 model logic and no independent transfer
pair despite the existing scalar oracle, limited natural-change/fault
diversity, no native independent production import, limited tail/performance
precision, unknown review effort, missing resource/parser acceptance items,
and excessive opportunity for documentation to drift from tested support.

## 5. What Ubuntu changes

The new local records improve the platform story. Ubuntu 26.04 x86_64 with
CPython 3.12.16 has its own accepted locks, fresh-install record and native
identity/import/harness/report checks. The reference suite reports 690 passes,
15 skips and 42 subtests; the separate GPT-2 suite reports 15 passes. This is
useful portability evidence for the recorded CPU scopes.

It does not prove Windows state can be imported on Ubuntu, and does not complete
T11. The source and environment identities differ. Its 17.39% allocated saving
against its own full baseline is below both 30% and the descriptive Windows
24.601% result, but the difference cannot be attributed to the OS. The Ubuntu
report explicitly separates 283 s command elapsed time from 407.953/337.011 s
allocated campaign totals. Both should remain visible.

For this review, the text records and current source/lock inventory were checked
locally. The raw Ubuntu wheels, native logs beyond the recorded summaries and
272-file campaign are not independently replayed here. This distinction avoids
turning a supplied report into a claimed new experiment.

## 6. Further improvements to our own plan

| Order | Improvement | Concrete acceptance and why it matters |
|---|---|---|
| 1 | Executable capability/profile matrix | A documented model, dtype, platform, transform and import mode maps to actual contract tests and evidence; unsupported combinations refuse preflight |
| 2 | Parser and allocation hardening | Malformed headers/offsets, duplicate keys, bounds and allocation failures cannot bypass checks or produce completed success; measure full memory rather than advertise payload limits as RSS limits |
| 3 | Independent CPU model | Frozen shared weights, independently written semantics, clean agreement then both transfer directions; exposes errors hidden by shared model code |
| 4 | Explicit evidence categories | Readers can distinguish shared implementation, independent CPU, observed native connector and supplied unverified evidence without reading the whole report |
| 5 | Better selection cost investigation | Profile expensive stages; preserve byte hashing and negative controls; report direct, allocated and amortized costs separately with paired uncertainty and operator effort |
| 6 | Natural changes and meaningful faults | Add held-out representative adapter/runtime/config changes and independent fault mechanisms; repeated synthetic mutations are insufficient for general miss-rate claims |
| 7 | Partial-prefix contract | Declare exactly which tokens were imported, recomputed and compared; allows honest upstream connector integration without weakening full-prefix checks |
| 8 | A minimal inspection package | Read/validate metadata without loading a large numerical runtime, once clean-install tests prove the dependency boundary |
| 9 | Native reproducibility and CI records | Maintain separate native lock validation, run actual CI when authorized/available, and record network enforcement accurately |
| 10 | Operator/customer comparison | Measure time to reproduce and explain a failure against current workflow; begin the prepared three interviews before assuming a product category or pricing |

The first practical model experiment was T11a; it is now implemented and locally
qualified for its narrow CPU scope. The next performance task should be cost
attribution, not another undirected attempt to reach 30%. The next commercial
task should be the existing discovery protocol, not a paid-product announcement.
These remain recommendations; local T11a evidence does not satisfy native T11 or
authorize the other separate activities.

### Proposed v7 performance experiment

The owner's additional diagnosis is now incorporated in SA-004 Section 12.1.
At the recorded Ubuntu full cost of 407.953 s, selection must cost at most
285.5671 s, a reduction of 51.4439 s from 337.011 s if full cost stays unchanged.
Using the supplied approximate 170 s shared charge, making shared setup free
for both arms would still yield only about 29.81%. Selective-specific work must
also fall; removing the approximately 17 s baseline preparation alone is
insufficient.

The proposed levers are genuinely lazy fixture preparation, cheaper baseline
preparation, safe within-case early exit, less redundant worker setup, a
predeclared representative workload, actual dependency coverage and measured
review. The plan retains the 30% threshold, cold processes, negative cases,
existing cost rules and a fresh holdout. Whole-suite first-failure exit cannot
silently erase required observations; equivalent shortcuts available to the
full baseline must be treated fairly. Rounded phase estimates are supplied
planning inputs, not new raw measurements from this review.

V7 is not implemented, frozen or run by this specification task. It may still
miss the target; that outcome must preserve full retesting as the default.

## 7. Research implications

Public work already covers cache compatibility descriptors, layout handling,
cross-engine reuse, differential checking and transport. The strongest plausible
StateABI contribution is their careful combination with measured dependency
identity, directional evidence, strict provenance, behavioral fault detection
and conservative retest selection. That is a hypothesis to test, not a novelty
claim. [KV-first](https://github.com/openhivesai/kv-first/blob/main/README.md)
is a particularly direct specification overlap; it describes conformance work
as incomplete. Existing production tools have their own compatibility rules,
including [vLLM's NIXL handshake](https://docs.vllm.ai/en/stable/features/nixl_connector_compatibility/).

Do not position StateABI as the first cache standard or as a substitute for
those checks. A useful product may instead be an independent evidence and
diagnostic layer around existing engines. Whether that layer is worth its
integration and runtime cost remains a T11/T12 question.

## 8. What this update changes

SA-004 is the consolidated target specification; this comparison records the
adoption decisions and the research ledger makes their basis inspectable.
Specification indexes, starter guidance and status/decision/audit/plain-English
notes link to the new baseline. Historical specifications, native results,
runtime source, tests, numerical thresholds, policies and dependency locks are
preserved. Document version 0.2 does not bump the package or data schemas.

There is no honest permanently perfect specification for an unfinished
experimental system. This version is suitable as a current engineering
baseline because its contracts, acceptance criteria, measured results and
unresolved decisions are explicit and can be revised through evidence.
