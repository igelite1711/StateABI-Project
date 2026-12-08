# T09: pinned GPT-2 adapter

T09 implements Level B from SA-003: one pretrained checkpoint, using the same
Transformers implementation for clean and imported-cache execution. This is a
local Windows CPU FP32 experiment, not independent-engine validation or production
qualification. T08's calibrated tiny-model thresholds are not transferable.

## Pinned inputs and license review

- Model: `openai-community/gpt2`, revision
  `607a30d783dfa663caf39e06633721c8d4cfcd7e`.
- Transformers: `4.57.3`; Torch: `2.9.1+cpu`.
- Native dependency closure: `locks/windows-cp312-amd64-gpt2.txt`, separate from
  the unchanged reference lock. CPython 3.12.10 AMD64 only has native validation.
- All seven required repository files have SHA-256 and byte lengths recorded in
  `configs/gpt2-pinned-v1.json`. Its own SHA-256 is embedded in the adapter.
  Setup verified the safetensors LFS SHA-256 and small files' Git blob identities
  against the immutable revision, then recorded SHA-256 for local verification.
- Weights: 548,105,171 bytes, SHA-256
  `248dfc3911869ec493c76e65bf2fcf7f615828b0254c12b473182f0f81d3a707`.
- The [pinned model card](https://huggingface.co/openai-community/gpt2/blob/607a30d783dfa663caf39e06633721c8d4cfcd7e/README.md)
  declares MIT. The [upstream license](https://github.com/openai/gpt-2/blob/master/LICENSE)
  is titled Modified MIT License and includes attribution and generated-content
  language. This review permits this local experiment; it does not select a
  license for StateABI or authorize distributing model weights/project material.
  Transformers declares Apache-2.0. Local model files and wheelhouses are ignored.

## Reproduce in a separate environment

Run from the project root, stopping on any nonzero exit. Keep the reference
environment for the full reference suite because fingerprints require the exact
installed dependency set. The real-model extra must not be added to that environment.

```powershell
py -3.12 -m venv .venv-t09
.\.venv-t09\Scripts\python.exe -m pip install --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu -r locks/windows-cp312-amd64-gpt2.txt
.\.venv-t09\Scripts\python.exe -m pip install --no-index --no-deps --no-build-isolation -e .
.\.venv-t09\Scripts\python.exe -m pip check
.\.venv-t09\Scripts\python.exe scripts/download_gpt2.py --out .models/gpt2-607a30d783dfa663caf39e06633721c8d4cfcd7e
$env:HF_HUB_OFFLINE='1'
$env:HF_HUB_DISABLE_TELEMETRY='1'
$env:TRANSFORMERS_OFFLINE='1'
$env:STATEABI_GPT2_DIR=(Resolve-Path .models/gpt2-607a30d783dfa663caf39e06633721c8d4cfcd7e).Path
.\.venv-t09\Scripts\python.exe -m pytest tests/test_gpt2.py tests/test_real_contracts.py -q
.\.venv-t09\Scripts\python.exe scripts/check_gpt2.py --model-dir $env:STATEABI_GPT2_DIR --out .check-runs/my-t09-run --lock locks/windows-cp312-amd64-gpt2.txt
```

The download command is an explicit online setup step; it uses exact URLs,
bounded streaming and pinned hashes, never executable code. Existing files must
verify. Failed `.part` files are retained, and a retry refuses to overwrite them;
inspect and remove only that partial file before retrying. Model inputs total
about 552 MB; weights are not bundled in source. Inference uses local bytes only.
The host-specific VC runtime workaround is described in DEPENDENCIES.md; a current
system VC++ runtime is preferred. Raw caches, reports and model files remain local.

The separate wheelhouse can be populated using `pip download -r` with this lock,
then installed with `--no-index --find-links PATH`. Resolve updates explicitly
with `scripts/lock_dependencies.py REPORT --extra real --out NEW_LOCK` and perform
a fresh hash-checked install and native tests before acceptance.

## Adapter and identity contract

`PinnedGPT2(local_directory)` verifies pinned file bytes before parsing. It uses
explicit `GPT2Config`, `GPT2LMHeadModel` and `safetensors.torch.load`; it never calls
AutoModel, `from_pretrained`, Hub download or pickle. Therefore remote code is
disabled by construction, including when unrelated Python files exist in the
model directory. The verified checkpoint stores base-model tensor keys. Every key
gets the explicit `transformer.` prefix; deterministic nonpersistent attention
buffers must match, the LM head is tied to token embeddings, and all remaining
weights load strictly. There is no missing-weight/random initialization fallback.

Supported: one sequence, token IDs 0–50256, full causal attention, learned absolute
positions, eager attention, eval mode, CPU FP32, 12 layers, 12 KV heads, dimension
64, canonical `[1,H,T,D]`. Artifacts allow prefixes 1–256, continuation 1–16;
combined execution is capped at 272. No text encoding, sampling, chat generation,
quantization, training, adapter weights, GPU, sharding or sliding windows.

Actual loaded weights, live configuration/module settings/buffers, pinned tokenizer
files, installed executable bytes, lock, source, CPU and execution settings are
measured. Configuration or weights changed after verified loading are rejected.
Hooks, instance overrides, compilation and head pruning are unsupported. Live
runtime identity follows T05's trusted, quiescent local-process boundary; it is
not authentication or protection against arbitrary in-memory code rewriting.

`full(ids)` returns full-vocabulary logits and cloned canonical tensors. `step`
validates and clones the imported cache into `DynamicCache`, supplies exactly one
ID at the correct absolute position, and exports a new cache. No prefix history
is stored by the adapter. Tests inspect the actual model call's input length,
past length, position and mask. The shared numerical engine checks counters,
length increment, unchanged input/prefix, finite values and full-vocabulary logits
after consuming the same token. Repeated clean controls precede all candidate work.

Closed contracts generalize only vocabulary and geometry. The original reference
allowlist and 0–63 input checks remain. `Case.model_contract` defaults to
`reference.v1`; real cases explicitly use `gpt2.v1`. The runner enforces that choice.
Reports bind the real contract in their evidence dependency map and label the
shared-implementation scope. Historical reference contexts without this optional
field still validate. The five exported metadata schemas remain unchanged.

## APIs, CLI and measured controls

Use existing `capture_artifact`, `write_artifact`, `load_artifact_for_model`,
`verify_artifact`, `run_suite` and report APIs with a `PinnedGPT2` instance.
Its default dependency lock is the separate GPT-2 lock. `fingerprint`,
`artifact-verify` and `verify` accept `--model-dir DIR`; without it they retain
the reference adapter. `verify` still requires an explicit case, policy and new
output directory; `report` reads historical evidence without loading a model.

The native acceptance script writes its policy before loading/running the model:
centered error **0.001**, KL **0.0000001**, exact top-1, three clean repeats.
These are **provisional GPT-2 smoke limits**, fixed before any T09 numerical
observations, not statistically calibrated limits. No failure causes widening.
Three fixed cases cover a single-token prefix, a seeded 32-token prefix with
eight continuation steps, and a separate boundary artifact `P[:-1]` of length
255 followed by `P[-1]`. Unit integration additionally covers prefix 256 plus
16 continuation steps. It checks:

- Fresh before/after identities during capture and every normal verification.
- Real disk cache restore, exact repeat controls and full-logit comparison.
- Coherent value corruption rejected numerically despite matching payload hash.
- Wrong prefix rejected before any model execution.
- Qualified/rejected immutable reports, validated readback and overwrite refusal.
- A fresh-process CLI restore and new immutable report.

`tests/test_gpt2.py` skips only when `STATEABI_GPT2_DIR` is not set. Explicit opt-in
fails on unavailable/wrong dependencies or files, instead of silently skipping.
Its fixture denies Python socket connections throughout model load and execution.
That verifies this Python path, not OS-enforced air-gapping or all native code.
Actual commands, outcomes and result IDs are in `results/2026-12-07-t09-windows.txt`.
The same pinned 15-test suite also passed in the separate Ubuntu GPT-2
environment; see `results/2026-12-08-ubuntu-lock-and-native.txt`.

## Remaining work

WORKFLOWS.md adds a separate declared development/holdout GPT-2 calibration and
six-family holdout study. It does not extend T08's reference calibration to GPT-2.
It also adds bounded real-model reproduction and an explicit execution-setting
transition experiment. Read the current results before relying on those scopes.
Independent engines, library-version upgrades, real-model CPU benchmark distributions,
macOS, hosted real-model CI, Linux threshold calibration and OS-enforced offline
execution remain untested.
Model construction and safe byte snapshots have substantial memory overhead; the
artifact byte cap is not a process-memory limit. T10 DBSQ selection/inheritance,
public-key producer authentication, isolation, production gates and project licensing
are future work. Local operator HMAC lifecycle records are a separate supported
trust boundary, not public producer attestation.
