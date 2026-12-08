"""Linux native measurement branches; Windows behavior remains in the main suite."""
import sys

import pytest

from stateabi import benchmark
from stateabi import fingerprint as identity


linux_only = pytest.mark.skipif(sys.platform != "linux", reason="Linux native measurement")


@linux_only
def test_default_locks_are_platform_specific():
    assert identity.DEFAULT_LOCK.name == "linux-cp312-x86_64.txt"
    assert identity.DEFAULT_LOCK.is_file()
    from stateabi import gpt2
    assert gpt2.DEFAULT_LOCK.name == "linux-cp312-x86_64-gpt2.txt"
    assert gpt2.DEFAULT_LOCK.is_file()


@linux_only
def test_linux_native_images_hash_relevant_shared_objects(tmp_path):
    torch_lib = tmp_path / "site-packages" / "torch" / "lib" / "libtorch_cpu.so"
    python_lib = tmp_path / "libpython3.12.so.1.0"
    ignored = tmp_path / "libexample.so"
    for path in (torch_lib, python_lib, ignored):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"native-" + path.name.encode())
    maps = tmp_path / "maps"
    maps.write_text("\n".join((
        f"7f00-7f01 r-xp 00000000 00:00 0 {torch_lib}",
        f"7f01-7f02 r-xp 00000000 00:00 0 {python_lib}",
        f"7f02-7f03 r-xp 00000000 00:00 0 {ignored}",
        "7f03-7f04 rw-p 00000000 00:00 0 ",
    )), encoding="utf-8")
    images = identity._native_images_linux(maps_path=maps)
    assert set(images) == {"libtorch_cpu.so", "libpython3.12.so.1.0"}


@linux_only
def test_linux_native_images_fail_closed_for_deleted_file(tmp_path):
    path = tmp_path / "libpython3.12.so.1.0"
    path.write_bytes(b"native")
    path.unlink()
    maps = tmp_path / "maps"
    maps.write_text(f"7f00-7f01 r-xp 00000000 00:00 0 {path} (deleted)\n", encoding="utf-8")
    with pytest.raises(identity.IdentityError):
        identity._native_images_linux(maps_path=maps)


@linux_only
def test_linux_cpu_identity_is_stable_and_bounded():
    first = identity._linux_cpu_identity()
    assert first == identity._linux_cpu_identity()
    assert first.startswith("sha256:") and len(first) == 71


@linux_only
def test_linux_process_peak_working_set_is_positive_and_monotonic():
    first = benchmark.process_peak_working_set()
    assert first > 0
    assert benchmark.process_peak_working_set() >= first
