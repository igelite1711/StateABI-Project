# Quick start

Open the project directory containing `pyproject.toml`. Use the exact accepted
interpreter for your platform. Run each command separately and stop on an error.
Initial installation downloads CPU dependencies; the demo needs no external model,
API key or GPU. Existing accepted environments can skip environment creation.

## Windows

Use **CPython 3.12.10 AMD64**. Confirm `py -3.12 --version` reports 3.12.10.
In PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu -r locks/windows-cp312-amd64.txt
.\.venv\Scripts\python.exe -m pip install --no-index --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m stateabi demo
.\.venv\Scripts\python.exe scripts/check.py
```

These commands invoke the environment directly and do not require changing
PowerShell execution policy. Consult [dependencies](DEPENDENCIES.md) for the
recorded VC++ runtime setup and offline wheelhouse procedure.

## Ubuntu

Use **CPython 3.12.16 x86_64**, matching the accepted Ubuntu target. Confirm
`python3.12 --version` reports 3.12.16. The recorded native host used Ubuntu 26.04;
another host still needs its own execution evidence.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu -r locks/linux-cp312-x86_64.txt
.venv/bin/python -m pip install --no-index --no-deps --no-build-isolation -e .
.venv/bin/python -m pip check
.venv/bin/python -m stateabi demo
.venv/bin/python scripts/check.py
```

Do not substitute a different Python version into a native lock. macOS and other
targets are exploratory; resolve and validate a separate environment first.

## Expected result

The demo reports `expected_outcomes_met: true`: the matching synthetic cache
qualifies, and wrong prefix, stale digest and coherently modified cache cases
are rejected. `scripts/check.py` runs the regression suite and demo in fresh
project-local scratch directories. Optional-model and platform-specific skips
must be reported separately from passes.

Inspect available commands with `python -m stateabi --help` from an activated
environment. `python -m stateabi schema --out .tmp/schemas` exports metadata
schemas. These are experimental checks, not production approval.

## Next steps

- [Pinned GPT-2 setup](REAL-MODEL.md) uses a separate optional-model lock.
- [Independent tiny-Llama experiment](T11A-LLAMA.md) has its own pinned profile.
- [Policies and reports](POLICIES-AND-REPORTS.md) explain qualification inputs.
- [Contributing](../CONTRIBUTING.md) explains documentation and code checks.

Keep downloaded models, generated caches and raw reports local. Never reuse an
old report to approve a changed environment without fresh applicable evidence.
