import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import pytest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/check_external_bundle.py"
EXAMPLE = ROOT / "configs/external-evidence-bundle-v1.example.json"
SPEC = importlib.util.spec_from_file_location("external_bundle_check", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def bundle():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def test_example_bundle_is_accepted():
    data = MODULE.validate_bundle(bundle())
    assert data["version"] == "external-evidence-bundle.v1"
    assert data["verification"]["self_reported"] is True


@pytest.mark.parametrize(
    "mutator",
    [
        lambda data: data.update(track="unknown"),
        lambda data: data.update(submitted_at="12/09/2026"),
        lambda data: data["consent"].update(owner_review=False),
        lambda data: data["consent"].update(publish_bundle=True),
        lambda data: data["verification"].update(self_reported=False),
        lambda data: data["verification"].update(independent_rerun=True, verifier=""),
        lambda data: data["provenance"].update(repository_commit="unknown"),
        lambda data: data["provenance"].update(engine=""),
        lambda data: data["provenance"].update(logits="raw"),
        lambda data: data["commands"][0].update(command="curl https://x?password=abc"),
        lambda data: data["commands"][0].update(duration_seconds=float("nan")),
        lambda data: data["artifacts"][0].update(local_label="../cache"),
        lambda data: data["artifacts"][0].update(sha256="sha256:abc"),
        lambda data: data["artifacts"][0].update(retained="uploaded"),
        lambda data: data.update(commands=[]),
        lambda data: data.update(artifacts=[]),
        lambda data: data.update(non_claims=["not evidence"]),
        lambda data: data.update(extra="unexpected"),
    ],
)
def test_unsafe_or_incomplete_bundles_are_rejected(mutator):
    data = copy.deepcopy(bundle())
    mutator(data)
    with pytest.raises(ValueError):
        MODULE.validate_bundle(data)


def test_command_line_accepts_example():
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--bundle", str(EXAMPLE)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert "does not authenticate" in result.stdout


def test_command_line_rejects_invalid_bundle():
    data = bundle()
    data["track"] = "unknown"
    storage = ROOT / ".check-runs"
    storage.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="external-bundle-", dir=storage) as directory:
        path = Path(directory) / "bundle.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--bundle", str(path)],
            capture_output=True,
            text=True,
            timeout=30,
        )
    assert result.returncode == 1
    assert "rejected" in result.stdout
