"""Operator-recorded review effort for T10 campaign cost accounting.

These records are operator declarations, not program-measured time. Only a
digest of the notes is retained; notes stay local to the operator. A record
does not authenticate the operator or prove that the declared time is accurate.
"""
from datetime import datetime, timezone
import argparse
import json
import os
import re
from pathlib import Path

from .canonical import canonical_bytes, digest, strict_loads
from .reproduce import _read

VERSION = 'operator-review-record.v1'
ARMS = ('full', 'selected')
STAMP = re.compile(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z')


def _now(now):
    return datetime.now(timezone.utc) if now is None else now


def _stamp(value):
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValueError('Review clock must be timezone-aware')
    return value.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _parse(value):
    if type(value) is not str or not STAMP.fullmatch(value):
        raise ValueError('Invalid review timestamp')
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def _arm(arm):
    if arm not in ARMS:
        raise ValueError('Review arm must be full or selected')
    return arm


def _label(label):
    if type(label) is not str or len(label) > 128:
        raise ValueError('Review label must be a string of at most 128 characters')
    return label


def start(arm, *, label='', now=None):
    """Begin an operator review session; no duration has been declared yet."""
    return {'version': VERSION, 'arm': _arm(arm), 'label': _label(label),
            'started_utc': _stamp(_now(now)), 'status': 'open'}


def finish(record, *, notes='', now=None):
    """Complete a review session using the recorded start and current clock."""
    record = validate_open(record)
    ended = _now(now)
    started = _parse(record['started_utc'])
    if ended.astimezone(timezone.utc) < started:
        raise ValueError('Review end precedes its start')
    duration_ns = int((ended.astimezone(timezone.utc) - started).total_seconds()) * 1000000000
    if type(notes) is not str or len(notes) > 4096:
        raise ValueError('Review notes must be at most 4096 characters')
    body = {'version': VERSION, 'arm': record['arm'], 'label': record['label'],
            'started_utc': record['started_utc'], 'ended_utc': _stamp(ended),
            'duration_ns': duration_ns, 'notes_digest': digest(notes), 'status': 'complete'}
    return validate(body)


def validate_open(value):
    if type(value) is not dict or set(value) != {'version', 'arm', 'label', 'started_utc', 'status'}:
        raise ValueError('Invalid open review record fields')
    if value['version'] != VERSION or value['status'] != 'open':
        raise ValueError('Unsupported open review record')
    _arm(value['arm'])
    _label(value['label'])
    _parse(value['started_utc'])
    return dict(value)


def validate(value):
    """Validate a completed record and return an owned canonical copy."""
    if type(value) is not dict or set(value) != {'version', 'arm', 'label', 'started_utc',
                                                 'ended_utc', 'duration_ns', 'notes_digest', 'status'}:
        raise ValueError('Invalid completed review record fields')
    if value['version'] != VERSION or value['status'] != 'complete':
        raise ValueError('Unsupported completed review record')
    _arm(value['arm'])
    _label(value['label'])
    started, ended = _parse(value['started_utc']), _parse(value['ended_utc'])
    if ended < started:
        raise ValueError('Review end precedes its start')
    if type(value['duration_ns']) is not int or value['duration_ns'] < 0:
        raise ValueError('Invalid review duration')
    expected = int((ended - started).total_seconds()) * 1000000000
    if value['duration_ns'] != expected:
        raise ValueError('Review duration differs from its timestamps')
    if type(value['notes_digest']) is not str or not re.fullmatch(r'sha256:[0-9a-f]{64}', value['notes_digest']):
        raise ValueError('Invalid review notes digest')
    return strict_loads(canonical_bytes(value).decode('utf-8'))


def load_open(path):
    return validate_open(strict_loads(_read(path, 1024 * 1024).decode('utf-8')))


def load(path):
    return validate(strict_loads(_read(path, 1024 * 1024).decode('utf-8')))


def _write(path, value):
    path = Path(path).absolute()
    if path.parent.resolve() != path.parent:
        raise ValueError('Review output parent must not be redirected')
    raw = canonical_bytes(value)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    begin = commands.add_parser('start', help='Write a new open review record')
    begin.add_argument('--arm', choices=ARMS, required=True)
    begin.add_argument('--label', default='')
    begin.add_argument('--out', required=True, type=Path)
    end = commands.add_parser('finish', help='Complete an open record and write a new record')
    end.add_argument('--record', required=True, type=Path)
    end.add_argument('--notes', default='')
    end.add_argument('--out', required=True, type=Path)
    show = commands.add_parser('show', help='Validate and print a completed record')
    show.add_argument('--record', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'start':
            _write(args.out, start(args.arm, label=args.label))
            print('review started; keep the start record until it is finished')
            return 0
        if args.command == 'finish':
            completed = finish(load_open(args.record), notes=args.notes)
            _write(args.out, completed)
            print(json.dumps(completed, indent=2, allow_nan=False))
            return 0
        print(json.dumps(load(args.record), indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f'Review record failed: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
