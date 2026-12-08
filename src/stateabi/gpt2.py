"""Pinned GPT-2 CPU FP32 adapter. Explicit local safe tensors; never Hub/code loading."""
import hashlib
import json
from importlib import metadata
from pathlib import Path
import stat
import sys

import torch

from .canonical import digest
from .contracts import GPT2
from .reference import Cache

REVISION = '607a30d783dfa663caf39e06633721c8d4cfcd7e'
TRANSFORMERS_VERSION = '4.57.3'
PIN_DIGEST = 'fe3917506cb46930dd88893626aba4bbeaa242271405258d7e0dfb6502bee86a'
PIN_PATH = Path(__file__).resolve().parents[2] / 'configs/gpt2-pinned-v1.json'
_DEFAULT_LOCKS = {
    'win32': 'windows-cp312-amd64-gpt2.txt',
    'linux': 'linux-cp312-x86_64-gpt2.txt',
}
DEFAULT_LOCK = (Path(__file__).resolve().parents[2] / 'locks'
                / _DEFAULT_LOCKS.get(sys.platform, 'unsupported-platform-gpt2.txt'))


def read_pin():
    raw = PIN_PATH.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN_DIGEST:
        raise ValueError('Pinned model inventory changed')
    return json.loads(raw)


def verified_bytes(directory, name, spec):
    path = Path(directory) / name
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size != spec['size']:
        raise ValueError('Pinned model file is not the expected regular file')
    with path.open('rb') as stream:
        raw = stream.read(spec['size'] + 1)
    if len(raw) != spec['size'] or hashlib.sha256(raw).hexdigest() != spec['sha256']:
        raise ValueError('Pinned model file digest mismatch')
    return raw


def _json_digest(value):
    return 'sha256:' + hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False,
                                               separators=(',', ':')).encode()).hexdigest()


class PinnedGPT2:
    """Own one eval model. Returned caches own cloned storage; no hidden history.

    Explicit GPT2 classes and safetensors byte decoding avoid AutoModel,
    from_pretrained, pickle, Hub resolution and remote code entirely.
    """
    def __init__(self, directory):
        if metadata.version('transformers') != TRANSFORMERS_VERSION:
            raise ValueError('Exact pinned Transformers version required')
        from transformers import GPT2Config, GPT2LMHeadModel
        from safetensors.torch import load
        from .assurance import model_digest
        pin = read_pin()
        directory = Path(directory)
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError('Expected a local model directory')
        small = {name: verified_bytes(directory, name, spec) for name, spec in pin['files'].items()
                 if name != 'model.safetensors'}
        config = GPT2Config(**json.loads(small['config.json']))
        config._attn_implementation = 'eager'
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(0)
            self.model = GPT2LMHeadModel(config).cpu().float().eval()
        tensors = load(verified_bytes(directory, 'model.safetensors', pin['files']['model.safetensors']))
        # This exact safetensors revision stores GPT2Model keys (no LM prefix).
        # Map every base key once; strict loading below rejects missing/extra keys.
        tensors = {'transformer.' + name: value for name, value in tensors.items()}
        # Old checkpoint includes deterministic nonpersistent attention masks.
        buffers = dict(self.model.named_buffers())
        for name in list(tensors):
            if name not in self.model.state_dict() and name in buffers:
                if not torch.equal(tensors[name], buffers[name]):
                    raise ValueError('Checkpoint attention buffer differs')
                del tensors[name]
        if 'lm_head.weight' not in tensors:
            tensors['lm_head.weight'] = tensors['transformer.wte.weight']
        self.model.load_state_dict(tensors, strict=True)
        self.model.tie_weights()
        del tensors
        self._full_calls = self._step_calls = 0
        self._forward_tokens = 0
        self._pin_identity = digest(pin)
        self._tokenizer_identity = digest({name: spec for name, spec in pin['files'].items()
                                          if name in ('tokenizer.json', 'tokenizer_config.json', 'vocab.json', 'merges.txt')})
        self._initial_configuration = self.configuration()
        self._initial_weights = model_digest(self)

    def state_dict(self):
        return self.model.state_dict()

    def configuration(self):
        from transformers import GPT2LMHeadModel
        from .fingerprint import IdentityError
        if type(self.model) is not GPT2LMHeadModel:
            raise IdentityError('E_MODEL', 'Unsupported GPT-2 implementation')
        if any(name in self.__dict__ for name in ('full', 'step', 'execution_counts', 'state_dict', 'configuration', '_forward', '_export', '_validate_cache')):
            raise IdentityError('E_MODEL', 'Overridden adapter methods are unsupported')
        modules = {}
        for name, module in self.model.named_modules():
            if (module.training or module._forward_hooks or module._forward_pre_hooks
                    or any(method in module.__dict__ for method in ('forward', '_call_impl', '_wrapped_call_impl'))
                    or getattr(module, '_compiled_call_impl', None) is not None):
                raise IdentityError('E_MODEL', 'Training, hooks and instance overrides are unsupported')
            attributes = {k: v for k, v in vars(module).items()
                          if not k.startswith('_') and (v is None or type(v) in (str, int, float, bool))}
            attributes.update({k: list(v) for k, v in vars(module).items()
                               if not k.startswith('_') and type(v) in (tuple, list)
                               and all(type(x) in (str, int, float, bool) for x in v)})
            if getattr(module, 'pruned_heads', set()):
                raise IdentityError('E_LAYOUT', 'Pruned heads are unsupported')
            modules[name] = {'type': type(module).__module__ + '.' + type(module).__qualname__,
                             'attributes': attributes}
        buffers = {}
        for name, t in self.model.named_buffers():
            if t.device.type != 'cpu' or not bool(torch.isfinite(t).all()):
                raise IdentityError('E_LAYOUT', 'Invalid GPT-2 buffer')
            buffers[name] = {'shape': list(t.shape), 'dtype': str(t.dtype),
                             'bytes': hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()}
        for tensor in self.state_dict().values():
            if (tensor.device.type != 'cpu' or tensor.dtype != torch.float32
                    or tensor.layout != torch.strided or not bool(torch.isfinite(tensor).all())):
                raise IdentityError('E_LAYOUT', 'Expected finite CPU FP32 weights')
        return {'contract': 'gpt2-cpu-eager-explicit-ids.v1', 'pin': self._pin_identity,
                'configuration': _json_digest(self.model.config.to_dict()),
                'attention': self.model.config._attn_implementation,
                'modules': _json_digest(modules), 'buffers': digest(buffers)}

    def execution_counts(self):
        return self._full_calls, self._step_calls

    def _validate_cache(self, cache):
        if (type(cache) is not Cache or type(cache.length) is not int or not 1 <= cache.length < 272
                or type(cache.layers) is not tuple or len(cache.layers) != GPT2.layers):
            raise ValueError('Invalid GPT-2 cache')
        for pair in cache.layers:
            if type(pair) is not tuple or len(pair) != 2:
                raise ValueError('Invalid cache layer')
            for t in pair:
                if (not isinstance(t, torch.Tensor) or t.shape != (1, 12, cache.length, 64)
                        or t.dtype != torch.float32 or t.device.type != 'cpu'
                        or t.layout != torch.strided or not bool(torch.isfinite(t).all())):
                    raise ValueError('Invalid GPT-2 cache tensor')

    @staticmethod
    def _export(native, length):
        return Cache(tuple((k.detach().clone(), v.detach().clone())
                           for k, v in native.to_legacy_cache()), length)

    def _forward(self, ids, past=None, offset=0):
        # Counts reflect the actual number of IDs submitted to the pinned model.
        self._forward_tokens += len(ids)
        with torch.inference_mode():
            return self.model(input_ids=torch.tensor([ids], dtype=torch.long, device='cpu'),
                position_ids=torch.arange(offset, offset+len(ids), device='cpu').unsqueeze(0),
                cache_position=torch.arange(offset, offset+len(ids), device='cpu'),
                attention_mask=torch.ones((1, offset+len(ids)), dtype=torch.long, device='cpu'),
                past_key_values=past, use_cache=True, return_dict=True)

    def full(self, ids):
        GPT2.validate(ids)
        self._full_calls += 1
        out = self._forward(list(ids))
        return out.logits[0].detach().clone(), self._export(out.past_key_values, len(ids))

    def step(self, token, cache):
        from transformers.cache_utils import DynamicCache
        GPT2.validate([token])
        self._validate_cache(cache)
        # Clone before importing: HF DynamicCache is mutable and caller state is not.
        past = DynamicCache.from_legacy_cache(tuple(tuple(t.clone() for t in pair) for pair in cache.layers))
        if past.get_seq_length() != cache.length:
            raise ValueError('Cache import length mismatch')
        self._step_calls += 1
        before = self._forward_tokens
        out = self._forward([token], past, cache.length)
        if self._forward_tokens - before != 1:
            raise ValueError('Incremental call submitted more than one token')
        return out.logits[0, 0].detach().clone(), self._export(out.past_key_values, cache.length+1)


