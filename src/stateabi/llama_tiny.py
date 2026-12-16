"""Independent tiny Llama experiment for the proposed T11a profile.

The Transformers path and the NumPy path implement the same frozen CPU FP32
architecture but share only the immutable weight bytes and mathematical design.
No pretrained checkpoint, Hub access or production claim is involved.
"""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import torch

from .canonical import digest
from .reference import Cache

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_PATH = ROOT / "configs" / "tiny-llama-v1.json"
WEIGHTS_PATH = ROOT / "configs" / "tiny-llama-v1.safetensors"
CONTRACT = "tiny-llama-study.v1"
MODEL_ID = "stateabi.tiny-llama.cpu-fp32.v1"
WEIGHT_SEED = 20261209
CONFIG = {
    "vocab_size": 128,
    "hidden_size": 64,
    "intermediate_size": 128,
    "num_hidden_layers": 2,
    "num_attention_heads": 4,
    "num_key_value_heads": 2,
    "head_dim": 16,
    "hidden_act": "silu",
    "max_position_embeddings": 272,
    "rms_norm_eps": 1e-06,
    "rope_theta": 10000.0,
    "rope_scaling": None,
    "attention_bias": False,
    "attention_dropout": 0.0,
    "mlp_bias": False,
    "pretraining_tp": 1,
    "tie_word_embeddings": False,
    "use_cache": True,
}
LAYERS = CONFIG["num_hidden_layers"]
QUERY_HEADS = CONFIG["num_attention_heads"]
KV_HEADS = CONFIG["num_key_value_heads"]
HEAD_DIM = CONFIG["head_dim"]
HIDDEN = CONFIG["hidden_size"]
HALF_DIM = HEAD_DIM // 2
MAX_POSITIONS = CONFIG["max_position_embeddings"]
VOCABULARY = CONFIG["vocab_size"]
EPSILON = CONFIG["rms_norm_eps"]
ROPE_BASE = CONFIG["rope_theta"]
LAYOUTS = {"BHTD": (0, 1, 2, 3), "BTHD": (0, 2, 1, 3)}


