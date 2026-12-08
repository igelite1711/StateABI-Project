# Native CPU dependency locks — T01–T04

A native Windows CPython 3.12 AMD64 lock is accepted at
`locks/windows-cp312-amd64.txt`, SHA-256
`546BAF54328020A5F85311644808D75D275BC91F0E2DEB21867669EE49BDAC82`.
It was refreshed after adding pydantic and safetensors, generated from a native
pip report, downloaded with hash checking, installed into a fresh venv from a
24-wheel local wheelhouse with `--no-index`, and passed `pip check`, the complete
test suite, schema export, artifact round-trip/inspection and the four-case demo.
The T01 lock without pydantic and the T02 lock without safetensors are
superseded. A native Ubuntu x86_64 CPython 3.12.16 lock is accepted at
`locks/linux-cp312-x86_64.txt`, SHA-256
`5879F8BA4DAEA36F0E49F61F26E299AFD269B96E174111563D81C515EA2F6EDE`,
with the optional GPT-2 variant at `locks/linux-cp312-x86_64-gpt2.txt`,
SHA-256 `AA6AC02D3FAE3D92FB699CE41406CDC5C4AEEF2BD0DE54CB30362BA1C82CBAAD`.
Both Ubuntu locks were resolved natively, downloaded with hash checking and
installed offline from local wheelhouses, and passed `pip check`. The reference
lock also passed the complete suite, the demo, native harness and immutable
reports; the GPT-2 lock passed the 15-test opt-in suite in its separate
environment. Exact commands and counts are in
`results/2026-12-08-ubuntu-lock-and-native.txt`. macOS remains unresolved and
unvalidated. The converter's synthetic tests are utility tests,
not substitutes for native evidence; see `results/2026-12-07-t04-windows.txt`,
`results/2026-12-07-t02-t03-windows.txt` and the earlier
`results/2026-12-07-t01-windows-lock.txt`.

`scripts/lock_dependencies.py` converts a native pip version-1 installation report
to sorted, exact requirements with one SHA-256 wheel hash per distribution. It
checks native Python/platform identity, wheel tags, names/versions, Python
requirements, transitive dependency closure, extras and markers, project/build/test
requirements, and official public wheel URLs. Windows/Linux require an explicit
official `+cpu` PyTorch build. Invalid reports create no lock; existing output is
not overwritten. The script performs no network requests or installation.

This is a project utility, not a general dependency resolver. Pip performs the
resolution. Input reports must come from a trusted local resolver. A report can
lie about metadata or hashes; hash verification during download/install, `pip check`,
and the complete runtime suite remain mandatory. Missing metadata in a forged
report cannot be recovered by the converter. GPU dependencies, private indexes,
source distributions, VCS/local dependencies and direct-URL dependency declarations
are outside this workflow. Wheel provenance URLs are comments in the lock; pins
and hashes permit later installation from a local wheelhouse.

