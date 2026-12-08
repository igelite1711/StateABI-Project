"""Exercise runner subprocess isolation without needing the model dependencies.

The tiny child modules below are explicit runner test doubles, not substitute
StateABI/pytest results. The real runner still invokes the entire actual suite.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHILD = '''
import json, os, pathlib, sys, tempfile
root = pathlib.Path.cwd()
temporary = pathlib.Path(tempfile.gettempdir())
assert temporary.is_relative_to(root / '.check-runs')
assert os.environ['TEMP'] == os.environ['TMP'] == os.environ['TMPDIR']
with tempfile.TemporaryFile() as stream:
    stream.write(b'write probe')
with (root / 'children.jsonl').open('a') as stream:
    stream.write(json.dumps({'child': __name__, 'file': __file__, 'args': sys.argv[1:], 'temp': str(temporary)}) + '\\n')
'''


class TestCheckRunner(unittest.TestCase):
    def setUp(self):
        # Explicit project-local base: these tests also avoid the denied user temp.
        storage = ROOT / '.check-runs'
        if storage.resolve() != storage:
            self.fail('Check test storage must not be redirected')
        storage.mkdir(exist_ok=True)
        self.folder = tempfile.TemporaryDirectory(prefix='runner-test-', dir=storage)
        self.root = Path(self.folder.name).resolve()
        # Validate the absolute cleanup target before registering recursive cleanup.
        assert self.root.is_relative_to(ROOT.resolve())
        self.addCleanup(self.folder.cleanup)
        (self.root / 'scripts').mkdir()
        shutil.copyfile(ROOT / 'scripts/check.py', self.root / 'scripts/check.py')
        (self.root / 'pytest.py').write_text(CHILD + '\nraise SystemExit(int(os.environ.get("CHECK_TEST_PYTEST_EXIT", "0")))\n')
        (self.root / 'stateabi.py').write_text(CHILD + '\nraise SystemExit(int(os.environ.get("CHECK_TEST_DEMO_EXIT", "0")))\n')
        self.old_temp = self.root / 'old-temp-is-a-file'
        self.old_temp.write_text('preserve')
        (self.root / '.pytest_cache').write_text('preserve cache path')

    def run_check(self, **overrides):
        env = {**os.environ, 'PYTHONPATH': str(self.root),
               **{key: str(self.old_temp) for key in ('TEMP', 'TMP', 'TMPDIR')},
               **overrides}
        return subprocess.run([sys.executable, str(self.root / 'scripts/check.py')],
                              cwd=self.root, env=env, capture_output=True,
                              text=True, timeout=30)

    def calls(self):
        return [json.loads(line) for line in (self.root / 'children.jsonl').read_text().splitlines()]

    def test_local_temp_and_cache_ignore_unusable_old_locations(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.calls()
        self.assertEqual(len(calls), 2)
        self.assertEqual(Path(calls[0]['file']).name, 'pytest.py')
        self.assertEqual(Path(calls[1]['file']).name, 'stateabi.py')
        self.assertEqual(calls[1]['args'], ['demo'])
        args = calls[0]['args']
        base = Path(args[args.index('--basetemp') + 1])
        self.assertEqual(base.parent, Path(calls[0]['temp']).parent)
        self.assertIn(f'cache_dir={base.parent / "cache"}', args)
        self.assertEqual(self.old_temp.read_text(), 'preserve')
        self.assertEqual((self.root / '.pytest_cache').read_text(), 'preserve cache path')

    def test_pytest_failure_stops_demo_and_preserves_exit(self):
        result = self.run_check(CHECK_TEST_PYTEST_EXIT='2')
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(len(self.calls()), 1)

    def test_demo_failure_is_not_reported_as_success(self):
        result = self.run_check(CHECK_TEST_DEMO_EXIT='7')
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(len(self.calls()), 2)

    def test_repeated_runs_do_not_reuse_or_remove_scratch(self):
        for _ in range(2):
            result = self.run_check()
            self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.calls()
        self.assertNotEqual(calls[0]['temp'], calls[2]['temp'])
        self.assertTrue(Path(calls[0]['temp']).is_dir())
        self.assertTrue(Path(calls[2]['temp']).is_dir())


if __name__ == '__main__':
    unittest.main()
