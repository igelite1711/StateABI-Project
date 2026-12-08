"""Convert a native pip v1 resolution report to a hash-pinned requirements file.

This validates metadata, not downloaded bytes or runtime behavior. A generated
lock remains a candidate until a fresh hash-checked install and check.py pass.
No network access or installation is performed by this script.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import tomllib
from urllib.parse import unquote, urlsplit

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.tags import sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version


ROOT = Path(__file__).resolve().parents[1]
MAX_REPORT_BYTES = 10 * 1024 * 1024
PYTORCH_WHEEL_HOSTS = ("download.pytorch.org", "download-r2.pytorch.org")
ALLOWED_WHEEL_HOSTS = ("files.pythonhosted.org", *PYTORCH_WHEEL_HOSTS)
IDENTITY_FIELDS = (
    "implementation_name", "implementation_version", "os_name",
    "platform_machine", "platform_system", "python_full_version",
    "platform_python_implementation", "python_version", "sys_platform",
)


def load_report(path):
    def unique_pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError(f"Invalid JSON constant: {value}")

    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_REPORT_BYTES + 1)
    if len(raw) > MAX_REPORT_BYTES:
        raise ValueError("Resolution report exceeds 10 MiB")
    return json.loads(raw, object_pairs_hook=unique_pairs,
                      parse_constant=invalid_constant)


def project_requirements(extra=None):
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    # Include installer and build tooling; installation later uses no isolation.
    roots = [*project["project"]["dependencies"],
             *project["project"]["optional-dependencies"]["dev"],
             *project["build-system"]["requires"], "pip>=23", "wheel"]
    if extra is not None:
        roots.extend(project['project']['optional-dependencies'][extra])
    return roots, project["project"]["requires-python"]


def render_lock(report, roots, requires_python):
    from packaging.specifiers import SpecifierSet

    if not isinstance(report, dict) or report.get("version") != "1":
        raise ValueError("Expected pip installation report version 1")
    native = default_environment()
    environment = report.get("environment")
    if not isinstance(environment, dict) or any(
        environment.get(key) != native[key] for key in IDENTITY_FIELDS
    ):
        raise ValueError("Report must be resolved on this native Python/platform")
    if native["implementation_name"] != "cpython" or native["sys_platform"] not in (
        "win32", "linux", "darwin"
    ):
        raise ValueError("Only native Windows, Linux and macOS CPython are supported")
    if native["python_full_version"] not in SpecifierSet(requires_python):
        raise ValueError("Python version is outside the project's supported range")
    pip_version = report.get("pip_version")
    if not isinstance(pip_version, str) or not re.fullmatch(r"[0-9][A-Za-z0-9.+!_-]*", pip_version):
        raise ValueError("Invalid resolver pip version")
    items = report.get("install")
    if not isinstance(items, list) or not items:
        raise ValueError("Empty or malformed resolution; use --ignore-installed")
    packages = {}
    native_tags = set(sys_tags())
    for item in items:
        if not isinstance(item, dict) or item.get("is_yanked") is not False:
            raise ValueError("Yanked packages or missing yanked status are not accepted")
        meta = item.get("metadata", {})
        if not isinstance(meta, dict):
            raise ValueError("Invalid distribution metadata")
        name, version = meta.get("name"), meta.get("version")
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9]+(?:[A-Za-z0-9._-]*[A-Za-z0-9])?", name):
            raise ValueError("Invalid package name")
        if not isinstance(version, str) or not re.fullmatch(r"[0-9][A-Za-z0-9.+!_-]*", version):
            raise ValueError("Invalid package version")
        name = canonicalize_name(name)
        parsed_version = Version(version)
        if name in packages:
            raise ValueError(f"Duplicate package: {name}")
        info = item.get("download_info", {})
        if not isinstance(info, dict) or "dir_info" in info or "vcs_info" in info:
            raise ValueError("Only wheel archives are accepted")
        url = info.get("url")
        if not isinstance(url, str) or any(ord(c) <= 32 or ord(c) >= 127 for c in url):
            raise ValueError("Invalid wheel URL")
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.hostname not in ALLOWED_WHEEL_HOSTS
                or parsed.username or parsed.password or parsed.port not in (None, 443)
                or parsed.query or parsed.fragment):
            raise ValueError("Expected public PyPI or PyTorch HTTPS wheel URL")
        wheel_name, wheel_version, _, tags = parse_wheel_filename(unquote(parsed.path.rsplit("/", 1)[-1]))
        if wheel_name != name or wheel_version != parsed_version or not tags.intersection(native_tags):
            raise ValueError(f"Wheel identity or native compatibility mismatch: {name}")
        archive = info.get("archive_info", {})
        hashes = archive.get("hashes", {}) if isinstance(archive, dict) else {}
        sha256 = hashes.get("sha256") if isinstance(hashes, dict) else None
        if not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise ValueError(f"Missing or malformed SHA-256: {name}")
        python_constraint = meta.get("requires_python", "")
        if not isinstance(python_constraint, str) or native["python_full_version"] not in SpecifierSet(python_constraint):
            raise ValueError(f"Unsupported Python requirement: {name}")
        dependencies = meta.get("requires_dist", [])
        if not isinstance(dependencies, list) or any(not isinstance(d, str) for d in dependencies):
            raise ValueError(f"Malformed dependencies: {name}")
        packages[name] = (version, sha256, url, [Requirement(d) for d in dependencies])

    torch = packages.get("torch")
    if not torch:
        raise ValueError("Missing torch")
    if native["sys_platform"] in ("linux", "win32"):
        if Version(torch[0]).local != "cpu" or urlsplit(torch[2]).hostname not in PYTORCH_WHEEL_HOSTS:
            raise ValueError("Windows/Linux require the explicit official +cpu torch wheel")

    # Check transitive closure, versions, extras and native environment markers.
    # This catches reports made without --ignore-installed and altered reports.
    active = {}
    pending = [(Requirement(root), {""}) for root in roots]
    while pending:
        requirement, contexts = pending.pop()
        if requirement.marker and not any(requirement.marker.evaluate({**native, "extra": extra}) for extra in contexts):
            continue
        if requirement.url:
            raise ValueError("Direct URL dependency declarations are unsupported")
        name = canonicalize_name(requirement.name)
        if name not in packages:
            raise ValueError(f"Missing dependency: {name}")
        if Version(packages[name][0]) not in requirement.specifier:
            raise ValueError(f"Dependency version conflict: {requirement}")
        extras = {"", *requirement.extras}
        if name in active and extras <= active[name]:
            continue
        active.setdefault(name, set()).update(extras)
        pending.extend((dep, active[name].copy()) for dep in packages[name][3])
    if packages.keys() - active.keys():
        raise ValueError("Unexpected packages outside the requested dependency closure")

    lines = ["# Candidate native dependency lock; install and smoke-test before acceptance.",
             f"# CPython {native['python_full_version']} / {native['sys_platform']} / {native['platform_machine']}",
             f"# Resolver pip {pip_version}; report format 1.",
             "# Exact wheel hashes; no cross-platform runtime validation implied.",
             "--only-binary=:all:", "--require-hashes", ""]
    for name, (version, sha256, url, _) in sorted(packages.items()):
        lines.extend((f"# {url}", f"{name}=={version} --hash=sha256:{sha256}"))
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument('--extra', choices=['real'], help='Include the optional real-model adapter')
    args = parser.parse_args(argv)
    try:
        roots, python_range = project_requirements(args.extra)
        content = render_lock(load_report(args.report), roots, python_range)
        # Refuse to overwrite reviewed locks. Invalid reports create no output.
        with args.out.open("x", encoding="utf-8", newline="\n") as output:
            output.write(content)
    except (ValueError, OSError, TypeError, KeyError) as error:
        print(f"Lock generation failed: {error}", file=sys.stderr)
        return 2
    print(f"Wrote candidate lock: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
