# T12 customer discovery and independent operator trial

Prepared 2026-12-08. **Completed interviews: 0.** The owner confirmed that no
interview notes exist. No people were contacted and no pilot was run. The
questions, criteria and template below are preparation, not customer evidence.
This supplements the existing [validation plan](T12-VALIDATION-PLAN.md) and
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
