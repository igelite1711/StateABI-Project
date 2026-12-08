"""Opt-in actual checkpoint regression checks; no substitute/random model."""
import os
import pytest
import torch

from stateabi.assurance import compare_continuation
from stateabi.gpt2 import PinnedGPT2
from stateabi.reference import Cache


@pytest.fixture(scope='module')
def real_model():
    path = os.environ.get('STATEABI_GPT2_DIR')
    if not path:
        pytest.skip('Set STATEABI_GPT2_DIR to the verified local checkpoint for real-model tests')
    # Explicit opt-in must fail, not skip, on a missing/wrong dependency or checkpoint.
    old = torch.get_num_threads()
    torch.set_num_threads(1)
    import socket
    from unittest.mock import patch
    try:
        with patch.object(socket.socket, 'connect', side_effect=AssertionError('Network attempted')):
            model = PinnedGPT2(path)
            yield model
    finally:
        torch.set_num_threads(old)


@pytest.mark.parametrize('length,steps', [(1,1), (7,3), (32,4), (128,2), (256,16)])
def test_real_alignment_and_cache_ownership(real_model, length, steps):
    prefix = [50256] + [(i*997+15496)%50257 for i in range(length-1)]
    tail = [(i*449+995)%50257 for i in range(steps)]
    _, cache = real_model.full(prefix)
    result = compare_continuation(real_model, cache, prefix, tail, tolerance=1e-3,
                                  kl_limit=1e-7, clean_repeat_count=3, prove_reuse=True)
    assert result['verdict'] == 'qualified', result
    assert result['candidate_full_calls'] == 0
    assert result['candidate_step_calls'] == steps
    assert result['clean_runs'] == 3*steps
    assert result['import_proven'] and result['clean_controls_valid']


def test_gpt2_import_is_bit_exact_and_prefix_owned(real_model):
    _, cache = real_model.full([15496,995,0])
    snapshot = tuple(tuple(t.clone() for t in p) for p in cache.layers)
    _, extended = real_model.step(50256, cache)
    assert extended.length == 4
    for before, old, new in zip(snapshot, cache.layers, extended.layers):
        for a,b,c in zip(before,old,new):
            assert torch.equal(a,b) and torch.equal(a,c[:,:,:3])
            assert b.data_ptr() != c.data_ptr()


def test_actual_forward_receives_one_token_and_imported_cache(real_model):
    _, cache = real_model.full([15496,995,0])
    calls = []
    def observe(module, args, kwargs):
        calls.append((kwargs['input_ids'].shape[1], kwargs['past_key_values'].get_seq_length(),
                      kwargs['position_ids'].tolist(), kwargs['attention_mask'].shape[1]))
    hook = real_model.model.register_forward_pre_hook(observe, with_kwargs=True)
    try:
        real_model.step(50256, cache)
    finally:
        hook.remove()
    assert calls == [(1,3,[[3]],4)]


def test_live_configuration_detects_layer_norm_shape_change(real_model):
    norm = real_model.model.transformer.ln_f
    original = norm.normalized_shape
    try:
        norm.normalized_shape = (1,768)
        assert real_model.configuration() != real_model._initial_configuration
    finally:
        norm.normalized_shape = original


@pytest.mark.parametrize('fault', ['shift', 'swap_kv', 'swap_layers'])
def test_real_coherent_corruption_rejected(real_model, fault):
    prefix, tail = [15496,995,0,50256], [464,2068]
    _, cache = real_model.full(prefix)
    pairs = list(cache.layers)
    if fault == 'shift':
        pairs = [(k,v+3) for k,v in pairs]
    elif fault == 'swap_kv':
        pairs = [(v,k) for k,v in pairs]
    else:
        pairs[0],pairs[1] = pairs[1],pairs[0]
    result = compare_continuation(real_model, Cache(tuple(pairs),cache.length), prefix, tail,
                                  tolerance=1e-3, kl_limit=1e-7, clean_repeat_count=2, prove_reuse=True)
    assert result['reason'] == 'E_NUMERIC'
    assert result['verdict'] == 'rejected'


@pytest.mark.parametrize('fault', ['training', 'hook', 'override', 'pruning'])
def test_real_configuration_rejects_unsupported_execution(real_model, fault):
    from stateabi.fingerprint import IdentityError
    hook = None
    try:
        if fault == 'training':
            real_model.model.train()
        elif fault == 'hook':
            hook = real_model.model.register_forward_hook(lambda *args: None)
        elif fault == 'override':
            real_model.step = lambda *args: None
        else:
            real_model.model.transformer.h[0].attn.pruned_heads.add(0)
        with pytest.raises(IdentityError):
            real_model.configuration()
    finally:
        real_model.model.eval()
        if hook:
            hook.remove()
        if fault == 'override':
            del real_model.step
        if fault == 'pruning':
            real_model.model.transformer.h[0].attn.pruned_heads.clear()
