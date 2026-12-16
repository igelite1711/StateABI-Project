# Roadmap

Priorities are evidence gates, not release dates. StateABI remains an experimental
prototype; completed local milestones do not imply production readiness.

| Priority | Work | Completion evidence |
| --- | --- | --- |
| Now | Revalidate hosted CI after isolated-environment and record-integrity fixes | Successful Windows and Ubuntu jobs on the exact reviewed commit |
| Next | Exercise parser and resource limits against malformed inputs | Explicit adversarial cases, bounded allocation and retained failures |
| Next | Expand independent model/runtime coverage | New predeclared profiles, calibrated limits and fresh holdouts |
| Research | Understand real dependency changes and operator effort | Reviewed coverage rules and measured human review time |
| Blocked | Native serving-engine integration | Implemented import hook, appropriate GPU host and independent controls |
| Before release | Contribution terms, license and name/IP review | Owner decisions recorded after the relevant review |
| Before adoption claims | Customer interviews and independent operator trial | Consented evidence; current interview count remains 0/3 |

## Retained decisions

- T10 selection is implemented and evaluated. V8 saved 27.154% on its Windows
  cost basis, below 30%; full retesting remains the default. A new experiment
  needs a new design and holdout, not repeated attempts to obtain a preferred result.
- The independent tiny-Llama CPU experiment is complete for its narrow local
  scope. It does not complete native T11 or validate pretrained Llama/GPU use.
- External validation materials are prepared; participation remains owner-invited.

See [implementation status](docs/IMPLEMENTATION-STATUS.md),
[the audit](docs/AUDIT.md), [T11](docs/T11-CROSS-ENGINE.md),
[T12](docs/T12-REVIEW.md) and [repository settings](docs/REPOSITORY-STANDARDS.md).
