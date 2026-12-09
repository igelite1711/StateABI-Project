# T12 public-source desk research: KV-cache reuse operations

Research date: **2026-12-09**. Status: **desk research only; interviews remain
0/3.** This record inspects public documentation, issue reports, paper abstracts
and vendor pricing pages. It did not contact anyone, run an external engine,
reproduce a reported failure, upload data or perform legal/name clearance.
Public issue reports are self-reported and are not customer interviews. Nothing
here establishes demand, willingness to pay, production compatibility, novelty
or freedom to operate.

## Scope and method

The scan asked:

1. Is unsafe or stale KV-cache reuse a publicly documented operational problem,
   including silent failures?
2. Which configurations and failure mechanisms are reported?
3. What monitoring and controls exist today, and what do they miss?
4. What alternatives do teams appear to use when reuse is unsafe?
5. What economic incentives exist for reuse and for verification?
6. What can public sources say about buyer roles, budgets and evidence needs?
7. How close is published provenance/differential-checking work to StateABI?

Evidence rules:

- A **reported** claim is the source author's statement, not an independently
  verified fact. No issue or paper was reproduced here.
- GitHub issue text can be edited; documentation and pricing pages are mutable.
  All links were accessed on 2026-12-09 and should be rechecked before reuse.
- Issue authors' roles, employers and authority are not inferred. A public
  reporter is not a design partner, buyer or approver.
- Absence of a report is not evidence that a failure does not occur.
- A closed issue is not proof of a complete fix or of the absence of other
  faults. A merged fix is not evidence about deployed versions.
- Vendor performance and pricing are market context, not StateABI results or
  willingness-to-pay evidence.
- No public source was treated as legal, patentability, trademark or
  freedom-to-operate advice.

## Sources inspected

### Engine and cache issue reports

