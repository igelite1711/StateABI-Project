"""Frozen T11a study: independent tiny Llama A/B, transfer and calibration.

The schedule fixes every case identity, seed, prefix length and protocol before
measurement. Only the numeric acceptance policy is calibrated, from the complete
development clean-agreement evidence, and then applied unchanged to holdout.
"""
from decimal import Decimal
import hashlib
import math
import platform

import numpy as np

from .canonical import digest
from .llama_tiny import (
    MAX_POSITIONS, TinyLlamaNumpy, TinyLlamaTorch, VOCABULARY, cache_digest,
    compare, read_manifest, transform_cache,
)
from .policy import decimal_string
from .reference import Cache

VERSION = "t11a-study.v1"
SEED_NAMESPACE = "t11a.v1"
LENGTHS = (1, 16, 63, 64, 127, 128, 255, 256)
DEV_PROTOCOLS = (
    ("continuation", 1), ("continuation", 4),
    ("continuation", 16), ("boundary", 1),
)
HOLDOUT_PROTOCOLS = (
    ("boundary", 1), ("continuation", 1), ("continuation", 2),
    ("continuation", 3), ("continuation", 4), ("continuation", 8),
    ("continuation", 12), ("continuation", 16),
)
DIAGNOSTIC_STEPS = 16
AGREEMENT_TOLERANCE = 1e-4
AGREEMENT_KL = 1e-7
AGREEMENT_POLICY = {
    "centered_max_error": decimal_string(AGREEMENT_TOLERANCE),
    "max_kl": decimal_string(AGREEMENT_KL),
    "top1_equal": True,
}


def _case(test_id, split, index, length, protocol, steps):
    seed = hashlib.sha256(
        f"{SEED_NAMESPACE}:{split}:{index}:{length}:{protocol}:{steps}".encode()
    ).hexdigest()
    return {
        "test_id": test_id,
        "split": split,
        "prefix_length": length,
        "protocol": protocol,
        "steps": steps,
        "sequence_seed": seed,
    }


def schedule():
    """Return the complete frozen allocation and its content identity."""
    cases = []
    for length in LENGTHS:
        for protocol, steps in DEV_PROTOCOLS:
            cases.append(_case(f"dev.{len(cases):03d}", "development",
                               len(cases), length, protocol, steps))
    holdout = []
    for length in LENGTHS:
        for protocol, steps in HOLDOUT_PROTOCOLS:
            holdout.append(_case(f"holdout.{len(holdout):03d}", "holdout",
                                 len(holdout), length, protocol, steps))
    diagnostic = [
        {"test_id": f"diag.{index:03d}", "prefix_length": length,
         "steps": DIAGNOSTIC_STEPS,
         "sequence_seed": hashlib.sha256(
             f"{SEED_NAMESPACE}:diagnostic:{index}:{length}".encode()).hexdigest()}
        for index, length in enumerate(LENGTHS)
    ]
    body = {
        "version": VERSION,
        "seed_namespace": SEED_NAMESPACE,
        "lengths": list(LENGTHS),
        "development_protocols": [list(item) for item in DEV_PROTOCOLS],
        "holdout_protocols": [list(item) for item in HOLDOUT_PROTOCOLS],
        "development_cases": cases,
        "holdout_cases": holdout,
        "diagnostic_cases": diagnostic,
        "diagnostic_steps": DIAGNOSTIC_STEPS,
        "corpus": "new synthetic explicit IDs; no v6 selection corpus reuse",
        "allocation": "32 development, 64 disjoint holdout, 8 separate diagnostics",
    }
    return {**body, "schedule_id": digest(body)}


def tokens(case):
    """Expand one frozen seed into prefix plus continuation IDs."""
    count = case["prefix_length"] + case["steps"]
    if not 1 <= count <= MAX_POSITIONS:
        raise ValueError("Tiny Llama schedule exceeds the position limit")
    seed = bytes.fromhex(case["sequence_seed"])
    values = []
    for index in range(count):
        raw = hashlib.sha256(seed + index.to_bytes(4, "big")).digest()
        values.append(int.from_bytes(raw[:4], "big") % VOCABULARY)
    return tuple(values)


def _limit(policy, field):
    return Decimal(policy[field])


