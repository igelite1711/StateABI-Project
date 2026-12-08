"""Run all tests and the demo with fresh, project-local scratch directories."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    storage = root / '.check-runs'
    try:
        # Never reuse pytest's inaccessible per-user directory or an old run.
        # Reject redirected storage before creating any run data there.
        if storage.resolve() != storage:
            raise OSError('Check storage must not be a symlink or junction')
        storage.mkdir(exist_ok=True)
        scratch = Path(tempfile.mkdtemp(prefix='run-', dir=storage))
        temporary = scratch / 'temp'
        temporary.mkdir()
        env = {**os.environ, **{key: str(temporary) for key in ('TEMP', 'TMP', 'TMPDIR')}}
        print(f'Check scratch directory: {scratch}', flush=True)
        commands = (
            ['-m', 'pytest', '-q', '--basetemp', str(scratch / 'pytest'),
             '-o', f'cache_dir={scratch / "cache"}'],
            ['-m', 'stateabi', 'demo'],
        )
        for args in commands:
            result = subprocess.run([sys.executable, *args], cwd=root, env=env)
            if result.returncode:
                return result.returncode
        return 0
    except OSError as error:
        print(f'Local verification could not start: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
