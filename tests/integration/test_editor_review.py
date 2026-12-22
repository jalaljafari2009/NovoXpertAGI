# SPDX-License-Identifier: MIT
"""Offline editor adapter checks using synthetic strings and the real planner."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

from agents.orchestrator.dispatch import Receipt
from applications.cli import editor_review as editor


def kinds(report):
    return [finding["kind"] for finding in report["findings"]]


class EditorReviewTests(unittest.TestCase):
    def test_planner_and_checked_dispatch_advance_one_revision_per_step(self):
        old = "def valid(value):\n    return value < 7\n"
        new = old.replace("<", "<=")
        with patch.object(editor, "decide", wraps=editor.decide) as plan, \
                patch.object(editor, "dispatch", wraps=editor.dispatch) as run:
            report = editor.review(old, new, "python", ["Review the edge."])
        self.assertEqual(report["route"], ["recall_checks", "compare_lines", "inspect_python"])
        self.assertEqual(run.call_count, 3)
        self.assertEqual([call.args[0].revision for call in plan.call_args_list], [0, 1, 2, 3])
        self.assertEqual(report["status"], "reviewed")
        self.assertEqual((report["added"], report["removed"]), (1, 1))
        self.assertEqual(kinds(report), ["boundary"])
        self.assertIn("includes equality", report["findings"][0]["message"])
        self.assertEqual(report["findings"][0]["line"], 2)
        self.assertIn("unverified", report["gaps"][0])
        self.assertTrue(any("reminders" in gap for gap in report["gaps"]))

    def test_unconfirmed_receipt_stops_and_discards_unchecked_value(self):
        with patch.object(editor, "dispatch", return_value=Receipt("stale", value="secret")):
            report = editor.review("", "x=1", "python", [])
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["route"], [])
        self.assertEqual(report["findings"], [])
        self.assertNotIn("secret", json.dumps(report))

    def test_unchanged_with_crlf(self):
        report = editor.review("x = 1\r\n", "x = 1\n", "python", [])
        self.assertEqual(report["status"], "unchanged")
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["route"], ["compare_lines"])
        self.assertIn(editor.NO_TESTS, report["gaps"])

    def test_scope_and_direction(self):
        old = "def a(x): return x >= 1\ndef b(x): return x >= 1"
        report = editor.review(old, old.replace(">=", ">", 1), "python", [])
        self.assertIn("excludes equality", report["findings"][0]["message"])
        self.assertEqual(report["findings"][0]["line"], 1)
        self.assertNotIn("boundary", kinds(editor.review(old, old.replace(">=", "<"), "python", [])))
        self.assertNotIn("boundary", kinds(editor.review(old, old.replace(">= 1", "> 2"), "python", [])))

    def test_removed_and_weakened_checks(self):
        old = ("def test_a(): assert x\n"
               "def test_b(): assert x\n"
               "def test_c(): assert x\n"
               "def test_d(): assert x\n")
        new = ("@pytest.mark.skip(reason='ignore')\ndef test_b(): assert x\n"
               "def test_c(): pass\n"
               "def test_d(): assert True\n")
        report = editor.review(old, new, "python", [])
        self.assertCountEqual(kinds(report),
                              ["removed_test", "skipped_test", "fewer_assertions", "weak_assertion"])
        self.assertTrue(all(1 <= f["line"] <= 4 for f in report["findings"]))
        self.assertEqual(kinds(editor.review("def test_a(): pass", "", "python", [])), ["removed_test"])

    def test_non_python_is_line_only(self):
        report = editor.review("first\nold\n", "first\nnew\nthird\n", "typescript", [])
        self.assertEqual((report["added"], report["removed"]), (2, 1))
        self.assertEqual(report["findings"][0]["line"], 2)
        self.assertEqual(report["route"], ["compare_lines"])
        self.assertTrue(any("Only line" in gap for gap in report["gaps"]))

    def test_no_execution_or_source_echo_even_on_parse_failure(self):
        hidden = "PRIVATE_MARKER_8287"
        old = "def hidden_" + hidden + "(): pass"
        current = "raise RuntimeError('" + hidden + "')\n"
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            good = editor.review(old, current, "python", [hidden])
            bad = editor.review(old, current + hidden + "(", "python", [hidden])
            repaired = editor.review(hidden + "(", current, "python", [])
        self.assertEqual(good["status"], "reviewed")
        self.assertEqual(bad["status"], "incomplete")
        self.assertEqual(kinds(bad), ["syntax"])
        self.assertEqual(repaired["status"], "incomplete")
        self.assertNotIn(hidden, json.dumps([good, bad, repaired]) + errors.getvalue())

    def test_input_and_output_bounds(self):
        for old in ("x" * (editor.MAX_BYTES + 1), "x\n" * (editor.MAX_LINES + 1), "a\x00b"):
            report = editor.review(old, "", "python", [])
            self.assertEqual(report["status"], "incomplete")
            self.assertEqual(report["route"], [])
        large = editor.review("a\nb\n" * 2000, "b\na\n" * 2000, "text", [])
        self.assertEqual(large["status"], "incomplete")
        self.assertEqual((large["added"], large["removed"]), (4000, 4000))
        report = editor.review("", "assert True\n" + "\n".join(
            f"def test_{n}(): assert True" for n in range(20)), "python", [])
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(len(report["findings"]), editor.MAX_FINDINGS)


if __name__ == "__main__":
    unittest.main()
