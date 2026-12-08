"""Tiny deterministic CPU transformer with separate full and cached paths.

Synthetic, untrained model. All cache state is in memory. No external input
loading, production compatibility claims or external model downloads.
"""
from dataclasses import dataclass
import torch
from torch import nn


@dataclass(frozen=True)
class Cache:
    layers: tuple[tuple[torch.Tensor, torch.Tensor], ...]
    length: int


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm = nn.LayerNorm(32)
        self.qkv = nn.Linear(32, 96)
        self.proj = nn.Linear(32, 32)
        self.ff = nn.Sequential(nn.LayerNorm(32), nn.Linear(32, 64), nn.GELU(), nn.Linear(64, 32))

    def split(self, x):
        b, t, _ = x.shape
        return tuple(z.reshape(b, t, 2, 16).transpose(1, 2) for z in self.qkv(self.norm(x)).chunk(3, dim=-1))

    def finish(self, x, attention):
        b, _, t, _ = attention.shape
        x = x + self.proj(attention.transpose(1, 2).reshape(b, t, 32))
        return x + self.ff(x)

    def full(self, x):
        q, k, v = self.split(x)
        n = x.shape[1]
        scores = (q @ k.transpose(-1, -2)) / 4.0
        mask = torch.ones(n, n, dtype=torch.bool, device="cpu").triu(1)
        scores = scores.masked_fill(mask, float('-inf'))
        return self.finish(x, scores.softmax(-1) @ v), (k, v)

    def step(self, x, previous):
        q, k, v = self.split(x)
        if previous is not None:
            k = torch.cat((previous[0], k), dim=2)
            v = torch.cat((previous[1], v), dim=2)
        # Independent attention expression for the single newest query.
        scores = torch.einsum('bhqd,bhkd->bhqk', q, k) * 0.25
        result = torch.einsum('bhqk,bhkd->bhqd', scores.softmax(-1), v)
        return self.finish(x, result), (k, v)


class TinyTransformer(nn.Module):
    def __init__(self, seed=42):
        super().__init__()
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(seed)
            self.tokens = nn.Embedding(64, 32)
            self.positions = nn.Embedding(272, 32)
            self.blocks = nn.ModuleList([Block(), Block()])
            self.output = nn.Sequential(nn.LayerNorm(32), nn.Linear(32, 64))
        self.cpu().float().eval()
        self._full_calls = 0
        self._step_calls = 0

    def execution_counts(self):
        """Local instrumentation, excluded from weights/configuration identity."""
        return self._full_calls, self._step_calls

    @staticmethod
    def _validate(ids):
        if not isinstance(ids, (tuple, list)) or not 1 <= len(ids) <= 272:
            raise ValueError('Expected 1–272 token IDs')
        if any(type(i) is not int or not 0 <= i < 64 for i in ids):
            raise ValueError('Invalid token ID')

    @torch.inference_mode()
    def full(self, ids):
        self._full_calls += 1
        self._validate(ids)
        x = self.tokens(torch.tensor([ids], device="cpu", dtype=torch.long)) + self.positions(torch.arange(len(ids), device="cpu")[None, :])
        layers = []
        for block in self.blocks:
            x, kv = block.full(x)
            layers.append(kv)
        return self.output(x)[0], Cache(tuple(layers), len(ids))

    @torch.inference_mode()
    def step(self, token, cache=None):
        self._step_calls += 1
        self._validate([token])
        if cache is not None and (not isinstance(cache, Cache) or type(cache.length) is not int):
            raise ValueError("Invalid cache object or length")
        pos = 0 if cache is None else cache.length
        if not 0 <= pos < 272:
            raise ValueError('Invalid position')
        if cache is not None:
            if type(cache.layers) is not tuple or len(cache.layers) != 2 or pos == 0:
                raise ValueError('Invalid cache geometry')
            for pair in cache.layers:
                if type(pair) is not tuple or len(pair) != 2 or any(
                    not isinstance(t, torch.Tensor) or t.layout != torch.strided
                    or t.shape != (1, 2, pos, 16) or t.dtype != torch.float32
                    or t.device.type != 'cpu' or not bool(torch.isfinite(t).all())
                    for t in pair
                ):
                    raise ValueError('Invalid cache tensor')
        x = self.tokens(torch.tensor([[token]], device="cpu", dtype=torch.long)) + self.positions(torch.tensor([[pos]], device="cpu", dtype=torch.long))
        layers = []
        for i, block in enumerate(self.blocks):
            x, kv = block.step(x, None if cache is None else cache.layers[i])
            layers.append(kv)
        return self.output(x)[0, 0], Cache(tuple(layers), pos + 1)
