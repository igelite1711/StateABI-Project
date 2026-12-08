# SA-001 — Research and Innovation Specification

## Consolidated specification v0.2 — 2026-12-08

Historical specification preserved below. [SA-004](SA-004-engineering-spec-v0.2.md)
is the current consolidated target design; this document retains its original
research/requirement/milestone IDs. [Implementation status](IMPLEMENTATION-STATUS.md)
and dated results determine actual capability. Do not infer support from a
historical proposed interface, dependency or milestone ordering.

**StateABI 2.1 | Revision 0.1 | 2026-12-06 | Draft for engineering review**

## 1. Decision and research scope

StateABI Verify is a proposed offline qualification tool for reusing transformer KV state across explicitly identified runtime configurations. Its first contribution hypothesis is Dependency-Bound State Qualification (DBSQ): bind each observation to an explicit dependency set, conservatively invalidate affected observations after changes, and determine whether the resulting evidence supports a version-specific reuse decision. This is a research hypothesis, not a claim of novelty, patentability or a universal correctness guarantee.

Start with one decoder-only architecture, single-sequence text input, fixed weights, full causal attention, FP32 on CPU, and explicit token IDs. Use small deterministic synthetic fixtures before one pinned open-weight checkpoint. Exclude quantization, sharding, sliding windows, multimodal input, adapters, training, cross-model transfer and live production state. A CPU result cannot establish GPU or fleet compatibility.

## 2. Prior art and differentiation

| Existing work | Overlap | Required response |
|---|---|---|
| LMCache cross-engine example [1] | Actual SGLang-to-vLLM cache sharing and text comparisons | Use as a later integration baseline; transfer is not our invention |
| vLLM canonical layout [2] | Shared representation and config-derived storage identity | Avoid new tensor exchange standard |
| IETF individual Internet-Draft [3] | Compatibility manifests, admission gating, conformance and cost checks | Do not claim these mechanisms as original; assess IP before release |
| Ekka [4], infer-check [5] | Differential diagnosis/testing of inference engines | Compare against output-only and full differential testing; avoid building a generic debugging tool |
| Shared KV cache correctness [6], provenance research [7] | Cache-specific failure analysis and identity binding | Include provenance and integrity as controls, not novel contributions |
| Regression test selection [8] | Dependency-aware retesting | Evaluate cache-specific dependency semantics and qualification lifecycle rather than claiming test selection itself is new |

Open question: does a cache-specific evidence model measurably improve retesting efficiency and operational decisions beyond a normal regression suite with configuration hashing? A literature and patent search, direct comparison and customer validation are still required.

## 3. Experimental object and safety boundary

A qualification is directional: (producer fingerprint, consumer fingerprint, state contract, transform ID, workload suite digest, policy digest, harness digest, trust domain). A qualification is an observation about defined experiments, not a promise about every future input or proof of semantic equivalence. Never infer A→C from A→B and B→C. An old qualification cannot authorize a changed configuration without a newly evaluated evidence bundle. In v0.1 every changed executable dependency is presumed capable of affecting every behavioral test unless a narrower scope is explicitly reviewed and supported by the experiment design. Unknown dependencies, changed harness/policy, incomplete records or unexplained nondeterminism trigger full retesting or an inconclusive verdict.

A clean destination execution is the reference for reuse correctness, not a universal oracle of model accuracy. A clean destination could itself be faulty; later compare clean engines separately. SHA-256 detects byte mismatch against a trusted digest, not malicious substitution of both state and metadata. Local evidence assumes a trusted host and storage; it is not an attestation service.

## 4. Candidate mechanism: DBSQ

1. Construct canonical, versioned environment and state fingerprints; separately bind token sequence, positions, mask semantics and weight/config identity.
2. Describe each test with required dependency identifiers and dependencies' values. Record adapter, harness, test definition, workload and policy identities on all behavioral evidence.
3. Build a reverse index from dependency IDs to evidence/test IDs. Explicit wildcard dependencies represent unknown or shared effects.
4. Diff old and candidate snapshots. Select all tests with intersecting dependency IDs; select all for incomplete coverage, wildcard changes, or policy/harness changes. Always rerun mandatory smoke controls for a changed candidate.
5. Reuse prior observations only if all recorded inputs and the reviewed dependency contract remain equal. Preserve their original execution provenance; label inherited observations explicitly. Do not relabel them as freshly measured. A candidate bundle in experimental mode is compared to a full run before being trusted.
6. Aggregate complete required evidence under one explicit policy; reject hard violations, return inconclusive on missing/unstable evidence, otherwise qualify within the tested scope. Generate a new report ID. Retain historical reports unchanged.

Formal notation: tests T; observed changed fields Δ; dependency set D(t); mandatory controls M. Candidate selection S = M ∪ {t ∈ T : D(t) intersects Δ}. If the assumptions are incomplete, S = T. A safe selection relative to T requires every test whose outcome could change to be included; this condition is not established merely by listing dependencies. In v0.1 use this only as an experimental selector, not as automatic deployment approval.

A useful initial case is changing the serializer or layout adapter: manifest/schema and round-trip tests must rerun, and behavioral tests rerun if reconstructed tensor values or runtime effects may change. Pure report-rendering changes may permit inherited numerical observations, but must still revalidate rendering/report integrity. Savings only on report-only changes would be insufficient evidence of meaningful infrastructure benefit.

## 5. Controlled differential continuation

