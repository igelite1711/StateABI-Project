"""Validate a redacted external-evidence bundle; no network or raw-state access."""
import argparse
import datetime as dt
import json
import math
import re
from pathlib import Path


MAX_BYTES = 1024 * 1024
SHA256 = re.compile(r"sha256:[0-9a-f]{64}")
SAFE_LABEL = re.compile(r"[A-Za-z0-9._-]{1,200}")
COMMIT = re.compile(r"[0-9a-f]{7,40}")
TRACKS = {"hardware_run", "engine_adapter", "incident_report", "operator_trial", "interview"}
STATUSES = {"passed", "partial", "failed", "inconclusive", "reported"}
FORBIDDEN_KEYS = {
    "logits", "tensor", "tensors", "cache_bytes", "cache_data", "prompt",
    "prompts", "token_ids", "weights", "payload", "base64", "raw", "content",
    "data",
}
SECRET_MARKERS = (
    "password=", "passwd=", "api_key=", "apikey=", "secret=",
    "authorization:", "bearer ",
)
TOP_KEYS = {
    "version", "submission_id", "submitted_at", "track", "contributor",
    "consent", "claim", "provenance", "commands", "artifacts", "verification",
    "limitations", "non_claims", "redactions",
}
CONTRIBUTOR_KEYS = {"pseudonym", "role", "organization_type", "contact_route"}
CONSENT_KEYS = {"owner_review", "public_credit", "publish_bundle"}
CLAIM_KEYS = {"summary", "status", "scope"}
PROVENANCE_KEYS = {
    "repository_commit", "description", "engine", "engine_version",
    "adapter_digest", "model_id", "model_revision", "host_os",
    "python_version", "dependency_lock_sha256",
}
COMMAND_KEYS = {"label", "command", "exit_code", "duration_seconds"}
ARTIFACT_KEYS = {"local_label", "sha256", "bytes", "retained"}
VERIFICATION_KEYS = {"self_reported", "independent_rerun", "verifier", "checksums_verified"}


def _fail(message):
    raise ValueError(message)


def _dict(value, name, keys):
    if not isinstance(value, dict):
        _fail(f"{name} must be an object")
    missing = sorted(set(keys) - set(value))
    extra = sorted(set(value) - set(keys))
    if missing or extra:
        _fail(f"{name} has missing keys {missing} or unexpected keys {extra}")
    return value


def _string(value, name, *, allow_empty=False, maximum=2000):
    if not isinstance(value, str):
        _fail(f"{name} must be a string")
    if not allow_empty and not value.strip():
        _fail(f"{name} must not be empty")
    if len(value) > maximum:
        _fail(f"{name} exceeds {maximum} characters")
    return value


def _bool(value, name):
    if type(value) is not bool:
        _fail(f"{name} must be true or false")
    return value


def _integer(value, name, *, low=0, high):
    if type(value) is not int or not low <= value <= high:
        _fail(f"{name} must be an integer in [{low}, {high}]")
    return value


def _number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        _fail(f"{name} must be a finite non-negative number")
    return value


def _list(value, name, *, maximum, minimum=0):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        _fail(f"{name} must be a list of {minimum} to {maximum} items")
    return value


def _sha256(value, name, *, optional=False):
    if optional and value == "":
        return value
    if not isinstance(value, str) or not SHA256.fullmatch(value):
        _fail(f"{name} must be sha256: followed by 64 lowercase hex characters")
    return value


def _forbidden_keys(value, path="bundle"):
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in FORBIDDEN_KEYS:
                _fail(f"{path}.{key} is not allowed in a redacted bundle")
            _forbidden_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _forbidden_keys(child, f"{path}[{index}]")


