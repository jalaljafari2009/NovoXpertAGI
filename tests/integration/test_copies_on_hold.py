# SPDX-License-Identifier: MIT
"""A withdrawn source does not come back under another name (T47).

Alice, Mallory and Bob are invented participants, and None is the local owner. ``run_steps``
opens the journal again for every step, so each step follows a restart. In the second class
``direct`` does the same for every command, and ``cli`` starts a new process. Stories,
people and rules are invented. Nothing here runs or measures ERGT.
"""
from itertools import permutations
import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from adapters.readers import challenges, teachings
from adapters.readers.origins import admit_story
from adapters.readers.world_bridge import relations
from applications.cli import v3
from core.orchestration.composition import confirmed_rules, stored_rules
from core.orchestration.world import (HELD_SCHEMA, ROOTED_SCHEMA, SCHEMA, SUPPLIED_SCHEMA, Key, WithdrawalRefused,
                                      World, WorldError)
sys.path.insert(0, str(Path(__file__).parent))
import test_provisional_rules as base  # noqa: E402

ME, SCOPE, TALE = "local-owner", "family", "Ava met Ben."
ASKED, ONE, NIECE, PAIR = base.ASKED, base.ONE, base.NIECE, base.PAIR


def supply(who, root, text=TALE, name="story", revision=1):
    """A source from one participant, or from the local owner."""
    provenance = {"provider": "peer", **({"supplier": who} if who else {})}
    return lambda w: w.admit_evidence(Key(ME, f"peer:{who}", "invented/1", name, revision), "observation", SCOPE,
                                      {"text": text, "called": f"{who}/{name}"}, provenance, "supported", root=root,
                                      content=text).outcome


def rule(*clauses, name="rule", quorum=1):
    return lambda w: w.admit_evidence(Key(ME, "rules", "invented/1", name, 1), "lesson", SCOPE, {"rule": name},
                                      {"provider": "local"}, "supported", clauses=clauses, quorum=quorum).outcome


def revoke(root, by=None):
    def step(w):
        try:
            return w.revoke_root(ME, SCOPE, root, by=by)
        except WithdrawalRefused:
            return "refused"
    return step


def by_name(who, name="story", revision=1, by=None):
    return lambda w: w.withdraw(ME, f"peer:{who}", f"peer:{who}/{name}", revision, by=by)


def release(root, by="Mina", reason="They both own this book"):
    return lambda w: w.release_root(ME, SCOPE, root, reason, released_by=by)


def then(step, look):
    """``look`` after the local owner withdrew something by its name. That takes back what is there, so it is no message like the others."""
    def later(w):
        step(w)
        return look(w)
    return later


def states(w):
    """{record: state} of everything that is shown."""
    return {"/".join(json.loads(r["key"])[1:4:2]): r["state"] for r in w.project(ME, SCOPE)["records"]}


def held(w):
    return w.evidence(ME, SCOPE)["held"]


def state(w):
    """What must not depend on the order of arrival."""
    return w.state_digest(ME), json.dumps(w.evidence(ME, SCOPE), sort_keys=True)


