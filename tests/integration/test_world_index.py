# SPDX-License-Identifier: MIT
"""T45: the index changes how long a request takes and nothing else. Nothing here runs or measures ERGT."""
import json
import os
from pathlib import Path
import random
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from adapters.readers import origins, sharing
from adapters.readers.origins import admit_story
from adapters.readers.world_bridge import graph, store_reading, text_digest
from applications.cli import v3
from applications.cli.near import about_question
from core.orchestration import index as index_module, shape, world as world_module
from core.orchestration.reader import Binding, Reading, ReadResult, Region
from core.orchestration.world import Key, WithdrawalRefused, World, WorldError, digest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "research/benchmarks/world-index-1"))
import journals  # noqa: E402
import measure  # noqa: E402
import reviews  # noqa: E402

SEEDS, STEPS = int(os.environ.get("NOVOX_INDEX_SEEDS", 2)), 20      # More seeds by hand, see the report.


class Journals(unittest.TestCase):
    def test_a_file_of_copied_rows_equals_one_written_by_the_commands(self):
        with TemporaryDirectory() as folder:
            copied, written = (str(Path(folder) / name) for name in ("copied", "written"))
            stories, spare = journals.build(copied, "test", 90, spare=2, at_once=1)
            with World(written) as w:
                journals.teach(w)
                for number in (*stories, *spare):
                    journals.add(w, "test", number, confirmed=number in stories)
            self.assertGreaterEqual(len(stories), 5)
            states = []
            for path in (copied, written):
                with World(path) as w:
                    states.append((w.state_digest(v3.OWNER), w.evidence(v3.OWNER, journals.SCOPE), w.counts()))
            self.assertEqual(states[0], states[1])
            for number in stories:
                _, edges = journals.story("test", number)
                out = v3.handle({"v": 1, "op": "ask", "world": copied, "question": [edges[0][0], edges[1][2]]}, {})
                self.assertEqual(out["relation"], journals.RULES[number % len(journals.RULES)][2])
            _, edges = journals.story("test", spare[0])
            self.assertTrue(v3.handle({"v": 1, "op": "confirm", "world": copied, "relation": list(edges[0]),
                                       "source": journals.story("test", spare[0])[0], "by": "Mina"}, {})["ok"])

    def test_every_step_of_the_measurement_does_what_it_says(self):
        """The steps check their own results. The times of so small a journal mean nothing."""
        with TemporaryDirectory() as folder, mock.patch.multiple(measure, SAMPLES=2, LEAST=1):
            out = measure.measure(150, folder)
        self.assertGreaterEqual(out["records"], 150)
        self.assertEqual({t["runs"] for t in out["times"].values()}, {2})
        self.assertEqual(len(out["times"]), 7)

    def test_both_ways_agree_after_a_takeback_and_beside_many_relatives(self):
        """``compare`` stops if a state or an answer differs."""
        with TemporaryDirectory() as folder:
            out = reviews.compare(folder, stored=(100,), sizes=(8,), runs=2)
        self.assertEqual((len(out["storing"]), out["relatives"][0]["records"] > index_module.SMALL), (1, True))


def without_index():
    return mock.patch.object(world_module, "Index", measure.Plain)


PEOPLE, WORDS = ["Ann", "Ben", "Cem", "Dan", "Eve", "Fay", "Gus"], ["son", "sister", "father"]
STORIES, NAMES, BOOKS = [f"story {i}" for i in range(6)], ["Mina", "Omid", "Sara"], ["book one", "book two"]
SCOPE = v3.GRAPH_SCOPE


def told_as_text(edges):
    return " ".join(f"{b} is the {r} of {a}." for a, r, b in edges)


