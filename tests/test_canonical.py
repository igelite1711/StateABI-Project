import pytest
from stateabi.canonical import canonical_bytes, digest, strict_loads


def test_canonical_order_and_known_digest():
    assert canonical_bytes({'b': 2, 'a': 1}) == b'{"a":1,"b":2}'
    assert digest({'b': 2, 'a': 1}) == 'sha256:43258cff783fe7036d8a43033f830adfc60ec037382473548ac742b888292777'


@pytest.mark.parametrize('raw', ['{"a":1,"a":2}', '{"a":NaN}', '{"a":1.2}', '{"a":null}'])
def test_reject_noncanonical_types_and_duplicates(raw):
    with pytest.raises(ValueError):
        strict_loads(raw)

@pytest.mark.parametrize('value', [2**53, -(2**53), '\ud800', {'x': [None]}, {1: 'bad'}])
def test_invalid_canonical_value(value):
    with pytest.raises(ValueError): canonical_bytes(value)


def test_unicode_encoding():
    assert canonical_bytes({'é':'雪'}) == '{"é":"雪"}'.encode('utf-8')
