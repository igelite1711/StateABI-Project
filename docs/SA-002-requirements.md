# SA-002 — System Requirements Specification

## Consolidated specification v0.2 — 2026-12-08

Historical specification preserved below. [SA-004](SA-004-engineering-spec-v0.2.md)
is the current consolidated target design; this document retains its original
research/requirement/milestone IDs. [Implementation status](IMPLEMENTATION-STATUS.md)
and dated results determine actual capability. Do not infer support from a
historical proposed interface, dependency or milestone ordering.

**StateABI Verify 0.1 | Revision 0.1 | 2026-12-06 | Proposed requirements**

## 1. Purpose and actors

Develop a local command-line tool and Python library that captures real KV state, checks hard constraints, runs controlled destination continuation, and produces reproducible scope-bound evidence. The operator is an inference engineer; the consumer is a developer or CI process; the reviewer inspects a report. v0.1 is offline, single-user, CPU-first and experimental. No production admission integration, network service, web UI, proprietary cache store or automatic migration. A report records qualification only under the exact tested policy and scope; it does not authorize production reuse; it is not a certificate of universal correctness.

Normative words MUST and SHOULD describe proposed implementation requirements, not an existing standard. P0 is essential; P1 is experimental extension.

## 2. Functional requirements

| ID | Priority | Requirement | Verification |
|---|---|---|---|
| FR-01 | P0 | MUST capture immutable model/config/runtime/adapter/device identities, including actual loaded weights or verified immutable weight provenance | AT-01 |
| FR-02 | P0 | MUST bind token IDs, prefix length, positions, mask semantics, state type, geometry and payload digest | AT-02 |
| FR-03 | P0 | MUST export real per-layer K/V tensors and restore them through an adapter without silently recomputing the prefix | AT-03 |
| FR-04 | P0 | MUST validate manifest, bounded lengths, expected tensor names/shapes/dtypes and trusted payload digest before tensor import | AT-04 |
| FR-05 | P0 | MUST reject different model weight/config identity, token identity, unsupported dtype/attention semantics or unknown state contract | AT-05 |
| FR-06 | P0 | MUST run independent clean and imported continuation with equal token histories; compare full logits under teacher forcing | AT-06 |
| FR-07 | P0 | MUST record repeated clean-control behavior and reject nonfinite outputs; unstable controls MUST prevent qualification | AT-07 |
| FR-08 | P0 | MUST evaluate a versioned policy with explicit metrics, thresholds and mandatory checks; no implicit numerical defaults for real qualification | AT-08 |
| FR-09 | P0 | MUST emit qualified, rejected or inconclusive verdict with reasons, observations, scope and provenance | AT-09 |
| FR-10 | P0 | MUST preserve evidence immutably, detect interrupted writes and refuse incomplete reports | AT-10 |
| FR-11 | P1 | MUST diff snapshots and compute conservative affected-test selection; unknown changes trigger full test run | AT-11 |
| FR-12 | P1 | MUST preserve source provenance of inherited observations and compare selection decisions against a full retest in experimental mode | AT-12 |
| FR-13 | P0 | MUST expose CLI exit status and machine-readable JSON without requiring Internet or telemetry after dependency/model setup | AT-13 |
| FR-14 | P0 | MUST support only explicit allowlisted state transforms; verify round-trip and semantic axis mapping | AT-14 |
| FR-15 | P0 | MUST exclude raw tokens, logits and tensors from ordinary reports by default; opt-in artifacts stored locally with documented sensitivity | AT-15 |

## 3. Data contracts

Use strict typed models with `extra=forbid` and JSON Schema generation. All fields below required unless explicitly optional. Canonical JSON for hashable metadata is UTF-8, sorted keys, no duplicate keys, no NaN/Infinity; restrict hash-input values to valid UTF-8 strings, integers in the inclusive range −(2^53−1) to 2^53−1, booleans, arrays and objects; use canonical decimal strings for numeric policy thresholds. Specify canonical serialization exactly and test against fixtures; do not claim RFC 8785 compliance unless implemented. Hash IDs are `sha256:<64 lowercase hexadecimal characters>`. Exclude self-referential digest fields from their own hash.

### 3.1 EnvironmentFingerprint

