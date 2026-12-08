"""Model-independent checks do not require Transformers or downloaded weights."""
import hashlib
import pytest
import torch

from stateabi.assurance import _cache_extends
from stateabi.contracts import GPT2, REFERENCE, for_identity, for_model
from stateabi.gpt2 import read_pin, verified_bytes
from stateabi.policy import Case
from stateabi.reference import Cache, TinyTransformer


@pytest.mark.parametrize('ids', [[], [True], [-1], [50257], [1.0], [1]*273, '1'])
def test_real_token_bounds(ids):
    with pytest.raises(ValueError):
        GPT2.validate(ids)


def test_closed_contracts_and_reference_bounds():
    assert for_model(TinyTransformer()) == REFERENCE
    assert for_identity('openai-community/gpt2') == GPT2
    for value in ('unknown', object()):
        with pytest.raises(ValueError):
            for_identity(value)
    with pytest.raises(ValueError):
        for_model(object())
    with pytest.raises(ValueError):
        REFERENCE.validate([64])
    GPT2.validate([64, 50256])


def test_case_contract_is_explicit():
    data = dict(schema_version='0.1', test_id='real.case', prefix=[50256],
                continuation=[15496], protocol='continuation')
    with pytest.raises(ValueError):
        Case(**data)
    real = Case(**data, model_contract='gpt2.v1')
    assert real.prefix == (50256,)


@pytest.mark.parametrize('fault', ['bytes', 'size', 'missing', 'directory'])
def test_pinned_file_validation(tmp_path, fault):
    p = tmp_path/'config.json'
    data = b'configuration'
    spec = {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    if fault == 'directory':
        p.mkdir()
    elif fault != 'missing':
        p.write_bytes(data if fault == 'size' else b'x'*len(data))
    if fault == 'size':
        spec['size'] += 1
    with pytest.raises((ValueError, OSError)):
        verified_bytes(tmp_path, p.name, spec)


def test_pin_is_immutable():
    pin = read_pin()
    assert len(pin['revision']) == 40
    assert pin['files']['model.safetensors']['size'] == 548105171
    assert all(len(s['sha256']) == 64 for s in pin['files'].values())


@pytest.mark.parametrize('fault', ['none', 'layers', 'heads', 'prefix', 'dtype', 'nan'])
def test_real_cache_extension_geometry(fault):
    old = Cache(tuple((torch.zeros(1,12,1,64), torch.zeros(1,12,1,64)) for _ in range(12)), 1)
    new = Cache(tuple((torch.zeros(1,12,2,64), torch.zeros(1,12,2,64)) for _ in range(12)), 2)
    if fault == 'layers':
        new = Cache(new.layers[:-1], 2)
    elif fault == 'heads':
        new = Cache(tuple((k[:,:2],v[:,:2]) for k,v in new.layers),2)
    elif fault == 'prefix':
        new.layers[0][0][0,0,0,0] = 1
    elif fault == 'dtype':
        new = Cache(tuple((k.double(),v.double()) for k,v in new.layers),2)
    elif fault == 'nan':
        new.layers[0][1][0,0,1,0] = float('nan')
    assert _cache_extends(old, new, GPT2) is (fault == 'none')
