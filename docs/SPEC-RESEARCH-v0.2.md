# StateABI specification research ledger

Reviewed 2026-12-08 for [SA-004](SA-004-engineering-spec-v0.2.md) and the
[adoption comparison](SPEC-COMPARISON-v0.2.md). This is public-source engineering
research, not an independent benchmark, exhaustive literature review, patent
search, freedom-to-operate opinion or endorsement of external claims.

Primary documentation, selected source files and paper abstracts were inspected.
GitHub source was read through the GitHub connector; other public material was
read through web access. Branch URLs can change: listed Git blob IDs identify
the observed file content, not a tested project release or a pinned dependency.
No third-party engines were installed, and no project source or raw cache was
uploaded. External performance claims were not reproduced.

## 1. Direct engineering comparisons

### R01 — KV-first

[Official README](https://github.com/openhivesai/kv-first/blob/main/README.md).
Observed blob `de4d7899c39ab488b50c6d9ac58f0ae8bbef227b`.
The project proposes KV manifests, compatibility levels and conformance work;
the README distinguishes a specification from empirical evaluation and marks
conformance as ongoing. This is direct conceptual overlap, not evidence of a
fully validated universal standard. Adopt careful terminology and compare
contracts; do not claim StateABI invented the category.

### R02 — LMCache layout semantics

[Layout invariant design](https://github.com/LMCache/LMCache/blob/dev/docs/design/v1/gpu_connector/layout-invariant.md).
Observed blob `435b4b83db7b29bdd8881de99115bb1a49fe6954`.
The design centralizes format/layout interpretation instead of scattering
shape-based guesses. StateABI should similarly have one profile-owned source
of axis semantics. Its supported profile can remain closed and simpler; this
does not require importing arbitrary upstream discovery/plugin mechanisms.

### R03 — LMCache cross-engine example

[Official example](https://github.com/LMCache/LMCache/blob/dev/examples/kv_cache_reuse/share_across_engines/README.md),
blob `59eefbd68d7fa77ea40261c54a222c28174fb051`;
[verification script](https://github.com/LMCache/LMCache/blob/dev/examples/kv_cache_reuse/share_across_engines/verify.sh),
blob `2a930212cfb8e3cacffdfe8ff670b537c0839f5b` (relevant verification excerpt inspected).

The reviewed example pins LMCache 0.5.1, SGLang 0.5.15.post1, vLLM 0.25.1 and
Qwen2.5-32B-Instruct revision
`5ede1c97bbab6ce5cda5812749b4c0bdf79b18dd`; it specifies Linux and two NVIDIA
GPUs with at least 80 GB each. It reuses 3584 of 3688 prompt tokens in 256-token
chunks. The cold control changes `cache_salt`, not prompt text. Checks include
token counts, cache-read differences and greedy text. These are useful controls
but not exact token-ID/full-vocabulary evidence or complete-prefix zero-prefill
proof. Preserve its prerequisites and add a separate partial-range contract.

### R04 — LMCache benchmark facilities

[Official bench documentation](https://docs.lmcache.ai/cli/bench.html).
Client output includes per-request timing/token data and aggregate statistics;
server examples include deterministic data-path integrity checks. Use relevant
upstream measurements as baselines. Transport/storage checksum success and model
behavioral agreement answer different questions; neither replaces the other.

### R05 — vLLM NIXL compatibility

[Official compatibility documentation](https://docs.vllm.ai/en/stable/features/nixl_connector_compatibility/).
The reviewed page describes version/configuration handshake constraints and
attention/cache-format restrictions, including limitations around quantization
scales. A source/destination experiment must respect those engine constraints.
StateABI's evidence should add information, not disable an existing safeguard.
The mutable stable page is not a substitute for pinning the eventual target.

### R06 — NIXL transport

[Official NIXL design](https://github.com/ai-dynamo/nixl/blob/main/docs/nixl.md).
Observed blob `f226dd073c7424daf5cc1a9a9ffdccc84ff5fca4`; introductory design/API
material inspected. NIXL concerns data movement and asynchronous completion.
StateABI should leave transport to such systems, require visible completion
before use, and separately check state semantics. No NIXL performance or native
integration was tested here.

### R07 — llama.cpp native state APIs

[Official header](https://github.com/ggml-org/llama.cpp/blob/master/include/llama.h).
Observed blob `893602b1ffa37dec63769e5c54baa4bac2bfa30e`.
The header exposes session/sequence state get/set interfaces with their own
formats. Their existence does not demonstrate import of arbitrary Hugging Face
KV tensors. A future adapter needs a verified representation mapping and actual
import hook; do not select it as a drop-in cross-engine destination by name.

### R08 — infer-check

[Official README](https://github.com/NullPointerDepressiveDisorder/infer-check/blob/main/README.md).
Observed blob `8f807e0f7fc707a25868314d7dec08b0b64bb3af`.
Differential output/determinism checks overlap part of StateABI's role. The
reviewed README distinguishes available MLX teacher-forced checking from
roadmap HTTP/CUDA backend work and warns about earlier text-similarity results.
Compare only available, matched capabilities; do not infer correctness from
similar text or claim superiority over an unrun tool.

### R09 — NexusKV

[Project technical paper/status](https://imreese.github.io/NexusKV/papers/beyond-kv-cache/).
The source discusses state contracts, matching, partial reuse and cost-aware
storage/bridging while identifying incomplete GPU/production pieces. It is
relevant overlap in architecture and state identity. Treat implementation and
performance statements as the project's report, not independently reproduced
evidence. No broad novelty or production-readiness conclusion follows.

## 2. Numerical and representation references

### R10 — Hugging Face cache semantics

[Transformers cache explanation](https://huggingface.co/docs/transformers/cache_explanation).
Past/current sequence length, positions, causal masks and per-layer cache
dimensions must agree. These semantics support explicit boundary and mask
requirements. The page does not make every model architecture or cache class
interchangeable; profile-specific attention/position rules are still necessary.

### R11 — PyTorch numerical accuracy

[Official numerical accuracy notes](https://docs.pytorch.org/docs/stable/notes/numerical_accuracy.html).
Primary-source indexed content was inspected; direct retrieval did not return
the complete page. Floating-point execution can vary across platforms,
implementations and releases. Consequently, Windows limits and measurements
cannot certify Ubuntu or a new engine without its own controls. Do not promise
universal bitwise identity or use nondeterminism as an excuse to relax a failed
holdout after the fact.

### R12 — safetensors

[Official documentation](https://huggingface.co/docs/safetensors/en/index).
The format/library is appropriate for tensor serialization without pickle.
That does not establish StateABI's schema, identity, offset/resource checks or
model semantics. Use the pinned dependency and test our own bounded parser
contract. The GitHub README retrieval failed during this review; the official
documentation was used instead. No unseen source-level guarantees are asserted.

### R13 — Compression and quantization are separate contracts

[KVQuant](https://arxiv.org/abs/2401.18079v6),
[KIVI](https://arxiv.org/abs/2402.02750v2) and
[CacheGen](https://arxiv.org/abs/2310.07240v6) were reviewed at abstract level.
They address numerical representation/compression choices, not merely lossless
axis permutations. Some distinguish key/value or pre-RoPE representation.
Keep these out of the initial exact FP32 profile; later support needs its own
error budgets, policies and experiments. No paper's performance numbers are
adopted as StateABI results.

### R14 — VeriCache

[Paper abstract](https://arxiv.org/abs/2605.17613), submitted 2026-05-17.
This is related correctness work involving compressed-cache drafting and
verification against full cache. It is an online algorithm, distinct from
StateABI's offline scope-bound evidence workflow. Record the overlap without
adopting speculative/lossy-cache scope or repeating unverified novelty claims.

## 3. Standards, lifecycle and release cautions

### R15 — Inference State Transfer Manifest draft

[IETF Datatracker revision 00](https://datatracker.ietf.org/doc/draft-das-inference-state-transfer-manifest/00/).
The page reports an individual Internet-Draft; metadata was updated November 30,
2026 while the text is dated December 1. It is not an adopted IETF standard.
Compatibility/admission concepts overlap this domain. The author states a
pending Indian application `202631141999`, filed November 27, 2026; its legal
status and claims were not independently verified here. This is a legal-review
lead, not a finding about infringement, validity or freedom to operate.

### R16 — KVSP draft

[Revision 00 text](https://datatracker.ietf.org/doc/html/draft-li-kvcache-efficient-storage-00),
[submission history](https://datatracker.ietf.org/doc/draft-li-kvcache-efficient-storage/history/).
The history records version 00 on November 2, 2026. It addresses cache storage,
descriptors and transfer/session concerns. Treat it as an individual proposal,
not a finished standard or a requirement to build another wire protocol.
StateABI should describe how its evidence might accompany transports, without
claiming protocol conformance that has not been implemented.

### R17 — Dynamo integration lifecycle

[Official deprecation notes](https://docs.nvidia.com/dynamo/v1.7.1/reference/releases/deprecations).
The reviewed page contains a `v1.8.0 – Upcoming` section describing planned KVBM
removal after earlier deprecation. That upcoming entry must not be reported as
removal already completed in v1.7.1. This is a practical reason to pin integration
versions and verify current supported hooks before choosing a connector.

### R18 — Legal/name review boundaries

[WIPO PATENTSCOPE](https://www.wipo.int/en/web/patentscope) and
[USPTO comprehensive trademark-search guidance](https://www.uspto.gov/trademarks/search/comprehensive-clearance-search-similar-trademarks)
identify official research resources and the broader clearance task. This review
did not run a comprehensive register/claims or trademark search. Applicable
jurisdictions, ownership, license obligations and release decisions remain for
qualified review. Existing T12 leads are not converted into clearance here.

## 4. Synthesis and research still needed

Adopt independent implementation tests, explicit layout/position contracts,
native reuse observations, honest capability preflight and baseline comparisons.
Keep StateABI's measured identity, policy provenance, immutable readback and
conservative retest research. Avoid universal interoperability, first-of-kind,
production or legal claims.

The next evidence gaps are empirical: execute a frozen independent CPU pair;
measure natural changes/faults; complete an audited native connector experiment;
measure added value against feasible existing tools; and obtain independent
operator/customer feedback. More documentation cannot close those gates.
