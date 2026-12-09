# T12 validation plan: interviews and independent operator trial

Status: **interviews and operator trial planned, not run.** No outreach,
interview, operator trial, upload, publication, name clearance or customer
validation has occurred. A subsequent preliminary public-source screen and
release-readiness recommendation are recorded in [T12-REVIEW.md](T12-REVIEW.md);
that screen is not legal clearance. A later 2026-12-09 public operator-issue scan
is in [T12-DESK-RESEARCH.md](T12-DESK-RESEARCH.md); it is not interview evidence
and does not change the 0/3 interview count. Nothing in this interview plan is a
customer finding or demand estimate.
Ready-to-use, unsent templates are in `T12-INTERVIEW-PACKET.md`.
Additional neutral questions, prospective pilot criteria and a blank structured
note template are in [CUSTOMER-DISCOVERY.md](CUSTOMER-DISCOVERY.md).
Owner-invited hardware, engine, incident and interview contributions are routed
through [EXTERNAL-VALIDATION.md](EXTERNAL-VALIDATION.md); no external evidence has
been received and the 0/3 interview count is unchanged.

## Decision gates

T12 covers the proposed G3 customer/operator portion and G4 preparation in
`docs/SA-001-research.md`: independent production-runtime integration with a
proved cache hit, a benchmark, and three prospective design-partner interviews;
then IP/name review, licensing and customer validation before public claims. A
T11 engine result is not required to start interviews, but no interview result
can substitute for T11 import evidence.

## Three prospective design-partner interviews

Purpose: test whether the proposed qualification workflow solves a recurring,
costly problem and what evidence a prospective user would actually require.
Interviews are discovery, not marketing, and do not authorize a production
claim.

### Participants

- Three people who currently operate, review or approve LLM inference caches in
  a prospective design-partner organization.
- Prefer one inference/platform engineer, one reliability/security reviewer and
  one engineering manager per organization where possible.
- Do not recruit minors, existing customers without consent, or paid
  testimonial sources.

### Consent and data handling

- Explain the purpose, voluntary participation, expected 45-60 minute duration
  and how anonymized notes will be used.
- Obtain explicit consent before recording. Offer a no-recording option.
- Keep raw notes and recordings local. Use pseudonyms in shared summaries.
- Do not collect secrets, customer prompts, production logs or personal data
  beyond role and workflow.
- Do not publish quotes or organization names without written approval.

### Interview outline

1. Current cache/KV reuse workflow: engines, models, hardware and change rate.
2. How the team decides a cached state is safe to reuse today, and who approves
   that decision.
3. Recent incidents, near misses or false assumptions about cache validity.
4. Time and cost of full retesting versus selective checks; where savings
   would matter.
5. Evidence the team would require from a third-party tool: identity, logits,
   counters, reports, retention, signatures and audit access.
6. Trust boundary: local-only/offline operation, key management, data handling
   and willingness to run a pinned external engine.
7. Constraints on an independent operator trial: host, model, data, change
   windows and approvals.
8. Buying or adoption criteria, and reasons the team would reject the approach.

### Analysis and decision record

- Transcribe only consented, de-identified notes.
- Separate observations from interpretations; record disagreements and refusals.
- Report the number of interviews actually completed.
- A go signal requires all three interviews completed and at least two
  participants describing a recurring, high-cost cache-validity decision that
  the proposed evidence could materially improve.
- A stop or pivot signal includes no recurring problem, a requirement for
  incompatible hosted/online access, or a cheaper existing control.
- Do not infer a demand or go conclusion from fewer than three interviews.

## Independent operator trial protocol

The trial must be performed by an inference engineer on their own pinned host,
using only the documented workflow. It is an acceptance and usability trial of
the local procedure and intake contract, not a benchmark of the operator's
engine.

### Prerequisites

- A pinned engine/model/adapter and an audited KV import hook.
- Full-vocabulary FP32 output access, or a recorded finding that the trial
  cannot proceed. Top-k output is insufficient for numerical acceptance.
- A clean local copy of this project and the operator's own cache directory.
- Agreement to keep raw data local and to report failures without uploading
  production inputs.

### Tasks for the operator

1. Read `docs/WORKFLOWS.md` and set up the documented environment without
   undocumented help.
2. Capture a cache entry and resume it for the same prefix/continuation.
3. Attempt a failed runtime upgrade or identity mismatch and explain the
   refusal.
4. Review the policy and evidence record; state what is and is not proven.
5. Replay/verify the record and withdraw or supersede it using the lifecycle
   commands where applicable.
6. Select or inject a coherent corrupted cache and confirm rejection.

### Record

- Engine/adapter/model/host versions, adapter digest, token mapping and case.
- Cold and restored traces, complete logits and cache-use counters.
- Time to complete each task, confusing steps, undocumented assumptions and
  missed failures.
- Any refusal to proceed and its reason.
- Do not change thresholds, policies or the workflow during the trial.

### Trial acceptance

- All six tasks completed without a safety bypass; partial completion is
  recorded as partial, not passed.
- The operator can state what the evidence proves and does not prove.
- A second person can reproduce the record from the notes.
- A failure or confusion is a finding to fix, not a reason to relabel the run.

## Go/no-go outputs

Record a dated memo with:

- interview count and de-identified findings;
- operator-trial outcome and issues;
- T11 engine-integration status;
- IP/name review status (not started here);
- a decision to continue, narrow, pivot or stop, with owner sign-off.

Until then, keep the repository private, do not publish or upload, and do not
use this plan as evidence of demand, novelty, clearance or production
readiness.
