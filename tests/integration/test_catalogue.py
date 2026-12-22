# SPDX-License-Identifier: MIT
"""Exercise the public demo, its matched control and its recorded limitations."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from core.orchestration.evidence import LocalHistory
from research.experiments.orchestration.catalogue import fixed, preview, suite, summary

ROOT = Path(__file__).resolve().parents[2]


class CatalogueTests(unittest.TestCase):
    def test_cold_and_warm(self):
        rows = suite()
        cold = rows["new_id_cold"]
        warm = rows["new_id_warm"]
        self.assertEqual(cold["preview"], warm["preview"])
        self.assertEqual((cold["units"], warm["units"]), (6, 4))
        self.assertEqual(cold["trace"][2]["outcome"], "rejected")
        self.assertIn("compact", warm["trace"][1]["excluded"])
        self.assertFalse(rows["new_quantity"]["trace"][1]["excluded"])
        self.assertEqual(rows["new_quantity"]["preview"], "42")

    def test_fixed_and_linked_have_the_same_memory(self):
        plain, linked = summary(suite(fixed)), summary(suite())
        self.assertEqual([k for k in linked if linked[k] != plain[k]], ["new_reader"])
        self.assertEqual(plain["new_reader"]["status"], "ask_for_role")
        self.assertEqual(linked["new_reader"]["steps"], ["read_dictionary", "compact", "check"])
        self.assertEqual(linked["new_reader"]["preview"], "42")

    def test_new_reader_can_handle_identifiers_and_recover_from_a_failed_check(self):
        row = preview("0007", None, LocalHistory(), dictionary="identifier", extra_reader=True)
        self.assertEqual(row["preview"], "0007")
        self.assertEqual(row["trace"][0]["worker"], "dictionary_reader")
        self.assertEqual(row["trace"][2]["outcome"], "rejected")

    def test_exhaustion_cannot_return_rejected_draft(self):
        row = preview("001", "identifier", LocalHistory(), budget=3)
        self.assertIsNone(row["preview"])
        self.assertEqual((row["units"], row["status"]), (3, "insufficient_budget"))

    def test_default_summary_without_any_site_packages_or_working_directory_dependency(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("native", "fixed"):
                command = [sys.executable, "-I", "-B", "-S", str(ROOT / "scripts/orchestration_demo.py"),
                           "--planner", name, "--check"]
                result = subprocess.run(command, cwd=folder, capture_output=True, text=True, check=True)
                self.assertIn("10 outcomes", result.stdout)

    def test_rejections_are_private_to_one_history(self):
        a, b = LocalHistory(), LocalHistory()
        preview("007", "identifier", a)
        self.assertTrue(a.rows)
        self.assertFalse(b.rows)
        self.assertEqual(preview("00", "quantity", b)["preview"], "0")

    def test_invalid_data(self):
        for value in ("", "3.2", "-20", "100000000", "text"):
            with self.assertRaises(ValueError):
                preview(value, "quantity", LocalHistory())
        with self.assertRaises(ValueError):
            preview("123", "identifier", LocalHistory(), dictionary="quantity")
