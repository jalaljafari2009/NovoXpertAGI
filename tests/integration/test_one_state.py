# SPDX-License-Identifier: MIT
"""Two commands at once: the outcome is that of one of the two orders.

One command is halted at a place where it reads or writes the journal, and another process runs
the other one there. It finishes, or it waits because the journal is locked. Afterwards both
outputs and the whole journal must equal those of one order.

NOVOX_PLACES=1 halts at every place and takes more than an hour, 5 at every fifth one. By default
it is a small sample. Everything here is invented.
"""
from __future__ import annotations

import json
import multiprocessing
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock

from adapters.readers.origins import admit_story
from applications.cli import v3
from core.orchestration import index as index_module
from core.orchestration.world import Key, World

SCOPE = v3.GRAPH_SCOPE
PEOPLE, RULE = ["Ann", "Cem"], ["son", "sister", "niece"]
FIRST = {"ask": {}, "draft": {}, "pursue": {"budget": 3}}
SECOND = {
    "withdraw --story": ("withdraw", {"story": "told", "by": "Mina", "note": "Told twice"}),
    "withdraw --rule": ("withdraw", {"rule": RULE[:2], "by": "Mina", "note": "A wrong table"}),
    "challenge": ("challenge", {"rule": RULE, "reference": "a book", "by": "Mina"}),
    "teach": ("teach", {"rule": [*RULE[:2], "cousin"], "reference": "a table", "by": "Mina"}),
    "teach the missing rule": ("teach", {"rule": ["sister", "son", "nephew"], "reference": "a table", "by": "Mina"}),
}
STEP = int(os.environ.get("NOVOX_PLACES", 0))
WAIT = .15                                           # Seconds for the other command, which may have to wait.


def run(path, op, fields):
    """What the shipped command does: a result, or the exception that would be a traceback."""
    try:
        return json.loads(json.dumps(v3.handle({"v": 1, "op": op, "world": path, **fields}, {})))
    except Exception as exc:                         # Compared like a result. No order gives one.
        return {"crashed": type(exc).__name__}


def journal(path):
    """Every row of every table, without the lookup tables, which another test compares."""
    with sqlite3.connect(path) as db:
        names = [n for n, in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
                 if not n.startswith(("ix_", "sqlite_"))]
        out = {n: sorted(map(repr, db.execute(f"SELECT * FROM {n}"))) for n in names}
    db.close()
    return out


def worker(pipe):
    """The other process: one command after another, until None comes."""
    for small, path, command in iter(pipe.recv, None):
        with mock.patch.object(index_module, "SMALL", small):
            pipe.send(run(path, *command))


