# SPDX-License-Identifier: MIT
"""M3: deliver one local coding task as a checked patch preview on invented data."""
from dataclasses import FrozenInstanceError
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import subprocess
import sys
import threading
import unittest

from adapters.test_runners import fixture
from applications.cli.preview import CANDIDATES, REQUIRED, Task, preview
from core.orchestration.journal import Journal, JournalHistory

ROOT = Path(__file__).resolve().parents[2]


def skills(row):
    return [step["skill"] for step in row["trace"]]


class FixtureAdapterTests(unittest.TestCase):
    def test_a_bare_zero_exit_is_not_a_pass(self):
        self.assertEqual(fixture.to_observation(0, 10, 0, 0).status, "pass")
        self.assertEqual(fixture.to_observation(0, 0, 0, 10).status, "skipped")
        self.assertEqual(fixture.to_observation(0).status, "unknown")
        self.assertEqual(fixture.to_observation(None, 3, 0, 0).status, "interrupted")
        self.assertEqual(fixture.to_observation(1, 3, 0, 0).status, "fail")

    def test_rules_are_data_over_visible_fields_only(self):
        for fields in ((), ("item", "item"), ("logical_id",), ("__class__",)):
            with self.assertRaises(ValueError):
                fixture.check_fields(fields)

    def test_the_check_separates_the_three_candidates(self):
        outcomes = {c["id"]: fixture.run_check(c["fields"], REQUIRED) for c in CANDIDATES}
        self.assertEqual(outcomes["by-item"].failures, ("different-intents",))
        self.assertEqual(outcomes["by-key"].failures, ("reused-key",))
        self.assertEqual((outcomes["by-key-item"].status, outcomes["by-key-item"].skipped),
                         ("pass", 1))
        self.assertEqual(fixture.indistinguishable(REQUIRED + ("unstable-key",)),
                         (("different-intents", "unstable-key"),))


class CodingPreviewTests(unittest.TestCase):
    def test_dry_run_dispatches_nothing_and_explains_the_plan(self):
        with patch("applications.cli.preview.run_check") as check:
            row = preview(Task())
        check.assert_not_called()
        self.assertEqual((row["status"], row["units"], row["trace"]), ("dry_run", 0, []))
        self.assertEqual(row["planned"], ["read_cases", "draft:by-item", "run_check"])
        self.assertEqual(row["missing"], ["cases_known", "patch_draft", "verified_patch"])
        self.assertEqual(row["next_worker"], "case_reader")
        self.assertIn("test_runner", row["workers"])
        self.assertIn('+    "item"', row["first_patch"])
        self.assertIsNone(row["patch"])

    def test_cli_writes_nothing_in_either_mode(self):
        def snapshot():
            return {p.relative_to(ROOT).as_posix(): p.stat().st_mtime_ns
                    for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts
                    and "__pycache__" not in p.parts}
        before = snapshot()
        for args in ([], ["--approve"]):
            result = subprocess.run([sys.executable, "-B", "applications/cli/preview.py", *args],
                                    cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("status   verified", result.stdout)
        self.assertEqual(snapshot(), before)

    def test_approved_run_rejects_rules_that_lose_an_intention_then_verifies(self):
        task = Task()
        row = preview(task, approve=True)
        self.assertEqual(row["status"], "verified")
        self.assertEqual(skills(row), ["read_cases", "draft:by-item", "run_check",
                                       "draft:by-key", "run_check",
                                       "draft:by-key-item", "run_check"])
        self.assertEqual(row["objections"], [
            {"against": "draft:by-item", "failures": ["different-intents"]},
            {"against": "draft:by-key", "failures": ["reused-key"]}])
        self.assertEqual((row["units"], row["missing"]), (11, []))
        self.assertIn('+    "delivery_key",', row["patch"])
        self.assertEqual(row["last_check"]["skipped"], 1, "unstable-key was not requested")
        self.assertEqual(task, Task())
        with self.assertRaises(FrozenInstanceError):
            task.required = ()

    def test_an_indistinguishable_requirement_asks_before_drafting(self):
        row = preview(Task(tuple(sorted(REQUIRED + ("unstable-key",)))), approve=True)
        self.assertEqual((row["status"], row["units"]), ("ask_for_distinction", 1))
        self.assertEqual(row["gaps"], ["indistinguishable:different-intents|unstable-key"])
        self.assertEqual(skills(row), ["read_cases"])

    def test_exhausting_the_candidates_stops_with_typed_gaps(self):
        row = preview(Task(), approve=True, candidates=CANDIDATES[:2])
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(row["gaps"], ["counterexample:draft:by-item",
                                       "counterexample:draft:by-key"])
        self.assertIsNone(row["patch"])

    def test_exhausted_budget_stops_before_and_after_work(self):
        upfront = preview(Task(budget=3), approve=True)
        self.assertEqual((upfront["status"], upfront["units"]), ("insufficient_budget", 0))
        midway = preview(Task(budget=8), approve=True)
        self.assertEqual((midway["status"], midway["units"]), ("insufficient_budget", 7))

    def test_missing_test_permission_never_claims_a_verified_patch(self):
        row = preview(Task(), approve=True, grants=frozenset({"read", "draft"}))
        self.assertEqual((row["status"], row["units"]), ("blocked", 0))
        self.assertIn("permission:run_check", row["gaps"])

    def test_cancellation_before_and_during_work(self):
        early = preview(Task(), approve=True, cancel=lambda: True)
        self.assertEqual((early["status"], early["units"], early["trace"]), ("cancelled", 0, []))
        stop = threading.Event()
        real = fixture.run_check

        def late(fields, required):
            stop.set()  # The owner cancels while the check is still running.
            return real(fields, required)

        with patch("applications.cli.preview.run_check", side_effect=late):
            row = preview(Task(), approve=True, cancel=stop.is_set)
        self.assertEqual(row["status"], "cancelled")
        self.assertEqual(row["trace"][-1], {"skill": "run_check", "outcome": "stale",
                                            "charged": 2})
        self.assertEqual((row["units"], row["objections"], row["patch"]), (4, [], None))

    def test_objections_persist_in_the_private_journal(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.sqlite"
            for task_id, expected_units in (("t1", 11), ("t2", 5)):
                with Journal(path) as journal:
                    history = JournalHistory(journal, "owner-a", task_id)
                    row = preview(Task(), approve=True, history=history,
                                  recorder=history.record)
                    journal.audit("owner-a")
                self.assertEqual((row["status"], row["units"]), ("verified", expected_units))
            self.assertEqual(skills(row), ["read_cases", "draft:by-key-item", "run_check"])
            with Journal(path) as journal:
                other = JournalHistory(journal, "owner-b", "t3")
                fresh = preview(Task(), approve=True, history=other, recorder=other.record)
            self.assertEqual(fresh["units"], 11)


if __name__ == "__main__":
    unittest.main()