class History:
    """The same random steps in two files. One has the index, the other does not."""

    def __init__(self, folder, seed):
        self.rnd = random.Random(seed)
        self.paths = [str(Path(folder) / f"{seed}-{name}") for name in ("indexed", "plain")]
        self.number = 0
        for name in STORIES[:2]:
            self.do(("read", self.text(), name))
        for _ in range(3):
            self.do(("command", "confirm", {"by": "Mina"}, self.rnd.random()))

    def text(self):
        """Few people and few words, so that stories meet and texts repeat."""
        a, b, c, d = self.rnd.sample(PEOPLE, 4)
        return [(a, self.rnd.choice(WORDS), b), (b, self.rnd.choice(WORDS), c), (c, self.rnd.choice(WORDS), d)][
            :self.rnd.choice((2, 2, 3))]

    def step(self):
        rnd, by, told = self.rnd, self.rnd.choice(NAMES), self.rnd.choice(self.texts)
        rule = [told[0][1], told[1][1], rnd.choice(["niece", "niece", "aunt"])]
        where = rnd.choice([{"story": rnd.choice(STORIES[:3])}, {"story": rnd.choice(STORIES[:3])},
                            {"reference": rnd.choice(BOOKS)}])
        ask = {"question": self.question(rnd), **rnd.choice([{}, {}, {"source": rnd.choice(STORIES[:3])}])}
        kind = rnd.choices(["read", "again", "confirm", "teach", "challenge", "withdraw", "release", "pursue", "send",
                            "take back", "revoke", "note", "correct", "share", "receive", "make", "withdraw by name",
                            "chain", "strange", "several"],
                           [2, 2, 9, 9, 4, 3, 3, 3, 3, 2, 1, 1, 2, 2, 4, 6, 4, 3, 2, 8])[0]
        if kind == "read":
            return "read", self.text(), rnd.choice(STORIES)
        if kind == "again":                          # The same text under another name.
            return "read", None, rnd.choice(STORIES)
        if kind == "confirm":
            return "command", "confirm", {"by": by}, rnd.random()
        if kind in ("teach", "challenge"):
            return "command", kind, {"rule": rule, "by": by, **where}, None
        if kind == "withdraw":
            what = rnd.choice([where, where, {"rule": rule[:2]}, {"challenge": rule}, None])
            return "command", kind, {"by": by, **(what or {})}, rnd.random() if what is None else None
        if kind == "release":
            return "command", kind, {"by": by, "note": "Really two", **rnd.choice([where, {"origin": "text:" + text_digest(
                "kinship_text", told_as_text(rnd.choice(self.texts)))}])}, None
        if kind == "pursue":
            return "command", kind, {"budget": 2, **ask}, None
        self.number += 1
        if kind == "share":
            return "command", kind, {"rule": rule, "as": "Mina", **rnd.choice([{}, {}, {"withdraw": True}])}, None
        if kind == "receive":
            return kind, rnd.choice(["Alice", "Cleo"]), rule, rnd.choice([True, True, False]), rnd.randrange(3), rnd.choice(self.texts)
        if kind == "correct":
            return kind, "peer", rnd.choice(PEOPLE), self.number
        if kind == "make":                           # From one or two stored records. It says the same or something else.
            return kind, rnd.choice(["peer", "node"]), [rnd.random() for _ in range(rnd.choice([1, 1, 2]))], rnd.choice(
                [True, False]), self.number
        if kind == "withdraw by name":
            return kind, rnd.choice(["peer", "node", None]), rnd.random(), self.number
        if kind == "chain":                          # Mostly too long for an answer, which must still be said.
            return kind, rnd.sample(PEOPLE, 2), rnd.choice([3, 5, 8, 16, 32]), rnd.choice(["peer", "node"]), self.number
        if kind == "several":                        # Few names, so that most of them get more than one content.
            a, b = rnd.choice([rnd.choice(told)[::2], rnd.sample(PEOPLE, 2)])
            return (kind, rnd.choice(["one", "two", "three"]), rnd.choice(["peer", "node"]), rnd.choice([1, 1, 2]),
                    {"head": a, "relation": rnd.choice(WORDS), "tail": b, "source": rnd.choice(STORIES)},
                    rnd.choice(["root", "root", "made", "made", "bare", "clash"]), rnd.random(), self.number)
        if kind == "strange":                        # In a form that the commands never write.
            a, b = rnd.sample(PEOPLE, 2)
            link = {"head": a, "relation": rnd.choice(WORDS), "tail": b}
            doubt = {"schema": "novoxpert.rule-challenge/1", "refutes": rule, "challenged_by": by, "story": None, "reference": "b",
                     "note": None, "origin_roots": rnd.choice([[], [f"peer:{self.number % 5}"]])}
            told_rule = [*rnd.sample(WORDS, 2), "aunt"]
            return kind, rnd.choice([
                [link], {**link, "tail": 7, "source": rnd.choice(STORIES)},
                {**link, "relation": "odd", "tail": 7}, {**link, "source": rnd.choice(STORIES), "admission": 5}, {**link, "origin_roots": "peer:1"},
                {**link, "origin_roots": [f"peer:{self.number % 5}", 3]}, {"origin_roots": 5, "rule": rule},
                {"confirmed": 5, "said": [a, {"b": rule}]}, {"n": self.number},
                {**doubt, "rule": told_rule}, {**doubt, "confirms": told_rule}, {**doubt, "note": ""}, {**doubt, "source": 5}]), rnd.choice(
                    ["one", "two"]), self.number
        return kind, rnd.choice(["peer", "node"]), rnd.choice(STORIES), rnd.random(), self.number

    def question(self, rnd):
        """Most often one that a stored text and one rule could answer."""
        told = rnd.choice(self.texts)
        if self.chains and rnd.random() < .3:
            return rnd.choice(self.chains)
        return [told[0][0], told[1][2]] if rnd.random() < .8 else rnd.sample(PEOPLE, 2)

    def relations(self, w):
        """Those that a person can name in a command."""
        return sorted((r for r, _ in graph(w, v3.OWNER, SCOPE) if all(
            isinstance(r["payload"].get(k), str) for k in ("head", "relation", "tail", "source"))), key=lambda r: r["key"])

    def run(self, path, step):
        kind, *rest = step
        if kind == "command":
            op, fields, pick = rest
            if pick is not None:
                with World(path) as w:
                    found = self.relations(w)
                if not found:
                    return None
                r = found[int(pick * len(found))]
                fields = {**fields, "relation": [r["payload"][k] for k in ("head", "relation", "tail")],
                          "source": r["payload"]["source"], "record": json.loads(r["key"])[3]}
            numbers = iter(range(100))                 # A new check is random. Here both files get the same one.
            with mock.patch.object(sharing, "token_hex", lambda n: digest([self.number, next(numbers)])[:2 * n]):
                return v3.handle({"v": 1, "op": op, "world": path, **fields}, {})
        if kind == "receive":
            who, rule, lesson, check, edges = rest
            body = {"schema": sharing.FORMAT, "publisher": who, "scope": SCOPE, "rule": rule}
            checks = [digest([rule, check])[:32]]
            body.update({"kind": "lesson", "teachings": [{"check": checks[0], "origins": [
                "text:" + text_digest("kinship_text", told_as_text(edges))]}]} if lesson else {
                    "kind": "withdrawal", "checks": checks})
            file = Path(path + ".json")
            file.write_bytes(sharing.pack(body))
            return v3.handle({"v": 1, "op": kind, "world": path, "file": str(file), "from": who, "accept": True}, {})
        with World(path) as w:
            if kind == "read":
                edges, name = rest
                text = told_as_text(edges)
                return store_reading(w, v3.OWNER, SCOPE, Region(name, text, "kinship_text"), ReadResult(
                    "ergt", "proposed", "invented", "ergt-nt3/invented", "sha256:" + "0" * 64,
                    Reading(name, tuple(Binding(a, b, r, (0, 5), None) for a, r, b in edges)))).outcomes
            if kind == "correct":                    # A participant corrects one relation again and again.
                who, person, number = rest
                return w.admit_evidence(
                    Key(v3.OWNER, "from:" + who, "invented/1", "corrected", number), "observation", SCOPE,
                    {"head": person, "relation": "son", "tail": "Hal", "source": "corrected"},
                    {"provider": "peer", "supplier": who}, "supported", root=f"{who}:corrected {number}").outcome
            if kind == "several":                    # Several contents under one name and revision.
                name, who, revision, payload, how, pick, number = rest
                key = Key(v3.OWNER, "from:" + who, "invented/1", "several " + name, revision)
                said = {"provider": "peer", "supplier": who}
                if how == "bare":
                    return w.admit(key, "observation", SCOPE, payload, said, "supported").outcome
                bound = [r["key"] for r in sorted(w.project(v3.OWNER, SCOPE)["records"], key=lambda r: r["key"])
                         if r["kind"] == "observation" and json.loads(r["key"])[3] != "several " + name and w.bound_to(r["key"])]
                if how == "made" and bound:
                    return w.admit_evidence(key, "observation", SCOPE, payload, said, "supported",
                                            upstream=[bound[int(pick * len(bound))]]).outcome
                return w.admit_evidence(key, "observation", SCOPE, payload, said, "supported", root=f"{who}:{number % 4}",
                                        content=f"text {pick:.1f}" if how == "clash" else None).outcome
            if kind == "strange":                    # Two forms under one name and revision, too.
                payload, name, number = rest
                return w.admit_evidence(
                    Key(v3.OWNER, "from:peer", f"invented/{number % 2}", "strange " + name, 1 + number % 3), "observation", SCOPE,
                    payload, {"provider": "peer", "supplier": "peer"}, "supported", root=f"peer:{number % 5}").outcome
            if kind == "chain":
                (start, goal), length, who, number = rest
                people = [start, *(f"{number}.{i}" for i in range(1, length)), goal]
                return [w.admit_evidence(
                    Key(v3.OWNER, "from:" + who, "invented/1", f"{number}-{i}", 1), "observation", SCOPE,
                    {"head": a, "relation": "son", "tail": b, "source": f"chain {number}"}, {"provider": "peer", "supplier": who},
                    "supported", root=f"{who}:chain {number}{'' if i else ' start'}", content=f"chain {number}").outcome
                    for i, (a, b) in enumerate(zip(people, people[1:]))]
            if kind == "make":
                who, picks, same, number = rest
                bound = [r for r in sorted(w.project(v3.OWNER, SCOPE)["records"], key=lambda r: r["key"])
                         if r["kind"] == "observation" and "head" in r["payload"] and w.bound_to(r["key"])]
                if not bound:
                    return None
                sources = [bound[int(pick * len(bound))] for pick in picks]
                p = sources[0]["payload"]
                said = {k: p.get(k) for k in ("head", "relation", "tail", "source")}
                return w.admit_evidence(
                    Key(v3.OWNER, "from:" + who, "invented/1", f"made {number % 7}", number), "observation", SCOPE,
                    said if same else {**said, "head": p["tail"], "tail": p["head"], "source": "made"},
                    {"provider": "peer", "supplier": who}, "supported", upstream=[r["key"] for r in sources]).outcome
            if kind == "withdraw by name":           # Also a record that has not arrived yet.
                who, pick, number = rest
                names = sorted({tuple(json.loads(r["key"])[1:4:2]) for r in w.project(v3.OWNER, SCOPE)["records"]
                                if json.loads(r["key"])[1].startswith("from:")})
                store, record = [*names, ("from:peer", f"{number + 2}-0")][int(pick * (len(names) + 1))]
                try:
                    return w.withdraw(v3.OWNER, store, store + "/" + record, number, by=who)
                except WithdrawalRefused as refused:
                    return str(refused)
            who, name, pick, number = rest
            if kind == "send":                       # A participant sends a story that is or is not known here.
                edges = self.texts[int(pick * len(self.texts))]
                text = told_as_text(edges)
                key, outcome = admit_story(w, v3.OWNER, SCOPE, name, text, root=f"{who}:{number % 5}", supplier=who)
                return [outcome] + [w.admit_evidence(
                    Key(v3.OWNER, "from:" + who, "invented/1", f"{number}-{i}", 1), "observation", SCOPE,
                    {"head": a, "relation": r, "tail": b, "source": name}, {"provider": "peer", "supplier": who},
                    "supported", upstream=[key]).outcome for i, (a, r, b) in enumerate(edges)]
            roots = sorted({o["root"] for o in w.originals(v3.OWNER, SCOPE)}) or ["nothing"]
            root = pick if isinstance(pick, str) else roots[int(pick * len(roots))]
            if kind == "take back":
                try:
                    return w.revoke_root(v3.OWNER, SCOPE, root, by=who)
                except WithdrawalRefused as refused:
                    return str(refused)
            if kind == "revoke":
                return w.revoke_root(v3.OWNER, SCOPE, root)
            return w.admit(Key(v3.OWNER, "notes:" + who, "invented/1", str(number), 1), "decision", SCOPE, {"n": number},
                           {"provider": "peer", "supplier": who}).outcome

    texts = chains = ()

    def do(self, step):
        """Take one step in both files. Return the two results."""
        if step[0] == "read":
            step = ("read", step[1] or self.texts[int(self.rnd.random() * len(self.texts))], step[2])
            self.texts = [*self.texts, step[1]]
        if step[0] == "chain":
            self.chains = [*self.chains, step[1]]
        with_index = self.run(self.paths[0], step)
        with without_index():
            return with_index, self.run(self.paths[1], step)

    def answers(self, path, questions):
        return [v3.handle({"v": 1, "op": op, "world": path, **q}, {}) for q in questions for op in ("ask", "draft")]

    def state(self, path):
        with World(path) as w:
            return w.project(v3.OWNER), w.evidence(v3.OWNER, SCOPE), w.counts(), w._schema()

    def compare(self, test, step=None):
        rnd = random.Random(repr(step))              # The questions do not change the history.
        questions = [{"question": self.question(rnd)}, {"question": self.question(rnd), "source": rnd.choice(STORIES[:3])}]
        here = self.answers(self.paths[0], questions), self.state(self.paths[0])
        with without_index():
            there = self.answers(self.paths[1], questions), self.state(self.paths[1])
        test.assertEqual(here[0], there[0], step)
        test.assertEqual(here[1], there[1], step)


