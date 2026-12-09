# StateABI Verify — consolidated engineering specification v0.2

Document: SA-004. Baseline: 2026-12-08. Status: consolidated research specification.
Package remains `0.1.0.dev1`; artifact and report schemas remain `0.1`.
This document does not implement a feature, change a threshold, grant production
approval or establish commercial readiness.

## 1. Purpose and authority

StateABI is a local engineering tool for testing whether saved model calculations
can be reused within a precisely measured configuration. Its core output is
bounded, reproducible evidence: what was tested, what passed or failed, what was
actually reused, and what remains unknown. It is a qualification SDK and
conformance runner in development, not a new transport protocol, serving engine,
cache service or universal compatibility certificate.

This specification consolidates the existing project with the supplied
`StateABI_Engineering_Spec_v0.1.md` and primary-source research. It is the current
target-design baseline. [Implementation status](IMPLEMENTATION-STATUS.md), actual
source and dated results determine what currently works. SA-001, SA-002 and SA-003
remain historical research, requirement and milestone references; their IDs and
experiment records are preserved. In a future design conflict, use SA-004 and
record the decision. In a capability conflict, do not infer implementation from
any specification.

The words MUST, SHOULD and MAY below define acceptance requirements for their
stated scope. A proposed requirement is not a claim that its implementation
exists. New requirements use `S2-` IDs; existing FR, AT, H, G and T identifiers are
not renumbered. Named future profiles are design proposals, not accepted values
in today's strict schemas.

Companions: [comparison and adoption decisions](SPEC-COMPARISON-v0.2.md),
[research ledger](SPEC-RESEARCH-v0.2.md), [review record](results/2026-12-08-spec-v0.2-review.txt).

## 2. Evidence baseline and limits

### 2.1 What the project currently demonstrates

| Area | Recorded evidence | Meaning and limit |
|---|---|---|
| Windows reference CPU | 684 passed, 16 skipped, 42 subtests; demo met expected outcomes | Historical merged review before the subsequent Ubuntu source extension; not a new run in this specification review |
| Ubuntu reference CPU | 690 passed, 15 skipped, 42 subtests in 69.15 s; demo, measured identity, native harness and immutable reports passed | Supplied Ubuntu record is present locally and was inspected; Linux execution and raw campaign files were not independently replayed in this review |
| Ubuntu pinned GPT-2 | 15 passed in 133.86 s in a separate environment | Real checkpoint, shared Transformers implementation; not an independent-engine experiment |
| Independent scalar reference | Separate Python binary64 full-forward and metric formulas, exercised by native refinement regressions | Additional oracle for the default tiny architecture; no independent cache import/export engine or pretrained-model coverage |
| Windows v6 selection | 1230.100 s full / 927.472 s selected; 24.601% allocated saving | Below the unchanged 30% H2 target; human review cost unknown |
| Ubuntu v6 selection | 407.953 s full / 337.011 s selected; 17.39% allocated saving | Below target; allocated samples are not command elapsed time or application latency |
| Both v6 campaigns | 25/25 rejection observations caught, zero misses, false rejections or unclear observations; five deliberate unknown-field trials | Five known synthetic mechanisms repeated five times, not 25 independent real-world bugs; complete dependency coverage unproved |
| Native serving-engine integration | Design, preflight and synthetic evidence-intake checks | No observed production-engine import; T11 remains blocked |
| Customer/commercial readiness | Public desk research and interview materials | Zero interviews, no independent operator trial or legal/name/license clearance |

The Ubuntu valid-cache record reports centered error `3.781169652938843e-07`,
KL `8.346171138702597e-15` and equal top-1. A coherent damaged cache was rejected
as `E_NUMERIC`; wrong-prefix and wrong-model checks returned `E_PREFIX` and
`E_MODEL`. These measurements support that recorded case, not universal bounds.

The Windows and Ubuntu results use different hosts, fingerprints and measured
setup charges. Their percentage difference is not a causal OS comparison. Peak
memory medians were 487.64/488.71 MiB on Windows and 267.40/271.40 MiB on Ubuntu
(full/selected); neither campaign demonstrated a memory saving. Ubuntu command
elapsed time was 283 s; its larger allocated totals intentionally charge common
preparation and warmups per sample. Do not relabel those totals as elapsed walls.

Evidence: [Windows review](results/2026-12-08-t10-t12-review.txt),
[Windows v6](results/2026-12-08-t10-v6-native.txt),
[Ubuntu native checks](results/2026-12-08-ubuntu-lock-and-native.txt),
[Ubuntu v6](results/2026-12-08-t10-v6-linux.txt).
The inspected input source inventory contained 174 files; this is provenance,
not a permanent expected count after documentation additions.

### 2.2 Claims that remain unavailable

No current result establishes cross-engine or cross-platform state reuse,
production safety, arbitrary model support, GPU behavior, macOS support,
OS-enforced network isolation, executed hosted CI, universal numerical thresholds,
hostile-host authenticity, patentability or customer demand. Linux is now a
separately recorded native CPU target; it is no longer accurate to describe all
Linux execution as untested. Linux availability does not supply missing GPU
hardware or native import hooks.

## 3. Product boundary and research hypotheses