| Field | Meaning |
|---|---|
| schema_version | `0.1` |
| model_id, model_revision | Human identifier and resolved immutable revision |
| weights_digest, config_digest | Digest of actual loaded parameters (named ordered tensors) or verified exact immutable source under defined loader; canonical relevant configuration |
| tokenizer_digest | Resolved tokenizer identity, even though tests consume explicit token IDs |
| runtime_name, runtime_version, runtime_build_digest | Executable identity, not just a version string |
| adapter_id, adapter_digest | Import/export implementation identity |
| dependency_lock_digest | Exact dependency set and versions |
| device_type, device_identity, dtype | CPU identity and FP32 for initial real qualification |
| execution_digest | Threads, deterministic settings, attention backend, positional semantics and relevant execution flags |
| fingerprint_id | Digest of canonical object without this field |

### 3.2 StateManifest

| Field | Meaning |
|---|---|
| schema_version, state_type | `0.1`, `transformer.kv_cache` |
| producer_fingerprint_id | Origin of state |
| weights_digest, config_digest, tokenizer_digest | Binding to model identity |
| prefix_digest, prefix_length | Canonical token-ID sequence binding and length |
| positions_digest, mask_digest | Position IDs and causal mask semantics |
| layer_count, kv_heads, head_dim | Positive geometry values |
| layout, dtype | Explicit axis order; initial canonical B,H,T,D and FP32 |
| tensor_descriptors | Ordered names, shapes, dtype, per-tensor byte counts |
| payload_digest, payload_bytes | SHA-256 over exact file bytes and bounded length |
| manifest_id | Canonical metadata hash |

A local manifest and safetensors payload are stored as separate files. The trust boundary requires manifest provenance; an attacker able to replace both cannot be detected by hashing alone. Prefix digest is not a privacy guarantee for low-entropy prompts. Verify data bounds before mapping and use a safe parser; never deserialize pickle or run model remote code for untrusted input.

### 3.3 Policy and evidence

Policy: policy_id, schema_version, suite_digest, mandatory test IDs, positive finite numeric thresholds (centered max error and KL), top-1 rule, clean repeat count, supported transformations and explicit limits. Policy ID binds the exact canonical policy. Evidence: observation ID, test ID, harness/test-definition digest, source and destination fingerprints, workload and input hashes, policy ID, transform ID, dependency map, status, finite metrics (or null with error), timing, execution provenance and reason codes. A fresh observation records its own run ID; inherited observation carries its original observation/run IDs without rewriting measured inputs. An aggregate report contains candidate scope, fresh/inherited references, test completeness, verdict, limitations and UTC creation time. A `qualified` aggregate cannot contain missing mandatory evidence. All stored records validated against schema before use.

## 4. Decision procedure

1. Resolve supported model/environment identity and required suite. Unobservable critical identity → inconclusive. Unsupported configuration → rejected.
2. Inspect and validate manifest/payload using trusted metadata; hard mismatch → rejected. Missing artifact or I/O failure → inconclusive unless confirmed malformed or tampered.
3. Validate required clean controls. Nonfinite or nondeterministic clean output → inconclusive.
4. Import state and confirm actual import path and consumption; unexpected fallback/recomputation or unavailable logits → inconclusive. Wrong state dimensions, nonfinite imported output, or stable threshold breach → rejected.
5. Aggregate required checks. Any established hard violation → rejected; otherwise any missing/unstable check → inconclusive; otherwise qualified. Never authorize from partial evidence.

Suggested lifecycle: CREATED → PREFLIGHT → CLEAN_CONTROL → RESTORE → COMPARE → COMPLETE. Any stage may terminate with REJECTED or INCONCLUSIVE. COMPLETE records the final verdict. Persist reports using temporary file in same directory, flush/fsync, atomic replacement or unique immutable name, and checksum validation on load. Incomplete runs have no valid completion marker. v0.1 has no live resume state machine.

| Code | Meaning |
|---|---|
| E_SCHEMA | Unsupported/malformed schema |
| E_MODEL | Model, config or tokenizer mismatch |
| E_PREFIX | Tokens, positions or mask mismatch |
| E_LAYOUT | Unsupported representation or geometry |
| E_INTEGRITY | Trusted digest mismatch |
| E_LIMIT | Resource bound exceeded |
| E_CLEAN_UNSTABLE | Clean controls invalid or unstable |
| E_IMPORT_UNPROVEN | Import/actual reuse could not be demonstrated |
| E_NUMERIC | Nonfinite candidate or policy tolerance breached |
| E_EVIDENCE | Incomplete, stale or wrong-scope evidence |
| E_DEP_UNKNOWN | Dependency coverage unknown; full retest required |
| E_IO | Operational failure |

