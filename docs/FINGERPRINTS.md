# T05 producer identity — reference adapter v1

T05 measures producer identity for the existing `TinyTransformer`: native Windows
CPython, CPU FP32, two layers, two KV heads, head dimension 16, vocabulary 64,
learned absolute positions, and full causal attention. It does not implement a
general model adapter or authenticate a producer. The host, Python process,
installed files and artifact directory must be trusted and quiescent.

## Commands and Python API

Use the existing validated environment from the project root:

```powershell
.\.venv-lock-check-t04\Scripts\python.exe -m stateabi fingerprint --seed 42 --lock locks/windows-cp312-amd64.txt
.\.venv-lock-check-t04\Scripts\python.exe scripts/check.py
.\.venv-lock-check-t04\Scripts\python.exe scripts/check_identity.py --lock locks/windows-cp312-amd64.txt
```

`fingerprint` writes an `EnvironmentFingerprint` JSON object to stdout. A hard
unsupported condition returns exit 2 with JSON reason; unavailable identity
returns exit 3 / `inconclusive` / `E_DEP_UNKNOWN`. It does not install dependencies,
download model weights, read prompts, publish data, or issue qualification.
The optional `--lock` defaults to the accepted lock in this source checkout.
Other installations should supply their native lock explicitly; missing identity
never silently falls back to a version string or a placeholder digest.

```python
from stateabi.reference import TinyTransformer
from stateabi.fingerprint import fingerprint_producer
from stateabi.artifacts import (
    capture_artifact, write_artifact, load_artifact_for_model,
)

model = TinyTransformer(seed=42)
lock = "locks/windows-cp312-amd64.txt"
producer = fingerprint_producer(model, dependency_lock=lock)
artifact = capture_artifact(model, [1, 3, 5, 7], producer, dependency_lock=lock)
write_artifact("artifacts/example", artifact)  # refuses an existing destination
restored = load_artifact_for_model(
    "artifacts/example", model, [1, 3, 5, 7], dependency_lock=lock,
)
```

The third argument to `capture_artifact` is now optional. When supplied it is a
claim to verify against fresh measurement, not a source of identity values.
Synthetic or stale caller fingerprints are rejected before prefill. Capture
measures identity before and after prefill and refuses a changed producer.
Standalone measurement also checks that weights, configuration and execution
settings did not change while runtime files were being measured.

## What each field binds

| Field | Measurement |
|---|---|
| `model_id` | Allowlisted reference architecture contract, `stateabi.tiny-transformer.cpu-fp32.v1` |
| `model_revision`, `weights_digest` | Actual loaded named CPU FP32 tensor bytes and shapes; revision is the weight digest, not an asserted seed label |
| `config_digest` | Actual supported module structure, linear/embedding geometry, normalization shape/epsilon/affine settings, activation mode, attention/position/layout contract |
| `tokenizer_digest` | Fixed explicit token-ID contract: integers 0–63, no text encoding, normalization or special tokens; no external tokenizer is present |
| `runtime_name`, `runtime_version` | Loaded PyTorch runtime and its actual version, checked against installed metadata and lock |
| `runtime_build_digest` | Python version, launcher/base-executable byte hashes, PyTorch build configuration, locked installed versions, installed `.py`/`.pyd`/`.dll`/`.so`/`.pth` code hashes, startup customization, and selected actual loaded numerical/CPython/MSVC runtime image hashes |
| `adapter_id`, `adapter_digest` | Reference adapter contract and the source bytes of every Python module in `src/stateabi/` |
| `dependency_lock_digest` | Exact native hash-pinned lock bytes; header must match CPython version/platform/architecture, pins must match the installed distribution set except this editable project |
| `device_type`, `device_identity`, `dtype` | CPU FP32 plus a digest of Windows CPU registry identification, architecture, logical CPU count, OS version and PyTorch CPU capability |
| `execution_digest` | Threads/inter-op threads, deterministic/warn-only flags, default dtype, matmul precision, MKLDNN flags, CPU autocast dtype, observed FP32 subnormal preservation, relevant OMP/MKL/ISA environment values, inference/attention contract |
| `fingerprint_id` | Canonical digest over all other fingerprint fields |

Unsupported model subclasses/structures, training mode, forward hooks,
instance-overridden methods, nonfinite weights, non-CPU/non-FP32 parameters,
unsupported geometry and active CPU autocast are rejected. Device and runtime
measurement currently supports Windows; it fails closed on other platforms.
Distinct loaded libraries with the same basename are all recorded. This host,
for example, loads two different `vcruntime140.dll` images.

