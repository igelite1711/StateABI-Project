"""Lock-tool tests use synthetic metadata, never real dependency resolution."""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

from packaging.markers import default_environment
import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/lock_dependencies.py"
spec = importlib.util.spec_from_file_location("lock_dependencies", SCRIPT)
locks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(locks)


def wheel(name, version="1.0", dependencies=()):
    host = "download.pytorch.org/whl/cpu" if name == "torch" else "files.pythonhosted.org/packages"
    filename_name = name.replace("-", "_")
    return {
        "is_yanked": False,
        "metadata": {"name": name, "version": version, "requires_dist": list(dependencies)},
        "download_info": {
            "url": f"https://{host}/{filename_name}-{version}-py3-none-any.whl",
            "archive_info": {"hashes": {"sha256": "a" * 64}},
        },
    }


@pytest.fixture
def report():
    # Deliberately synthetic wheels, including fake pure-Python torch metadata.
    # They test parsing/closure only, not availability or PyTorch compatibility.
    return {
        "version": "1", "pip_version": "25.1.1",
        "environment": default_environment(),
        "install": [wheel("torch", "2.10.0+cpu"), wheel("numpy", "2.3.5"),
                    wheel("pytest", "9.0.2", ["packaging>=24"]),
                    wheel("packaging", "26.3"), wheel("setuptools", "82.0.1"),
                    wheel("pip", "25.1.1"), wheel("wheel", "0.45.1"),
                    wheel("pydantic", "2.14.4", [
                        "pydantic-core==2.50.5", "typing-extensions>=4.14.1",
                        "typing-inspection>=0.4.2", "annotated-types>=0.6.0",
                    ]),
                    wheel("pydantic-core", "2.50.5"),
                    wheel("typing-extensions", "4.16.0"),
                    wheel("typing-inspection", "0.4.5"),
                    wheel("annotated-types", "0.8.0"),
                    wheel("safetensors", "0.8.0")],
    }


def render(report):
    roots, python_range = locks.project_requirements()
    return locks.render_lock(report, roots, python_range)


def test_deterministic_exact_hash_pins(report):
    output = render(report)
    report["install"].reverse()
    assert render(report) == output
    pins = [line for line in output.splitlines() if " --hash=" in line]
    names = [line.split("==")[0] for line in pins]
    assert len(pins) == 13
    assert names == sorted(names)
    assert f"torch==2.10.0+cpu --hash=sha256:{'a' * 64}" in pins
    assert f"pydantic==2.14.4 --hash=sha256:{'a' * 64}" in pins
    assert "--require-hashes\n" in output
    assert "--only-binary=:all:\n" in output


@pytest.mark.parametrize("field,value", [
    ("version", "2"), ("version", 1), ("install", []),
    ("install", None), ("environment", {}), ("pip_version", "25\n--trusted-host bad"),
])
def test_reject_bad_report(report, field, value):
    report[field] = value
    with pytest.raises(ValueError):
        render(report)


def test_reject_different_native_environment(report):
    report["environment"]["python_full_version"] = "3.11.0" if sys.version_info[:2] != (3, 11) else "3.12.0"
    with pytest.raises(ValueError, match="native"):
        render(report)


