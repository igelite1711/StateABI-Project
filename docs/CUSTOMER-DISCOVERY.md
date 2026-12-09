# T12 customer discovery and independent operator trial

Prepared 2026-12-08. **Completed interviews: 0.** The owner confirmed that no
interview notes exist. No people were contacted and no pilot was run. The
questions, criteria and template below are preparation, not customer evidence.
Public-source-informed probes were added on 2026-12-09; the interview count
remains zero. This supplements the existing [validation plan](T12-VALIDATION-PLAN.md) and
[unsent interview packet](T12-INTERVIEW-PACKET.md); those documents are preserved.

## Three prospective design-partner interviews

G3 in SA-001 requires three prospective design-partner interviews. Seek three
independent teams: a serving-platform operator, a team changing inference
engines/models frequently, and a managed inference or cache-infrastructure
provider. Record role and actual responsibility; an enthusiastic observer is
not necessarily a buyer. Obtain permission before recording or retaining any
identifying information. Keep proprietary prompts, caches and incidents local;
use redacted descriptions where possible.

Allow 45–60 minutes per discussion. Ask about past behavior before describing
StateABI. Separate exact quotations, interviewer interpretation and unanswered
questions. Do not suggest that 30% savings or production compatibility is proven.

1. Describe the last model, runtime or cache upgrade you operated. What changed,
   who approved it, and what checks actually ran?
2. When did saved state last produce a wrong or uncertain result? How was it
   detected? What evidence distinguished the cache from another cause?
3. How often do such changes occur? Which configurations account for most work?
   Ask for a redacted runbook or measured example if freely available.
4. How much elapsed time, compute cost and engineer time did the last check take?
   Record measured quantities and their source; label recollections as estimates.
5. What do you use now: full recomputation, engine tests, output comparisons,
   cache invalidation or another tool? What is already sufficient?
6. What evidence would make you trust a restored cache? What failure must a
   checker catch? Who decides when evidence is incomplete?
7. Can your engine expose real imported-token/recomputation counters and full
   logits? What performance, privacy or deployment limits would prevent this?
8. Where would a local report fit into an upgrade review? Who would maintain
   policies, investigate mismatches and withdraw obsolete evidence?
9. Who owns the operational budget and purchase decision? What alternative
   would receive that budget today? Do not infer willingness to pay from praise.
10. After showing the prototype's actual limits, would a small private evaluation
    address a specific upcoming change? Record a concrete next action and owner,
    or the reason for declining. No commitment is assumed from a conversation.

## Desk-research-informed probes — 2026-12-09

A bounded public-source scan in [T12-DESK-RESEARCH.md](T12-DESK-RESEARCH.md)
found public reports of silent KV-reuse correctness failures around block
boundaries, stale hashes, offload ordering, cross-request isolation, restarts,
hybrid recurrent state and transfer completion. Monitoring in the inspected
documentation was hit-rate and latency oriented. These are hypotheses from
public sources, not findings about the teams to be interviewed. Use the probes
below in addition to the ten questions, without presenting them as proof.

Configuration inventory (ask which are used and which are considered risky):

- hybrid attention/Mamba/GDN models, speculative decoding, resumable streaming;
- KV offloading across host, disk or object tiers; shared or cross-tenant caches;
- adapters/LoRA or per-tenant weights; cross-engine transfer;
- retained caches across model, engine, adapter or KV-layout changes;
- quantized or compressed KV.

Additional probes:

- Describe the last cached or restored request that produced a wrong, empty or
  unstable answer. How was it detected and how was the cache implicated?
- Did hit-rate, token or latency dashboards look normal during the incident?
- What immediate mitigation was used: disable cache/offload, restart, clear
  state, isolate a tenant, roll back or recompute? What did it cost?
- Have you left cache savings unused because safe reuse could not be established?
  What was the measured or estimated loss?
- What did the last model/engine/adapter/layout upgrade review actually check,
  who approved it, and how long did the checks take?
- Which configurations create most review work, and how often do they change?
- Who owns the cache configuration, who approves enabling it, and who owns the
  budget for test or incident reduction?
- Would the team require full logits, import/recompute counters, producer
  identity, policy provenance, immutable reports, retention or signatures?
- Which existing control already suffices: engine tests, canary, output checks,
  invalidation, vendor feature or research prototype?
- Would a local-only/offline evaluation fit security, latency and review
  constraints? What would make it unacceptable?

Record disqualifiers too: no cache reuse, no meaningful change cadence, no access
to counters or full outputs, or no operational/approval responsibility.

## Proposed decision rules (not measured outcomes)

These additional rules make the review actionable; they do not replace the
engineering gates in SA-001. Revisit only prospectively and record the reason.

| Gate | Evidence required | Current status |
|---|---|---|
| Discovery | Three independent team interviews, with roles and notes | 0/3; pending |
| Recurring problem | At least two teams describe a concrete repeated workflow and its current cost or incident | Unmeasured |
| Private pilot | At least one team agrees to a specific safe evaluation with an owner and baseline | None |
| Usability | Independent operator completes the tasks below; failures and assistance recorded | Not run |
| Release | Native engineering evidence, IP/name/license review and owner decision | Not cleared |

Praise, hypothetical interest and unverified savings are not positive gate
evidence. If the problem is rare, existing tools suffice or all teams cannot
expose required observations, revise scope or stop that product direction.
With no interviews, the present decision is to hold customer validation, not to
infer either demand or lack of demand.

## Independent operator trial protocol

The local documentation exercise below is preparation. The production operator
acceptance trial still requires the operator's own pinned host and audited
native import, as specified in T12-VALIDATION-PLAN.md. Neither is run here.

Use approved, non-sensitive local fixtures and a frozen version. Let the
operator follow documentation without coaching first; record assistance.
Have them inspect scope, run clean validation, diagnose a deliberately changed
cache, inspect and replay its report, identify an unsupported runtime change,
and inspect a withdrawal record without editing the original report. The
operator must distinguish a synthetic pass, an inconclusive outcome and
production permission. Never ask them to use experimental evidence to deploy.

Record task start/finish, active operator minutes, compute wall time, errors,
help requests, interpretation accuracy and whether the report changed their
decision. Compare with the team's existing process on the same approved task;
include setup, policy review, investigation and report review. Keep the original
baseline and negative timings. Publish no customer claim without permission.

Use [`customer-interview-template-v1.json`](../configs/customer-interview-template-v1.json)
as a blank note template in a new private file; `null` means unknown, not zero.
Keep contacts separately under the owner's control. No filled record or signed
commitment is supplied in this repository. After interviews, update the review
with traceable redacted evidence and a dated decision; do not overwrite this
zero-interview baseline.
