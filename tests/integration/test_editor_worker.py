# SPDX-License-Identifier: MIT
from contextlib import closing
from pathlib import Path
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from applications.cli import editor_worker  # noqa: E402
SCRIPT = ROOT / "applications/cli/editor_worker.py"
SCOPE = "a" * 64
DOC = {"before": "def private_a(amount): return amount < 0\n",
       "after": "def private_a(amount): return amount <= 0\n", "language": "python"}
OTHER = "b" * 64
# Invented lines. Both ends name the line, so that a copy that lost one end is found too.
MINE, KEPT = ([f"{word} {i:02}: the invented bakery keeps this bill open, {word} {i:02}" for i in range(20)]
              for word in ("Orchid", "Walnut"))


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

    def test_every_reminder_takes_one_quoted_line_of_the_draft(self):
        """Also one with an invisible line separator, which only a store that came from elsewhere can hold."""
        notes = ["one", *("a%sb" % mark for mark in "\n\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029"), "\u0633\u0644\u0627\u0645 \u0645\u06cc\u200c\u0634\u0648\u062f"]
        text = editor_worker.draft({"status": "complete", "added": 1, "removed": 0, "findings": []}, notes)
        quoted = text[text.index("Owner expectations"):text.index("Next step")].splitlines()[1:-1]
        self.assertEqual([json.loads(line.removeprefix("- ")) for line in quoted], notes)
        self.assertIn(notes[-1], quoted[-1])                             # Readable text stays readable.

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

    def fill(self, *order):
        for scope, note in order:
            self.assertNotIn("error", self.call("remember", scope, note=note))

    def left(self, notes=MINE):
        """Which of these lines can still be read in the store or in a file beside it."""
        data = b"".join(p.read_bytes() for p in self.store.parent.iterdir())
        return [n for n in notes if n[:13].encode() in data or n[-13:].encode() in data]

    def test_forget_leaves_no_text_in_the_file(self):
        orders = {"in turns": [pair for m, k in zip(MINE, KEPT) for pair in ((SCOPE, m), (OTHER, k))],
                  "one after the other": [(SCOPE, m) for m in MINE] + [(OTHER, k) for k in KEPT]}
        for name, order in orders.items():
            with self.subTest(name):
                self.store = self.store.with_name(name + ".sqlite3")
                self.fill(*order)
                answer = self.call("forget")
                self.assertEqual(self.left(), [])
                self.assertEqual(answer, {"v": 1, "op": "forget", "notes": [], "erased": True})
                self.assertEqual(self.call("review", OTHER, **DOC)["notes"], KEPT[::-1])
                self.assertEqual([p.name for p in self.store.parent.iterdir()], [self.store.name])
                self.store.unlink()

    def test_an_older_store_is_cleaned_at_the_next_forget(self):
        for scope in (SCOPE, OTHER):
            with self.subTest("the same file" if scope == SCOPE else "another file"):
                self.fill(*((SCOPE, m) for m in MINE))
                with closing(sqlite3.connect(self.store)) as db, db:
                    # As an older Forget could leave it. Some builds of SQLite overwrite by themselves, so switch that off.
                    db.execute("PRAGMA secure_delete = OFF")
                    db.execute("DELETE FROM checks WHERE scope=?", (SCOPE,))
                self.assertNotEqual(self.left(), [])
                answer = self.call("forget", scope)
                self.assertEqual(self.left(), [])
                self.assertEqual(answer["erased"], True)

    def test_forget_says_when_the_text_may_still_be_there(self):
        self.fill((SCOPE, MINE[0]), (OTHER, KEPT[0]))
        with closing(sqlite3.connect(self.store)) as other:
            other.execute("PRAGMA journal_mode = WAL")                  # Another program keeps the store open.
            other.execute("BEGIN")
            other.execute("SELECT note FROM checks").fetchall()
            self.assertEqual(self.call("forget"), {"v": 1, "op": "forget", "notes": [], "erased": False})
            self.assertEqual(self.left(), [MINE[0]])
        self.assertEqual(self.call("forget")["erased"], True)
        self.assertEqual(self.left(), [])
        self.assertEqual(self.call("review", OTHER, **DOC)["notes"], [KEPT[0]])

    def test_a_locked_store_is_not_called_erased(self):
        self.fill((SCOPE, MINE[0]))
        with closing(sqlite3.connect(self.store, isolation_level=None)) as other:
            other.execute("BEGIN IMMEDIATE")
            self.assertEqual(self.call("forget"), {"v": 1, "error": "storage"})
            self.assertFalse(editor_worker.rebuilt(self.store))
            other.execute("ROLLBACK")
        self.assertEqual(self.call("review", **DOC)["notes"], [MINE[0]])
        self.assertTrue(editor_worker.rebuilt(self.store))

    def test_a_check_works_after_a_save_was_ended_by_force(self):
        self.fill((SCOPE, MINE[0]), (OTHER, KEPT[0]))
        whole, ended = self.store, self.store.parent.parent / "ended" / self.store.name
        with closing(sqlite3.connect(whole, isolation_level=None)) as db:
            db.execute("PRAGMA cache_size = 1")         # So that new pages reach the file before the end of the write.
            db.execute("BEGIN IMMEDIATE")
            db.executemany("INSERT INTO checks(scope,note) VALUES (?,?)", ((SCOPE, f"half {i} " + "x" * 200) for i in range(400)))
            shutil.copytree(whole.parent, ended.parent)     # What is on the disk if the program ends here.
            db.execute("ROLLBACK")
        self.assertIn(b"half", ended.read_bytes())
        self.assertTrue(ended.with_name(ended.name + "-journal").exists())
        self.store = ended
        self.assertEqual(self.call("review", **DOC)["notes"], [MINE[0]])
        self.assertEqual(self.call("handoff", OTHER, includeNotes=True, **DOC)["notes"], [KEPT[0]])
        self.assertEqual([p.name for p in ended.parent.iterdir()], [ended.name])

    def test_forget_without_a_store_creates_none(self):
        self.assertEqual(self.call("forget"), {"v": 1, "op": "forget", "notes": [], "erased": True})
        self.assertFalse(self.store.exists())


if __name__ == "__main__":
    unittest.main()
