# Contributing

StateABI is an experimental research project. This guide describes the intended
collaboration workflow; it does not grant permission to redistribute the
project or submit a contribution. No project license has been selected, and
name/IP clearance is incomplete. Until the owner publishes contribution terms,
coordinate privately with the owner before preparing or sharing a change.

## Before proposing a change

- Read [README.md](README.md), [AGENTS.md](AGENTS.md),
  [the implementation status](docs/IMPLEMENTATION-STATUS.md), and the relevant
  specification, decision, audit and result records.
- Keep proposals narrow and grounded in implemented behavior. Specifications
  describe proposed requirements; source, tests and dated results describe
  current capability.
- Discuss changes to artifact formats, schemas, trust boundaries, dependency
  locks, numerical thresholds, research gates or measured claims with the owner
  before implementation.
- Do not publish, push, upload, contact research participants, or disclose
  project/IP details without explicit owner approval.

## Local development

Use the validated platform-specific [quick start](docs/QUICKSTART.md) and
[DEPENDENCIES.md](docs/DEPENDENCIES.md). The accepted reference environments are
Windows CPython 3.12.10 AMD64 and Ubuntu x86_64 CPython 3.12.16. macOS and other
Python/platform combinations are not validated by these locks.

From an activated project environment, run:

```bash
python scripts/checksums.py
python scripts/check.py
```

The first command verifies the tracked source inventory. The second runs the
test suite and demo in fresh project-local scratch space. For documentation-only
changes, runtime tests are not required, but update and verify the checksum
inventory after reviewing the edits:

```bash
python scripts/checksums.py --write
python scripts/checksums.py
```

Never regenerate the inventory merely to hide unexplained differences. Review
each changed path first. Both CI targets now create isolated environments. The latest inspected hosted run
failed; fixes in this update require a fresh hosted run before CI is described as passing.

## Change expectations

- Preserve fail-closed behavior, existing assertions, thresholds, dependency
  locks, and historical result records unless the owner explicitly approves a
  scoped change.
- Add focused tests for changed behavior and document user-visible behavior,
  limitations and actual validation commands.
- Report exact commands and outcomes. Separate observed results from plans,
  hypotheses and unsupported cases; do not claim production qualification,
  cross-engine support, or performance targets that the evidence does not meet.
- Keep raw model state, KV caches, customer data, secrets and local run
  artifacts out of commits, issues and pull requests. Share only reviewed,
  non-sensitive summaries.
- Update directly affected documentation and the source checksum inventory.

## External evidence partners

External hardware, engine, incident and interview contributions are
**owner-invited only**. Read [docs/EXTERNAL-VALIDATION.md](docs/EXTERNAL-VALIDATION.md)
before preparing anything, and do not open a public issue or pull request until
the owner explicitly opens that path. Do not send raw model state, KV caches,
prompts, logs, credentials or customer data. Use a redacted evidence bundle and
validate its structure locally:

```bash
python scripts/check_external_bundle.py --bundle path/to/bundle.json
```

The validator does not authenticate a contributor, reproduce a run or qualify
state. No code will be merged and no result will be published before the owner
publishes contribution terms and completes the relevant review.

## Pull requests

Once external contributions are explicitly opened, keep each pull request
focused and include:

1. The problem and intended behavior.
2. The files or interfaces affected and any compatibility impact.
3. Tests and checks run, with exact results.
4. Documentation and checksum-inventory updates.
5. Any remaining limitations, unvalidated environments or follow-up work.

## Documentation quality

Use the Node version in `.node-version` for development-only documentation tools:

```text
npm ci --ignore-scripts --no-audit --no-fund
npm run check:docs
```

This checks the maintained entry-point documentation, local links and workflow
metadata. Node is not required for StateABI runtime use. The exact scope and
historical-record exceptions are in [repository standards](docs/REPOSITORY-STANDARDS.md).
The editor settings preserve meaningful Markdown spaces and existing evidence bytes.

Review dependency-bot changes before refreshing `SHA256SUMS.txt`; bot-created
PRs may initially fail that gate. Do not auto-merge lock or action updates.
Python locks require native validation and are not automatically updated by this bot.
