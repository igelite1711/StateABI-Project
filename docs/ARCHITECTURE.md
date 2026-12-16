# Architecture

StateABI separates saved-state integrity, measured identity, numerical comparison
and policy aggregation. Matching identity alone is not numerical qualification.

## Main verification path

```mermaid
flowchart TD
    A[CLI or Python API] --> B[Artifact and producer checks]
    B --> C[Clean controls and imported continuation]
    C --> D[Metrics and explicit policy]
    D --> E[Evidence aggregation]
    E --> F[Immutable report and semantic readback]
```

| Responsibility | Implementation | Guide |
| --- | --- | --- |
| Commands and entry points | `cli.py`, `__main__.py`, `workflows.py` | [Quick start](QUICKSTART.md) |
| Model and state contracts | `reference.py`, `contracts.py`, `gpt2.py` | [Real model](REAL-MODEL.md) |
| Measured producer identity | `fingerprint.py` | [Fingerprints](FINGERPRINTS.md) |
| Bounded state storage | `artifacts.py` | [Harness](HARNESS.md) |
| Numerical checks | `assurance.py`, `harness.py` | [Harness](HARNESS.md) |
| Policy, evidence and reports | `policy.py`, `evidence.py`, `qualification.py`, `reports.py` | [Reports](POLICIES-AND-REPORTS.md) |
| Conservative test selection | `selection*.py` | [Selection](SELECTION.md) |
| Independent CPU experiments | `scalar_reference.py`, `llama_tiny.py`, `llama_study.py` | [T11a](T11A-LLAMA.md) |
| Reproducible local workflows | `frozen.py`, `reproduce.py`, `lifecycle.py` | [Workflows](WORKFLOWS.md) |

Module names above are relative to `src/stateabi/`. Scripts in `scripts/` compose
these components for local validation and experiments; tests live in `tests/`.

## Evidence boundaries

Qualification binds producer/consumer identity, policy, workload, harness and
required observations. Unknown dependencies force full retesting. Inherited
observations retain their original provenance. Historical evidence is never
silently relabeled as fresh or treated as transitive compatibility.

The tiny-Llama study is separate from the main T07 report store. Its new v2
record envelope includes a content digest; legacy v1 records require a separately
retained expected file ID when read. Neither format authenticates a hostile host.

Native serving engines, GPU state transfer and production admission are outside
the current implemented path. The [specification](SA-004-engineering-spec-v0.2.md)
describes target requirements; [status](IMPLEMENTATION-STATUS.md) distinguishes
implemented components from planned ones.
