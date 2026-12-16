# Repository standards and remaining setup

This repository follows selected GitHub community-health and workflow-security
practices. There is no universal certification called a "gold-standard repository";
files and badges do not establish software correctness or production readiness.

## Implemented locally

| Area | Implementation |
| --- | --- |
| First impression | Concise README with setup, evidence, limits and documentation links |
| Navigation | Documentation index, quick start, architecture guide and roadmap |
| Collaboration | Contribution/security guidance, conduct policy, support routes, issue forms and PR template |
| Review routing | CODEOWNERS points to the existing repository owner |
| Consistent editing | EditorConfig with explicit historical-evidence exclusions |
| Documentation checks | Exact npm lock, Markdown lint, local file/heading links and YAML checks |
| CI isolation | Fresh Python environments on both CPU jobs; unchanged native locks |
| Workflow security | Read-only contents permission, full action commit pins, timeouts and no persisted checkout credentials |
| Maintenance | Monthly action/tooling update proposals; review and checksum refresh remain manual |
| Evidence integrity | Source inventory covers new root files; existing result bytes are preserved |

## Local checks

With the Node version in `.node-version` and the accepted Python environment:

```text
npm ci --ignore-scripts --no-audit --no-fund
npm run check:docs
python scripts/checksums.py
python scripts/check.py
```

Node tools are development-only. They do not change the Python runtime locks.
The lockfile fixes transitive package versions and integrity hashes; `npm ci`
refuses a mismatched package manifest. Lifecycle scripts are disabled.

The Markdown scope is explicit in `.markdownlint-cli2.jsonc`: root guidance,
GitHub Markdown templates and the maintained index/setup/architecture/standards
guides. Historical research narratives and dated evidence are not bulk reformatted.
New or substantially rewritten guides should be added to this scope. Long-line
checks are disabled because commands, hashes and tables legitimately exceed
80 characters; other default Markdown rules stay enabled, including the three
rules that previously produced the reported editor warnings.

The link check parses Markdown links and checks local files, case-sensitive path
spelling and heading fragments. It does not fetch external URLs or emulate every
GitHub rendering extension. YAML checks catch malformed files, unpinned actions,
missing timeouts and persisted checkout tokens; they are not a hosted CI run or
a complete GitHub schema validator. Their regression tests run with `npm run test:docs`.

`.gitattributes` continues to preserve exact source bytes. EditorConfig is for
future edits, not a command to normalize historical evidence. Inspect every
change before running `python scripts/checksums.py --write`, then verify again.
Dependency-bot PRs require that review too; do not automatically accept new hashes.

## Hosted CI findings — 2026-12-09

The latest inspected [hosted run](https://github.com/igelite1711/StateABI-Project/actions/runs/48280492230)
failed on both targets. Windows reported an installed dependency set different
from its lock while using the hosted global Python environment. CI now creates
`.venv-ci` and invokes its Python explicitly, preserving the strict identity gate.

Ubuntu exposed a coherent record-edit failure in the tiny-Llama reader. V1
checked canonical formatting but did not retain a content seal. The Windows
test's text-mode write changed line endings, masking that defect there. New
records use v2 with a verified content digest; the regression edits canonical
UTF-8 bytes on both platforms. Legacy v1 readback requires a separately retained
expected file ID. A digest is not a signature or hostile-host authentication.

The updated workflows and action pins require a new hosted run. Local validation
is recorded in [the repository update record](results/2026-12-09-repository-quality.txt).
Do not label the hosted jobs green until that run actually passes.

## Owner settings still needed

These are hosting settings or owner decisions; adding files cannot enable them.
This session's GitHub connection has read access, not administrative access.

1. Review and publish the local changes, then confirm both CPU jobs and the new
   documentation job pass on the exact commit.
2. Configure a default-branch ruleset: block force pushes/deletion, require the
   passing checks, resolve conversations, and require review when a separate
   qualified reviewer is available. Do not create an impossible solo-maintainer
   approval rule; CODEOWNERS alone does not enforce approvals.
3. Enable private vulnerability reporting and appropriate secret/dependency alerts
   where available. Review fork-PR permissions and avoid exposing secrets to PR code.
4. Fill in the currently empty repository description and topics. Suggested
   description: "Experimental Python toolkit for evidence-based validation of
   saved AI inference state." Suggested topics: `kv-cache`, `inference`,
   `reproducibility`, `testing`, `pytorch`, `research`.
5. Decide licensing and contribution terms after the relevant owner review.
   No LICENSE file or license badge is added merely to fill a checklist.

The repository is already public, but this work does not publish files, change
visibility, grant access, invite contributors or create a release. The current
owner-invited external participation policy stays in effect.

## Sources consulted

- [GitHub community profiles](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/about-community-profiles-for-public-repositories)
  informed the placement of contributor, security and issue-template files.
- [GitHub Actions secure use](https://docs.github.com/en/actions/reference/security/secure-use)
  informed least-privilege tokens and immutable action pins.
- [EditorConfig](https://editorconfig.org/)
  informed shared editor settings and scoped exceptions.

These sources describe practices, not a certification for StateABI. Action
commit pins were resolved from the upstream repositories on 2026-12-09.