For token prefix P of length n and fixed continuation C = (c1…ck), construct the destination clean baseline and candidate imported cache representing exactly P. Compare next-token logits after consuming c1, then c2, etc., under teacher forcing. At step j both paths must represent P+c1…cj; compare full vocabulary logits for the distribution predicting the subsequent token. Do not compare the logits emitted during producer prefill to the destination's post-c1 logits. For the first-token boundary use a separate protocol that imports state for P[:-1] and feeds P[-1] to both paths. Use fresh caches per case; no stochastic sampling in primary comparisons.

Compute centered logit max absolute error (subtract each vector's mean in float64), KL(P_ref || P_candidate) via log-softmax, raw maximum error for diagnosis, and top-1 agreement. Reject nonfinite outputs and shape mismatches. Treat near-tie token changes as numerical evidence rather than automatically inferring semantic failure; strict initial policy may reject them. Thresholds are fixed before holdout tests, derived from repeated clean controls and justified; no post-hoc widening to make a candidate pass. A failing clean control makes numerical qualification inconclusive, never qualified.

## 6. Hypotheses and experiments

| ID | Hypothesis | Initial falsification criterion |
|---|---|---|
| H1 | Teacher-forced state comparison exposes some shape-valid corruptions missed by metadata checks | No additional detection against metadata plus trusted checksums in the tested fault classes |
| H2 | Dependency-aware selection reduces retest cost on representative changes | Less than 30% aggregate wall-clock reduction, or any full-suite failure missed by selection on the holdout |
| H3 | Evidence binding prevents stale or wrong-scope approvals | Any stale/policy-mismatched/incorrect-direction evidence authorizes reuse in tests |
| H4 | Engineering teams find qualification evidence actionable | No credible recurring workflow or measurable pilot benefit |

H1 must distinguish payload corruption with stale hash (integrity alone should catch it) from plausible incorrect producer output with recomputed valid hash (behavioral detection may add value). Include perturbations that produce identical greedy text but differing logits, if found. Do not count a perturbation with no measurable effect as a missed failure without a predeclared oracle.

### Experiment design

- Baselines: metadata+checksum; greedy token agreement; full teacher-forced suite; full suite with configuration hashing; DBSQ experimental selection. Compare on the same fixtures and fault variants. Use infer-check or a documented equivalent baseline where its interfaces permit a fair comparison.
- Cases: 32 development prefixes and 64 held-out prefixes (proposed sizes), varying token lengths (1, 8, 32, 64, 128), repetition and random seed. Fixed continuation of 8 tokens, plus explicit first-token boundary. All token IDs within vocabulary; avoid real customer prompts.
- Change families: layout permutation; serializer change; dtype declaration mismatch; prefix/position/mask mismatch; swapped layer/head; weight/config mismatch; coherent incorrect cache with valid digest; truncated file; NaN/Inf; report-only change; untracked dependency; adapter/harness upgrade.
- Separate known-valid reversible transformations from invalid state; include realistic runtime upgrades later. Use a seeded development/holdout split and do not tune on holdout. Record actual affected test outcomes using full retest on every experiment. Simulate selection in parallel or separate run; report its standalone time, not the cost of experimental ground truth as if it were deployment overhead.
- Measure case-level false approvals, false rejects, missed full-suite failures, wall time (median/p95), CPU time, peak memory and report completeness. Include fingerprint/selection costs. Repeat performance runs at least five times after warmup; report machine and dependency versions. Report counts, denominators, uncertainty and per-fault results rather than only pooled percentages.

If zero misses occur in n independent representative trials, one-sided exact 95% upper bound is 1−0.05^(1/n). Correlated fixture variants are not independent; report clusters and avoid broad risk claims.

## 7. Decision gates

G0: reproducible clean controls, traceable prior art and scope reviewed. G1: actual cache extraction/restoration with valid control passes and hard negatives rejected. G2: compare selection to full retest; no observed missed failures in holdout and target savings on meaningful changes; otherwise retain full retest and revise/reject DBSQ. G3: independently implemented production runtime integration (real cache hit proved), benchmark and three prospective design-partner interviews. G4: IP/name review, licensing and customer validation before public claims or commercial release.

## 8. Risks and ownership

Technical lead owns reference implementation and adapter independence; research lead owns frozen datasets, thresholds and evaluation; security reviewer owns trust assumptions; founder owns customer discovery and IP/name review. Roles are proposed, not assigned to actual people. If dependencies cannot be reliably captured, use full requalification. If a real cache-hit cannot be observed, report experiment invalid. If comparable tools already offer the same evidence workflow, pivot toward a focused test integration or stop. Do not build enterprise infrastructure until evidence supports it.

## 9. Public references (reviewed 2026-12-06)

1. LMCache cross-engine example: https://github.com/LMCache/LMCache/blob/dev/examples/kv_cache_reuse/share_across_engines/README.md
2. vLLM KV offloading documentation: https://docs.vllm.ai/en/latest/features/kv_offloading_usage/
3. Individual Internet-Draft, Compatibility Manifest and Admission Gate for Cross-Model KV Cache and Latent State Transfer: https://datatracker.ietf.org/doc/draft-das-inference-state-transfer-manifest/00/ (not an approved standard).
4. Ekka: https://arxiv.org/abs/2606.04594
5. infer-check: https://github.com/NullPointerDepressiveDisorder/infer-check
6. Shared KV Caching for Replicated 27B Inference: https://arxiv.org/abs/2609.15021
7. Preserving Provenance in Shared KV Caches: https://arxiv.org/abs/2609.38706
8. Rothermel and Harrold, Empirical Studies of a Safe Regression Test Selection Technique: https://digitalcommons.unl.edu/csearticles/11/

The review is preliminary and includes preprints and evolving documentation; pin exact commits and revisions during implementation. No patent search, market interviews or benchmarks have been completed.
