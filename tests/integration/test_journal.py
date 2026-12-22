# SPDX-License-Identifier: MIT
"""M1: a private, replayable decision journal survives restarts without new authority."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import sqlite3
import subprocess
import sys
import threading
import unittest

from core.orchestration.journal import (
    AttemptConflict, Journal, JournalError, JournalHistory, UnsupportedSchema, contract_id)
from core.orchestration.planning import search
from research.experiments.orchestration.catalogue import fixed, preview, suite, summary

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = json.loads(
    (ROOT / "research/experiments/orchestration/outcomes.json").read_text(encoding="utf-8"))
SCOPE = "identifier/leading_zero=True"
CHECK = "catalogue-v1"


def rejection(charged=1, against="compact", scope=SCOPE, verifier=CHECK, **extra):
    record = {"v": 1, "skill": "check", "contract": "c-check", "worker": "reviewer",
              "verifier": verifier, "status": "rejected", "charged": charged,
              "scope": scope, "against": against}
    record.update(extra)
    return record


def receipt(status="confirmed", charged=1, skill="read_schema"):
    return {"v": 1, "skill": skill, "contract": "c-" + skill, "worker": "metadata",
            "verifier": "schema-v1", "status": status, "charged": charged,
            "scope": None, "against": None}


def run_case(path, owner, task, value="042", role="identifier", **options):
    """Open a fresh connection for every task, as a restarted process would."""
    with Journal(path) as journal:
        history = JournalHistory(journal, owner, task)
        row = preview(value, role, history, recorder=history.record, **options)
        journal.audit(owner)
        return row


def durable_suite(path, solver=search):
    """The ten reference cases with the shared history held only in SQLite."""
    shared = "owner-a"

    def run(name, value="042", role="identifier", owner=None, **options):
        return run_case(path, owner or "fresh-" + name, name, value, role,
                        solver=solver, **options)

    return {
        "first_objection": run("first_objection", "007", owner=shared),
        "new_id_cold": run("new_id_cold"),
        "new_id_warm": run("new_id_warm", owner=shared),
        "new_quantity": run("new_quantity", role="quantity", owner=shared),
        "missing_role": run("missing_role", role=None),
        "no_judge": run("no_judge", grants=frozenset({"read", "format"})),
        "revoked": run("revoked", revoke=True),
        "budget": run("budget", budget=2),
        "no_reader": run("no_reader", role=None, dictionary="quantity"),
        "new_reader": run("new_reader", role=None, dictionary="quantity", extra_reader=True),
    }


CHILD = """
import json, sys
sys.path.insert(0, sys.argv[1])
from core.orchestration.journal import Journal, JournalHistory
from research.experiments.orchestration.catalogue import preview
path, owner, task, value, role = sys.argv[2:7]
with Journal(path) as journal:
    history = JournalHistory(journal, owner, task)
    row = preview(value, role, history, recorder=history.record)
print(json.dumps({"units": row["units"], "preview": row["preview"],
                  "steps": [e["skill"] for e in row["trace"]]}))
"""

CRASH = """
import os, sys
sys.path.insert(0, sys.argv[1])
from core.orchestration.journal import Journal
journal = Journal(sys.argv[2])
record = {"v": 1, "skill": "check", "contract": "c-check", "worker": "reviewer",
          "verifier": "catalogue-v1", "status": "rejected", "charged": 1,
          "scope": "identifier/leading_zero=True", "against": "compact"}
