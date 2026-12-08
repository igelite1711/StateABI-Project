import pytest
import torch
from stateabi.reference import TinyTransformer
from stateabi.demo import run_demo


torch.set_num_threads(1)


@pytest.mark.parametrize('ids', [[1], [1, 2, 3, 4], [63, 0, 63, 7, 5]])
def test_full_incremental_alignment(ids):
    model = TinyTransformer()
    full, _ = model.full(ids)
    cache = None
    for i, token in enumerate(ids):
        logits, cache = model.step(token, cache)
        torch.testing.assert_close(logits, full[i], atol=1e-5, rtol=1e-5)
        assert cache.length == i + 1
        assert all(k.shape == v.shape == (1, 2, i+1, 16) for k, v in cache.layers)


def test_prefill_then_first_continuation():
    model = TinyTransformer()
    _, cache = model.full([1, 5, 9])
    restored, _ = model.step(2, cache)
    clean, _ = model.full([1, 5, 9, 2])
    torch.testing.assert_close(restored, clean[-1], atol=1e-5, rtol=1e-5)


def test_fault_demo():
    result = run_demo()
    assert result['valid_cache']['verdict'] == 'qualified'
    assert result['deliberately_modified_cache']['reason'] == 'E_NUMERIC'
    assert result['expected_outcomes_met']


def test_invalid_token():
    with pytest.raises(ValueError):
        TinyTransformer().step(64)