def validate_bundle(data):
    _forbidden_keys(data)
    _dict(data, "bundle", TOP_KEYS)
    if data["version"] != "external-evidence-bundle.v1":
        _fail("version must be external-evidence-bundle.v1")
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,128}", _string(data["submission_id"], "submission_id")):
        _fail("submission_id may contain only letters, digits, dot, underscore and hyphen")
    try:
        submitted = dt.date.fromisoformat(_string(data["submitted_at"], "submitted_at"))
    except ValueError as error:
        _fail(f"submitted_at is not an ISO date: {error}")
    if str(submitted) != data["submitted_at"]:
        _fail("submitted_at must use YYYY-MM-DD")
    track = data["track"]
    if track not in TRACKS:
        _fail(f"track must be one of {sorted(TRACKS)}")

    contributor = _dict(data["contributor"], "contributor", CONTRIBUTOR_KEYS)
    for key in CONTRIBUTOR_KEYS:
        _string(contributor[key], f"contributor.{key}", maximum=500)

    consent = _dict(data["consent"], "consent", CONSENT_KEYS)
    for key in CONSENT_KEYS:
        _bool(consent[key], f"consent.{key}")
    if not consent["owner_review"]:
        _fail("consent.owner_review must be true")
    if consent["publish_bundle"]:
        _fail("consent.publish_bundle must be false until owner approval")

    claim = _dict(data["claim"], "claim", CLAIM_KEYS)
    _string(claim["summary"], "claim.summary", maximum=1000)
    _string(claim["scope"], "claim.scope", maximum=1000)
    if claim["status"] not in STATUSES:
        _fail(f"claim.status must be one of {sorted(STATUSES)}")

    provenance = _dict(data["provenance"], "provenance", PROVENANCE_KEYS)
    for key in PROVENANCE_KEYS:
        _string(provenance[key], f"provenance.{key}", allow_empty=True, maximum=1000)
    if track in {"hardware_run", "engine_adapter", "operator_trial"}:
        if not COMMIT.fullmatch(provenance["repository_commit"]):
            _fail("provenance.repository_commit must be a 7-40 character lowercase git hash")
    elif provenance["repository_commit"] not in {"", "not-applicable"}:
        _fail("provenance.repository_commit must be empty or not-applicable for this track")
    if not provenance["description"].strip():
        _fail("provenance.description must not be empty")
    if track in {"hardware_run", "operator_trial"}:
        for key in ("engine", "engine_version", "model_id", "host_os", "python_version"):
            if not provenance[key].strip():
                _fail(f"provenance.{key} is required for {track}")
    if track in {"hardware_run", "operator_trial"}:
        for key in ("adapter_digest", "model_revision", "dependency_lock_sha256"):
            if not provenance[key].strip():
                _fail(f"provenance.{key} is required for {track}")
    if track == "engine_adapter":
        for key in ("engine", "engine_version"):
            if not provenance[key].strip():
                _fail(f"provenance.{key} is required for engine_adapter")
    _sha256(provenance["adapter_digest"], "provenance.adapter_digest", optional=True)
    _sha256(provenance["dependency_lock_sha256"], "provenance.dependency_lock_sha256", optional=True)

    commands = _list(data["commands"], "commands", maximum=50)
    for index, item in enumerate(commands):
        item = _dict(item, f"commands[{index}]", COMMAND_KEYS)
        _string(item["label"], f"commands[{index}].label", maximum=200)
        command = _string(item["command"], f"commands[{index}].command", maximum=1000)
        lowered = command.lower()
        if any(marker in lowered for marker in SECRET_MARKERS):
            _fail(f"commands[{index}].command appears to contain a secret")
        _integer(item["exit_code"], f"commands[{index}].exit_code", high=255)
        _number(item["duration_seconds"], f"commands[{index}].duration_seconds")

    artifacts = _list(data["artifacts"], "artifacts", maximum=50)
    for index, item in enumerate(artifacts):
        item = _dict(item, f"artifacts[{index}]", ARTIFACT_KEYS)
        if not SAFE_LABEL.fullmatch(_string(item["local_label"], f"artifacts[{index}].local_label")):
            _fail(f"artifacts[{index}].local_label must be a simple local label")
        _sha256(item["sha256"], f"artifacts[{index}].sha256")
        _integer(item["bytes"], f"artifacts[{index}].bytes", high=1_000_000_000_000)
        if item["retained"] != "local only":
            _fail(f"artifacts[{index}].retained must be local only")
    if track in {"hardware_run", "operator_trial"}:
        if not commands:
            _fail(f"{track} requires at least one redacted command")
        if not artifacts:
            _fail(f"{track} requires at least one local artifact digest")

    verification = _dict(data["verification"], "verification", VERIFICATION_KEYS)
    for key in ("self_reported", "independent_rerun", "checksums_verified"):
        _bool(verification[key], f"verification.{key}")
    _string(verification["verifier"], "verification.verifier", allow_empty=True, maximum=200)
    if not verification["self_reported"]:
        _fail("verification.self_reported must be true for an external submission")
    if verification["independent_rerun"] and not verification["verifier"].strip():
        _fail("verification.verifier is required when independent_rerun is true")

    limitations = _list(data["limitations"], "limitations", minimum=1, maximum=20)
    for index, item in enumerate(limitations):
        _string(item, f"limitations[{index}]", maximum=1000)
    non_claims = _list(data["non_claims"], "non_claims", minimum=1, maximum=20)
    for index, item in enumerate(non_claims):
        _string(item, f"non_claims[{index}]", maximum=1000)
    if not any("not a production qualification" in item.lower() for item in non_claims):
        _fail("non_claims must include 'not a production qualification'")
    redactions = _list(data["redactions"], "redactions", maximum=20)
    for index, item in enumerate(redactions):
        _string(item, f"redactions[{index}]", maximum=1000)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args()
    try:
        raw = args.bundle.read_bytes()
        if len(raw) > MAX_BYTES:
            _fail(f"bundle exceeds {MAX_BYTES} bytes")
        validate_bundle(json.loads(raw.decode("utf-8")))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        print(f"External bundle rejected: {error}")
        return 1
    print("External bundle structure accepted; this does not authenticate, verify or qualify the evidence.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