| Source | Observed report | Relevance | Limits |
|---|---|---|---|
| [vLLM #54193](https://github.com/vllm-project/vllm/issues/54193), opened 2026-08-28, closed 2026-09-06 via PR #54288 | Finished-request offload watermark included the sampled token whose KV slot was never written. With `offload_prompt_only=False`, a block-aligned finish could be stored as complete; later requests loaded the bad slot. Reporter describes silent cross-request KV poisoning, worse under speculative decoding, and routine triggering at scale. Retrieval-style tests passed. | Direct evidence of a silent correctness failure in a production-oriented KV offload path; content hashes alone did not establish valid state. | Self-reported, engine-specific, now closed with a fix; not reproduced here; deployed-version exposure unknown. |
| [vLLM #49377](https://github.com/vllm-project/vllm/issues/49377), opened 2026-07-21, closed 2026-10-06 via PR #59103 | Token truncation left stale `Request.block_hashes`; later prefix-cache lookups could serve KV under the old token identity and miss resident blocks under the new one. Report includes a deterministic pure-Python reproduction for resumable streaming sessions and notes adjacent connector/multimodal paths. | Identity/hash lifecycle can fail while the cache otherwise appears to operate; a cache hit is not proof of correct provenance. | Source-derived and script-reproduced by the author; no end-to-end wrong-output run in the report; engine-specific. |
| [LMCache #6673](https://github.com/LMCache/LMCache/issues/6673), updated 2026-11-19 | A Torch fallback copy path was not ordered with the transfer stream, so stores could write stale KV silently. The reporter measured 12/25 and 14/25 cached answers differing from cold answers on the same prompts; some were visibly corrupt. Blocking launches or a newer release changed the result to 0/25. | A transport/staging bug can persist poisoned state and produce repeatable wrong answers without an error. | Version-specific; one reporter's benchmark; not reproduced here. |
| [LMCache #4247](https://github.com/LMCache/LMCache/issues/4247) | `LMCacheMPConnector` reportedly corrupted shared-prefix requests for hybrid Mamba/GDN models under a specific vLLM/LMCache combination. Output was multilingual token salad; stores and retrieves reported success with no error. | Hybrid recurrent state and shared-prefix reuse create correctness risk beyond ordinary attention KV. | Version matrix is specific; issue text is a report, not an independent study. |
| [LMCache #4385](https://github.com/LMCache/LMCache/issues/4385) | With CPU plus disk tiers, returning long-context sessions reportedly received KV from other requests. In a 138-return load window only 14 answers contained their own session's needle (about 10%); no error or warning was logged. The reporter says MP mode resolved the reproduction. | Cross-request isolation can fail at the storage-tier boundary; high hit counts can coexist with wrong content. | One reproduction; later comment attributes the fix to MP mode; no monetary cost recorded. |
| [LMCache #4492](https://github.com/LMCache/LMCache/issues/4492), 2026-08-11 | After restarting the vLLM process while the LMCache server stayed up, a cached prompt returned fast, deterministic but wrong output. The reporter notes timing alone looked like a valid hit and a fresh prompt was correct. Later discussion links a hybrid-connector class of bug and poisoned L2 propagation. | Cross-restart reuse and provenance/context mismatch are plausible silent-failure sources; timing is not correctness evidence. | Root cause was not fully isolated by the original reporter; later analysis is another reporter's stack. |
| [LMCache #5675](https://github.com/LMCache/LMCache/issues/5675) | A hybrid Mamba/GDN plus speculative-decoding configuration reportedly degenerated deterministically when a request mixed a local prefix hit, an external load, and at least two locally computed chunks. Different prompts produced the same output bytes. The reporter describes a historical production event and says production keeps the connector off. | The strongest public signal that a team may choose to forgo cache savings to avoid silent corruption; also links hybrid state, spec decode and mixed hit paths. | Self-reported, configuration-specific; the production-event excerpt is the reporter's account, not an audit. |
| [LMCache #6778](https://github.com/LMCache/LMCache/issues/6778), created 2026-11-19, updated 2026-12-04 | About one multi-turn session in 750 was silently corrupted on a hybrid GDN/full-attention deployment. The traced case restored a chunk stored after decoding began; every later reply in that session was degenerate. No deterministic reproduction was available. | Rare, load-dependent silent corruption can evade small tests and needs retention/provenance thinking. | No deterministic repro; about 3 corrupted sessions in about 2,240; not reproduced here. |
| [LMCache #6136](https://github.com/LMCache/LMCache/issues/6136) | Mooncake P2P reuse reportedly produced garbled output while the response reported the expected number of cache-hit tokens. The reporter traced a completion-semantics mismatch and says a whole-batch wait fixed limited retests. | Hit counters can be truthful about tokens requested but misleading about whether usable state arrived; completion and correctness are separate. | Limited diagnostic sample; vendor/connector-specific. |

### Cache documentation and observability

| Source | Observed content | Relevance | Limits |
|---|---|---|---|
| [vLLM Automatic Prefix Caching](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html), accessed 2026-12-09 | Reuses only the longest full-block prefix; each block hash covers every earlier token, so one changed token recomputes that block and all later blocks. Documents `vllm:prefix_cache_hits` / `prefix_cache_queries` and per-request cached-token counts. Notes APC speeds prefill, not decode. | Official engine behavior and the standard hit-rate metric; the metric measures reuse, not semantic correctness. | Mutable developer-preview documentation; no failure statistics. |
| [LMCache metrics reference](https://docs.lmcache.ai/production/observability/metrics.html), accessed 2026-12-09 | Provides retrieve/store/lookup counters, requested and hit tokens, hit-rate gauges and per-request histograms; MP metrics include `model_name` and `cache_salt` attributes. | Production monitoring is performance- and reuse-oriented; no listed metric directly proves restored state matches native computation. | Metrics list is not a safety guarantee; docs do not quantify silent-failure rates. |
| [NVIDIA Dynamo KVBM guide](https://docs.nvidia.com/dynamo/v1.4.2/knowledge-base/modular-components/kvbm/kvbm-guide), accessed 2026-12-09 | Describes a write-through KV block manager spanning GPU, host, disk and object tiers for vLLM/TensorRT-LLM; lists matched-token, offload/onboard and hit-rate metrics; warns that a misconfigured write-through cache can churn or degrade performance. | Shows industrial investment in KV reuse and multi-tier operation, plus operational complexity that a correctness workflow would have to fit. | Versioned vendor documentation; no correctness metric or independent evaluation here. |

### Papers and benchmarks

| Source | Observed content | Relevance | Limits |
|---|---|---|---|
| [arXiv 2611.14051](https://arxiv.org/abs/2611.14051), submitted 2026-11-10 | Reuses caches across four model updates, with a DeepSeek-V4-Flash case study. Reports median time-to-first-token speedups of 2.10-5.08x on three long-prefix QA benchmarks when source caches exist, but retrieval accuracy varies from near-native to large losses. Introduces Functional Cache Divergence; first-token agreement does not ensure answer or stopping agreement. | Public evidence that cross-version reuse can be economically large while behavior fidelity is task-dependent; supports explicit compatibility evidence. | Abstract-level inspection only; not reproduced; one model family and selected benchmarks. |
| [arXiv 2609.38706](https://arxiv.org/abs/2609.38706), submitted 2026-09-30 | Systematic study of "provenance-blind" shared KV reuse. Audits three vLLM connectors; experiments span vLLM and two SGLang releases, 12 models from 7 families and over 160 configurations. Reports cross-adapter collisions reducing accuracy from 0.94 to 0.64, incompatible KV representations reducing reasoning accuracy to zero, and salt omission enabling 93% prompt identification from timing. Proposes a KV provenance contract and a differential checker, implemented in vLLM and SGLang 0.5.20. | Closest published operational prior art. Directly overlaps provenance binding, differential checking and shared-cache correctness. StateABI cannot claim this category as novel without a precise comparison. | Abstract-level inspection; reported results not reproduced; implementation details and claims need source-level review before any differentiation statement. |
| [arXiv 2609.10266](https://arxiv.org/abs/2609.10266), v2 2026-09-27 | KVShareArena benchmark covers reuse across changed preceding contexts and model checkpoints, with 2,150 questions, five LLMs, six LLM pairs, 33 model-dataset settings and 11 repair/compression methods. Reports that quality loss and repair effectiveness depend on the model, even between two 8B models, and that a trained repair adapter lost quality in 12 of 18 pair-dataset tests. | Public benchmark evidence that cross-context and cross-checkpoint reuse quality is not uniform and needs per-case evaluation. | Abstract-level; benchmark scope is not StateABI's exact-cache evidence scope; not reproduced. |

### Cache economics

| Source | Observed content | Relevance | Limits |
|---|---|---|---|
| [OpenAI API pricing](https://platform.openai.com/docs/pricing), accessed 2026-12-09 | Standard cached-input prices are far below base input (for example, $0.40 versus $8.00 per 1M tokens for `gpt-6.2-astra`; $1.00 versus $10.00 for `gpt-6-astra`), with separate 30-minute and 12-hour cache-write prices. | Cache reuse is a first-class priced lever for managed inference; the economic incentive for reuse is large. | Vendor list pricing is mutable and does not measure a customer's self-hosted savings or willingness to pay for verification. |
| [Anthropic prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), accessed 2026-12-09 | Cache reads are 0.1x base input for standard models (0.05x or 0.025x for some newer models); 5-minute cache writes are 1.25x and 1-hour writes 2x. TTL, minimum lengths and invalidation rules are documented. | Quantifies reuse incentives and shows that cache lifetime/invalidation policy is already an operational concern. | Vendor-specific; no evidence that teams would buy a separate verification tool. |
| [Google Gemini context caching](https://ai.google.dev/gemini-api/docs/caching), accessed 2026-12-09 | Implicit caching advertises 95% lower cached-input cost on Gemini 4 and up to 90% on Gemini 3/2.5, no storage fee, best-effort retention and minimum token floors. Documents request fields that invalidate prefixes. | Reinforces the scale of cache economics and the operational fragility of prefix identity. | Vendor documentation; no correctness or customer-demand evidence. |

## Findings

1. **Silent KV-reuse correctness failures are publicly reported across engines.**
   The vLLM and LMCache reports cover block-boundary watermark errors, stale hash
   identities, copy ordering, cross-request contamination, restart mismatch,
   hybrid recurrent state, speculative decoding and transfer completion. Several
   explicitly say no error was logged or that hit counters looked normal. This is
   a real failure class in public reporting, not a customer finding.

2. **The failure modes are operationally hard to detect.** Reports describe
   intermittent or deterministic quality degradation, tests that pass because the
   poisoned values are statistically plausible, and timing/hit-rate signals that
   look healthy. The reported diagnostics usually compare cold and cached answers
   or inspect state paths; production monitoring appears performance-centric.

3. **Current observability does not directly prove semantic correctness.**
   vLLM APC and LMCache expose rich hit/token/latency metrics, and Dynamo KVBM
   exposes tier and hit metrics. None of the inspected documentation lists a
   metric that establishes "the restored state reproduces native behavior." One
   issue reports correct-looking hit-token counts with garbled output. This is
   the clearest gap StateABI could address, but it is also where published
   provenance/differential work already competes.

4. **Cross-version and cross-checkpoint reuse is the strongest public economic
   case.** The 2026 papers report large TTFT gains and substantial behavioral
   risk; managed providers price cached input at roughly 5-10% of base input.
   This supports asking teams how they decide whether a cache written by an older
   model, adapter, engine or layout is safe to reuse.

5. **Published prior art is close.** arXiv 2609.38706 already combines provenance
   binding with a differential checker in vLLM and SGLang, and KVShareArena
   benchmarks cross-context/checkpoint reuse. StateABI must not claim to have
   invented provenance, differential checking, selective retesting or cache
   compatibility as a category. A defensible differentiation question remains
   narrow: whether scoped offline evidence, immutable policy/report provenance
   and selective retest economics add measurable value without missing full-suite
   failures.

6. **Public sources cannot establish demand, roles, budgets or willingness to
   pay.** Issue authors may be engine contributors, operators or bystanders; their
   authority is unknown. No inspected source measures internal retest time,
   engineer cost, procurement, approval ownership or a purchase decision. Vendor
   cache discounts show why reuse matters, not why a customer would buy StateABI.
   The three design-partner interviews remain the required next evidence.

## Hypotheses to test in interviews (not findings)

These are candidate explanations suggested by public reports. They are not
validated and must not be presented as interview results.

- **H1:** Teams using KV offloading, shared cache tiers, hybrid attention/Mamba
  models, speculative decoding or resumable sessions have experienced silent or
  unexplained quality regressions after a cache hit.
- **H2:** Hit-rate, token and latency dashboards are the main production
  monitoring; semantic correctness is checked ad hoc, by canary or not at all.
- **H3:** The usual mitigations are operational: disable the cache or connector,
  restart or watchdog, isolate tenants with salts, pin versions, avoid partial
  reuse, or fall back to full recomputation.
- **H4:** Model, engine, adapter or layout changes create a recurring approval
  decision where selective evidence could save time, but the review cost and
  failure cost are unmeasured.
- **H5:** A local-only, offline tool could fit only if it respects SLOs, privacy,
  keys, retention and existing approval paths; budget ownership is unknown.
- **H6:** Existing engine fixes, vendor controls and research prototypes may be
  "good enough", leaving little incremental value for a separate tool.

## Interview-guide refinements (2026-12-09)

Add these probes to the prepared discovery guide without leading with StateABI,
the 30% target or a claimed product category.

### Configuration inventory

Ask which of the following are in use, and which are considered risky:
hybrid attention/Mamba/GDN models; speculative decoding; KV offloading across
host, disk or object tiers; shared or cross-tenant prefix caches; adapters/LoRA
or per-tenant weights; resumable or streaming sessions; cross-engine transfer;
model or checkpoint updates with retained caches; quantized or compressed KV.

### Incident and detection probes

- Describe the last time a cached or restored request produced a wrong, empty or
  unstable answer. How was it detected, and how was the cache implicated rather
  than another cause?
- Did hit-rate, token or latency dashboards look normal? What did they show?
- What did you do immediately: disable caching/offloading, restart, clear state,
  isolate a tenant, roll back, or recompute? What did that cost?
- Have you ever chosen to leave cache savings on the table because you could not
  establish that restored state was safe? What was the measured or estimated
  loss?
- What would have caught the problem earlier, and what evidence would you trust?

### Change-control and cost probes

- Walk through the last model, engine, adapter or cache-layout upgrade. Who
  approved reuse, what checks ran, and how long did they take?
- What is the measured full-retest time, compute cost and engineer time? Is the
  number recorded or recalled? What release or work does it block?
- Which configurations account for most of the review burden? How often do they
  change?
- Who owns the cache/offload configuration, who approves enabling it, and who
  owns the budget for test or incident reduction?

### Evidence and adoption probes

- Would you need full-vocabulary logits, imported-token/recompute counters,
  producer identity, policy provenance, immutable reports, retention or
  signatures? Who would review them?
- Would a local-only/offline workflow fit your security and deployment model?
  What added latency, storage or operator effort is unacceptable?
- What existing control (engine tests, canary, output checks, invalidation,
  vendor feature, research prototype) already solves this? What would make a
  separate tool not worth adopting?
- After seeing actual limits, would a small private evaluation address a specific
  upcoming change? Record a concrete next action and owner, or the reason for
  declining.

### Disqualifiers and notes

Record no-reuse workloads, no meaningful change cadence, no access to counters or
full outputs, and participants without operational or approval responsibility.
Note the configuration, detection signal, mitigation, measured cost, decision
owner and existing alternative. Separate quotations from interpretation.

## What this changes

- T12 remains **0/3 interviews**. No interview, outreach, operator trial, upload,
  publication or legal/name clearance occurred.
- The public evidence strengthens the problem hypothesis but does not establish
  demand, novelty, production compatibility or a go decision.
- The closest prior art is arXiv 2609.38706; any future differentiation statement
  must compare against it specifically.
- The next evidence is still empirical: three interviews, an independent operator
  trial, native T11 engine evidence and formal IP/name/license review. More desk
  research cannot close those gates.

## Source-access record

All sources were accessed on 2026-12-09 through public web retrieval. The search
queries included:

- `KV cache reuse correctness production incident LLM inference engine`
- `vLLM prefix caching incorrect output GitHub issue cache invalidation`
- `LMCache production failure cache stale incorrect results incident`
- `LLM inference KV cache compatibility model upgrade rollout testing`
- `LMCache official documentation observability metrics cache hit rate production`
- `NVIDIA Dynamo KVBM guide KV cache manager official documentation offload reuse`
- `OpenAI API pricing cached input`, `Anthropic prompt caching pricing`,
  `Gemini context caching pricing`

No source code, cache, prompt, credential or production log was uploaded. No
third-party engine was installed. One earlier LMCache search returned HTTP 429
and was retried successfully through a narrower query.
