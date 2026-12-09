"""Frozen T11a schedule and calibration rules, independent of execution."""
from decimal import Decimal

import pytest

from stateabi.canonical import digest
from stateabi.llama_study import (
    AGREEMENT_POLICY, DIAGNOSTIC_STEPS, LENGTHS, calibrate, classify, schedule,
    tokens,
)
from stateabi.policy import decimal_string


def test_schedule_freezes_32_development_and_64_disjoint_holdout_cases():
    first, second = schedule(), schedule()
    assert first == second
    development, holdout = first["development_cases"], first["holdout_cases"]
    assert len(development) == 32
    assert len(holdout) == 64
    assert len(first["diagnostic_cases"]) == 8
    assert first["diagnostic_steps"] == DIAGNOSTIC_STEPS == 16
    identifiers = [case["test_id"] for case in development + holdout]
    seeds = [case["sequence_seed"] for case in development + holdout]
    assert len(set(identifiers)) == len(identifiers)
    assert len(set(seeds)) == len(seeds)
    assert {case["prefix_length"] for case in development} == set(LENGTHS)
    assert {case["prefix_length"] for case in holdout} == set(LENGTHS)
    assert {case["protocol"] for case in development + holdout} == {
        "continuation", "boundary"}
    assert all(case["steps"] == 1 for case in development + holdout
               if case["protocol"] == "boundary")
    assert first["schedule_id"].startswith("sha256:")
    body = {key: value for key, value in first.items() if key != "schedule_id"}
    assert first["schedule_id"] == digest(body)


@pytest.mark.parametrize("case", schedule()["development_cases"] +
                         schedule()["holdout_cases"])
def test_schedule_tokens_are_bounded_and_complete(case):
    sequence = tokens(case)
    assert len(sequence) == case["prefix_length"] + case["steps"]
    assert len(sequence) <= 272
    assert all(type(token) is int and 0 <= token < 128 for token in sequence)


def test_calibration_uses_complete_development_maxima_and_exact_decimals():
    policy = calibrate([
        {"max_centered_error": 1e-7, "kl": 1e-15, "top1_equal": True},
        {"max_centered_error": 5e-7, "kl": 3e-15, "top1_equal": True},
    ])
    assert Decimal(policy["centered_max_error"]) == Decimal(decimal_string(4e-6))
    assert Decimal(policy["max_kl"]) == Decimal(decimal_string(1e-12))
    assert policy["calibration_cases"] == 2
    assert Decimal(policy["observed_max_centered_error"]) == Decimal(decimal_string(5e-7))
    assert Decimal(policy["observed_max_kl"]) == Decimal(decimal_string(3e-15))
    assert policy["top1_equal"] is True
    assert policy["policy_id"] == digest(
        {key: value for key, value in policy.items() if key != "policy_id"})


def test_policy_classification_requires_all_three_conditions():
    clean = {"max_centered_error": 1e-9, "kl": 1e-15, "top1_equal": True}
    assert classify(clean, AGREEMENT_POLICY) == "qualified"
    assert classify({**clean, "max_centered_error": 1e-3},
                    AGREEMENT_POLICY) == "rejected"
    assert classify({**clean, "kl": 1e-3}, AGREEMENT_POLICY) == "rejected"
    assert classify({**clean, "top1_equal": False},
                    AGREEMENT_POLICY) == "rejected"
    with pytest.raises(ValueError):
        calibrate([])
