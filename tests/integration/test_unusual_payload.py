# SPDX-License-Identifier: MIT
"""One bad record never silences the brain, and it never disappears without a word.

Records of every wrong shape stand beside a sound graph. Every command must give the same result
as without them, and name each of them. Everything here is invented.
"""
from __future__ import annotations

import contextlib
import io
from itertools import count
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

from adapters.readers import sharing
from adapters.readers.origins import admit_story, open_reference
from adapters.readers.teachings import observe_received
from adapters.readers.world_bridge import store_reading
from applications.cli import install, v3
from core.orchestration import index as index_module, shape
from core.orchestration.index import NoIndex
from core.orchestration.reader import Binding, Reading, ReadResult, Region
from core.orchestration.world import Key, World, digest
from core.orchestration import world as world_module

SCOPE, RULE = v3.GRAPH_SCOPE, ["son", "sister", "niece"]
KEY = Key(v3.OWNER, "from:peer", "invented/1", "told 0", 1).text
SOUND = {                                                      # One right payload of every form.
    "relation": {"head": "Ann", "relation": "son", "tail": "Ben", "source": "told"},
    "origin": {"schema": "novoxpert.origin/1", "kind": "story", "name": "told", "root": "peer:x"},
    "teaching": {"schema": v3.TAUGHT, "rule": RULE, "taught_by": "Omid", "story": None, "reference": "a book",
                 "note": None, "origin_roots": ["peer:x"]},
    "challenge": {"schema": "novoxpert.rule-challenge/1", "refutes": RULE, "challenged_by": "Sara", "story": None,
                  "reference": "a book", "note": None, "origin_roots": ["peer:x"]},
    "confirmation": {"schema": "novoxpert.rule-confirmation/1", "confirms": RULE, "pairs": [[KEY, KEY]]},
    "refutation": {"schema": "novoxpert.rule-refutation/1", "refutes": RULE, "pairs": [[KEY, KEY]]},
    "share": {"schema": "novoxpert.share/1", "as": "Ann", "identity": ["check", "x"], "rule": RULE, "check": "x",
              "count": 0, "taken_back": False},
    "rule": {"compose": RULE[:2], "result": "cousin", "depends_on": [KEY]},
    "check": {"confirmed": KEY, "confirmed_by": "Mina", "note": None},
    "withdrawal": {"withdrawn": KEY, "withdrawn_by": "Mina", "note": None},
    "withdrawn origin": {"withdrawn_origin": "peer:x", "withdrawn_by": "Mina", "note": None},
}
KINDS = {"rule": "lesson", "confirmation": "lesson", "refutation": "lesson", "share": "decision", "withdrawal": "objection",
         "withdrawn origin": "objection"}
WRONG = {"a list": [1, ["x"]], "a number": 7, "nothing": None, "an object": {"a": {"b": 1}}, "a long text": "x" * 20000}


def wrong_shapes():
    """(name, kind, payload) of everything that differs from a sound record in one place."""
    for form, sound in SOUND.items():
        kind = KINDS.get(form, "observation")
        yield form + " in a list", kind, [sound]
        needed = {f for f in sound if shape.fault({k: v for k, v in sound.items() if k != f})}
        for field in sound:
            if field in needed and field not in ("schema", "head", "compose", "confirmed", "withdrawn", "withdrawn_origin"):
                yield f"{form} without {field}", kind, {k: v for k, v in sound.items() if k != field}
            for name, value in WRONG.items():
                payload = dict(sound, **{field: value})
                if not ((name, field) == ("a number", "count") or name == "nothing" and field in ("name", "story", "reference", "note", "depends_on")
                        or field in ("note", "taken_back", "confirmed_by") and form not in ("teaching", "challenge", "share")):
                    yield f"{form}, {field} is {name}", kind, payload
        if "schema" in sound:
            yield form + " of an unknown schema", kind, dict(sound, schema="novoxpert.nonsense/9")


def doubted(payload):
    """A challenge or a refutation that still says which rule it doubts. It goes on holding this rule."""
    return type(payload) is dict and payload.get("schema") in (SOUND["challenge"]["schema"], SOUND["refutation"]["schema"]) and (
        payload.get("refutes") == RULE)


def without_index():
    return mock.patch.object(world_module, "Index", NoIndex)


