import pytest
import torch

from stateabi.assurance import cache_digest, capture, model_digest, verify
from stateabi.demo import run_demo
from stateabi.reference import Cache, TinyTransformer


torch.set_num_threads(1)


def tokens(length):
    return [((i * 37 + 11) % 64) for i in range(length)]


def test_model_digest_is_repeatable_and_seed_sensitive():
    first = TinyTransformer(seed=42)
    second = TinyTransformer(seed=42)
    other = TinyTransformer(seed=43)
    assert model_digest(first) == model_digest(second)
    assert model_digest(first) != model_digest(other)
    assert model_digest(first) == model_digest(first)
    assert not first.training
    assert all(p.dtype == torch.float32 and p.device.type == "cpu" for p in first.parameters())


def test_full_path_and_cache_digest_are_repeatable():
    model = TinyTransformer()
    ids = tokens(37)
    first_logits, first_cache = model.full(ids)
    second_logits, second_cache = model.full(ids)
    assert torch.equal(first_logits, second_logits)
    assert cache_digest(first_cache) == cache_digest(second_cache)
    pairs = list(first_cache.layers)
    key, value = pairs[0]
    altered = Cache(((key, value + 1.0), pairs[1]), first_cache.length)
    assert cache_digest(altered) != cache_digest(first_cache)


@pytest.mark.parametrize("seed", [42, 2026])
@pytest.mark.parametrize("prefix", [[1, 2], [5, 9, 1, 7], tokens(32), tokens(64)])
def test_first_token_boundary_protocol(seed, prefix):
    model = TinyTransformer(seed=seed)
    state = capture(model, prefix[:-1])
    restored, cache = model.step(prefix[-1], state.cache)
    clean, _ = model.full(prefix)
    torch.testing.assert_close(restored, clean[-1], atol=1e-5, rtol=1e-5)
    assert cache.length == len(prefix)
    assert restored.argmax() == clean[-1].argmax()


@pytest.mark.parametrize("length", [1, 8, 31, 64, 127])
def test_step_aligns_with_full_at_each_position(length):
    model = TinyTransformer()
    ids = tokens(length)
    full, _ = model.full(ids)
    cache = None
    for index, token in enumerate(ids):
        logits, cache = model.step(token, cache)
        torch.testing.assert_close(logits, full[index], atol=1e-5, rtol=1e-5)
        assert cache.length == index + 1
        assert all(k.shape == v.shape == (1, 2, index + 1, 16) for k, v in cache.layers)


def test_maximum_position_boundary_and_cache_alignment():
    model = TinyTransformer()
    ids = tokens(272)
    full, full_cache = model.full(ids)
    cache = None
    for token in ids:
        last, cache = model.step(token, cache)
    assert cache.length == 272
    assert last.shape == (64,)
    torch.testing.assert_close(last, full[-1], atol=1e-5, rtol=1e-5)
    for (step_key, step_value), (full_key, full_value) in zip(cache.layers, full_cache.layers):
        torch.testing.assert_close(step_key, full_key, atol=1e-6, rtol=1e-6)
        torch.testing.assert_close(step_value, full_value, atol=1e-6, rtol=1e-6)
    with pytest.raises(ValueError):
        model.step(0, cache)


@pytest.mark.parametrize("token", [0, 63])
def test_token_bounds_accept_valid_values(token):
    assert TinyTransformer().step(token)[0].shape == (64,)


@pytest.mark.parametrize("token", [-1, 64, True, 1.0, "1", None])
def test_token_validation_rejects_invalid_values(token):
    with pytest.raises(ValueError):
        TinyTransformer().step(token)


def test_empty_and_overlong_sequences_rejected():
    model = TinyTransformer()
    with pytest.raises(ValueError):
        model.full([])
    with pytest.raises(ValueError):
        model.full([1] * 273)
    with pytest.raises(ValueError):
        capture(model, [])


def test_malformed_cache_tensors_and_geometry_rejected():
    model = TinyTransformer()
    _, cache = model.full([1, 3, 5])
    key, value = cache.layers[0]
    bad = {
        "dtype": Cache(((key.double(), value), cache.layers[1]), cache.length),
        "shape": Cache(((key[:, :, :2], value), cache.layers[1]), cache.length),
        "nan": Cache(((key, torch.full_like(value, float("nan"))), cache.layers[1]), cache.length),
        "layers": Cache(list(cache.layers), cache.length),
        "pair": Cache(((key, value), [key, value]), cache.length),
        "zero": Cache(cache.layers, 0),
        "negative": Cache(cache.layers, -1),
        "object": object(),
    }
    for damaged in bad.values():
        with pytest.raises(ValueError):
            model.step(2, damaged)
    assert model.step(2, cache)[1].length == 4


@pytest.mark.parametrize("length", [1, 8, 32, 64, 128])
def test_verify_is_qualified_across_prefix_lengths(length):
    model = TinyTransformer()
    prefix = tokens(length)
    state = capture(model, prefix)
    before = cache_digest(state.cache)
    result = verify(model, state, prefix, tokens(8))
    assert result["verdict"] == "qualified"
    assert result["compared_steps"] == result["cached_steps"] == 8
    assert cache_digest(state.cache) == before


def test_verify_and_demo_are_repeatable():
    model = TinyTransformer()
    prefix, continuation = tokens(24), tokens(6)
    first_state = capture(model, prefix)
    second_state = capture(model, prefix)
    assert first_state.model_id == second_state.model_id
    assert first_state.prefix_id == second_state.prefix_id
    assert first_state.prefix_length == second_state.prefix_length
    assert first_state.payload_id == second_state.payload_id
    assert cache_digest(first_state.cache) == cache_digest(second_state.cache)
    assert verify(model, first_state, prefix, continuation) == verify(
        model, second_state, prefix, continuation
    )
    threads = torch.get_num_threads()
    first = run_demo()
    second = run_demo()
    assert torch.get_num_threads() == threads
    assert first == second
    assert first["expected_outcomes_met"]
