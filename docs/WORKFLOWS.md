# Local refinement workflows

The owner authorized implementing the complete refinement plan on 2026-12-07.
These tools connect frozen inputs, GPT-2 calibration, directional transition
experiments, diagnostics/reproduction, measured test selection, a disk-cache
worker and authenticated evidence lifecycle records. They do not introduce a
production admission gate or evidence inheritance. Existing T05–T09 gates remain.

The added modules change the measured adapter/harness source identity. Recapture
state for fresh qualification after this update; preserve historical artifacts and
reports with their original identities. Never relabel old evidence to match new code.

Run from the project directory. Reference commands use
`.venv-lock-check-t04\Scripts\python.exe`; real-model commands use
`.venv-t09\Scripts\python.exe`. No new packages are required. The existing
GPT-2 directory is `.models/gpt2-607a30d783dfa663caf39e06633721c8d4cfcd7e`.
Use a new output directory for every run. `python -m stateabi.workflows --help`
lists commands; substitute the correct environment's interpreter for `python`.

## Frozen inputs and offline reconstruction

```powershell
python -m stateabi.workflows freeze --project . --out .check-runs/frozen-gpt2 --lock locks/windows-cp312-amd64-gpt2.txt --wheelhouse .dependency-work/wheels-t09 --model-dir .models/gpt2-607a30d783dfa663caf39e06633721c8d4cfcd7e
python -m stateabi.workflows check-capsule --capsule .check-runs/frozen-gpt2
python -m stateabi.workflows restore-env --capsule .check-runs/frozen-gpt2 --out .check-runs/restored-gpt2-env
```

Keep the printed `capsule_id` independently. `check-capsule --expected-id <id>`
detects a replacement/resealed capsule. Copies include source, tests, scripts,
configuration, lock, all matching locked wheels, optional verified model bytes,
and measured local Windows runtime DLL/startup files. Inputs are copied, never
hard-linked. Inventory and byte hashes are checked after copying; additional,
missing, redirected and changed files are refused. A partial directory has no
valid completion manifest. Frozen records are create-once by convention and
verification, not protected against a privileged writer by the OS.

Environment reconstruction uses the existing, measured base Python and local
wheels with `pip --no-index`. It does not install an editable package into the
capsule. Frozen code is selected by `PYTHONPATH`:

```powershell
python -m stateabi.workflows run-frozen --capsule .check-runs/frozen-gpt2 --expected-id <saved-capsule-id> --python .check-runs/restored-gpt2-env/Scripts/python.exe --module stateabi -- demo
```

Use the original environment to launch this wrapper. The wrapper compares the
target Python version, launcher bytes and base interpreter bytes, validates
inputs before/after execution, and permits only StateABI entry points. Model
and dependency paths passed to a real experiment must point **inside the
capsule**, and outputs must be outside it. Ordinary native fingerprinting still
checks actual loaded dependencies. OS, CPU, drivers and installed base Python
remain external; this is not a container, OS snapshot or enforced network block.
Offline flags disable Hub operations; no stored command is executed from data.

## GPT-2 policy calibration and transitions

```powershell
python -m stateabi.workflows calibrate-gpt2 --model-dir .models/gpt2-607a30d783dfa663caf39e06633721c8d4cfcd7e --lock locks/windows-cp312-amd64-gpt2.txt --out .check-runs/calibration-gpt2
```

The immutable design fixes six development and eight holdout token histories
with distinct prefix clusters, lengths 1–256, repeated/random tokens and both
continuation/boundary protocols. Weights are the pinned pretrained checkpoint;
inputs are synthetic, not a representative natural-language workload. Three
clean repeats must agree exactly. The predeclared formula is eight times the
largest development error, rounded up to a power of ten, with floors 1e-5
(centered) and 1e-10 (KL), and ceilings 0.01 / 1e-6. Excess variability fails the
study; holdout observations never widen a threshold.

`frozen-policy` is committed before holdout execution. The six holdout variants
are valid, inverse-layout roundtrip, value shift, swapped K/V, swapped heads,
and a tiny shift for characterization. Reports distinguish false approvals,
false rejects, inconclusive outcomes and correlated prefix clusters. These batch
research observations measure identities before/after the study. A separate
ordinary T07 `run_suite` is required for fresh per-case qualification.