def classify(metrics, policy):
    passed = (Decimal(decimal_string(metrics["max_centered_error"])) <= _limit(policy, "centered_max_error")
              and Decimal(decimal_string(metrics["kl"])) <= _limit(policy, "max_kl")
              and metrics["top1_equal"] is policy["top1_equal"])
    return "qualified" if passed else "rejected"


def calibrate(dev_clean_metrics):
    """Calibrate once from complete development clean agreement."""
    if not dev_clean_metrics:
        raise ValueError("Calibration requires development clean evidence")
    max_centered = max(item["max_centered_error"] for item in dev_clean_metrics)
    max_kl = max(item["kl"] for item in dev_clean_metrics)
    if not (math.isfinite(max_centered) and math.isfinite(max_kl)
            and max_centered >= 0 and max_kl >= 0):
        raise ValueError("Invalid development calibration metrics")
    centered = max(1e-6, 8 * max_centered)
    kl = max(1e-12, 100 * max_kl)
    body = {
        "version": "t11a-policy.v1",
        "centered_max_error": decimal_string(centered),
        "max_kl": decimal_string(kl),
        "top1_equal": True,
        "formula": "centered=max(1e-6,8*dev_max); kl=max(1e-12,100*dev_max)",
        "calibration_cases": len(dev_clean_metrics),
        "observed_max_centered_error": decimal_string(max_centered),
        "observed_max_kl": decimal_string(max_kl),
    }
    return {**body, "policy_id": digest(body)}


def _metrics(result):
    return {key: float(result["metrics"][key]) for key in
            ("max_raw_error", "max_centered_error", "kl")} | {
                "top1_equal": bool(result["metrics"]["top1_equal"])}


def _check(reference, candidate, policy):
    result = compare(reference, candidate, tolerance=float(policy["centered_max_error"]),
                     kl_limit=float(policy["max_kl"]))
    return {"verdict": result["verdict"], "reason": result["reason"],
            "metrics": _metrics(result)}


def _combine(results, policy):
    if not results:
        raise ValueError("Expected at least one measurement")
    metrics = {field: max(item["metrics"][field] for item in results)
               for field in ("max_raw_error", "max_centered_error", "kl")}
    metrics["top1_equal"] = all(item["metrics"]["top1_equal"] for item in results)
    verdict = ("qualified" if all(item["verdict"] == "qualified" for item in results)
               and classify(metrics, policy) == "qualified" else "rejected")
    return {"verdict": verdict, "reason": "OK" if verdict == "qualified" else "E_NUMERIC",
            "metrics": metrics}


def _reclassify(outcome, policy):
    outcome["verdict"] = classify(outcome["metrics"], policy)
    outcome["reason"] = "OK" if outcome["verdict"] == "qualified" else "E_NUMERIC"
    return outcome


def _reclassify_case(case_result, policy):
    for field in ("clean", "a_to_b", "b_to_a"):
        _reclassify(case_result[field], policy)
    for field in ("gqa", "rope", "position"):
        _reclassify(case_result["faults"][field], policy)
    return case_result


def _fault_cache(cache, transform):
    layers = []
    for key, value in cache.layers:
        key = key.detach().cpu().numpy() if hasattr(key, "detach") else np.asarray(key)
        value = value.detach().cpu().numpy() if hasattr(value, "detach") else np.asarray(value)
        layers.append((np.ascontiguousarray(transform(key)), np.ascontiguousarray(value)))
    return Cache(tuple(layers), cache.length)


