"""Create-once, atomically committed local report directories; not signed storage."""
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field

from .artifacts import _fsync_directory, _read_bounded, _write_bytes
from .canonical import canonical_bytes, strict_loads
from .evidence import Observation, RunContext, aggregate
from .policy import validate_policy
from .schemas import AggregateReport, Policy, StrictModel, canonical_model_bytes, load_canonical_model, _as_tuple

MAX_REPORT_FILE = 8 * 1024 * 1024
FILES = ('policy.json', 'context.json', 'observations.json', 'report.json')
MARKER = 'COMPLETE.json'
STAGING_PREFIX = '.stateabi-report-'


class Observations(StrictModel):
    schema_version: Literal['0.1']
    items: Annotated[tuple[Observation, ...], BeforeValidator(_as_tuple), Field(max_length=256)]


@dataclass(frozen=True)
class ReportBundle:
    policy: Policy
    context: RunContext
    observations: tuple[Observation, ...]
    report: AggregateReport


def _validated(bundle):
    policy = validate_policy(bundle.policy)
    context = RunContext.model_validate(bundle.context.model_dump(mode='json'))
    observations = Observations.model_validate({'schema_version': '0.1',
        'items': [o.model_dump(mode='json') for o in bundle.observations]}).items
    report = AggregateReport.model_validate(bundle.report.model_dump(mode='json'))
    if aggregate(policy, context, observations) != report:
        raise ValueError('Report does not equal evaluated evidence')
    return ReportBundle(policy, context, observations, report)


def write_report(directory, bundle):
    """Never overwrite; completion marker and contents become visible together.

    A cooperative exclusive lock prevents two writers racing for one name.
    Abrupt termination can leave a hidden staging directory/lock, not a committed
    report. Trusted parents required; do not use on hostile/shared storage.
    """
    bundle = _validated(bundle)
    destination = Path(directory).absolute()
    if destination.name.startswith('.'):
        raise ValueError('Report destination must not be hidden/staging')
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Report destination already exists')
    if destination.parent.resolve() != destination.parent:
        raise ValueError('Report parent must not be redirected')
    payloads = dict(zip(FILES, (canonical_model_bytes(bundle.policy), canonical_model_bytes(bundle.context),
        canonical_model_bytes(Observations(schema_version='0.1', items=bundle.observations)),
        canonical_model_bytes(bundle.report))))
    if any(len(raw) > MAX_REPORT_FILE for raw in payloads.values()):
        raise ValueError('Report file exceeds its bound')
    destination.parent.mkdir(parents=True, exist_ok=True)
    lock = destination.parent / ('.' + destination.name + '.lock')
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    staging = None
    try:
        os.close(descriptor)
        if destination.exists() or destination.is_symlink():
            raise FileExistsError('Report destination already exists')
        staging = Path(tempfile.mkdtemp(prefix=STAGING_PREFIX, dir=destination.parent))
        for name, raw in payloads.items():
            _write_bytes(staging / name, raw)
        marker = {'schema_version': '0.1', 'report_id': bundle.report.report_id,
                  'files': {name: 'sha256:' + hashlib.sha256(raw).hexdigest() for name, raw in payloads.items()}}
        _write_bytes(staging / MARKER, canonical_bytes(marker))
        _fsync_directory(staging)
        os.rename(staging, destination)
        _fsync_directory(destination.parent)
        return destination
    finally:
        if staging is not None and staging.exists():
            shutil.rmtree(staging)
        lock.unlink()


def load_report(directory, *, expected_scope=None):
    """Validate complete bytes, IDs and semantics. Optional scope forbids stale use.

    Without expected_scope this reads a historical report, not present-day
    qualification. Disk fingerprints are not remeasured by this reader.
    """
    root = Path(directory).absolute()
    if root.name.startswith('.') or root.resolve() != root or not root.is_dir():
        raise ValueError('Expected a committed, unredirected report directory')
    if {p.name for p in root.iterdir()} != {*FILES, MARKER}:
        raise ValueError('Report is incomplete or contains unexpected files')
    marker = strict_loads(_read_bounded(root / MARKER, 16384).decode('utf-8'))
    if (not isinstance(marker, dict) or set(marker) != {'schema_version', 'report_id', 'files'} or marker['schema_version'] != '0.1'
            or not isinstance(marker['files'], dict) or set(marker['files']) != set(FILES)):
        raise ValueError('Invalid report completion marker')
    payloads = {name: _read_bounded(root / name, MAX_REPORT_FILE) for name in FILES}
    for name, raw in payloads.items():
        if 'sha256:' + hashlib.sha256(raw).hexdigest() != marker['files'][name]:
            raise ValueError('Report content digest mismatch')
    bundle = _validated(ReportBundle(
        load_canonical_model(Policy, payloads['policy.json']),
        load_canonical_model(RunContext, payloads['context.json']),
        load_canonical_model(Observations, payloads['observations.json']).items,
        load_canonical_model(AggregateReport, payloads['report.json'])))
    if marker['report_id'] != bundle.report.report_id:
        raise ValueError('Completion marker report ID mismatch')
    if expected_scope is not None and bundle.report.scope != expected_scope:
        raise ValueError('Report does not match the requested qualification scope')
    return bundle