`transition --cases cases.json --artifacts paths.json --policy policy.json
--contract contract.json --model-dir ... --lock ... --threads 2 --out ...`
requires the complete exact mandatory workload. Cases are a JSON list; artifacts
map test IDs to absolute local paths. A `gpt2-transition.v1` contract binds exact
measured source/destination IDs, policy ID and named `allowed_changes`. The
reference model continues using `reference-transition.v1`. Only explicitly
reviewable runtime/build/adapter/lock/CPU/execution differences may be named.
Model semantics, token history, positions, mask, layout and precision remain
hard requirements. The ordinary identity gate continues to reject changed pairs.
An experimental transition pass is not an inherited or production qualification.

`scripts/check_workflows.py` writes a concrete threads 1→2 contract before
executing the complete GPT-2 suite. This tests an execution-setting transition;
it does not test a library-version upgrade, CUDA or another engine.

## Explanations, replay and reduction

`python -m stateabi.workflows explain --report <immutable-report-directory>`
first validates the report, then prints scope, per-case verdicts, measured
counters/metrics and next checks. It does not infer root causes or disclose tokens.

For a GPT-2 synthetic fault recipe, use `configs/gpt2-reproducer-v1.json`:

```powershell
python -m stateabi.workflows reproduce-gpt2 --model-dir .models/gpt2-607a30d783dfa663caf39e06633721c8d4cfcd7e --lock locks/windows-cp312-amd64-gpt2.txt --recipe configs/gpt2-reproducer-v1.json --synthetic --max-evaluations 4 --out .check-runs/gpt2-reproduction
python -m stateabi.workflows replay-gpt2 --model-dir .models/gpt2-607a30d783dfa663caf39e06633721c8d4cfcd7e --lock locks/windows-cp312-amd64-gpt2.txt --bundle .check-runs/gpt2-reproduction
```

Every attempt performs fresh prefill, reinjects the named fault and measures
identity before/after. Reduction preserves the rejected verdict/reason, limits,
protocol and nonempty sequences. It is bounded greedy deletion, not a global
minimum or proof of the cause. Replay requires the original source, lock,
fingerprint and outcome. Successful reproduction of a rejection is a successful
diagnostic operation, never permission to reuse state. Bundles contain local
synthetic token IDs; keep them private. Reference recipes remain supported by
`python -m stateabi.reproduce`.

## Measured full versus selected retesting

```powershell
.\.venv-lock-check-t04\Scripts\python.exe -m stateabi.workflows selection-campaign --lock locks/windows-cp312-amd64.txt --out .check-runs/selection-campaign --repeats 5
```

The design and dependency maps are frozen before execution. Each of three
concrete scenarios has one warmup and five measured repeats; arm order alternates.
Both arms reconstruct state, execute real numerical comparisons and measure
native identity before/after. Per-arm model/state setup, fingerprinting and selection time are
included in standalone elapsed times. The full suite supplies a fresh oracle;
results report missed rejections/inconclusives and disagreements, including
negative savings. A deliberately incorrect catalog must expose an omitted fault.

This is a six-case reference CPU campaign, not a representative customer workload
or a trained/tested selection algorithm. Shared runtime changes select all cases.
Its case-local fault changes an in-memory cache; it does not measure disk IO.
It measures wall-time distributions, not per-arm native peak-memory distributions
or an independent-trial risk bound. Existing T08 benchmarks cover their separately
documented memory scope. No result enables selective production admission.

## Local serving integration and external engine boundary

The `cache-capture` and `cache-resume` commands form a local disk-cache worker,
with no listening network service. Requests are bounded local JSON files:

```json
{"prefix":[1,3,5],"continuation":[2,4],"namespace":"private-experiment","key":"sha256:<capture-key>"}
```

Capture reads prefix/namespace and prints the key. Resume additionally requires
the continuation/key. Both accept `--request`, `--cache`, `--lock`, optional
`--model-dir` and `--threads`; resume requires a new `--out`. A key binds measured
producer identity, prefix and namespace. Every resume performs strict identity
preflight, verifies payload bytes and proves unchanged cache prefix plus one
cache-position growth per token. Misses/mismatches fail; there is no recompute
fallback. Full-vocabulary logits remain in local safetensors, with a digest-bound
observation record. Namespace checks prevent accidental lookup across tenants;
they do not provide OS isolation or secrecy against a user who can read the files.

Native acceptance launches a new worker process, compares its full logits to
three independent clean computations, and checks zero worker prefill calls.
That is the supported serving integration on this Windows CPU machine.

`external_serving.inspect_exchange` provides a strict **intake contract**, not a
vLLM/LMCache adapter. It requires exact case/policy/engine/adapter bindings,
distinct process labels, complete cache-use observations, and all clean/restored
FP32 vocabulary logits. Top-k output, text equality or a cache-hit counter alone
is insufficient. Supplied external counters are unauthenticated claims, so intake
cannot issue qualification even when numerical comparisons agree.

