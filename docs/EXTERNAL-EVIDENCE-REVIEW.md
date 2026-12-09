# External evidence review checklist

Status: **owner-only checklist; no bundle has been received.** Use this after a
named partner submits a redacted bundle through the private channel. It does not
grant qualification authority. A checked item is a review step, not proof that
the underlying claim is true.

## 1. Intake and scope

- [ ] The partner was named and invited by the owner; this is not a public
      submission.
- [ ] The track is one of `hardware_run`, `engine_adapter`, `incident_report`,
      `operator_trial` or `interview`.
- [ ] The scope note states what was run or observed, on which host and for which
      case.
- [ ] Consent covers owner review and any proposed credit; publication is not
      assumed.
- [ ] The submission contains no raw model state, cache bytes, prompts, logs,
      credentials or customer identifiers.

## 2. Structural validation

- [ ] `python scripts/check_external_bundle.py --bundle <path>` accepts the
      bundle.
- [ ] `version`, `submission_id`, date and track are present and coherent.
- [ ] Repository commit, engine/adapter/model/host pins and dependency-lock
      digest are present where the track requires them.
- [ ] Commands, exit codes and durations are recorded and contain no apparent
      secrets.
- [ ] Artifact labels, SHA-256 digests and byte counts are present; every
      artifact is marked `local only`.
- [ ] Limitations, redactions and the required non-claims are explicit.

## 3. Privacy and security

- [ ] The redaction list matches what was removed; nothing sensitive remains in
      labels, summaries, commands or provenance.
- [ ] No customer names, employee names, account IDs, hostnames, IP addresses or
      internal URLs are present.
- [ ] No model weights, KV payloads, token IDs of real traffic, prompts or
      logits are attached.
- [ ] Contact details and raw notes remain outside the repository.
- [ ] The owner has not been asked to run untrusted code or open a network
      service.

## 4. Technical adequacy

### Hardware/engine run

- [ ] The T11 evidence checklist in `T11-EXTERNAL-ENGINE-GAP.md` is addressed.
- [ ] Full-prefix import with zero prefix prefill is shown, or the gap is
      explicitly recorded as unresolved.
- [ ] Full-vocabulary FP32 clean repeats and restored outputs are available
      locally for review.
- [ ] A failed identity/upgrade case and a coherent-corruption negative are
      included.
- [ ] Any speed or memory claim reports actual full and imported arms, not a
      component-only estimate.

### Adapter/code

- [ ] The change is focused and preserves fail-closed behavior, thresholds and
      the full-prefix contract, or explicitly extends the contract with tests.
- [ ] New tests cover the failure modes and negative controls.
- [ ] No network service, telemetry, remote execution or hidden dependency is
      introduced.
- [ ] Contribution terms, license and CLA/DCO status are resolved before merge.

### Incident report

- [ ] The configuration class, symptom, detection signal, impact and mitigation
      are concrete enough to compare with other reports.
- [ ] The report separates observation from interpretation and labels
      unverified details.
- [ ] It is treated as a report, not a reproduction or customer finding.

### Interview/operator trial

- [ ] Consent and de-identification follow `T12-VALIDATION-PLAN.md` and
      `T12-INTERVIEW-PACKET.md`.
- [ ] The trial records task completion, confusing steps, missed failures and
      what the evidence proves and does not prove.
- [ ] No threshold, policy or workflow change was made during the trial.

## 5. Verification decision

Choose one and record the reason:

- **Accept as reported:** structure and scope are adequate; the claim remains
  self-reported.
- **Request clarification:** missing pins, redactions, commands or controls.
- **Request independent rerun:** the claim is high-impact or the supplied
  counters are insufficient.
- **Reject:** unsafe data, missing consent, out-of-scope claim or unverifiable
  result.
- **Defer:** the evidence is potentially useful but the environment or terms are
  not ready.

No option above creates production qualification or publication approval.
Reproduction on a pinned host is required before a high-risk claim is cited.

## 6. Recording and follow-up

- [ ] Record the decision in a dated result note under `docs/results/`.
- [ ] Keep the bundle and raw artifacts local; do not commit them.
- [ ] State the track, scope, source, verification level and limitations.
- [ ] Use “self-reported external evidence” in summaries unless an independent
      rerun is recorded.
- [ ] Do not change thresholds, policy IDs, historical results or T12 interview
      counts to accommodate the submission.
- [ ] If credit is offered, confirm consent and keep the wording factual.

## 7. Non-claims

This checklist does not establish demand, willingness to pay, novelty,
patentability, freedom to operate, name clearance, licensing, production
compatibility or a go decision. It does not authorize outreach, publication,
repository access or a code merge.
