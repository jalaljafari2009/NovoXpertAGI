"""Test the observable CLI boundary with synthetic private inputs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[2] / "research/experiments/skill-transfer/graph.py"


class Boundary(unittest.TestCase):
    def test_local_marker_is_absent_and_preview_is_not_an_export(self):
        with tempfile.TemporaryDirectory() as temp:
            cwd = Path(temp)
            marker = "SYNTHETIC_PRIVATE_MARKER"
            local = cwd / "local.json"
            local.write_text(json.dumps([[marker + "\u06f1\u06f2", marker + "12"]]), encoding="utf-8")
            def invoke(*args):
                return subprocess.check_output([sys.executable, "-B", str(CLI), *args],
                                               cwd=cwd, text=True)
            invoke("learn", "local.json")
            preview = invoke("preview", "1")
            self.assertFalse(list(cwd.rglob("*.packet")))
            self.assertNotIn(marker, preview + invoke("show"))
            invoke("export", "1", "demo.packet", "--approve", preview.split()[-1])
            self.assertEqual(json.loads((cwd / "demo.packet").read_bytes()),
                             {"format": "osg-text-1", "ops": ["ascii_digits"], "verdict": "pass"})