journal._before_commit = lambda: os._exit(3)
journal.append("owner-a", "t", "a1", 0, record)
"""


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.path = Path(self.tmp.name) / "journal.sqlite"

    def tearDown(self):
        self.tmp.cleanup()

    def child(self, script, *args):
        result = subprocess.run([sys.executable, "-B", "-I", "-c", script, str(ROOT),
                                 str(self.path), *args], capture_output=True, text=True)
        return result

    # 1. Restart: the 007 objection survives a destroyed process and stays scoped.
    def test_objection_survives_process_restart_and_stays_scoped(self):
        first = self.child(CHILD, "owner-a", "t1", "007", "identifier")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(json.loads(first.stdout)["units"], 6)

        def after_restart(owner, task, value="042", role="identifier"):
            result = self.child(CHILD, owner, task, value, role)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

        warm = after_restart("owner-a", "t2")
        self.assertEqual((warm["units"], warm["preview"]), (4, "042"))
        self.assertEqual(warm["steps"], ["read_schema", "preserve", "check"])
        quantity = after_restart("owner-a", "t3", role="quantity")
        self.assertEqual((quantity["units"], quantity["preview"]), (3, "42"))
        other_owner = after_restart("owner-b", "t4")
        self.assertEqual((other_owner["units"], other_owner["preview"]), (6, "042"))
        with TemporaryDirectory() as fresh:
            new_store = run_case(Path(fresh) / "j.sqlite", "owner-a", "t5")
        self.assertEqual(new_store["units"], 6)
        with patch("research.experiments.orchestration.catalogue.CHECK", "catalogue-v2"):
            revised = run_case(self.path, "owner-a", "t6")
        self.assertEqual(revised["units"], 6, "a revised verifier inherits no exclusion")

    def test_restored_outcomes_match_the_uninterrupted_reference_on_all_cases(self):
        for name, solver in (("native", search), ("fixed", fixed)):
            with self.subTest(planner=name), TemporaryDirectory() as tmp:
                restored = summary(durable_suite(Path(tmp) / "j.sqlite", solver))
                self.assertEqual(restored, summary(suite(solver)))
                self.assertEqual(restored, {**REFERENCE["shared"], **REFERENCE[name]})

    # 2. Idempotence and conflicting reuse of an attempt ID.
    def test_exact_retry_returns_the_recorded_result_without_a_second_debit(self):
        with Journal(self.path) as journal:
            first = journal.append("owner-a", "t", "a1", 0, rejection(charged=2))
            again = journal.append("owner-a", "t", "a1", 0, rejection(charged=2))
            later = journal.append("owner-a", "t", "a1", 5, rejection(charged=2))
            self.assertEqual((first.revision, first.duplicate), (1, False))
            self.assertEqual((again.revision, again.duplicate, again.accepted), (1, True, True))
            self.assertTrue(later.duplicate)
            self.assertEqual((journal.head("owner-a"), journal.spent("owner-a")), (1, 2))

    def test_reused_attempt_id_with_different_content_fails_closed(self):
        with Journal(self.path) as journal:
            journal.append("owner-a", "t", "a1", 0, rejection(charged=1))
            with self.assertRaises(AttemptConflict):
                journal.append("owner-a", "t", "a1", 1, rejection(charged=9))
            self.assertEqual((journal.head("owner-a"), journal.spent("owner-a")), (1, 1))
            self.assertEqual(len(journal.events("owner-a")), 1)

    # 3. Concurrent stale writers are charged but their evidence is not accepted.
    def test_stale_writer_is_charged_but_adds_no_evidence(self):
        with Journal(self.path) as a, Journal(self.path) as b:
            seen = b.head("owner-a")
            a.append("owner-a", "t1", "a1", 0, receipt())
            stale = b.append("owner-a", "t2", "a1", seen, rejection(charged=3))
            self.assertFalse(stale.accepted)
            self.assertEqual(a.excluded("owner-a", SCOPE, CHECK), frozenset())
            self.assertEqual((a.head("owner-a"), a.spent("owner-a")), (2, 4))
            a.audit("owner-a")
            with self.assertRaises(JournalError):
                a.append("owner-a", "t3", "a1", 99, receipt())

    def test_parallel_writers_get_unique_revisions_and_one_accepted_write(self):
        barrier = threading.Barrier(6)
        results, errors = [], []

        def write(i):
            try:
                with Journal(self.path) as journal:
                    barrier.wait()
                    results.append(journal.append("owner-a", f"t{i}", "a1", 0,
                                                  rejection(charged=1)))
            except Exception as exc:  # pragma: no cover - reported below
                errors.append(exc)

        Journal(self.path).close()
        threads = [threading.Thread(target=write, args=(i,)) for i in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])
        self.assertEqual(sorted(r.revision for r in results), [1, 2, 3, 4, 5, 6])
        self.assertEqual(sum(r.accepted for r in results), 1)
        with Journal(self.path) as journal:
            self.assertEqual(journal.spent("owner-a"), 6)
            self.assertEqual(journal.excluded("owner-a", SCOPE, CHECK), frozenset({"compact"}))
            journal.audit("owner-a")

    # 4. Interrupted transactions leave no partial promotion and no debit.
    def test_failure_before_commit_rolls_back_everything(self):
        with Journal(self.path) as journal:
            def fail():
                raise RuntimeError("injected")
            journal._before_commit = fail
            with self.assertRaises(RuntimeError):
                journal.append("owner-a", "t", "a1", 0, rejection())
            journal._before_commit = None
            self.assertEqual((journal.head("owner-a"), journal.spent("owner-a")), (0, 0))
            self.assertEqual(journal.excluded("owner-a", SCOPE, CHECK), frozenset())
            self.assertEqual(journal.append("owner-a", "t", "a1", 0, rejection()).revision, 1)

    def test_killed_process_inside_a_transaction_commits_nothing(self):
        with Journal(self.path) as journal:
            journal.append("owner-a", "t0", "a1", 0, receipt())
        result = self.child(CRASH)
        self.assertEqual(result.returncode, 3, result.stderr)
        with Journal(self.path) as journal:
            self.assertEqual((journal.head("owner-a"), journal.spent("owner-a")), (1, 1))
            self.assertEqual(journal.excluded("owner-a", SCOPE, CHECK), frozenset())
            journal.audit("owner-a")

    # 5. Versions fail closed. There is no implicit upgrade or downgrade.
    def test_unknown_schema_and_record_versions_fail_closed(self):
        Journal(self.path).close()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE meta SET value='novoxpert.journal.v2' WHERE key='schema'")
        db.close()
        with self.assertRaises(UnsupportedSchema):
            Journal(self.path)
        other = Path(self.tmp.name) / "other.sqlite"
        with Journal(other) as journal:
            journal.append("owner-a", "t", "a1", 0, rejection())
        with sqlite3.connect(other) as db:
            db.execute("UPDATE events SET record=replace(record, '\"v\":1', '\"v\":2')")
        db.close()
        with Journal(other) as journal, self.assertRaises(UnsupportedSchema):
            journal.replay("owner-a")
        junk = Path(self.tmp.name) / "junk.sqlite"
        junk.write_bytes(b"not a database, just invented bytes" * 4)
        with self.assertRaises(UnsupportedSchema):
            Journal(junk)
        with sqlite3.connect(Path(self.tmp.name) / "foreign.sqlite") as db:
            db.execute("CREATE TABLE notes (x)")
        db.close()
        with self.assertRaises(UnsupportedSchema):
            Journal(Path(self.tmp.name) / "foreign.sqlite")

    def test_records_are_an_allowlist_without_authority(self):
        with Journal(self.path) as journal:
            bad = [
                rejection(grants=["format"]),
                rejection(binding="lambda: 1"),
                {**rejection(), "status": "timeout"},
                {**receipt("worker_or_verifier_error"), "against": "compact",
                 "scope": SCOPE},
                {**rejection(), "scope": None},
                {**rejection(), "charged": -1},
                {**rejection(), "charged": True},
                {**rejection(), "v": 2},
            ]
            for record in bad:
                with self.subTest(record=record), self.assertRaises((JournalError, ValueError)):
                    journal.append("owner-a", "t", "a1", 0, record)
            for ids in (("", "t", "a"), ("o", "t\n", "a"), ("o", "t", "x" * 300)):
                with self.assertRaises(ValueError):
                    journal.append(*ids, 0, rejection())
            self.assertEqual(journal.head("owner-a"), 0)

    # 6. Isolation: owners, scopes and verifier revisions do not leak.
    def test_scope_owner_and_verifier_isolation(self):
        with Journal(self.path) as journal:
            journal.append("owner-a", "t", "a1", 0, rejection())
            self.assertEqual(journal.excluded("owner-a", SCOPE, CHECK), frozenset({"compact"}))
            for owner, scope, verifier in (
                    ("owner-b", SCOPE, CHECK),
                    ("owner-a", "quantity/leading_zero=True", CHECK),
                    ("owner-a", "identifier/leading_zero=False", CHECK),
                    ("owner-a", SCOPE, "catalogue-v2")):
                self.assertEqual(journal.excluded(owner, scope, verifier), frozenset())

    def test_failures_without_evidence_never_exclude_a_skill(self):
        with Journal(self.path) as journal:
            for i, status in enumerate(("worker_or_verifier_error", "stale",
                                        "missing_binding", "invalid_route")):
                journal.append("owner-a", "t", f"a{i}", i, receipt(status, skill="check"))
            self.assertEqual(journal.replay("owner-a"), frozenset())
            self.assertEqual(journal.objections("owner-a"), ())

    # 7. Replay rebuilds evidence only. It dispatches nothing and grants nothing.
    def test_replay_matches_the_projection_and_needs_no_worker_code(self):
        with Journal(self.path) as journal:
            journal.append("owner-a", "t", "a1", 0, rejection())
            journal.append("owner-a", "t", "a2", 1, rejection(against="preserve"))
            projected = frozenset((o.skill, o.scope, o.verifier)
                                  for o in journal.objections("owner-a"))
            self.assertEqual(journal.replay("owner-a"), projected)
        probe = ("import sys; sys.path.insert(0, sys.argv[1]);"
                 "from core.orchestration.journal import Journal;"
                 "j = Journal(sys.argv[2]); j.replay('owner-a'); j.audit('owner-a'); j.close();"
                 "print(sorted(m for m in sys.modules if m.split('.')[0] in "
                 "{'agents', 'adapters', 'research', 'urllib', 'http', 'socket'}))")
        result = self.child(probe)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "[]")

    def test_restored_history_only_narrows_and_caller_grants_rule(self):
        run_case(self.path, "owner-a", "t1", "007")
        rows = run_case(self.path, "owner-a", "t2", grants=frozenset({"read", "judge"}))
        # The journal cannot restore the withdrawn format grant, so nothing runs.
        self.assertEqual((rows["status"], rows["units"], rows["trace"]), ("blocked", 0, []))
        with Journal(self.path) as journal:
            history = JournalHistory(journal, "owner-a", "t3")
            self.assertLessEqual(history.excluded(SCOPE, CHECK), {"compact", "preserve"})
            self.assertFalse(hasattr(history, "grants"))
            with self.assertRaises(JournalError):
                history.observe_failure("preserve", SCOPE, CHECK)

    def test_contract_reference_is_stable_and_sensitive_to_the_declaration(self):
        from research.experiments.orchestration.catalogue import registry
        skills = {b.skill.name: b.skill for b in registry().values()}
        again = {b.skill.name: b.skill for b in registry().values()}
        self.assertEqual(contract_id(skills["compact"]), contract_id(again["compact"]))
        self.assertNotEqual(contract_id(skills["compact"]), contract_id(skills["preserve"]))
        events = None
        run_case(self.path, "owner-a", "t1", "007")
        with Journal(self.path) as journal:
            events = journal.events("owner-a")
        self.assertEqual(events[1].record["contract"], contract_id(skills["compact"]))
        self.assertEqual([e.record["status"] for e in events],
                         ["confirmed", "confirmed", "rejected", "confirmed", "confirmed"])
        self.assertEqual(events[2].record["against"], "compact")

    # 8. The opt-in demonstration leaves the checkout untouched.
    def test_replay_demo_writes_nothing_into_the_checkout(self):
        def snapshot():
            return {p.relative_to(ROOT).as_posix(): p.stat().st_mtime_ns
                    for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts
                    and "__pycache__" not in p.parts}
        before = snapshot()
        result = subprocess.run([sys.executable, "-B", "scripts/orchestration_demo.py",
                                 "--replay-demo"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("restored outcomes match", result.stdout)
        self.assertEqual(snapshot(), before)


if __name__ == "__main__":
    unittest.main()
