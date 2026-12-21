import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "core/world-model"))
import trial


class TrialTests(unittest.TestCase):
    def setUp(self):
        self.report = trial.trial()
        self.by_policy = {(r['case'], r['policy']): r for r in self.report['rows']}

    def test_retry_and_equal_payloads(self):
        self.assertEqual(self.by_policy["retry", "append"]["observed"], {"map": 2})
        self.assertEqual(self.by_policy["retry", "unique-key"]["observed"], {"map": 1})
        self.assertEqual(self.by_policy["different-intents", "unique-key"]["observed"], {"map": 2})

    def test_reuse_loses_an_item(self):
        r = self.by_policy["reused-key", "unique-key"]
        self.assertFalse(r["passed"])
        self.assertEqual(r["expected"], {"map": 1, "compass": 1})
        self.assertEqual(r["observed"], {"map": 1})
        self.assertTrue(self.by_policy["reused-key", "append"]["passed"])

    def test_instability_and_scope(self):
        self.assertFalse(self.by_policy["unstable-key", "unique-key"]["passed"])
        edges = self.report["edges"]
        wrong = {e["source"] for e in edges if e["relation"] == "contradicts"}
        outside = {e["source"] for e in edges if e["relation"] == "out-of-scope"}
        self.assertEqual(wrong, outside)
        self.assertEqual(wrong, {"run/unstable-key/unique-key", "run/reused-key/unique-key"})
        for e in edges:
            self.assertIn(e["source"], self.report["nodes"])
            self.assertIn(e["target"], self.report["nodes"])

    def test_reject_invalid_comparison(self):
        with self.assertRaises(ValueError):
            trial.observe(trial.Case("empty", ()), "append")
        altered = trial.Event("first", "key-1", "compass")
        with self.assertRaises(ValueError):
            trial.observe(trial.Case("ambiguous", (trial.ONE, altered)), "append")

    def test_cli_evidence_replays(self):
        cmd = [sys.executable, "-B", str(ROOT / "core/world-model/trial.py"), "--json"]
        self.assertEqual(self.report, json.loads(subprocess.check_output(cmd)))
