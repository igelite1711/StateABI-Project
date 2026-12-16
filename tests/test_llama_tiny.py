"""T11a mechanics: independent tiny Llama paths and bidirectional cache transfer."""
import hashlib
import json

import numpy as np
import pytest
import torch

from stateabi.contracts import LLAMA_TINY, for_identity
from stateabi.llama_tiny import (
    CONFIG, MANIFEST_PATH, MODEL_ID, TinyLlamaNumpy, TinyLlamaTorch, cache_digest,
    compare, profile, read_manifest, read_record, transform_cache, write_record,
)
from stateabi.reference import Cache


@pytest.fixture(scope="module")
def numpy_model():
    return TinyLlamaNumpy()


@pytest.fixture(scope="module")
def torch_model():
    pytest.importorskip("transformers")
    old = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield TinyLlamaTorch()
    finally:
        torch.set_num_threads(old)


def tokens(length, start=0):
    return [(start + index * 37 + 11) % 128 for index in range(length)]


def layers(cache):
    return tuple(tuple(value if isinstance(value, np.ndarray)
                       else value.detach().cpu().numpy() for value in pair)
                 for pair in cache.layers)


def test_profile_manifest_and_contract_are_frozen():
    manifest, raw = read_manifest()
    assert manifest["configuration"] == CONFIG
    assert manifest["contract"] == "tiny-llama-study.v1"
    assert manifest["model_id"] == MODEL_ID
    assert manifest["profile_id"] == profile()["profile_id"]
    assert hashlib.sha256(raw).hexdigest()
    with (MANIFEST_PATH.parent / manifest["weights"]["file"]).open("rb") as stream:
        weights = stream.read()
    assert len(weights) == manifest["weights"]["bytes"]
    assert hashlib.sha256(weights).hexdigest() == manifest["weights"]["sha256"]
    assert for_identity(MODEL_ID) == LLAMA_TINY
    LLAMA_TINY.validate([0, 127])
    with pytest.raises(ValueError):
        LLAMA_TINY.validate([128])
    assert CONFIG["tie_word_embeddings"] is False
    assert CONFIG["num_attention_heads"] == 4
    assert CONFIG["num_key_value_heads"] == 2
    assert CONFIG["head_dim"] == 16
    assert CONFIG["max_position_embeddings"] >= 272


@pytest.mark.parametrize("length", [1, 16, 63, 64, 127, 128, 255, 256])
def test_clean_full_agreement(torch_model, numpy_model, length):
    ids = tokens(length)
    torch_logits, torch_cache = torch_model.full(ids)
    numpy_logits, numpy_cache = numpy_model.full(ids)
    assert torch_cache.length == numpy_cache.length == length
    assert all(pair[0].shape == (1, 2, length, 16) for pair in torch_cache.layers)
    assert all(pair[0].shape == (1, 2, length, 16) for pair in numpy_cache.layers)
    result = compare(torch_logits.numpy(), numpy_logits, tolerance=1e-4, kl_limit=1e-7)
    assert result["verdict"] == "qualified", result


@pytest.mark.parametrize("length", [3, 63, 128])
def test_bidirectional_cache_import(torch_model, numpy_model, length):
    prefix = tokens(length)
    tail = tokens(2, start=5)
    torch_logits, torch_cache = torch_model.full(prefix)
    numpy_logits, numpy_cache = numpy_model.full(prefix)

    torch_step, torch_extended = torch_model.step(tail[0], numpy_cache)
    numpy_step, numpy_extended = numpy_model.step(tail[0], torch_cache)
    reference_torch, _ = torch_model.full(prefix + [tail[0]])
    reference_numpy, _ = numpy_model.full(prefix + [tail[0]])
    for observed, reference in ((torch_step.numpy(), reference_torch[-1].numpy()),
                                (numpy_step, reference_numpy[-1])):
        result = compare(observed, reference, tolerance=1e-4, kl_limit=1e-7)
        assert result["verdict"] == "qualified", result
    assert torch_extended.length == numpy_extended.length == length + 1

    torch_second, _ = torch_model.step(tail[1], numpy_extended)
    numpy_second, _ = numpy_model.step(tail[1], torch_extended)
    reference_torch, _ = torch_model.full(prefix + tail)
    reference_numpy, _ = numpy_model.full(prefix + tail)
    assert compare(torch_second.numpy(), reference_torch[-1].numpy(),
                   tolerance=1e-4, kl_limit=1e-7)["verdict"] == "qualified"
    assert compare(numpy_second, reference_numpy[-1],
                   tolerance=1e-4, kl_limit=1e-7)["verdict"] == "qualified"


def test_layout_transform_and_wrong_axis_rejected(torch_model):
    _, cache = torch_model.full(tokens(17))
    transformed = transform_cache(cache, "BHTD", "BTHD")
    assert transformed.layers[0][0].shape == (1, 17, 2, 16)
    restored = transform_cache(transformed, "BTHD", "BHTD")
    assert all(np.array_equal(left, right)
               for pair_left, pair_right in zip(layers(restored), layers(cache))
               for left, right in zip(pair_left, pair_right))
    with pytest.raises(ValueError, match="Unsupported cache layout"):
        transform_cache(cache, "HBTD", "BHTD")
    with pytest.raises(ValueError, match="Invalid tiny Llama cache geometry"):
        torch_model.step(1, transformed)