## 5. CLI contract (proposed)

```
stateabi inspect --config env.json --out env.snapshot.json
stateabi capture --config producer.json --case case.json --out state/
stateabi verify --state state/ --candidate consumer.json --case case.json --policy policy.json --out report.json
stateabi diff --old old.json --new candidate.json --out selection.json
stateabi report --input report.json --format json
```

For `verify`: 0 qualified; 2 rejected; 3 inconclusive; 4 usage or invalid configuration that prevents execution; 5 internal failure before report creation. Codes 2–5 never authorize reuse. Other commands return 0 for successful operation, nonzero on errors; a successful `diff` or `capture` is not qualification. Keep stdout machine-readable when JSON requested; diagnostics stderr. `diff` in v0.1 is a research tool, not a CI authorization signal.

## 6. Nonfunctional requirements

| ID | Requirement | Acceptance |
|---|---|---|
| NFR-01 | CPU-only local operation, Python 3.11 proposed; pin actual working dependency versions | Fresh environment installation and offline smoke test after model setup |
| NFR-02 | Limit initial cases to 256 prefix tokens, 16 continuation tokens, 64 layers, 64 heads, head dim 256, payload 256 MiB; enforce aggregate sizes before import | Limit and malformed input tests; no unbounded allocation from metadata |
| NFR-03 | Record timing and memory; no unmeasured latency guarantees | Benchmark methodology in SA-001 |
| NFR-04 | Preserve provenance; no silent fallback or implicit qualification | AT-03, 09, 12 |
| NFR-05 | No network/telemetry after setup; no credentials or raw prompts in ordinary reports | Network-disabled run and report inspection |
| NFR-06 | Threat model: trusted local environment; safe file parsing, symlink/path traversal controls, no untrusted executable model code; no cross-tenant reuse | Malformed/traversal tests and security review |
| NFR-07 | Deterministic manifest serialization and documented numerical limitations | Golden serialization fixtures and repeated controls |
| NFR-08 | Developer usability: one documented demo, reproducible setup and clear error codes | Independent developer dry run |

Resource caps are initial design decisions, not tested capacity limits. Enforce CPU memory/time limits at runner/process level where feasible; safe parsing alone is not a complete resource sandbox. Report formats may contain model identities and hashes; treat them as sensitive when appropriate.

## 7. Acceptance tests

| ID | Test | Required result |
|---|---|---|
| AT-01 | Change a model tensor/config field/runtime build ID | Corresponding identity changes |
| AT-02 | Change token/position/mask independently | Binding changes; import rejected |
| AT-03 | Instrument actual cache import and prefix execution count | Positive path uses imported cache; cold fallback never qualifies |
| AT-04 | Truncated, malformed, oversized payload and digest mismatch | Reject before import/allocation beyond limits |
| AT-05 | Wrong weights, tokenizer, unsupported dtype/layout | Reject with specific reason |
| AT-06 | Clean vs valid restored logits; coherent incorrect state with fresh hash | Valid passes calibrated policy; selected meaningful negative fails |
| AT-07 | Unstable or invalid clean control; nonfinite candidate | Inconclusive for control, reject for candidate if control valid |
| AT-08 | Change threshold or suite without rerunning | Old report not valid for new policy |
| AT-09 | Required test absent or direction reversed | No qualified report |
| AT-10 | Kill process during artifact/report writing | No completed qualified artifact |
| AT-11 | Untracked runtime dependency change | Full retest |
| AT-12 | Compare selected suite with full suite on holdout | Record misses and time; no observed misses for research gate |
| AT-13 | CLI invocation in offline environment | Expected exit codes and valid JSON |
| AT-14 | Reversible transpose; incorrect axis mapping | Valid round-trip passes; negative rejected or fails numerical test |
| AT-15 | Inspect default report for raw tokens/logits/tensors | None present |

## 8. Approval boundaries

P0 requirements gate the scientific prototype; P1 gates the selection research claim, not basic tool delivery. GPU qualification, signed evidence, tenant isolation, remote workers, deployment enforcement, formal interoperability and commercial service levels remain future work. All requirements need implementation/test results before declaring compliance.
