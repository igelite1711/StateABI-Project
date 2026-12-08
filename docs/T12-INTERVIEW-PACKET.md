# T12 interview and operator packet

Status: **template only, not used.** No outreach, interview, trial, upload or
publication has occurred. These templates support the plan in
`T12-VALIDATION-PLAN.md`; they are not findings and do not authorize a demand,
IP or production claim.

## 1. Recruitment message (owner sends only)

Subject: Research conversation about KV-cache reuse checks

Hello <name>,

We are researching how teams decide whether cached transformer state is safe to
reuse. We are not selling a product and are not asking for production prompts,
logs or model weights. Would you be willing to join a confidential 45-60 minute
conversation about your current workflow, cache-validity incidents and the
evidence you would need before reusing state?

Participation is voluntary. We will not record without explicit consent, shared
notes will use a pseudonym, and you may decline any question or stop at any
time.

If you are interested, please reply with a few possible times. Thank you.

<owner name and contact>

Rules:
- Send only to named prospective design partners; no mass email.
- Do not contact an existing customer without explicit permission.
- Do not attach production data, prompts, logs or credentials.
- Do not describe the project as validated, production-ready or commercially
  available.

## 2. Consent script

Read before the interview:

- Purpose: understand current KV-cache reuse decisions, costs and evidence
  needs. This is discovery research, not a sales call.
- Voluntary participation: you may skip any question, stop at any time and
  withdraw your notes afterward.
- Recording: we will record only with your explicit permission. A no-recording
  interview is available.
- Data handling: raw notes and recordings stay local to the research owner.
  Shared summaries use a pseudonym and omit organization names.
- Limits: do not provide secrets, customer prompts, production logs, personal
  data beyond your role, or anything you are not authorized to share.
- Quotes: anonymous quotes may be used only if you explicitly agree.
- Retention: state the retention period and deletion method before starting.
- Contact: provide a route for questions and withdrawal.

Consent record (keep with the local notes):

```
Participant pseudonym:
Role and organization type (no organization name):
Consent to written notes: yes / no
Consent to audio recording: yes / no
Consent to anonymous quotes: yes / no
Retention period and deletion method:
Withdrawal contact:
Interviewer and date:
Participant confirmation (signature or recorded verbal consent):
```

## 3. Interview guide

Use the plan's eight topics. Ask open questions first, then probe.

1. Workflow
   - Which engines, models, hardware and cache layers do you use today?
   - How often do runtimes, weights, adapters or layouts change?
   - Who owns the cache and who approves reuse?
2. Current safety decision
   - Walk me through the last time you decided a cached state was safe.
   - What evidence was required? What was assumed?
   - What would make you reject or fully retest a cache?
3. Incidents and near misses
   - What cache-validity failures or close calls have you seen?
   - What was the impact and how was it detected?
   - What would have caught it earlier?
4. Cost of retesting
   - How long does a full retest take, and what does it block?
   - Where would selective checks save meaningful time or cost?
   - What savings would be too small to change the workflow?
5. Required evidence
   - Which of these matter: identity binding, full logits, counters, process
     separation, immutable reports, retention, signatures, audit access?
   - What would make the evidence untrustworthy?
   - Would a local-only/offline tool fit your constraints?
6. Trust and operations
   - Who must approve adoption? What security or data-handling review applies?
   - How would keys, reports and raw traces be stored?
   - What would prevent you from running a pinned external engine?
7. Operator trial
   - Could an engineer on your team run a documented trial on a pinned host?
   - What host, model, data and change-window constraints apply?
   - What would make the trial invalid or too risky?
8. Adoption
   - What would make you adopt, narrow or reject this approach?
   - What cheaper or existing control already solves the problem?

Probes: "Can you give a recent example?", "What did that cost?", "Who decided?",
"What evidence changed the decision?", "What would have to be true for this to
be useful?"

## 4. De-identified note template

```
Interview ID: I<01-03>
Date and duration:
Pseudonym:
Role and organization type:
Consent: notes / audio / quotes
Recurring problem observed:
Current decision process:
Recent incident or near miss:
Cost and frequency:
Required evidence:
Trust and operational constraints:
Operator-trial feasibility:
Adoption or rejection signals:
Direct observations (no interpretation):
Interviewer interpretation (separate):
Follow-ups and corrections:
```

## 5. Independent operator trial packet

Prerequisites checklist:

```
[ ] Pinned engine, model and adapter versions recorded
[ ] Audited KV import hook available
[ ] Full-vocabulary FP32 logits available (top-k is insufficient)
[ ] Clean local project copy and dedicated cache root
[ ] Raw data remains local; no upload or production input
[ ] Trial owner and observer named
```

Tasks checklist:

```
[ ] Read docs/WORKFLOWS.md and set up without undocumented help
[ ] Capture and resume the same prefix/continuation
[ ] Attempt a failed upgrade or identity mismatch; explain the refusal
[ ] Review policy and evidence; state what is and is not proven
[ ] Replay/verify and withdraw or supersede the record
[ ] Select or inject a coherent corrupted cache; confirm rejection
```

Trial record template:

```
Engine/adapter/model/host versions:
Adapter digest and token mapping:
Case and cache-use counters:
Cold and restored traces:
Complete logits location (local):
Task completion time and confusing steps:
Undocumented assumptions:
Missed failures or safety bypasses:
Partial completion or refusal reason:
Observer notes:
Acceptance: passed / partial / failed
```

Acceptance requires all six tasks without a safety bypass, a clear statement of
what the evidence proves and does not prove, and reproducibility from the notes.
A failure is a finding to fix, not a reason to relabel the run.

## 6. Go/no-go memo template

```
Date and owner:
Interviews completed (target three):
De-identified recurring problem:
Cost/frequency evidence:
Evidence requirements and trust constraints:
Operator trial outcome (passed / partial / failed):
T11 engine-integration status (blocked / evidence available):
IP and name review status (not started unless recorded):
Unknowns and dissenting observations:
Decision: continue / narrow / pivot / stop
Rationale:
Next authorized action:
```

## 7. Data handling

- Keep raw notes, recordings and contact details local and separate from the
  repository.
- Do not commit interview data, personal data, customer prompts or engine logs.
- Use pseudonyms in any shared summary; remove organization names unless
  written approval exists.
- Record only what the participant consented to. Honor withdrawal and deletion
  requests within the stated retention period.
- Do not upload or publish this packet or its outputs without owner approval.

## 8. Non-claims

This packet does not establish customer demand, novelty, patentability, name
clearance, licensing, production compatibility or a go decision. It does not
replace T11 engine evidence or change any T10 result or policy threshold.