class CopiesInTheJournal(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder, self.files = Path(tmp.name), 0

    def run_steps(self, *steps, look=state):
        """Every step in a journal opened again, and then ``look`` after one more restart."""
        self.files += 1
        path = self.folder / f"{self.files}.sqlite3"
        for step in steps:
            with World(path) as w:
                step(w)
        with World(path) as w:
            return look(w)

    def every_order(self, *steps, look):
        """The one result of ``look`` in all orders of the steps. The whole state must be the same too."""
        seen = [self.run_steps(*order, look=lambda w: (state(w), look(w))) for order in permutations(steps)]
        self.assertEqual({s for s, _ in seen}, {seen[0][0]})
        self.assertTrue(all(found == seen[0][1] for _, found in seen))
        return seen[0][1]

    # The case of the task ----------------------------------------------------------------
    def test_a_copy_with_a_new_root_revives_nothing_in_every_order(self):
        shown, why = self.every_order(
            supply("alice", "A"), revoke("A", by="alice"), supply("mallory", "B"), rule(["B"]),
            look=lambda w: (states(w), held(w)))
        self.assertEqual(shown, {"peer:mallory/story": "on_hold", "rules/rule": "on_hold"})
        self.assertEqual(why, {"B": {"A": ["alice"]}})

    def test_the_same_holds_when_the_owner_withdraws(self):
        for back in (revoke("A"), by_name("alice")):
            seen = {json.dumps(self.run_steps(*order, look=lambda w: (states(w), held(w)))) for order in permutations(
                [supply("mallory", "B"), rule(["B"]), back]) for order in [(supply("alice", "A"), *order)]}
            self.assertEqual(seen, {json.dumps(({"peer:mallory/story": "on_hold", "rules/rule": "on_hold"},
                                                {"B": {"A": [None]}}))})
        self.every_order(supply("alice", "A"), revoke("A"), supply("mallory", "B"), rule(["B"]), look=held)

    def test_the_outcome_says_that_a_copy_is_on_hold(self):
        with World(":memory:") as w:
            supply("alice", "A")(w)
            revoke("A", by="alice")(w)
            self.assertEqual(supply("mallory", "B")(w), "on_hold")
            self.assertEqual(supply("mallory", "B")(w), "already_seen")
            self.assertEqual(supply("bob", "C", "Another text.")(w), "imported")
            self.assertEqual(sorted(w.evidence(ME, SCOPE)["active"]), ["C"])

    def test_a_true_second_origin_still_confirms(self):
        sources = [supply("alice", "A"), supply("bob", "C", "Cleo wrote to Dan."), revoke("A", by="alice")]
        for third, expected in ((supply("mallory", "B"), "on_hold"), (supply("mallory", "B", "Eve saw Finn."), "supported")):
            shown = self.every_order(*sources, third, look=states)
            self.assertEqual(shown["peer:mallory/story"], expected)
            shown = self.run_steps(*sources, third, rule(["B", "C"], quorum=2), look=states)
            self.assertEqual(shown["rules/rule"], expected)

    def test_another_live_support_set_keeps_the_rule(self):
        shown = self.run_steps(supply("alice", "A"), supply("mallory", "B"), supply("bob", "C", "Other."),
                               rule(["B"], ["C"]), revoke("A", by="alice"), look=states)
        self.assertEqual((shown["rules/rule"], shown["peer:mallory/story"]), ("supported", "on_hold"))

    def test_a_rule_with_another_support_set_does_not_wait_for_a_withdrawn_origin(self):
        """The rule also stands on C. It used to stay in quarantine when it came after the withdrawal of A."""
        steps = [supply("alice", "A"), supply("bob", "C", "Other."), rule(["A"], ["C"])]
        self.assertEqual(self.every_order(*steps, revoke("A", by="alice"), look=states),
                         {"peer:bob/story": "supported", "rules/rule": "supported"})
        self.assertEqual(self.every_order(*steps, supply("alice", "A2", "A better text.", revision=2), look=states),
                         {"peer:alice/story": "supported", "peer:bob/story": "supported", "rules/rule": "supported"})

    # Who withdrew ----------------------------------------------------------------------------
    def test_who_withdraws_decides_what_is_held(self):
        table = {(None, "mallory"): True, (None, None): True, (None, "alice"): True,
                 ("alice", "mallory"): True, ("alice", None): False, ("alice", "alice"): True}
        for (by, copier), expected in table.items():
            with self.subTest(withdrawn_by=by, copy_of=copier):
                found = self.every_order(supply("alice", "A"), revoke("A", by=by),
                                         supply(copier, "B", name="copy"), rule(["B"]), look=held)
                self.assertEqual(found, {"B": {"A": [by]}} if expected else {})

    def test_a_participant_cannot_silence_the_owner(self):
        """Copy a story of the owner, withdraw the copy: the owner keeps every answer."""
        shown = self.every_order(supply(None, "A"), rule(["A"]), supply("mallory", "B"), revoke("B", by="mallory"),
                                 look=states)
        self.assertEqual(shown, {"peer:None/story": "supported", "rules/rule": "supported"})

    def test_an_origin_that_the_owner_supplied_too_is_not_held(self):
        shown = self.every_order(supply(None, "A"), supply("bob", "A"), supply("mallory", "B"),
                                 revoke("B", by="mallory"), look=states)
        self.assertEqual(shown, {"peer:None/story": "supported", "peer:bob/story": "supported"})

    def test_a_withdrawn_root_is_no_way_to_silence_the_owner(self):
        """The owner withdrew a source of Mallory, who then sends the text of the owner under that root."""
        for name, revision in (("other", 1), ("story", 2)):
            shown = self.every_order(supply("mallory", "B", "Nonsense."), revoke("B"), supply(None, "A"),
                                     supply("mallory", "B", TALE, name, revision), look=states)
            self.assertEqual(shown, {"peer:None/story": "supported"})
        # What the owner supplied under the withdrawn root counts in any case.
        shown = self.every_order(supply(None, "B"), revoke("B"), supply(None, "A", name="again"),
                                 supply("mallory", "B", "Nonsense."), look=states)
        self.assertEqual(shown, {"peer:None/again": "on_hold"})

    def test_the_price_between_two_participants(self):
        """Mallory copies eight stories of Alice and withdraws the copies. Nothing wrong follows, but answers stop."""
        steps = []
        for i in range(8):
            text = f"Story number {i}."
            steps += [supply("alice", f"A{i}", text, f"s{i}"), rule([f"A{i}"], name=f"alice{i}"),
                      supply(None, f"O{i}", "Mine: " + text, f"s{i}"), rule([f"O{i}"], name=f"mine{i}"),
                      supply("mallory", f"M{i}", text, f"s{i}"), supply("mallory", f"N{i}", "Mine: " + text, f"n{i}"),
                      revoke(f"M{i}", by="mallory"), revoke(f"N{i}", by="mallory")]

        def lessons(w):
            found = states(w)
            return [sum(v == "supported" for k, v in found.items() if k.startswith("rules/" + who))
                    for who in ("alice", "mine")]
        self.assertEqual(self.run_steps(*steps, look=lessons), [0, 8])       # 8 of 8 lost, and none of the owner's
        self.assertEqual(self.run_steps(*steps, look=held),
                         {f"A{i}": {f"M{i}": ["mallory"]} for i in range(8)})
        self.assertEqual(self.run_steps(*steps, *(release(f"A{i}") for i in range(8)), look=lessons), [8, 8])

    # What is a copy, and what is not ---------------------------------------------------------
    def test_a_copy_under_the_same_root_stays_as_before(self):
        """T44: one origin counts while somebody openly stands behind it."""
        shown = self.every_order(supply("alice", "A"), supply("mallory", "A"), revoke("A", by="alice"), rule(["A"]),
                                 look=lambda w: (states(w), held(w)))
        self.assertEqual(shown, ({"peer:mallory/story": "supported", "rules/rule": "supported"}, {}))

    def test_the_same_supplier_can_say_it_again_under_the_same_name(self):
        for who in ("alice", None):
            found = self.every_order(supply(who, "A"), by_name(who, by=who) if who else revoke("A"),
                                     supply(who, "A2", revision=2), look=lambda w: (states(w), held(w)))
            self.assertEqual(found, ({f"peer:{who}/story": "supported"}, {}))

    def test_a_new_revision_does_not_undo_a_withdrawal_by_the_owner(self):
        shown = self.every_order(supply("mallory", "B"), revoke("B"), supply("mallory", "B2", revision=2), look=states)
        self.assertEqual(shown, {"peer:mallory/story": "on_hold"})

    def test_only_the_same_scope_counts(self):
        def elsewhere(w):
            w.admit_evidence(Key(ME, "peer:bob", "invented/1", "story", 1), "observation", "work", {"text": TALE},
                             {"provider": "peer", "supplier": "bob"}, "supported", root="C", content=TALE)
        with World(":memory:") as w:
            for step in (supply("alice", "A"), elsewhere, revoke("A")):
                step(w)
            self.assertEqual(sorted(w.evidence(ME, "work")["active"]), ["C"])

    def test_without_a_content_the_whole_payload_is_compared(self):
        def plain(root, text, store):
            return lambda w: w.admit_evidence(Key(ME, "peer:" + store, "invented/1", "r", 1), "observation", SCOPE,
                                              {"text": text}, {"provider": "peer", "supplier": store}, "supported", root=root)
        found = self.run_steps(plain("A", TALE, "alice"), plain("B", TALE, "mallory"), plain("C", TALE + " ", "bob"),
                               revoke("A"), look=held)
        self.assertEqual(found, {"B": {"A": [None]}})

    def test_a_derivative_waits_with_its_source(self):
        def note(w):
            source = Key(ME, "peer:mallory", "invented/1", "story", 1)
            w.admit_evidence(Key(ME, "notes", "invented/1", "n", 1), "prediction", SCOPE, {"about": "Ava"},
                             {"provider": "local"}, "supported", upstream=[source])
        steps = [supply("alice", "A"), revoke("A", by="alice"), supply("mallory", "B"), note]
        self.assertEqual(self.every_order(*steps, look=states), {"peer:mallory/story": "on_hold", "notes/n": "on_hold"})
        self.assertEqual(self.run_steps(*steps, release("B"), look=states),
                         {"peer:mallory/story": "supported", "notes/n": "supported"})

    # Release -----------------------------------------------------------------------------------
    def test_the_owner_releases_one_origin_before_or_after_the_withdrawal(self):
        found = self.every_order(supply("alice", "A"), revoke("A", by="alice"), supply("mallory", "B"), release("B"),
                                 look=lambda w: (states(w), held(w), w.evidence(ME, SCOPE)["released"]))
        self.assertEqual(found, ({"peer:mallory/story": "supported"}, {},
                                 {"B": {"released_by": "Mina", "reason": "They both own this book"}}))

    def test_a_release_is_final_against_further_copies_and_covers_no_other_origin(self):
        steps = [supply("alice", "A"), revoke("A"), supply("mallory", "B"), release("B")]
        more = [supply("bob", "C"), revoke("C", by="bob"), supply("eve", "D")]
        found = self.run_steps(*steps, *more, look=lambda w: (states(w), sorted(held(w)["D"])))
        self.assertEqual(found, ({"peer:mallory/story": "supported", "peer:eve/story": "on_hold"}, ["A", "C"]))

    def test_a_withdrawal_wins_over_a_release(self):
        shown = self.every_order(supply("alice", "A"), revoke("A"), supply("mallory", "B"), release("B"), look=states)
        self.assertEqual(shown, {"peer:mallory/story": "supported"})
        shown = self.run_steps(supply("alice", "A"), revoke("A"), supply("mallory", "B"), release("B"), revoke("B"),
                               look=states)
        self.assertEqual(shown, {})

    def test_the_first_release_and_its_reason_stay(self):
        found = self.run_steps(supply("alice", "A"), release("A"), release("A", "Omid", "Other"),
                               look=lambda w: w.evidence(ME, SCOPE)["released"])
        self.assertEqual(found, {"A": {"released_by": "Mina", "reason": "They both own this book"}})
        with World(":memory:") as w:
            for bad in ({"reason": " "}, {"by": ""}):
                self.assertRaises(ValueError, release("A", **bad), w)
            self.assertEqual(w.counts()["records"], 0)
            w.release_root(ME, SCOPE, "A", "No name was given")
            self.assertIsNone(w.evidence(ME, SCOPE)["released"]["A"]["released_by"])

    # Files -------------------------------------------------------------------------------------
    def schema(self, w):
        return w._db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0]

    def test_only_a_hold_or_a_release_changes_the_file_format(self):
        alice, mallory, back = supply("alice", "A"), supply("mallory", "B"), revoke("A", by="alice")
        for steps, expected in (((), SCHEMA), ((alice, mallory), ROOTED_SCHEMA), ((alice, revoke("A")), ROOTED_SCHEMA),
                                ((alice, back), SUPPLIED_SCHEMA), ((alice, back, mallory), HELD_SCHEMA),
                                ((alice, mallory, back), HELD_SCHEMA), ((alice, mallory, revoke("A")), HELD_SCHEMA),
                                ((alice, mallory, by_name("alice")), HELD_SCHEMA), ((release("A"),), HELD_SCHEMA),
                                ((alice, mallory, revoke("A"), revoke("B", by="mallory")), HELD_SCHEMA)):
            self.assertEqual(self.run_steps(*steps, look=self.schema), expected)

    def test_a_file_from_before_is_read_with_the_hold_and_marked_at_the_next_write(self):
        """An older program stored the copy. It counted there."""
        path = self.folder / "old.sqlite3"
        with World(path) as w:
            for step in (supply("alice", "A"), revoke("A"), supply("mallory", "B")):
                step(w)
        db = sqlite3.connect(path)
        with db:
            db.execute("UPDATE meta SET value=? WHERE key='schema'", (ROOTED_SCHEMA,))
            db.execute("DROP TABLE releases")
            db.execute("DROP TABLE IF EXISTS supplier_floors")
            db.execute("DROP TABLE ix_meta")                   # That program knew no index.
        db.close()
        with World(path) as w:
            self.assertEqual((states(w), self.schema(w)), ({"peer:mallory/story": "on_hold"}, ROOTED_SCHEMA))
            supply("bob", "C", "Another text.")(w)
            self.assertEqual((states(w)["peer:mallory/story"], self.schema(w)), ("on_hold", HELD_SCHEMA))

    def test_a_stop_before_the_end_of_a_write_changes_nothing(self):
        def stop():
            raise RuntimeError("stopped")
        with World(":memory:") as w:
            supply("alice", "A")(w)
            supply("mallory", "B")(w)
            before = state(w), self.schema(w)
            for step in (revoke("A", by="alice"), revoke("A"), release("B")):
                w._before_commit = stop
                self.assertRaises(RuntimeError, step, w)
                w._before_commit = None
                self.assertEqual((state(w), self.schema(w)), before)


