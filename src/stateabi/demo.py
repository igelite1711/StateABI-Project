"""Controlled synthetic demonstration, never a deployment authorization."""
from dataclasses import replace
import torch
from .reference import TinyTransformer, Cache
from .assurance import capture, verify, cache_digest


def run_demo():
    previous_threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        model = TinyTransformer()
        prefix, continuation = [1, 5, 8, 13, 21], [3, 2, 9]
        valid = capture(model, prefix)
        damaged_layers = list(valid.cache.layers)
        k, v = damaged_layers[0]
        damaged_layers[0] = (k.clone(), v.clone() + 3.0)
        damaged = Cache(tuple(damaged_layers), valid.cache.length)
        stale = replace(valid, cache=damaged)
        coherent = replace(stale, payload_id=cache_digest(damaged))
        cases = {'valid_cache': verify(model, valid, prefix, continuation),
                 'wrong_prefix': verify(model, valid, [2, 5, 8, 13, 21], continuation),
                 'stale_digest': verify(model, stale, prefix, continuation),
                 'deliberately_modified_cache': verify(model, coherent, prefix, continuation)}
        expected = {'valid_cache': ('qualified', 'OK'), 'wrong_prefix': ('rejected', 'E_PREFIX'),
                    'stale_digest': ('rejected', 'E_INTEGRITY'),
                    'deliberately_modified_cache': ('rejected', 'E_NUMERIC')}
        return {'status': 'experimental_demo_only', 'model': 'tiny_untrained_cpu_fp32', **cases,
                'expected_outcomes_met': all((cases[k]['verdict'], cases[k]['reason']) == v for k,v in expected.items()),
                'limitations': ['trusted in-memory inputs only', 'shared model implementation', 'no production qualification', 'no DBSQ or cross-engine comparison']}
    finally:
        torch.set_num_threads(previous_threads)