The supported pip report format and its limitations are documented in the
[pip installation-report reference](https://pip.pypa.io/en/stable/reference/installation-report/).
Pip reports describe the environment that generated them; do not use a foreign
`--platform` resolution as native runtime evidence.

## Native Windows resolution procedure

The validated Windows command used CPython 3.12.10 AMD64 and these exact
resolved versions: torch 2.9.1+cpu, numpy 2.3.5, pydantic 2.14.4,
pydantic-core 2.50.5, annotated-types 0.8.0, typing-inspection 0.4.5,
typing-extensions 4.16.0, safetensors 0.8.0, pytest 9.2.0, packaging 26.4,
setuptools 84.2.1, pip 26.3 and wheel 0.48.0, with their pinned transitive
dependencies (24 distributions total). Run in a normal local PowerShell with a
working Python installation and dependency download access. These commands
download public dependencies only. They do not upload the project, model data or
tests.

```powershell
py -3.12 -m venv .venv-resolve
$stateabiPython = '.\.venv-resolve\Scripts\python.exe'
& $stateabiPython -m pip install 'pip>=23' 'packaging>=24,<27'
New-Item -ItemType Directory -Force .dependency-work
& $stateabiPython -m pip install --dry-run --ignore-installed --only-binary=:all: --index-url https://pypi.org/simple --report .dependency-work/windows-cp312-amd64.report.json 'https://download-r2.pytorch.org/whl/cpu/torch-2.9.1%2Bcpu-cp312-cp312-win_amd64.whl' 'numpy==2.3.5' 'pydantic==2.14.4' 'safetensors==0.8.0' 'pytest==9.2.0' 'packaging==26.4' 'setuptools==84.2.1' 'pip==26.3' wheel
& $stateabiPython scripts/lock_dependencies.py .dependency-work/windows-cp312-amd64.report.json --out .dependency-work/windows-cp312-amd64.candidate.txt
```

Check `$LASTEXITCODE` after each Python command; stop on failure. The torch wheel
is supplied as a direct official URL so non-torch packages resolve from PyPI with
SHA-256 metadata. Resolving torch through the extra index selected Jinja2 and
colorama from the PyTorch mirror without archive hashes; the converter correctly
refused that report. For a different CPython minor version, substitute the matching
official `+cpu` wheel URL and rerun natively. The converter derives required
dependency ranges from the current `pyproject.toml` and rejects missing or
incompatible entries. It also includes pip and wheel as install/build tooling. If
project dependencies change, update the resolver command to include them and
regenerate on each target. Do not relax project bounds to make resolution pass;
record conflicts instead.

Resolve each CPython minor version separately. The lock header records the exact
Python patch version and native architecture. Revalidate after interpreter changes;
the requirements text itself does not enforce the header's environment description.

The Windows smoke test requires a current Microsoft VC++ 2015-2022 runtime. The
audited host had an outdated System32 MSVCP140 and used a disposable venv-local
runtime preload as host remediation; that preload is not a project or lock
dependency. See the result record for details.

## Fresh installation and offline verification

For Windows CPython 3.12 AMD64 this procedure was executed on 2026-12-07 with the
T04 safetensors lock and succeeded; exact commands, versions and exits are in
`results/2026-12-07-t04-windows.txt`, with earlier records in
`results/2026-12-07-t02-t03-windows.txt` and the T01 record. First acquire every
selected wheel using hash checking. Then create a second clean environment with
the same base interpreter and install exclusively from those files:

```powershell
& $stateabiPython -m pip download --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu --dest .dependency-work/wheels -r locks/windows-cp312-amd64.txt
py -3.12 -m venv .venv-lock-check
$stateabiCheckPython = '.\.venv-lock-check\Scripts\python.exe'
& $stateabiCheckPython -m pip install --no-index --find-links .dependency-work/wheels -r locks/windows-cp312-amd64.txt
& $stateabiCheckPython -m pip install --no-index --no-deps --no-build-isolation -e .
& $stateabiCheckPython -m pip check
& $stateabiCheckPython scripts/check.py
```

Check and record each exit code. The lock supplies `--require-hashes` and
`--only-binary=:all:`; do not remove these. Installing the local project separately
with `--no-deps --no-build-isolation` uses the pinned tools without resolving new
dependencies. Keep wheelhouses local and out of the source inventory.

Acceptance requires saved versions, exact commands and exits, a clean install,
`pip check`, the complete tests, four-case demo and an artifact
write/load/inspect smoke test, plus an offline run in a network-disabled
environment. Installation from `--no-index` alone does not prove that arbitrary
code cannot access the network. The 2026-12-07 Windows run did not enforce
OS-level network isolation for the test process, so that specific offline claim
remains outstanding. Save native OS/CPU/thread details, resolver report and
lock hash alongside results. The accepted Windows lock is retained as a
platform-specific functional baseline and is now used by Windows CI configuration;
this does not close the outstanding OS-level offline acceptance condition. Do not claim hosted CI
execution merely by editing its configuration.

## Linux and macOS

The Ubuntu x86_64 CPython 3.12.16 procedure was executed on 2026-12-08 and is
recorded in `results/2026-12-08-ubuntu-lock-and-native.txt`. It used a native pip
resolution report, the project converter, hash-checked downloads into local
wheelhouses and separate fresh venvs installed with `--no-index`. Linux uses the
official `+cpu` torch build and CPU index as above; the reference lock was
accepted after `pip check`, the complete suite, the demo, native harness and
immutable reports, and the optional GPT-2 lock after `pip check` and the 15-test
opt-in suite in its own environment. Choose filenames reflecting the actual
platform, architecture and Python minor. macOS has still not been resolved or validated in
this assignment. Wheel existence and runtime success must be measured there.
No cross-platform claim follows from the Windows or Linux locks. Linux and
Windows fingerprints intentionally use distinct contract labels; evidence and
artifacts do not transfer between them.

## Offline utility checks

With the project's dev dependencies available:

```text
python -m pytest -q tests/test_dependency_locks.py
```

These tests never fetch dependencies or import PyTorch. They exercise rejection
paths and deterministic output using clearly synthetic reports, including CLI
failure without creating or overwriting a lock.

## Review maintenance validation — 2026-12-07

README's Windows quick start and `.github/workflows/ci.yml` now install from
`locks/windows-cp312-amd64.txt`, then install this package with
`--no-index --no-deps --no-build-isolation`. CI pins CPython 3.12.10 x64 on
Windows 2022, checks source checksums and dependencies, runs `scripts/check.py`,
and exports schemas. This configuration has not been executed on a hosted runner.
Neither Linux/macOS nor Python 3.11/3.13 are covered by this Windows lock.

The review used the already installed `.venv-lock-check-t04`, not a fresh install.
`pip check` passed; the final combined suite passed 161 tests and skipped one
symlink test. The lock
and dependency versions were unchanged. The pre-existing venv-local runtime
preload remains a host workaround, not a project dependency. A restricted launch
failed, while elevated local access succeeded. Test TEMP/TMP pointed to a writable
Codex workspace directory and `PYTEST_ADDOPTS=-p no:cacheprovider` disabled the
unwritable cache. These settings address this host only and are not CI requirements.

The subsequent combined run preserved the concurrently updated `scripts/check.py`
and its four tests. It succeeded without TEMP/TMP or PYTEST_ADDOPTS overrides:
the runner allocates fresh `.check-runs/run-*` temp/cache directories itself.
The earlier manual settings above describe only the initial review run.

## T05 identity baseline

No dependency was added or changed for T05. The collector requires exact agreement
between the native lock and installed package versions/set, excluding the editable
stateabi project, and hashes actual installed code bytes. The recorded lock SHA-256
remains `546BAF54328020A5F85311644808D75D275BC91F0E2DEB21867669EE49BDAC82`.
The Windows CI configuration now also invokes `scripts/check_identity.py` for real
native runtime measurement and checked capture/import. It was run locally; hosted
CI has not been executed. See FINGERPRINTS.md for scope and cost limitations.

## T09 optional real-model environment

`locks/windows-cp312-amd64-gpt2.txt` pins 35 wheels, retaining all 24 reference
versions and adding Transformers 4.57.3 plus its 10 additional dependencies.
It was resolved natively, downloaded with hash verification and installed into
a separate `.venv-t09`. The original reference environment and lock are intact.
Use `--extra real` with the lock generator to include the optional dependency.
The first resolver report had an unhashed Jinja2 mirror entry and was rejected;
resolution through PyPI plus the exact official CPU Torch wheel corrected it.
The existing local VC runtime preload/DLL workaround was copied into this
disposable environment and is measured by runtime identity. It is not a portable
installation requirement or an addition to the package lock. See REAL-MODEL.md.
