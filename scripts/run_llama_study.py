"""Run the frozen T11a independent tiny-Llama study and seal its record."""
import argparse
import json
from pathlib import Path

from stateabi.llama_study import run
from stateabi.llama_tiny import read_record, write_record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path,
                        help="New directory for the sealed study record")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    result = run()
    path = args.out / "study.json"
    record_id = write_record(path, result)
    readback, check = read_record(path, expected_id=record_id)
    if readback != result or check != record_id:
        raise SystemExit("Study record readback differs")
    summary = {
        "verdict": result["verdict"],
        "profile_id": result["profile_id"],
        "weights_digest": result["manifest_weights_digest"],
        "schedule_id": result["schedule"]["schedule_id"],
        "policy_id": result["policy"]["policy_id"] if result["policy"] else None,
        "development": result["development"]["summary"],
        "holdout": result["holdout"]["summary"],
        "diagnostic": result["diagnostic"]["summary"],
        "execution_counts": result["execution_counts"],
        "record_id": record_id,
        "record": str(path.resolve()),
    }
    (args.out / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if result["verdict"] == "qualified" else 1


if __name__ == "__main__":
    raise SystemExit(main())