S2-001 — The core MUST remain usable for full fresh qualification without
dependency-based selection. H1 asks whether behavioral comparisons expose
shape-valid, coherently hashed state errors that structural checks miss. H2 asks
whether conservative selection reduces meaningful retest cost by at least 30%
without missing a full-suite failure on the declared holdout. H1 has bounded
synthetic support. H2 remains unsupported; full retesting is the default.

S2-002 — Reports MUST distinguish three different value claims: correctness
evidence about reused inference state; savings in qualification/retest work; and
inference-serving latency or resource savings. Evidence for one MUST NOT be
presented as evidence for another. Customer effort savings require measured
operator effort in addition to software timings.

Initial users are engineers diagnosing cache portability, corruption or runtime
changes. The workflow is: identify a supported configuration; capture trusted
local state; inspect it; compare restored and fresh computation; retain evidence;
then decide whether further integration is justified. StateABI does not itself
authorize deployment or admission of untrusted cache entries.

Non-goals for this baseline: distributed/live-generation migration, RNG state,
multi-tenant cache sharing, remote services, arbitrary plugin execution,
quantized or lossy KV, speculative decoding, multimodal/state-space/MLA caches,
sliding windows, LoRA changes, dynamic batching, custom kernels, transport
implementation and cryptographic attestation of an untrusted host. Expanding any
of these requires a separate profile, threat review, budget and experiment.

## 4. Scope profiles and version discipline

S2-003 — Every run MUST bind a closed model/state profile, native environment,
policy, suite, harness, transform and ordered producer-to-consumer relationship.
Unknown support is unsupported or inconclusive, never inferred from matching
tensor dimensions. Supported-profile documentation SHOULD eventually be
generated from executable contracts and tested capability cases.

| Profile or target | Status | Constraints |
|---|---|---|
| Adapter `stateabi.reference.v1` | Implemented; Windows and Ubuntu CPU records | Model `stateabi.tiny-transformer.cpu-fp32.v1`, FP32, vocabulary 64, 2 layers, 2 KV heads, head dimension 16 |
| Adapter `stateabi.gpt2.v1` | Implemented; native CPU records | `openai-community/gpt2`, revision `607a30d783dfa663caf39e06633721c8d4cfcd7e`, vocabulary 50257, 12 layers/heads, head dimension 64, pinned Transformers |
| T11a `tiny-llama-study.v1` | Implemented; Windows CPU T11a record | Independent HF/PyTorch and NumPy paths; vocabulary 128, 2 layers, 4 query/2 KV heads, head dimension 16; Section 11 |
| Proposed native serving profile | Blocked | Audited engine hooks, exact model/format support and native calibration; Section 14 |

The accepted locks cover Windows CPython 3.12.10 AMD64 and Ubuntu x86_64 CPython
3.12.16. Package metadata permits Python 3.11–3.13; that is not evidence that
every permitted interpreter is validated. Exact native lock procedures and
hashes are in [DEPENDENCIES.md](DEPENDENCIES.md). Preserve both existing locks
and their optional GPT-2 variants.

S2-004 — Document, package, artifact-schema, report-schema, profile, policy,
suite and harness versions MUST remain separate. A changed tensor meaning,
identity rule, verdict meaning or hash preimage requires an explicit migration
decision and new compatible contract/version. Do not reinterpret old records.
Experimental added fields MUST NOT be inserted into existing extra-forbidden
schemas. Readers must identify supported versions before interpretation.

## 5. Identity and compatibility

S2-005 — Capture MUST measure the actual loaded producer: weight bytes,
configuration and tokenizer/token-ID contract, adapter code, native lock,
installed code and runtime images, device and execution settings. Missing,
unreadable or drifting dependencies prevent a positive decision. Measurement
MUST use bounded reads and bind the bytes actually checked. Repeat the relevant
identity checks after execution; a digest is an identity observation, not a
signature or proof of a trustworthy host.

The implemented runtime contracts distinguish Windows from Linux. Linux obtains
native image and CPU information through its own platform facilities; Windows
uses its own enumeration. A common package version or wheel label is not an
adequate substitute for measured runtime identity.

S2-006 — Existing checked imports MUST retain producer/candidate identity
equality and model, prefix, position and mask bindings. The current narrow
one-thread-to-two-thread research experiment does not relax these general
checks. A new independent-runtime experiment MUST have a separate directional
pair contract containing both measured fingerprints, state profile, semantic
model identity, transform, policy, suite and harness. It initially runs all
tests fresh. A→B evidence does not imply B→A, A→C or a later changed B.

Weight identity includes values, dtype, shapes, names and profile-defined
mapping. Tokenizer identity includes every consumed tokenizer/configuration
file and special-token behavior, or the explicitly fixed synthetic token-ID
contract. For future file inventories, freeze normalized relative paths, reject
duplicates/path traversal and hash actual bytes; weight repacking needs an
explicit semantics-preserving mapping, not an assertion of equivalence.

S2-007 — A profile MUST specify attention/mask semantics, positions, query and
KV head ordering/group mapping, head dimensions, scaling, dtype and cache layout.
RoPE profiles additionally bind rotary dimensions, base, scaling and rotation
convention, and whether stored keys are pre- or post-RoPE. GPT-2 is not relabeled
as a post-RoPE model. Transform approval requires all semantic bindings, not just
a reversible transpose of equal-shaped arrays.

