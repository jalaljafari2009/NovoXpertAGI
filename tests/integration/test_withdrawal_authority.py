# SPDX-License-Identifier: MIT
"""Only the supplier of a source or the local owner may withdraw it (T44).

Alice, Mallory and Bob are invented participants. ``by`` is the name that the receiving
program passes on. Nothing here checks who really sent a message. ``run`` opens the journal
again for every step, so each step follows a restart.
"""
from itertools import permutations
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from adapters.readers import teachings
from core.orchestration.composition import confirmed_rules, stored_rules
from core.orchestration.world import (ROOTED_SCHEMA, SCHEMA, SUPPLIED_SCHEMA, Key, StoreRefused, UnsupportedWorld, WithdrawalRefused,
                                      World, WorldError)

ME, SCOPE = "local-owner", "family"
# A journal in which one participant already wrote into the store of another one.
before_t57 = mock.patch.object(World, "_check_provenance", staticmethod(lambda key, provenance: None))


def supply(who, name="receipt", root="A", content=None, revision=1):
    """A source from one participant, or from a program that names none."""
    provenance = {"provider": "peer", **({"supplier": who} if who else {})}
    return lambda w: w.admit_evidence(Key(ME, f"peer:{who}", "invented/1", name, revision), "observation", SCOPE,
                                      {"text": content or root}, provenance, "supported", root=root,
                                      content=content or root).outcome


def rule(*clauses, name="rule", quorum=1):
    return lambda w: w.admit_evidence(Key(ME, "rules", "invented/1", name, 1), "lesson", SCOPE, {"rule": name},
                                      {"provider": "local"}, "supported", clauses=clauses, quorum=quorum).outcome


def made_from(who="alice", by="alice", name="receipt"):
    """A relation that somebody read in that source. It is bound to the source and has no origin of its own."""
    source = Key(ME, f"peer:{who}", "invented/1", name, 1)
    return lambda w: w.admit_evidence(Key(ME, f"reader:{by}", "invented/1", "relation", 1), "observation", SCOPE,
                                      {"text": "read in A"}, {"provider": "reader", **({"supplier": by} if by else {})},
                                      "supported", upstream=[source]).outcome


def attempt(call):
    try:
        return call()
    except WithdrawalRefused:
        return "refused"


def take_back(who, name="receipt", by=None, revision=1):
    return lambda w: attempt(lambda: w.withdraw(ME, f"peer:{who}", f"peer:{who}/{name}", revision, by=by))


def revoke(by=None, root="A"):
    return lambda w: attempt(lambda: w.revoke_root(ME, SCOPE, root, by=by))


def shown(w):
    return sorted("/".join(json.loads(r["key"])[1:4:2]) for r in w.project(ME, SCOPE)["records"])


def state(w):
    """What must not depend on the order of arrival."""
    evidence = w.evidence(ME, SCOPE)
    return w.state_digest(ME), json.dumps([evidence[k] for k in ("active", "disputed", "revoked")])


