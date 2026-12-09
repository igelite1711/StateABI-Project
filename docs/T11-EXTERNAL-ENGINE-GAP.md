# T11 external-engine gap: partial prompt-cache reuse

The later [pinned experiment design](T11-CROSS-ENGINE.md) supplies inspected
upstream file identities, exact target pins, local preflight and the planned
controls. It supplements this gap record; native execution remains blocked.

Status: **blocked on this host, not failed or passed.** No external engine,
adapter, KV import hook or cross-engine comparison has been executed. This note
records a documentation review, the contract mismatch it exposed, and the
evidence required before T11 can be attempted. Owner-invited external partners
and the redacted evidence format are described in `EXTERNAL-VALIDATION.md`; no
external evidence has been received.

## Reviewed mismatch

The LMCache cross-engine sharing example reviewed for T11
(https://github.com/LMCache/LMCache/tree/dev/examples/kv_cache_reuse/share_across_engines)
was found to reuse only part of a prompt cache. Its warm path can reuse the
cacheable portion of the prompt and prefill the remainder; a cache-read counter,
warm/cold text comparison or inferred hit ratio does not establish that the
complete StateABI prefix was imported without recomputation. This finding was
not reproduced locally and remains a review observation only.

StateABI's current external intake contract is all-or-nothing for the prefix.
`external_serving.inspect_exchange()` (`src/stateabi/external_serving.py:31-35`)
requires the supplied cache-use observation to equal exactly:

- `imported_prefix_tokens == len(case.prefix)`
- `prefill_tokens == 0`
- `decode_tokens == len(case.continuation)`
- `prefix_preserved == True`
- `cache_growth_tokens == len(case.continuation)`

The local worker has the same full-prefix requirement and checks that the
continuation adds exactly one cache position per token
(`src/stateabi/serving.py:71-88`). A partial upstream reuse, or a hit measured
at block/token boundaries different from the captured artifact, cannot be
represented or accepted today.

This is the key T11 gap: the upstream example is useful evidence that
cross-engine KV sharing is feasible, but it is not evidence for the full-prefix
no-recomputation claim StateABI currently demands.

## What is not established

- No pinned external engine or adapter has been installed or run on this host.
- No upstream cache-hit ratio, token accounting, block/page boundary or eviction
  semantics has been reproduced locally.
- No external full-vocabulary logits, clean repeats, process separation or
  coherent-corruption negative control has been collected.
- Supplied external counters are unauthenticated claims; intake cannot issue
  qualification even when numerical comparisons agree (see `WORKFLOWS.md`).
- This note does not qualify vLLM, SGLang, LMCache or any production engine.

## Evidence required to close the gap

1. Pin the upstream repository revision, engine/adapter versions, model
   revision, host OS/driver stack, tokenizer/config bytes and exact case. Record
   them in the external observation.
2. Instrument the actual engine path and record, per request, the prefix tokens
   served from cache, tokens prefilled or recomputed, decode tokens, block/page
   boundaries, and whether the cache prefix was preserved. Distinguish a
   cache-read counter from a proven numerical import.
3. Choose and implement one explicit adapter semantics:
   - normalize a partial hit into a full-prefix StateABI artifact and prove that
     no token in the claimed prefix was recomputed, or
   - extend the intake record with auditable partial-reuse counters and policy
     limits, with tests that reject ambiguous, overlapping or non-monotonic
     accounting.
   Do not silently relax the current full-prefix rule.
4. Produce distinct producer/consumer process observations and the required
   clean full-vocabulary FP32 repeat traces for the same case. Top-k logprobs,
   text equality or a cache-hit counter alone remain insufficient.
5. Add a deliberate coherent cache corruption (valid digests, wrong values) and
   show it is rejected. Include a clean control and a missing/partial-cache
   control.
6. Run on a pinned target host with a reviewed import hook and record native
   acceptance, exit codes, timings, memory scope and raw local artifacts.
7. Preserve all failed or inconclusive attempts. Never relabel an intake result
   as qualification or a cache-hit claim as a numerical proof.

## Acceptance criteria for a future T11 record

- The record binds the exact engine, adapter, model, host and case.
- The cache-use observation is complete and internally consistent; partial
  reuse is either impossible by construction or explicitly accounted for.
- Full clean/restored logits pass the unchanged policy thresholds, and the
  corrupted-cache negative is rejected.
- Any savings claim reports both full and imported arms with actual
  measurements. Hypothetical or component-only speedups are labelled as such.
- Intake results remain non-qualifying until the hook is independently observed
  and audited on the pinned host.

## Blocked environment

No Linux inference host, WSL, Docker or NVIDIA toolchain is available on this
PC. This is the same native Windows CPU reference machine used for T10. The
existing boundary record is in `docs/WORKFLOWS.md` and
`docs/results/2026-12-07-workflows-windows.txt`.

## Non-claims

This note is a gap and evidence checklist. It does not change T10 results,
policy thresholds or the full-prefix contract. It does not establish production
compatibility, cache-hit performance, IP position or customer demand.
