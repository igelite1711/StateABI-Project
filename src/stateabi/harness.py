"""T06 identity-gated local diagnostics, not T07 policy/evidence reports."""
import math
import time

from .artifacts import ArtifactError, load_artifact_for_model
from .assurance import compare_continuation
from .canonical import digest
from .fingerprint import IdentityError, fingerprint_producer
from .reference import TinyTransformer


def verify_artifact(model, directory, prefix, continuation, *, tolerance, kl_limit,
                    dependency_lock=None, clean_repeat_count=2, protocol='continuation'):
    """Verify one trusted local artifact, with explicit provisional thresholds.

    For first-token-boundary, prefix is P[:-1] and continuation is [P[-1]].
    That protocol needs a separate artifact and a full prefix of at least two
    tokens. Diagnostics contain hashes/aggregates, never raw tokens or tensors.
    Caller configuration errors raise ValueError before filesystem access.
    """
    from .contracts import for_model, REFERENCE
    contract = for_model(model)
    contract.validate(prefix)
    contract.validate(continuation)
    if len(prefix) > 256 or len(continuation) > 16:
        raise ValueError('Experiment exceeds prefix/continuation bounds')
    if any(type(v) not in (int, float) or not math.isfinite(v) or v <= 0
           for v in (tolerance, kl_limit)):
        raise ValueError('Expected finite positive thresholds')
    if type(clean_repeat_count) is not int or not 2 <= clean_repeat_count <= 10:
        raise ValueError('Expected 2–10 clean repeats')
    if protocol not in ('continuation', 'first-token-boundary'):
        raise ValueError('Unsupported protocol')
    if protocol == 'first-token-boundary' and len(continuation) != 1:
        raise ValueError('First-token-boundary requires exactly one final prefix token')
    # Own the caller sequences before identity measurement or execution.
    prefix, continuation = tuple(prefix), tuple(continuation)
    start_wall, start_cpu = time.perf_counter(), time.process_time()
    report = {
        'scope': ('synthetic_artifact_reference_only' if contract == REFERENCE else
                  'pinned_gpt2_same_implementation_only'), 'protocol': protocol,
        'threshold_status': 'provisional_explicit', 'tolerance': tolerance,
        'kl_limit': kl_limit, 'clean_repeat_count': clean_repeat_count,
        'prefix_digest': digest(list(prefix)), 'prefix_length': len(prefix),
        'continuation_digest': digest(list(continuation)),
        'expected_steps': len(continuation), 'compared_steps': 0, 'cached_steps': 0,
        'clean_runs': 0, 'clean_controls_valid': False, 'first_failing_step': None,
        'candidate_full_calls': 0, 'candidate_step_calls': 0,
        'identity_checked': False, 'identity_stable': False, 'import_proven': False,
    }

    def finish(verdict, reason):
        return {**report, 'verdict': verdict, 'reason': reason,
                'wall_seconds': time.perf_counter() - start_wall,
                'cpu_seconds': time.process_time() - start_cpu}

    try:
        artifact = load_artifact_for_model(directory, model, prefix, dependency_lock=dependency_lock)
    except IdentityError as error:
        return finish(error.verdict, error.code)
    except ArtifactError as error:
        return finish('rejected', error.code)
    except OSError:
        return finish('inconclusive', 'E_IO')
    except ValueError as error:
        # T04 wraps file errors; preserve their operational nature without
        # parsing exception text or printing paths, tokens or payload contents.
        if isinstance(error.__cause__, OSError):
            return finish('inconclusive', 'E_IO')
        return finish('rejected', 'E_SCHEMA')
    report.update(identity_checked=True, manifest_id=artifact.manifest.manifest_id,
                  producer_fingerprint_id=artifact.producer.fingerprint_id,
                  candidate_fingerprint_id=artifact.producer.fingerprint_id)
    report.update(compare_continuation(model, artifact.cache, prefix, continuation,
                                      tolerance=tolerance, kl_limit=kl_limit,
                                      clean_repeat_count=clean_repeat_count, prove_reuse=True))
    try:
        after = fingerprint_producer(model, dependency_lock=dependency_lock)
    except IdentityError:
        return finish('inconclusive', 'E_DEP_UNKNOWN')
    if after != artifact.producer:
        return finish('inconclusive', 'E_DEP_UNKNOWN')
    report['identity_stable'] = True
    return finish(report['verdict'], report['reason'])