## 6. Artifact contract and bounded parsing

### 6.1 Preserve the implemented 0.1 format

| Contract | Current value |
|---|---|
| Directory files | `manifest.json`, `state.safetensors`; checked producer capture also writes `producer.json` |
| State type | `transformer.kv_cache` |
| Tensor names | `0.key`, `0.value`, `1.key`, `1.value`, … |
| Layout and dtype | `B,H,T,D`, batch 1, FP32 |
| Global schema ceilings | Prefix 256; continuation 16; layers 64; KV heads 64; head dimension 256; logical payload 256 MiB |
| Hash strings | `sha256:` followed by 64 lowercase hexadecimal characters |
| Prefix digest | Project canonical JSON token list, not a new little-endian integer encoding |
| Position/mask bindings | Position range and canonical causal-mask metadata, checked against the request |
| Logical `payload_bytes` | Sum of tensor storage sizes, not serialized file size |
| Metadata/serialized limits | Manifest and producer snapshots each capped at 1 MiB; serialized payload snapshot capped at 256 MiB + 1 MiB |

Limits are ceilings; each closed model and policy may be tighter. A legacy
structurally valid artifact without producer identity can be inspected but
cannot pass checked import. Current accepted qualification transformation is
`identity.v1`; a layout study is not general transform support.

S2-008 — Preserve these contracts until a tested migration is implemented.
The incoming proposal's `tensors.safetensors`, `transformer.kv_prefix`, bare
hashes, 3-D HSD/SHD tensors and `layer.000.k/v` names are not accepted aliases.
Do not silently raise limits to 4096 tokens or 1 GiB or add FP16/BF16 acceptance.
A future named transform may handle HSD↔SHD with a precisely specified batch
dimension mapping; wrong axes must be caught by semantic tests.

### 6.2 Canonical metadata

S2-009 — Continue the project's restricted canonical JSON encoding: sorted
string keys, compact encoding, strict UTF-8, integers within ±(2^53−1), booleans,
lists and objects. Floating-point metadata, null, tuples and duplicate keys are
not canonical hash inputs. Thresholds use validated decimal strings. Compute
an object's identifier without its own identifier field. This is the project's
encoding contract, not a claim of RFC 8785 compliance. Existing measured reference
configuration represents floating settings with hexadecimal strings. A new model
configuration needs a profile-defined canonical projection with explicit numeric
encoding, consistent with the measured adapter; freeze its treatment of signed
zero and defaults. Do not replace existing hex encodings or hash arbitrary
library JSON by assumption. Threshold decimal strings remain a separate contract.

### 6.3 Parser and memory requirements

S2-010 — Before import, validate bounded metadata, schema, keys, integral
dimensions, byte arithmetic, file/hash bindings, tensor names, dtype, shape and
finite values. Refuse unsafe paths, unexpected entries and redirected roots
under the implemented trusted-local-directory boundary. Hash and parse the
same immutable bounded bytes, with opened-file identity checks, to prevent
replacement between validation and use. No pickle, executable deserialization,
imports named by a manifest or remote code loading.

S2-011 — Parser hardening is a new acceptance item: explicitly bound and
validate the safetensors header before materialization, reject duplicate header
keys and invalid/overlapping/out-of-range tensor offsets, and exercise integer
overflow/truncation cases through fixtures and property tests. Proposed header
ceiling: 1 MiB, never larger than the file snapshot; confirm against the pinned
library API before implementation. Existing bounded snapshots and the pinned
parser do not by themselves establish every one of these independent checks.

S2-012 — A future configurable allocation budget MUST cover simultaneous
snapshots, decoded tensors, transforms, cache copies, comparison arrays and model
memory. Reject a predictably excessive allocation before performing it; record
actual host/device peaks separately. The current 256 MiB logical payload limit
is not a whole-process memory guarantee. Do not promise a 512 MiB maximum RSS
without implementation and measurement. Handle allocation failure without a
qualified report.

## 7. Adapter interface and execution contract

The current adapter functions remain supported. The following uniform interface
is a proposed facade, not an existing importable API:

```text
describe() -> measured capabilities and profile
prefill(token_ids, positions, mask) -> context
export_prefix(context, exact_prefix_range) -> state plus provenance
import_prefix(validated_state, destination_scope) -> context plus import witness
step(context, one_token, position) -> next-token logits and updated context
close(context) -> release owned resources
```

S2-013 — Adapters MUST be explicitly allowlisted and pinned. `describe` is
preflight metadata; a self-declared capability is not execution evidence.
Contexts have one owner and are closed on success, failure, timeout and
cancellation. Document mutation, copy/alias behavior, thread-safety, tensor
lifetimes, synchronization and error propagation. Do not let a failed import
reuse stale state from a previous case.

S2-014 — Clean and restored contexts MUST be independent. Import must expose
observable cache length/range, layer coverage, cache growth and prefill work.
For the current full-prefix contract, the imported prefix must not be recomputed.
Hidden reconstruction or cold fallback may produce correct logits but cannot
establish successful reuse. HTTP text equality, supplied process labels and
self-reported counters alone do not demonstrate native import.

