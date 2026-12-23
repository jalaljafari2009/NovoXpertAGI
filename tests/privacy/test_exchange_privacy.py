# SPDX-License-Identifier: MIT
"""Privacy checks for the M5 exchange seam that hold on current code (T14 proposal).

Each test pins behaviour that exchange.py already has. Proposed checks that would
need a behaviour change are listed in docs/specifications/exchange-claim.md and are
deliberately not written here. No transport, identity or network is involved.
"""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core.orchestration import exchange
from core.orchestration.world import World

SCOPE = "station-labels/v1"
POLICY = exchange.Policy([
    exchange.ScopePolicy("demo-lab", SCOPE, frozenset({"label-dedup"}),
                         (("station", "text"), ("number", "int")))], {"peer-b"})
LESSON = {"schema": exchange.SCHEMA, "kind": "lesson", "publisher": "demo-lab",
          "lineage": "label-dedup", "revision": 1, "scope": SCOPE,
          "evidence": "synthetic-observation-017", "key_fields": ["station", "number"]}
WITHDRAW = {k: LESSON[k] for k in exchange.BASE} | {"kind": "withdrawal"}
MARKER = "SYNTHETIC_PRIVATE_MARKER"
A, B = {"station": "oak", "number": 27}, {"station": "elm", "number": 27}


class ExportBoundary(unittest.TestCase):
    def test_extra_private_fields_are_refused_before_export(self):
        # P1: a record carrying any key outside the allowlist cannot be prepared.
        for key in ("note", "raw_prompt", "path", "grant", "plan", "code"):
            record = dict(LESSON, **{key: MARKER})
            approval = exchange.approval_for(record, "peer-b")
            self.assertIsNone(exchange.prepare(record, "peer-b", approval, POLICY), key)
        record = dict(WITHDRAW, note=MARKER)
        approval = exchange.approval_for(record, "peer-b")
        self.assertIsNone(exchange.prepare(record, "peer-b", approval, POLICY))

    def test_any_byte_change_needs_a_new_approval(self):
        # P2: approval is bound to the exact preview bytes and one destination.
        approval = exchange.approval_for(LESSON, "peer-b")
        for delta in ({"evidence": "synthetic-observation-018"},
                      {"key_fields": ["number", "station"]}):
            self.assertIsNone(exchange.prepare(dict(LESSON, **delta), "peer-b",
                                               approval, POLICY), delta)
        self.assertIsNone(exchange.prepare(LESSON, "peer-b", ("peer-b", "0" * 64), POLICY))

    def test_preview_is_deterministic_ascii(self):
        # P3: the owner reviews exactly the canonical bytes; key order does not matter.
        record = dict(LESSON, evidence="synthetic \u06f1\u06f2 observation")
        shuffled = dict(reversed(list(record.items())))
        self.assertEqual(exchange.preview(record), exchange.preview(shuffled))
        self.assertTrue(exchange.preview(record).isascii())
        self.assertEqual(exchange.approval_for(record, "peer-b"),
                         exchange.approval_for(shuffled, "peer-b"))

    def test_prepared_copy_is_detached(self):
        # P4: the returned record is a copy; later local edits do not leak into it.
        local = deepcopy(LESSON)
        out = exchange.prepare(local, "peer-b", exchange.approval_for(local, "peer-b"), POLICY)
        local["key_fields"].append(MARKER)
        self.assertNotIn(MARKER.encode(), exchange.preview(out))


class ImportBoundary(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.world = World(Path(tmp.name) / "recipient.sqlite")
        self.addCleanup(self.world.close)
        self.node = exchange.Recipient(self.world, "node-b", POLICY)

    def test_only_an_explicit_true_activates(self):
        # P5: truthy values from a recipient check never activate a received record.
        self.assertEqual(self.node.receive(deepcopy(LESSON), "demo-lab"), "quarantined")
        for result in (1, "yes", [True], None):
            self.assertFalse(self.node.review(lambda record, r=result: r))
            self.assertIsNone(self.node.classify(SCOPE, A, A))

    def test_check_receives_a_copy(self):
        # P6: a recipient check cannot rewrite the stored claim it inspects.
        self.node.receive(deepcopy(LESSON), "demo-lab")

        def tamper(record):
            record["key_fields"][:] = ["number"]
            return True
        self.assertTrue(self.node.review(tamper))
        self.assertIs(self.node.classify(SCOPE, A, B), False)  # station still matters.

    def test_received_text_is_stored_as_inert_data(self):
        # P7: evidence that looks like code stays a string and is never evaluated.
        with TemporaryDirectory() as folder:
            marker = Path(folder) / "ran.txt"
            hostile = "__import__('pathlib').Path(%r).touch()" % str(marker)
            record = dict(LESSON, evidence=hostile)
            self.assertEqual(self.node.receive(record, "demo-lab"), "quarantined")
            self.assertTrue(self.node.review(lambda record: True))
            self.assertIs(self.node.classify(SCOPE, A, B), False)
            self.assertFalse(marker.exists())
        stored = self.world._db.execute("SELECT current FROM exchange").fetchone()[0]
        self.assertIn("__import__", stored)

    def test_replay_after_withdrawal_and_out_of_range_revisions(self):
        # P8: a withdrawal floor refuses replays; revisions are bounded integers.
        self.assertEqual(self.node.receive(deepcopy(LESSON), "demo-lab"), "quarantined")
        self.assertEqual(self.node.receive(dict(WITHDRAW, revision=1), "demo-lab"), "withdrawn")
        self.assertEqual(self.node.receive(deepcopy(LESSON), "demo-lab"), "stale")
        self.assertEqual(self.node.receive(dict(WITHDRAW, revision=1), "demo-lab"), "stale")
        for revision in (2**31, -1, 1.0, "2"):
            self.assertEqual(self.node.receive(dict(LESSON, revision=revision), "demo-lab"),
                             "rejected")
        self.assertEqual(self.node.receive(dict(LESSON, revision=2), "demo-lab"), "quarantined")

    def test_wrong_json_types_are_rejected_without_raising(self):
        # P10: a peer can send any JSON value; none of them may crash the recipient.
        for field in ("schema", "kind", "publisher", "lineage", "revision", "scope", "evidence"):
            for value in ([], {}, None, True):
                record = dict(LESSON, **{field: value})
                self.assertEqual(self.node.receive(record, "demo-lab"), "rejected", (field, value))
        for keys in ([{}], [["a"]], [None], {}, "station"):
            self.assertEqual(self.node.receive(dict(LESSON, key_fields=keys), "demo-lab"),
                             "rejected", keys)

    def test_rejection_reveals_no_detail(self):
        # P9: a refused record yields a fixed status string, never an echo of its content.
        result = self.node.receive(dict(LESSON, note=MARKER), "demo-lab")
        self.assertEqual(result, "rejected")
        self.assertIsNone(self.world._db.execute("SELECT * FROM exchange").fetchone())


if __name__ == "__main__":
    unittest.main()
