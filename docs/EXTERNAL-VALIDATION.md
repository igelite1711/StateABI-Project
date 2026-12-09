# External validation and evidence contributions

Status: **owner-invited only; no outreach and no contributions received.** This
document defines how a named external partner can help produce evidence without
uploading raw state, customer data or model weights. It is not a public call for
contributions, a bug bounty, a license grant or an offer of access. No project
license has been selected and name/IP clearance is incomplete.

## Why this exists

T11 needs native engine/hardware evidence that this Windows CPU host cannot
produce. T12 needs three real interviews and an independent operator trial. The
2026-12-09 desk research also found operators reporting silent KV-reuse
failures, so incident evidence is useful even when it is not reproducible.
External partners can contribute bounded evidence in four tracks without
receiving write access to the repository.

## Tracks and bounded asks

| Track | Who can help | Bounded ask | Accepted output | Not accepted |
|---|---|---|---|---|
| Native hardware/engine run | Team with a pinned Linux host and two 80 GB NVIDIA GPUs | Run the documented T11 full-prefix capture/resume workflow on their own host | Redacted bundle with version pins, commands, exit codes, hashes and a result summary; raw artifacts stay local | Raw logits, KV cache, model weights, prompts, production logs or credentials |
| Engine adapter/code | vLLM, SGLang or LMCache contributor | Add or review an adapter that either preserves the full-prefix contract or explicitly extends it with tests | Focused patch or private branch under the owner's contribution terms | Broad refactor, new network service, threshold relaxation or unlicensed code |
| Incident/postmortem | Operator, SRE or platform engineer | Describe a cache-validity failure or near miss in de-identified form | Short memo or `incident_report` bundle with configuration class, symptom, detection signal, impact and mitigation | Customer identifiers, prompts, logs, cache bytes or unredacted traces |
| Interview/operator trial | Prospective design partner | Complete one consented interview or run the documented local trial | De-identified notes or trial record following `T12-VALIDATION-PLAN.md` | Recordings, personal data or quotes without written consent |

## What is needed now

1. **T11 native run:** a pinned vLLM/SGLang/LMCache path with an audited import
   hook, full-vocabulary FP32 output and no prefix recomputation. The exact
   evidence checklist is in `T11-EXTERNAL-ENGINE-GAP.md`.
2. **T12 interviews:** three prospective design partners, preferably one
   platform engineer, one reliability/security reviewer and one engineering
   manager. Owner sends invitations only.
3. **Independent operator trial:** one inference engineer on their own pinned
   host, using only the documented workflow, including a failed identity check
   and a coherent-corruption negative.
4. **Incident evidence:** concrete examples of silent or costly cache-validity
   failures, especially mixed hit paths, hybrid recurrent state, restarts and
   storage-tier transfer.

## Eligibility and consent

- The owner invites named participants; there is no public recruitment.
- Do not recruit minors, existing customers without explicit permission or paid
  testimonial sources.
- Obtain explicit consent before recording or retaining notes. Offer a
  no-recording option.
- Explain purpose, voluntariness, expected duration, data handling, retention
  and withdrawal before starting.
- Keep raw notes, recordings, contact details and artifacts local. Use
  pseudonyms and organization types, not organization names.
- Do not collect secrets, customer prompts, production logs or personal data
  beyond role and workflow.

## Data and redaction rules

Keep these local and out of the repository, issue tracker, chat and bundle:

- model weights, KV-cache bytes, payload tensors and safetensors files;
- prompts, completions, token IDs of real customer traffic and logits;
- production logs, traces, hostnames, IP addresses, account IDs and URLs with
  credentials;
- API keys, tokens, passwords, private keys and `.env` contents;
- customer names, employee names and any unconsented personal data.

A submitted bundle contains metadata, hashes, redacted commands and summary
claims only. Hashes do not make raw data safe to publish. Redact before hashing.

## Redacted evidence bundle

Use `configs/external-evidence-bundle-v1.example.json` as the starting point.
The bundle is JSON, at most 1 MiB, with these top-level fields:

- `version`: exactly `external-evidence-bundle.v1`;
- `submission_id`, `submitted_at` and `track`;
- `contributor`: pseudonym, role, organization type and a private contact route;
- `consent`: owner review, public credit and publication flags;
- `claim`: summary, status and scope;
- `provenance`: repository commit, description and pinned environment fields;
- `commands`: redacted command, exit code and duration;
- `artifacts`: local labels, SHA-256 digests and byte counts; artifacts remain
  local;
- `verification`: self-reported and independent-rerun flags;
- `limitations`, `non_claims` and `redactions`.

Validate the structure locally:

```bash
python scripts/check_external_bundle.py --bundle path/to/bundle.json
```

The validator checks structure and obvious unsafe content only. It does not
authenticate the contributor, verify a hash, reproduce a run or qualify state.

## Verification ladder

1. **Submitted claim:** self-reported and not independently verified.
2. **Structure review:** the owner checks consent, redaction, version pins,
   commands, hashes and consistency.
3. **Independent rerun:** the owner or a second partner reproduces the high-risk
   claim on a pinned host; supplied counters alone are insufficient.
4. **Owner-signed result:** only a dated, scoped result record can be cited in
   project documentation. It still does not create production qualification.
5. **Public claim:** only after the owner completes legal, name and license
   review. No external bundle authorizes publication.

## Contribution mechanics

- Do not open a public issue or pull request. Send the bundle or patch through
  the owner's private channel and wait for review.
- Code contributions require the owner's contribution terms. Until a license and
  CLA/DCO process are published, code can be reviewed but not merged.
- No partner receives push access. The owner controls branches, merges, result
  records and public credit.
- Public credit or co-authorship is offered only with consent and only for
  substantive, verified contributions. No commercial, production or endorsement
  claim is implied.
- Preserve failed and inconclusive attempts. Do not relabel a partial run as a
  pass or a cache hit as numerical proof.

## Operational documents

- [EXTERNAL-PARTNER-BRIEF.md](EXTERNAL-PARTNER-BRIEF.md) is an unsent,
  owner-edited brief for one named prospective partner. It is not a public
  recruitment message.
- [EXTERNAL-EVIDENCE-REVIEW.md](EXTERNAL-EVIDENCE-REVIEW.md) is an owner-only
  checklist for intake, privacy, technical adequacy, verification and recording.
  It does not create qualification authority.

## Consistency checks

This program is deliberately narrower than a public contribution process:

- `CONTRIBUTING.md` already requires private coordination before sharing a
  change; that remains in force.
- `external_serving.inspect_exchange` cannot authenticate supplied counters, so
  external bundles have no qualification authority.
- `T12-VALIDATION-PLAN.md` still requires three completed interviews and an
  independent operator trial; an incident report or hardware run cannot replace
  either.
- No license, name clearance or IP review has occurred, so no code will be
  merged and no evidence will be published until the owner approves it.

## Non-claims

This document does not establish demand, willingness to pay, novelty,
patentability, freedom to operate, name clearance, licensing, production
compatibility or a go decision. It does not change T10/T11/T12 results, policy
thresholds or the external intake contract. It is a controlled intake proposal,
not an open-source contribution program.
