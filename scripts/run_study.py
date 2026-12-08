"""Run the frozen 32/64 synthetic study, optionally followed by CPU benchmarks."""
import argparse
import json
from pathlib import Path
import sys

import torch

from stateabi.benchmark import run_benchmarks
from stateabi.reference import TinyTransformer
from stateabi.study import run_study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, help='New local study directory')
    parser.add_argument('--lock')
    parser.add_argument('--benchmarks', action='store_true', help='After study, run isolated warmup + five samples per mode')
    args = parser.parse_args()
    previous = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        result = run_study(TinyTransformer(42), args.out, dependency_lock=args.lock,
                           progress=lambda text: print(text, file=sys.stderr, flush=True))
        print(json.dumps(result, indent=2, allow_nan=False), flush=True)
        if not result['expected_outcomes_met']:
            return 1  # retain failures, never recalibrate against holdout
        if args.benchmarks:
            run_benchmarks(args.out, Path(args.out) / 'benchmarks', dependency_lock=args.lock)
        return 0
    finally:
        torch.set_num_threads(previous)


if __name__ == '__main__':
    raise SystemExit(main())
