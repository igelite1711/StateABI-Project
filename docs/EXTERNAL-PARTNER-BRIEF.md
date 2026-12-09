# External partner brief (unsent)

Status: **draft for owner use only. Not sent, published or approved.** This is a
short brief for a named prospective partner. The owner must review it, fill in
the contact route and send it privately. It is not a public recruitment message,
a contract, a license offer or a request for production data.

## What we are researching

StateABI is an experimental, offline-first toolkit for checking whether saved
inference calculations remain suitable for reuse. We are studying how teams
decide that cached transformer state is safe, what failures they see and what
evidence would change their decision. This is research, not a sales pitch and
not a production service.

## What we are not asking for

- No customer prompts, completions, production logs, traffic traces or personal
  data.
- No model weights, KV-cache bytes, payload tensors or safetensors files.
- No credentials, API keys, hostnames, IP addresses or internal URLs.
- No production access, installs on your systems or remote code execution.
- No public endorsement, quote, organization name or case study without written
  consent.

## Four ways to help

Choose one bounded track; the owner will scope it before anything starts.

1. **Native hardware/engine run.** If your team has a pinned Linux host with two
   80 GB NVIDIA GPUs and an auditable KV import hook, run the documented T11
   full-prefix capture/resume workflow. Submit only version pins, commands, exit
   codes, hashes and a result summary. Raw artifacts stay on your host.
2. **Adapter or code review.** If you work on vLLM, SGLang or LMCache, review or
   contribute a focused adapter that preserves the full-prefix contract or
   explicitly extends it with tests. Code is reviewed but not merged until
   contribution terms exist.
3. **Incident experience.** If you have seen a cache-validity failure or near
   miss, describe the configuration class, symptom, detection signal, impact and
   mitigation in de-identified form. A short memo is enough.
4. **Independent operator trial.** Run the documented local workflow on your own
   pinned host, including a failed identity check and a coherent-corruption
   negative. The owner provides the protocol and reviews the record. Interviews
   are separate and require explicit consent.

## What a contribution involves

- A short scoping conversation and a written scope note.
- A local run or review using only documented commands and pinned versions.
- A redacted JSON evidence bundle validated with
  `scripts/check_external_bundle.py`.
- Owner review; the owner may ask for an independent rerun of high-risk claims.
- Preservation of failed, partial and inconclusive results as findings.

Typical time is a few hours for a scoped run or review, not a production
migration. No fee, procurement commitment or commercial relationship is offered
or implied.

## What we can offer

- Careful review and a written record of what the evidence does and does not
  show.
- Public credit or co-authorship only with consent and only for substantive,
  verified contributions.
- No production endorsement, certification, partnership announcement or
  commercial claim.

## How to respond

Use the owner's private channel: `<owner contact route>`. Do not post raw data,
logs, prompts, credentials or customer details in an issue, chat or email. If a
question needs sensitive context, describe the class of system and the failure
mode without identifying the customer or the deployment.

## Non-claims

This brief does not establish demand, willingness to pay, novelty, patentability,
freedom to operate, name clearance, licensing, production compatibility or a go
decision. It does not change T10/T11/T12 results or policy thresholds. It is not
an open call for contributions and does not grant repository access.