def test_gqa_head_group_fault_is_detected(numpy_model):
    prefix = tokens(33)
    tail = tokens(1, start=7)[0]
    _, cache = numpy_model.full(prefix)
    clean = numpy_model.full(prefix + [tail])[0][-1]
    faulty_layers = []
    for key, value in cache.layers:
        faulty_layers.append((np.ascontiguousarray(key[:, ::-1]), value))
    faulty = Cache(tuple(faulty_layers), cache.length)
    observed = numpy_model.step(tail, faulty)[0]
    result = compare(observed, clean, tolerance=1e-6, kl_limit=1e-10)
    assert result["verdict"] == "rejected"
    assert result["reason"] == "E_NUMERIC"


def test_rope_and_position_faults_are_detected(numpy_model):
    prefix = tokens(31)
    tail = tokens(1, start=9)[0]
    _, cache = numpy_model.full(prefix)
    clean = numpy_model.full(prefix + [tail])[0][-1]
    affected = []
    for key, value in cache.layers:
        swapped = np.concatenate((key[..., 8:], key[..., :8]), axis=-1)
        affected.append((np.ascontiguousarray(swapped), value))
    rope_fault = numpy_model.step(tail, Cache(tuple(affected), cache.length))[0]
    assert compare(rope_fault, clean, tolerance=1e-6, kl_limit=1e-10)["verdict"] == "rejected"

    _, shifted = numpy_model.full(prefix[1:] + prefix[:1])
    position_fault = numpy_model.step(tail, shifted)[0]
    assert compare(position_fault, clean, tolerance=1e-6, kl_limit=1e-10)["verdict"] == "rejected"


def test_cache_ownership_errors_and_immutable_readback(numpy_model, tmp_path):
    prefix = tokens(19)
    _, cache = numpy_model.full(prefix)
    before = cache_digest(cache)
    logits, extended = numpy_model.step(3, cache)
    assert cache_digest(cache) == before
    assert extended.length == cache.length + 1
    assert logits.shape == (128,)

    with pytest.raises(ValueError, match="Invalid bounded explicit"):
        numpy_model.full([128])
    with pytest.raises(ValueError, match="Invalid bounded explicit"):
        numpy_model.full([])
    with pytest.raises(ValueError, match="Invalid tiny Llama cache geometry"):
        numpy_model.step(1, Cache(tuple((key[:, :, :-1], value[:, :, :-1])
                                        for key, value in cache.layers), cache.length))
    with pytest.raises(ValueError, match="Expected FP32 cache entries"):
        numpy_model.step(1, Cache(tuple((key.astype(np.float64), value)
                                        for key, value in cache.layers), cache.length))
    with pytest.raises(ValueError, match="Nonfinite cache entry"):
        first_key, first_value = cache.layers[0]
        broken = np.array(first_key, copy=True)
        broken[0, 0, 0, 0] = np.nan
        numpy_model.step(1, Cache(((broken, first_value),) + cache.layers[1:],
                                  cache.length))

    record = {"profile": profile()["profile_id"], "case": "dev.000",
              "metrics": {"max_centered_error": 1e-7, "kl": 1e-15, "top1_equal": True}}
    path = tmp_path / "record.json"
    record_id = write_record(path, record)
    assert read_record(path) == (record, record_id)
    with pytest.raises(FileExistsError):
        write_record(path, record)
    payload = json.loads(path.read_text())
    payload["record"]["case"] = "dev.001"
    path.write_bytes((json.dumps(payload, sort_keys=True, allow_nan=False,
                                separators=(",", ":")) + "\n").encode("utf-8"))
    with pytest.raises(ValueError):
        read_record(path)


def test_record_content_digest_and_explicit_file_id(tmp_path):
    path = tmp_path / "sealed.json"
    record_id = write_record(path, {"case": "dev.000"})
    assert read_record(path, expected_id=record_id) == ({"case": "dev.000"}, record_id)
    with pytest.raises(ValueError, match="expected ID"):
        read_record(path, expected_id="sha256:" + "0" * 64)
    payload = json.loads(path.read_bytes())
    assert payload["contract"] == "tiny-llama-record.v2"
    payload["content_digest"] = "sha256:" + "0" * 64
    path.write_bytes((json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode())
    with pytest.raises(ValueError, match="content digest"):
        read_record(path)


def test_legacy_record_requires_retained_identity_and_rejects_changed_bytes(tmp_path):
    import hashlib
    path = tmp_path / "legacy.json"
    raw = b'{"contract":"tiny-llama-record.v1","record":{"case":"dev.000"}}\n'
    expected = "sha256:" + hashlib.sha256(raw).hexdigest()
    path.write_bytes(raw)
    with pytest.raises(ValueError, match="retained expected ID"):
        read_record(path)
    assert read_record(path, expected_id=expected) == ({"case": "dev.000"}, expected)
    path.write_bytes(raw.replace(b"dev.000", b"dev.001"))
    with pytest.raises(ValueError, match="expected ID"):
        read_record(path, expected_id=expected)


@pytest.mark.parametrize("field,value", [("contract", "unknown"), ("extra", True),
                                         ("record", []), ("content_digest", None)])
def test_record_rejects_invalid_envelope(tmp_path, field, value):
    path = tmp_path / "record.json"
    write_record(path, {"case": "dev.000"})
    payload = json.loads(path.read_bytes())
    payload[field] = value
    path.write_bytes((json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode())
    with pytest.raises(ValueError):
        read_record(path)