@pytest.mark.parametrize("mutation", [
    "hash_missing", "hash_invalid", "yanked", "yanked_missing", "version_injection",
    "name_injection", "duplicate", "source_archive", "wheel_name", "wheel_version",
    "wheel_tags", "credentials", "wrong_host", "plain_http", "query", "vcs",
    "python_range", "missing_transitive", "version_conflict", "unused_package",
])
def test_reject_invalid_artifacts_and_closure(report, mutation):
    item = report["install"][2]  # pytest
    info = item["download_info"]
    if mutation == "hash_missing":
        info["archive_info"] = {}
    elif mutation == "hash_invalid":
        info["archive_info"]["hashes"]["sha256"] = "xyz"
    elif mutation == "yanked":
        item["is_yanked"] = True
    elif mutation == "yanked_missing":
        del item["is_yanked"]
    elif mutation == "version_injection":
        item["metadata"]["version"] = "9.0.2\n--index-url https://bad"
    elif mutation == "name_injection":
        item["metadata"]["name"] = "pytest\n-r bad"
    elif mutation == "duplicate":
        duplicate = copy.deepcopy(item)
        duplicate["metadata"]["name"] = "PyTest"
        report["install"].append(duplicate)
    elif mutation == "source_archive":
        info["url"] = info["url"].replace(".whl", ".tar.gz")
    elif mutation == "wheel_name":
        info["url"] = info["url"].replace("pytest-", "another-")
    elif mutation == "wheel_version":
        info["url"] = info["url"].replace("9.0.2", "8.0.0")
    elif mutation == "wheel_tags":
        info["url"] = info["url"].replace("py3-none-any", "py999-none-any")
    elif mutation == "credentials":
        info["url"] = info["url"].replace("https://", "https://secret@example.com@")
    elif mutation == "wrong_host":
        info["url"] = info["url"].replace("files.pythonhosted.org", "example.com")
    elif mutation == "plain_http":
        info["url"] = info["url"].replace("https://", "http://")
    elif mutation == "query":
        info["url"] += "?token=private"
    elif mutation == "vcs":
        info["vcs_info"] = {"vcs": "git"}
    elif mutation == "python_range":
        item["metadata"]["requires_python"] = ">=4"
    elif mutation == "missing_transitive":
        item["metadata"]["requires_dist"].append("missing>=1")
    elif mutation == "version_conflict":
        item["metadata"]["requires_dist"] = ["packaging>=99"]
    elif mutation == "unused_package":
        report["install"].append(wheel("unrequested"))
    with pytest.raises(ValueError):
        render(report)


def test_cpu_wheel_required(report):
    if sys.platform == "darwin":
        pytest.skip("Explicit +cpu build rule applies to Windows/Linux")
    report["install"][0] = wheel("torch", "2.10.0")
    with pytest.raises(ValueError, match="cpu"):
        render(report)


def test_official_torch_cdn_host_accepted(report):
    info = report["install"][0]["download_info"]
    info["url"] = info["url"].replace("download.pytorch.org", "download-r2.pytorch.org")
    assert "download-r2.pytorch.org" in render(report)


@pytest.mark.parametrize("host", ["download.pytorch.org.example.com", "evil-pytorch.org"])
def test_untrusted_torch_host_rejected(report, host):
    info = report["install"][0]["download_info"]
    info["url"] = info["url"].replace("download.pytorch.org", host)
    with pytest.raises(ValueError):
        render(report)


def test_extras_and_environment_markers(report):
    report["install"][2]["metadata"]["requires_dist"] += [
        'not-on-this-host; python_version < "3.0"', "example[feature]>=1"
    ]
    report["install"] += [wheel("example", dependencies=[
        'optional; extra == "feature"', 'not-requested; extra == "other"'
    ])]
    with pytest.raises(ValueError, match="Missing dependency: optional"):
        render(report)
    report["install"].append(wheel("optional"))
    assert "optional==1.0" in render(report)


def test_cycles_terminate_and_conflicts_are_still_checked(report):
    report["install"][2]["metadata"]["requires_dist"].append("pytest>=8")
    render(report)
    report["install"][3]["metadata"]["requires_dist"] = ["pytest<8"]
    with pytest.raises(ValueError, match="version conflict"):
        render(report)


@pytest.mark.parametrize("raw", ['{"version":"1","version":"2"}', '{"nested":{"x":1,"x":2}}', '{"x":NaN}'])
def test_duplicate_keys_and_nonfinite_json(tmp_path, raw):
    path = tmp_path / "report.json"
    path.write_text(raw)
    with pytest.raises(ValueError):
        locks.load_report(path)


def test_report_size_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(locks, "MAX_REPORT_BYTES", 10)
    path = tmp_path / "report.json"
    path.write_bytes(b" " * 11)
    with pytest.raises(ValueError, match="exceeds"):
        locks.load_report(path)


def test_cli_output_and_refusal_to_overwrite(report, tmp_path):
    source, output = tmp_path / "report.json", tmp_path / "requirements.txt"
    source.write_text(json.dumps(report))
    command = [sys.executable, str(SCRIPT), str(source), "--out", str(output)]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert proc.returncode == 0, proc.stderr
    assert output.read_text() == render(report)
    output.write_text("reviewed lock\n")
    proc = subprocess.run(command, capture_output=True, text=True, timeout=30)
    assert proc.returncode == 2
    assert output.read_text() == "reviewed lock\n"


def test_invalid_report_creates_no_lock(report, tmp_path):
    report["install"] = []
    source, output = tmp_path / "report.json", tmp_path / "requirements.txt"
    source.write_text(json.dumps(report))
    assert locks.main([str(source), "--out", str(output)]) == 2
    assert not output.exists()
