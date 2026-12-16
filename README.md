# StateABI

**Check saved AI calculations before reusing them.**

[![Locked CPU CI][ci-badge]][ci]
![Status: experimental][status-badge]
![Runtime: CPU][runtime-badge]

[ci]: https://github.com/igelite1711/StateABI-Project/actions/workflows/ci.yml
[ci-badge]: https://github.com/igelite1711/StateABI-Project/actions/workflows/ci.yml/badge.svg
[status-badge]: https://img.shields.io/badge/status-experimental-orange
[runtime-badge]: https://img.shields.io/badge/runtime-CPU-lightgrey

StateABI is a Python research toolkit for evaluating whether saved transformer
state remains suitable for reuse after a change. It records who produced the
state, checks its integrity, compares restored calculations with fresh ones,
and saves the rules and evidence behind the result.

[Quick start](docs/QUICKSTART.md) · [Documentation](docs/README.md) ·
[Evidence and limits](docs/IMPLEMENTATION-STATUS.md) · [Roadmap](ROADMAP.md)

> **Research prototype.** A passing result applies to the measured experiment.
> It is not production approval or a guarantee that different AI engines can
> exchange saved state. Full retesting remains the default.

## What it does

- **Identify:** measure model, configuration, software and execution settings.
- **Inspect:** validate bounded local artifacts and detect changed cache bytes.
- **Compare:** check clean and restored continuation under an explicit policy.
- **Record:** retain scope-bound evidence and refuse incomplete reports.
- **Investigate:** exercise faults and compare selected checks with full retesting.

```mermaid
flowchart LR
    A[Saved state and producer identity] --> B[Integrity and compatibility checks]
    B --> C[Fresh versus restored calculations]
    C --> D[Policy and evidence report]
```

See [the architecture](docs/ARCHITECTURE.md) for the implementation boundaries.

## Start locally

Use the [platform-specific setup](docs/QUICKSTART.md) first. With the accepted
environment activated, run:

```text
python -m stateabi demo
python scripts/check.py
```

The demo accepts its matching synthetic cache and rejects three deliberately
incorrect ones. It needs no model download, GPU or API key. Initial dependency
installation needs network access; normal local experiments can run offline.

| Target | Recorded environment | Setup |
| --- | --- | --- |
| Windows AMD64 | CPython 3.12.10, reference CPU lock | [Windows](docs/QUICKSTART.md#windows) |
| Ubuntu x86_64 | CPython 3.12.16, separate native CPU lock | [Ubuntu](docs/QUICKSTART.md#ubuntu) |
| Other platforms | Unvalidated by these locks | [Dependency policy](docs/DEPENDENCIES.md) |

The package declares Python 3.11–3.13 compatibility; that declaration is broader
than the environments validated by the native locks.

## Evidence at a glance

These are dated local observations, not claims that hosted CI or every platform passes.

| Experiment | Recorded result | Evidence |
| --- | --- | --- |
| Windows reference suite | 850 passed, 33 skipped, 42 subtests | [2026-12-09 record](docs/results/2026-12-09-repository-quality.txt) |
| Ubuntu reference / GPT-2 | 690 passed / 15 separate GPT-2 tests passed | [Ubuntu record](docs/results/2026-12-08-ubuntu-lock-and-native.txt) |
| Independent tiny-Llama CPU pair | 32 development + 64 holdout cases and 8 diagnostics passed | [T11a](docs/T11A-LLAMA.md) |
| Windows selective retesting v8 | 27.154% allocated software saving; below 30%; 25/25 rejections caught | [V8 record](docs/results/2026-12-09-t10-v8-native.txt) |

The latest inspected hosted CI run failed on both targets. This update fixes
the identified environment isolation and record-integrity problems locally;
a new hosted run is still required. See [repository status](docs/REPOSITORY-STANDARDS.md).

Windows and Ubuntu results are separate host measurements, not an operating-system
speed comparison. Operator review time remains unmeasured. The independent
tiny-Llama experiment does not complete native serving-engine validation.

## Explore the project

| Location | Purpose |
| --- | --- |
| `src/stateabi/` | Models, identity, artifact IO, numerical checks and evidence |
| `tests/` | Regression, fault, contract and platform tests |
| `scripts/` | Local validation and reproducible experiment commands |
| `configs/` | Versioned policies, pinned profiles and synthetic fixtures |
| `locks/` | Separate platform and optional-model dependency locks |
| `docs/` | Guides, specifications, decisions and dated result summaries |
| `.github/` | CI, issue forms and review guidance |

Raw model files, cache artifacts and experiment output stay in ignored local
directories. The [documentation index](docs/README.md) is the starting point
for detailed setup, previous milestones and evidence.

## Contribute and get help

Read [CONTRIBUTING.md](CONTRIBUTING.md), [the conduct policy](CODE_OF_CONDUCT.md)
and [support guidance](SUPPORT.md). External participation remains owner-invited
until contribution terms are published. Issue templates do not change that policy.
Report sensitive findings through [SECURITY.md](SECURITY.md), not a public issue.

## License and project status

No project license has been selected. Public visibility does not constitute a
license grant; name/IP review and contribution terms remain open. This repository
does not claim an open-source license, production certification or proven customer
demand. See [the roadmap](ROADMAP.md) and [change history](CHANGELOG.md).