S2-015 — Keep full-prefix and partial-prefix experiments distinct. Chunked reuse
needs a new range-aware profile with exact imported and recomputed ranges,
boundary positions and residual-prefill accounting. Do not weaken the existing
full-prefix intake to pass an upstream partial hit. GPU/transport adapters must
wait for actual transfer completion and memory visibility before consuming
state; transport success does not establish semantic correctness.

## 8. Numerical protocol, policy and calibration

S2-016 — First run repeated clean controls on each implementation under the
declared environment. For a new independent pair, establish clean A/B agreement
before testing A-state-in-B or the reverse. An unstable clean reference or
unresolved clean disagreement is inconclusive; do not widen a threshold after
seeing a failed holdout to make it pass.

S2-017 — Compare the complete vocabulary at the same prediction position using
the same teacher-forced token sequence. `step(token)` consumes that token and
returns logits predicting its successor. Never compare logits for different
positions or force each engine's independently generated tokens into a supposedly
matched teacher-forced trace.

The existing continuation protocol restores the declared cached prefix and
compares subsequent predictions after consuming continuation tokens. Its
first-token-boundary case restores an earlier prefix, consumes one held-out
boundary token and compares the next-token prediction; that case has a
one-token continuation. Neither protocol implies support for an empty cache.
State plainly which prediction boundaries are covered; final KV alone is not
an automatically stored last-prefix logit vector.

S2-018 — Preserve the shared FP64 comparison engine. It records raw maximum
absolute error, centered maximum absolute error, KL(reference‖candidate) and
top-1 equality over every compared position. Centered error compares
`z − mean(z)` across vocabulary; a uniform logit offset changes raw error but
does not change softmax probabilities. Compute KL through stable log-softmax;
only the existing tiny negative roundoff allowance may be clamped, not arbitrary
invalid KL. Non-finite values cannot qualify.

S2-019 — Existing policy gates remain centered error, KL and required exact
top-1, with all mandatory case IDs present, clean stability and identity/reuse
checks satisfied. Preserve each frozen policy's own limits. In particular,
`reference-calibrated-t08-v1.json` uses centered `0.00001`, KL
`0.000000000001`, three clean repeats and its own suite binding. The illustrative
reference policy and v6 study use different explicit provisional bounds; none is
a universal Llama, GPT-2, Ubuntu, FP16 or BF16 tolerance.

S2-020 — Proposed diagnostics include mean absolute error, relative L2 with a
defined zero-denominator rule, top-1 margins and a separate greedy rollout.
Record the first greedy divergence and the margins on both sides; ties do not
silently waive an existing exact-top-1 rule. These diagnostics MUST NOT change
current pass/fail semantics or report schemas without an explicit new version.
Raw allclose may be an additional stricter profile, not a silent replacement for
centered/KL gates.

S2-021 — For every new model, dtype or runtime pair, freeze the development
corpus, clean-repeat count, metrics, thresholds, calibration algorithm and fault
oracle before holdout. Use disjoint development and holdout inputs and retain
failed results. A revised policy consumes a new holdout or explicitly labels the
old holdout as development. Existing repeat observations are not independent
samples of all possible failures. Ubuntu native checks used existing provisional
limits; they did not perform new Ubuntu calibration.

## 9. Evidence, outcomes and immutable reports

S2-022 — Preserve verdicts `qualified`, `rejected` and `inconclusive`. A
qualified result means only that the specified mandatory observations met the
specified policy in the measured scope. Structural inspection, command success,
fresh-process report reading and successful fallback are not qualification.

| Observation | Decision meaning |
|---|---|
| Known malformed/incompatible artifact or numerical policy failure | Rejected, with the existing precise reason code |
| Missing identity/evidence, unstable clean control or unproven reuse | Inconclusive; no positive reuse claim |
| Unsupported proposed profile/capability | Preflight refusal; no qualification run or positive report |
| Internal error, timeout, cancellation or allocation failure | Explicit execution failure; never manufacture a completed qualified result |
| Cold recomputation after refusing saved state | Safe fallback may be recorded separately; it is not a successful imported-state case |

Current reason codes include `E_SCHEMA`, `E_MODEL`, `E_PREFIX`, `E_LAYOUT`,
`E_INTEGRITY`, `E_LIMIT`, `E_CLEAN_UNSTABLE`, `E_IMPORT_UNPROVEN`, `E_NUMERIC`,
`E_EVIDENCE`, `E_DEP_UNKNOWN` and `E_IO`. Do not remap them under schema 0.1.
An eventual report envelope SHOULD separate execution status, empirical verdict,
evidence category, reuse outcome and deployment authority. Evidence categories
should identify shared implementation, independently implemented CPU, observed
native connector, and externally supplied/unverified data. This envelope is
proposed; it is not a new field in current reports.

S2-023 — Reports MUST bind original producer/consumer scope, policy, suite,
harness, transform, case IDs, metrics and original provenance. Preserve
content-addressed immutable storage, bounded files, atomic completion markers,
overwrite refusal and semantic readback that reaggregates evidence. The current
store uses `policy.json`, `context.json`, `observations.json`, `report.json` and
`COMPLETE.json`, with 8 MiB per report file. Partial writes must not appear
complete. Withdrawal/supersession is a new linked record, not modification of
the original.

