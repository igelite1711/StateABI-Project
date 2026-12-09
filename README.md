# StateABI

<p align="center">
  <strong>Evidence-bound qualification for reused AI inference state.</strong>
</p>

<p align="center">
  <a href="https://github.com/igelite1711/StateABI-Project/actions/workflows/ci.yml">
    <img alt="Locked CPU CI" src="https://github.com/igelite1711/StateABI-Project/actions/workflows/ci.yml/badge.svg">
  </a>
  <img alt="Project status: experimental" src="https://img.shields.io/badge/status-experimental-orange">
  <img alt="Python 3.11 to 3.13" src="https://img.shields.io/badge/python-3.11%E2%80%933.13-blue">
  <img alt="CPU only" src="https://img.shields.io/badge/runtime-CPU_only-lightgrey">
</p>

StateABI is a local, offline-first Python toolkit for checking whether saved
inference calculations remain suitable for reuse under explicitly measured
identity and numerical conditions. It captures bounded state artifacts, verifies
producer and candidate compatibility, compares clean and restored continuation,
and emits scope-bound, immutable evidence.

> [!IMPORTANT]
> StateABI is an experimental research prototype, not a production safety
> guarantee, a universal compatibility certificate, or a cross-engine cache
> transport layer.

## Repository status

| Area | Current evidence |
|---|---|
| Local reference scope | Implemented for a tiny CPU FP32 transformer and a pinned GPT-2 CPU adapter |
| Independent T11a study | 96/96 frozen tiny-Llama cases plus 8 greedy diagnostics passed on one CPU host |
| Windows validation | Reference-lock suite: 823 passed, 33 skipped, 42 subtests; demo outcomes passed |
| Ubuntu validation | Reference-lock suite: 690 passed, 15 skipped, 42 subtests; separate pinned GPT-2 suite: 15 passed |
| Production engines | Native import and cross-engine reuse remain unimplemented or blocked |
| Dependency-aware selection | Windows and Ubuntu allocations remain below the 30% target; full retesting remains the default |

The Windows and Ubuntu figures are host-specific validation records, not
cross-platform guarantees. Read [implementation status](docs/IMPLEMENTATION-STATUS.md),
the [audit](docs/AUDIT.md), and the
[plain-English overview](docs/PLAIN-ENGLISH.md) before interpreting results.

## Start here

