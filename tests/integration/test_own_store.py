# SPDX-License-Identifier: MIT
"""Every participant has a store of their own, and the journal checks it (T57).

Two contents under one record name are a contradiction, and a newer revision replaces an older one.
So nobody may write under the name of somebody else. The store of a record with a supplier carries
the name of the supplier, and two stores are never mixed up, whatever their names look like. People
and stories are invented. Nothing here runs or measures ERGT.
"""
from itertools import permutations
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from applications.cli.v3 import GRAPH_SCOPE, OWNER
from core.orchestration.world import Key, StoreRefused, World, WorldError
sys.path.insert(0, str(Path(__file__).parent))
import test_shared_rule as people  # noqa: E402

ME, SCOPE = "local-owner", "family"
no_check = mock.patch.object(World, "_check_provenance", staticmethod(lambda key, provenance: None))   # As before T57.


def say(store, by, text="A", record="story", revision=1, schema="invented/1", how="admit_evidence", **origins):
    """One record. by: the supplier, None for the owner of the journal."""
    if how == "admit_evidence" and not origins:
        origins = dict(root=text, content=text)
    provenance = {"provider": "peer", **({"supplier": by} if by is not None else {})}
    return lambda w: getattr(w, how)(Key(ME, store, schema, record, revision), "observation", SCOPE, {"text": text},
                                     provenance, "supported", **origins).outcome


def shown(w):
    """{(store, record): (text, state)}"""
    return {tuple(json.loads(r["key"])[1:4:2]): (r["payload"]["text"], r["state"]) for r in w.project(ME, SCOPE)["records"]}