S2-024 — Default reports MUST omit raw tokens, logits and tensors. Sensitive
diagnostic bundles are local opt-in artifacts with explicit retention and
access handling. Local hashes and lifecycle HMACs provide bounded integrity
properties, not trusted-host attestation or legal evidence authentication.
Offline flags/local wheelhouses are not OS-enforced network isolation.

S2-025 — Keep existing CLI commands and exit behavior. In particular `verify`
uses 0 qualified, 2 rejected, 3 inconclusive, 4 usage/configuration, 5 internal
failure before commit. `report` read success can return 0 without qualifying
current state. The milestone assessment can return 0 for successful assessment
creation/read even when gates are blocked. The v6 experiment can complete with
exit 1 because H2 is unsupported. Do not adopt the incoming 0/1/2/3 mapping.

## 10. Fault and acceptance matrix

Each new scope MUST run positive, hard-negative and coherent-negative controls.
Record the expected failure stage before execution. An undetectably small
perturbation is not retrospectively called a missed bug without a declared
oracle; conversely, an inconclusive case is not counted as a detected rejection.

| ID | Required case and expected result | Coverage now / next work |
|---|---|---|
| S2-A01 | Valid native round trip and boundary prediction satisfy the bound policy; import use observed | Reference/GPT-2 evidence; extend separately to every new pair |
| S2-A02 | Wrong model/token contract/prefix/position/mask refused before import | Existing checked paths; expand profile-specific negatives |
| S2-A03 | Stale hash, truncation, wrong dtype/shape/key/codec rejected | Existing bounded artifact tests; explicitly add independent header/offset adversarial fixtures |
| S2-A04 | Layer/KV/head/position errors with consistent metadata/digests fail the declared behavioral oracle | Synthetic mechanisms exist; broaden to GQA and RoPE after profile implementation |
| S2-A05 | Coherently hashed NaN/Inf, excessive sizes and integer/offset abuse cannot qualify or allocate unchecked memory | Validate coverage through targeted parser/property acceptance work |
| S2-A06 | Hidden prefill, fake import counters, import crash, timeout and failed cleanup cannot produce positive reuse evidence | Current reference/intake checks; real engine instrumentation and cleanup faults remain |
| S2-A07 | Clean instability, source drift and missing dependency/evidence produce inconclusive or full fallback | Existing checks and deliberate unknown-field control; coverage is bounded |
| S2-A08 | Missing/duplicate/stale-scope evidence, incomplete writes, overwrite attempts and fresh-process readback handled correctly | Immutable report tests and native records exist |
| S2-A09 | Exact approved transpose preserves semantics; wrong axis mapping fails; forward and reverse independently tested | General cross-implementation transform not yet implemented |
| S2-A10 | Independent CPU A/B clean agreement and A→B/B→A reuse meet independently frozen policy | Proposed experiment, not run |
| S2-A11 | Selected and full fresh arms reconcile every failure and unknown case under a frozen design | v6 measured; H2 unsupported and full retest retained |
| S2-A12 | Native connector measured against its own controls and upstream baseline with proven imported ranges | T11 blocked; synthetic evidence-intake tests do not satisfy this |

S2-026 — Property and metamorphic testing SHOULD cover canonicalization,
serialization, layout round trips and chunk/range bookkeeping. Hypothesis is a
candidate development dependency, not currently installed or accepted by this
document. Add it only through reviewed native locks and meaningful tests.
Generated cases supplement fixed regressions and independent implementation
checks; they do not replace the numerical holdout.

## 11. Next CPU experiment: independent tiny Llama

This is a proposed prerequisite experiment, designated **T11a** for planning;
it does not replace, complete or renumber existing T11. It can be implemented on
Windows or Ubuntu CPU without acquiring a pretrained model or GPU. Execute only
when assigned as implementation work.

The existing `scalar_reference.py` already provides an independently written
binary64 full-forward and metric oracle for the default tiny architecture.
Its regressions compare all positions and exercise a defect shared by the normal
and cached paths. Preserve that oracle. T11a extends independence to a different
attention/position architecture and actual bidirectional cache transfer; it does
not claim independent checking is new to this project.

S2-027 — Implement one pinned HF/PyTorch path and a separately written NumPy
path with independent attention, causal masking, RMSNorm, RoPE, GQA, SwiGLU and
cache logic. Shared BLAS/libraries and common weights must be disclosed. Reusing
the same forward/cache routine twice is not independent implementation.

Proposed configuration to freeze before implementation acceptance: two layers,
hidden size 64, four query heads, two KV heads, head dimension 16, intermediate
size 128, vocabulary 128, RMSNorm epsilon `0.000001`, SiLU, RoPE base `10000`,
full 16-dimensional split-half rotation, no RoPE scaling, no attention/MLP bias,
untied output head, FP32, batch 1, full causal attention, no sliding window.
Allow at least 272 positions to cover a 256-token prefix plus 16 continuation
tokens. Confirm the exact library configuration/API under a pinned candidate
environment before freezing; this table is not a claim of tested HF defaults.