def evaluate_case(torch_model, numpy_model, case, policy):
    sequence = tokens(case)
    length, steps = case["prefix_length"], case["steps"]
    prefix, continuation = sequence[:length], sequence[length:]
    torch_full, _ = torch_model.full(sequence)
    numpy_full, _ = numpy_model.full(sequence)
    _, torch_base = torch_model.full(prefix)
    _, numpy_base = numpy_model.full(prefix)
    clean = _check(torch_full, numpy_full, policy)

    before = cache_digest(torch_base)
    torch_cache, numpy_cache = torch_base, numpy_base
    a_to_b, b_to_a = [], []
    for step, token in enumerate(continuation):
        b_import, _ = numpy_model.step(token, torch_cache)
        a_import, _ = torch_model.step(token, numpy_cache)
        b_reference = numpy_full[length + step]
        a_reference = torch_full[length + step]
        a_to_b.append(_check(b_reference, b_import, policy))
        b_to_a.append(_check(a_reference, a_import, policy))
        _, torch_cache = torch_model.step(token, torch_cache)
        _, numpy_cache = numpy_model.step(token, numpy_cache)
    ownership = cache_digest(torch_base) == before

    transformed = transform_cache(torch_base, "BHTD", "BTHD")
    restored = transform_cache(transformed, "BTHD", "BHTD")
    layout_roundtrip = cache_digest(restored) == before
    try:
        numpy_model.step(continuation[0], transformed)
        wrong_axis_rejected = False
    except ValueError:
        wrong_axis_rejected = True

    token = continuation[0]
    gqa_cache = _fault_cache(torch_base, lambda key: key[:, ::-1])
    rope_cache = _fault_cache(torch_base, lambda key: np.concatenate(
        (key[..., key.shape[-1] // 2:], key[..., :key.shape[-1] // 2]), axis=-1))
    shifted_prefix = prefix[1:] + prefix[:1]
    if shifted_prefix == prefix:
        shifted_prefix = ((prefix[0] + 1) % VOCABULARY,)
    _, shifted_cache = numpy_model.full(shifted_prefix)
    reference = numpy_full[length]
    faults = {
        "gqa": _check(reference, numpy_model.step(token, gqa_cache)[0], policy),
        "rope": _check(reference, numpy_model.step(token, rope_cache)[0], policy),
        "position": _check(reference, numpy_model.step(token, shifted_cache)[0], policy),
    }

    return {
        "test_id": case["test_id"],
        "split": case["split"],
        "prefix_length": length,
        "protocol": case["protocol"],
        "steps": steps,
        "sequence_digest": digest(list(sequence)),
        "clean": clean,
        "a_to_b": _combine(a_to_b, policy),
        "b_to_a": _combine(b_to_a, policy),
        "layout_roundtrip": layout_roundtrip,
        "wrong_axis_rejected": wrong_axis_rejected,
        "caller_cache_unchanged": ownership,
        "faults": faults,
    }


def _case_ok(case_result):
    return (case_result["clean"]["verdict"] == "qualified"
            and case_result["a_to_b"]["verdict"] == "qualified"
            and case_result["b_to_a"]["verdict"] == "qualified"
            and case_result["layout_roundtrip"]
            and case_result["wrong_axis_rejected"]
            and case_result["caller_cache_unchanged"]
            and all(item["verdict"] == "rejected"
                    for item in case_result["faults"].values()))


def run_diagnostic(torch_model, numpy_model, case, policy):
    sequence = tokens(case)
    length = case["prefix_length"]
    prefix = sequence[:length]
    torch_logits, torch_cache = torch_model.full(prefix)
    numpy_logits, numpy_cache = numpy_model.full(prefix)
    torch_row, numpy_row = torch_logits[-1], numpy_logits[-1]
    steps, tokens_equal = [], True
    for _ in range(case["steps"]):
        torch_token = int(np.argmax(torch_row))
        numpy_token = int(np.argmax(numpy_row))
        tokens_equal = tokens_equal and torch_token == numpy_token
        torch_next, torch_next_cache = torch_model.step(torch_token, torch_cache)
        numpy_next, numpy_next_cache = numpy_model.step(torch_token, numpy_cache)
        a_to_b, _ = numpy_model.step(torch_token, torch_cache)
        b_to_a, _ = torch_model.step(torch_token, numpy_cache)
        steps.append({
            "clean": _check(torch_next, numpy_next, policy),
            "a_to_b": _check(numpy_next, a_to_b, policy),
            "b_to_a": _check(torch_next, b_to_a, policy),
            "token_equal": torch_token == numpy_token,
        })
        torch_row, torch_cache = torch_next, torch_next_cache
        numpy_row, numpy_cache = numpy_next, numpy_next_cache
    clean = _combine([item["clean"] for item in steps], policy)
    a_to_b = _combine([item["a_to_b"] for item in steps], policy)
    b_to_a = _combine([item["b_to_a"] for item in steps], policy)
    return {"test_id": case["test_id"], "prefix_length": length, "steps": len(steps),
            "tokens_equal": tokens_equal, "clean": clean,
            "a_to_b": a_to_b, "b_to_a": b_to_a}


def _summary(results):
    return {
        "cases": len(results),
        "passed": sum(1 for item in results if _case_ok(item)),
        "failed": sum(1 for item in results if not _case_ok(item)),
        "max_centered_error": decimal_string(max(
            max(item["clean"]["metrics"]["max_centered_error"],
                item["a_to_b"]["metrics"]["max_centered_error"],
                item["b_to_a"]["metrics"]["max_centered_error"])
            for item in results)),
        "max_kl": decimal_string(max(
            max(item["clean"]["metrics"]["kl"], item["a_to_b"]["metrics"]["kl"],
                item["b_to_a"]["metrics"]["kl"]) for item in results)),
    }


def run():
    """Execute the frozen schedule; no network or pretrained checkpoint is used."""
    import torch
    import transformers

    manifest, _ = read_manifest()
    torch_model, numpy_model = TinyLlamaTorch(), TinyLlamaNumpy()
    if torch_model.configuration() != numpy_model.configuration():
        raise ValueError("Tiny Llama A/B configuration differs")
    frozen = schedule()
    development = [
        evaluate_case(torch_model, numpy_model, case, AGREEMENT_POLICY)
        for case in frozen["development_cases"]
    ]
    agreement_ok = all(item["clean"]["verdict"] == "qualified" for item in development)
    policy = calibrate([item["clean"]["metrics"] for item in development]) if agreement_ok else None
    if policy is not None:
        for item in development:
            _reclassify_case(item, policy)
    holdout = [
        evaluate_case(torch_model, numpy_model, case, policy or AGREEMENT_POLICY)
        for case in frozen["holdout_cases"]
    ]
    if policy is not None:
        for item in holdout:
            _reclassify_case(item, policy)
    diagnostics = [
        run_diagnostic(torch_model, numpy_model, case, policy or AGREEMENT_POLICY)
        for case in frozen["diagnostic_cases"]
    ]
    if policy is not None:
        for item in diagnostics:
            _reclassify(item["clean"], policy)
            _reclassify(item["a_to_b"], policy)
            _reclassify(item["b_to_a"], policy)
    diagnostic_ok = all(item["tokens_equal"]
                        and item["clean"]["verdict"] == "qualified"
                        and item["a_to_b"]["verdict"] == "qualified"
                        and item["b_to_a"]["verdict"] == "qualified"
                        for item in diagnostics)
    verdict = ("qualified" if agreement_ok and policy is not None
               and all(_case_ok(item) for item in development)
               and all(_case_ok(item) for item in holdout)
               and diagnostic_ok else "rejected")
    return {
        "version": VERSION,
        "verdict": verdict,
        "scope": "independent tiny CPU Llama only; no pretrained Llama, half precision or engine claim",
        "manifest_weights_digest": "sha256:" + manifest["weights"]["sha256"],
        "profile_id": manifest["profile_id"],
        "schedule": frozen,
        "policy": policy,
        "development": {"summary": _summary(development), "cases": development},
        "holdout": {"summary": _summary(holdout), "cases": holdout},
        "diagnostic": {"summary": {
            "cases": len(diagnostics),
            "passed": sum(1 for item in diagnostics if item["tokens_equal"]
                          and item["clean"]["verdict"] == "qualified"
                          and item["a_to_b"]["verdict"] == "qualified"
                          and item["b_to_a"]["verdict"] == "qualified"),
            "steps_per_case": DIAGNOSTIC_STEPS}, "cases": diagnostics},
        "environment": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "execution_counts": {
            "torch_full": torch_model.execution_counts()[0],
            "torch_step": torch_model.execution_counts()[1],
            "numpy_full": numpy_model.execution_counts()[0],
            "numpy_step": numpy_model.execution_counts()[1],
        },
        "limitations": [
            "The HF/PyTorch path and NumPy path share weight bytes, CPU libraries and this host.",
            "Synthetic explicit token IDs avoid tokenizer and pretrained-model claims.",
            "A qualified result is narrow independent-implementation evidence, not native T11.",
        ],
    }
