# SPDX-License-Identifier: MIT
from pathlib import Path
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "applications/cli/editor_worker.py"
SCOPE = "a" * 64
DOC = {"before": "def private_a(amount): return amount < 0\n",
       "after": "def private_a(amount): return amount <= 0\n", "language": "python"}


class EditorWorker(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Path(tmp.name).resolve() / "with # space" / "checks.sqlite3"

    def call(self, op, scope=SCOPE, **extra):
        data = dict(v=1, scope=scope, op=op, **extra)
        proc = subprocess.run([sys.executable, "-I", "-S", "-B", str(SCRIPT), str(self.store)],
                              cwd=self.store.parent.parent, input=json.dumps(data).encode(),
                              capture_output=True, timeout=12, check=True)
        self.assertEqual(proc.stderr, b"")
        return json.loads(proc.stdout)

    def test_read_does_not_create_store(self):
        result = self.call("review", **DOC)
        self.assertEqual(result["report"]["route"], ["compare_lines", "inspect_python"])
        self.assertNotIn("private_a", json.dumps(result))
        self.assertFalse(self.store.exists())

    def test_restart_isolation_idempotence_forget(self):
        for _ in range(2):
            self.assertEqual(self.call("remember", note="Check zero")["notes"], ["Check zero"])
        self.assertEqual(self.call("review", "b" * 64, **DOC)["notes"], [])
        self.assertEqual(self.call("review", **DOC)["report"]["route"][0], "recall_checks")
        self.assertEqual(self.call("forget")["notes"], [])
        self.assertNotIn("recall_checks", self.call("review", **DOC)["report"]["route"])

    def test_export_requires_explicit_choice(self):
        note = "Private reminder \u00e9"
        self.call("remember", note=note)
        clean = self.call("handoff", includeNotes=False, **DOC)
        rich = self.call("handoff", includeNotes=True, **DOC)
        self.assertNotIn(note, json.dumps(clean, ensure_ascii=False))
        self.assertNotIn("recall_checks", clean["report"]["route"])
        self.assertIn(note, rich["draft"])
        self.assertNotIn("private_a", rich["draft"])
        self.assertNotIn(SCOPE, rich["draft"])
        self.assertIn("No tests were run", clean["draft"])

    def test_reject_invalid_and_oversized_messages(self):
        for op, extra in (("remember", {"note": "x" * 281}), ("remember", {"note":"\n"}),
                          ("review", {**DOC, "after":"Z" * 204801}),
                          ("handoff", {**DOC, "includeNotes":"true"}),
                          ("review", {**DOC, "unexpected":"untrusted"}), ("run", {})):
            with self.subTest(op=op):
                self.assertEqual(self.call(op, **extra), {"v":1, "error":"invalid"})
        self.assertFalse(self.store.exists())

    def test_unknown_schema_preserved(self):
        self.call("remember", note="Keep this")
        with sqlite3.connect(self.store) as db:
            db.execute("PRAGMA user_version = 50")
        db.close()
        self.assertIn("error", self.call("forget"))
        with sqlite3.connect(self.store) as db:
            self.assertEqual(db.execute("SELECT note FROM checks").fetchone(), ("Keep this",))
        db.close()

    def test_limit_rolls_back_insert(self):
        self.call("remember", note="0")
        with sqlite3.connect(self.store) as db:
            db.executemany("INSERT INTO checks(scope,note) VALUES (?,?)",
                           [(SCOPE, str(i)) for i in range(1, 20)])
        db.close()
        self.assertEqual(self.call("remember", note="21")["error"], "capacity")
        self.assertEqual(len(self.call("review", **DOC)["notes"]), 20)


if __name__ == "__main__":
    unittest.main()
