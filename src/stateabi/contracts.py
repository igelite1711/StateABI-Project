"""Closed CPU adapter contracts; no caller-supplied geometry or vocabulary."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Contract:
    model_id: str
    vocabulary: int
    layers: int
    heads: int
    head_dim: int

    def validate(self, ids):
        if (not isinstance(ids, (tuple, list)) or not 1 <= len(ids) <= 272
                or any(type(t) is not int or not 0 <= t < self.vocabulary for t in ids)):
            raise ValueError('Invalid bounded explicit token IDs')


REFERENCE = Contract('stateabi.tiny-transformer.cpu-fp32.v1', 64, 2, 2, 16)
GPT2 = Contract('openai-community/gpt2', 50257, 12, 12, 64)
LLAMA_TINY = Contract('stateabi.tiny-llama.cpu-fp32.v1', 128, 2, 4, 16)


def for_identity(model_id):
    for contract in (REFERENCE, GPT2, LLAMA_TINY):
        if model_id == contract.model_id:
            return contract
    raise ValueError('Unsupported model identity')


def for_model(model):
    from .reference import TinyTransformer
    if isinstance(model, TinyTransformer):
        return REFERENCE
    from .gpt2 import PinnedGPT2
    if type(model) is PinnedGPT2:
        return GPT2
    raise ValueError('Unsupported model adapter')