class CopiesInTheCommands(unittest.TestCase):
    setUp, cli, ask, direct, add, story, asked, teach, answer = (getattr(base.ProvisionalRules, name) for name in (
        "setUp", "cli", "ask", "direct", "add", "story", "asked", "teach", "answer"))
    TEXT = "The story in question."

    def receive(self, name="sent", text=TEXT, root="mallory:1", who="mallory", edges=ASKED):
        """What a program would do with a story from a participant: the text, and what somebody confirmed in it."""
        with World(self.world) as w:
            source, outcome = admit_story(w, v3.OWNER, v3.GRAPH_SCOPE, name, text, root=root, supplier=who)
            for i, (head, relation, tail) in enumerate(edges):
                w.admit_evidence(Key(v3.OWNER, "peer:" + who, "invented/1", f"{name}-{i}", 1), "observation",
                                 v3.GRAPH_SCOPE, {"head": head, "relation": relation, "tail": tail, "source": name},
                                 {"provider": "peer", "supplier": who}, "supported", upstream=[source])
        return outcome

    def prepare(self):
        self.asked()
        self.add("s1")
        self.teach("Omid", story="s1")

    def short(self, out):
        return out["status"], out["relation"]

    def test_a_copy_is_on_hold_although_relations_were_read_in_the_story_taken_back(self):
        self.prepare()
        self.direct("withdraw", story="asked", by="Mina")
        for name, who in (("first", "alice"), ("second", "mallory")):
            self.receive(name, "Another text.", who + ":1", who)
        self.assertEqual(self.short(self.answer()), ("answered", "niece"))
        with World(self.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "alice:1", by="alice")
        out = self.answer()
        self.assertEqual((self.short(out), [c["origin"] for c in out["on_hold"]]), (("missing", None), ["mallory:1"]))
        self.direct("release", origin="mallory:1", by="Mina", note="I own the book")
        out = self.answer()
        self.assertEqual((self.short(out), {f["source"] for f in out["facts"]}), (("answered", "niece"), {"second"}))

    def test_ask_and_withdraw_name_a_story_on_hold_and_release_brings_it_back(self):
        self.prepare()
        self.assertEqual(self.receive(text="The  story in\nquestion. "), "imported")
        self.assertEqual(self.short(self.ask("Kim", "Mona")), ("answered", "niece"))
        view = {"kind": "story", "names": ["sent"], "origin": "mallory:1", "supplied_by": ["mallory"]}
        out = self.cli("withdraw", "--story", "asked", "--by", "Mina")
        self.assertEqual([{k: c[k] for k in view} for c in out["on_hold"]], [view])
        (same,) = out["on_hold"][0]["same_content_as"]
        self.assertEqual((same["names"], same["withdrawn_by"]), (["asked"], ["Mina"]))
        asked = self.ask("Kim", "Mona")
        self.assertEqual((self.short(asked), asked["on_hold"]), (("missing", None), out["on_hold"]))
        self.assertNotIn("held", asked)                          # that word is for a rule under doubt
        self.assertNotIn("on_hold", self.ask("Gina", "Iris"))    # another story, so it is not concerned
        self.assertEqual(self.cli("release", "--story", "sent", "--by", "Mina", "--note", "Both own the book")["status"],
                         "released")
        asked = self.ask("Kim", "Mona")
        self.assertEqual((self.short(asked), "on_hold" in asked), (("answered", "niece"), False))
        with World(self.world) as w:
            self.assertEqual(w.evidence(v3.OWNER, v3.GRAPH_SCOPE)["released"],
                             {"mallory:1": {"released_by": "Mina", "reason": "Both own the book"}})
        self.assertEqual(self.direct("withdraw", story="sent", by="Mina")["ok"], True)
        self.assertEqual(self.short(self.answer()), ("missing", None))

    def test_a_copy_that_arrives_later_is_on_hold_too(self):
        self.prepare()
        out = self.direct("withdraw", story="asked", by="Mina")
        self.assertNotIn("on_hold", out)
        self.assertEqual(self.receive(), "on_hold")
        out = self.answer()
        self.assertEqual((self.short(out), [c["names"] for c in out["on_hold"]]), (("missing", None), [["sent"]]))
        self.assertEqual(self.receive("other", "Another text.", "mallory:2"), "imported")
        out = self.answer()
        self.assertEqual(self.short(out), ("answered", "niece"))
        out = self.direct("ask", question=["Kim", "Mona"], source="other")
        self.assertNotIn("on_hold", out)                         # only the other story was asked

    # ``ask`` says when a checked source could be released --------------------------------
    def advice(self, **more):
        out = self.direct("ask", question=["Kim", "Mona"], **more)
        return out["status"], out.get("release_after_check"), out

    def test_ask_says_that_a_source_could_be_released_after_a_check(self):
        self.prepare()
        self.receive()
        self.assertNotIn("release_after_check", self.answer())
        self.direct("withdraw", story="asked", by="Mina")
        out = self.ask("Kim", "Mona")
        self.assertEqual((self.short(out), out["release_after_check"]), (("missing", None), ["mallory:1"]))
        self.assertIn("mallory:1", out["hint"])
        self.assertLess(out["hint"].index("Check"), out["hint"].index("release --origin"))
        self.assertEqual(self.advice(source="sent")[:2], ("missing", ["mallory:1"]))
        self.assertEqual(self.direct("release", origin="mallory:1", by="Mina", note="I own the book")["status"], "released")
        out = self.answer()
        self.assertEqual((self.short(out), "release_after_check" in out, "hint" in out), (("answered", "niece"), False, False))

    def test_ask_releases_nothing_by_itself(self):
        self.prepare()
        self.receive()
        self.direct("withdraw", story="asked", by="Mina")
        before = Path(self.world).read_bytes()
        first = self.ask("Kim", "Mona")
        self.assertEqual(first["release_after_check"], ["mallory:1"])
        self.assertEqual(self.ask("Kim", "Mona"), first)
        self.assertEqual(Path(self.world).read_bytes(), before)
        with World(self.world) as w:
            found = w.evidence(v3.OWNER, v3.GRAPH_SCOPE)
        self.assertEqual((found["released"], list(found["held"])), ({}, ["mallory:1"]))

    def test_the_withdrawn_source_itself_is_never_suggested(self):
        """Neither side of a withdrawal names it: not alone, not beside its copy, not after the copy fell too."""
        self.prepare()
        out = self.direct("withdraw", story="asked", by="Mina")
        self.assertEqual(self.advice()[:2], ("missing", None))               # Nothing is on hold.
        self.receive()
        status, suggested, out = self.advice()
        (same,) = out["on_hold"][0]["same_content_as"]
        self.assertEqual((suggested, same["names"]), (["mallory:1"], ["asked"]))
        self.assertNotIn(same["origin"], out["hint"])
        self.assertEqual(self.direct("release", origin=same["origin"], by="Mina", note="Because")["reason"], "source_withdrawn")
        self.direct("withdraw", story="sent", by="Mina")
        status, suggested, out = self.advice()
        self.assertEqual((status, suggested, "hint" in out), ("missing", None, False))

    def test_a_participant_who_took_it_back_is_not_suggested_either(self):
        self.prepare()
        self.direct("withdraw", story="asked", by="Mina")
        self.receive("first", "Another text.", "alice:1", "alice", ())
        self.receive("second", "Another text.", "mallory:1", "mallory")
        self.assertEqual(self.short(self.answer()), ("answered", "niece"))
        with World(self.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "alice:1", by="alice")
        self.assertEqual(self.advice()[:2], ("missing", ["mallory:1"]))

    def test_nothing_is_suggested_when_the_hold_is_not_the_only_reason(self):
        self.asked()
        self.receive()
        self.direct("withdraw", story="asked", by="Mina")
        status, suggested, out = self.advice()                               # The rule is missing as well.
        self.assertEqual((status, suggested, [c["names"] for c in out["on_hold"]]), ("missing", None, [["sent"]]))
        self.add("s1")
        self.teach("Omid", story="s1")
        self.assertEqual(self.advice()[:2], ("missing", ["mallory:1"]))
        self.add("s2")
        self.direct("challenge", rule=NIECE, story="s2", by="Reza")
        self.assertEqual(self.advice()[:2], ("missing", None))               # The rule is under doubt.

    def test_an_answer_or_a_conflict_brings_no_suggestion(self):
        self.prepare()
        self.receive("sent", "Alice's story.", "alice:1", "alice", ONE)
        self.teach("Sara", rule=base.COUSIN, story="sent")
        self.receive("copy", "Alice's story.", "mallory:1", "mallory", ())
        with World(self.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "mallory:1", by="mallory")
        status, suggested, out = self.advice()
        self.assertEqual((status, suggested, len(out["on_hold"])), ("answered", None, 1))
        self.direct("withdraw", story="s1", by="Mina")                       # Now only the rule on hold is left.
        self.assertEqual(self.advice()[:2], ("missing", ["alice:1"]))

    def test_sources_that_contradict_each_other_are_not_suggested(self):
        self.asked()
        for i, rule in enumerate((NIECE, base.COUSIN)):
            self.receive(f"sent-{i}", f"Text {i}.", f"alice:{i}", "alice", ONE)
            self.teach("Omid", rule=rule, story=f"sent-{i}")
            self.receive(f"copy-{i}", f"Text {i}.", f"mallory:{i}", "mallory", ())
            with World(self.world) as w:
                w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, f"mallory:{i}", by="mallory")
        status, suggested, out = self.advice()
        self.assertEqual((status, suggested, len(out["on_hold"])), ("missing", None, 2))

    def test_one_of_two_copies_is_enough_and_two_halves_are_both_needed(self):
        self.prepare()
        for i in (1, 2):
            self.receive(f"sent-{i}", root=f"mallory:{i}")
        self.direct("withdraw", story="asked", by="Mina")
        status, suggested, out = self.advice()
        self.assertEqual((status, suggested, len(out["on_hold"])), ("missing", ["mallory:1"], 2))
        self.assertNotIn("needed", out["hint"])
        self.direct("release", origin="mallory:2", by="Mina", note="I own the book")
        self.assertEqual(self.advice()[:2], ("answered", None))

        self.direct("withdraw", story="sent-2", by="Mina")
        self.direct("withdraw", story="sent-1", by="Mina")
        for i, edge in enumerate(ASKED):
            self.receive(f"half-{i}", f"Half {i}.", f"alice:{i}", "alice", [edge])
            self.receive(f"copy-{i}", f"Half {i}.", f"mallory:1{i}", "mallory", ())
            with World(self.world) as w:
                w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, f"mallory:1{i}", by="mallory")
        status, suggested, out = self.advice()
        self.assertEqual((status, suggested), ("missing", ["alice:0", "alice:1"]))
        self.assertIn("All of them are needed", out["hint"])

    def test_the_work_for_a_suggestion_is_limited(self):
        """A participant can send many copies. ``ask`` tries only the first few of them, and says so."""
        self.prepare()
        for i in range(12):
            self.receive(f"sent-{i:02}", root=f"mallory:{i:02}")
        self.direct("withdraw", story="asked", by="Mina")
        with mock.patch.object(World, "copy", autospec=True, side_effect=World.copy) as copies:
            status, suggested, out = self.advice()
        self.assertEqual((status, suggested, len(out["on_hold"])), ("missing", ["mallory:00"], 12))
        self.assertIn("12 sources on hold could help, and only 8 of them were tried", out["hint"])
        self.assertLessEqual(copies.call_count, 17)

    def test_only_ask_makes_a_suggestion(self):
        self.prepare()
        self.receive()
        self.direct("withdraw", story="asked", by="Mina")
        for op, more in (("draft", {}), ("pursue", {"budget": 0})):
            self.assertNotIn("release_after_check", self.direct(op, question=["Kim", "Mona"], **more))

    def test_nothing_can_be_confirmed_or_taught_on_a_story_on_hold(self):
        self.prepare()
        self.receive()
        self.direct("withdraw", story="asked", by="Mina")
        for op, more in (("confirm", {"relation": list(ASKED[0]), "source": "sent"}),
                         ("teach", {"rule": NIECE, "story": "sent"}), ("challenge", {"rule": NIECE, "story": "sent"})):
            out = self.direct(op, by="Sara", **more)
            self.assertEqual((op, out["status"], out["reason"]), (op, "refused", "source_on_hold"))
        self.direct("release", story="sent", by="Mina", note="Both own the book")
        self.assertEqual(self.teach("Sara", story="sent")["state"], "confirmed")

    def test_a_rule_on_hold_is_named_when_it_is_missing(self):
        self.asked()
        self.add("s1")
        self.receive("sent", "Text of s1", edges=ONE)
        self.teach("Omid", story="sent")
        self.assertEqual(self.short(self.answer()), ("answered", "niece"))
        out = self.direct("withdraw", story="s1", by="Mina")
        self.assertEqual([c["names"] for c in out["on_hold"]], [["sent"]])
        out = self.answer()
        self.assertEqual((self.short(out), out["missing"], [c["names"] for c in out["on_hold"]]),
                         (("missing", None), [PAIR], [["sent"]]))
        self.direct("release", story="sent", by="Mina", note="Both own the book")
        self.assertEqual(self.short(self.answer()), ("answered", "niece"))

    def test_a_release_does_not_bring_back_a_withdrawn_rule(self):
        self.asked()
        self.add("s1")
        self.receive("sent", "Text of s1", edges=ONE)
        self.teach("Omid", story="sent")
        self.direct("withdraw", story="s1", by="Mina")
        self.assertTrue(self.direct("withdraw", rule=PAIR, by="Mina")["ok"])
        self.direct("release", story="sent", by="Mina", note="Both own the book")
        self.assertEqual(self.short(self.answer()), ("missing", None))

    def test_a_story_read_after_the_withdrawal_of_a_received_copy_is_on_hold(self):
        """The owner withdrew the text itself, so a later reading of it waits too."""
        self.add("s1")
        self.receive("sent", "Text of s2", edges=ONE)
        self.direct("withdraw", story="sent", by="Mina")
        self.add("s2")
        out = self.direct("confirm", relation=list(ONE[0]), source="s2", by="Sara")
        self.assertEqual(out["reason"], "source_on_hold")
        self.assertEqual(self.teach("Sara", story="s2", ok=False)["reason"], "source_on_hold")
        self.direct("release", story="s2", by="Mina", note="This is my own copy")
        self.assertEqual(self.teach("Sara", story="s2")["status"], "taught")

    def test_what_release_refuses(self):
        self.prepare()
        self.receive()
        for where, reason in (({"story": "nobody"}, "not_found"), ({"story": "sent"}, "not_on_hold"),
                              ({"story": "asked"}, "not_on_hold"), ({"origin": "nobody:1"}, "not_found")):
            out = self.direct("release", by="Mina", note="Because", **where)
            self.assertEqual((out["ok"], out["reason"]), (False, reason))
        self.direct("withdraw", story="asked", by="Mina")
        self.assertEqual(self.direct("release", story="asked", by="Mina", note="Because")["reason"], "source_withdrawn")
        self.assertEqual(self.direct("release", origin="mallory:1", by="Mina", note="Because")["status"], "released")
        self.assertEqual(self.direct("release", origin="mallory:1", by="Omid", note="Again")["status"], "already_released")
        for bad in ({"story": "sent"}, {"note": "Because"}, {"story": "sent", "origin": "mallory:1", "note": "Because"}):
            self.assertRaises(ValueError, self.direct, "release", by="Mina", **bad)
        self.cli("release", "--story", "sent", "--by", "Mina", code=2)       # the reason is required

    def test_a_person_can_teach_and_challenge_again(self):
        self.prepare()
        self.add("s2")
        self.direct("challenge", rule=NIECE, story="s2", by="Reza")
        self.direct("withdraw", challenge=NIECE, by="Reza")
        self.direct("challenge", rule=NIECE, story="s2", by="Reza", note="Once more")
        self.assertEqual(self.answer()["status"], "held")
        self.direct("withdraw", challenge=NIECE, by="Reza")
        self.direct("withdraw", rule=PAIR, by="Mina")
        self.assertEqual(self.answer()["status"], "missing")
        self.assertEqual(self.teach("Omid", story="s1")["status"], "taught")
        out = self.answer()
        self.assertEqual((self.short(out), "on_hold" in out), (("answered", "niece"), False))

    def relay(self, store, number=0):
        """Store the live teaching or challenge once more under another name and a new root, as a sender could."""
        with World(self.world) as w:
            scope = v3.GRAPH_SCOPE
            (r,) = [r for r in w.project(v3.OWNER, scope)["records"] if r["origin"] == store]
            payload = dict(r["payload"], note="A changed note", story="another name")
            return lambda: self.put(Key(v3.OWNER, "relay:mallory", "invented/1", f"copy-{number}", 1), payload)

    def put(self, key, payload):
        content = (teachings if "rule" in payload else challenges).content_of(payload)
        with World(self.world) as w:
            return w.admit_evidence(key, "observation", v3.GRAPH_SCOPE, payload, {"provider": "peer", "supplier": "mallory"},
                                    "supported", root="mallory:" + key.record, content=content).outcome

    def test_a_relayed_teaching_or_challenge_does_not_return(self):
        self.prepare()
        self.add("s2")
        self.direct("challenge", rule=NIECE, story="s2", by="Reza")
        against, taught = self.relay("challenge:Reza", 1), self.relay("verifier:Omid", 2)
        self.direct("withdraw", challenge=NIECE, by="Reza")
        self.assertEqual(against(), "on_hold")
        self.assertEqual(self.short(self.answer()), ("answered", "niece"))
        self.direct("withdraw", rule=PAIR, by="Mina")
        self.assertEqual(taught(), "on_hold")
        with World(self.world) as w:
            self.assertEqual(teachings.teachings(w, v3.OWNER, v3.GRAPH_SCOPE, v3.TAUGHT), [])
            teachings.settle_all(w, v3.OWNER, v3.GRAPH_SCOPE, v3.TAUGHT)
            self.assertEqual(stored_rules(w, v3.OWNER, v3.GRAPH_SCOPE), {})

    def test_a_copy_does_not_confirm_after_the_withdrawal(self):
        """Omid taught on s1. A copy of a withdrawn story under a new root is no second origin."""
        self.prepare()
        self.add("s2")
        self.receive("sent", "Text of s2", edges=ONE)
        self.teach("Sara", story="sent")
        with World(self.world) as w:
            self.assertTrue(confirmed_rules(w, v3.OWNER, v3.GRAPH_SCOPE))
        self.direct("withdraw", story="s2", by="Mina")
        self.assertEqual(self.answer()["rules"][0]["state"], "provisional")
        self.add("s3")
        self.assertEqual(self.teach("Sara", story="s3")["state"], "confirmed")

    def test_a_hold_can_also_silence_what_speaks_against_a_rule(self):
        """The other half of the price: with one side of a conflict on hold, the other side answers."""
        self.prepare()
        self.receive("sent", "Alice's story.", "alice:1", "alice", ONE)
        self.assertEqual(self.teach("Sara", rule=base.COUSIN, story="sent")["state"], "conflict")
        self.assertEqual(self.short(self.answer()), ("conflict", None))
        self.receive("copy", "Alice's story.", "mallory:1", "mallory", ())
        with World(self.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "mallory:1", by="mallory")
        out = self.answer()
        self.assertEqual((self.short(out), out["rules"][0]["state"]), (("answered", "niece"), "provisional"))
        self.assertEqual([(c["names"], c["same_content_as"][0]["withdrawn_by"]) for c in out["on_hold"]],
                         [(["sent"], ["mallory"])])                  # ask still names the source and the cause
        self.direct("release", story="sent", by="Mina", note="Alice told it first")
        self.assertEqual(self.short(self.answer()), ("conflict", None))

    def test_a_relation_on_hold_is_no_supported_relation(self):
        self.prepare()
        self.receive()
        self.direct("withdraw", story="asked", by="Mina")
        with World(self.world) as w:
            for only in (True, False):
                self.assertEqual([e for e in relations(w, v3.OWNER, v3.GRAPH_SCOPE, supported_only=only)
                                  if e[0] in ("Kim", "Lee")], [])


if __name__ == "__main__":
    unittest.main()