class WithdrawalAuthority(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder, self.files = Path(tmp.name), 0

    def run_steps(self, *steps):
        """Every step in a journal opened again. Return the path and the results."""
        self.files += 1
        path, results = self.folder / f"{self.files}.sqlite3", []
        for step in steps:
            with World(path) as w:
                results.append(step(w))
        return path, results

    def after(self, *steps):
        path, results = self.run_steps(*steps)
        with World(path) as w:
            return shown(w), results

    # Who may withdraw ------------------------------------------------------------------
    def test_the_supplier_takes_back_its_own_source_and_what_rests_on_it(self):
        for step in (take_back("alice", by="alice"), revoke("alice")):
            left, results = self.after(supply("alice"), rule(["A"]), step)
            self.assertEqual(left, [])
            self.assertEqual((results[-1].status, results[-1].still_supplied_by), ("withdrawn", ()))

    def test_what_was_made_from_a_source_falls_when_its_supplier_takes_it_back(self):
        """Whoever made it. The same holds for a rule that rests on the same origin, and in every order."""
        for by in ("alice", "bob", None):
            for step in (take_back("alice", by="alice"), revoke("alice")):
                states = set()
                for order in permutations((supply("alice"), made_from(by=by), step)):
                    path, _ = self.run_steps(*order, rule(["A"]))
                    with World(path) as w:
                        evidence = w.evidence(ME, SCOPE)
                        self.assertEqual((shown(w), evidence["active"], evidence["revoked"]), ([], {}, ["A"]))
                        states.add(state(w))
                self.assertEqual(len(states), 1)

    def test_what_was_made_from_a_source_stays_while_somebody_stands_behind_it(self):
        relation, copy = "reader:alice/relation", "peer:mallory/receipt"
        left, results = self.after(supply("alice"), supply("mallory"), made_from(), revoke("alice"))
        self.assertEqual((left, results[-1].still_supplied_by), ([copy, relation], ("mallory",)))
        left, _ = self.after(supply("alice"), made_from(), revoke("alice"), supply("mallory"))
        self.assertEqual(left, [copy, relation])                       # Somebody new supplies the origin.
        left, _ = self.after(supply(None), supply("alice"), made_from(), revoke("alice"))
        self.assertEqual(left, ["peer:None/receipt", relation])        # The owner has it too.
        left, _ = self.after(supply("alice"), made_from(), revoke("mallory"))
        self.assertEqual(left, ["peer:alice/receipt", relation])

    def test_what_was_made_from_a_source_falls_when_its_supplier_replaces_it(self):
        """The same as for a rule on that origin when nothing was made from it."""
        for made in ((), (made_from(),), (made_from(by=None),)):
            states = set()
            for order in permutations((supply("alice"), *made, supply("alice", root="B", revision=2))):
                path, _ = self.run_steps(*order, rule(["A"]), rule(["B"], name="new"))
                with World(path) as w:
                    self.assertEqual((shown(w), list(w.evidence(ME, SCOPE)["active"])), (["peer:alice/receipt", "rules/new"], ["B"]))
                    states.add(state(w))
            self.assertEqual(len(states), 1)

    def test_what_was_made_from_an_older_text_of_the_origin_does_not_count(self):
        """Alice corrects her story. The origin and its rules stay. What was read in the old text is shown and not used."""
        states = set()
        for order in permutations((supply("alice"), made_from(), supply("alice", content="corrected", revision=2))):
            path, _ = self.run_steps(*order, rule(["A"]))
            with World(path) as w:
                found = {json.loads(r["key"])[1]: r["state"] for r in w.project(ME, SCOPE)["records"]}
                self.assertEqual(found, {"peer:alice": "supported", "reader:alice": "disputed", "rules": "supported"})
                self.assertEqual((list(w.evidence(ME, SCOPE)["active"]), w.evidence(ME, SCOPE)["disputed"]), (["A"], []))
                states.add(state(w))
        self.assertEqual(len(states), 1)
        path, _ = self.run_steps(supply("alice"), made_from(), supply("alice", revision=2))
        with World(path) as w:                                          # The same text again: nothing changes.
            self.assertEqual({r["state"] for r in w.project(ME, SCOPE)["records"]}, {"supported"})

    def test_a_record_made_from_two_names_of_one_origin_puts_nothing_in_dispute(self):
        both = [Key(ME, f"peer:{who}", "invented/1", "receipt", 1) for who in ("alice", "mallory")]

        def summary(w):
            return w.admit_evidence(Key(ME, "reader:bob", "invented/1", "summary", 1), "observation", SCOPE, {"text": "read in both"},
                                    {"provider": "reader", "supplier": "bob"}, "supported", upstream=both).outcome
        everything = ["peer:alice/receipt", "peer:mallory/receipt", "reader:bob/summary", "rules/rule"]
        for order in permutations((supply("alice"), supply("mallory"), summary)):
            path, _ = self.run_steps(*order, rule(["A"]))
            with World(path) as w:
                self.assertEqual((shown(w), w.evidence(ME, SCOPE)["disputed"]), (everything, []))
                self.assertEqual({r["state"] for r in w.project(ME, SCOPE)["records"]}, {"supported"})
        path, _ = self.run_steps(supply("alice"), supply("mallory", content="something else"), summary, rule(["A"]))
        with World(path) as w:                                          # Two suppliers who really disagree.
            self.assertEqual(w.evidence(ME, SCOPE)["disputed"], ["A"])

    def test_removing_a_name_still_leaves_what_was_made_from_the_source(self):
        for by in ("alice", None):
            left, _ = self.after(supply("alice"), made_from(), rule(["A"]),
                                 lambda w: w.remove_alias(ME, "peer:alice", "peer:alice/receipt", 1, by=by))
            self.assertEqual(left, ["reader:alice/relation", "rules/rule"])

    def test_the_local_owner_withdraws_anything(self):
        for step in (take_back("alice"), revoke()):
            left, _ = self.after(supply("alice"), supply("mallory"), rule(["A"]), step)
            self.assertEqual(left, [])

    def test_anybody_else_is_refused_and_the_attempt_is_noted(self):
        for step in (take_back("alice", by="mallory"), revoke("mallory"),
                     lambda w: attempt(lambda: w.remove_alias(ME, "peer:alice", "peer:alice/receipt", 1, by="mallory"))):
            path, _ = self.run_steps(supply("alice"), rule(["A"]))
            with World(path) as w:
                before = state(w)
            with World(path) as w:
                self.assertEqual(step(w), "refused")
            with World(path) as w:
                self.assertEqual((state(w), shown(w)), (before, ["peer:alice/receipt", "rules/rule"]))
                notes = [json.loads(k) for k, in w._db.execute(
                    "SELECT key FROM quarantine WHERE reason='withdrawal_refused'")]
                self.assertEqual([n[:2] for n in notes], [["withdrawal", "mallory"]])
                self.assertEqual(w.project(ME)["conflicts"], [])

    def test_the_name_of_the_owner_gives_a_participant_no_rights(self):
        left, results = self.after(supply("alice"), revoke(ME))
        self.assertEqual((left, results[-1]), (["peer:alice/receipt"], "refused"))

    def test_a_replay_under_another_name_is_refused_and_takes_nothing_over(self):
        def replay(w):
            return w.admit_evidence(Key(ME, "peer:alice", "invented/1", "receipt", 1), "observation", SCOPE, {"text": "A"},
                                    {"provider": "peer", "supplier": "mallory"}, "supported", root="A", content="A").outcome
        def refused(w):
            with self.assertRaises(StoreRefused):
                replay(w)
        left, results = self.after(supply("alice"), refused, take_back("alice", by="mallory"))
        self.assertEqual((left, results[-1]), (["peer:alice/receipt"], "refused"))
        with before_t57:                             # What an earlier version let in took nothing over either.
            left, results = self.after(supply("alice"), replay, take_back("alice", by="mallory"))
        self.assertEqual((left, results[1:]), (["peer:alice/receipt"], ["already_seen", "refused"]))

    # A copy by somebody else -------------------------------------------------------------
    def test_the_result_names_who_still_stands_behind_the_origin(self):
        for step in (take_back("alice", by="alice"), revoke("alice")):
            left, results = self.after(supply("alice"), supply("mallory"), supply("bob"), rule(["A"]), step,
                                       revoke("bob"), revoke("mallory"))
            self.assertEqual([r.still_supplied_by for r in results[-3:]], [("bob", "mallory"), ("mallory",), ()])
            self.assertEqual(left, [])
        left, results = self.after(supply("alice"), supply(None), rule(["A"]), revoke("alice"))
        self.assertEqual((left, results[-1].still_supplied_by), (["peer:None/receipt", "rules/rule"], (None,)))

    def test_two_suppliers_of_one_origin_are_one_origin(self):
        path, _ = self.run_steps(supply("alice"), supply("mallory"))
        with World(path) as w:
            with self.assertRaises(WorldError):
                rule(["A", "A"], quorum=2)(w)
            keys = [r["key"] for r in w.project(ME, SCOPE)["records"]]
            w.admit_evidence(Key(ME, "rules", "invented/1", "both", 1), "lesson", SCOPE, {"rule": "both"},
                             {"provider": "local"}, "supported", upstream=keys, quorum=2)
            self.assertNotIn("rules/both", shown(w))

    def test_a_copy_by_another_participant_does_not_confirm_a_rule(self):
        taught, niece = "novoxpert.taught-rule/1", ["brother", "daughter", "niece"]
        path, _ = self.run_steps(supply("alice"), supply("mallory"), supply("bob", root="B"))
        with World(path) as w:
            for by, root, sure in (("Omid", "A", False), ("Sara", "A", False), ("Reza", "B", True)):
                teachings.add(w, ME, SCOPE, {"schema": taught, "rule": niece, "taught_by": by, "story": "story " + root,
                                             "reference": None, "note": None}, {root})
                teachings.settle(w, ME, SCOPE, taught, niece)
                self.assertEqual(tuple(niece) in confirmed_rules(w, ME, SCOPE), sure)
            w.revoke_root(ME, SCOPE, "B", by="bob")
            self.assertEqual(confirmed_rules(w, ME, SCOPE), set())            # and the origin of B is gone again
            self.assertEqual({t["by"] for t in teachings.teachings(w, ME, SCOPE, taught)}, {"Omid", "Sara"})
            self.assertIn(("brother", "daughter"), stored_rules(w, ME, SCOPE))

    # The order of arrival -------------------------------------------------------------------
    def test_all_24_orders_give_the_same_state(self):
        for withdrawals in ((revoke("mallory"), revoke("alice")),
                            (take_back("mallory", by="mallory"), take_back("alice", by="alice")),
                            (take_back("mallory", by="mallory"), revoke("alice"))):
            states = set()
            for order in permutations((supply("alice"), supply("mallory"), *withdrawals)):
                path, _ = self.run_steps(*order, rule(["A"]))
                with World(path) as w:
                    self.assertEqual(shown(w), [])
                    states.add(state(w))
            self.assertEqual(len(states), 1)

    def test_every_order_with_a_rule_and_without_the_withdrawal_of_the_supplier(self):
        """Mallory takes back only its own copy. Alice's source and the rule stay, in every order."""
        for withdrawal in (revoke("mallory"), take_back("mallory", by="mallory")):
            states = set()
            for order in permutations((supply("alice"), supply("mallory"), withdrawal, rule(["A"]))):
                path, _ = self.run_steps(*order)
                with World(path) as w:
                    self.assertEqual(shown(w), ["peer:alice/receipt", "rules/rule"])
                    states.add(state(w))
            self.assertEqual(len(states), 1)

    def test_a_name_withdrawn_early_takes_later_copies_by_the_same_participant_too(self):
        states = set()
        for order in permutations((supply("mallory"), supply("mallory", "second"), take_back("mallory", by="mallory"))):
            path, _ = self.run_steps(*order)
            with World(path) as w:
                self.assertEqual(shown(w), [])
                states.add(state(w))
        self.assertEqual(len(states), 1)

    def test_a_withdrawal_before_the_source_waits_for_its_own_supplier(self):
        for step in (take_back("alice", by="alice"), revoke("alice")):
            left, results = self.after(step, supply("alice"), rule(["A"]))
            self.assertEqual((left, results[0].status, results[1]), ([], "waiting", "withdrawn"))
        left, results = self.after(revoke("mallory"), take_back("alice", by="mallory"), supply("alice"), rule(["A"]))
        self.assertEqual((left, results[2]), (["peer:alice/receipt", "rules/rule"], "imported"))

    def test_a_refused_withdrawal_is_remembered_for_the_caller(self):
        left, results = self.after(supply("alice"), revoke("mallory"), supply("mallory"), rule(["A"]))
        self.assertEqual((left, results[1:3]), (["peer:alice/receipt", "rules/rule"], ["refused", "withdrawn"]))

    def test_an_origin_that_everybody_took_back_can_be_supplied_by_somebody_new(self):
        path, _ = self.run_steps(supply("alice"), rule(["A"]), revoke("alice"))
        with World(path) as w:
            self.assertEqual(w.evidence(ME, SCOPE)["revoked"], ["A"])
            self.assertEqual(supply("bob")(w), "imported")
            self.assertEqual((shown(w), w.evidence(ME, SCOPE)["revoked"]), (["peer:bob/receipt", "rules/rule"], []))
            w.revoke_root(ME, SCOPE, "A")                                      # the owner closes it for good
            self.assertEqual(supply("carol")(w), "revoked")
            self.assertEqual(shown(w), [])

    def test_a_dispute_ends_when_one_side_takes_its_word_back(self):
        path, _ = self.run_steps(supply("alice"), supply("mallory", content="other"), rule(["A"]))
        with World(path) as w:
            self.assertEqual(w.evidence(ME, SCOPE)["disputed"], ["A"])
            w.revoke_root(ME, SCOPE, "A", by="mallory")
            self.assertEqual((w.evidence(ME, SCOPE)["disputed"], shown(w)), ([], ["peer:alice/receipt", "rules/rule"]))

    def test_revisions_and_aliases(self):
        left, results = self.after(supply("alice"), take_back("alice", by="alice"), supply("alice", root="B", revision=2))
        self.assertEqual((left, results[-1]), (["peer:alice/receipt"], "imported"))    # a corrected source counts
        path, _ = self.run_steps(supply("alice"), supply("alice", "second"), rule(["A"]))
        with World(path) as w:
            w.remove_alias(ME, "peer:alice", "peer:alice/second", 1, by="alice")
            self.assertEqual(shown(w), ["peer:alice/receipt", "rules/rule"])

    def test_an_older_revision_does_not_return_but_the_source_of_another_supplier_does(self):
        states = set()
        for order in permutations((supply("alice"), supply("alice", root="B", revision=2), revoke("alice", root="B"))):
            path, _ = self.run_steps(*order)
            with World(path) as w:
                self.assertEqual((shown(w), w.evidence(ME, SCOPE)["revoked"]), ([], ["B"]))   # A was replaced
                states.add(state(w))
        self.assertEqual(len(states), 1)

        def over(w):                                 # Mallory writes a newer revision under Alice's name
            return w.admit_evidence(Key(ME, "peer:alice", "invented/1", "receipt", 2), "observation", SCOPE, {"text": "M"},
                                    {"provider": "peer", "supplier": "mallory"}, "supported", root="M", content="M").outcome
        with World(":memory:") as w, self.assertRaises(StoreRefused):
            over(w)
        states = set()
        for order in permutations((supply("alice"), over, rule(["A"]), revoke("mallory", root="M"))):
            with before_t57:                         # In a journal that already holds such a revision
                path, _ = self.run_steps(*order)
            with World(path) as w:
                self.assertEqual(shown(w), ["peer:alice/receipt", "rules/rule"])
                states.add(state(w))
        self.assertEqual(len(states), 1)

    # Files and failures -----------------------------------------------------------------------
    def test_old_journals_stay_with_the_owner_and_keep_their_format(self):
        path, _ = self.run_steps(supply(None), rule(["A"]))
        with World(path) as w:
            self.assertEqual(w._db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0], ROOTED_SCHEMA)
            for step in (take_back(None, by="alice"), revoke("alice")):
                self.assertEqual(step(w), "refused")
            self.assertEqual(shown(w), ["peer:None/receipt", "rules/rule"])
            w.withdraw(ME, "peer:None", "peer:None/receipt", 1)
            self.assertEqual(shown(w), [])

    def test_a_file_changes_its_format_only_when_a_participant_withdraws(self):
        def plain(w):
            return w.admit(Key(ME, "notes", "invented/1", "n", 1), "observation", SCOPE, {"n": 1}, {"provider": "p"}).outcome
        for steps, schema in (((plain,), SCHEMA), ((supply("alice"), revoke()), ROOTED_SCHEMA),
                              ((supply("alice"), revoke("alice")), SUPPLIED_SCHEMA), ((plain, revoke("bob")), SUPPLIED_SCHEMA)):
            path, _ = self.run_steps(*steps)
            with World(path) as w:
                self.assertEqual(w._db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0], schema)
        db = sqlite3.connect(path)
        db.execute("UPDATE meta SET value='novoxpert.world.v99' WHERE key='schema'")
        db.commit()
        db.close()
        with self.assertRaises(UnsupportedWorld):
            World(path)

    def test_a_failed_write_leaves_nothing_and_a_repeat_changes_nothing(self):
        path, _ = self.run_steps(supply("alice"), rule(["A"]))
        with World(path) as w:
            before = state(w), w.counts()

            def fail():
                raise KeyboardInterrupt
            w._before_commit = fail
            for step in (revoke("alice"), revoke("mallory")):
                with self.assertRaises(KeyboardInterrupt):
                    step(w)
            w._before_commit = None
            self.assertEqual((state(w), w.counts()), before)
            revoke("alice")(w)
            once = state(w)
            self.assertEqual(revoke("alice")(w).status, "withdrawn")
            self.assertEqual(state(w), once)

    def test_names_are_checked(self):
        path, _ = self.run_steps(supply("alice"))
        with World(path) as w:
            for bad in ("", " ", 7):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    w.revoke_root(ME, SCOPE, "A", by=bad)
                with self.subTest(supplier=bad), self.assertRaises(ValueError):
                    w.admit(Key(ME, "p", "invented/1", "x", 1), "observation", SCOPE, {}, {"provider": "p", "supplier": bad})


if __name__ == "__main__":
    unittest.main()