No Linux inference host was supplied; WSL is not installed and Docker/NVIDIA
tools are absent here. The owner delegated the implementation choice. We kept
local CPU execution and prepared the external contract instead of installing an
OS stack or claiming an unexecuted engine trial. A real external adapter still
needs a pinned target environment, an audited KV import hook, token-position-mask
mapping, instrumentation that proves no prefix recomputation, full-vocabulary
outputs, and native acceptance. LMCache's cross-engine example is useful context,
but its cold/warm text and cache-read checks are not StateABI numerical proof:
https://github.com/LMCache/LMCache/tree/dev/examples/kv_cache_reuse/share_across_engines
The 2026-12-08 documentation review found that this upstream example reuses only
part of the prompt cache. That partial-reuse path does not meet the full-prefix
counters required above. The gap and evidence checklist are recorded in
`T11-EXTERNAL-ENGINE-GAP.md`; the intake contract is unchanged.

## Authenticated lifecycle records

`new-key --out <key-file>` creates a 256-bit local HMAC operator key. The initial
registry head is `sha256:` followed by 64 zeroes. `register --registry ... --key
... --head <trusted-head> --report ... --expires 2027-01-01T00:00:00Z` validates an
immutable T07 report and appends a registration. Every write requires the exact
previous trusted head and returns a new one. Store that checkpoint independently
to detect rollback, including deletion of the final event.

`applicability` additionally takes `--scope scope.json`, the exact full scope
object. It returns applicable, unregistered, scope-mismatch, not-qualified,
expired, withdrawn, superseded or verifier-withdrawn. `withdraw`, `supersede` and
`withdraw-verifier` accept a bounded `--payload` JSON file. Payloads are:

```json
{"report_id":"sha256:<id>","reason":"reproducible bug"}
{"report_id":"sha256:<old>","replacement_report_id":"sha256:<new>","reason":"new policy"}
{"harness_digest":"sha256:<digest>","reason":"verifier bug"}
```

Supersedence requires a distinct registered qualified replacement with matching
direction, workload and transform. The caller must separately check replacement
applicability; supersedence does not automatically accept its expiry/verifier.
Verifier withdrawal invalidates applicability for every registered report using
that harness. Reports themselves are never rewritten. HMAC authenticates an
operator-key holder, not model provenance, correctness or an external organization.
Keep the key separate from shared reports; Windows `chmod` does not establish a
private ACL, so key storage protection remains an operator responsibility. There
is no public-key signature, managed key rotation or external trust service yet.

Reasons must contain 1–4096 characters; expiry must be an empty string or the
documented UTC timestamp. A registry accepts at most 10,000 events. Writers refuse
invalid fields, capacity overflow and records exceeding the reader's 1 MiB bound
before appending, so these errors preserve the existing readable head.

## Operator trial and remaining work

The external trial must be performed by an inference engineer on their own pinned
host. No outreach, upload or publication has occurred. Record engine versions,
model revision, adapter digest, token mapping, cold/restored traces, complete logits,
identity failures and deliberate coherent corruption. Ask the operator to attempt
capture, failed upgrade diagnosis, policy review, replay and withdrawal using only
this document. Record completion time, confusing steps and missed failures before
changing the workflow. A second independent engine, natural workloads, native
Linux locks, concurrent serving, eviction/cancellation, memory distributions,
public-key trust and production qualification remain open research/engineering work.
The three-interview plan and the expanded independent-operator protocol are in
`T12-VALIDATION-PLAN.md`; neither has been run. Owner-invited external hardware,
engine, incident and interview contributions are routed through
`EXTERNAL-VALIDATION.md`; a redacted bundle can be checked locally with
`scripts/check_external_bundle.py`, but that does not authenticate or qualify it.

Actual validation results and limitations are recorded in
`results/2026-12-07-workflows-windows.txt` and `IMPLEMENTATION-STATUS.md`.

## Recorded selection measurements

| Scenario | Full median ms | Selected median ms | Paired delta median ms | Missed nonpasses |
|---|---:|---:|---:|---|
| local-fault | 10477.047 | 10509.685 | -22.896 | none |
| shared-runtime | 10250.835 | 10469.275 | -183.736 | none |
| wrong-catalog-control | 10623.999 | 10758.774 | 55.541 | case.3 |

Positive delta means less measured selected time. This small correlated study does not establish a general savings claim. The incorrect-catalog row is an intentional negative control.
