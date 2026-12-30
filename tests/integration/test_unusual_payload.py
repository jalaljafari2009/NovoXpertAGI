# SPDX-License-Identifier: MIT
"""One bad record never silences the brain, and it never disappears without a word.

Records of every wrong shape stand beside a sound graph. Every command must give the same result
as without them, and name each of them. Everything here is invented.
"""
from __future__ import annotations

from itertools import count
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from adapters.readers import sharing
from adapters.readers.origins import admit_story
from applications.cli import v3
from core.orchestration import index as index_module, shape
from core.orchestration.index import NoIndex
from core.orchestration.world import Key, World, digest
from core.orchestration import world as world_module

SCOPE, RULE = v3.GRAPH_SCOPE, ["son", "sister", "niece"]
KEY = Key(v3.OWNER, "from peer", "invented/1", "told 0", 1).text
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
                    w.admit_evidence(Key(v3.OWNER, "from peer", "invented/1", f"{name} {i}", 1), "observation", SCOPE,
                                     {"head": a, "relation": r, "tail": b, "source": name},
                                     {"provider": "peer", "supplier": "peer"}, "supported", upstream=[source])
            admit_story(w, v3.OWNER, SCOPE, "copy", "Text of told.", root="peer:copy", supplier="peer")
        self.run_on(self.base, "teach", rule=RULE, reference="a book", by="Omid")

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
        return [("ask", {"question": ["Ann", "Cem"]}), ("ask", {"question": ["Ann", "Eli"]}), ("draft", {"question": ["Ann", "Cem"]}),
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
                done = w.admit_evidence(Key(v3.OWNER, "from peer", "invented/1", f"bad {number}", 1), kind, SCOPE, payload,
                                        {"provider": "peer", "supplier": "Zoe"}, "supported", root=f"peer:bad {number}")
                self.assertEqual(done.outcome, "imported")
        return path

    def check(self, bad):
        """Run every command in turn on both journals. Return what the last ``ask`` could not read."""
        path, plain = self.beside(bad), str(self.folder / "plain")
        shutil.copy(self.base, plain)
        for op, fields in self.commands():
            out, expected = self.run_on(path, op, **fields), self.run_on(plain, op, **fields)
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
        bad = list(wrong_shapes())
        self.assertGreater(len(bad), 240)
        for name, _, payload in bad:
            self.assertIsNotNone(shape.fault(payload), name)
        for small, patch in ((0, mock.patch.object(index_module, "SMALL", 0)), (64, without_index())):
            for start in range(0, len(bad), 90):
                with self.subTest(start=start, sliced=not small), patch:
                    self.check(bad[start:start + 90])


if __name__ == "__main__":
    unittest.main()
