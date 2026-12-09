"""Run T10's frozen native reference campaigns; negative H2 results are retained."""
import argparse
import json
import sys


def _read_version(directory):
    from pathlib import Path
    from stateabi.canonical import strict_loads
    from stateabi.reproduce import _read
    root = Path(directory)
    marker = strict_loads(_read(root / 'COMPLETE.json', 1024 * 1024).decode('utf-8'))
    if type(marker) is not dict or type(marker.get('version')) is not str:
        raise ValueError('Campaign marker has no supported version')
    return marker['version']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--out', help='New local directory; parent must exist')
    action.add_argument('--read', help='Validate/read an existing completed campaign; no model execution')
    parser.add_argument('--version', choices=('v5', 'v6', 'v7', 'v8'), default='v5',
                        help='Frozen campaign version to execute (v5 default; v6 adds cold arm processes; v7 reuses identity measurements; v8 adds bounded validation and case-local stopping)')
    parser.add_argument('--lock', default='locks/windows-cp312-amd64.txt')
    parser.add_argument('--full-review-seconds', type=int,
                        help='Recorded one-time full-retest preparation/review time for v5; omitted means unknown')
    parser.add_argument('--selected-review-seconds', type=int,
                        help='Recorded one-time StateABI preparation/dependency-review time for v5; omitted means unknown')
    parser.add_argument('--full-review-record', type=str,
                        help='Completed v6 operator review record for the full arm')
    parser.add_argument('--selected-review-record', type=str,
                        help='Completed v6 operator review record for the selected arm')
    args = parser.parse_args()

    if args.read:
        from stateabi.selection_protocol import COLD_VERSION, V7_VERSION, V8_VERSION
        version = _read_version(args.read)
        if version == V8_VERSION:
            from stateabi.selection_cold_v8 import load_campaign_v8
            result = load_campaign_v8(args.read)
        elif version == V7_VERSION:
            from stateabi.selection_cold_v7 import load_campaign_v7
            result = load_campaign_v7(args.read)
        elif version == COLD_VERSION:
            from stateabi.selection_cold import load_campaign_v6
            result = load_campaign_v6(args.read)
        else:
            from stateabi.selection_study import load_campaign
            result = load_campaign(args.read)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0

    legacy = (args.full_review_seconds, args.selected_review_seconds)
    if any(value is not None for value in legacy) and (
            any(value is None for value in legacy) or any(value < 0 for value in legacy)):
        parser.error('Supply both nonnegative review times, or omit both (unknown costs)')
    records = (args.full_review_record, args.selected_review_record)
    if any(value is not None for value in records) and any(value is None for value in records):
        parser.error('Supply both completed review records, or omit both (unknown costs)')
    if args.version in ('v6', 'v7', 'v8') and any(value is not None for value in legacy):
        parser.error('v6/v7/v8 use completed operator review records, not --*-review-seconds')
    if args.version == 'v5' and any(value is not None for value in records):
        parser.error('v5 uses recorded seconds, not operator review records')

    if args.version in ('v6', 'v7', 'v8'):
        from stateabi.review import load as load_review
        if args.version == 'v8':
            from stateabi.selection_cold_v8 import run_campaign_v8 as run_campaign
        elif args.version == 'v7':
            from stateabi.selection_cold_v7 import run_campaign_v7 as run_campaign
        else:
            from stateabi.selection_cold import run_campaign_v6 as run_campaign
        review_records = None if records[0] is None else {
            'full': load_review(records[0]), 'selected': load_review(records[1])}
        result = run_campaign(args.out, dependency_lock=args.lock,
                              review_records=review_records,
                              progress=lambda message: print(message, file=sys.stderr, flush=True))
    else:
        from stateabi.selection_reference import run_campaign
        review = (None if legacy[0] is None else
                  dict(zip(('full', 'selected'), (value * 1000000000 for value in legacy))))
        result = run_campaign(args.out, dependency_lock=args.lock, review_wall_ns=review,
                              progress=lambda message: print(message, file=sys.stderr, flush=True))
    print(json.dumps(result, indent=2, allow_nan=False))
    # A completed experiment is not a successful comparison. Fail closed for
    # misses, unclear results, unknown setup costs or insufficient savings.
    return 0 if result['experimental_controls_met'] and result['h2']['h2_supported_in_study'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
