"""Measured producer identity for the allowlisted TinyTransformer CPU adapter.

Trusted, quiescent local process only. File hashes identify installed bytes, not
authenticated producers or arbitrary in-memory monkeypatches. No network IO.
"""
from __future__ import annotations

import ctypes
import csv
import io
import ntpath
from ctypes import wintypes
import hashlib
from importlib import metadata
import math
import os
from pathlib import Path
import platform
import re
import stat
import sys

import torch
from torch import nn

from .assurance import model_digest
from .canonical import digest
from .reference import Block, TinyTransformer
from .schemas import EnvironmentFingerprint, StateManifest


_DEFAULT_LOCKS = {
    "win32": "windows-cp312-amd64.txt",
    "linux": "linux-cp312-x86_64.txt",
}
DEFAULT_LOCK = (Path(__file__).resolve().parents[2] / "locks"
                / _DEFAULT_LOCKS.get(sys.platform, "unsupported-platform.txt"))
MODEL_ID = "stateabi.tiny-transformer.cpu-fp32.v1"
ADAPTER_ID = "stateabi.reference.v1"
MAX_IDENTITY_FILE_BYTES = 1024 * 1024 * 1024
_CODE_SUFFIXES = {".py", ".pyd", ".dll", ".so", ".pth"}


class IdentityError(ValueError):
    """Hard mismatch, or unavailable identity requiring an inconclusive result."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.verdict = "inconclusive" if code == "E_DEP_UNKNOWN" else "rejected"


def _file_digest(path: Path) -> str:
    try:
        before = path.stat()
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_IDENTITY_FILE_BYTES:
            raise IdentityError("E_DEP_UNKNOWN", "Identity file is not a bounded regular file")
        hasher = hashlib.sha256()
        with path.open("rb", buffering=0) as stream:
            opened = os.fstat(stream.fileno())
            if (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino):
                raise IdentityError("E_DEP_UNKNOWN", "Identity file changed while opening")
            total = 0
            # One bounded buffer, sized to small files rather than allocating a
            # megabyte read result for each of thousands of tiny source files.
            buffer = bytearray(min(before.st_size + 1, 1024 * 1024))
            view = memoryview(buffer)
            while count := stream.readinto(buffer):
                total += count
                if total > MAX_IDENTITY_FILE_BYTES:
                    raise IdentityError("E_DEP_UNKNOWN", "Identity file exceeds size bound")
                hasher.update(view[:count])
            after = os.fstat(stream.fileno())
        if (total != before.st_size or before.st_size != after.st_size
                or before.st_mtime_ns != after.st_mtime_ns):
            raise IdentityError("E_DEP_UNKNOWN", "Identity file changed during measurement")
        return "sha256:" + hasher.hexdigest()
    except OSError as error:
        raise IdentityError("E_DEP_UNKNOWN", "Required identity file is unavailable") from error


def _installed_versions(pins: dict[str, str]) -> dict[str, str]:
    try:
        versions = {name: metadata.version(name) for name in pins}
    except metadata.PackageNotFoundError as error:
        raise IdentityError("E_DEP_UNKNOWN", "A locked dependency is not installed") from error
    if versions != pins:
        raise IdentityError("E_DEP_UNKNOWN", "Installed dependency versions differ from the lock")
    installed = {re.sub(r"[-_.]+", "-", item.metadata["Name"]).lower()
                 for item in metadata.distributions() if item.metadata["Name"]}
    if installed - {"stateabi"} != pins.keys():
        raise IdentityError("E_DEP_UNKNOWN", "Installed dependency set differs from the lock")
    return versions


def _lock_identity(path: Path) -> tuple[str, dict[str, str]]:
    try:
        with path.open("rb") as stream:
            raw = stream.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError("oversized lock")
        lines = raw.decode("utf-8").splitlines()
    except (OSError, ValueError) as error:
        raise IdentityError("E_DEP_UNKNOWN", "A readable native dependency lock is required") from error
    native = f"# CPython {platform.python_version()} / {sys.platform} / {platform.machine()}"
    if platform.python_implementation() != "CPython" or native not in lines:
        raise IdentityError("E_DEP_UNKNOWN", "Dependency lock does not identify this native interpreter")
    if not {"--require-hashes", "--only-binary=:all:"} <= set(lines):
        raise IdentityError("E_DEP_UNKNOWN", "Dependency lock must require hashed wheels")
    pins = {}
    for line in lines:
        if not line or line.startswith("#") or line in ("--require-hashes", "--only-binary=:all:"):
            continue
        match = re.fullmatch(r"([a-z0-9]+(?:-[a-z0-9]+)*)==([^\s]+) --hash=sha256:[0-9a-f]{64}", line)
        if not match or match[1] in pins:
            raise IdentityError("E_DEP_UNKNOWN", "Malformed or duplicate dependency lock entry")
        pins[match[1]] = match[2]
    if not {"torch", "numpy", "pydantic", "safetensors"} <= pins.keys():
        raise IdentityError("E_DEP_UNKNOWN", "Dependency lock omits a required runtime")
    versions = _installed_versions(pins)
    if versions["torch"] != str(torch.__version__) or not versions["torch"].endswith("+cpu"):
        raise IdentityError("E_DEP_UNKNOWN", "Loaded torch differs from the locked CPU runtime")
    return "sha256:" + hashlib.sha256(raw).hexdigest(), versions


_MAX_NATIVE_IMAGES = 4096
_MAPS_ESCAPE = re.compile(r"\\([0-7]{3})")
_LINUX_IMAGE_NAME = re.compile(
    r"(libpython|libc\.so|libm\.so|libstdc\+\+|libgcc_s|libgomp|libiomp|"
    r"libopenblas|libmkl|ld-linux)")


def _maps_path(value: str) -> str:
    return _MAPS_ESCAPE.sub(lambda match: chr(int(match.group(1), 8)), value)


def _native_images_linux(file_digest=None, maps_path="/proc/self/maps") -> dict[str, list[str]]:
    """Hash relevant shared objects from the live process map.

    The filter mirrors the Windows intent: interpreter, CRT-like system runtime,
    Torch and NumPy native libraries. Unknown/deleted files fail closed.
    """
    file_digest = _file_digest if file_digest is None else file_digest
    try:
        text = Path(maps_path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        raise IdentityError("E_DEP_UNKNOWN", "Cannot read the native image map") from error
    images = {}
    seen = set()
    for index, line in enumerate(text.splitlines()):
        if index >= 65536:
            raise IdentityError("E_DEP_UNKNOWN", "Native image inventory exceeds bound")
        fields = line.split(None, 5)
        if len(fields) != 6:
            continue
        name = _maps_path(fields[5].strip())
        if name.endswith(" (deleted)"):
            name = name[:-len(" (deleted)")]
        path = Path(name)
        if not path.is_absolute():
            continue
        basename = path.name.lower()
        if not ("torch" in path.parts or "numpy.libs" in path.parts
                or _LINUX_IMAGE_NAME.match(basename)):
            continue
        key = os.path.realpath(path)
        if key in seen:
            continue
        seen.add(key)
        if len(seen) > _MAX_NATIVE_IMAGES:
            raise IdentityError("E_DEP_UNKNOWN", "Native image inventory exceeds bound")
        images.setdefault(basename, set()).add(file_digest(path))
    if not images:
        raise IdentityError("E_DEP_UNKNOWN", "No native runtime images were measured")
    return {name: sorted(values) for name, values in images.items()}


def _native_images(file_digest=None) -> dict[str, list[str]]:
    """Measure actual loaded native images for the supported host platforms."""
    if sys.platform == "linux":
        return _native_images_linux(file_digest)
    if sys.platform != "win32":
        raise IdentityError("E_DEP_UNKNOWN", "Native image measurement currently supports Windows and Linux only")
    file_digest = _file_digest if file_digest is None else file_digest
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.EnumProcessModules.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.HMODULE),
                                        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    psapi.EnumProcessModules.restype = wintypes.BOOL
    psapi.GetModuleFileNameExW.argtypes = [wintypes.HANDLE, wintypes.HMODULE,
                                         wintypes.LPWSTR, wintypes.DWORD]
    psapi.GetModuleFileNameExW.restype = wintypes.DWORD
    process = kernel.GetCurrentProcess()
    modules = (wintypes.HMODULE * 4096)()
    needed = wintypes.DWORD()
    if not psapi.EnumProcessModules(process, modules, ctypes.sizeof(modules), ctypes.byref(needed)):
        raise IdentityError("E_DEP_UNKNOWN", "Cannot enumerate loaded native runtime images")
    if needed.value > ctypes.sizeof(modules):
        raise IdentityError("E_DEP_UNKNOWN", "Native runtime image inventory exceeds bound")
    images = {}
    for module in modules[:needed.value // ctypes.sizeof(wintypes.HMODULE)]:
        buffer = ctypes.create_unicode_buffer(32768)
        size = psapi.GetModuleFileNameExW(process, module, buffer, len(buffer))
        if not size or size >= len(buffer):
            raise IdentityError("E_DEP_UNKNOWN", "Cannot identify a loaded native runtime image")
        path = Path(buffer.value)
        name = path.name.lower()
        if not ("torch" in path.parts or "numpy.libs" in path.parts
                or re.match(r"(python\d+|msvcp|vcruntime|concrt|ucrtbase|libiomp|libopenblas|mkl)", name)):
            continue
        value = file_digest(path)
        # Windows can load both a system CRT and a venv-local preload. Bind all
        # distinct images instead of conflating them by basename or hiding one.
        images.setdefault(name, set()).add(value)
    return {name: sorted(values) for name, values in images.items()}


class _MeasurementFiles:
    """Deduplicate aliases within ONE quiescent scan, never between scans.

    Every distinct path's actual bytes are hashed afresh on the next measurement.
    Reuse within this scan also checks file identity/size/timestamps for drift.
    This does not defend against hostile in-place change-and-restore attacks.
    """
    def __init__(self):
        self._files = {}

    @staticmethod
    def _token(path):
        try:
            s = path.stat()
        except OSError as error:
            raise IdentityError('E_DEP_UNKNOWN', 'Runtime input is unavailable') from error
        if not stat.S_ISREG(s.st_mode) or s.st_size > MAX_IDENTITY_FILE_BYTES:
            raise IdentityError('E_DEP_UNKNOWN', 'Runtime input is not a bounded regular file')
        return s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns

    def digest(self, path):
        path = Path(path)
        key = os.path.normcase(os.path.abspath(path))
        before = self._token(path)
        if key in self._files:
            token, value = self._files[key]
            if token != before:
                raise IdentityError('E_DEP_UNKNOWN', 'Runtime input changed during scan')
            return value
        value = _file_digest(path)
        if self._token(path) != before:
            raise IdentityError('E_DEP_UNKNOWN', 'Runtime input changed during scan')
        self._files[key] = before, value
        return value

def _record_code_entries(distribution):
    """Read wheel membership, not its claimed content hashes or existence filter.

    importlib.metadata.files probes every wheel member and can silently omit a
    missing entry. Parse RECORD directly and require every declared executable.
    """
    raw = distribution.read_text('RECORD')
    if not isinstance(raw, str) or not raw or len(raw.encode('utf-8')) > 16 * 1024 * 1024:
        raise IdentityError('E_DEP_UNKNOWN', 'Missing or oversized installed wheel RECORD')
    seen, code = set(), []
    prefix = os.path.normcase(os.path.abspath(sys.prefix))
    try:
        for index, row in enumerate(csv.reader(io.StringIO(raw), strict=True)):
            if index >= 100000 or len(row) != 3:
                raise ValueError('Invalid RECORD row')
            name = row[0]
            if not name or name in seen or '\\' in name or '\0' in name or name.startswith('/') or ntpath.splitdrive(name)[0]:
                raise ValueError('Invalid RECORD path')
            seen.add(name)
            if Path(name).suffix.lower() in _CODE_SUFFIXES:
                path = Path(distribution.locate_file(name))
                resolved = os.path.normcase(os.path.realpath(path))
                if os.path.commonpath((prefix, resolved)) != prefix:
                    raise ValueError('Executable wheel member escapes environment')
                code.append((name, path))
    except (csv.Error, ValueError, OSError) as error:
        raise IdentityError('E_DEP_UNKNOWN', 'Invalid installed wheel inventory') from error
    return code, 'sha256:' + hashlib.sha256(raw.encode('utf-8')).hexdigest()


def _runtime_identity(versions: dict[str, str]) -> str:
    if sys.platform not in ("win32", "linux"):
        raise IdentityError("E_DEP_UNKNOWN", "Installed-runtime identity currently supports Windows and Linux only")
    contract = ("windows-cpython-installed-runtime-v2" if sys.platform == "win32"
                else "linux-cpython-installed-runtime-v2")
    files = {}
    records = {}
    measured = _MeasurementFiles()
    # Hash installed executable code, not just version strings or wheel RECORD claims.
    for name in sorted(versions):
        distribution = metadata.distribution(name)
        entries, records[name] = _record_code_entries(distribution)
        for entry, path in entries:
            files[f"{name}/{entry}"] = measured.digest(path)
    if "sitecustomize" in sys.modules:
        location = getattr(sys.modules["sitecustomize"], "__file__", None)
        if not location:
            raise IdentityError("E_DEP_UNKNOWN", "Cannot identify startup customization")
        files["python/sitecustomize"] = measured.digest(Path(location))
    return digest({"contract": contract,
                   "python": sys.version, "executable": measured.digest(Path(sys.executable)),
                   "base_executable": measured.digest(Path(sys._base_executable)),
                   "torch_build": torch.__config__.show(), "versions": versions,
                   "records": records, "files": files, "loaded_native_images": _native_images(measured.digest)})


def _linux_cpu_identity() -> str:
    fields = ("vendor_id", "model name", "cpu family", "model", "stepping")
    cpu = {}
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                if cpu:
                    break
                continue
            key, separator, value = line.partition(":")
            key = key.strip()
            if separator and key in fields and key not in cpu:
                cpu[key] = value.strip()
    except (OSError, UnicodeError) as error:
        raise IdentityError("E_DEP_UNKNOWN", "CPU identity is unavailable") from error
    if not all(cpu.get(name) for name in fields) or not os.cpu_count():
        raise IdentityError("E_DEP_UNKNOWN", "CPU identity is incomplete")
    return digest({"cpu": cpu, "architecture": platform.machine(),
                   "logical_cpus": os.cpu_count(), "os": platform.platform(),
                   "capability": torch.backends.cpu.get_cpu_capability()})


def _device_identity() -> str:
    if sys.platform == "linux":
        return _linux_cpu_identity()
    if sys.platform != "win32":
        raise IdentityError("E_DEP_UNKNOWN", "CPU identity currently supports Windows and Linux only")
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            cpu = {name: str(winreg.QueryValueEx(key, name)[0]).strip()
                   for name in ("ProcessorNameString", "Identifier", "VendorIdentifier")}
    except OSError as error:
        raise IdentityError("E_DEP_UNKNOWN", "CPU identity is unavailable") from error
    if not all(cpu.values()) or not os.cpu_count():
        raise IdentityError("E_DEP_UNKNOWN", "CPU identity is incomplete")
    return digest({"cpu": cpu, "architecture": platform.machine(),
                   "logical_cpus": os.cpu_count(), "os": platform.platform(),
                   "capability": torch.backends.cpu.get_cpu_capability()})


def execution_profile() -> dict:
    """Fresh measured execution settings; its digest is the identity field."""
    if torch.is_autocast_enabled("cpu"):
        raise IdentityError("E_LAYOUT", "CPU autocast is outside the FP32 reference contract")
    subnormal = torch.tensor([torch.finfo(torch.float32).tiny], dtype=torch.float32, device="cpu") * 0.5
    return {"contract": "tiny-cpu-execution-v1", "threads": torch.get_num_threads(),
                   "interop_threads": torch.get_num_interop_threads(),
                   "deterministic": torch.are_deterministic_algorithms_enabled(),
                   "deterministic_warn_only": torch.is_deterministic_algorithms_warn_only_enabled(),
                   "default_dtype": str(torch.get_default_dtype()),
                   "matmul_precision": torch.get_float32_matmul_precision(),
                   "mkldnn": torch.backends.mkldnn.enabled,
                   "mkldnn_deterministic": torch.backends.mkldnn.deterministic,
                   "cpu_autocast": False, "cpu_autocast_dtype": str(torch.get_autocast_dtype("cpu")),
                   "fp32_subnormal_preserved": bool(subnormal[0] != 0),
                   "attention": "causal-full-matmul-step-einsum", "inference_mode": True,
                   "environment": {name: os.environ.get(name, "") for name in (
                       "OMP_NUM_THREADS", "MKL_NUM_THREADS", "MKL_CBWR", "OMP_DYNAMIC",
                       "MKL_DYNAMIC", "ONEDNN_MAX_CPU_ISA", "ATEN_CPU_CAPABILITY")}}


def _execution_identity() -> str:
    return digest(execution_profile())


def _model_configuration(model: TinyTransformer) -> dict:
    if type(model) is not TinyTransformer:
        raise IdentityError("E_MODEL", "Only the exact reference TinyTransformer is supported")
    expected = {"": TinyTransformer, "tokens": nn.Embedding, "positions": nn.Embedding,
                "blocks": nn.ModuleList, "output": nn.Sequential,
                "output.0": nn.LayerNorm, "output.1": nn.Linear}
    for i in range(2):
        for suffix, kind in (("", Block), (".norm", nn.LayerNorm), (".qkv", nn.Linear),
                             (".proj", nn.Linear), (".ff", nn.Sequential),
                             (".ff.0", nn.LayerNorm), (".ff.1", nn.Linear),
                             (".ff.2", nn.GELU), (".ff.3", nn.Linear)):
            expected[f"blocks.{i}{suffix}"] = kind
    modules = dict(model.named_modules())
    if modules.keys() != expected.keys() or any(type(modules[name]) is not kind for name, kind in expected.items()):
        raise IdentityError("E_MODEL", "Unsupported reference module structure")
    config = {}
    for name, module in modules.items():
        if (module.training or module._forward_hooks or module._forward_pre_hooks
                or any(method in module.__dict__ for method in ("forward", "full", "step", "split", "finish", "execution_counts"))):
            raise IdentityError("E_MODEL", "Training, hooks and overridden methods are unsupported")
        settings = {"type": type(module).__name__}
        if type(module) is nn.LayerNorm:
            if type(module.eps) not in (float, int) or not math.isfinite(module.eps) or module.eps <= 0:
                raise IdentityError("E_MODEL", "Invalid normalization epsilon")
            if tuple(module.normalized_shape) != (32,):
                raise IdentityError("E_LAYOUT", "Unsupported normalization geometry")
            if any(value is not None and tuple(value.shape) != (32,) for value in (module.weight, module.bias)):
                raise IdentityError("E_LAYOUT", "Invalid normalization parameter geometry")
            settings.update(shape=list(module.normalized_shape), eps=float(module.eps).hex(),
                            affine=module.elementwise_affine, bias=module.bias is not None)
        elif type(module) is nn.Linear:
            sizes = (32, 96) if name.endswith("qkv") else (32, 32)
            if name.endswith("ff.1") or name == "output.1":
                sizes = (32, 64)
            elif name.endswith("ff.3"):
                sizes = (64, 32)
            if (module.in_features, module.out_features) != sizes or tuple(module.weight.shape) != sizes[::-1]:
                raise IdentityError("E_LAYOUT", "Unsupported linear geometry")
            if module.bias is not None and tuple(module.bias.shape) != (sizes[1],):
                raise IdentityError("E_LAYOUT", "Invalid linear bias geometry")
            settings.update(input=module.in_features, output=module.out_features, bias=module.bias is not None)
        elif type(module) is nn.Embedding:
            if module.max_norm is not None or module.padding_idx is not None or module.sparse or module.scale_grad_by_freq:
                raise IdentityError("E_MODEL", "Unsupported embedding behavior")
            if tuple(module.weight.shape) != (module.num_embeddings, module.embedding_dim):
                raise IdentityError("E_LAYOUT", "Embedding geometry differs from its weights")
            settings.update(vocabulary=module.num_embeddings, width=module.embedding_dim,
                            norm_type=float(module.norm_type).hex())
        elif type(module) is nn.GELU:
            if module.approximate not in ("none", "tanh"):
                raise IdentityError("E_MODEL", "Unsupported activation")
            settings["approximate"] = module.approximate
        config[name] = settings
    # Geometry is fixed by reference.py's split/step/token-validation code.
    if (model.tokens.num_embeddings, model.tokens.embedding_dim,
            model.positions.num_embeddings, model.positions.embedding_dim) != (64, 32, 272, 32):
        raise IdentityError("E_LAYOUT", "Unsupported reference embedding geometry")
    for tensor in model.state_dict().values():
        if tensor.device.type != "cpu" or tensor.dtype != torch.float32 or tensor.layout != torch.strided:
            raise IdentityError("E_LAYOUT", "Producer weights must be CPU FP32 strided tensors")
        if not bool(torch.isfinite(tensor).all()):
            raise IdentityError("E_MODEL", "Producer weights must be finite")
    return {"modules": config, "attention": "full-causal", "position": "learned-absolute",
            "layers": 2, "heads": 2, "head_dim": 16, "layout": "B,H,T,D"}


def _fingerprint_producer(model: TinyTransformer, dependency_lock: str | Path | None) -> EnvironmentFingerprint:
    configuration = _model_configuration(model)
    execution = _execution_identity()
    weights = model_digest(model)
    lock_id, versions = _lock_identity(Path(dependency_lock) if dependency_lock is not None else DEFAULT_LOCK)
    adapter_files = {path.name: _file_digest(path) for path in sorted(Path(__file__).parent.glob("*.py"))}
    return EnvironmentFingerprint.create(
        schema_version="0.1", model_id=MODEL_ID, model_revision=weights,
        weights_digest=weights, config_digest=digest(configuration),
        tokenizer_digest=digest({"contract": "explicit-token-ids-v1", "vocabulary": list(range(64)),
                                 "text_encoding": "none", "special_tokens": [], "normalization": "none"}),
        runtime_name="torch", runtime_version=str(torch.__version__),
        runtime_build_digest=_runtime_identity(versions), adapter_id=ADAPTER_ID,
        adapter_digest=digest(adapter_files), dependency_lock_digest=lock_id,
        device_type="cpu", device_identity=_device_identity(), dtype="float32",
        execution_digest=execution,
    )


def fingerprint_producer(model: TinyTransformer, *, dependency_lock: str | Path | None = None) -> EnvironmentFingerprint:
    """Derive every fingerprint field; unavailable identity raises E_DEP_UNKNOWN."""
    try:
        from .gpt2 import PinnedGPT2, fingerprint
        if type(model) is PinnedGPT2:
            return fingerprint(model, dependency_lock)
        measured = _fingerprint_producer(model, dependency_lock)
        if (model_digest(model) != measured.weights_digest
                or digest(_model_configuration(model)) != measured.config_digest
                or _execution_identity() != measured.execution_digest):
            raise IdentityError("E_DEP_UNKNOWN", "Producer changed during identity measurement")
        return measured
    except IdentityError:
        raise
    except (OSError, ValueError, RuntimeError, AttributeError, TypeError, KeyError) as error:
        raise IdentityError("E_DEP_UNKNOWN", "Required producer identity could not be measured") from error


def check_identity(manifest: StateManifest, producer: EnvironmentFingerprint,
                   candidate: EnvironmentFingerprint, prefix) -> None:
    """Conservative identity-only gate; success is not numerical qualification."""
    try:
        manifest = StateManifest.model_validate(manifest.model_dump(mode="json"))
        producer = EnvironmentFingerprint.model_validate(producer.model_dump(mode="json"))
        candidate = EnvironmentFingerprint.model_validate(candidate.model_dump(mode="json"))
    except (ValueError, AttributeError) as error:
        raise IdentityError("E_SCHEMA", "Invalid identity metadata") from error
    if manifest.producer_fingerprint_id != producer.fingerprint_id:
        raise IdentityError("E_INTEGRITY", "Manifest does not bind the supplied producer fingerprint")
    for field in ("weights_digest", "config_digest", "tokenizer_digest"):
        if getattr(manifest, field) != getattr(producer, field):
            raise IdentityError("E_INTEGRITY", f"Manifest disagrees with producer {field}")
        if getattr(producer, field) != getattr(candidate, field):
            raise IdentityError("E_MODEL", f"Candidate {field} differs from producer")
    from .contracts import for_identity
    try:
        contract = for_identity(producer.model_id)
        if candidate.model_id != producer.model_id:
            raise ValueError('Model identities differ')
    except ValueError as error:
        raise IdentityError('E_MODEL', 'Unsupported model identity') from error
    try:
        contract.validate(prefix)
    except ValueError as error:
        raise IdentityError("E_PREFIX", "Invalid prefix token IDs") from error
    if (manifest.prefix_length != len(prefix) or manifest.prefix_digest != digest(list(prefix))
            or manifest.positions_digest != digest(list(range(len(prefix))))
            or manifest.mask_digest != digest({"kind": "causal", "prefix_length": len(prefix)})):
        raise IdentityError("E_PREFIX", "Prefix, positions or causal-mask identity differs")
    if (manifest.layer_count, manifest.kv_heads, manifest.head_dim, manifest.layout, manifest.dtype) != (contract.layers, contract.heads, contract.head_dim, "B,H,T,D", "float32"):
        raise IdentityError("E_LAYOUT", "Unsupported reference state geometry")
    if producer.fingerprint_id != candidate.fingerprint_id:
        raise IdentityError("E_DEP_UNKNOWN", "Runtime, adapter, device or execution identity changed; requalification required")
