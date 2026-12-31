# SPDX-License-Identifier: MIT
"""G6: data-only exchange persisted in a world journal file, across restarts."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from core.orchestration import exchange
from core.orchestration.world import Key, World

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

    def store(self, world, publisher="demo-lab", revision=1, own=False, scope=SCOPE):
        """The accepted lesson in the journal, on the origin that came with it and, if there is one, on an own origin."""
        peer = {"provider": publisher, "supplier": publisher}
        world.admit_evidence(Key("node-b", "peer:" + publisher, "origin/1", "seen", 1), "observation", scope, {"by": publisher},
                             peer, root="seen by " + publisher)
        if own:
            world.admit_evidence(Key("node-b", "own", "origin/1", "seen", 1), "observation", scope, {"by": "node-b"},
                                 {"provider": "node-b"}, root="seen here")
        self.assertEqual(world.admit_evidence(
            Key("node-b", "peer:" + publisher, exchange.SCHEMA, "label-dedup", revision), "lesson", scope, {"same": ["station", "number"]},
            peer, clauses=[["seen by " + publisher], *([["seen here"]] if own else [])]).outcome, "imported")

    def test_the_reply_to_a_withdrawal_names_what_still_stands(self):
        for own in (False, True):
            with self.subTest(own_support=own), World(":memory:") as world:
                node = exchange.Recipient(world, "node-b", POLICY)
                self.assertIsNone(node.receive(deepcopy(LESSON), "demo-lab").still_stands)      # Not a withdrawal: nobody looked.
                self.assertTrue(node.review(local_check))
                self.store(world, own=own)
                self.store(world, "other-lab")                                                  # Under the same lineage. It stays.
                before = world.project("node-b")
                reply = node.receive(deepcopy(WITHDRAW), "demo-lab")
                self.assertEqual((reply, world.project("node-b")), ("withdrawn", before))       # Naming removes nothing.
                (left,) = reply.still_stands
                key = Key("node-b", "peer:demo-lab", exchange.SCHEMA, "label-dedup", 1).text
                self.assertEqual((left["record"], left["state"], left["rests_on"], left["also_removes"]),
                                 (key, "proposed", [["seen by demo-lab"], *([["seen here"]] if own else [])], []))
                world.revoke_root("node-b", SCOPE, "seen by demo-lab")
                again = node.receive(deepcopy(WITHDRAW), "demo-lab")                            # The same notice once more.
                self.assertEqual((again, [found["rests_on"] for found in again.still_stands]), ("stale", [[["seen here"]]] if own else []))
                self.assertEqual(world.withdraw(*left["withdraw"]), (key,))
                self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab").still_stands, [])
                self.assertEqual([r["origin"] for r in world.project("node-b")["records"] if r["kind"] == "lesson"], ["peer:other-lab"])

    def test_a_newer_revision_does_not_fall_under_the_withdrawal(self):
        node, world = self.node()
        self.store(world, revision=2)
        self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab").still_stands, [])
        (left,) = node.receive(dict(WITHDRAW, revision=3), "demo-lab").still_stands
        self.assertEqual(left["withdraw"][-1], 2)                       # Its own revision. ``withdraw`` knows no scope.
        self.assertIsNone(node.receive(dict(WITHDRAW, revision=0), "demo-lab").still_stands)    # Rejected: nobody looked.

    def test_a_lesson_in_another_scope_does_not_fall_under_the_withdrawal(self):
        node, world = self.node()
        self.store(world, scope="other-labels/v1")
        self.assertEqual(node.receive(deepcopy(WITHDRAW), "demo-lab").still_stands, [])

    def lessons(self, world):
        return {(scope, r["revision"]) for scope in (SCOPE, "other-labels/v1") for r in world.project("node-b", scope)["records"]
                if r["kind"] == "lesson"}

    def test_the_reply_names_what_the_removal_would_take_along(self):
        """``withdraw`` knows no scope and takes every revision up to the given one."""
        node, world = self.node()
        self.store(world, revision=1, scope="other-labels/v1")
        self.store(world, revision=2)
        (left,) = node.receive(dict(WITHDRAW, revision=2), "demo-lab").still_stands
        other = Key("node-b", "peer:demo-lab", exchange.SCHEMA, "label-dedup", 1).text
        self.assertEqual((left["also_removes"], self.lessons(world)), ([other], {(SCOPE, 2), ("other-labels/v1", 1)}))   # Only tried on a copy.
        world.withdraw(*left["withdraw"])
        self.assertEqual(self.lessons(world), set())

    def test_it_also_names_what_rests_on_the_record(self):
        """The record is an original here. With it fall its origin and what was made from it, and a copy of it is on hold."""
        node, world = self.node()
        key, peer = Key("node-b", "peer:demo-lab", exchange.SCHEMA, "label-dedup", 1), {"provider": "demo-lab", "supplier": "demo-lab"}
        made, copy, apart = (Key("node-b", "own", "note/1", name, 1) for name in ("made from it", "copy", "apart"))
        world.admit_evidence(key, "observation", SCOPE, {"says": "a"}, peer, root="A")
        world.admit_evidence(made, "observation", SCOPE, {"says": "b"}, {"provider": "node-b"}, upstream=[key])
        world.admit_evidence(copy, "observation", SCOPE, {"says": "a"}, {"provider": "node-b"}, root="B")
        world.admit_evidence(apart, "observation", SCOPE, {"says": "c"}, {"provider": "node-b"}, root="C")
        (left,) = node.receive(deepcopy(WITHDRAW), "demo-lab").still_stands
        self.assertEqual(left["also_removes"], sorted([made.text, copy.text]))
        world.withdraw(*left["withdraw"])
        self.assertEqual({r["key"]: r["state"] for r in world.project("node-b")["records"]}, {copy.text: "on_hold", apart.text: "proposed"})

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