def fingerprint(model, dependency_lock=None):
    from . import fingerprint as identity
    from .assurance import model_digest
    from .schemas import EnvironmentFingerprint
    if type(model) is not PinnedGPT2:
        raise identity.IdentityError('E_MODEL', 'Unsupported real adapter')
    configuration = model.configuration()
    weights = model_digest(model)
    if configuration != model._initial_configuration or weights != model._initial_weights:
        raise identity.IdentityError('E_MODEL', 'Pinned model changed after verified loading')
    execution = identity._execution_identity()
    lock, versions = identity._lock_identity(Path(dependency_lock) if dependency_lock else DEFAULT_LOCK)
    if versions.get('transformers') != TRANSFORMERS_VERSION:
        raise identity.IdentityError('E_DEP_UNKNOWN', 'Pinned Transformers dependency missing')
    measured = EnvironmentFingerprint.create(schema_version='0.1', model_id=GPT2.model_id,
        model_revision=REVISION, weights_digest=weights, config_digest=digest(configuration),
        tokenizer_digest=digest({'files': model._tokenizer_identity, 'contract': 'explicit-gpt2-ids.v1',
                                 'vocabulary_size': 50257, 'text_encoding': 'none'}),
        runtime_name='transformers+torch', runtime_version=TRANSFORMERS_VERSION+'+'+str(torch.__version__),
        runtime_build_digest=identity._runtime_identity(versions), adapter_id='stateabi.gpt2.v1',
        adapter_digest=digest({p.name: identity._file_digest(p) for p in sorted(Path(__file__).parent.glob('*.py'))}),
        dependency_lock_digest=lock, device_type='cpu', device_identity=identity._device_identity(),
        dtype='float32', execution_digest=digest({'cpu': execution, 'attention': 'gpt2-eager', 'revision': REVISION}))
    if (model.configuration() != configuration or model_digest(model) != weights
            or identity._execution_identity() != execution):
        raise identity.IdentityError('E_DEP_UNKNOWN', 'Producer changed during measurement')
    return measured