- [Plain-English overview](docs/PLAIN-ENGLISH.md) - explain the project and scope
- [Local setup and demo](#2-install-python-and-run-windows) - create an environment and run checks
- [Implementation status](docs/IMPLEMENTATION-STATUS.md) - authoritative capability and evidence
- [Engineering specification](docs/SA-004-engineering-spec-v0.2.md) - current target design
- [Contributing](CONTRIBUTING.md) - workflow and contribution boundaries
- [Security](SECURITY.md) - private vulnerability-reporting guidance

## Core capabilities

- **Measured identity:** bind model weights, configuration, runtime, adapter,
  dependency-lock and execution settings to saved state.
- **Controlled comparison:** run clean and restored continuation under
  teacher-forced inputs, with shape, layout and numerical checks.
- **Reproducible evidence:** retain strict schemas, immutable reports, hashed
  inputs, explicit verdict codes and locally accessible result records.
- **Fail-closed behavior:** missing identity, unknown dependencies or incomplete
  evidence cannot produce a positive qualification.

## Current boundaries

- CPU reference experiments only; no GPU, macOS or hosted-CI qualification claim
- No observed native vLLM/SGLang/LMCache cache import
- No production admission, signed attestation or hostile-host guarantee
- No customer validation or completed license/name/IP clearance
- No half-precision, quantized, sharded or universal-model support

## T11a independent tiny Llama — 2026-12-09

The proposed CPU-only T11a experiment is implemented and locally qualified for
its narrow scope. A pinned Transformers/PyTorch tiny-Llama path and a separately
written NumPy path share immutable weights but implement attention, masking,
RMSNorm, RoPE, GQA, SwiGLU and cache logic separately. The frozen schedule passed
32/32 development and 64/64 holdout cases, with actual bidirectional cache import,
layout and wrong-axis checks, GQA/RoPE/position faults, cache ownership and
immutable readback; eight separate 16-step greedy diagnostics also passed. The
calibrated policy was applied unchanged to holdout.

This is not native T11 and does not validate pretrained Llama, half precision,
production engines or a hostile host. See [T11a details](docs/T11A-LLAMA.md) and
[the run record](docs/results/2026-12-09-t11a-llama.txt). The raw record remains
local at `.check-runs/t11a-20261209/study.json`.

## Windows v8 follow-up — 2026-12-09

The new Windows CPU comparison measured **27.154% allocated software savings**: 626.227 s full versus 456.181 s selected. This does not meet the unchanged 30% software target. Selection caught all 25 rejection observations, with zero misses, false rejections or unclear observations. Human review remains unmeasured and five deliberate unknown-dependency trials remain unresolved; **H2 is unsupported and full retesting remains the default**.

This separately versioned experiment reduces repeated validation and input preparation, and stops only the remaining candidate steps of an already failed numerical case. All clean controls and required case-level checks remain; full and selected arms receive the same valid optimizations. Fresh identity measurements bracket each batch. Earlier v6/v7 designs and result records are preserved.

The Windows suite passed **720 tests, with 21 skips and 42 subtests, in 135.54 s**; the demo met all four expected outcomes. The 21 skips cover 15 opt-in GPT-2 tests, five Linux-specific tests and one Windows directory-symlink test. No new GPT-2, Ubuntu, GPU or native serving-engine result is claimed.

See [the v8 protocol](docs/SELECTION-V8.md), [actual measurements](docs/results/2026-12-09-t10-v8-native.txt) and [the plain-English explanation](docs/PLAIN-ENGLISH.md).

## Consolidated specification v0.2 — 2026-12-08

StateABI is an experimental Python toolkit for checking whether saved AI
inference state is suitable for reuse under explicit identity and numerical
checks. It is a research prototype, not a production safety guarantee or a
cross-engine compatibility layer.

**Project stage:** experimental and under active research. Read
[the implementation status](docs/IMPLEMENTATION-STATUS.md) for what works and
what remains unvalidated. Collaboration expectations are in
[CONTRIBUTING.md](CONTRIBUTING.md); security reporting guidance is in
[SECURITY.md](SECURITY.md).

Read the [consolidated engineering specification](docs/SA-004-engineering-spec-v0.2.md)
for the current target design, the [comparison](docs/SPEC-COMPARISON-v0.2.md)
for what was retained/adopted/deferred, and the [research ledger](docs/SPEC-RESEARCH-v0.2.md)
for external sources. This contributor-readiness update does not change
package/schema versions, runtime behavior, tests, policies, locks or historical
evidence.

The baseline incorporates the recorded Ubuntu CPU checks and its 17.39%
allocated v6 saving alongside Windows' 24.601%; neither meets 30%. Full retesting
remains the default. The independent tiny-Llama CPU transfer experiment is now
implemented and locally qualified for its narrow scope; parser/resource hardening
and native engine integration remain future or blocked work. The existing
independent scalar oracle is retained. Implementation status and dated result
records govern actual capability, not a proposed requirement.

## T10–T12 review — 2026-12-08

T10 delivery is implemented and evaluated; its stronger H2 gate remains
unsupported. The separate v6 campaigns measured 24.601% software savings on
Windows and 17.39% on Ubuntu, both below 30%; full retesting stays the default.
[T10 closeout](docs/T10-CLOSEOUT.md) separates these outcomes.

T11 now has a pinned [experiment design and local preflight](docs/T11-CROSS-ENGINE.md)
and additional synthetic evidence-intake tests. Actual production-engine import
has not run on the available Windows or CPU-only Ubuntu hosts, which lack the
two required 80 GB NVIDIA GPUs. T12 now has a [public-source review and
hold decision](docs/T12-REVIEW.md) plus an [interview/operator protocol](docs/CUSTOMER-DISCOVERY.md).
A later [public operator-issue scan](docs/T12-DESK-RESEARCH.md) records reported
silent cache-reuse failures and close provenance-checking prior art; it is not
interview evidence. An owner-invited [external validation intake](docs/EXTERNAL-VALIDATION.md)
and redacted bundle validator are prepared; no external evidence has been
received. There are zero customer interviews; legal/name/license clearance
remains open. These are prepared and tested local deliverables, not completed
native or market validation. See [the current review record](docs/results/2026-12-08-t10-t12-review.txt).

**Start here.** StateABI tests whether previously saved calculations remain
suitable for reuse. This project includes the research plan, requirements,
implementation blueprint, tool-independent development instructions and an
experimental Python implementation. It is not a finished product.

The local refinement workflows are documented in [WORKFLOWS.md](docs/WORKFLOWS.md):
frozen/offline run inputs, GPT-2 calibration and directional transition studies,
diagnostics/replay/reduction, measured test-selection campaigns, a local disk-cache
worker, and authenticated evidence lifecycle records. Run
`python -m stateabi.workflows --help`; consult
[IMPLEMENTATION-STATUS.md](docs/IMPLEMENTATION-STATUS.md) for actual validation and
remaining external-engine work.

## 1. Extract and open

Extract the ZIP to a folder you can find, then open the inner `StateABI-Project` folder in any editor or terminal. Read `docs/PLAIN-ENGLISH.md` for the project explanation. SA-004 is the consolidated target design; SA-001 through SA-003 preserve the original research, requirements and milestone history. Implementation status and dated results govern actual capability. Use `START-PROMPT.md` for your first coding session.

## 2. Install Python and run (Windows)

Use CPython 3.12.10 AMD64 for the accepted Windows dependency lock. The package declares Python 3.11–3.13 support, but other interpreter/platform combinations are not validated by this lock. Open PowerShell in the project directory and run these commands individually, stopping if any exits nonzero. The first dependency installation needs internet access and may download a substantial CPU-only PyTorch package. You do not need a GPU or an API key. Use a current Microsoft VC++ runtime; see `docs/DEPENDENCIES.md` for the recorded host-specific workaround and offline wheelhouse procedure.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu -r locks/windows-cp312-amd64.txt
.\.venv\Scripts\python.exe -m pip install --no-index --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m stateabi demo
.\.venv\Scripts\python.exe -m stateabi schema --out .\schemas
```

Check that `py -3.12 --version` reports 3.12.10 and that it is a 64-bit installation. If unavailable, install that interpreter or resolve and validate a separate native lock for the available version. Do not silently substitute another Python version into this procedure. These commands call the virtual environment directly and do not require changing PowerShell execution policy. Existing environments need not be recreated to run checks.

## 3. Ubuntu x86_64 (validated) and macOS (exploratory)

Ubuntu 26.04 x86_64 with CPython 3.12.16 is validated against the accepted `locks/linux-cp312-x86_64.txt` lock. Use a 3.12.16 x86_64 interpreter and run these commands individually, stopping if any exits nonzero:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu -r locks/linux-cp312-x86_64.txt
.venv/bin/python -m pip install --no-index --no-deps --no-build-isolation -e .
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q
.venv/bin/python -m stateabi demo
.venv/bin/python -m stateabi schema --out ./schemas
```

Check that `python3.12 --version` reports 3.12.16 and that it is a 64-bit build. If your distribution provides a different patch version, provision 3.12.16 or resolve and validate a separate native lock; do not silently substitute another interpreter. The validated host provisioned CPython 3.12.16 with uv 0.13.13 and installed from a hash-checked local wheelhouse. The optional GPT-2 variant is `locks/linux-cp312-x86_64-gpt2.txt`. Exact commands, versions, hashes, test counts and the v6 campaign result are in [the Ubuntu lock/native record](docs/results/2026-12-08-ubuntu-lock-and-native.txt) and [the Ubuntu v6 record](docs/results/2026-12-08-t10-v6-linux.txt).

macOS remains exploratory and unvalidated; the Windows and Ubuntu locks do not cover it:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install torch
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pytest -q
.venv/bin/python -m stateabi demo
.venv/bin/python -m stateabi schema --out ./schemas
```

## 4. Understand what you see

The demo runs four cases: valid cached continuation, wrong prefix, modified cache with stale digest, and modified cache with a matching recomputed digest. The first must qualify within the toy scope; the others must be rejected with the expected reason. These are synthetic results, not production qualification or proof of DBSQ. The demo returns a nonzero exit status if this illustrative experiment does not behave as expected.

The `schema` command writes five versioned JSON Schema files (environment fingerprint, state manifest, policy, evidence and aggregate report) using strict versioned metadata models. These schemas validate metadata objects; they are not a signature or deployment authorization.

T04 adds a bounded local artifact format: a canonical `manifest.json` plus a `state.safetensors` tensor payload. `artifact-inspect --path DIR` validates the directory and prints non-sensitive summary metadata. The writer uses a staging directory and atomic rename and refuses an existing destination. The reader rejects symlinked roots, checks the opened file identity, and hashes and parses the same bounded byte snapshot, so replacement after hashing cannot substitute different tensor bytes. It validates tensor keys, shapes, dtypes and finite values. The snapshot adds memory overhead; the 256 MiB logical payload limit is not a process-memory limit. It does not execute arbitrary code or use pickle. This is local experimental IO, not a signed evidence store or permission to reuse state.

## T05: measured producer identity

`python -m stateabi fingerprint --lock locks/windows-cp312-amd64.txt` measures
the local reference model's weights, configuration, token-ID contract, installed
runtime bytes, adapter code, dependency lock, CPU and execution settings.
`capture_artifact` now derives identity and writes a bounded `producer.json`
sidecar. `load_artifact_for_model` checks producer/candidate identity and prefix
bindings before loading tensors; old artifacts without the sidecar remain
structurally inspectable but cannot pass this checked import.

Run `python scripts/check_identity.py --lock locks/windows-cp312-amd64.txt` for
the real native capture/import smoke check. It performs fresh file hashing and
retains diagnostic artifacts under `.check-runs/`. See [docs/FINGERPRINTS.md](docs/FINGERPRINTS.md)
for APIs, field definitions, error codes, test scope and limitations. Identity
equality is not numerical qualification; the original demo remains synthetic.

## T06: identity-gated numerical verification

`verify_artifact` and `artifact-verify` connect T05 checked import to repeated
clean controls and the shared numerical engine. They prove incremental cache use
with execution counters and cache checks, compare the full vocabulary at matching
token positions, and remeasure identity afterward. Explicit provisional thresholds
are required; this does not implement T07 versioned policy or immutable evidence.

```powershell
python -m stateabi artifact-verify --path artifacts/t06-example --prefix 1 3 5 7 --continuation 2 4 6 --tolerance 1e-4 --kl-limit 1e-7 --threads 1
python scripts/check_harness.py --lock locks/windows-cp312-amd64.txt
```

The first command requires a fresh matching artifact; see [docs/HARNESS.md](docs/HARNESS.md)
for capture, API usage, boundary protocol, exit codes and limitations. The native
checker creates its own cases and retains local diagnostics under `.check-runs/`.
T05 artifacts need recapture after this source change. The final Windows suite
passes 260 tests with one existing symlink skip; exact validation is recorded in
`docs/results/2026-12-07-t06-windows.txt`. T07 is implemented below.

## T07: versioned policies and immutable reports

`verify` executes an explicit versioned policy, seals fresh evidence and commits
an immutable report directory. `report` validates and reads historical reports.
Aggregation checks exact scope, workload, input bindings, completeness, controls
and numerical limits; stale or missing evidence cannot qualify. The original
T06 `artifact-verify` remains a diagnostic command.

```powershell
python -m stateabi verify --state artifacts/t07-example --case configs/reference-case-v1.json --policy configs/reference-policy-v1.json --out reports/t07-example --threads 1
python -m stateabi report --input reports/t07-example --format json
python scripts/check_reports.py --lock locks/windows-cp312-amd64.txt
```

The first command requires a freshly captured matching artifact and a new output
directory. See [docs/POLICIES-AND-REPORTS.md](docs/POLICIES-AND-REPORTS.md) for capture,
Python suite APIs, exact policy rules, CLI exits, interruption handling and trust
limits. Example thresholds remain provisional. Reports contain hashed inputs and
aggregates; reading a historical report does not qualify a changed environment.
Results are recorded in `docs/results/2026-12-07-t07-windows.txt`. T08 fault/calibration studies and benchmarks are implemented below; production qualification remains out of scope.

## T08: fault study, calibration and CPU benchmarks

T08 adds a versioned 32-development/64-holdout reference study, a frozen calibrated
policy and a 466-observation fault matrix. It keeps the original example policy
and demo thresholds unchanged. Study records use actual serialized caches and
identity measurements bracketing the batch; they are explicitly separate from
T07 fresh qualification evidence.

```powershell
python scripts/run_study.py --out .check-runs/my-t08-study --lock locks/windows-cp312-amd64.txt --benchmarks
```

Use a new directory. Benchmarks run sequentially in separate worker processes,
with one warmup and five measured repetitions for metadata, numerical, fingerprint
and full policy/report paths. Full-policy measurements include normal fresh
identity scans and immutable report roundtrips. No latency threshold makes CI fail.

See [docs/FAULT-STUDY.md](docs/FAULT-STUDY.md) for the frozen design, calibration
formula, matrix and trust boundary; [docs/BENCHMARKS.md](docs/BENCHMARKS.md) records
actual CPU/memory measurements and their limits. Native results and commands are
in `docs/results/2026-12-07-t08-windows.txt`. The new
`configs/reference-calibrated-t08-v1.json` binds the exact 64-case workload and
must not be substituted into a one-case CLI invocation. T09 real-model work
is described below; no model download was part of T08.

## T09: pinned real-model adapter

T09 adds a local pretrained GPT-2 adapter pinned to an immutable checkpoint and
Transformers 4.57.3. It restores real K/V tensors through the same identity-gated
numerical harness and immutable report APIs. Use a separate environment and the
new `locks/windows-cp312-amd64-gpt2.txt`; the reference lock remains unchanged.

See [docs/REAL-MODEL.md](docs/REAL-MODEL.md) for verified model files, license
review, setup, Python/CLI usage, tests and limitations. `verify`, `artifact-verify`
and `fingerprint` now accept `--model-dir` for this exact local checkpoint.
`scripts/check_gpt2.py` runs real capture/restore, positive and negative controls,
immutable reports and fresh-process CLI verification. It requires a new output
directory and uses explicit provisional GPT-2 thresholds fixed before measurement.
This is shared-implementation validation; real-model calibration and independent
engines remain future work. T08's tiny-model calibration is unchanged.

## 5. Collaborate and develop

Read [CONTRIBUTING.md](CONTRIBUTING.md) before proposing or making changes. It
explains the validated setup, checks, evidence expectations and current limits on
external contributions. Consult [docs/IMPLEMENTATION-STATUS.md](docs/IMPLEMENTATION-STATUS.md)
for actual status and remaining work. `START-PROMPT.md` provides tool-independent
development context for a human or coding assistant.

The GitHub repository is public, but this local codebase has not been published
there. No project license has been selected and name/IP clearance is incomplete.
Public visibility is not an open-source license: do not redistribute this
codebase or submit external contributions until the owner publishes explicit
release and contribution terms.

## Folder map

```text
StateABI-Project/
  README.md                  Start here
  CONTRIBUTING.md            Collaboration workflow and contribution boundaries
  SECURITY.md                Private vulnerability-reporting guidance
  START-PROMPT.md        First development assignment
  AGENTS.md                  Tool-independent project guardrails
  docs/                      Plain-English explanation, 3 specifications,
                             decision log, audit and result records
  locks/                     Accepted platform-specific dependency locks
  src/stateabi/              Experimental starter Python package
  tests/                     Automated starter tests
  configs/                   Reserved for policies/configuration
  .github/                    Locked Windows CI workflow and pull request template
  pyproject.toml             Python package configuration
```

## Important limits

No production use, no bundled model weights, no cross-engine validation, no
formal certification, no proven patentability or confirmed customers. Prior-art
links were rechecked at the page/abstract level, not a full patent or literature
review. See [docs/AUDIT.md](docs/AUDIT.md). Hash-pinned Windows CPython 3.12
AMD64 and Ubuntu x86_64 CPython 3.12 locks are accepted; macOS remains
outstanding. The supplied source is experimental; no final license has been
selected. The full proposed CLI is not implemented; `verify`, historical
`report`, `demo`, `schema`, `artifact-inspect`, `fingerprint` and
`artifact-verify` work today.

## One-command local verification

After installing, run `python scripts/check.py` with the virtual environment's Python. It executes all tests and the demonstration, stops on failures and returns a nonzero status. The checked-in results describe the recorded native Windows and Ubuntu validation environments, not your own machine; run the checks again after extracting. Open `docs/AUDIT.md` for the current audit and unresolved issues.

The runner creates a fresh `.check-runs/run-*` directory for each invocation and
prints its path. It sets child-process TEMP/TMP/TMPDIR, pytest's base temporary
directory and pytest's cache directory there, avoiding inaccessible old user-temp
or `.pytest_cache` directories. Scratch files are retained locally for diagnosis
and ignored by version control; repeated runs accumulate scratch directories.
No test selection, assertions or numerical thresholds are changed. Direct
`python -m pytest` still uses pytest's normal temporary-directory configuration.

Lock generation, the native Windows and Ubuntu procedures and offline installation are described in [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md). The accepted locks were clean-installed from hash-checked local wheelhouses; the macOS lock remains outstanding. See `docs/IMPLEMENTATION-STATUS.md` for current status, `docs/results/2026-12-08-ubuntu-lock-and-native.txt` for the Ubuntu evidence and `docs/results/2026-12-07-t04-windows.txt` for the Windows T04 evidence.

## Experimental test selection

T10 v6 keeps the v5 fresh numerical checks across the exact reviewed CPU thread
change and runs each holdout arm in one fresh worker process per campaign sample.
It records both runtime identities, runs every affected test, includes a
corrupted-state control and retains isolated process peaks. Ordinary
qualification still uses strict identity; other runtime changes need separate
reviewed evidence. Existing dependency coverage checks and unknown-field
fallback remain. See [the runtime contract](docs/SELECTION-RUNTIME.md).

V6 performs the full 32/64 comparison with 12 holdout worker processes. It caught
25 of 25 rejection observations with 0 misses and 0 inconclusive observations.
Unknown-field coverage remains unresolved in five deliberate negative-control
trials. Setup-inclusive software savings were 24.601% against full retesting, below
the unchanged 30% target, though every paired sample was faster. Isolated process
peaks were effectively equal (487.64 MiB full versus 488.71 MiB selected), so no
memory saving was observed. Human review costs were not recorded and remain
unknown. Strict H2 is unsupported; full retesting remains the default.

The full cold-process campaign, exact setup charges, peaks and 661 passing tests
are recorded in [the v6 execution record](docs/results/2026-12-08-t10-v6-native.txt).
The historical [v5](docs/results/2026-12-07-t10-v5-native.txt),
[v4](docs/results/2026-12-07-t10-v4-native.txt),
[v3](docs/results/2026-12-07-t10-v3-native.txt) and
[v2](docs/results/2026-12-07-t10-v2-native.txt) results remain unchanged.

## Ubuntu x86_64 validation

A second native target is locally validated for the reference CPU scope. Native
Ubuntu 26.04 x86_64 CPython 3.12 locks (`locks/linux-cp312-x86_64.txt` and the
optional GPT-2 variant) were resolved from native pip reports, hash-checked,
installed offline into fresh environments and tested. Platform branches add
Linux native-image, CPU and peak-memory measurement; the Windows code path and
numerical rules are unchanged. Windows evidence does not approve Ubuntu state,
and the fingerprint contracts are deliberately distinct.

The Ubuntu suite passed **690 tests with 15 GPT-2 opt-in skips and 42 subtests**;
the demo, native harness, immutable reports and the separate pinned GPT-2 suite
(15 tests) all passed. A fresh Ubuntu v6 campaign caught 25 of 25 rejections with
0 misses and 0 unclear observations, but saved **17.39%** in the frozen
setup-inclusive cost accounting (allocated common setup is charged per sample),
below both the unchanged 30% target and the Windows 24.601% result. Per-arm peaks
were 267.40 MiB full and
271.40 MiB selected, so no memory saving was observed. Strict H2 remains
unsupported and full retesting remains the default. See
[the Ubuntu lock/native record](docs/results/2026-12-08-ubuntu-lock-and-native.txt)
and [the Ubuntu v6 record](docs/results/2026-12-08-t10-v6-linux.txt). macOS,
hosted CI and OS-level offline enforcement remain outstanding.

T11 remains blocked on this host. The reviewed upstream cross-engine example
reuses only part of the prompt cache, which does not satisfy the full-prefix
`external_serving` intake contract; the evidence needed to close that gap is in
[docs/T11-EXTERNAL-ENGINE-GAP.md](docs/T11-EXTERNAL-ENGINE-GAP.md). T12's three
prospective design-partner interviews and independent operator trial are
planned, not run. A separate [public operator-issue
scan](docs/T12-DESK-RESEARCH.md) is desk research only and does not count as an
interview; see [docs/T12-VALIDATION-PLAN.md](docs/T12-VALIDATION-PLAN.md).

Use `python scripts/run_selection_study.py --version v6 --out NEW_LOCAL_DIR --lock locks/windows-cp312-amd64.txt`
for a new v6 reference campaign; `--version v5` remains available for historical
runs and `--version v7` runs the v7 identity-reuse variant (Ubuntu results remain
below the 30% target). Use `--read` to validate completed v2/v3/v4/v5/v6/v7
campaigns. The
snapshot-only CLI still requires `--allow-unmeasured-research`;
it does not measure input bytes. T07 qualification remains fresh-only.
See [selection protocol and costs](docs/SELECTION.md) for limitations.

## Source checksums

Run `python scripts/checksums.py` to verify the current source, tests, configuration, lock and documentation inventory. After reviewing intentional edits, regenerate it with `python scripts/checksums.py --write`. The inventory excludes itself, environments, wheelhouses, temporary files and bytecode. The original archive inventory is preserved at `docs/results/SHA256SUMS-original.txt`; it is historical and is not a verification target for the current source. Checksums detect changes against this local inventory, not malicious replacement of both the inventory and source.
