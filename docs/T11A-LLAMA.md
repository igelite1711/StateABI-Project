# T11a independent tiny-Llama experiment

## Record integrity update — 2026-12-09

New study records use `tiny-llama-record.v2`, which stores and verifies a
content digest. `read_record(path, expected_id=retained_id)` additionally checks
the whole file. Legacy `tiny-llama-record.v1` requires that retained ID, because
v1 only checked canonical formatting and could not detect a coherent edit by
itself. Do not recompute the expected ID from an untrusted edited file.

The old study remains historical evidence with its original recorded file ID;
it was not rewritten or silently resealed. The fix changes record handling,
not numerical thresholds, model weights or the frozen study schedule. Digests
do not authenticate a hostile writer who can change both data and identifiers.

T11a is the implemented CPU prerequisite experiment, not native T11. It tests two
separately written implementations of one frozen tiny Llama profile: a pinned
Transformers/PyTorch path and a NumPy path with independent attention, causal
masking, RMSNorm, RoPE, grouped-query attention, SwiGLU and cache logic. Both
paths load the same immutable safetensors bytes. No pretrained checkpoint, Hub
access, GPU, tokenizer or production engine is involved.

## Frozen profile and weights

- Contract: `tiny-llama-study.v1`, model identity
  `stateabi.tiny-llama.cpu-fp32.v1`.
- Two layers, hidden 64, four query heads, two KV heads, head dimension 16,
  intermediate 128, vocabulary 128, RMSNorm epsilon `1e-06`, SiLU, RoPE base
  `10000`, full 16-dimensional split-half rotation, no scaling, no attention or
  MLP bias, untied output head, FP32, batch 1, full causal attention, 272
  positions.
- Cache semantics are post-RoPE `B,H,T,D` with the only approved alternative
  layout `B,T,H,D`.
- Weights were generated once with seed `20261209` and saved as
  `configs/tiny-llama-v1.safetensors` with manifest
  `configs/tiny-llama-v1.json`.
- Weight bytes: 363840 bytes, SHA-256
  `b856b57a9fab2197bd60bc078f201b1b5fc1bdfdab52ed0c14706911a52ef0a4`.
- Profile identity:
  `sha256:396c856c75f062c5df33e35282b163e5884465850d23ddb65be1cca8a61b7ecc`.

The frozen Transformers configuration was confirmed before weight generation:
`transformers==4.57.3`, `torch==2.9.1+cpu`, `numpy==2.3.5`, eager attention,
untied `lm_head`, and `DynamicCache` layers with shape `(1, 2, T, 16)`.

## Frozen schedule

The complete 32-development / 64-disjoint-holdout schedule is defined in
`src/stateabi/llama_study.py`. Prefix lengths are 1, 16, 63, 64, 127, 128, 255
and 256. Development uses one-step boundary plus 1-, 4- and 16-step
teacher-forced continuations for every length. Holdout uses one-step boundary
plus 1-, 2-, 3-, 4-, 8-, 12- and 16-step continuations for every length. Eight
separate greedy diagnostics run 16 steps from each prefix length. Seeds and
tokens are derived deterministically from `t11a.v1`; the v6 selection corpus is
not reused.

Schedule identity:
`sha256:3325e7a424de72f5d7d7a09891e99cbb00f11c9f30e6948534c844e660092719`.

## Calibration and result

The development allocation was frozen first. Clean A/B agreement had to pass
before calibration. The policy was then calibrated from the complete
development clean-agreement evidence as
`centered=max(1e-6, 8 * dev_max_centered)` and
`kl=max(1e-12, 100 * dev_max_kl)`, with top-1 equality required. The resulting
policy was applied unchanged to holdout.

- Policy identity:
  `sha256:01f29c532f56ec8051047b41b1fa4ade990778281f57e185c909ca980c57483a`.
- Calibrated centered limit: `0.00000230393741507128879675292409956455230712890625`.
- Calibrated KL limit: `0.00000000000099999999999999997988664762925561536725284350612952266601496376097202301025390625`.
- Development: 32/32 passed; observed max centered error
  `0.00000028799217688391109959411551244556903839111328125`, max KL
  `0.00000000000000180803630010005040611652124808394451367654642837123901699669659137725830078125`.
- Holdout: 64/64 passed; observed max centered error
  `0.00000029885749885938395209450391121208667755126953125`, max KL
  `0.00000000000000202985226587010019340797863555706718845239588944195929798297584056854248046875`.
- Holdout max centered error was 0.1297 of the calibrated limit.
- Separate diagnostics: 8/8 passed, each 16 greedy steps, with equal A/B tokens
  and clean and bidirectional-import agreement at every step.
- Every development and holdout case exercised A-to-B and B-to-A actual cache
  import. Every case passed the approved layout roundtrip, rejected a wrong-axis
  cache, preserved the caller cache and rejected GQA head-group, RoPE-half-swap
  and position-content faults.
- The smallest observed fault centered error was 0.00183, well above the
  calibrated limit.

Overall study verdict: **qualified for this narrow independent implementation
scope**.

- Sealed record identity:
  `sha256:7487ef95e524028b09b61bc50384e9d66f686d763f97a6a07546559d017a875e`.
- The raw record is local at
  `.check-runs/t11a-20261209/study.json` and was read back exactly.
- Environment: Windows 11, Python 3.12.10, CPU FP32, `torch==2.9.1+cpu`,
  `transformers==4.57.3`, `numpy==2.3.5`.
- Execution counts: 200 Torch full calls, 1360 Torch incremental calls, 296
  NumPy full calls and 1648 NumPy incremental calls; about 25.6 s in this run.

## Reproduction

```
$env:PYTHONPATH=(Resolve-Path 'src').Path
.\.venv-t09\Scripts\python.exe scripts/run_llama_study.py --out .check-runs/t11a-new
```

The script creates the record once, reads it back and writes a summary. A new
directory is required for each run.

## Validation

- T11a mechanics in the candidate environment: 16 passed in 6.23 s.
- Frozen schedule/calibration tests: 99 passed in 2.24 s.
- Reference-lock focused T11a tests: 103 passed, 12 skipped in 2.76 s; the skips
  are the opt-in Transformers path.
- Reference-lock full suite: 823 passed, 33 skipped, 42 subtests in 165.68 s;
  the demo met all four expected outcomes.
- Study record readback matched, and a second script run reproduced the same
  record identity.

## Limitations

- Shared CPU libraries, weight bytes, mathematical design and host remain
  dependencies; this is not two independent hardware or software stacks.
- Synthetic explicit token IDs avoid tokenizer and pretrained-model claims.
- The profile is small CPU FP32 only. It does not validate pretrained Llama,
  half precision, larger models, production engines, hostile hosts or T11.
- T11 remains blocked on its separate native target requirements.
