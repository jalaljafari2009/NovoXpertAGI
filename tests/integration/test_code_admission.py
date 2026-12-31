# SPDX-License-Identifier: MIT
"""A code reading supports a decision only after admission. Other readings behave as before.

Readings are fixtures, parser output or a hand-made result under a stub name. No learned reader runs.
"""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from adapters.readers.ast_baseline import AstBaselineReader
from adapters.readers.flow import FlowReader
from adapters.readers.keyed_filter import ParserReader, syntax_checker
from adapters.readers.world_bridge import ADMISSION, graph, relations, store_reading
from core.orchestration.profile import admit
from core.orchestration.reader import Binding, FixtureReader, ReadResult, Reading, Region
from core.orchestration.world import Key, World
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "unit"))
from test_ast_reader import KEEP_FIRST  # noqa: E402
from test_profile import EDGES, SPANS, W1, evidence, helper, reading, region  # noqa: E402

ME, SCOPE = "owner", "code"
WRONG = [(h, "guards_seen" if r == "guards_unseen" else r, t) for h, r, t in EDGES]


class CodeAdmission(unittest.TestCase):
    def setUp(self):
        self.world = World(":memory:")
        self.addCleanup(lambda: self.world.close())

    def store(self, reg, read, **more):
        return store_reading(self.world, ME, SCOPE, reg, FixtureReader({reg.digest: read}).read(reg), **more)

    def confirm(self, stored):
        """An owner confirms every relation. That must not stand in for admission."""
        for i, key in enumerate(stored.keys):
            seen = Key(ME, "inspector", "novoxpert.check/1", key.record, 1)
            self.world.admit(seen, "observation", SCOPE, {"confirmed": key.text},
                             {"provider": "local-verifier"}, "supported")
            self.world.promote(key, seen)

    def deciding(self):
        return relations(self.world, ME, SCOPE)

    def visible(self):
        return relations(self.world, ME, SCOPE, supported_only=False)

    def test_an_admitted_reading_supports_after_confirmation(self):
        reg = region()
        stored = store_reading(self.world, ME, SCOPE, reg, ParserReader().read(reg))
        self.assertEqual(stored.admission, {"status": "admitted", "reason": "syntax_established", "usable": True})
        self.assertEqual(self.deciding(), [])                  # Admission alone confirms nothing.
        self.confirm(stored)
        self.assertEqual(len(self.deciding()), len(stored.keys))

    def test_a_disputed_reading_stays_visible_and_decides_nothing(self):
        stored = self.store(region(), reading(edges=WRONG))
        self.assertEqual((stored.admission["status"], stored.admission["usable"]), ("disputed", False))
        self.confirm(stored)
        self.assertEqual(self.deciding(), [])
        self.assertEqual(len(self.visible()), len(stored.keys))
        self.assertEqual({why for _, why in graph(self.world, ME, SCOPE)}, {"not_admitted"})

    def test_an_incomplete_or_malformed_reading_decides_nothing(self):
        whole = reading()
        for read, status in ((Reading("w1", whole.bindings, unresolved=("key",)), "unresolved"),
                             (Reading("w1", whole.bindings[:-1]), "rejected")):
            with self.subTest(status=status), World(":memory:") as self.world:
                stored = self.store(region(), read)
                self.assertEqual((stored.admission["status"], stored.admission["usable"]), (status, False))
                self.confirm(stored)
                self.assertEqual((self.deciding(), len(self.visible())), ([], len(stored.keys)))

    def test_evidence_opens_an_unresolved_reading_and_can_dispute_it_for_good(self):
        text, spans = helper()
        reg, read = region(text), reading(spans)
        first = self.store(reg, read)
        self.confirm(first)
        self.assertEqual((first.admission["status"], self.deciding()), ("unresolved", []))
        event = admit(reg, FixtureReader({reg.digest: read}).read(reg), "fixture", syntax_checker)
        good = evidence(event)
        second = self.store(reg, read, evidence=good)
        self.assertEqual((second.admission["status"], second.admission["usable"]), ("unresolved", True))
        self.assertEqual(set(second.outcomes), {"already_seen"})
        self.assertEqual(len(self.deciding()), len(first.keys))
        self.assertTrue(self.store(reg, read).admission["usable"])       # A repeat keeps the evidence.
        bad = dict(good, cases=[{"rows": [{"id": 1}, {"id": 1}], "kept": [0, 1]}])
        self.assertEqual(self.store(reg, read, evidence=bad).admission["reason"], "behaviour_conflict")
        for more in ({}, {"evidence": good}):
            self.assertEqual(self.store(reg, read, **more).admission["status"], "disputed")
        self.assertEqual((self.deciding(), len(self.visible())), ([], len(first.keys)))

    def test_evidence_cases_start_with_an_empty_memory(self):
        text, spans = helper()
        reg, read = region(text), reading(spans)
        event = admit(reg, FixtureReader({reg.digest: read}).read(reg), "fixture", syntax_checker)
        prior, run = {"id": 1}, [{"id": 1}, {"id": 2}]
        # A caller handed in a memory that already held {"id": 1}, so the run kept only its second row.
        wrapped = [([prior, *run], [0, 2]), ([prior, {"id": 1}], [0]),
                   ([prior, {"id": 2}, {"id": 2}], [0, 1])]
        supported = self.store(reg, read, evidence=evidence(event, cases=wrapped))
        self.assertEqual((supported.admission["status"], supported.admission["usable"]), ("unresolved", True))
        # Reported on its own, the same run looks like a contradiction and is disputed for good.
        # In each report only one part is wrong, so each of the two checks has to notice it alone.
        # `repeat` is no way out: its first call starts with an empty memory too.
        good, alone = evidence(event), {"rows": run, "kept": [1]}
        for bad in (dict(good, cases=[*good["cases"], alone]),
                    dict(good, repeat={"rows": run, "kept": [[1], [1]]})):
            with self.subTest(bad=bad), World(":memory:") as self.world:
                self.assertTrue(self.store(reg, read, evidence=good).admission["usable"])
                disputed = self.store(reg, read, evidence=bad).admission
                self.assertEqual((disputed["reason"], disputed["usable"]), ("behaviour_conflict", False))
                self.assertEqual(self.store(reg, read).admission["status"], "disputed")

    def test_withdrawn_admission_is_not_restored_by_reading_again(self):
        reg = region()
        self.confirm(self.store(reg, reading()))
        self.assertTrue(self.deciding())
        record = next(r for r in self.world.project(ME, SCOPE)["records"] if r["kind"] == "decision")
        self.world.withdraw(ME, record["origin"], record["payload"]["reading"], record["revision"])
        self.assertEqual(self.store(reg, reading()).admission["status"], "withdrawn")
        self.assertEqual(self.deciding(), [])

    def test_a_learned_reading_passes_the_same_gate(self):
        reg = region()
        for edges, status in ((EDGES, "admitted"), (WRONG, "disputed")):
            with World(":memory:") as self.world:
                result = ReadResult("ergt", "proposed", "r", "stub/1", None, reading(edges=edges))
                stored = store_reading(self.world, ME, SCOPE, reg, result)
                self.assertEqual(stored.admission["status"], status)
                self.confirm(stored)
                self.assertEqual(bool(self.deciding()), status == "admitted")

    def test_code_tasks_without_an_admission_step_never_decide(self):
        flow = Region("f", "def f(x):\n    y = x\n    return y\n", "py.flow/1")
        old = Region("g", KEEP_FIRST, "python_duplicate_filter")
        for reader, reg in ((FlowReader(), flow), (AstBaselineReader(), old)):
            with self.subTest(task=reg.task), World(":memory:") as self.world:
                stored = store_reading(self.world, ME, SCOPE, reg, reader.read(reg))
                self.assertEqual((stored.status, stored.admission["reason"]), ("stored", "no_admission_step"))
                self.confirm(stored)
                self.assertEqual(self.deciding(), [])
                self.assertTrue(self.visible())

    def test_the_gate_survives_a_restart(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "w.sqlite3"
            with World(path) as self.world:
                self.confirm(self.store(region(), reading(edges=WRONG)))
            with World(path) as self.world:
                self.assertEqual((self.deciding(), len(self.visible())), ([], len(SPANS) + len(EDGES)))


class OtherTasks(unittest.TestCase):
    """The exact stored content of kinship and A3 readings, written out so a change is seen."""

    def test_kinship_and_a3_records_and_decisions_are_unchanged(self):
        for task in ("kinship_text", "a3_problem_text"):
            reg = Region("s", "Ava met Ben", task)
            result = ReadResult("ergt", "proposed", "r", "stub/1", "sha256:x",
                                Reading("s", (Binding("Ava", "Ben", "brother", (0, 11), 0.5),)))
            with self.subTest(task=task), World(":memory:") as world:
                stored = store_reading(world, ME, "x", reg, result)
                self.assertIsNone(stored.admission)
                records = world.project(ME, "x")["records"]
                self.assertEqual([r["payload"] for r in records], [{
                    "head": "Ava", "relation": "brother", "tail": "Ben", "span": [0, 11], "score": 0.5,
                    "score_meaning": "comparable within one reader version", "source": "s",
                    "region_digest": reg.digest, "choice": "main", "contested": False}])
                self.assertNotIn(ADMISSION, json.dumps(records))
                self.assertEqual(relations(world, ME, "x"), [])
                seen = Key(ME, "inspector", "novoxpert.check/1", "1", 1)
                world.admit(seen, "observation", "x", {}, {"provider": "local-verifier"}, "supported")
                world.promote(stored.keys[0], seen)
                self.assertEqual(relations(world, ME, "x"), [("Ava", "brother", "Ben", stored.keys[0].text)])
                with self.assertRaises(ValueError):
                    store_reading(world, ME, "x", reg, result, evidence={})


if __name__ == "__main__":
    unittest.main()