class OwnStore(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    # The store carries the name --------------------------------------------------------------------
    def test_nobody_writes_into_the_store_of_somebody_else(self):
        with World(":memory:") as w:
            say("peer:alice", "alice")(w)
            before = w.state_digest(ME), w.counts(), w.generation
            for step in (say("peer:alice", "mallory", "B"),                                     # A contradiction
                         say("peer:alice", "mallory", "B", revision=2),                          # A replacement
                         say("peer:alice", "mallory", "B", schema="other/1", revision=2),
                         say("peer:alice", "mallory", "A"),                                      # Not even the same once more
                         say("peer:alice", "mallory", "B", record="new"),
                         say("peer:alice", "mallory", "B", upstream=[Key(ME, "peer:bob", "invented/1", "later", 1)]),
                         say("peer:alice", "mallory", "B", how="admit"), say("peer:alice", "mallory", "B", revision=2, how="admit")):
                with self.assertRaises(StoreRefused) as refused:
                    step(w)
                self.assertEqual(refused.exception.reason, "store_without_supplier_name")
                self.assertIn(refused.exception.reason, str(refused.exception))
                self.assertEqual((w.state_digest(ME), w.counts(), w.generation), before)
        self.assertTrue(issubclass(StoreRefused, WorldError))

    def test_what_counts_as_the_name(self):
        """Everything after the first colon, and exactly that."""
        good = [("peer:alice", "alice"), ("peer:alice:team", "alice:team"), ("peer:alice/team", "alice/team"), ("reader: x", " x"),
                ("peer:", None), ("peer:alice", None), ("rules", None)]
        bad = [("peer:alice:team", "team"), ("peer:alice:team", "alice"), ("alice", "alice"), ("peer", "alice"), ("peer:Alice", "alice"),
               ("peer:alice ", "alice"), ("peer:alice/team", "alice"), ("peer:alice", "alice/team"), ("alice:peer", "alice")]
        with World(":memory:") as w:
            for i, (store, by) in enumerate(good):
                with self.subTest(store=store, by=by):
                    self.assertEqual(say(store, by, record=f"r{i}")(w), "imported")
            for store, by in bad:
                with self.subTest(store=store, by=by), self.assertRaises(StoreRefused):
                    say(store, by)(w)

    def test_a_file_from_a_sender_with_any_name_is_received(self):
        brain = people.Brain(self, self.folder, "ben")
        alice = people.Brain(self, self.folder, "alice")
        alice.tell("north")
        alice.teach("Omid", "north")
        for name in ("a:b", "a/b", "origins:alice", "Zoë B."):
            with self.subTest(name=name):
                self.assertEqual(brain.receive(alice.share(name=name), name)["status"], "received")
        with World(brain.world) as w:
            suppliers = {o["supplier"] for o in w.originals(OWNER, GRAPH_SCOPE)} - {None}
        self.assertEqual(suppliers, {"a:b", "a/b", "origins:alice", "Zoë B."})

    # A journal from before ----------------------------------------------------------------------------
    def test_a_journal_from_before_is_read_and_goes_on_as_before(self):
        """The check is made when something is stored. What an earlier version let in stays where it is."""
        over = say("peer:alice", "mallory", "M", revision=2)
        waits = say("reader:dana", "mallory", "read", record="r", upstream=[Key(ME, "peer:bob", "invented/1", "story", 1)])
        path = str(self.folder / "old.sqlite3")
        with no_check, World(path) as w:
            say("peer:alice", "alice")(w), over(w), waits(w)
            old = w.project(ME, SCOPE), w.evidence(ME, SCOPE)
        content = Path(path).read_bytes()
        with World(path) as w:
            self.assertEqual((w.project(ME, SCOPE), w.evidence(ME, SCOPE)), old)
            self.assertEqual(shown(w), {("peer:alice", "story"): ("M", "supported")})
        self.assertEqual(Path(path).read_bytes(), content)
        with World(path) as w:
            say("peer:bob", "bob", "B")(w)                                                # What waited in the file still comes in.
            self.assertEqual(shown(w)["reader:dana", "r"], ("read", "supported"))
            self.assertEqual(w.withdraw(ME, "peer:alice", "peer:alice/story", 2, by="mallory").status, "withdrawn")
            self.assertEqual(shown(w)["peer:alice", "story"], ("A", "supported"))
            for step in (over, waits):
                with self.assertRaises(StoreRefused):
                    step(w)

    # Two stores are two stores ----------------------------------------------------------------------------
    def test_two_names_that_overlap_at_a_slash_are_two_records(self):
        """The record team/x of alice, and the record x of alice/team, used to be one line."""
        for first, second in ((1, 1), (1, 2), (2, 1)):
            for order in permutations((say("peer:alice", "alice", "A", "team/x", first), say("peer:alice/team", "alice/team", "B", "x", second))):
                with self.subTest(revisions=(first, second)), World(":memory:") as w:
                    self.assertEqual([step(w) for step in order], ["imported"] * 2)
                    self.assertEqual(shown(w), {("peer:alice", "team/x"): ("A", "supported"), ("peer:alice/team", "x"): ("B", "supported")})
                    self.assertEqual(sorted(w.evidence(ME, SCOPE)["active"]), ["A", "B"])

    def test_the_same_for_records_without_an_origin(self):
        with World(":memory:") as w:
            say("peer:alice", "alice", "A", "team/x", how="admit")(w), say("peer:alice/team", "alice/team", "B", "x", 2, how="admit")(w)
            self.assertEqual({text for text, _ in shown(w).values()}, {"A", "B"})

    def test_what_was_made_from_a_source_that_lost_its_name_and_a_store_that_overlaps(self):
        """alice removes her last name for A. Another store with a newer record of the same line is no replacement."""
        read = say("reader:dana", "dana", "read", "r", upstream=[Key(ME, "peer:alice", "invented/1", "team/x", 1)])
        for other in ([], [say("peer:alice/team", "alice/team", "B", "x", 2)]):
            with self.subTest(other=bool(other)), World(":memory:") as w:
                for step in (say("peer:alice", "alice", "A", "team/x"), read, *other):
                    step(w)
                w.remove_alias(ME, "peer:alice", "peer:alice/team/x", 1)
                self.assertEqual(shown(w)["reader:dana", "r"], ("read", "supported"))

    def test_a_withdrawal_reaches_only_its_own_store(self):
        steps = say("peer:alice", "alice", "A", "team/x"), say("peer:alice/team", "alice/team", "B", "x")
        for by in (None, "alice"):
            for back in ("withdraw", "remove_alias"):
                for order in permutations((*steps, lambda w: getattr(w, back)(ME, "peer:alice", "peer:alice/team/x", 1, by=by))):
                    with self.subTest(by=by, back=back), World(":memory:") as w:
                        for step in order:
                            step(w)
                        self.assertEqual(shown(w), {("peer:alice/team", "x"): ("B", "supported")})

    def test_withdrawals_that_an_earlier_version_stored_still_hold(self):
        """The rows are written here as that version wrote them. Nothing about them has changed."""
        path = str(self.folder / "old.sqlite3")
        with World(path) as w:
            for record in ("story", "team/x"):
                say("peer:alice", "alice", "A" + record, record)(w)
                say("peer:bob", "bob", "B" + record, record)(w)
            w.withdraw(ME, "peer:nobody", "peer:nobody/x", 1), w.withdraw(ME, "peer:nobody", "peer:nobody/x", 1, by="nobody")
        with sqlite3.connect(path) as db:
            for record in ("story", "team/x"):
                line = "peer:alice/" + record
                db.execute("INSERT INTO floors VALUES (?, ?, ?, 1)", (ME, "peer:alice", line))
                db.execute("INSERT INTO source_floors VALUES (?, ?, ?, 1)", (ME, "peer:alice", line))
                target = json.dumps(["source", "peer:bob", "peer:bob/" + record], separators=(",", ":"))
                db.execute("INSERT INTO supplier_floors VALUES (?, 'bob', ?, 1, 99)", (ME, target))
        db.close()
        with World(path) as w:
            self.assertEqual(shown(w), {})
            for record in ("story", "team/x"):
                for store, by, text in (("peer:alice", "alice", "A"), ("peer:bob", "bob", "B")):
                    self.assertNotEqual(say(store, by, text + record, record)(w), "imported")    # The same message again
            self.assertEqual(shown(w), {})
            self.assertEqual(say("peer:alice", "alice", "new", "team/x", 2)(w), "imported")
            self.assertEqual(shown(w), {("peer:alice", "team/x"): ("new", "supported")})


if __name__ == "__main__":
    unittest.main()
