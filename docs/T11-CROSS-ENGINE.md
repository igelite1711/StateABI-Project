# T11 cross-engine experiment — design and local checks

Reviewed 2026-12-08. **Native execution is blocked, not passed.** At review time
the owner restricted work to this Windows PC. A CPU-only Ubuntu x86_64 target was
subsequently validated (see
[the Ubuntu record](results/2026-12-08-ubuntu-lock-and-native.txt)), but the
chosen upstream example still requires two NVIDIA GPUs with at least 80 GB each;
neither available host offers them. The existing Windows/Ubuntu CPU reference
and pinned GPT-2 adapters remain usable, but do not establish independent
serving-engine import. No GPU purchase, remote host, serving service or
additional model download was performed.

This detailed design supplements the preserved
[external-engine gap record](T11-EXTERNAL-ENGINE-GAP.md).

## Candidate target and reproducibility

The candidate is the upstream [LMCache SGLang-to-vLLM example](https://github.com/LMCache/LMCache/blob/dev/examples/kv_cache_reuse/share_across_engines/README.md).
Its inspected README Git blob is `59eefbd68d7fa77ea40261c54a222c28174fb051`;
the [verifier](https://github.com/LMCache/LMCache/blob/dev/examples/kv_cache_reuse/share_across_engines/verify.sh)
blob is `2a930212cfb8e3cacffdfe8ff670b537c0839f5b`. The branch URL can change;
the recorded blobs identify the inspected file contents. They are not a full
source checkout, transitive lock or local validation.

| Component | Upstream design pin |
|---|---|
| Producer | SGLang 0.5.15.post1 |
| Consumer | vLLM 0.25.1 |
| Cache transport | LMCache 0.5.1 |
| Model | Qwen/Qwen2.5-32B-Instruct |
| Model revision | `5ede1c97bbab6ce5cda5812749b4c0bdf79b18dd` |

The example requests Linux and two NVIDIA GPUs with at least 80 GB each. The
review host ran Windows with Intel integrated graphics and no observed NVIDIA
tool; WSL's launcher was present but reported WSL was not installed. The later
Ubuntu host has 2 vCPUs and no NVIDIA device. These observations do not establish
availability of any remote host. The machine-readable plan is
[`configs/t11-cross-engine-plan-v1.json`](../configs/t11-cross-engine-plan-v1.json).
The local preflight checks the current interpreter's package versions, OS and
NVIDIA inventory; full memory capacity, wheel locks and hardware suitability
remain unvalidated. It cannot report readiness even on matching hardware while
the listed acceptance work is unimplemented.

## Why the upstream example is insufficient for StateABI

The example reports cache reads and matching greedy text. Its illustrated
3,688-token request reuses 3,584 tokens, leaving 104 tokens outside the reused
chunks. This is partial prefix reuse. It does not establish this project's
current all-prefix import/zero-prefill contract or full-vocabulary numerical
agreement. An HTTP log-probability shortlist is not a full vocabulary vector.

`external_serving.inspect_exchange` is an **offline evidence intake**, not an
SGLang/vLLM adapter. It currently accepts only the closed reference/GPT-2 model
contracts and finite FP32 observation tensors. Qwen geometry, vocabulary, cache
layout, numerical limits and native dtype are not supported by this contract.
Casting observations to FP32 alone would not validate lower-precision execution.
Distinct process labels and counters supplied in a file remain unauthenticated
claims; even equal supplied logits return `qualification_authority: false`.

The new synthetic unit tests cover changed logits with a fresh checksum,
unstable/missing clean repeats, nonfinite values, fallback prefill, partial import,
boolean counters, same process labels, wrong policy and changed payload bytes.
They test this boundary, not an actual production engine or transport.

## Execution design for a future suitable host

1. **Freeze scope before measurement.** Review target model/tokenizer files and
   licenses; create separate hash-locked producer and consumer environments.
   Pin OS, driver, CUDA, kernels, adapter source, layouts, dtype, sharding,
   attention settings and execution options. Bind token IDs, positions, masks,
   policy and workload. Record measured identities before and after every arm.
2. **Implement audited extraction and import.** Trace the real producer cache
   through transport into the consumer's attention path. Record imported token
   ranges, device copy completion, bytes, shape/layout and recomputed prefix
   ranges independently of API claims. A successful response or cache-read log
   alone is insufficient. Reject unsupported transforms rather than guessing.
3. **Resolve chunk and boundary semantics.** Prefer a full-prefix fixture whose
   token count matches the transport chunk boundary, then independently prove
   zero prefix recomputation. If partial-prefix reuse is needed, define a new
   versioned range-aware contract and validate residual computation separately;
   do not weaken the current intake. Treat first-token boundary observations and
   teacher-forced continuation as distinct protocols.
4. **Calibrate on development cases.** Obtain full-vocabulary vectors at the
   same positions from repeated clean producer/consumer runs and restored runs.
   Validate native dtype, precision behavior and deterministic controls. Freeze
   the policy and fault thresholds before opening disjoint holdout results.
   Current toy/GPT-2 tolerances cannot be reused without target evidence.
5. **Run controls in isolated processes.** Include clean source, independent
   clean destination, true imported destination and destination cold-cache
   baseline. Repeat unchanged clean controls; mark instability inconclusive.
   Use identical forced continuations. Prove imported ranges actually affect
   computation; detect and report every fallback recomputation.
6. **Exercise negative controls.** Wrong model/revision/tokenizer/prefix/position/
   policy, truncation, layout mismatch, missing full logits, and modified cache
   tensors with freshly valid digests must not become passes. Include transport
   miss, partial import and delayed device copy controls. Separate parser
   rejection, numerical rejection and inconclusive evidence.
7. **Measure comparable costs.** Predeclare one warmup and at least five paired
   measured repetitions, alternating order. Record full cold recomputation,
   import plus numerical verification, metadata-only checks, extraction,
   transfer, fingerprinting, policy setup/review and peak host/device memory.
   Include all mandatory costs and report distributions and failures. Text
   equality and metadata-only baselines have weaker assurance; label them.
8. **Commit and independently review evidence.** Preserve immutable local
   observations, raw trace hashes, exact pins, controls, cost samples and all
   failures. Re-read and recompute reports. Have an operator independently
   replay a positive and a negative. The reverse direction requires its own
   complete experiment; no transitive compatibility claim follows.

No outcome or duration is promised before hooks, full-logit access and capacity
are demonstrated. A candidate failing prerequisites remains blocked. A failed
control remains failed or inconclusive; thresholds cannot be tuned on holdout.

## Local review command

From the project root using the existing reference environment:

```powershell
.\.venv-lock-check-t04\Scripts\python.exe scripts/review_milestones.py --campaign .check-runs/t10-v6-native-20261208 --out .check-runs/t10-t12-review-NEW
.\.venv-lock-check-t04\Scripts\python.exe scripts/review_milestones.py --read .check-runs/t10-t12-review-NEW
```

Use a fresh output directory. The writer refuses overwrite and the reader checks
the committed record's integrity. **Exit zero means the assessment was saved or
read**, not H2 support, native execution or qualification. Records assume trusted
local paths and do not attest a hostile host. The remaining T11 deliverables are
the native target contract, import instrumentation, full observations, frozen
calibrated policy, locked host and actual experiment. They are not completed by
the design or synthetic tests.