def built_again(path):
    """(the index in the file, the index built from the records alone, does it say that it is current)"""
    with World(path) as w:
        old, current = w._index.contents(), w._index.current()
        w._db.execute("BEGIN")
        w._index.build()
        new = w._index.contents()
        w._db.execute("ROLLBACK")
    return old, new, current


class SameWithAndWithout(unittest.TestCase):
    def setUp(self):
        for patch in (mock.patch.object(index_module, "SMALL", 0),):
            patch.start()
            self.addCleanup(patch.stop)
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def test_a_record_with_two_pairs_is_found_by_both(self):
        """Another program may add a field ``rule`` or ``confirms`` of its own. It must not hide a doubt."""
        rule, other = ["son", "sister", "niece"], ["a", "b", "c"]
        against = {"schema": "novoxpert.rule-challenge/1", "refutes": rule, "challenged_by": "Sara", "story": None,
                   "reference": "b", "note": None, "origin_roots": []}
        refutes = {"schema": "novoxpert.rule-refutation/1", "refutes": rule, "pairs": []}
        confirms = {"schema": "novoxpert.rule-confirmation/1", "confirms": rule, "pairs": []}
        cases = (("challenge with rule", 1, [("observation", dict(against, rule=other))], "held"),
                 ("challenge with confirms", 1, [("observation", dict(against, confirms=other))], "held"),
                 ("challenge with compose", 1, [("observation", dict(against, compose=other[:2], result="c"))], "held"),
                 ("refutation with rule", 2, [("lesson", dict(refutes, rule=other))], "held"),
                 ("confirmation with rule, beside a rival", 1, [("lesson", dict(confirms, rule=other)), (
                     "lesson", {"compose": rule[:2], "result": "aunt"})], "answered"))
        for name, teachers, records, status in cases:
            with self.subTest(name):
                path = str(Path(self.folder) / name)
                with World(path) as w:
                    source, _ = admit_story(w, v3.OWNER, SCOPE, "told", "An invented text.", root="peer:told", supplier="peer")
                    for i, (a, r, b) in enumerate([("Ann", "son", "Ben"), ("Ben", "sister", "Cem")]):
                        w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", f"told {i}", 1), "observation", SCOPE,
                                         {"head": a, "relation": r, "tail": b, "source": "told"},
                                         {"provider": "peer", "supplier": "peer"}, "supported", upstream=[source])
                    other_source, _ = admit_story(w, v3.OWNER, SCOPE, "other", "Another text.", root="peer:other", supplier="peer")
                    w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", "other 0", 1), "observation", SCOPE,
                                     {"head": "Dora", "relation": "son", "tail": "Eli", "source": "other"},
                                     {"provider": "peer", "supplier": "peer"}, "supported", upstream=[other_source])
                for by, where, state in (("Omid", {"reference": "one"}, "provisional"), ("Mina", {"story": "other"}, "confirmed"))[:teachers]:
                    self.assertEqual(v3.handle({"v": 1, "op": "teach", "world": path, "rule": rule, "by": by, **where}, {})["state"], state)
                with World(path) as w:
                    for i, (kind, payload) in enumerate(records):
                        w.admit(Key(v3.OWNER, "from:program", "invented/1", f"extra {i}", 1), kind, SCOPE, payload,
                                {"provider": "peer"}, "supported")
                ask = {"v": 1, "op": "ask", "world": path, "question": ["Ann", "Cem"]}
                with without_index():
                    plain = v3.handle(ask, {})
                self.assertEqual((plain["status"], plain.get("unreadable")), (status, None))
                self.assertEqual(v3.handle(ask, {}), plain)

    def test_each_link_brings_the_other_record_into_the_slice(self):
        """One link at a time, and nothing else joins the two records. Without it a slice would lack what decides."""
        def key(name):
            return Key(v3.OWNER, "store", "invented/1", name, 1)
        link = {"head": "Ann", "relation": "son", "tail": "Ben", "source": "told"}
        taught = {"schema": v3.TAUGHT, "rule": ["a", "b", "c"], "taught_by": "Omid", "story": None, "reference": None, "note": None,
                  "origin_roots": [], "check": "first"}
        records = {
            "admission": {"schema": "novoxpert.admission/1", "reading": "r", "event": {
                "status": "accepted", "reason": "r", "region": "r", "route": "r"}},
            "admitted relation": {**link, "source": "code", "admission": "store/admission"},
            "teaching": {**taught, "check": "one"}, "other teaching of this check": {**taught, "rule": ["d", "e", "f"], "check": "one"},
            "shared teaching": {**taught, "rule": ["g", "h", "i"], "check": "two"},
            "share note": {"schema": "novoxpert.share/1", "as": "Ann", "identity": ["teaching", "store", "shared teaching"],
                           "rule": ["j", "k", "l"], "check": "three", "count": 0, "taken_back": False},
            "relation of a story": link, "rule from a story": {**taught, "rule": ["m", "n", "o"], "check": "four", "story": "told"},
            "reference": {"schema": "novoxpert.origin/1", "kind": "reference", "name": "a book", "root": "reference:x"},
            "rule from a reference": {**taught, "rule": ["p", "q", "r"], "check": "five", "reference": "a book"},
            "confirmed relation": {**link, "source": "elsewhere"},
            "confirmation": {"confirmed": key("confirmed relation").text, "confirmed_by": "Mina"},
            "alone": {**link, "source": "nowhere"}}
        with World(str(Path(self.folder) / "links")) as w:
            for name, payload in records.items():
                self.assertEqual(w.admit(key(name), "observation", SCOPE, payload, {"provider": "peer"}, "supported").outcome, "imported")
                self.assertIsNone(shape.fault(payload), name)

            def slice_of(name):
                with w.near(v3.OWNER, SCOPE, lambda near: near.reach([("line", "store/" + name)])) as sliced:
                    self.assertTrue(sliced)
                    return {json.loads(k)[3] for k, in w._db.execute("SELECT key FROM records")}
            for start, other in (("admitted relation", "admission"), ("teaching", "other teaching of this check"),
                                 ("share note", "shared teaching"), ("rule from a story", "relation of a story"),
                                 ("rule from a reference", "reference"), ("confirmed relation", "confirmation")):
                with self.subTest(start):
                    self.assertEqual(slice_of(start), {start, other})
            self.assertEqual(slice_of("alone"), {"alone"})

    def test_one_odd_record_too_many_closes_the_open_slice(self):
        """The limit is looked at before the record is stored, and then everything is read."""
        with mock.patch.object(index_module, "MAX_ODD", 1), World(str(Path(self.folder) / "odd")) as w:
            def store(n):
                w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", f"odd {n}", 1), "observation", SCOPE, [n],
                                 {"provider": "peer", "supplier": "peer"}, "supported", root="peer:1")
            store(0)
            with w.near(v3.OWNER, SCOPE, lambda near: None) as sliced:
                self.assertTrue(sliced)
                store(1)
                self.assertFalse(w._index.sliced)
                self.assertEqual(w.crowded, 2)
                self.assertEqual(len(w.project(v3.OWNER, SCOPE)["records"]), 2)

    def test_the_slice_stays_closed_when_the_odd_record_too_many_is_taken_back(self):
        """Its source is not known, so it goes back to the savepoint. The views must not return with that."""
        said = {"provider": "peer", "supplier": "peer"}
        with mock.patch.object(index_module, "MAX_ODD", 1), World(str(Path(self.folder) / "odd")) as w:
            for name, payload in (("odd", [0]), ("sound", {"n": 1})):
                w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", name, 1), "observation", SCOPE, payload, said, "supported", root="peer:" + name)
            with w.near(v3.OWNER, SCOPE, lambda near: None) as sliced:
                self.assertTrue(sliced)
                self.assertEqual(w._db.execute("SELECT COUNT(*) FROM records").fetchone(), (1,))
                out = w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", "late", 1), "observation", SCOPE, [1], said, "supported",
                                       upstream=[Key(v3.OWNER, "from:peer", "invented/1", "unknown", 1)])
                self.assertEqual(out.outcome, "unresolved")
                self.assertEqual(w._db.execute("SELECT COUNT(*) FROM records").fetchone(), (2,))

    def test_a_block_that_reads_refuses_to_write(self):
        with World(str(Path(self.folder) / "reading")) as w:
            def store():
                return w.admit(Key(v3.OWNER, "from:peer", "invented/1", "one", 1), "observation", SCOPE, {"n": 1}, {"provider": "peer"})
            with self.assertRaises(WorldError), w.one_state():
                store()
            self.assertEqual(w.project(v3.OWNER)["records"], [])
            self.assertEqual(store().outcome, "imported")

    def test_a_wider_slice_is_not_answered_from_memory(self):
        with World(str(Path(self.folder) / "memory")) as w:
            for name in ("one", "two"):
                w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", name, 1), "observation", SCOPE, {"n": name},
                                 {"provider": "peer", "supplier": "peer"}, "supported", root="peer:" + name)
            calls = []

            @world_module._remembered
            def names(world):
                calls.append(1)
                return sorted(json.loads(k)[3] for k, in world._db.execute("SELECT key FROM records"))
            w._memory = {}                                                       # As inside one answer.
            with w._reach(v3.OWNER, SCOPE, ("line", "from:peer/one")):
                self.assertEqual((names(w), names(w), len(calls)), (["one"], ["one"], 1))
                with w._reach(v3.OWNER, SCOPE, ("line", "from:peer/two")):
                    self.assertEqual(names(w), ["one", "two"])

    def test_random_histories(self):
        """After every step: the same result, the same answers, the same state. And the index is what a new one would be."""
        for seed in range(SEEDS):
            history = History(self.folder, seed)
            for at in range(STEPS):
                step = history.step()
                with self.subTest(seed=seed, at=at, step=step):
                    one, other = history.do(step)
                    self.assertEqual(one, other)
                    history.compare(self, (seed, at))
                    old, new, current = built_again(history.paths[0])
                    self.assertTrue(current)
                    self.assertEqual(old, new)

    def small(self):
        """A journal in which two stories are confirmed and one rule answers a question about each."""
        history = History(self.folder, "small")
        for number, people in enumerate((["Ann", "Ben", "Cem"], ["Dan", "Eve", "Fay"])):
            a, b, c = people
            history.do(("read", [(a, "son", b), (b, "sister", c)], f"told {number}"))
            for relation in ([a, "son", b], [b, "sister", c]):
                history.do(("command", "confirm", {"by": "Mina", "relation": relation, "source": f"told {number}"}, None))
        for by, where in (("Omid", {"story": "told 1"}), ("Sara", {"reference": "book one"})):
            one, _ = history.do(("command", "teach", {"rule": ["son", "sister", "niece"], "by": by, **where}, None))
            self.assertTrue(one["ok"], one)
        history.texts = [[("Ann", "son", "Ben"), ("Ben", "sister", "Cem")]]
        return history

    def ask(self, path, question=("Ann", "Cem")):
        return v3.handle({"v": 1, "op": "ask", "world": path, "question": list(question)}, {})

    def indexed(self, path):
        db = sqlite3.connect(path)
        try:
            return db.execute("SELECT COUNT(*) FROM sqlite_master WHERE name LIKE 'ix%'").fetchone()[0] > 0
        finally:
            db.close()

    def test_an_old_journal_gets_its_index_with_the_first_write(self):
        _, old = self.small().paths
        self.assertFalse(self.indexed(old))
        before = Path(old).read_bytes()
        answer = self.ask(old)
        self.assertEqual((answer["status"], answer["relation"]), ("answered", "niece"))
        v3.handle({"v": 1, "op": "draft", "world": old, "question": ["Ann", "Fay"]}, {})
        self.assertEqual(Path(old).read_bytes(), before)       # A command that only reads writes nothing.
        with World(old) as w:
            state = w.project(v3.OWNER)
            w._before_commit = mock.Mock(side_effect=RuntimeError("power cut"))
            with self.assertRaises(RuntimeError):
                w.revoke_root(v3.OWNER, SCOPE, "nothing")
            w._before_commit = None
            self.assertEqual(w.project(v3.OWNER), state)
        self.assertFalse(self.indexed(old))                    # Interrupted: the journal is as it was.
        with World(old) as w:
            w.revoke_root(v3.OWNER, SCOPE, "nothing")
        one, other, current = built_again(old)
        self.assertTrue(current and one)
        self.assertEqual(one, other)
        self.assertEqual(self.ask(old), answer)

    def test_a_deleted_index_and_a_write_by_older_code(self):
        history = self.small()
        path, _ = history.paths
        answer = self.ask(path)
        with World(path) as w:
            index = w._index.contents()
            w._index.drop()
        before = Path(path).read_bytes()
        self.assertEqual(self.ask(path), answer)
        self.assertEqual(Path(path).read_bytes(), before)
        with World(path) as w:
            w.revoke_root(v3.OWNER, SCOPE, "nothing")
            self.assertEqual(w._index.contents(), index)
        with without_index():                                  # Older code knows nothing of the tables.
            v3.handle({"v": 1, "op": "withdraw", "world": path, "relation": ["Ben", "sister", "Cem"],
                       "source": "told 0", "by": "Mina"}, {})
        self.assertFalse(built_again(path)[2])
        self.assertEqual(self.ask(path)["status"], "missing")
        history.do(("command", "confirm", {"by": "Omid", "relation": ["Ann", "son", "Ben"], "source": "told 0"}, None))
        old, new, current = built_again(path)
        self.assertTrue(current)
        self.assertEqual(old, new)

    def test_one_missing_table_is_built_again(self):
        history = self.small()
        path, _ = history.paths
        answer = self.ask(path)
        for table in ("ix_look", "ix_key", "ix_meta"):
            with self.subTest(table):
                with World(path) as w:
                    w._db.execute("DROP TABLE " + table)
                before = Path(path).read_bytes()
                self.assertEqual(self.ask(path), answer)            # It reads everything and writes nothing.
                self.assertEqual(Path(path).read_bytes(), before)
                with World(path) as w:
                    w.revoke_root(v3.OWNER, SCOPE, "nothing, " + table)
                one, other, current = built_again(path)
                self.assertTrue(current and one)
                self.assertEqual(one, other)
                self.assertEqual(self.ask(path), answer)

    def test_the_origin_is_asked_only_of_a_relation_that_has_none_yet(self):
        """Each question reads much of the journal. With one for every relation, 10,000 records took 72 s instead of 6."""
        _, path = self.small().paths
        with World(path) as w, mock.patch.object(origins, "root_of", side_effect=AssertionError("asked")):
            self.assertFalse(w.evidence(v3.OWNER, SCOPE)["unbound"])
            origins.bind_origins(w, v3.OWNER, SCOPE, index_module.TAUGHT)

    def test_looking_for_contradictions_does_not_read_every_record(self):
        """SQLite chose this by itself, once for every record, and a question took eight times as long."""
        with TemporaryDirectory() as folder:
            path, asked = str(Path(folder) / "world"), []
            journals.build(path, "test", 90)
            with World(path) as w:
                w._db.set_trace_callback(asked.append)
                self.assertEqual(w._contradicted(v3.OWNER), {})
                w._db.set_trace_callback(None)
                asked = [sql for sql in asked if "q.digest" in sql]
                self.assertEqual(len(asked), 1)
                plan = [row[3] for row in w._db.execute("EXPLAIN QUERY PLAN " + asked[0])]
            self.assertTrue(plan[0].startswith("SCAN q") and plan[1].startswith("SEARCH r "), plan)

    def test_another_writer_while_a_slice_is_open(self):
        for writer in (mock.patch.object(index_module, "SMALL", 0), without_index()):
            history = self.small()
            path, _ = history.paths
            with World(path) as w, w.near(v3.OWNER, SCOPE, about_question("Ann", "Cem")) as sliced:
                self.assertTrue(sliced)
                self.assertEqual(v3._ask(w, SCOPE, {"question": ["Ann", "Cem"]})["status"], "answered")
                with writer:
                    v3.handle({"v": 1, "op": "withdraw", "world": path, "story": "told 0", "by": "Mina"}, {})
                self.assertEqual(v3._ask(w, SCOPE, {"question": ["Ann", "Cem"]})["status"], "missing")
            for name in history.paths:
                Path(name).unlink()

    def test_a_failed_write_does_not_bring_an_old_slice_back(self):
        path, _ = self.small().paths
        with World(path) as w, w.near(v3.OWNER, SCOPE, about_question("Ann", "Cem")):
            with without_index():                              # Older code writes, so the slice is out of date.
                v3.handle({"v": 1, "op": "withdraw", "world": path, "story": "told 1", "by": "Mina"}, {})
            w._before_commit = mock.Mock(side_effect=RuntimeError("power cut"))
            with self.assertRaises(RuntimeError):              # The index is built again, and this is undone.
                w.revoke_root(v3.OWNER, SCOPE, "nothing")
            w._before_commit = None
            with World(path) as other:
                self.assertEqual(w.project(v3.OWNER), other.project(v3.OWNER))

    def test_an_interruption_at_every_write(self):
        commands = [{"op": "confirm", "by": "Mina", "relation": ["Gus", "son", "Hal"], "source": "told 2"},
                    {"op": "teach", "by": "Mina", "rule": ["son", "sister", "aunt"], "story": "told 0"},
                    {"op": "challenge", "by": "Mina", "rule": ["son", "sister", "niece"], "story": "told 0"},
                    {"op": "withdraw", "by": "Mina", "story": "told 1"},
                    {"op": "withdraw", "by": "Mina", "rule": ["son", "sister"]}]
        history = self.small()
        history.do(("read", [("Gus", "son", "Hal"), ("Hal", "sister", "Ida")], "told 2"))
        start = [Path(p).read_bytes() for p in history.paths]
        real, stops = World._transaction, 0
        for command in commands:
            for stop in range(1, 40):
                for path, content in zip(history.paths, start):
                    Path(path).write_bytes(content)
                outs = []
                for path, patch in zip(history.paths, (mock.patch.object(index_module, "SMALL", 0), without_index())):
                    count = 0

                    def cut(world, hook=True):
                        nonlocal count
                        count += hook
                        if count == stop:
                            world._before_commit = mock.Mock(side_effect=sqlite3.OperationalError("power cut"))
                        return real(world, hook)
                    with patch:
                        with mock.patch.object(World, "_transaction", cut):
                            outs.append(v3.handle({"v": 1, "world": path, **command}, {}))
                        outs.append(self.ask(path))
                        outs.append(v3.handle({"v": 1, "world": path, **command}, {}))
                self.assertEqual(outs[:3], outs[3:], (command, stop))
                old, new, current = built_again(history.paths[0])
                self.assertTrue(current)
                self.assertEqual(old, new)
                history.compare(self, (command, stop))
                stops += 1
                if count < stop:                              # The command ended before this write.
                    break
            else:
                self.fail("A command with forty writes")
        self.assertGreater(stops, 20)

    def test_odd_records_come_along_and_only_too_many_of_them_make_a_scope_slow(self):
        history = self.small()
        path, _ = history.paths
        question = {"v": 1, "op": "ask", "question": ["Ann", "Cem"]}

        def store(numbers, payload):
            for name, patch in zip(history.paths, (mock.patch.object(index_module, "SMALL", 0), without_index())):
                with patch, World(name) as w:
                    for number in numbers:
                        w.admit(Key(v3.OWNER, "peer", "invented/1", f"odd {number}", 1), "decision", SCOPE, payload,
                                {"provider": "peer"})

        def slices(scope=SCOPE):
            with World(path) as w, w.near(v3.OWNER, scope, about_question("Ann", "Cem")) as sliced:
                return sliced

        def asked():
            out = v3.handle({**question, "world": path}, {})
            with without_index():
                plain = v3.handle({**question, "world": path}, {})
            slow = out.pop("read_everything", None)
            if slow is None:
                history.compare(self)
            self.assertEqual(out, plain)
            self.assertEqual(out["status"], "answered")
            return slow
        with mock.patch.object(index_module, "MAX_ODD", 3):
            store(range(3), {"head": "Ann", "relation": "son", "tail": 7})
            self.assertEqual((slices(), asked()), (True, None))
            store([3], {"head": "Ann", "relation": "son", "tail": 7})
            self.assertEqual((slices(), slices("elsewhere"), asked()["records"]), (False, True, 4))
            for name, patch in zip(history.paths, (mock.patch.object(index_module, "SMALL", 0), without_index())):
                with patch, World(name) as w:                 # The owner can end it.
                    w.withdraw(v3.OWNER, "peer", "peer/odd 3", 1)
            self.assertEqual((slices(), asked()), (True, None))
        old, new, _ = built_again(path)
        self.assertEqual(old, new)

    def test_a_teaching_that_arrived_during_the_hold_counts_after_the_release(self):
        """No rule is stored for it while it waits, so only the teaching itself names its origin."""
        told, rule = [("Ann", "son", "Ben"), ("Ben", "sister", "Cem")], ["son", "sister", "niece"]
        for name in ({"story": "copy"}, {"origin": "text:" + text_digest("kinship_text", told_as_text(told))}):
            with self.subTest(name):
                history = History(self.folder, str(*name))
                steps = [("send", "peer", "sent", 0, 1), ("read", told, "copy"),
                         *(("command", "confirm", {"by": "Mina", "relation": list(edge), "source": "copy"}, None) for edge in told),
                         ("revoke", "peer", None, "peer:1", 2),              # by the owner
                         ("receive", "Alice", rule, True, 0, told),
                         ("command", "release", {"by": "Mina", "note": "Really two", **name}, None)]
                history.texts = [told]
                for step in steps:
                    one, other = history.do(step)
                    self.assertEqual(one, other, step)
                    question = [{"question": ["Ann", "Cem"], "source": "copy"}]
                    here = history.answers(history.paths[0], question)
                    with without_index():
                        self.assertEqual(here, history.answers(history.paths[1], question), step)
                self.assertEqual((one["status"], here[0]["status"]), ("released", "answered"), one)

    def test_what_was_made_from_a_record_waits_and_a_record_that_says_the_same_replaces_it(self):
        """Dana and Eve read the same in two stories together. Neither story alone leads to their records."""
        path = str(Path(self.folder) / "made")

        def admit(who, words, source, *upstream):
            key = Key(v3.OWNER, "from:" + who, "invented/1", "relation", 1)
            with World(path) as w:
                w.admit_evidence(key, "observation", SCOPE, dict(zip(("head", "relation", "tail"), words), source=source),
                                 {"provider": "peer", "supplier": who}, "supported", upstream=upstream)
            return key

        def asked():
            one = v3.handle({"v": 1, "op": "ask", "world": path, "question": ["Eve", "Dan"]}, {})
            with without_index():
                self.assertEqual(one, v3.handle({"v": 1, "op": "ask", "world": path, "question": ["Eve", "Dan"]}, {}))
            return one["status"]
        with World(path) as w:
            stories = [admit_story(w, v3.OWNER, SCOPE, f"sent {i}", f"Invented text {i}.", root=f"peer:{i}", supplier="peer")[0]
                       for i in (1, 2)]
        read = admit("dana", ["Dan", "son", "Eve"], "sent 1", *stories)
        admit("node", ["Eve", "father", "Dan"], "made", read)
        self.assertEqual(asked(), "answered")
        with World(path) as w:
            w.withdraw(v3.OWNER, read.store, read.store + "/relation", 1, by="dana")
        self.assertEqual(asked(), "missing")
        real = index_module.links

        def without(*sorts):
            return mock.patch.object(index_module, "links", lambda *a: [w for w in real(*a) if w[0] not in sorts])
        with without("made"), mock.patch.object(index_module.Index, "sources", lambda *_: []), self.assertRaises(AssertionError):
            asked()
        admit("eve", ["Dan", "son", "Eve"], "sent 1", *stories)
        self.assertEqual(asked(), "answered")
        with without("made"):
            self.assertEqual(asked(), "answered")
        with without("made", "same"), self.assertRaises(AssertionError):
            asked()

    def lines(self, name, *lengths):
        """A journal with ways of these lengths from Ann to Zoe. Each way is a story of its own."""
        path = str(Path(self.folder) / name)
        with World(path) as w:
            for i, length in enumerate(lengths):
                people = ["Ann", *(f"W{i}.{at}" for at in range(1, length)), "Zoe"]
                key, _ = admit_story(w, v3.OWNER, SCOPE, f"way {i}", f"Way {i}.", root=f"peer:{i}", supplier="peer")
                for at, (a, b) in enumerate(zip(people, people[1:])):
                    w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", f"{i}-{at}", 1), "observation", SCOPE,
                                     {"head": a, "relation": "son", "tail": b, "source": f"way {i}"},
                                     {"provider": "peer", "supplier": "peer"}, "supported", upstream=[key])
        return path

    def both(self, path):
        out = v3.handle({"v": 1, "op": "ask", "world": path, "question": ["Ann", "Zoe"]}, {})
        with without_index():
            return out, v3.handle({"v": 1, "op": "ask", "world": path, "question": ["Ann", "Zoe"]}, {})

    def test_a_longer_path_is_told_although_it_is_far_away(self):
        for length in (4, 5, 8, 16, 32):
            for short in ((), (1,), (4,)):                    # With an answer beside it, and with an open question.
                with self.subTest(length=length, short=short):
                    one, other = self.both(self.lines(f"{length} {short}", length, *short))
                    self.assertEqual(one, other)
                    self.assertEqual("search_limit" in one, length > 4)
                    self.assertEqual(one["status"], "answered" if short == (1,) else "missing")

    def test_when_the_longer_path_in_the_slice_does_not_count_another_one_is_found(self):
        path = self.lines("two", 6, 9)
        for gone, told in ((None, True), (0, True), (1, False)):
            if gone is not None:
                with World(path) as w:
                    w.revoke_root(v3.OWNER, SCOPE, f"peer:{gone}")
            one, other = self.both(path)
            self.assertEqual(one, other)
            self.assertEqual("search_limit" in one, told, gone)

    def test_a_notice_is_never_left_out_when_the_limit_is_reached(self):
        far, near, none = self.lines("far", 32), self.lines("near", 12, 32), self.lines("none", 3)
        with World(none) as w:                                # A long way that leads elsewhere.
            for at in range(40):
                w.admit_evidence(Key(v3.OWNER, "from:peer", "invented/1", f"other {at}", 1), "observation", SCOPE,
                                 {"head": "Ann" if at == 0 else f"X{at}", "relation": "son", "tail": f"X{at + 1}", "source": "x"},
                                 {"provider": "peer", "supplier": "peer"}, "supported", root="peer:x", content="x")
        with mock.patch("applications.cli.near.MAX_FAR", 20):
            for path, determined in ((far, False), (near, True), (none, False)):
                one, _ = self.both(path)
                self.assertEqual(one["search_limit"].get("determined", True), determined, path)
        self.assertNotIn("search_limit", self.both(none)[0])

    def test_a_notice_that_is_left_out_is_noticed(self):
        """Three deliberate faults. Each one makes an answer differ from the one without the index."""
        path, two = self.lines("faults", 8), self.lines("two ways", 6, 9)
        with World(two) as w:                                 # The one that the slice takes first.
            w.revoke_root(v3.OWNER, SCOPE, "peer:1")
        near = "applications.cli.near."
        for at, name, fault in ((path, "longer_path", lambda *_: False), (path, "_one_longer_way", lambda *_: set()),
                                (two, "_every_link", lambda *_: set())):
            one, other = self.both(at)
            self.assertEqual(one, other)
            with self.subTest(name), mock.patch(near + name, fault):
                if name == "_one_longer_way":                 # The second look repairs this one. Without it:
                    with mock.patch(near + "_every_link", fault):
                        one, other = self.both(at)
                else:
                    one, other = self.both(at)
                self.assertNotEqual(one, other)

    def test_long_chains_of_records_made_from_each_other(self):
        for length in (2, 3, 8, 32):
            with self.subTest(length):
                paths, results = [str(Path(self.folder) / f"made {length} {way}") for way in ("indexed", "plain")], []
                for path, patch in zip(paths, (mock.patch.object(index_module, "SMALL", 0), without_index())):
                    with patch:
                        results.append(self.chain_of_records(path, length))
                self.assertEqual(*results)
                self.assertIn("on_hold", results[0][-1])

    def chain_of_records(self, path, length):
        """Each one from the one before. Every third says the same as the first. Then some are taken back."""
        out = []
        with World(path) as w:
            last, _ = admit_story(w, v3.OWNER, SCOPE, "sent", "A story.", root="peer:1", supplier="peer")
            keys = []
            for at in range(length):
                key = Key(v3.OWNER, "from:peer", "invented/1", f"link {at}", 1)
                a, b = ("Ann", "Ben") if at % 3 == 0 else (f"C{at}", "Dan")
                out.append(w.admit_evidence(key, "observation", SCOPE, {"head": a, "relation": "son", "tail": b, "source": "sent"},
                                            {"provider": "peer", "supplier": "peer"}, "supported", upstream=[last]).outcome)
                keys.append(key)
                last = key
        for at in (length // 2, 0, length - 2):
            with World(path) as w:
                out.append(w.withdraw(v3.OWNER, keys[at].store, f"{keys[at].store}/link {at}", 1, by="peer"))
            with World(path) as w:
                new = Key(v3.OWNER, "from:peer", "invented/1", f"after {at}", 1)
                out.append(w.admit_evidence(new, "observation", SCOPE, {"said": at}, {"provider": "peer", "supplier": "peer"},
                                            "supported", upstream=[keys[-1]]).outcome)
                out.append((w.project(v3.OWNER), w._schema()))
            for person in ("Ann", f"C{length - 1}"):
                out.append(v3.handle({"v": 1, "op": "ask", "world": path, "question": [person, "Ben" if person == "Ann" else "Dan"]}, {}))
        return [*out, [r["state"] for r in out[-3][0]["records"]]]

    def test_deliberate_faults_are_caught(self):
        """Each fault leaves out one thing that the index must know. The fixed steps below then show a difference."""
        def told(people, name):
            a, b, c = people
            return [("read", [(a, "son", b), (b, "sister", c)], name)] + [
                ("command", "confirm", {"by": "Mina", "relation": r, "source": name}, None)
                for r in ([a, "son", b], [b, "sister", c])]
        rule = ["son", "sister", "niece"]
        steps = [*told(["Ann", "Ben", "Cem"], "told 0"), *told(["Ann", "Ben", "Cem"], "told 1"),
                 *told(["Dan", "Eve", "Fay"], "told 2"),
                 ("command", "teach", {"rule": rule, "by": "Omid", "story": "told 0"}, None),
                 ("command", "challenge", {"rule": rule, "by": "Sara", "reference": "book one"}, None),
                 ("command", "withdraw", {"challenge": rule, "by": "Sara"}, None),
                 ("send", "node", "told 3", 0, 1), ("send", "peer", "told 4", 0, 2),
                 ("send", "peer", "told 5", 0, 3), ("send", "peer", "told 6", .9, 8),     # one origin, two texts
                 ("take back", "peer", None, "peer:2", 2),
                 ("command", "withdraw", {"story": "told 2", "by": "Mina"}, None),
                 ("command", "withdraw", {"story": "told 0", "by": "Mina"}, None)]
        questions = [{"question": ["Ann", "Cem"], "source": "told 1"}] + [
            {"question": ["Dan", "Fay"], "source": name} for name in ("told 3", "told 4", "told 5")]
        real, pairs = index_module.links, index_module._pairs

        def run(name):
            path = str(Path(self.folder) / f"fault {name}")
            history, out = History.__new__(History), []
            history.texts = [[("Dan", "son", "Eve"), ("Eve", "sister", "Fay")], [("Gus", "son", "Hal"), ("Hal", "sister", "Ida")]]
            for step in steps:
                out.append((history.run(path, step), history.answers(path, questions), history.state(path)))
                yield out[-1], path

        with without_index():
            expected = [result for result, _ in run("plain")]
        self.assertTrue(any("on_hold" in a for _, answers, _ in expected for a in answers))
        self.assertTrue(any(a["status"] == "held" for _, answers, _ in expected for a in answers))

        def caught(name):
            for want, (have, path) in zip(expected, run(name)):
                old, new, _ = built_again(path)
                if want != have or old != new:
                    return True
            return False
        self.assertFalse(caught("none"))
        faults = {sort: [mock.patch.object(module, "links", lambda *a, sort=sort: [w for w in real(*a) if w[0] != sort])
                         for module in (index_module, world_module)]
                  for sort in ("show", "content", "note")}
        faults["challenge"] = [mock.patch.object(index_module, "_pairs", lambda p: [] if "refutes" in p else pairs(p))]
        faults["origins"] = [mock.patch.object(index_module.Index, "file_origins", lambda *_: None)]
        faults["dependents"] = [mock.patch.object(index_module.Near, "reach_what_rests_on_it", lambda *_: None)]
        for name, patches in faults.items():
            with self.subTest(name):
                for patch in patches:
                    patch.start()
                try:
                    self.assertTrue(caught(name))
                finally:
                    for patch in patches:
                        patch.stop()


if __name__ == "__main__":
    unittest.main()