class UnusualPayload(unittest.TestCase):
    maxDiff = 3000

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder, self.base = Path(folder.name), str(Path(folder.name) / "base")
        with World(self.base) as w:
            for name, edges in (("told", [("Ann", "son", "Ben"), ("Ben", "sister", "Cem")]),
                                ("other", [("Ann", "sister", "Dora"), ("Dora", "son", "Eli")])):
                source, _ = admit_story(w, v3.OWNER, SCOPE, name, f"Text of {name}.", root=f"peer:{name}", supplier="peer")
                for i, (a, r, b) in enumerate(edges):
                    w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", f"{name} {i}", 1), "observation", SCOPE,
                                     {"head": a, "relation": r, "tail": b, "source": name},
                                     {"provider": "peer", "supplier": "peer"}, "supported", upstream=[source])
            self.source, _ = admit_story(w, v3.OWNER, SCOPE, "far", "Text of far.", root="peer:far", supplier="peer")
            admit_story(w, v3.OWNER, SCOPE, "copy", "Text of told.", root="peer:copy", supplier="peer")
        self.run_on(self.base, "teach", rule=RULE, reference="a book", by="Omid")
        package = install.load("family-rules-1")               # A few of its rules, because each one is a command.
        few = mock.patch.object(install, "load", lambda name: dict(package, rules=package["rules"][:6]))
        few.start()
        self.addCleanup(few.stop)
        self.expected, self.name = [], "Fay"
        reader = mock.patch.object(v3, "ErgtReader", lambda **_: self)
        reader.start()
        self.addCleanup(reader.stop)

    def read(self, region, context=None):
        """Stands in for a reader. It finds the same two relations in every text."""
        found = (Binding("Ann", self.name, "son", (0, 1)), Binding(self.name, "Gil", "sister", (0, 1)))
        return ReadResult("fixture", "proposed", "stub", v3.READ_TASKS[region.task] + "/stub", "sha256:" + "0" * 64,
                          Reading(region.source, found))

    def run_on(self, path, op, **fields):
        numbers = count()
        with mock.patch.object(sharing, "token_hex", lambda n: digest([op, next(numbers)])[:2 * n]):
            return json.loads(json.dumps(v3.handle({"v": 1, "op": op, "world": path, **fields}, {})))

    def commands(self):
        file = self.folder / "lesson.json"
        if not file.exists():
            file.write_bytes(sharing.pack({
                "schema": sharing.FORMAT, "kind": "lesson", "publisher": "Alice", "scope": SCOPE, "rule": ["sister", "son", "nephew"],
                "teachings": [{"check": "0" * 32, "origins": ["reference:" + "1" * 64]}]}))
        relation = {"relation": ["Ann", "son", "Ben"], "source": "told", "by": "Mina"}
        return [("read", {"task": "kinship_text", "text": "Invented.", "source": "new", "context": {"question": ["Ann", "Gil"]}}),
                ("ask", {"question": ["Ann", "Cem"]}), ("ask", {"question": ["Ann", "Eli"]}), ("draft", {"question": ["Ann", "Cem"]}),
                ("draft", {"question": ["Ann", "Eli"]}), ("pursue", {"question": ["Ann", "Eli"], "budget": 2}),
                ("confirm", relation), ("teach", {"rule": RULE, "story": "other", "by": "Sara"}),
                ("challenge", {"rule": RULE, "reference": "a table", "by": "Nima"}), ("share", {"rule": RULE, "as": "Ben"}),
                ("receive", {"file": str(file), "from": "Alice", "accept": True}),
                ("install", {"package": "family-rules-1", "by": "Mina"}),
                ("withdraw", relation), ("withdraw", {"rule": RULE[:2], "by": "Mina"}), ("withdraw", {"story": "told", "by": "Mina"}),
                ("release", {"origin": "peer:copy", "by": "Mina", "note": "Two"}), ("ask", {"question": ["Ann", "Cem"]})]

    def beside(self, bad):
        path = str(self.folder / "bad")
        shutil.copy(self.base, path)
        with World(path) as w:
            for number, (_, kind, payload) in enumerate(bad):
                done = w.admit_evidence(Key(v3.OWNER, "from:Zoe", "invented/1", f"bad {number}", 1), kind, SCOPE, payload,
                                        {"provider": "peer", "supplier": "Zoe"}, "supported", upstream=[self.source])
                self.assertEqual(done.outcome, "imported")
        return path

    def check(self, bad):
        """Run every command in turn on both journals. Return what the last ``ask`` could not read."""
        path, plain = self.beside(bad), str(self.folder / "plain")
        if not self.expected:
            shutil.copy(self.base, plain)
            self.expected = [self.run_on(plain, op, **fields) for op, fields in self.commands()]
        for (op, fields), expected in zip(self.commands(), self.expected, strict=True):
            out = self.run_on(path, op, **fields)
            named = out.pop("unreadable", [])
            out.pop("read_everything", None)
            self.assertEqual(out, expected, op)
            self.assertNotIn("unreadable", expected)
            self.assertEqual(sorted(r["record"] for r in named), sorted(f"bad {i}" for i in range(len(bad))), op)
            self.assertEqual({r["supplied_by"] for r in named}, {"Zoe"})
        return named

    def test_the_sound_records_are_sound(self):
        for name, payload in SOUND.items():
            self.assertIsNone(shape.fault(payload), name)

    def test_every_command_beside_every_wrong_shape(self):
        bad = [b for b in wrong_shapes() if not doubted(b[2])]
        self.assertGreater(len(bad), 200)
        for name, _, payload in bad:
            self.assertIsNotNone(shape.fault(payload), name)
        for small, patch in ((0, mock.patch.object(index_module, "SMALL", 0)), (64, without_index())):
            for start in range(0, len(bad), 90):
                with self.subTest(start=start, sliced=not small), patch:
                    self.check(bad[start:start + 90])

    def test_a_damaged_doubt_goes_on_holding_its_rule(self):
        """A challenge holds the provisional rule, a refutation the confirmed one. Each is named, with the rule that it doubts."""
        ask = {"question": ["Ann", "Cem"]}
        challenge, refutation = ((SOUND[form], [b for b in wrong_shapes() if doubted(b[2]) and b[0].startswith(form)])
                                 for form in ("challenge", "refutation"))
        more = [(name, "observation", dict(challenge[0], **fields)) for name, fields in (
            ("an empty note", {"note": ""}), ("a note of 501 signs", {"note": "x" * 501}), ("an empty source", {"source": ""}),
            ("source is a number", {"source": 5}), ("depends_on is a text", {"depends_on": "x"}))]
        for form, bad, confirmed in (("challenge", challenge[1] + more, False), ("refutation", refutation[1], True)):
            self.assertGreater(len(bad), 4)
            for name, kind, payload in bad:
                with self.subTest(name=name):
                    self.assertIsNotNone(shape.fault(payload))
                    path = self.beside([(name, kind, payload)])
                    if confirmed:
                        self.assertEqual(self.run_on(path, "teach", rule=RULE, story="other", by="Sara")["state"], "confirmed")
                    outs = []
                    for patch in (mock.patch.object(index_module, "SMALL", 0), without_index()):
                        with patch:
                            outs.append(self.run_on(path, "ask", **ask))
                    self.assertEqual(outs[0], outs[1])
                    self.assertEqual((outs[0]["status"], outs[0]["held"][0]["rule"]), ("held", RULE))
                    self.assertEqual([(r["record"], r["doubts"]) for r in outs[0]["unreadable"]], [("bad 0", RULE)])
                    self.assertTrue(self.run_on(path, "withdraw", record="bad 0", by="Mina")["ok"])
                    self.assertEqual(self.run_on(path, "ask", **ask)["status"], "answered")

    def test_a_damaged_doubt_falls_with_its_origin(self):
        """As a sound one does, also when the journal is read through the index."""
        path = self.beside([])
        with World(path) as w:
            w.admit(Key(v3.OWNER, "from:Zoe", "invented/1", "bad 0", 1), "observation", SCOPE,
                    dict(SOUND["challenge"], note="", origin_roots=["peer:far"]), {"provider": "peer", "supplier": "Zoe"}, "supported")
        with mock.patch.object(index_module, "SMALL", 0):
            self.assertEqual(self.run_on(path, "ask", question=["Ann", "Cem"])["status"], "held")
            self.assertTrue(self.run_on(path, "withdraw", story="far", by="Mina")["ok"])
            asked = self.run_on(path, "ask", question=["Ann", "Cem"])
            self.assertEqual(asked["status"], "answered")
            with without_index():
                self.assertEqual(self.run_on(path, "ask", question=["Ann", "Cem"]), asked)

    def test_a_damaged_doubt_waits_with_its_origin(self):
        """Its origin is a copy of a withdrawn one and on hold. The slice must hold both."""
        path = self.beside([])
        with World(path) as w:
            admit_story(w, v3.OWNER, SCOPE, "far again", "Text of far.", root="peer:far again", supplier="peer")
            w.admit(Key(v3.OWNER, "from:Zoe", "invented/1", "bad 0", 1), "observation", SCOPE,
                    dict(SOUND["challenge"], note="", origin_roots=["peer:far again"]), {"provider": "peer", "supplier": "Zoe"}, "supported")
        for patch in (mock.patch.object(index_module, "SMALL", 0), without_index()):
            with patch:
                copy = str(self.folder / "one way")
                shutil.copy(path, copy)
                self.assertEqual(self.run_on(copy, "ask", question=["Ann", "Cem"])["status"], "held")
                with World(copy) as w:
                    w.revoke_root(v3.OWNER, SCOPE, "peer:far")
                self.assertEqual(self.run_on(copy, "ask", question=["Ann", "Cem"])["status"], "answered")

    def test_one_damaged_challenge_does_not_hold_a_confirmed_rule(self):
        """A sound one does not either. It is named with its rule."""
        path = self.beside([("", "observation", dict(SOUND["challenge"], note=""))])
        self.assertEqual(self.run_on(path, "teach", rule=RULE, story="other", by="Sara")["state"], "confirmed")
        out = self.run_on(path, "ask", question=["Ann", "Cem"])
        self.assertEqual((out["status"], out["unreadable"][0]["doubts"]), ("answered", RULE))

    def test_more_of_them_than_a_slice_takes_in(self):
        with mock.patch.object(index_module, "SMALL", 0), mock.patch.object(index_module, "MAX_ODD", 3):
            self.check([("", "observation", [n]) for n in range(5)])
            path = self.beside([("", "observation", [n]) for n in range(5)])
            self.assertEqual(self.run_on(path, "ask", question=["Ann", "Cem"])["read_everything"]["records"], 4)     # It stops counting there.

    def test_the_owner_can_withdraw_one_by_its_name(self):
        path = self.beside([("", "observation", ["Ann"]), ("", "decision", {"head": "Ann", "tail": 5})])
        with World(path) as w:                                 # Another store uses the same name.
            w.admit(Key(v3.OWNER, "from:other", "invented/1", "bad 1", 1), "decision", SCOPE, [7], {"provider": "peer"})
        ask = {"question": ["Ann", "Cem"]}
        first, second, other = sorted(self.run_on(path, "ask", **ask)["unreadable"], key=lambda r: (r["record"], r["store"] != "from:Zoe"))
        self.assertEqual((first["record"], first["store"], first["supplied_by"], first["problem"]),
                         ("bad 0", "from:Zoe", "Zoe", "the payload is not an object"))
        self.assertEqual(second["problem"], "relation is missing")
        out = self.run_on(path, "withdraw", record="bad 0", by="Mina")
        self.assertTrue(out["ok"], out)
        self.assertEqual({r["key"] for r in out["unreadable"]}, {second["key"], other["key"]})
        self.assertEqual(self.run_on(path, "withdraw", record="bad 0", by="Mina")["reason"], "not_found")
        self.assertEqual(self.run_on(path, "withdraw", record="told 0", by="Mina")["reason"], "not_found")   # A sound one.
        self.assertEqual(self.run_on(path, "withdraw", record="bad 1", by="Mina")["reason"], "several_records")
        for store in ("from:Zoe", "from:other"):
            self.assertTrue(self.run_on(path, "withdraw", record="bad 1", source=store, by="Mina")["ok"])
        self.assertEqual(self.run_on(path, "ask", **ask), self.run_on(self.base, "ask", **ask))
        with self.assertRaises(ValueError):
            self.run_on(path, "withdraw", by="Mina")

    def test_the_command_line_takes_the_record_alone(self):
        path = self.beside([("", "observation", ["Ann"])])
        with contextlib.redirect_stdout(io.StringIO()) as said:
            self.assertEqual(v3.main(["withdraw", "--world", path, "--record", "bad 0", "--by", "Mina"]), 0)
        self.assertTrue(json.loads(said.getvalue())["ok"])

    def test_a_wrong_shape_is_refused_and_nothing_is_stored(self):
        def stored(w):
            return w.project(v3.OWNER)["records"]
        region = Region("told", "An invented text.", "kinship_text")

        def reading(head):
            return ReadResult("fixture", "proposed", "stub", "stub/1", "0" * 64, Reading(
                "told", (Binding("Ann", "Ben", "son", (0, 1)), Binding(head, "Ben", "son", (0, 1)))))
        with World(self.base) as w:
            before = stored(w)
            for number, refused in enumerate((
                    lambda: admit_story(w, v3.OWNER, SCOPE, 7, "Text.", root="peer:y", supplier="peer"),
                    lambda: admit_story(w, v3.OWNER, SCOPE, "x" * 501, "Text.", root="peer:y", supplier="peer"),
                    lambda: open_reference(w, v3.OWNER, SCOPE, "x" * 501),
                    lambda: store_reading(w, v3.OWNER, SCOPE, region, reading("")),
                    lambda: store_reading(w, v3.OWNER, SCOPE, region, reading("x" * 501)),
                    lambda: observe_received(w, v3.OWNER, SCOPE, v3.TAUGHT, "Alice", ["son", 5, "niece"],
                                             {"origins": ["peer:y"], "check": "0" * 32}))):
                with self.subTest(number=number), self.assertRaises(shape.WrongShape) as caught:
                    refused()
                self.assertEqual(caught.exception.reason, "wrong_shape")
                self.assertEqual(stored(w), before)

    def test_a_command_says_that_it_refused_a_wrong_shape(self):
        with mock.patch.object(v3, "_teach", side_effect=shape.WrongShape("rule has a wrong form")):
            out = self.run_on(self.base, "teach", rule=RULE, reference="a book", by="Sara")
        self.assertEqual((out["ok"], out["reason"], out["problem"]), (False, "wrong_shape", "rule has a wrong form"))

    def test_a_reading_with_a_name_that_is_too_long_is_not_stored_in_part(self):
        self.name = "x" * 501
        with World(self.base) as w:
            before = w.project(v3.OWNER)["records"]
        out = self.run_on(self.base, "read", task="kinship_text", text="Invented.")
        self.assertEqual((out["ok"], out["stored"]["status"], out["stored"]["reason"]), (False, "failed", "wrong_shape"))
        with World(self.base) as w:
            self.assertEqual(w.project(v3.OWNER)["records"], before)

    def test_a_journal_from_before_opens(self):
        """Its index knew other forms as odd, so it has another version and is built again."""
        bad = [("", "observation", ["Ann"])]
        with mock.patch.object(index_module, "SMALL", 0), mock.patch.object(index_module, "VERSION", "novoxpert.world-index/1"):
            path = self.beside(bad)
        with contextlib.closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("SELECT value FROM ix_meta WHERE key='version'").fetchone(), ("novoxpert.world-index/1",))
        asked = self.run_on(path, "ask", question=["Ann", "Cem"])
        self.assertEqual([r["record"] for r in asked.pop("unreadable")], ["bad 0"])
        self.assertEqual(asked, self.run_on(self.base, "ask", question=["Ann", "Cem"]))
        with mock.patch.object(index_module, "SMALL", 0):
            self.assertTrue(self.run_on(path, "withdraw", record="bad 0", by="Mina")["ok"])
        with contextlib.closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute("SELECT value FROM ix_meta WHERE key='version'").fetchone(), (index_module.VERSION,))

    def test_planted_faults_are_noticed(self):
        """One lets a wrong shape through when reading, the other leaves it out without a word."""
        bad = [("", "observation", {**SOUND["relation"], "tail": ["Ben"]})]
        self.check(bad)
        sound, named = shape.records, shape.misshapen

        def lets_through(world, owner, scope):
            return world.project(owner, scope)["records"]
        users = [m for m in list(sys.modules.values()) if getattr(m, "records_of", None) is sound]
        self.assertGreater(len(users), 6)
        with contextlib.ExitStack() as stack:
            for module in users:
                stack.enter_context(mock.patch.object(module, "records_of", lets_through))
            with self.assertRaises((AssertionError, TypeError)):
                self.check(bad)
        with mock.patch.object(v3, "misshapen", lambda *a: named(*a)[1:]), self.assertRaises(AssertionError):
            self.check(bad)
        self.check(bad)


if __name__ == "__main__":
    unittest.main()