The collector reads actual installed code bytes rather than trusting wheel
`RECORD` hashes. The lock supplies exact versions and wheel provenance; measuring
installed bytes detects changes even if a package version string is unchanged.
The current runtime contract is `windows-cpython-installed-runtime-v2`. It parses
RECORD membership directly, binds its text, and requires every declared executable
member to exist within the environment. Missing code cannot be filtered out by
metadata enumeration. Each new scan hashes actual bytes freshly; duplicate paths
within that same scan reuse a digest only after a file identity/size/timestamp
check. There is no cross-scan digest cache. V5 uses a reusable bounded read buffer,
sized to small files, while preserving all byte hashing and drift checks. Same-size edits with restored mtime
between scans are rehashed. See [T10 v4 coverage/performance](SELECTION-COVERAGE.md).
Changing this identity requires appropriate artifact recapture/requalification;
historical evidence is still readable. This remains a research measurement, not
a production-performance or hostile change-and-restore defense. RECORD covers
declared members, not arbitrary unlisted code or dynamic data dependencies.
Unrelated process plugins, arbitrary
in-memory patches, kernel/firmware state and the entire Python standard library
are not attested. Python executable/DLL identity is not a signed interpreter
attestation. Concurrent installers or hostile filesystem mutation are unsupported.

## Artifacts and pre-import checks

New captures write three files atomically in the existing staging directory:

- `manifest.json`: unchanged StateManifest schema `0.1`.
- `state.safetensors`: bounded tensor payload, with the existing digest/shape checks.
- `producer.json`: canonical EnvironmentFingerprint schema `0.1`, bounded to 1 MiB.

The manifest binds the producer fingerprint ID and repeats its weights/config/
tokenizer digests. Reads and writes validate that these agree. A sidecar is not
a signature: replacing and resealing both files is outside the trusted-local
integrity guarantee.

`load_artifact_for_model` loads metadata, measures the candidate and applies
`check_identity` **before deserializing payload tensors**. It checks:

- Fingerprint IDs, manifest-to-producer binding and metadata validity.
- Candidate weights/config/tokenizer equality (`E_MODEL` on mismatch).
- Prefix length/token digest, positions and causal-mask digest (`E_PREFIX`).
- The reference cache geometry/layout/dtype (`E_LAYOUT`).
- Exact remaining producer/candidate identity. A changed runtime, adapter,
  device, dependency set or execution setting yields `E_DEP_UNKNOWN` and
  requires requalification; it cannot inherit an old approval.

Old two-file T04 artifacts remain readable with `load_artifact` and
`artifact-inspect` for structural inspection. Their producer is `None`, and
`producer_identity_available` is false in CLI output. They cannot pass the new
checked import: recapture with measured identity is required. A successful
identity gate is not a numerical verdict or production authorization.

## Validation and next work

Acceptance coverage includes AT-01 (weight/config/runtime identity changes),
AT-02 (token/position/mask binding), and AT-05 (hard identity rejection before
tensor import). The T05 Windows suite passed 209 tests with one existing
directory-symlink skip. Five JSON Schemas are unchanged. Unit artifact tests use
an explicitly named runtime-digest substitute to avoid repeatedly scanning the
same installed files; they still measure real model/config/lock/device/execution
state. `scripts/check_identity.py` separately exercises actual native runtime
measurement, capture, exact tensor restoration, clean/resumed logits, wrong
prefix rejection and wrong-weight rejection without that substitute. It retains
local diagnostic artifacts in ignored `.check-runs/identity-*` directories.

T06 now integrates these checks with the shared numerical harness; see HARNESS.md. It also remeasures identity after numerical execution and rejects instance overrides of the execution-counter method. Old artifacts need recapture whenever the measured adapter source changes. The original
`assurance.capture/verify` and demo remain explicitly synthetic/in-memory and do
not claim the new artifact identity guarantee. T07 now implements policies, fresh evidence aggregation and immutable report storage; see POLICIES-AND-REPORTS.md. Real model/tokenizer adapters,
cross-engine/platform qualification, signed provenance, process resource limits,
OS-enforced offline execution and hosted CI evidence remain future work.

## T09 extension

The reference contract above remains supported. T09 also supports the exact
pinned GPT-2 adapter with its own geometry, vocabulary, model inventory and native
dependency lock. It uses these same identity, numerical and report APIs. Real
cases explicitly select `model_contract: "gpt2.v1"`; real report scope is bound
and labeled separately. Historical reference contexts without that optional
field remain readable. See REAL-MODEL.md for the precise contract, commands and
provisional limits. No reference calibration is transferred to GPT-2.
