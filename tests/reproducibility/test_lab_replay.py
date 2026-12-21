"""Rebuild all six synthetic result files outside the source tree."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

LAB = Path(__file__).resolve().parents[2] / "research/experiments/skill-transfer/lab"


class Results(unittest.TestCase):
    def test_frozen_lab_matches_clean_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("experiment.py", "fixtures.py", "skills.py", "robustness.py"):
                shutil.copy2(LAB / name, tmp)
            for script in ("experiment.py", "robustness.py"):
                subprocess.run([sys.executable, "-B", script], cwd=tmp,
                               check=True, stdout=subprocess.PIPE)
            expected, actual = LAB / "results", Path(tmp) / "results"
            self.assertEqual(len(list(expected.iterdir())), 6)
            self.assertEqual({p.name for p in expected.iterdir()}, {p.name for p in actual.iterdir()})
            for path in expected.iterdir():
                with self.subTest(file=path.name):
                    self.assertEqual(path.read_text("utf-8"), (actual / path.name).read_text("utf-8"))
