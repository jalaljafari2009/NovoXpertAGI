"""Reproduce the paired audit and check the public example independently."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUDIT = ROOT / "research/experiments/skill-transfer/skill-effect-audit"
COMMAND = [sys.executable, "-B", str(AUDIT / "skill_effect_audit.py")]


class SkillEffectAudit(unittest.TestCase):
    def test_replay_from_unrelated_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([*COMMAND, "--check"], cwd=tmp, check=True)

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            existing = Path(tmp) / "effects.csv"
            existing.write_bytes(b"existing")
            result = subprocess.run([*COMMAND, "--out", tmp], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("fresh, empty", result.stderr)
            self.assertEqual(existing.read_bytes(), b"existing")

    def test_report_matches_task_pairs(self):
        with (AUDIT / "results/paired.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        keys = {(r["group"], r["task"], r["budget"], r["macro"]) for r in rows}
        self.assertEqual(len(rows), 5160)
        self.assertEqual(len(keys), len(rows))
        for row in rows:
            for col in ("ops_full", "ops_without"):
                self.assertTrue(0 <= int(row[col]) <= int(row["budget"]))

        target = [r for r in rows if r["suite"] == "wrapped"
                  and r["macro"] == "normalize casefold strip_edges"]
        for cap, expected in [("600", (42, 42, 2, 2, 21, 15)),
                              ("1500", (105, 111, 11, 17, 30, 22))]:
            with self.subTest(cap=cap):
                suite = [r for r in target if r["budget"] == cap]
                self.assertEqual(len(suite), 364)
                passes = {int(r["task"]) for r in suite if r["full"] == "pass"}
                reduced = {int(r["task"]) for r in suite if r["without"] == "pass"}
                failures = [sum(r[arm] == "hidden_fail" for r in suite)
                            for arm in ("full", "without")]
                self.assertEqual((len(passes), len(reduced), len(passes - reduced),
                                  len(reduced - passes), *failures), expected)
                if cap == "600":
                    self.assertEqual(passes - reduced, {23, 287})
                    self.assertEqual(reduced - passes, {66, 298})
