"""Slow independent scalar forward formula for the default tiny reference.

Uses Python binary64 arithmetic and math.erf, not Block/full/step or torch
operators. Shared weights and the mathematical architecture remain dependencies;
this is an additional diagnostic oracle, not an independent production engine.
"""
import math


def linear(x, weight, bias):
    return [math.fsum(a * b for a, b in zip(row, x)) + offset
            for row, offset in zip(weight, bias)]


def norm(x, weight, bias):
    mean = math.fsum(x) / len(x)
    variance = math.fsum((v - mean) ** 2 for v in x) / len(x)
    scale = 1 / math.sqrt(variance + 1e-5)
    return [(v - mean) * scale * w + b for v, w, b in zip(x, weight, bias)]


def snapshot(model):
    """Own finite CPU FP32 parameters; refuse nondefault architecture/settings."""
    from .fingerprint import _model_configuration
    configuration = _model_configuration(model)
    for module in configuration['modules'].values():
        if module['type'] == 'LayerNorm' and (module['eps'] != float(1e-5).hex()
                                             or not module['affine'] or not module['bias']):
            raise ValueError('Scalar reference supports default normalization only')
        if module['type'] == 'Linear' and not module['bias']:
            raise ValueError('Scalar reference requires default biases')
        if module['type'] == 'GELU' and module['approximate'] != 'none':
            raise ValueError('Scalar reference requires exact GELU')
    return {name: tensor.detach().tolist() for name, tensor in model.state_dict().items()}


def full(weights, tokens):
    """Full causal logits for 1–272 explicit IDs. No cached implementation reused."""
    if not isinstance(tokens, (list, tuple)) or not 1 <= len(tokens) <= 272 or any(
            type(t) is not int or not 0 <= t < 64 for t in tokens):
        raise ValueError('Invalid scalar reference token sequence')
    # Weights are an internal snapshot, not an untrusted serialization format.
    def affine(x, name):
        return linear(x, weights[name + '.weight'], weights[name + '.bias'])

    def normalize(x, name):
        return norm(x, weights[name + '.weight'], weights[name + '.bias'])

    xs = [[a + b for a, b in zip(weights['tokens.weight'][token], weights['positions.weight'][pos])]
          for pos, token in enumerate(tokens)]
    for layer in range(2):
        root = f'blocks.{layer}'
        qkv = [affine(normalize(x, root + '.norm'), root + '.qkv') for x in xs]
        output = []
        for position, x in enumerate(xs):
            joined = []
            for head in range(2):
                offset = head * 16
                query = qkv[position][offset:offset + 16]
                scores = [math.fsum(query[d] * row[32 + offset + d] for d in range(16)) / 4
                          for row in qkv[:position + 1]]
                largest = max(scores)
                exps = [math.exp(s - largest) for s in scores]
                total = math.fsum(exps)
                joined.extend(math.fsum(e / total * row[64 + offset + d]
                                        for e, row in zip(exps, qkv)) for d in range(16))
            residual = [a + b for a, b in zip(x, affine(joined, root + '.proj'))]
            hidden = affine(normalize(residual, root + '.ff.0'), root + '.ff.1')
            activated = [v * 0.5 * (1 + math.erf(v / math.sqrt(2))) for v in hidden]
            output.append([a + b for a, b in zip(residual, affine(activated, root + '.ff.3'))])
        xs = output
    return [affine(normalize(x, 'output.0'), 'output.1') for x in xs]


def _metrics(reference, candidate):
    """Independent binary64 metric oracle for verifier regression tests."""
    if not reference or len(reference) != len(candidate) or any(
            type(v) not in (int, float) or not math.isfinite(v) for v in [*reference, *candidate]):
        raise ValueError('Expected equal nonempty finite vectors')
    a, b = list(reference), list(candidate)
    ma, mb = math.fsum(a) / len(a), math.fsum(b) / len(b)
    def log_prob(x):
        peak = max(x)
        shifted = [v - peak for v in x]
        z = math.log(math.fsum(math.exp(v) for v in shifted))
        return [v - z for v in shifted]
    la, lb = log_prob(a), log_prob(b)
    kl = math.fsum(math.exp(x) * (x - y) for x, y in zip(la, lb))
    if not math.isfinite(kl) or kl < -1e-12:
        raise ValueError('Invalid scalar KL')
    return {'max_raw_error': max(abs(x - y) for x, y in zip(a, b)),
            'max_centered_error': max(abs((x - ma) - (y - mb)) for x, y in zip(a, b)),
            'kl': max(0.0, kl), 'top1_equal': a.index(max(a)) == b.index(max(b))}


def metrics(reference, candidate):
    """Reject arithmetic overflow as well as nonfinite inputs."""
    try:
        result = _metrics(reference, candidate)
    except (OverflowError, ZeroDivisionError) as error:
        raise ValueError('Scalar metric arithmetic overflow') from error
    if any(not math.isfinite(result[k]) for k in ('max_raw_error', 'max_centered_error', 'kl')):
        raise ValueError('Nonfinite scalar metric')
    return result