Generate weights once, save immutable common tensor bytes and bind their exact
mapping; do not rely on equal PRNG seeds across frameworks to generate equal
weights. Keep token IDs synthetic and fixed. Specify post-RoPE cache semantics
only for this profile. If configuration hashing or adapter schemas cannot
represent the profile, implement an explicit versioned extension first.

S2-028 — Use at least 32 development and 64 disjoint holdout cases for this
new experiment, with frozen seeds and a declared schedule drawn from prefix
lengths 1, 16, 63, 64, 127, 128, 255 and 256. Include up to 16 teacher-forced
continuation steps, distinct one-step boundary cases and a separate 16-step
greedy diagnostic. Freeze exact allocation across lengths/protocols before
calibration. Do not reuse the v6 selection corpus as an untouched new holdout.

Acceptance requires clean A/B agreement first; A→B and B→A actual import;
approved layout transform plus wrong-axis negatives; GQA head-group/RoPE/position
faults; cleanup/error tests; immutable readback; and a profile-specific calibrated
policy. A tiny CPU success demonstrates a narrow independent implementation
case. It does not validate pretrained Llama, half precision or production engines.

Local status 2026-12-09: implemented under the frozen profile and schedule;
32/32 development, 64/64 holdout and 8/8 separate 16-step diagnostics qualified
in the narrow CPU scope. An independent reviewer has not been appointed. See
[T11a](T11A-LLAMA.md) and the [run record](results/2026-12-09-t11a-llama.txt).

## 12. Conservative selection and performance

S2-029 — Preserve dependency snapshots, change classification, original evidence
provenance and conservative selection. Unknown changes, incomplete observation
coverage or changed policy/suite/harness require full fresh testing. Unregistered
fields remain explicit unknowns; a full fallback is successful conservative
behavior, not evidence that the missing dependency has become understood.
No transitive compatibility or relabeling inherited observations as fresh.

S2-030 — Any new performance optimization MUST preserve measured byte identity
and declared failure detection. Profile hashing, inventory parsing, allocation,
process startup and repeated immutable model setup before changing them.
Memoization may reuse a digest within a verified immutable snapshot; an unchecked
path/mtime cache across runs is not an acceptable substitute for content identity.
Batch bounded reads and avoid redundant copies only with explicit lifetime and
drift tests. Do not remove negative cases, relax gates or hide costs to reach 30%.

S2-031 — New benchmarks MUST predeclare the cost basis: direct elapsed wall,
allocated campaign costs, amortized repeated-use costs and human effort are
different quantities. Report them separately. Count setup, fingerprinting,
serialization, transfer, import, synchronization, clean controls, comparisons,
report IO, selected-only preparation and fallbacks. Explain concurrency and
overlap instead of summing overlapping phases into fictitious wall time.
Unknown operator effort stays unknown, not zero.

S2-032 — Use separate cold full-retest and selected arms, balanced/randomized
order, pinned environment and workload, recorded power/background-load conditions
and raw paired timings. A prospective extended performance campaign should use
at least five warmups and 30 measured pairs per configuration when feasible,
with a predeclared stopping/precision rule. Report median, p95, variation and an
appropriate uncertainty estimate; 30 repetitions do not guarantee precise tail
estimates or independent samples. Separate stochastic process repetition from
independent workloads, faults and hosts. GPU phases require explicit completion
synchronization and separately measured device memory.

S2-033 — Do not rewrite v6's five-repetition design or retrospectively pool
Windows/Ubuntu results. Preserve both as actual negative H2 evidence. A new
design/version may investigate fewer redundant setup passes, larger meaningful
workloads, reusable verified fixtures, or clearer one-time versus per-run costs,
but must report its new assumptions beside v6 and include non-amortized costs.
H2 success requires the unchanged >=30% criterion on a justified cost basis,
no missed full-suite failure in the declared holdout, and transparent unknowns;
production adoption requires more evidence than this research gate.

### 12.1 Optimization proposal and v8 implementation status

**2026-12-09 status:** the proposal below originally used the name v7. A separate Ubuntu identity-reuse v7 was completed and retained, so this follow-up uses v8. V8 implements bounded shared validation, deterministic input-recipe reuse, selected-only planning, case-local failure stopping in both arms, and fresh closing identity scans. It preserves the v6 cost formula, all negative families, fresh holdout and numerical limits. Required baseline fixtures/evidence are still prepared and charged; selected-fixture-only lazy preparation and human review measurement remain incomplete. Five paired measurements were frozen to match the prior design, explicitly short of the prospective larger precision study in S2-032.

The new Windows CPU comparison measured **27.154% allocated software savings**: 626.227 s full versus 456.181 s selected. This does not meet the unchanged 30% software target. Selection caught all 25 rejection observations, with zero misses, false rejections or unclear observations. Human review remains unmeasured and five deliberate unknown-dependency trials remain unresolved; **H2 is unsupported and full retesting remains the default**. See [the versioned implementation](SELECTION-V8.md) and [measurements](results/2026-12-09-t10-v8-native.txt). The following diagnosis is historical planning, not a claim that every lever was implemented.

