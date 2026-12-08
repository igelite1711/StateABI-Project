from dataclasses import replace
import pytest
import torch
from stateabi.assurance import capture, verify, cache_digest, compare_logits
from stateabi.reference import TinyTransformer, Cache

@pytest.fixture
def setup():
    torch.set_num_threads(1)
    model = TinyTransformer()
    prefix = [1, 3, 5]
    return model, prefix, capture(model, prefix)


def test_valid_and_cache_path(setup, monkeypatch):
    model, prefix, state = setup
    calls = []
    original = model.blocks[0].step
    def observe(x, previous):
        calls.append((x.shape[1], previous[0].shape[2]))
        return original(x, previous)
    monkeypatch.setattr(model.blocks[0], 'step', observe)
    report = verify(model, state, prefix, [2, 4, 6])
    assert report['verdict'] == 'qualified'
    assert calls == [(1, 3), (1, 4), (1, 5)]
    assert report['cached_steps'] == 3
    assert report['metrics']['top1_equal']

@pytest.mark.parametrize('kind,reason', [('prefix','E_PREFIX'), ('weights','E_MODEL'), ('digest','E_INTEGRITY'), ('layout','E_LAYOUT'), ('nan','E_NUMERIC'), ('coherent','E_NUMERIC')])
def test_reject_faults(setup, kind, reason):
    model, prefix, state = setup
    if kind == 'prefix':
        prefix = [1, 3, 4]
    elif kind == 'weights':
        model = TinyTransformer(seed=43)
    else:
        pairs = list(state.cache.layers)
        k, v = pairs[0]
        if kind == 'layout': v = v[..., :-1]
        elif kind == 'nan': v = torch.full_like(v, float('nan'))
        else: v = v + 3
        pairs[0] = (k, v)
        state = replace(state, cache=Cache(tuple(pairs), state.cache.length))
        if kind == 'coherent': state = replace(state, payload_id=cache_digest(state.cache))
    r = verify(model, state, prefix, [2, 4])
    assert (r['verdict'],r['reason']) == ('rejected', reason)
    if kind != 'coherent': assert r['cached_steps'] == 0


def test_unstable_clean_control(setup, monkeypatch):
    model, prefix, state = setup
    original = model.full
    count = 0
    def unstable(ids):
        nonlocal count
        count += 1
        logits, cache = original(ids)
        return logits + count, cache
    monkeypatch.setattr(model, 'full', unstable)
    assert verify(model, state, prefix, [2])['reason'] == 'E_CLEAN_UNSTABLE'

@pytest.mark.parametrize('threshold', [0, -1, float('nan'), float('inf'), True, '0.1'])
def test_invalid_threshold(setup, threshold):
    model, prefix, state = setup
    with pytest.raises(ValueError): verify(model, state, prefix, [2], tolerance=threshold)


def test_logit_shift_and_shape():
    a = torch.tensor([0., 1., 2.])
    r = compare_logits(a,a+5)
    assert r['max_raw_error'] == 5 and r['max_centered_error'] == 0 and r['kl'] < 1e-12
    with pytest.raises(ValueError): compare_logits(a, a[:2])
    with pytest.raises(ValueError): compare_logits(a, a*float('nan'))


def test_prefix_and_position_bounds(setup):
    model, _, _ = setup
    prefix = [1]*256
    state = capture(model,prefix)
    assert verify(model,state,prefix,[2]*16)['verdict'] == 'qualified'
    with pytest.raises(ValueError): capture(model,[1]*257)
    with pytest.raises(ValueError): verify(model,state,prefix,[2]*17)
    _, cache = model.full([1]*272)
    with pytest.raises(ValueError): model.step(2, cache)

@pytest.mark.parametrize('length', [True, 1.0, -1, 0])
def test_malformed_cache_length(setup, length):
    model, _, state = setup
    with pytest.raises(ValueError): model.step(2, Cache(state.cache.layers,length))