def _json_digest(value):
    raw = json.dumps(value, sort_keys=True, allow_nan=False,
                     separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def profile():
    """Return the frozen, versioned profile and its digest."""
    value = {
        "contract": CONTRACT,
        "model_id": MODEL_ID,
        "configuration": CONFIG,
        "cache": {"layout": "B,H,T,D", "semantics": "post-rope", "dtype": "float32"},
        "tokenizer": {"contract": "synthetic-explicit-ids.v1", "vocabulary_size": VOCABULARY},
        "position_limit": MAX_POSITIONS,
    }
    value["profile_id"] = _json_digest(value)
    return value


def _config_object():
    from transformers import LlamaConfig
    config = LlamaConfig(**CONFIG)
    config._attn_implementation = "eager"
    return config


def _torch_model(seed):
    from transformers import LlamaForCausalLM
    with torch.random.fork_rng(devices=[]):
        torch.manual_seed(seed)
        model = LlamaForCausalLM(_config_object()).cpu().float().eval()
    return model


def initialize_weights(manifest_path=MANIFEST_PATH, weights_path=WEIGHTS_PATH,
                       seed=WEIGHT_SEED):
    """Generate the common tensor bytes once; both paths load these exact bytes."""
    from safetensors.torch import save_file
    manifest_path = Path(manifest_path)
    weights_path = Path(weights_path)
    if manifest_path.exists() or weights_path.exists():
        raise ValueError("Refusing to overwrite initialized tiny Llama weights")
    model = _torch_model(seed)
    tensors = {name: value.detach().contiguous().clone()
               for name, value in model.state_dict().items()}
    weights_path.parent.mkdir(parents=True, exist_ok=True)
    save_file(tensors, str(weights_path))
    raw = weights_path.read_bytes()
    manifest = {
        "contract": CONTRACT,
        "model_id": MODEL_ID,
        "configuration": CONFIG,
        "weight_seed": seed,
        "weights": {"file": weights_path.name, "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest()},
        "mapping": {name: list(value.shape) for name, value in tensors.items()},
        "tokenizer": {"contract": "synthetic-explicit-ids.v1",
                      "vocabulary_size": VOCABULARY},
        "profile_id": profile()["profile_id"],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n",
                             encoding="utf-8", newline="\n")
    return manifest


def read_manifest(manifest_path=MANIFEST_PATH):
    manifest_path = Path(manifest_path)
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    if manifest.get("contract") != CONTRACT or manifest.get("model_id") != MODEL_ID:
        raise ValueError("Unsupported tiny Llama manifest")
    if manifest.get("configuration") != CONFIG:
        raise ValueError("Tiny Llama configuration changed")
    if manifest.get("profile_id") != profile()["profile_id"]:
        raise ValueError("Tiny Llama profile identity changed")
    weights_path = manifest_path.parent / manifest["weights"]["file"]
    data = weights_path.read_bytes()
    if (len(data) != manifest["weights"]["bytes"]
            or hashlib.sha256(data).hexdigest() != manifest["weights"]["sha256"]):
        raise ValueError("Tiny Llama weight bytes changed")
    from safetensors.numpy import load as load_numpy
    tensors = load_numpy(data)
    expected = {name: tuple(shape) for name, shape in manifest["mapping"].items()}
    if {name: tuple(value.shape) for name, value in tensors.items()} != expected:
        raise ValueError("Tiny Llama weight mapping changed")
    if any(value.dtype != np.float32 or not np.isfinite(value).all()
           for value in tensors.values()):
        raise ValueError("Expected finite FP32 tiny Llama weights")
    return manifest, raw


def validate_tokens(ids):
    if (not isinstance(ids, (tuple, list)) or not 1 <= len(ids) <= MAX_POSITIONS
            or any(type(token) is not int or not 0 <= token < VOCABULARY
                   for token in ids)):
        raise ValueError("Invalid bounded explicit tiny Llama token IDs")


def _as_numpy(tensor):
    if isinstance(tensor, np.ndarray):
        value = np.asarray(tensor)
    elif isinstance(tensor, torch.Tensor):
        value = tensor.detach().cpu().numpy()
    else:
        raise ValueError("Expected a tensor cache entry")
    if value.dtype != np.float32:
        raise ValueError("Expected FP32 cache entries")
    if not np.isfinite(value).all():
        raise ValueError("Nonfinite cache entry")
    return np.ascontiguousarray(value)


def _cache_entries(cache, layout="BHTD"):
    if layout not in LAYOUTS:
        raise ValueError("Unsupported cache layout")
    if (type(cache) is not Cache or type(cache.length) is not int
            or not 1 <= cache.length < MAX_POSITIONS or type(cache.layers) is not tuple
            or len(cache.layers) != LAYERS):
        raise ValueError("Invalid tiny Llama cache")
    expected = ((1, KV_HEADS, cache.length, HEAD_DIM) if layout == "BHTD"
                else (1, cache.length, KV_HEADS, HEAD_DIM))
    layers = []
    for pair in cache.layers:
        if type(pair) is not tuple or len(pair) != 2:
            raise ValueError("Invalid tiny Llama cache layer")
        values = []
        for tensor in pair:
            value = _as_numpy(tensor)
            if value.shape != expected:
                raise ValueError("Invalid tiny Llama cache geometry")
            values.append(value)
        layers.append(tuple(values))
    return tuple(layers)


def _cache_array(cache):
    return _cache_entries(cache, "BHTD")


def transform_cache(cache, source, target):
    """Apply only the reviewed B,H,T,D <-> B,T,H,D layout transform."""
    if source not in LAYOUTS or target not in LAYOUTS:
        raise ValueError("Unsupported cache layout")
    layers = _cache_entries(cache, source)
    if source == target:
        return Cache(tuple(tuple(value.copy() for value in pair) for pair in layers),
                     cache.length)
    order = (0, 2, 1, 3)
    return Cache(tuple(tuple(np.ascontiguousarray(value.transpose(order)) for value in pair)
                       for pair in layers), cache.length)


def cache_digest(cache):
    layers = _cache_array(cache)
    return digest({
        "layout": "B,H,T,D",
        "length": cache.length,
        "layers": [{
            "key": {"shape": list(pair[0].shape), "sha256": hashlib.sha256(pair[0].tobytes()).hexdigest()},
            "value": {"shape": list(pair[1].shape), "sha256": hashlib.sha256(pair[1].tobytes()).hexdigest()},
        } for pair in layers],
    })


def _logits(value):
    if isinstance(value, torch.Tensor):
        value = value.detach().cpu().numpy()
    array = np.asarray(value)
    if array.ndim not in (1, 2) or array.size == 0 or not np.isfinite(array).all():
        raise ValueError("Expected finite one- or two-dimensional logits")
    return array


def compare(reference, candidate, *, tolerance, kl_limit):
    """Compare per-position logits; a matrix is never flattened into one histogram."""
    if not (math.isfinite(tolerance) and tolerance > 0
            and math.isfinite(kl_limit) and kl_limit > 0):
        raise ValueError("Expected positive finite metric limits")
    reference, candidate = _logits(reference), _logits(candidate)
    if reference.shape != candidate.shape:
        return {"verdict": "rejected", "reason": "E_LAYOUT"}
    from .scalar_reference import metrics
    rows = ([(reference, candidate)] if reference.ndim == 1
            else list(zip(reference, candidate)))
    measured = [metrics([float(v) for v in left], [float(v) for v in right])
                for left, right in rows]
    combined = {
        "max_raw_error": max(item["max_raw_error"] for item in measured),
        "max_centered_error": max(item["max_centered_error"] for item in measured),
        "kl": max(item["kl"] for item in measured),
        "top1_equal": all(item["top1_equal"] for item in measured),
    }
    passed = (combined["max_centered_error"] <= tolerance
              and combined["kl"] <= kl_limit and combined["top1_equal"])
    return {"verdict": "qualified" if passed else "rejected",
            "reason": "OK" if passed else "E_NUMERIC", "metrics": combined}


class TinyLlamaTorch:
    """Pinned Transformers/PyTorch path using the common immutable weights."""
    def __init__(self, manifest_path=MANIFEST_PATH):
        manifest_path = Path(manifest_path)
        self._manifest, _ = read_manifest(manifest_path)
        from transformers import LlamaForCausalLM
        from safetensors.torch import load_file
        self.model = _torch_model(0)
        if type(self.model) is not LlamaForCausalLM:
            raise ValueError("Unsupported tiny Llama implementation")
        weights_path = manifest_path.parent / self._manifest["weights"]["file"]
        state = load_file(str(weights_path), device="cpu")
        self.model.load_state_dict(state, strict=True)
        self.model.eval()
        if self.model.lm_head.weight.data_ptr() == self.model.model.embed_tokens.weight.data_ptr():
            raise ValueError("Tiny Llama output head must be untied")
        self._full_calls = 0
        self._step_calls = 0
        self._forward_tokens = 0

    def configuration(self):
        return {"contract": CONTRACT, "model_id": MODEL_ID,
                "profile_id": self._manifest["profile_id"],
                "configuration": dict(self._manifest["configuration"]),
                "weights_digest": "sha256:" + self._manifest["weights"]["sha256"]}

    def execution_counts(self):
        return self._full_calls, self._step_calls

    def _forward(self, ids, past=None, offset=0):
        self._forward_tokens += len(ids)
        with torch.inference_mode():
            return self.model(
                input_ids=torch.tensor([ids], dtype=torch.long, device="cpu"),
                position_ids=torch.arange(offset, offset + len(ids), device="cpu").unsqueeze(0),
                attention_mask=torch.ones((1, offset + len(ids)), dtype=torch.long, device="cpu"),
                past_key_values=past, use_cache=True, return_dict=True)

    @staticmethod
    def _export(native, length):
        return Cache(tuple((torch.as_tensor(k).detach().to(torch.float32).clone(),
                            torch.as_tensor(v).detach().to(torch.float32).clone())
                           for k, v in native.to_legacy_cache()), length)

    def full(self, ids):
        validate_tokens(ids)
        self._full_calls += 1
        out = self._forward(list(ids))
        return out.logits[0].detach().clone(), self._export(out.past_key_values, len(ids))

    def step(self, token, cache):
        from transformers.cache_utils import DynamicCache
        validate_tokens([token])
        layers = _cache_array(cache)
        past = DynamicCache.from_legacy_cache(tuple(
            tuple(torch.from_numpy(value.copy()) for value in pair) for pair in layers))
        if past.get_seq_length() != cache.length:
            raise ValueError("Cache import length mismatch")
        self._step_calls += 1
        before = self._forward_tokens
        out = self._forward([token], past, cache.length)
        if self._forward_tokens - before != 1:
            raise ValueError("Incremental call submitted more than one token")
        return out.logits[0, 0].detach().clone(), self._export(out.past_key_values,
                                                             cache.length + 1)


class TinyLlamaNumpy:
    """Separately written NumPy path with independent attention, RoPE and cache logic."""
    def __init__(self, manifest_path=MANIFEST_PATH):
        manifest_path = Path(manifest_path)
        self._manifest, _ = read_manifest(manifest_path)
        from safetensors.numpy import load_file
        weights_path = manifest_path.parent / self._manifest["weights"]["file"]
        self._weights = {name: np.asarray(value, dtype=np.float64)
                         for name, value in load_file(str(weights_path)).items()}
        self._full_calls = 0
        self._step_calls = 0

    def configuration(self):
        return {"contract": CONTRACT, "model_id": MODEL_ID,
                "profile_id": self._manifest["profile_id"],
                "configuration": dict(self._manifest["configuration"]),
                "weights_digest": "sha256:" + self._manifest["weights"]["sha256"]}

    def execution_counts(self):
        return self._full_calls, self._step_calls

    def _weight(self, name):
        return self._weights[name]

    def _rms_norm(self, x, name):
        scale = 1.0 / np.sqrt(np.mean(x * x, axis=-1, keepdims=True) + EPSILON)
        return x * scale * self._weight(name)

    def _project(self, x, name):
        return x @ self._weight(name).T

    @staticmethod
    def _rope(x, positions):
        frequencies = 1.0 / (ROPE_BASE ** (np.arange(0, HEAD_DIM, 2) / HEAD_DIM))
        angles = np.asarray(positions, dtype=np.float64)[:, None] * frequencies[None, :]
        cosine = np.cos(angles)[:, None, :]
        sine = np.sin(angles)[:, None, :]
        first, second = x[..., :HALF_DIM], x[..., HALF_DIM:]
        return np.concatenate((first * cosine - second * sine,
                               second * cosine + first * sine), axis=-1)

    @staticmethod
    def _attend(queries, keys, values):
        length = queries.shape[0]
        output = np.empty_like(queries)
        scale = 1.0 / math.sqrt(HEAD_DIM)
        group = QUERY_HEADS // KV_HEADS
        mask = np.triu(np.ones((length, length), dtype=bool), 1)
        for head in range(QUERY_HEADS):
            kv_head = head // group
            scores = queries[:, head, :] @ keys[:, kv_head, :].T * scale
            scores = np.where(mask, -np.inf, scores)
            scores = scores - scores.max(axis=-1, keepdims=True)
            weights = np.exp(scores)
            weights = weights / weights.sum(axis=-1, keepdims=True)
            output[:, head, :] = weights @ values[:, kv_head, :]
        return output.reshape(length, HIDDEN)

    @staticmethod
    def _attend_last(query, keys, values):
        output = np.empty((QUERY_HEADS, HEAD_DIM), dtype=np.float64)
        scale = 1.0 / math.sqrt(HEAD_DIM)
        group = QUERY_HEADS // KV_HEADS
        for head in range(QUERY_HEADS):
            kv_head = head // group
            scores = keys[:, kv_head, :] @ query[head] * scale
            scores = scores - scores.max()
            weights = np.exp(scores)
            weights = weights / weights.sum()
            output[head] = weights @ values[:, kv_head, :]
        return output.reshape(HIDDEN)

    def _block_full(self, x, layer, positions):
        root = f"model.layers.{layer}"
        residual = x
        normalized = self._rms_norm(x, root + ".input_layernorm.weight")
        queries = self._rope(self._project(normalized, root + ".self_attn.q_proj.weight").reshape(
            len(x), QUERY_HEADS, HEAD_DIM), positions)
        keys = self._rope(self._project(normalized, root + ".self_attn.k_proj.weight").reshape(
            len(x), KV_HEADS, HEAD_DIM), positions)
        values = self._project(normalized, root + ".self_attn.v_proj.weight").reshape(
            len(x), KV_HEADS, HEAD_DIM)
        attention = self._attend(queries, keys, values)
        x = residual + self._project(attention, root + ".self_attn.o_proj.weight")
        residual = x
        normalized = self._rms_norm(x, root + ".post_attention_layernorm.weight")
        gate = self._project(normalized, root + ".mlp.gate_proj.weight")
        up = self._project(normalized, root + ".mlp.up_proj.weight")
        activated = gate / (1.0 + np.exp(-gate)) * up
        x = residual + self._project(activated, root + ".mlp.down_proj.weight")
        return x, (np.ascontiguousarray(keys.transpose(1, 0, 2)).astype(np.float32)[None],
                   np.ascontiguousarray(values.transpose(1, 0, 2)).astype(np.float32)[None])

    def full(self, ids):
        validate_tokens(ids)
        self._full_calls += 1
        positions = np.arange(len(ids))
        x = self._weight("model.embed_tokens.weight")[list(ids)]
        layers = []
        for layer in range(LAYERS):
            x, cache = self._block_full(x, layer, positions)
            layers.append(cache)
        x = self._rms_norm(x, "model.norm.weight")
        logits = self._project(x, "lm_head.weight")
        return logits, Cache(tuple(layers), len(ids))

    def step(self, token, cache):
        validate_tokens([token])
        layers = _cache_array(cache)
        self._step_calls += 1
        position = cache.length
        x = self._weight("model.embed_tokens.weight")[token]
        output_layers = []
        for layer in range(LAYERS):
            root = f"model.layers.{layer}"
            previous = layers[layer]
            residual = x
            normalized = self._rms_norm(x, root + ".input_layernorm.weight")
            query = self._rope(self._project(normalized, root + ".self_attn.q_proj.weight").reshape(
                1, QUERY_HEADS, HEAD_DIM), [position])[0]
            key = self._rope(self._project(normalized, root + ".self_attn.k_proj.weight").reshape(
                1, KV_HEADS, HEAD_DIM), [position])[0]
            value = self._project(normalized, root + ".self_attn.v_proj.weight").reshape(
                1, KV_HEADS, HEAD_DIM)[0]
            keys = np.concatenate((
                previous[0][0].astype(np.float64).transpose(1, 0, 2), key[None]), axis=0)
            values = np.concatenate((
                previous[1][0].astype(np.float64).transpose(1, 0, 2), value[None]), axis=0)
            attention = self._attend_last(query, keys, values)
            x = residual + self._project(attention, root + ".self_attn.o_proj.weight")
            residual = x
            normalized = self._rms_norm(x, root + ".post_attention_layernorm.weight")
            gate = self._project(normalized, root + ".mlp.gate_proj.weight")
            up = self._project(normalized, root + ".mlp.up_proj.weight")
            activated = gate / (1.0 + np.exp(-gate)) * up
            x = residual + self._project(activated, root + ".mlp.down_proj.weight")
            output_layers.append((
                np.ascontiguousarray(keys.transpose(1, 0, 2)).astype(np.float32)[None],
                np.ascontiguousarray(values.transpose(1, 0, 2)).astype(np.float32)[None]))
        x = self._rms_norm(x, "model.norm.weight")
        return self._project(x, "lm_head.weight"), Cache(tuple(output_layers), position + 1)


def _record_bytes(payload):
    return (json.dumps(payload, sort_keys=True, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def _record_digest(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def write_record(path, record):
    """Create a sealed v2 record; a local digest is not authentication."""
    if type(record) is not dict:
        raise ValueError("Expected a tiny Llama record object")
    # Own the serialized snapshot before sealing it.
    body_raw = _record_bytes({"contract": "tiny-llama-record.v2", "record": record})
    payload = json.loads(body_raw)
    payload["content_digest"] = _record_digest(body_raw)
    raw = _record_bytes(payload)
    with Path(path).open("xb") as stream:
        stream.write(raw)
    return _record_digest(raw)


def read_record(path, *, expected_id=None):
    """Validate v2 content, or a legacy v1 file against a retained expected ID.

    The optional expected ID pins the complete file. An embedded seal detects
    unresealed changes but cannot authenticate a writer who can replace both.
    """
    raw = Path(path).read_bytes()
    payload = json.loads(raw)
    if type(payload) is not dict or type(payload.get("record")) is not dict:
        raise ValueError("Invalid tiny Llama record")
    actual_id = _record_digest(raw)
    if expected_id is not None:
        if (type(expected_id) is not str or len(expected_id) != 71
                or not expected_id.startswith("sha256:")
                or any(char not in "0123456789abcdef" for char in expected_id[7:])
                or expected_id != actual_id):
            raise ValueError("Tiny Llama record differs from expected ID")
    contract = payload.get("contract")
    if contract == "tiny-llama-record.v2":
        if set(payload) != {"contract", "record", "content_digest"}:
            raise ValueError("Invalid tiny Llama record fields")
        body = {key: payload[key] for key in ("contract", "record")}
        if payload["content_digest"] != _record_digest(_record_bytes(body)):
            raise ValueError("Tiny Llama record content digest mismatch")
    elif contract == "tiny-llama-record.v1":
        if set(payload) != {"contract", "record"} or expected_id is None:
            raise ValueError("Legacy tiny Llama record requires a retained expected ID")
    else:
        raise ValueError("Unsupported tiny Llama record")
    if raw != _record_bytes(payload):
        raise ValueError("Noncanonical tiny Llama record")
    return payload["record"], actual_id
