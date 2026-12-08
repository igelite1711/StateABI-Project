"""Restricted canonical JSON for metadata (not RFC 8785)."""
import hashlib
import json


def _validate(value):
    if type(value) is str:
        value.encode("utf-8", errors="strict")
        return
    if type(value) is int:
        if not -(2**53-1) <= value <= 2**53-1:
            raise ValueError("Integer outside interoperable range")
        return
    if type(value) is bool:
        return
    if type(value) is list:
        for item in value:
            _validate(item)
        return
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise ValueError("Object keys must be strings")
            _validate(key)
            _validate(item)
        return
    raise ValueError("Only strings, integers, booleans, arrays and objects are allowed")


def canonical_bytes(value) -> bytes:
    _validate(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(value) -> str:
    return "sha256:" + hashlib.sha256(canonical_bytes(value)).hexdigest()


def strict_loads(raw: str):
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError(f"Duplicate key: {k}")
            result[k] = v
        return result
    value = json.loads(raw, object_pairs_hook=pairs)
    _validate(value)
    return value
