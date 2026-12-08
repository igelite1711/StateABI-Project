"""Operator review records are declarations with closed local validation."""
from datetime import datetime, timedelta, timezone

import pytest

from stateabi import review
from stateabi.canonical import digest

UTC = timezone.utc
START = datetime(2026, 12, 8, 10, 0, 0, tzinfo=UTC)


def completed(arm='full', seconds=125):
    record = review.start(arm, label='manual full-arm review', now=START)
    return review.finish(record, notes='local notes', now=START + timedelta(seconds=seconds))


def test_completed_record_binds_declared_duration_and_notes_digest():
    value = completed()
    assert value['duration_ns'] == 125000000000
    assert value['notes_digest'] == digest('local notes')
    assert value['status'] == 'complete'
    assert review.validate(value) == value


def test_open_and_completed_states_are_not_interchangeable():
    open_record = review.start('selected', now=START)
    with pytest.raises(ValueError):
        review.validate(open_record)
    with pytest.raises(ValueError):
        review.validate_open(completed('selected'))
    with pytest.raises(ValueError):
        review.finish(completed(), now=START + timedelta(seconds=999))
    with pytest.raises(ValueError):
        review.finish(open_record, now=START - timedelta(seconds=1))


@pytest.mark.parametrize('mutate', [
    lambda d: d.update(duration_ns=d['duration_ns'] + 1),
    lambda d: d.update(ended_utc='2026-12-08T10:02:04Z'),
    lambda d: d.update(arm='other'),
    lambda d: d.update(label='x' * 129),
    lambda d: d.update(status='open'),
    lambda d: d.update(notes_digest='not-a-digest'),
    lambda d: d.pop('duration_ns'),
])
def test_tampered_completed_record_is_rejected(mutate):
    value = completed()
    mutate(value)
    with pytest.raises(ValueError):
        review.validate(value)


def test_naive_or_subsecond_clock_declarations_are_closed():
    with pytest.raises(ValueError):
        review.start('full', now=datetime(2026, 12, 8, 10, 0, 0))
    value = review.start('full', now=START)
    result = review.finish(value, now=START + timedelta(microseconds=999999))
    assert result['duration_ns'] == 0
    assert result['ended_utc'] == '2026-12-08T10:00:00Z'


def test_file_lifecycle_and_cli_finish_accept_an_open_record(tmp_path, capsys):
    opened, finished, shown = (tmp_path / name for name in
                               ('open.json', 'complete.json', 'copy.json'))
    assert review.main(['start', '--arm', 'selected', '--label', 'trial',
                        '--out', str(opened)]) == 0
    assert review.load_open(opened)['status'] == 'open'
    assert review.main(['finish', '--record', str(opened), '--notes', 'reviewed',
                        '--out', str(finished)]) == 0
    value = review.load(finished)
    assert value['arm'] == 'selected'
    assert review.main(['show', '--record', str(finished)]) == 0
    assert 'complete' in capsys.readouterr().out
    with pytest.raises(SystemExit):
        review.main(['finish', '--record', str(opened), '--out', str(opened)])
    with pytest.raises(SystemExit):
        review.main(['show', '--record', str(tmp_path / 'absent.json')])


def test_finish_creates_once_and_never_rewrites_a_record(tmp_path):
    source = tmp_path / 'open.json'
    target = tmp_path / 'done.json'
    source.write_bytes(review.canonical_bytes(review.start('full')))
    review.main(['finish', '--record', str(source), '--out', str(target)])
    with pytest.raises(SystemExit):
        review.main(['finish', '--record', str(source), '--out', str(target)])
