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


class PackagedRuntime(unittest.TestCase):
    def test_v3_operation_runs_from_the_packaged_file_list_alone(self):
        import json
        import sys
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for name, path in build.inputs().items():
                if name.startswith("runtime/"):
                    dst = Path(tmp) / name
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, dst)
            request = {"v": 1, "op": "v3", "scope": "0" * 64, "request": {
                "v": 1, "op": "check", "initial": 1000, "execute": True,
                "implementation": "none", "orders": [["shop-a", 27, 100, "api"]] * 2}}
            worker = Path(tmp) / "runtime/applications/cli/editor_worker.py"
            out = subprocess.run([sys.executable, "-I", "-S", "-B", str(worker),
                                  str(Path(tmp) / "store.sqlite3")], input=json.dumps(request),
                                 capture_output=True, text=True, timeout=30, cwd=tmp)
            result = json.loads(out.stdout)
        self.assertEqual(result.get("result", {}).get("decision"), "rejected", result)
        self.assertEqual(result["result"]["provider"], "fixture")


if __name__ == "__main__":
    unittest.main()
