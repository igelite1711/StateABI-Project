# T12 discovery, prior-art, IP and name review

Review date: 2026-12-08. **Desk review and interview preparation completed;
customer validation and legal/name clearance remain open.** Interviews: 0,
confirmed by the owner. This is a preliminary public-source screen, not a
patentability, infringement, freedom-to-operate or trademark opinion. No source
code, caches or private prompts were uploaded. No outreach, registration,
publication or final license choice occurred. A later 2026-12-09 public
operator-issue addendum is included below; it is still desk research and does
not change the zero-interview status.

## Evidence and implications

The following sources were inspected at documentation, abstract, metadata or
README level. Their reported experiments were not reproduced here. Changing
web pages are cited with the review date; inspected GitHub file blobs are noted
where available. No broad novelty claim follows from this limited search.

| Public source | Observed overlap | Implication for StateABI |
|---|---|---|
| [LMCache cross-engine example](https://github.com/LMCache/LMCache/blob/dev/examples/kv_cache_reuse/share_across_engines/README.md) | SGLang-to-vLLM cache reuse with concrete release/model pins | Cache transport between engines is existing work. See the scoped [T11 design](T11-CROSS-ENGINE.md) |
| [vLLM KV offloading documentation](https://docs.vllm.ai/en/latest/features/kv_offloading_usage/) | Canonical cache representation and format identity | Do not claim a general canonical KV format as novel |
| [Compatibility Manifest and Admission Gate draft, version 00](https://datatracker.ietf.org/doc/draft-das-inference-state-transfer-manifest/00/) | Model/tokenizer/geometry/precision/prefix bindings and destination admission context | Direct conceptual overlap with compatibility manifests and admission checks; individual informational draft, not an approved standard |
| [Ekka, v2](https://arxiv.org/abs/2606.04594v2) | Differential diagnosis through aligned intermediate execution states | General silent-error diagnosis and state comparison already have related work |
| [Shared KV cache correctness report](https://arxiv.org/abs/2609.15021v1) | Stream dependency and packed-page correctness in shared cache paths | Native synchronization/layout faults need actual engine controls |
| [Shared KV provenance report](https://arxiv.org/abs/2609.38706v1) | Context-bound descriptors and differential checking for shared cache provenance | Producer identity/provenance is a crowded area; map exact claims before asserting differentiation |
| [infer-check README](https://github.com/NullPointerDepressiveDisorder/infer-check/blob/main/README.md) | Differential engine checks, numerical comparison, determinism and reporting | A generic inference comparison/reporting tool is not sufficient differentiation |
| [Rothermel and Harrold, 1998](https://digitalcommons.unl.edu/csearticles/11/) | Safe regression-test selection and empirical comparison with full retesting | Selection and its economics predate this project; StateABI's cache-specific benefit still needs evidence |
| [US20260039634A1](https://patents.google.com/patent/US20260039634A1/en) | Patent application publication titled “Secure sharing of key-value cache,” published 2026-02-05 | Relevant search lead, not a determination about claims, legal status or infringement |

The inspected infer-check README blob was
`8f807e0f7fc707a25868314d7dec08b0b64bb3af`. Its documented backend capabilities
and roadmap must not be treated as a locally validated implementation. The
LMCache source blob identities are retained in the T11 plan.

The IETF draft, dated 2026-12-01, includes the author's assertion of pending
Indian application **202631141999**, filed 2026-11-27. This review did **not**
verify that application in an official register, examine its claims or establish
its status. The assertion is an unresolved diligence item, not proof of a grant
or a reason to declare StateABI infringing. The US publication above likewise
requires family, claims, jurisdiction and status review in official records.
Use [WIPO PATENTSCOPE](https://www.wipo.int/en/web/patentscope) and relevant
national registers with qualified advice for that next stage.

## Name screen

Public searches for `"StateABI"`, `"StateABI" software trademark` and
`"State ABI" software` found existing code identifiers, including
[`stateAbi` in dfuse's API](https://dfuse-io.github.io/client-js/interfaces/dfuseclient.html)
and [`StateAbi` fields in a Go API](https://pkg.go.dev/lamp.eilmer.si/pkg/api).
These are discoverability/overlap leads, not proof of trademark ownership,
confusion or name availability. Retain **StateABI as an internal working name**;
do not describe it as cleared.

No comprehensive official mark, similar-name, domain, company-register or
common-law search was completed. Target launch countries and goods/services
have not been selected. Follow the [USPTO comprehensive-search guidance](https://www.uspto.gov/trademarks/search/comprehensive-clearance-search-similar-trademarks)
and inspect the [WIPO Global Brand Database](https://www.wipo.int/en/web/global-brand-database)
plus relevant national registers before a public naming decision. Searching the
web, or finding no exact registered mark, would not alone establish clearance.

## Possible differentiation to test

The defensible research question is narrower than “safe cache reuse”: can
explicit dependency evidence select which cache compatibility tests must rerun,
preserve original evidence provenance and reduce total review/testing cost
without missing the full suite's failures? This is a hypothesis, not a novelty
or commercial finding. The completed T10 reference study recorded 12.987%
software savings; the newer v6 cold-process study reports 24.601%, still below
30%, with unresolved deliberately unknown dependencies and unmeasured human
cost. These different designs are not a causal v5-to-v6 speedup comparison.
Independent engine and natural-change evidence are
still absent. Existing provenance and regression-selection work must be mapped
against any proposed claims rather than dismissed by terminology.

## Public operator-issue desk research addendum — 2026-12-09

A later bounded public-source scan is recorded in
[T12-DESK-RESEARCH.md](T12-DESK-RESEARCH.md). It inspected vLLM and LMCache
issue reports, cache observability documentation, Dynamo KVBM material, three
2026 papers and vendor cache pricing. It found repeated public reports of silent
KV-reuse correctness failures, hit-rate-centric observability and substantial
cross-version reuse economics. These are self-reported public sources, not
interviews, reproductions or customer evidence; interviews remain 0/3 and no
gate changes.

The closest new prior-art lead is [arXiv 2609.38706](https://arxiv.org/abs/2609.38706),
which combines provenance binding with a differential checker in vLLM and
SGLang. Any future differentiation claim must compare against that work
specifically rather than claiming the category as new. The scan also refines the
prepared interview probes around silent failures, monitoring blind spots,
hybrid/speculative/offloaded configurations, operational mitigations and
measured retest cost; it does not establish demand, willingness to pay or
production compatibility.

## Decision and remaining gates

**Current recommendation: continue private, bounded research; hold public or
commercial release and compatibility/savings claims.** This is a project
readiness recommendation, not a legal prohibition. The owner retains the final
release/name/license decision. No external action is authorized by this file.

| Gate | Actual status | Needed evidence |
|---|---|---|
| T10 delivery | Implemented and evaluated | Preserve negative H2 result and full-retest default |
| T11 native integration / G3 technical part | Blocked: available Windows and CPU-only Ubuntu hosts lack the two required 80 GB NVIDIA GPUs; missing hooks | Pinned native import, full observations, calibrated policy and independently observed cache use |
| Public operator-issue scan / T12 desk research | Completed 2026-12-09; not interviews | Repeatable interview evidence and operator trial still required |
| Three design-partner interviews / G3 discovery | 0/3 | Conduct and document interviews; [prepared protocol](CUSTOMER-DISCOVERY.md) |
| Independent operator usability | Not run | Observed task completion, interpretation, assistance and review effort |
| Prior-art/IP review / G4 | Preliminary screen only | Claims-to-feature chart, official family/status checks and qualified advice in chosen jurisdictions |
| Name and project license / G4 | Not cleared/selected | Relevant register/common-law review, dependency/distribution inventory and owner decisions |
| Commercial demand and savings | Unvalidated | Concrete customer workflow, baseline, pilot commitment and fully costed evaluation |

The next review should retain dated evidence for each gate and explicitly
decide continue, revise or stop. Do not turn an interview template into a
completed interview or this desk review into legal clearance. T12 as a whole
remains open until the missing evidence is obtained.
