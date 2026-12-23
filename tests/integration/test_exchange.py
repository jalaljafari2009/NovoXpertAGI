# SPDX-License-Identifier: MIT
"""G6: data-only exchange persisted in a world journal file, across restarts."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core.orchestration import exchange
from core.orchestration.world import World

SCOPE = "station-labels/v1"
POLICY = exchange.Policy([
    exchange.ScopePolicy("demo-lab", SCOPE, frozenset({"label-dedup"}),
                         (("station", "text"), ("number", "int"))),
    exchange.ScopePolicy("other-lab", SCOPE, frozenset({"label-dedup"}),
                         (("station", "text"), ("number", "int")))], {"peer-b"})
LESSON = {"schema": exchange.SCHEMA, "kind": "lesson", "publisher": "demo-lab",
          "lineage": "label-dedup", "revision": 1, "scope": SCOPE,
          "evidence": "synthetic-observation-017", "key_fields": ["station", "number"]}
WITHDRAW = {k: LESSON[k] for k in exchange.BASE} | {"kind": "withdrawal"}
A, B = {"station": "oak", "number": 27}, {"station": "elm", "number": 27}


def local_check(record):
    # Recipient-owned expectations. Station numbers are local to a station.
    rule = lambda x, y: all(x[k] == y[k] for k in record["key_fields"])
    return rule(A, A) and not rule(A, B)


class Exchange(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "recipient.sqlite"

    def node(self):
        world = World(self.path)
        self.addCleanup(world.close)
        return exchange.Recipient(world, "node-b", POLICY), world

    def test_state_survives_restart(self):
        node, world = self.node()
        self.assertEqual(node.receive(deepcopy(LESSON), "demo-lab"), "quarantined")
        self.assertIsNone(node.classify(SCOPE, A, A))
        world.close()
        node, world = self.node()  # Quarantine persists. Nothing activated itself.
        self.assertIsNone(node.classify(SCOPE, A, A))
        self.assertTrue(node.review(local_check))
        world.close()
        node, _ = self.node()
        self.assertIs(node.classify(SCOPE, A, B), False)
        self.assertEqual(node.receive(deepcopy(LESSON), "demo-lab"), "duplicate")

    def test_withdrawal_before_delivery_survives_restart(self):
        node, world = self.node()
        self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab"), "withdrawn")
        world.close()
        node, _ = self.node()
        self.assertEqual(node.receive(deepcopy(LESSON), "demo-lab"), "stale")
        self.assertIsNone(node.classify(SCOPE, A, A))

    def test_early_withdrawal_keeps_a_later_lesson_inactive(self):
        # T26 (a): the withdrawal overtakes its lesson in transit. No restart.
        node, _ = self.node()
        self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab"), "withdrawn")
        self.assertEqual(node.receive(deepcopy(LESSON), "demo-lab"), "stale")
        self.assertFalse(node.review(local_check))  # Nothing is pending to activate.
        self.assertIsNone(node.classify(SCOPE, A, A))
        self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab"), "stale")
        # Only a newer revision from the publisher can start the lineage again.
        newer = dict(LESSON, revision=2)
        self.assertEqual(node.receive(deepcopy(newer), "demo-lab"), "quarantined")
        self.assertIsNone(node.classify(SCOPE, A, A))

    def test_stale_replay_after_restart_is_refused(self):
        # T26 (b): revision 2 supersedes revision 1. After a restart, an old copy of
        # revision 1, a repeated old withdrawal and a replayed withdrawal are refused.
        node, world = self.node()
        self.assertEqual(node.receive(dict(LESSON, key_fields=["number"]), "demo-lab"),
                         "quarantined")
        self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab"), "withdrawn")
        self.assertEqual(node.receive(dict(LESSON, revision=2), "demo-lab"), "quarantined")
        self.assertTrue(node.review(local_check))
        world.close()
        node, world = self.node()
        self.assertIs(node.classify(SCOPE, A, B), False)
        self.assertEqual(node.receive(dict(LESSON, key_fields=["number"]), "demo-lab"),
                         "stale")
        self.assertEqual(node.receive(deepcopy(LESSON), "demo-lab"), "stale")
        self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab"), "stale")
        self.assertIs(node.classify(SCOPE, A, B), False)  # Revision 2 stays active.
        self.assertEqual(node.receive(dict(WITHDRAW, revision=2), "demo-lab"), "withdrawn")
        world.close()
        node, _ = self.node()
        self.assertIsNone(node.classify(SCOPE, A, A))
        self.assertEqual(node.receive(dict(LESSON, revision=2), "demo-lab"), "stale")
        self.assertEqual(node.receive(dict(WITHDRAW, revision=2), "demo-lab"), "stale")
        self.assertFalse(node.review(local_check))
        self.assertIsNone(node.classify(SCOPE, A, A))

    def test_independent_lineage_is_not_withdrawn_with_another(self):
        node, _ = self.node()
        theirs = dict(LESSON, publisher="other-lab")
        self.assertEqual(node.receive(deepcopy(theirs), "other-lab"), "quarantined")
        self.assertTrue(node.review(local_check))
        self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab"), "withdrawn")
        self.assertIs(node.classify(SCOPE, A, A), True)  # other-lab's copy stays active.
        self.assertEqual(node.receive(dict(WITHDRAW, publisher="other-lab"), "demo-lab"),
                         "rejected")  # Identity must match the claimed publisher.

    def test_failed_check_conflict_and_bad_input(self):
        node, _ = self.node()
        self.assertEqual(node.receive(dict(LESSON, key_fields=["number"]), "demo-lab"),
                         "quarantined")
        self.assertFalse(node.review(local_check))
        self.assertIsNone(node.classify(SCOPE, A, A))
        self.assertEqual(node.receive(deepcopy(LESSON), "demo-lab"), "conflict")
        self.assertFalse(node.review(local_check))
        for delta in ({"code": "x"}, {"revision": True}, {"revision": 0}, {"scope": "x"},
                      {"key_fields": ["station", "station"]}, {"schema": "nx/9"},
                      {"lineage": "other"}, {"evidence": " "}):
            self.assertEqual(node.receive(dict(LESSON, **delta), "demo-lab"), "rejected")
        self.assertEqual(node.receive(deepcopy(LESSON), "unverified"), "rejected")

    def test_export_is_bound_to_bytes_and_destination(self):
        approval = exchange.approval_for(LESSON, "peer-b")
        self.assertEqual(exchange.prepare(LESSON, "peer-b", approval, POLICY), LESSON)
        self.assertIsNone(exchange.prepare(LESSON, "peer-c", approval, POLICY))
        self.assertIsNone(exchange.prepare(dict(LESSON, revision=2), "peer-b", approval, POLICY))
        self.assertIsNone(exchange.prepare(LESSON, "peer-b", None, POLICY))


if __name__ == "__main__":
    unittest.main()
