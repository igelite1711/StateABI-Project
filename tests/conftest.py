import pytest


@pytest.fixture
def identity_runtime_stub(monkeypatch):
    """Unit-test isolation only: live native measurement has separate smoke coverage.

Keep real weights, module configuration, lock/version checks, device/execution
settings and adapter hashing. Avoid scanning every installed binary for each
artifact corruption case; no result from this fixture is runtime attestation.
"""
    from stateabi import fingerprint
    monkeypatch.setattr(fingerprint, "_runtime_identity", lambda versions: "sha256:" + "a" * 64)
