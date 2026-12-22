# SPDX-License-Identifier: MIT
"""E1 regression: packaged editor files must have identical bytes on every platform.

On Windows, Git commonly checks out text with CRLF line endings. Without an explicit
eol attribute a local build differs from the reviewed VSIX and verify-only fails.
"""
from pathlib import Path
import importlib.util
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("build_vscode", ROOT / "scripts/build_vscode.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class PackagedLineEndings(unittest.TestCase):
    def test_every_packaged_file_is_checked_out_with_lf(self):
        for name, path in build.inputs().items():
            with self.subTest(name=name):
                self.assertNotIn(b"\r\n", path.read_bytes())

    @unittest.skipUnless(shutil.which("git") and (ROOT / ".git").exists(), "needs a Git checkout")
    def test_git_attributes_pin_lf_for_every_packaged_file(self):
        names = [str(path.relative_to(ROOT)) for path in build.inputs().values()]
        names += ["tests/editor/actions.test.cjs", "tests/editor/host.cjs"]
        out = subprocess.run(["git", "check-attr", "eol", "--", *names], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
        for line in out.splitlines():
            with self.subTest(line=line):
                self.assertTrue(line.endswith(": eol: lf"), line)


if __name__ == "__main__":
    unittest.main()
