"""Versioned, content-addressed policies for the synthetic reference suite."""
import math
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, model_validator

from .artifacts import _read_bounded
from .canonical import digest
from .reference import TinyTransformer
from .schemas import Policy, StrictModel, Identifier, Digest, load_canonical_model, _as_tuple

TRANSFORM = 'identity.v1'
TEST_DEFINITION = digest({'version': 'reference-continuation.v1',
                          'controls': 'all-clean-before-candidate-exact-repeat',
                          'reuse': 'one-step-no-full-prefix-preserved',
                          'metrics': 'float64-centered-kl-top1'})


class Case(StrictModel):
    schema_version: Literal['0.1']
    test_id: Identifier
    prefix: Annotated[tuple[int, ...], BeforeValidator(_as_tuple), Field(min_length=1, max_length=256)]
    continuation: Annotated[tuple[int, ...], BeforeValidator(_as_tuple), Field(min_length=1, max_length=16)]
    protocol: Literal['continuation', 'first-token-boundary']
    model_contract: Literal['reference.v1', 'gpt2.v1'] = 'reference.v1'

    @model_validator(mode='after')
    def validate_tokens(self):
        from .contracts import REFERENCE, GPT2
        contract = REFERENCE if self.model_contract == 'reference.v1' else GPT2
        contract.validate(self.prefix)
        contract.validate(self.continuation)
        if self.protocol == 'first-token-boundary' and len(self.continuation) != 1:
            raise ValueError('Boundary protocol requires one final prefix token')
        return self

    def descriptor(self):
        return CaseDescriptor(test_id=self.test_id, prefix_digest=digest(list(self.prefix)),
                              prefix_length=len(self.prefix), continuation_digest=digest(list(self.continuation)),
                              steps=len(self.continuation), protocol=self.protocol)


class CaseDescriptor(StrictModel):
    test_id: Identifier
    prefix_digest: Digest
    prefix_length: int = Field(ge=1, le=256)
    continuation_digest: Digest
    steps: int = Field(ge=1, le=16)
    protocol: Literal['continuation', 'first-token-boundary']

    @model_validator(mode='after')
    def boundary(self):
        if self.protocol == 'first-token-boundary' and self.steps != 1:
            raise ValueError('Invalid boundary descriptor')
        return self


def suite_digest(descriptors):
    items = [CaseDescriptor.model_validate(d.model_dump(mode='json')) for d in descriptors]
    if not 1 <= len(items) <= 256 or len({d.test_id for d in items}) != len(items):
        raise ValueError('Expected 1–256 distinct suite cases')
    return digest({'definition': TEST_DEFINITION,
                   'cases': [d.model_dump(mode='json') for d in sorted(items, key=lambda d: d.test_id)]})


def validate_policy(policy):
    policy = Policy.model_validate(policy.model_dump(mode='json'))
    if policy.supported_transformations != (TRANSFORM,):
        raise ValueError('Only the identity.v1 transform is implemented')
    for value in (policy.centered_max_error, policy.max_kl):
        if len(value) > 128 or not math.isfinite(float(value)) or float(value) <= 0:
            raise ValueError('Threshold cannot be represented by the reference harness')
    return policy


def load_policy(path):
    from pathlib import Path
    return validate_policy(load_canonical_model(Policy, _read_bounded(Path(path), 1024 * 1024)))


def load_case(path):
    from pathlib import Path
    return load_canonical_model(Case, _read_bounded(Path(path), 1024 * 1024))


def metrics_pass(policy, metrics):
    return (Decimal(metrics.max_centered_error) <= Decimal(policy.centered_max_error)
            and Decimal(metrics.kl) <= Decimal(policy.max_kl) and metrics.top1_equal)


def decimal_string(value):
    """Preserve the measured binary float exactly when sealing decimal metrics."""
    if not math.isfinite(value) or value < 0:
        raise ValueError('Expected a finite nonnegative measurement')
    text = format(Decimal.from_float(float(value)), 'f')
    return text.rstrip('0').rstrip('.') if '.' in text else text