class OneState(unittest.TestCase):
    maxDiff = 2000

    @classmethod
    def setUpClass(cls):
        # A thread of this process will not do: while it waits for the lock, the first command may stand still too.
        spawn = multiprocessing.get_context("spawn")
        cls.pipe, end = spawn.Pipe()
        cls.other = spawn.Process(target=worker, args=(end,), daemon=True)
        cls.other.start()
        end.close()

    @classmethod
    def tearDownClass(cls):
        cls.pipe.send(None)
        cls.other.join(60)
        cls.pipe.close()

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base, self.path = str(Path(folder.name) / "base"), str(Path(folder.name) / "world")
        with World(self.base) as world:
            for name, edges in (("told", [("Ann", "son", "Ben"), ("Ben", "sister", "Cem")]),
                                ("other", [("Ann", "sister", "Dora"), ("Dora", "son", "Eli")])):
                source, _ = admit_story(world, v3.OWNER, SCOPE, name, f"Text of {name}.", root=f"peer:{name}", supplier="peer")
                for i, (a, r, b) in enumerate(edges):
                    world.admit_evidence(Key(v3.OWNER, "from peer", "invented/1", f"{name} {i}", 1), "observation", SCOPE,
                                         {"head": a, "relation": r, "tail": b, "source": name},
                                         {"provider": "peer", "supplier": "peer"}, "supported", upstream=[source])
        for by in ("Omid", "Sara"):
            out = run(self.base, "teach", {"rule": RULE, "reference": f"book of {by}", "by": by})
            self.assertTrue(out["ok"], out)

    def start(self):
        shutil.copy(self.base, self.path)

    def orders(self, first, second):
        """The two results that are allowed: ((first, second), journal)."""
        out = []
        for turned in (False, True):
            self.start()
            pair = [run(self.path, *command) for command in ((second, first) if turned else (first, second))]
            out.append((pair[::-1] if turned else pair, journal(self.path)))
        return out

    def halted(self, first, second, place):
        """(result, did the first reach the place, did the second finish while the first was halted)."""
        self.start()
        seen, done, connect = 0, False, sqlite3.connect

        def look(statement):
            nonlocal seen, done
            if statement.startswith("--"):
                return
            seen += 1
            if seen == place:
                self.pipe.send((index_module.SMALL, self.path, second))
                done = self.pipe.poll(WAIT)

        def watched(*args, **kwargs):
            db = connect(*args, **kwargs)
            if args[0] == self.path:
                db.set_trace_callback(look)
            return db
        with mock.patch.object(sqlite3, "connect", watched):
            mine = run(self.path, *first)
        if seen < place:
            return None, False, False
        other = self.pipe.recv()
        return ([mine, other], journal(self.path)), True, done

    def places(self, first, second):
        """Halt the first command at its places, and return (halted, overlapping, wrong results)."""
        allowed, wrong, halted, inside = self.orders(first, second), [], 0, 0
        self.start()
        count, connect = [0], sqlite3.connect

        def counted(*args, **kwargs):
            db = connect(*args, **kwargs)
            if args[0] == self.path:
                db.set_trace_callback(lambda s: count.__setitem__(0, count[0] + (not s.startswith("--"))))
            return db
        with mock.patch.object(sqlite3, "connect", counted):
            run(self.path, *first)
        # The first ones open the journal. Only there can the second command finish while the first one waits.
        step = STEP or max(1, count[0] // 6)
        some = sorted({*range(1, 9), *range(9, count[0] + 1, step)})
        for place in some:
            result, reached, overlapped = self.halted(first, second, place)
            if reached:
                halted, inside = halted + 1, inside + overlapped
                if result not in allowed:
                    wrong.append((place, [{k: r.get(k) for k in ("crashed", "status", "reason")} for r in result[0]]))
        return halted, inside, wrong

    def check(self, op, small):
        with mock.patch.object(index_module, "SMALL", small):
            for name, second in SECOND.items():
                # By default only the question that this command can change.
                for question in (PEOPLE, ["Ann", "Eli"]) if STEP else (["Ann", "Eli"] if "missing" in name else PEOPLE,):
                    with self.subTest(op, beside=name, question=question, sliced=not small):
                        first = (op, {"question": question, **FIRST[op]})
                        halted, inside, wrong = self.places(first, second)
                        if STEP:
                            print(op, name, question, "sliced" if not small else "whole", halted, inside, wrong, flush=True)
                        self.assertGreater(halted, 6)
                        self.assertGreater(inside, 0)
                        self.assertEqual(wrong, [])

    def test_a_command_that_stops_at_any_write_leaves_nothing_and_can_be_repeated(self):
        """After the stop the journal is the one from before, and after the repetition that of an undisturbed run."""
        relation = {"relation": ["Ann", "son", "Ben"], "source": "told", "by": "Mina"}
        for name, (op, fields) in {**SECOND, "withdraw --relation": ("withdraw", relation),
                                   "confirm": ("confirm", relation)}.items():
            self.start()
            before = journal(self.path)
            bump, stops, whole = World._bump, [0], (run(self.path, op, fields), journal(self.path))
            self.assertTrue(whole[0]["ok"], whole[0])
            if "note" in fields:                     # Who withdrew it and why must be in what is compared.
                self.assertTrue(any(fields["note"] in row and "Mina" in row for row in whole[1]["records"]), name)
            place = 0
            while True:
                place, seen = place + 1, [0]

                def stop(world):
                    seen[0] += 1
                    if seen[0] == place:
                        raise KeyboardInterrupt
                    return bump(world)
                self.start()
                try:
                    with mock.patch.object(World, "_bump", stop):
                        run(self.path, op, fields)
                    break
                except KeyboardInterrupt:
                    stops[0] += 1
                with self.subTest(name, place=place):
                    self.assertEqual(journal(self.path), before)
                    self.assertEqual((run(self.path, op, fields), journal(self.path)), whole)
            self.assertGreater(stops[0], 0, name)

    def test_ask(self):
        self.check("ask", 64)

    def test_ask_with_a_slice(self):
        self.check("ask", 0)

    def test_draft(self):
        self.check("draft", 64)

    def test_draft_with_a_slice(self):
        self.check("draft", 0)

    def test_pursue(self):
        self.check("pursue", 64)

    def test_pursue_with_a_slice(self):
        self.check("pursue", 0)


if __name__ == "__main__":
    unittest.main()
