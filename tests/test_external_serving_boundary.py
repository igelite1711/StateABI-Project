"""Synthetic intake fixtures only; these are not a production cross-engine run."""
import hashlib
import pytest
import torch
from safetensors.torch import save

from stateabi.external_serving import inspect_exchange
from stateabi.policy import Case
from stateabi.reference import TinyTransformer
from stateabi.study import make_policy
from stateabi.workflow_io import write_record


def exchange(tmp_path, fault=None):
    case = Case(schema_version='0.1', test_id='intake.case', prefix=(1, 3, 5),
                continuation=(2, 4), protocol='continuation')
    policy = make_policy([case], '0.0001', '0.0000001')
    model = TinyTransformer(42)
    clean = torch.stack([model.full(case.prefix+case.continuation[:i])[0][-1]
                         for i in range(1, len(case.continuation)+1)])
    tensors = {**{f'clean.{i}': clean.clone() for i in range(policy.clean_repeat_count)},
               'restored': clean.clone()}
    if fault == 'numeric': tensors['restored'][0, 0] += 20
    if fault == 'unstable-clean': tensors['clean.1'][0, 0] += 1
    if fault == 'missing-clean': tensors.pop('clean.1')
    if fault == 'nonfinite': tensors['restored'][0, 0] = float('nan')
    raw = save(tensors)
    (tmp_path/'logits.safetensors').write_bytes(raw)
    adapter = 'sha256:'+'a'*64
    pin = 'synthetic-intake-fixture-only'
    record = {'version': 'external-serving-observation.v1', 'engine_pin': pin,
              'adapter_digest': adapter, 'case': case.descriptor().model_dump(mode='json'),
              'policy_id': policy.policy_id, 'producer_process_id': 'synthetic-producer',
              'consumer_process_id': 'synthetic-consumer', 'logits_sha256': hashlib.sha256(raw).hexdigest(),
              'cache_use': {'imported_prefix_tokens': 3, 'prefill_tokens': 0, 'decode_tokens': 2,
                            'prefix_preserved': True, 'cache_growth_tokens': 2}}
    if fault == 'fallback': record['cache_use']['prefill_tokens'] = 3
    if fault == 'partial-import': record['cache_use']['imported_prefix_tokens'] = 2
    if fault == 'bool-counter': record['cache_use']['decode_tokens'] = True
    if fault == 'same-process': record['consumer_process_id'] = record['producer_process_id']
    if fault == 'wrong-policy': record['policy_id'] = 'sha256:'+'b'*64
    if fault == 'payload-changed': (tmp_path/'logits.safetensors').write_bytes(raw+b'changed')
    write_record(tmp_path/'observation', record)
    return inspect_exchange(tmp_path, case, policy, engine_pin=pin, adapter_digest=adapter)


def test_consistent_claimed_observations_still_have_no_qualification_authority(tmp_path):
    result = exchange(tmp_path)
    assert result['status'] == 'numerically-consistent'
    assert result['engine_claims_authenticated'] is False
    assert result['cache_import_independently_observed'] is False
    assert result['qualification_authority'] is False


def test_fresh_digest_does_not_hide_numerical_corruption(tmp_path):
    result = exchange(tmp_path, 'numeric')
    assert result['status'] == 'rejected' and not result['qualification_authority']


def test_unstable_controls_cannot_validate_import(tmp_path):
    result = exchange(tmp_path, 'unstable-clean')
    assert result['status'] == 'inconclusive' and result['reason'] == 'E_CLEAN_UNSTABLE'


@pytest.mark.parametrize('fault', ['missing-clean', 'nonfinite', 'fallback', 'partial-import',
    'bool-counter', 'same-process', 'wrong-policy', 'payload-changed'])
def test_incomplete_or_wrong_scope_exchange_is_refused(tmp_path, fault):
    with pytest.raises(ValueError):
        exchange(tmp_path, fault)