The owner's supplied cost diagnosis is incorporated as a proposed next
experiment, not a frozen or executed campaign. With Ubuntu's recorded full
total of 407.953 s, a 30% reduction requires selected cost at or below
285.5671 s. The recorded 337.011 s therefore needs at least 51.4439 s removed
if the full arm is unchanged. Selection currently costs about 82.61% of full.

The supplied approximate selective breakdown is 170 s shared setup, 79 s
warmup, 71 s worker execution and 17 s selected-only baseline preparation.
These rounded figures are a planning diagnosis, not independently replayed raw
phase measurements. Using 170 s as the common charge, removing it from both
arms gives only about 29.81% saving. Improving common setup alone cannot reach
30% under that approximation. If full-arm cost also falls, recalculate the
target against the newly measured full baseline; 51.4439 s is not a fixed budget
for every future design.

Before v7 starts, freeze implementation/source identities, supported change
classes, case and fault populations, fresh holdout, seeds, paired order, policy,
stopping rules, review measurement and the exact cost formula. Preserve the v6
allocation rules, including cold isolation, warmup and per-sample setup charges;
do not move work outside a timer or amortize it differently to obtain 30%.
Any separately reported alternative accounting is supplementary and cannot
replace this primary comparison. A larger repetition design is a new recorded
design, not a retroactive edit to v6.

1. **Lazy preparation:** prepare the fixtures/artifacts actually needed by the
   selected plan, on demand and inside the counted phases. Charge planning,
   dependency discovery and any later fallback preparation. Preserve every
   declared negative scenario in the campaign; cases cannot be removed because
   they are expensive. Unknown coverage triggers preparation and execution of
   the complete required suite. The full arm retains its complete oracle.
2. **Baseline preparation:** measure whether the roughly 17 s selected-only
   cost can actually be avoided or reduced. Required provenance cannot become
   free input. If pre-existing baseline evidence is a proposed amortized use
   case, report it separately from the unchanged primary accounting.
3. **Early exit:** define the allowed stopping point before holdout. Current
   mandatory observations and failure-comparison granularity stay intact. An
   already failed individual numerical case may avoid further work only under
   a versioned protocol that records the skipped suffix and still executes all
   required case-level checks. Stopping the whole suite at its first failure
   is not permitted merely because the final verdict is already rejection.
   It requires an explicitly reviewed evidence/aggregation contract; it must
   not hide later required failures or label unexecuted observations fresh.
   Give the full baseline any equivalent valid short-circuit optimization,
   or separately expose that asymmetry rather than credit it to selection.
4. **Worker overhead:** reduce redundant model/config loading and copying while
   retaining a fresh process for each measured arm and actual byte identity.
   No preloaded process or unchecked cross-run fingerprint cache may silently
   replace the cold baseline. Report setup and execution separately as well as
   their fully charged total.
5. **Representative redundancy:** justify any broader workload from intended
   use before seeing its results. Do not select favorable workloads after
   17.39%, relabel the previous holdout as fresh, or discard negative cases.
   Keep a matched frozen comparison that makes workload changes visible.
6. **Dependencies and review:** resolve supported dependency gaps through
   actual observation/mapping and tests; measure operator preparation/review
   consistently for both arms. Preserve a deliberately unregistered control
   that exercises full fallback. Report remaining unknowns under the existing
   H2 rule; do not claim success by renaming unknown coverage as complete.

The output must retain every raw paired sample, direct elapsed timing,
allocated phase costs, review records, misses/false rejections/inconclusive
outcomes, fallback counts and peak memory. If v7 still misses 30%, if review
effort is unknown, or if required coverage/failure conditions are unmet, retain
full retesting and report H2 unsupported. The tiny workload may simply offer
too little safely skippable work for this cold-process design.

## 13. Architecture and packaging evolution

S2-034 — Evolve the existing repository in place. Keep identity, schemas,
artifact IO, adapters, numerical comparison, policies/evidence, reports and
selection concerns distinct through small interfaces. Reuse the shared metric
engine. Do not replace the tested package layout to resemble the incoming
document or restart completed T01–T09 milestones.

| Existing module boundary | Responsibility to preserve |
|---|---|
| `schemas.py`, `canonical.py`, `contracts.py` | Strict metadata, identity preimages and closed model geometry/token contracts |
| `fingerprint.py`, `gpt2.py` | Native measured identity and the pinned real-model adapter |
| `artifacts.py` | Bounded snapshots, integrity checks, capture and checked import |
| `reference.py`, `scalar_reference.py` | Tiny model and its separately written diagnostic oracle |
| `assurance.py`, `harness.py` | Shared numerical metrics, repeated clean controls and actual-use checks |
| `policy.py`, `qualification.py`, `evidence.py`, `reports.py` | Policy-bound execution, aggregation and immutable semantic readback |
| `selection*.py`, `review.py` | Change/dependency controls, measured full-versus-selected campaigns and review-cost records |
| `external_serving.py`, `serving.py`, `workflows.py` | Bounded external evidence intake and local workflows; not an implemented production-engine connector |

The proposed adapter facade and independent CPU implementation should fit these
boundaries or have explicitly reviewed new modules. Avoid duplicating metrics,
policy decisions or canonicalization in individual adapters.

Current core dependencies include PyTorch, NumPy, Pydantic and safetensors;
pytest/packaging are development dependencies; Transformers is the optional real
model extra. The CLI uses argparse. A future metadata-only installation without
PyTorch is useful, but requires an actual dependency split, lazy import
boundaries and a clean minimal-environment validation. Do not advertise it now
or replace existing locks with broad untested dependency ranges.

S2-035 — Keep native locks, project inventory and raw experiment evidence
separate. Source checksums detect accidental changes; they are not signatures
and do not bind excluded local wheels or raw campaigns unless separately
recorded. A future reproducible release should include source revision/inventory,
toolchain and dependency provenance, capability matrix, schema fixtures and
repeatable offline procedures. Hosted CI remains unexecuted evidence until a
real run is recorded. A Linux lock is not a Windows lock with paths edited.

## 14. Native engine and customer gates

### 14.1 Native integration

S2-036 — Preserve the pinned T11 target design and add a capability preflight
before downloading models or provisioning services. The reviewed LMCache
example uses SGLang/vLLM, two NVIDIA GPUs of at least 80 GB and a pinned
Qwen2.5-32B model. Its chunked partial reuse is useful existing functionality;
it does not satisfy our current complete-prefix import contract. The reviewed
upstream cold control keeps the prompt unchanged and varies `cache_salt`.
Do not claim that it changes the prompt.

An actual trial needs pinned engine builds, model bytes, exact token-ID
equality, supported geometry/dtype, audited import/export hooks, independent
observations of imported/recomputed ranges, native numerical controls and a
versioned partial-range contract if necessary. Preserve upstream compatibility
handshakes; StateABI must not bypass them to obtain a positive case.
See [T11 design](T11-CROSS-ENGINE.md) and [gap record](T11-EXTERNAL-ENGINE-GAP.md).

S2-037 — Compare added value against the engine's existing checks and appropriate
LMCache benchmark/differential tooling under matched inputs. Measure which
errors StateABI uniquely detects or explains, reproduction effort and total
overhead. State plainly which baseline tools could not be run. If existing
tools meet the need with lower cost and equivalent evidence, prefer integration
or contribution over a separate redundant product.

### 14.2 Research and commercial progression

Existing G0–G4 retain their historical meanings; T10 delivery completion is
separate from H2 success. T11a adds independent CPU evidence but does not satisfy
G3's independently implemented production-runtime requirement. T12 starts with
the existing three prospective design-partner interviews and an independent
operator trial; none has occurred.

S2-038 — A later commercial validation stage SHOULD seek ten relevant teams,
two willing pilot teams and at least one measured operational benefit. Treat
these as prospective learning gates, not statistically proven market demand or
existing commitments. Record workflow frequency, current alternatives, decision
owner, integration burden, failure costs, reproducibility and measured effort.
Do not convert interview counts into a revenue forecast.

S2-039 — Keep research/private development separate from public claims and
commercial release. Name, license, patent and freedom-to-operate questions need
qualified review in relevant jurisdictions before the project's release gate is
closed. Public overlaps and a draft author's patent notice are research leads,
not findings of infringement or clearance. No final license is chosen here.
No outreach, publication or data upload is authorized by this specification.

## 15. Delivery order and acceptance ledger

Role names below allocate responsibility for a future assigned task; they are
not claims that an independent reviewer has been appointed.

| Priority / work item | Owner role | Done when | Current status |
|---|---|---|---|
| P0: consolidate contracts and evidence | Maintainer | Documentation distinguishes implemented/proposed/reported results; links and inventory verified | This documentation task; validation record governs completion |
| P0: parser and resource limits | Core maintainer + reviewer | S2-011/012 and A03/A05 adversarial cases pass without widening old format | Planned |
| P0: profile/capability and directional pair design | Adapter maintainer | Closed preflight, identity semantics, versioned extensions and negative tests reviewed | Existing strict single-profile checks; general pair design planned |
| P1: T11a independent tiny CPU model | Adapter maintainer + independent reviewer | S2-027/028 and A10 completed with retained calibration/holdout evidence | Implemented and locally qualified; independent reviewer not appointed |
| P1: selection cost investigation | Performance maintainer | New frozen design, full paired baseline, honest total costs and negative controls | v6 complete; H2 unsupported |
| P1: native engine integration | Engine maintainer + host operator | S2-036/037 and A12, native traces and baseline comparison | Blocked by hardware/hooks/profile work |
| P1: T12 discovery/operator trial | Project owner + prospective operators | Three interviews and an independently repeated trial with observed effort | Not run |
| P2: minimal metadata package and CI | Packaging maintainer | Fresh minimal environment plus recorded target CI, unchanged runtime behavior | Planned |
| Release gate | Owner + qualified advisers | Engineering limitations, customer evidence, legal/name/license and release decisions documented | Open |

S2-040 — Each completed implementation task MUST update status, decisions,
actual command results, remaining work and source checksums. New tests must
exercise meaningful behavior, not mirror implementation details. Preserve raw
failed evidence and historical results. A documentation-only change must say
that it did not rerun numerical campaigns or implement proposed requirements.

This is a reviewable v0.2 baseline. It deliberately leaves uncertainty visible
so future results can improve the design without rewriting what was observed.
