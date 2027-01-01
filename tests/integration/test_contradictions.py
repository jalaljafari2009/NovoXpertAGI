# SPDX-License-Identifier: MIT
"""What is disputed supports nothing, and what was made from it waits with a reason (T55).

Dana sends two readings of one story under one name. Ben made a record from hers, and nobody knows
from which one. So it must not count, also after the dispute is over. The same holds for a story
name with two texts, and for one origin to which two people give different texts. ``every_order``
plays every order. People and stories are invented. Nothing here runs or measures ERGT.
"""
from itertools import permutations
import json
from pathlib import Path
import random
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from adapters.readers.origins import admit_story
from applications.cli import v3
from core.orchestration.world import CONTRADICTED_SCHEMA, TRACED_SCHEMA, Key, UnsupportedWorld, World
from core.orchestration import world as journal
sys.path.insert(0, str(Path(__file__).parent))
import test_copies_on_hold as base  # noqa: E402
import test_made_from_taken_back as made_from  # noqa: E402
import test_shared_rule as people  # noqa: E402
import test_two_contents as two_contents  # noqa: E402

ME, SCOPE = base.ME, base.SCOPE
BEN, DANA, STORY = made_from.BEN, made_from.DANA, made_from.STORY
made, revoke, rule, states, supply, take_back, then = (
    made_from.made, base.revoke, base.rule, base.states, base.supply, made_from.take_back, base.then)
TAKEN_BACK, REASON = made_from.REASON, "made from contents that contradict each other"
BOTH = "made from a record that was taken back and from contents that contradict each other"
OTHER = ("peer:bob", "story")
SISTER, AUNT, NIECE = two_contents.SAYS
tell, tell_other = supply("alice", "A"), supply("bob", "B", "Another story.")
one, two = made("dana", SISTER, STORY), made("dana", AUNT, STORY)
elsewhere = made("dana", AUNT, OTHER)                                # The second reading comes from Bob's story.
turn = made("ben", {"from": "Dana"}, DANA)
FINE = {"peer:alice/story": "supported"}
DISPUTED = {**FINE, "reader:dana/relation": "disputed", "reader:ben/relation": "on_hold"}


def name(key):
    return "/".join(json.loads(key)[1:4:2])


def why(w):
    """{record: (reason, where it begins)}"""
    def cause(m):
        if "origin" in m:
            return {"origin": m["origin"], "texts": sorted((dict(t, records=sorted(map(name, t["records"]))) for t in m["texts"]), key=str)}
        return dict(m, record=name(m["record"]))
    return {name(r["key"]): (r["reason"], [cause(m) for m in r["made_from"]])
            for r in w.project(ME, SCOPE)["records"] if "reason" in r}


def look(w):
    return states(w), why(w)


def whole(w):
    """Everything that the journal says, so also which content a disputed record shows."""
    found = w.project(ME, SCOPE)
    return found, w.evidence(ME, SCOPE), [[w.bound_to(r["key"]), w.payload(r["key"]), w.provenance(r["key"])] for r in found["records"]]


def said(by, reason=REASON, record="reader:dana/relation", **more):
    return reason, [{"record": record, "contents_by": by, **more}]


def remove(store, record, by=None, revision=1):
    return lambda w: w.remove_alias(ME, store, f"{store}/{record}", revision, by=by)


def withdraw(who, record="story", revision=1, by=None):
    return lambda w: w.withdraw(ME, "peer:" + who, f"peer:{who}/{record}", revision, by=by)


def tale(who, text, root="A", record="story", revision=1):
    """An original whose payload does not hold the text, as ``admit_story`` stores it."""
    return lambda w: w.admit_evidence(Key(ME, "peer:" + who, "invented/1", record, revision), "observation", SCOPE, {"called": record},
                                      {"provider": "peer", "supplier": who}, "supported", root=root, content=text).outcome


class Journal(unittest.TestCase):
    setUp, run_steps, schema = (getattr(base.CopiesInTheJournal, n) for n in ("setUp", "run_steps", "schema"))

    def every_order(self, *steps, look=look):
        found = two_contents.TwoContents.every_order(self, *steps, look=lambda w: [look(w), whole(w)])[0]
        return tuple(found) if isinstance(found, list) else found

    def many_orders(self, *steps):
        """The same for more than six steps, in 60 of the orders."""
        found, rng = {}, random.Random(len(steps))
        for _ in range(60):
            with World(":memory:") as w:
                for step in rng.sample(steps, len(steps)):
                    step(w)
                found[json.dumps(whole(w))] = look(w)
        self.assertEqual(len(found), 1, list(found.values()))
        return next(iter(found.values()))


class OneName(Journal):
    """One record name and several contents."""
    # The rule -----------------------------------------------------------------------------------
    def test_what_was_made_from_a_record_with_two_contents_waits_with_the_reason(self):
        found, reasons = self.every_order(tell, one, two, turn)
        self.assertEqual((found, reasons), (DISPUTED, {"reader:ben/relation": list(said(["dana"]))}))
        self.assertEqual(self.run_steps(tell, one, turn, look=look), ({**DISPUTED, "reader:dana/relation": "supported",
                                                                     "reader:ben/relation": "supported"}, {}))

    def test_the_outcome_says_that_it_waits(self):
        with World(":memory:") as w:
            self.assertEqual([step(w) for step in (tell, one, two, turn, turn, one, two)],
                             ["imported", "imported", "conflict", "on_hold", "already_seen", "already_seen", "conflict"])

    def test_a_record_that_has_nothing_to_do_with_it_costs_no_look_at_the_whole_journal(self):
        """Counted and not timed."""
        with World(":memory:") as w:
            for step in (tell, one, two, turn):
                step(w)
            with mock.patch.object(World, "project", autospec=True, side_effect=World.project) as looked:
                self.assertEqual([made("eve", {"n": i}, STORY, name=f"r{i}")(w) for i in range(3)], ["imported"] * 3)
                self.assertEqual(looked.call_count, 0)
                self.assertEqual(made("eve", {"n": 3}, BEN, name="r3")(w), "on_hold")
                self.assertEqual(looked.call_count, 1)

    def test_four_times_as_many_names_cost_about_four_times_as_much(self):
        """Counted in steps of the database and not timed. Before, every name read all records again (T62)."""
        def steps(shape, n):
            with World(":memory:") as w:
                tell(w)
                with mock.patch.object(World, "_mark_contradictions"):         # Only the last look counts here.
                    for i in range(n):
                        for says in (SISTER, AUNT):
                            made("dana", {"says": says, "n": i}, STORY, **shape(i))(w)
                count = [0]

                def another():
                    count[0] += 1
                w._db.set_progress_handler(another, 100)
                found = w.project(ME, SCOPE)
                w._db.set_progress_handler(None, 0)
                self.assertTrue(found["conflicts"])
                return count[0]
        for title, shape in (("names", lambda i: {"name": f"r{i}"}), ("revisions", lambda i: {"revision": i + 1}),
                             ("contents", lambda i: {})):
            with self.subTest(title):
                few, many = steps(shape, 40), steps(shape, 160)
                self.assertLess(many, 6 * few)

    def test_only_the_last_revision_of_each_scope_can_be_disputed(self):
        def dana(says, revision, scope=SCOPE):
            return lambda w: w.admit(Key(ME, "reader:dana", "invented/1", "relation", revision), "observation", scope, says,
                                     {"provider": "reader", "supplier": "dana"}, "supported").outcome
        for state, steps in (
                ("supported", (dana(SISTER, 1), dana(AUNT, 1), dana(NIECE, 2))),
                ("disputed", (dana(NIECE, 1), dana(SISTER, 2), dana(AUNT, 2))),
                ("disputed", (dana(SISTER, 1), dana(AUNT, 1), dana(NIECE, 2, "another"))),     # Newer, but not here.
                ("supported", (dana(SISTER, 1), dana(AUNT, 1, "another"), dana(NIECE, 2, "another")))):
            self.assertEqual(self.every_order(*steps)[0], {"reader:dana/relation": state})

    def test_a_disputed_record_shows_the_same_content_in_every_order(self):
        for steps in ((tell, one, two), (tell, tell_other, one, elsewhere), (tell, one, two, made("dana", NIECE, STORY))):
            self.every_order(*steps)                                   # ``whole`` is part of every comparison.

    def test_a_disputed_record_shows_the_same_content_after_its_withdrawal(self):
        key = Key(ME, "reader:dana", "invented/1", "relation", 1).text
        with World(":memory:") as w:
            for step in (tell, one, two, made("dana", NIECE, STORY)):
                step(w)
            shown = w.payload(key)
            self.assertIn(shown, [r["payload"] for r in w.project(ME, SCOPE)["records"] if r["key"] == key])
            take_back("dana")(w)
            self.assertEqual(w.payload(key), shown)

    def test_one_reading_of_two_stories_is_two_contents(self):
        """The same words from another origin. As for a story, whose text is not in its payload."""
        again = made("dana", SISTER, OTHER)
        found, reasons = self.every_order(tell, tell_other, one, again, turn)
        self.assertEqual((found, reasons), ({**DISPUTED, "peer:bob/story": "supported"}, {"reader:ben/relation": list(said(["dana"]))}))
        self.assertEqual(self.run_steps(tell, tell_other, one, again, look=lambda w: list(map(name, w.project(ME, SCOPE)["conflicts"]))),
                         ["reader:dana/relation"])

    def test_the_content_that_waits_for_its_source(self):
        """It is a contradiction already. Alone it is not shown, and when its source comes it is a content like others."""
        self.assertEqual(self.every_order(tell, one, elsewhere, turn)[0], DISPUTED)
        self.assertEqual(self.every_order(tell, one, elsewhere, turn, revoke("A"))[0], {})
        self.assertEqual(self.every_order(tell, one, elsewhere, turn, revoke("A"), tell_other)[0],
                         {"peer:bob/story": "supported", "reader:dana/relation": "supported", "reader:ben/relation": "on_hold"})
        same_words = made("dana", SISTER, OTHER)
        self.assertEqual(self.every_order(tell, one, same_words, turn)[0], DISPUTED)
        self.assertEqual(self.every_order(tell, one, elsewhere, same_words, turn)[0], DISPUTED)

    def test_the_same_words_once_more_without_origins_add_nothing(self):
        """In every order. Otherwise a content without origins would be left when their source is withdrawn."""
        plain_one, plain_two = (lambda w, say=say: w.admit(
            Key(ME, "reader:dana", "invented/1", "relation", 1), "observation", SCOPE, say,
            {"provider": "reader", "supplier": "dana"}, "supported").outcome for say in (SISTER, AUNT))
        for more in ([plain_two], [plain_one, plain_two]):
            for order in permutations([one, two, *more]):
                self.assertEqual(self.run_steps(tell, *order, turn), self.run_steps(tell, one, two, turn))
                self.assertEqual(self.run_steps(tell, *order, turn, look=look)[0], DISPUTED)
                for back in (revoke("A"), withdraw("alice"), withdraw("alice", by="alice")):
                    self.assertEqual(self.run_steps(tell, *order, turn, back, look=look), ({}, {}))
        self.assertEqual(self.every_order(tell, one, two, plain_two, revoke("A")), ({}, {}))
        # The same for a story. The rule that waits for its origin is admitted in every order.
        first, second = supply("alice", "A", "one text"), supply("alice", "B", "another text")
        plain = lambda w: w.admit(Key(ME, "peer:alice", "invented/1", "story", 1), "observation", SCOPE,
                                  {"text": "one text", "called": "alice/story"}, {"provider": "peer", "supplier": "alice"}, "supported").outcome
        self.assertEqual(self.every_order(first, second, plain, rule(["A"]), rule(["B"], name="two")),
                         self.every_order(first, second, rule(["A"]), rule(["B"], name="two")))

    # How it ends --------------------------------------------------------------------------------
    def test_a_new_revision_counts_and_what_was_made_from_the_old_one_waits(self):
        right = made("dana", SISTER, STORY, revision=2)
        found, reasons = self.every_order(tell, one, two, turn, right)
        self.assertEqual((found, reasons), ({**DISPUTED, "reader:dana/relation": "supported"}, {"reader:ben/relation": list(said(["dana"]))}))
        again = lambda w: w.admit_evidence(Key(ME, "reader:ben", "invented/1", "relation", 2), "observation", SCOPE, {"from": "Dana"},
                                           {"provider": "reader", "supplier": "ben"}, "supported",
                                           upstream=[Key(ME, "reader:dana", "invented/1", "relation", 2)]).outcome
        self.assertEqual(self.every_order(tell, one, two, turn, right, again),
                         ({**FINE, "reader:dana/relation": "supported", "reader:ben/relation": "supported"}, {}))

    def test_one_content_falls_with_its_source_and_the_other_one_counts(self):
        for root, left, shown in (("A", {"peer:bob/story": "supported"}, AUNT), ("B", FINE, SISTER)):
            found, reasons = self.every_order(tell, tell_other, one, elsewhere, turn, revoke(root))
            self.assertEqual(found, {**left, "reader:dana/relation": "supported", "reader:ben/relation": "on_hold"})
            self.assertEqual(reasons, {"reader:ben/relation": list(said(["dana"]))})
            (reading,) = [r for r in self.run_steps(tell, tell_other, one, elsewhere, revoke(root), look=lambda w: w.project(ME, SCOPE)["records"])
                          if r["origin"] == "reader:dana"]
            self.assertEqual(reading["payload"], shown)
        self.assertEqual(self.many_orders(tell, tell_other, one, elsewhere, turn, revoke("A"), revoke("B")), ({}, {}))

    def test_what_the_last_content_is_bound_to(self):
        """Everybody who asks for its origins gets those of the content that is shown."""
        key = Key(ME, *DANA[:1], "invented/1", DANA[1], 1).text
        for steps in ((tell, tell_other, one, elsewhere), (tell, tell_other, elsewhere, one)):
            for root, left, text in (("A", "B", AUNT), ("B", "A", SISTER)):
                self.assertEqual(self.run_steps(*steps, revoke(root), look=lambda w: (w.bound_to(key), w.payload(key))), ([[left]], text))

    def test_the_source_of_both_is_withdrawn(self):
        self.assertEqual(self.every_order(tell, one, two, turn, revoke("A")), ({}, {}))
        self.assertEqual(self.every_order(tell, one, two, turn, revoke("A", by="alice")), ({}, {}))

    def test_dana_or_the_owner_takes_the_record_back(self):
        waits = {**FINE, "reader:ben/relation": "on_hold"}
        for who, found in ((["dana"], self.every_order(tell, one, two, turn, take_back("dana"))),
                           ([None], self.every_order(tell, one, two, turn, look=then(take_back("dana", by=False), look)))):
            self.assertEqual(found, (waits, {"reader:ben/relation": list(said(["dana"], BOTH, taken_back_by=who))}))
        self.assertEqual(self.every_order(tell, one, two, turn, remove(DANA[0], DANA[1])), (waits, {"reader:ben/relation": list(said(["dana"]))}))

    def test_only_the_content_of_one_supplier_is_taken_back(self):
        """The owner wrote into Dana's store too. Each takes back only what is theirs."""
        def mine(w):
            return w.admit_evidence(Key(ME, "reader:dana", "invented/1", "relation", 1), "observation", SCOPE, AUNT, {"provider": "local"},
                                    "supported", upstream=[Key(ME, "peer:alice", "invented/1", "story", 1)]).outcome
        found, reasons = self.every_order(tell, one, mine, turn)
        self.assertEqual((found, reasons["reader:ben/relation"][1][0]["contents_by"]), (DISPUTED, ["dana", None]))
        def back(w):
            try:
                take_back("dana")(w)
            except journal.WithdrawalRefused:                          # Hers has not arrived yet. It stands for later.
                pass
        found, reasons = self.every_order(tell, one, mine, turn, back)
        self.assertEqual(found, {**DISPUTED, "reader:dana/relation": "supported"})
        self.assertNotIn("taken_back_by", reasons["reader:ben/relation"][1][0])

    # When it counts again -----------------------------------------------------------------------
    def test_every_content_has_to_be_said_by_a_record_that_stands(self):
        eve, cleo = made("eve", SISTER, STORY), made("cleo", AUNT, STORY)
        waits, counts = [{**DISPUTED, "reader:eve/relation": "supported", **more} for more in (
            {}, {"reader:cleo/relation": "supported", "reader:ben/relation": "supported"})]
        self.assertEqual(self.every_order(tell, one, two, turn, eve)[0], waits)
        self.assertEqual(self.every_order(tell, one, two, turn, eve, cleo), (counts, {}))
        self.assertEqual(self.run_steps(tell, one, two, turn, eve, cleo, take_back("eve"), look=states)["reader:ben/relation"], "on_hold")
        for other in (made("cleo", AUNT, STORY, state="proposed"), made("cleo", AUNT, OTHER), made("cleo", NIECE, STORY)):
            self.assertEqual(self.run_steps(tell, tell_other, one, two, turn, eve, other, look=states)["reader:ben/relation"], "on_hold")

    def test_a_third_content_that_nobody_else_says(self):
        steps = (tell, one, two, turn, made("eve", SISTER, STORY), made("cleo", AUNT, STORY))
        self.assertEqual(self.run_steps(*steps, look=states)["reader:ben/relation"], "supported")
        for order in ((*steps, made("dana", NIECE, STORY)), (tell, made("dana", NIECE, STORY), *steps[1:]), (made("dana", NIECE, STORY), *steps)):
            self.assertEqual(self.run_steps(*order, look=states)["reader:ben/relation"], "on_hold")

    def test_the_record_itself_can_say_its_last_content(self):
        """Bob's story is withdrawn, so nobody can say that content any more. Eve can say only the other one."""
        self.assertEqual(self.run_steps(tell, tell_other, one, elsewhere, turn, revoke("B"), made("eve", SISTER, STORY), look=states)
                         ["reader:ben/relation"], "on_hold")

    def test_a_disputed_record_says_nothing_for_others(self):
        """Eve's reading was taken back, and Dana says the same. But under that name she also says something else."""
        eve, ben = made("eve", SISTER, STORY), made("ben", {"from": "Eve"}, ("reader:eve", "relation"))
        self.assertEqual(self.every_order(tell, eve, ben, take_back("eve"), one)[0]["reader:ben/relation"], "supported")
        self.assertEqual(self.every_order(tell, eve, ben, take_back("eve"), one, two)[0]["reader:ben/relation"], "on_hold")

    def test_what_was_made_from_contents_with_different_origins_has_no_known_origin(self):
        """Ben takes his record back. Eve says the same from Alice's story, but nobody knows that Ben's came from there."""
        further = made("gil", {"from": "Ben"}, BEN)
        eve = made("eve", {"from": "Dana"}, STORY)
        same = self.many_orders(tell, one, two, turn, further, take_back("ben"), eve)[0]
        self.assertEqual(same["reader:gil/relation"], "supported")     # Both contents came from Alice's story.
        found = self.many_orders(tell, tell_other, one, elsewhere, turn, further, take_back("ben"), eve)[0]
        self.assertEqual(found["reader:gil/relation"], "on_hold")

    def test_a_circle_through_two_contents_ends_and_supports_nothing(self):
        """Ben's record was made from Dana's, and Dana's second content from Ben's."""
        circle = made("dana", AUNT, BEN)
        found, reasons = self.every_order(tell, one, turn, circle)
        self.assertEqual((found, reasons), (DISPUTED, {"reader:ben/relation": list(said(["dana"]))}))
        self.assertEqual(self.every_order(tell, one, turn, circle, revoke("A"))[0], {})

    # Everything further on ----------------------------------------------------------------------
    def test_chains_with_branches_and_a_second_support_that_is_sound(self):
        for length in (2, 4, 8, 16, 32):
            links = [made("ben", {"i": 1}, DANA, name="c1"), *(
                made("ben", {"i": i}, ("reader:ben", f"c{i - 1}"), name=f"c{i}") for i in range(2, length + 1))]
            middle = (length + 1) // 2
            side = made("gil", {"side": 1}, ("reader:ben", f"c{middle}"), name="side")
            joined = made("gil", {"side": 2}, ("reader:gil", "side"), OTHER, name="joined")
            free = made("gil", {"free": 1}, STORY, OTHER, name="free")  # The same stories, but not that reading.
            steps = [tell, tell_other, one, two, *links, side, joined, free, rule(["A"], name="on the story")]
            waits = {f"reader:ben/c{i}" for i in range(1, length + 1)} | {"reader:gil/side", "reader:gil/joined"}
            for seed in range(3):
                random.Random(seed).shuffle(steps)
                found, reasons = self.run_steps(*steps, look=look)
                self.assertEqual({r for r, state in found.items() if state == "on_hold"}, waits)
                self.assertEqual({str(reason) for reason in reasons.values()}, {str(said(["dana"]))})
                self.assertEqual({found[r] for r in ("reader:gil/free", "rules/on the story")}, {"supported"})
            # Somebody reads in the story what the record in the middle says. What stands above it has a second support.
            found = self.run_steps(*steps, made("zoe", {"i": middle}, STORY), look=states)
            above = {f"reader:ben/c{i}" for i in range(middle + 1, length + 1)} | {"reader:gil/side", "reader:gil/joined"}
            self.assertEqual({r for r, state in found.items() if state == "on_hold"}, waits - above)

    def test_the_first_cause_is_named_and_two_of_them_are(self):
        """Eve's record with two contents was made from Dana's. What was made from Eve's waits because of Eve's."""
        eve = [made("eve", {"eve": i}, DANA) for i in (1, 2)]
        gil = made("gil", {"from": "Eve"}, ("reader:eve", "relation"))
        reasons = self.run_steps(tell, one, two, *eve, gil, look=why)
        self.assertEqual(reasons, {"reader:gil/relation": said(["eve"], record="reader:eve/relation")})
        both = made("gil", {"from": "both"}, DANA, ("reader:cleo", "relation"))
        reasons = self.every_order(tell, one, two, made("cleo", NIECE, STORY), take_back("cleo"), both)[1]
        self.assertEqual(reasons["reader:gil/relation"], [BOTH, [
            {"record": "reader:cleo/relation", "taken_back_by": ["cleo"]}, {"record": "reader:dana/relation", "contents_by": ["dana"]}]])

    # The file -----------------------------------------------------------------------------------
    def test_a_confirmation_holds_for_the_content_that_is_shown(self):
        """Nobody has seen the other one. If it is left alone later, it is still a proposal."""
        idea = lambda says, source: made("dana", says, source, state="proposed")
        with World(":memory:") as w:
            for step in (tell, tell_other, idea(SISTER, STORY), idea(AUNT, OTHER)):
                step(w)
            dana, evidence = (Key(ME, store, "invented/1", record, 1) for store, record in (DANA, STORY))
            shown = w.payload(dana.text)
            w.promote(dana, evidence)
            w.revoke_root(ME, SCOPE, "B" if shown == SISTER else "A")
            self.assertEqual((w.payload(dana.text), states(w)["reader:dana/relation"]), (shown, "supported"))
        with World(":memory:") as w:
            for step in (tell, tell_other, idea(SISTER, STORY), idea(AUNT, OTHER)):
                step(w)
            w.promote(dana, evidence)
            w.revoke_root(ME, SCOPE, "A" if shown == SISTER else "B")
            self.assertEqual((w.payload(dana.text) == shown, states(w)["reader:dana/relation"]), (False, "proposed"))

    def test_the_format_of_the_file(self):
        for steps in ((tell, one, two), (tell, one, two, turn), (tale("alice", "x"), tale("alice", "y")), (tell, one, elsewhere)):
            self.assertEqual(self.run_steps(*steps, look=self.schema), CONTRADICTED_SCHEMA)
        self.assertEqual(self.run_steps(tell, one, turn, take_back("dana"), look=self.schema), TRACED_SCHEMA)
        self.assertNotEqual(self.run_steps(tell, one, turn, tale("mallory", "other"), look=self.schema), CONTRADICTED_SCHEMA)
        path = self.folder / "new.sqlite3"
        with World(path) as w:
            for step in (tell, one, two):
                step(w)
        with mock.patch.object(journal, "_SCHEMAS", journal._SCHEMAS[:-1]), self.assertRaises(UnsupportedWorld):
            World(path)

    def test_a_journal_without_origins_keeps_its_format_and_shows_the_dispute(self):
        plain = [lambda w, i=i: w.admit(Key(ME, "notes", "invented/1", "n", 1), "observation", SCOPE, {"i": i}, {"provider": "local"}).outcome for i in (1, 2)]
        for order in (plain, plain[::-1]):
            with World(":memory:") as w:
                self.assertEqual([step(w) for step in order], ["imported", "conflict"])
                self.assertEqual((states(w), self.schema(w)), ({"notes/n": "disputed"}, journal.SCHEMA))

    def old(self, *steps):
        """A journal as an earlier version left it: of a second content only the note with its digest."""
        path = self.folder / f"old-{random.random()}.sqlite3"
        with World(path) as w:
            for step in steps:
                step(w)
        db = sqlite3.connect(path)
        with db:
            further = [key for key, in db.execute("SELECT key FROM contents")]
            for table in ("bindings", "made_from"):
                db.executemany(f"DELETE FROM {table} WHERE key=?", [(key,) for key in further])
            db.execute("DROP TABLE contents")
            for table in [n for n, in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name GLOB 'ix_*'")]:
                db.execute(f"DROP TABLE {table}")              # That version knew no index of contents.
            db.execute("UPDATE meta SET value=? WHERE key='schema'", (TRACED_SCHEMA,))
        db.close()
        return path

    def test_only_contents_are_left_whose_source_has_not_arrived(self):
        steps = tell, one, elsewhere, turn, revoke("A")
        self.assertEqual(self.every_order(*steps)[0], {})
        found, reasons = self.every_order(*steps, tell_other)
        self.assertEqual((found, reasons), ({"peer:bob/story": "supported", "reader:dana/relation": "supported", "reader:ben/relation": "on_hold"},
                                            {"reader:ben/relation": list(said(["dana"]))}))

    def test_a_journal_from_before_does_not_know_the_second_content(self):
        eve, cleo = made("eve", SISTER, STORY), made("cleo", AUNT, STORY)
        path = self.old(tell, one, two, turn)
        content = path.read_bytes()
        with World(path) as w:
            self.assertEqual(look(w), (DISPUTED, {"reader:ben/relation": said(["dana"])}))
        self.assertEqual(path.read_bytes(), content)                   # Reading changes nothing.
        with World(path) as w:
            self.assertEqual([eve(w), cleo(w)], ["imported"] * 2)
            self.assertEqual(states(w)["reader:ben/relation"], "on_hold")   # Nobody knows that Cleo says the other one.
            self.assertEqual(self.schema(w), CONTRADICTED_SCHEMA)      # The next write marks the file.
            self.assertEqual(two(w), "conflict")                       # Dana sends it again, and now it is known.
            self.assertEqual(states(w)["reader:ben/relation"], "supported")
        path = self.old(tell, tell_other, one, elsewhere, turn)
        with World(path) as w:
            revoke("B")(w)
            self.assertEqual(states(w), DISPUTED)                      # The unknown one may still stand.
            revoke("A")(w)
            self.assertEqual(states(w), {})
        path = self.old(tell, one, two, turn, made("dana", NIECE, STORY, revision=2))
        with World(path) as w:
            self.assertEqual(states(w), {**DISPUTED, "reader:dana/relation": "supported"})


class OneOrigin(Journal):
    """One origin and several texts."""
    # Alice gives one story name two texts --------------------------------------------------------
    def test_a_story_name_with_two_texts_is_disputed(self):
        first, second = tale("alice", "first"), tale("alice", "second")
        read = made("dana", SISTER, STORY)
        found, reasons = self.every_order(first, second, read, rule(["A"]))
        self.assertEqual(found, {"peer:alice/story": "disputed", "reader:dana/relation": "on_hold", "rules/rule": "on_hold"})
        self.assertEqual(reasons, {r: list(said(["alice"], record="peer:alice/story")) for r in ("reader:dana/relation", "rules/rule")})
        shown = self.run_steps(first, second, look=lambda w: (list(map(name, w.project(ME, SCOPE)["conflicts"])), w.evidence(ME, SCOPE)["disputed"]))
        self.assertEqual(shown, (["peer:alice/story"], ["A"]))
        self.assertEqual([first(w) for w in [World(":memory:")]], ["imported"])

    def test_the_right_text_under_a_new_revision_ends_it(self):
        """The rule names the story, so it counts again. Dana's reading does not say in which text she read."""
        steps = tale("alice", "first"), tale("alice", "second"), made("dana", SISTER, STORY), rule(["A"]), tale("alice", "second", revision=2)
        found, reasons = self.every_order(*steps)
        self.assertEqual(found, {**FINE, "reader:dana/relation": "on_hold", "rules/rule": "supported"})
        self.assertEqual(reasons, {"reader:dana/relation": list(said(["alice"], record="peer:alice/story"))})

    def test_the_same_story_through_admit_story(self):
        def story(text, **more):
            return lambda w: admit_story(w, ME, SCOPE, "north", text, root="A", supplier="alice", **more)[1]
        with World(":memory:") as w:
            self.assertEqual([story("one text")(w), story("one   text")(w), story("another text")(w)], ["imported", "already_seen", "conflict"])
            rule(["A"])(w)
            self.assertEqual(sorted(states(w).values()), ["disputed", "on_hold"])
            self.assertEqual(story("one text", revision=2)(w), "imported")
            self.assertEqual(sorted(states(w).values()), ["supported", "supported"])
        with World(":memory:") as w:
            for step in (story("one text"), story("another text"), rule(["A"]), revoke("A", by="alice")):
                step(w)
            self.assertEqual(states(w), {})

    def test_a_removed_name_does_not_say_which_text_was_right(self):
        steps = tale("alice", "first"), tale("alice", "second"), made("dana", SISTER, STORY), rule(["A"]), remove("peer:alice", "story")
        self.assertEqual(self.every_order(*steps)[0], {"reader:dana/relation": "on_hold", "rules/rule": "on_hold"})
        steps = *(tale("alice", "text of " + root, root) for root in "AB"), made("dana", SISTER, STORY), rule(["B"]), remove("peer:alice", "story")
        found, reasons = self.every_order(*steps)                      # One name for two origins. Dana's reading may rest on each.
        self.assertEqual(found, {"reader:dana/relation": "on_hold", "rules/rule": "on_hold"})
        self.assertEqual(set(map(str, reasons.values())), {str(list(said(["alice"], record="peer:alice/story")))})

    def test_a_corrected_text_does_not_come_back_when_the_name_is_removed(self):
        """Alice corrects her text and then removes the name. Her present text is left, so nothing contradicts it."""
        again = lambda w: w.admit_evidence(Key(ME, "reader:ben", "invented/1", "relation", 1), "observation", SCOPE, AUNT, {
            "provider": "reader", "supplier": "ben"}, "supported", upstream=[Key(ME, *STORY[:1], "invented/1", STORY[1], 2)]).outcome
        steps = [tale("alice", "wrong"), tale("alice", "right", revision=2), made("dana", SISTER, STORY), again, rule(["A"])]
        rest = {"reader:dana/relation": "disputed", "reader:ben/relation": "supported", "rules/rule": "supported"}
        self.assertEqual(self.every_order(*steps), ({**FINE, **rest}, {}))
        self.assertEqual(self.every_order(*steps, remove("peer:alice", "story", revision=2)), (rest, {}))

    def test_an_origin_for_which_only_a_disputed_record_stands(self):
        """The text is the same, but the record says two things about it."""
        def titled(title):
            return lambda w: w.admit_evidence(Key(ME, "peer:alice", "invented/1", "story", 1), "observation", SCOPE, {"title": title},
                                              {"provider": "peer", "supplier": "alice"}, "supported", root="A", content="text").outcome
        found, reasons = self.every_order(titled("north"), titled("south"), rule(["A"]))
        self.assertEqual((found, reasons), ({"peer:alice/story": "disputed", "rules/rule": "on_hold"},
                                            {"rules/rule": list(said(["alice"], record="peer:alice/story"))}))
        self.assertEqual(self.every_order(titled("north"), titled("south"), rule(["A"]), tale("bob", "text"))[0]["rules/rule"], "supported")
        roots = [tale("alice", "text of " + root, root) for root in "AB"]    # One name for two origins.
        found = self.every_order(*roots, rule(["A"], name="a"), rule(["B"], name="b"), rule(["A"], ["C"], name="c"), supply("bob", "C"))[0]
        self.assertEqual({k: v for k, v in found.items() if k[0] == "r"}, {"rules/a": "on_hold", "rules/b": "on_hold", "rules/c": "supported"})
        found = self.every_order(*roots, rule(["A"], name="a"), rule(["B"], name="b"), revoke("B"))[0]
        self.assertEqual(found, {"peer:alice/story": "supported", "rules/a": "supported"})

    # Two people give one origin two texts ----------------------------------------------------------
    TEXTS = [{"records": ["peer:alice/story"], "supplied_by": ["alice"]}, {"records": ["peer:mallory/story"], "supplied_by": ["mallory"]}]

    def test_everything_that_rests_on_it_waits_and_says_who_gave_which_text(self):
        steps = (tale("alice", "right"), tale("mallory", "wrong"), made("dana", SISTER, STORY), turn, rule(["A"]), rule(["A"], ["B"], name="two"), tell_other)
        cause = [REASON, [{"origin": "A", "texts": self.TEXTS}]]
        found, reasons = self.every_order(*steps[:5])
        self.assertEqual(found, {"peer:alice/story": "disputed", "peer:mallory/story": "disputed", "reader:dana/relation": "on_hold",
                                 "reader:ben/relation": "on_hold", "rules/rule": "on_hold"})
        self.assertEqual(reasons, {r: cause for r in ("reader:dana/relation", "reader:ben/relation", "rules/rule")})
        self.assertEqual(self.run_steps(*steps, look=states)["rules/two"], "supported")

    def test_the_owner_removes_the_wrong_text_and_everything_counts_again(self):
        steps = tale("alice", "right"), tale("mallory", "wrong"), made("dana", SISTER, STORY), turn, rule(["A"])
        fine = {**FINE, "reader:dana/relation": "supported", "reader:ben/relation": "supported", "rules/rule": "supported"}
        for end in (remove("peer:mallory", "story"), remove("peer:mallory", "story", by="mallory"), revoke("A", by="mallory"),
                    tale("mallory", "right", revision=2)):
            found, reasons = self.run_steps(*steps, end, look=look)
            self.assertEqual(({k: v for k, v in found.items() if k != "peer:mallory/story"}, reasons), (fine, {}))
        found, _ = self.every_order(*steps, remove("peer:alice", "story"))   # Now Mallory's text is left. Dana read the other one.
        self.assertEqual(found, {"peer:mallory/story": "supported", "reader:dana/relation": "disputed", "reader:ben/relation": "disputed",
                                 "rules/rule": "supported"})

    def test_the_owner_withdraws_every_origin_that_a_name_had_before(self):
        """Alice's name stood for the origins A and B, so Bob's record of B falls too, and the result names it."""
        steps = *(tale("alice", "text of " + root, root) for root in "AB"), tale("bob", "text of B", "B"), rule(["B"])
        for order in permutations(steps):
            with World(":memory:") as w:
                for step in order:
                    step(w)
                gone = withdraw("alice")(w)
                self.assertEqual((states(w), list(map(name, gone))), ({}, ["peer:alice/story"]))
                self.assertEqual({root: list(map(name, found)) for root, found in gone.also_behind.items()}, {"B": ["peer:bob/story"]})
                self.assertEqual((withdraw("alice")(w), withdraw("alice")(w).also_behind), ((), {}))       # Nothing more falls.
        self.assertEqual(self.every_order(*steps, withdraw("alice", by="alice"))[0], {"peer:bob/story": "supported", "rules/rule": "supported"})

    def test_what_comes_under_a_withdrawn_name_afterwards_falls_alone(self):
        steps = *(tale("alice", "text of " + root, root) for root in "AB"), tale("bob", "text of B", "B"), rule(["B"])
        self.assertEqual({json.dumps(self.run_steps(withdraw("alice"), *order, look=look)) for order in permutations(steps)},
                         {json.dumps([{"peer:bob/story": "supported", "rules/rule": "supported"}, {}])})

    def test_nobody_knows_which_text_was_right_when_all_names_are_removed(self):
        steps = tale("alice", "right"), tale("mallory", "wrong"), made("dana", SISTER, STORY), rule(["A"])
        found, reasons = self.every_order(*steps, remove("peer:alice", "story"), remove("peer:mallory", "story"))
        self.assertEqual(found, {"reader:dana/relation": "on_hold", "rules/rule": "on_hold"})
        self.assertEqual({str(r) for r in reasons.values()}, {str([REASON, [{"origin": "A", "texts": self.TEXTS}]])})

    def test_one_participant_who_gave_both_texts_takes_back_both(self):
        """So the way out is a new revision of the wrong one, or to remove its name."""
        steps = tale("alice", "right"), tale("alice", "wrong", record="second"), made("dana", SISTER, STORY)
        fine = {**FINE, "reader:dana/relation": "supported"}
        self.assertEqual(self.every_order(*steps, lambda w: w.withdraw(ME, "peer:alice", "peer:alice/second", 1, by="alice"))[0], {})
        self.assertEqual(self.every_order(*steps, remove("peer:alice", "second", by="alice"))[0], fine)
        self.assertEqual(self.every_order(*steps, tale("alice", "right", record="second", revision=2))[0], {**fine, "peer:alice/second": "supported"})

    def test_an_old_text_stays_disputed_while_two_new_ones_contradict_each_other(self):
        steps = tale("alice", "old"), made("dana", SISTER, STORY), tale("alice", "new", revision=2), tale("mallory", "wrong"), rule(["A"])
        self.assertEqual(self.every_order(*steps)[0], {"peer:alice/story": "disputed", "peer:mallory/story": "disputed",
                                                      "reader:dana/relation": "disputed", "rules/rule": "on_hold"})

    def test_the_same_participant_can_begin_it_again(self):
        """``remove_alias`` covers one name up to one revision. Whoever assigns the origins has to stop letting Mallory in."""
        steps = [tale("alice", "right"), tale("mallory", "wrong"), made("dana", SISTER, STORY), rule(["A"]), remove("peer:mallory", "story")]
        fine = {**FINE, "reader:dana/relation": "supported", "rules/rule": "supported"}
        self.assertEqual(self.every_order(*steps), (fine, {}))
        self.assertEqual(self.every_order(*steps, tale("mallory", "wrong")), (fine, {}))      # The same once more is covered.
        for again in (dict(revision=2), dict(record="another")):
            found, reasons = self.every_order(*steps, tale("mallory", "wrong again", **again))
            self.assertEqual(found, {"peer:alice/story": "disputed", f"peer:mallory/{again.get('record', 'story')}": "disputed",
                                     "reader:dana/relation": "on_hold", "rules/rule": "on_hold"})
            self.assertEqual({str(r) for r in reasons.values()}, {str([REASON, [{"origin": "A", "texts": [
                self.TEXTS[0], {"records": [f"peer:mallory/{again.get('record', 'story')}"], "supplied_by": ["mallory"]}]}]])})

    def test_a_rule_that_was_taught_on_the_wrong_text_comes_back(self):
        """The known limit: a rule names the origin. The owner has to look for it."""
        steps = tale("mallory", "wrong"), rule(["A"]), tale("alice", "right"), remove("peer:mallory", "story")
        self.assertEqual(self.every_order(*steps), ({**FINE, "rules/rule": "supported"}, {}))

    def test_a_disputed_record_still_gives_its_texts(self):
        """Bob's text stands alone. Alice gives two, one of them his. As long as she does, nobody knows which one is right."""
        steps = tale("bob", "right"), tale("alice", "right"), tale("alice", "wrong"), rule(["A"])
        found, reasons = self.every_order(*steps)
        self.assertEqual(found, {"peer:bob/story": "disputed", "peer:alice/story": "disputed", "rules/rule": "on_hold"})
        self.assertEqual(reasons["rules/rule"], [REASON, [
            {"record": "peer:alice/story", "contents_by": ["alice"]},
            {"origin": "A", "texts": [{"records": ["peer:alice/story", "peer:bob/story"], "supplied_by": ["alice", "bob"]},
                                      {"records": ["peer:alice/story"], "supplied_by": ["alice"]}]}]])

    def test_the_reach_in_chains(self):
        """The known price: one wrong text under the origin, and everything that rests on it waits. Nothing else does."""
        for length in (2, 4, 8, 16, 32):
            chain = [made("ben", {"i": i}, ("reader:ben", f"c{i - 1}") if i > 1 else STORY, name=f"c{i}") for i in range(1, length + 1)]
            apart = [made("gil", {"i": i}, ("reader:gil", f"c{i - 1}") if i > 1 else OTHER, name=f"c{i}") for i in range(1, length + 1)]
            steps = [tale("alice", "right"), tell_other, *chain, *apart, rule(["A"]), rule(["A"], ["B"], name="two")]
            before = self.run_steps(*steps, look=states)
            self.assertEqual(set(before.values()), {"supported"})
            found, reasons = self.run_steps(*steps, tale("mallory", "wrong"), look=look)
            self.assertEqual({r for r, state in found.items() if state == "on_hold"}, {f"reader:ben/c{i}" for i in range(1, length + 1)} | {"rules/rule"})
            self.assertEqual({str(r) for r in reasons.values()}, {str((REASON, [{"origin": "A", "texts": self.TEXTS}]))})
            after = self.run_steps(*steps, tale("mallory", "wrong"), remove("peer:mallory", "story"), look=states)
            self.assertEqual(after, before)


class Afterwards(Journal):
    """What comes under a name after the local owner withdrew it changes nothing, whatever it says and whatever it rests on.

    The owner takes back what was there at that moment. So the order counts here, and only here.
    """
    mine = staticmethod(lambda w: w.admit_evidence(Key(ME, "own", "invented/1", "story", 1), "observation", SCOPE, {}, {"provider": "local"},
                                                   "supported", root="O", content="my text"))

    def unchanged(self, before, *late):
        with World(":memory:") as w:
            for step in before:
                step(w)
            was = whole(w), w.counts(), self.schema(w)
            for order in permutations(late):
                with w.copy() as later:
                    self.assertEqual({step(later) for step in order} - {"withdrawn"}, set())
                    self.assertEqual((whole(later), later.counts(), self.schema(later)), was)
            return states(w)

    def test_an_original(self):
        for first, up_to in (([tale("mallory", "junk", "M")], 1), ([tale("mallory", "junk", "M")], 4), ([], 1)):
            before = [tale("alice", "a"), self.mine, rule(["O"], ["A"]), *first, withdraw("mallory", revision=up_to)]
            for revision in range(up_to + 1):
                for root in "AOMN":
                    for text in ("a", "my text", "x"):
                        shown = self.unchanged(before, tale("mallory", text, root, revision=revision))
                        self.assertEqual(shown, {**FINE, "own/story": "supported", "rules/rule": "supported"})
            self.unchanged(before, tale("mallory", "a", "M"), tale("mallory", "my text", "N"), tale("mallory", "x", "A"))
            self.assertEqual(self.run_steps(*before, tale("mallory", "x", "N", revision=up_to + 1), look=states)["peer:mallory/story"], "supported")

    def test_a_record_that_was_made_from_others(self):
        """The owner said the same as Dana, so what Ben made from her record counts again. That stays."""
        same = made("me", SISTER, STORY, name="same")
        shown = self.unchanged([tell, one, turn, take_back("dana", by=False), same], two, one, lambda w: w.admit(
            Key(ME, "reader:dana", "invented/1", "relation", 1), "observation", SCOPE, NIECE, {"provider": "reader", "supplier": "dana"}).outcome)
        self.assertEqual(shown, {**FINE, "reader:ben/relation": "supported", "reader:me/same": "supported"})

    def test_what_had_come_before_and_waits_for_its_source(self):
        """It was there. When its source comes, it is known what it rests on, and still no origin falls."""
        before = tell, one, elsewhere, take_back("dana", by=False)
        self.assertEqual(self.run_steps(*before, tell_other, look=states), {**FINE, "peer:bob/story": "supported"})

    def test_it_is_kept(self):
        with World(":memory:") as w:
            withdraw("mallory")(w), tale("mallory", "x", "A")(w), tale("mallory", "x", "A")(w), tale("mallory", "y", "A")(w)
            kept = [json.loads(body) for body, in w._db.execute("SELECT body FROM late ORDER BY body")]
            self.assertEqual([b[4]["content"] for b in kept], sorted(map(journal.digest, "xy")))
            self.assertRaises(journal.WorldError, w.admit, Key(ME, "peer:mallory", "invented/1", "story", 1), "rumour", SCOPE, {}, {"provider": "peer"})


class RandomJournals(Journal):
    def test_they_end_the_same_in_every_order(self):
        """Two stories, one of them with a second text at times, readings with several contents, and withdrawals."""
        for seed in range(150):
            rng = random.Random(seed)
            names = [f"r{i}" for i in range(rng.randint(3, 7))]
            who = {n: rng.choice(("dana", "ben", "eve")) for n in names}

            def record(i, **more):
                sources = [STORY, OTHER, *(("reader:" + who[n], n) for n in names if n != names[i])] if rng.random() < .1 else [
                    STORY, OTHER, *(("reader:" + who[n], n) for n in names[:i])]
                return made(who[names[i]], {"says": rng.choice("XY")}, *rng.sample(sources, rng.choice((1, 1, 2))), name=names[i], **more)
            steps = [tale("alice", "a"), tale("bob", "b", "B"), *(record(i) for i in range(len(names)))]
            steps += [record(rng.randrange(len(names))) for _ in range(rng.randint(1, 3))]
            steps += [record(rng.randrange(len(names)), revision=2)] if rng.random() < .4 else []
            steps += [tale(rng.choice(("alice", "mallory")), rng.choice("ax"))] if rng.random() < .5 else []
            steps += [rule(["A"]), rule(["A"], ["B"], name="two"), rule(["A", "B"], name="both")]
            taken = [(n, rng.random() < .7) for n in rng.sample(names, rng.randint(0, 2))]
            steps += [take_back(who[n], n) for n, by in taken if by]
            last = [take_back(who[n], n, by=False) for n, by in taken if not by]          # The owner takes back what is there.
            steps += [revoke(rng.choice("AB"), by=rng.choice((None, "alice", "bob")))] if rng.random() < .4 else []
            steps += [remove(*rng.choice((("peer:alice", "story"), ("reader:" + who[names[0]], names[0]))))] if rng.random() < .3 else []
            found = {}
            for _ in range(5):
                rng.shuffle(steps)
                with World(":memory:") as w:
                    for step in (*steps, *last):
                        try:
                            step(w)
                        except journal.WithdrawalRefused:
                            pass
                    found[json.dumps([whole(w), self.schema(w)])] = look(w)
            self.assertEqual(len(found), 1, (seed, list(found.values())))

    def test_nothing_changes_by_what_comes_under_a_withdrawn_name(self):
        """The same with random records before and after the withdrawals of the owner."""
        people = "alice", "bob", "mallory"
        for seed in range(200):
            rng = random.Random(seed)

            def original(who=None, record=None, revision=1):
                return tale(who or rng.choice(people), rng.choice("abx"), rng.choice("ABM"), record or rng.choice(("story", "second")), revision)

            def derived(who=None, record=None, revision=1):
                sources = [(f"peer:{rng.choice(people)}", rng.choice(("story", "second"))) for _ in range(rng.choice((1, 1, 2)))]
                sources += [("reader:dana", "r1")] if record != "r1" and rng.random() < .4 else []
                return made(who or rng.choice(("dana", "ben")), {"says": rng.choice("XYZ")}, *set(sources), name=record or rng.choice(("r1", "r2")),
                            revision=revision)
            with World(":memory:") as w:
                for step in [original() for _ in range(rng.randint(2, 6))] + [derived() for _ in range(rng.randint(1, 5))] + [rule(["A"]), rule(["B"], ["M"], name="two")]:
                    step(w)
                gone = [("peer:" + who, record) for who in people for record in ("story", "second") if rng.random() < .3]
                gone += [("reader:" + who, record) for who in ("dana", "ben") for record in ("r1", "r2") if rng.random() < .3]
                for store, record in gone:
                    w.withdraw(ME, store, f"{store}/{record}", 2)
                for step in [original(revision=3) for _ in range(2)] + [derived(revision=3) for _ in range(2)]:
                    step(w)
                was = whole(w), w.counts(), self.schema(w)
                for store, record in gone * 2:
                    kind, _, who = store.partition(":")
                    self.assertEqual((original if kind == "peer" else derived)(who, record, rng.randrange(3))(w), "withdrawn")
                self.assertEqual((whole(w), w.counts(), self.schema(w)), was, seed)


class Commands(unittest.TestCase):
    """What ``ask`` says about it."""
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ben = people.Brain(self, Path(tmp.name), "ben")
        self.source = self.story("sent", "A letter.", "alice:1", "alice")

    def rule(self):
        self.ben.tell("west")
        self.ben.teach("Nima", "west")

    def story(self, name, text, root, who, **more):
        with World(self.ben.world) as w:
            return admit_story(w, v3.OWNER, v3.GRAPH_SCOPE, name, text, root=root, supplier=who, **more)[0]

    def store(self, who, name, edge, *upstream, source="sent", revision=1):
        with World(self.ben.world) as w:
            key = Key(v3.OWNER, "peer:" + who, "invented/1", name, revision)
            w.admit_evidence(key, "observation", v3.GRAPH_SCOPE, dict(zip(("head", "relation", "tail"), edge), source=source),
                             {"provider": "peer", "supplier": who}, "supported", upstream=upstream)
            return key

    def test_an_answer_that_rests_on_two_readings_under_one_name(self):
        self.rule()
        dana = self.store("dana", "one", ("Pia", "sister", "Quin"), self.source)
        self.store("ben", "two", ("Quin", "brother", "Rosa"), dana)
        self.store("eve", "three", ("Rosa", "daughter", "Sam"), self.source)
        self.assertEqual(self.ben.ask("Quin", "Sam")["relation"], "niece")
        self.store("dana", "one", ("Pia", "aunt", "Quin"), self.source)
        out = self.ben.ask("Quin", "Sam")
        self.assertEqual((out["status"], out["on_hold"]), ("missing", [{
            "record": "two", "kind": "relation", "names": ["Quin brother Rosa"], "supplied_by": ["ben"], "reason": REASON,
            "made_from": [{"record": "one", "kind": "relation", "names": out["on_hold"][0]["made_from"][0]["names"], "contents_by": ["dana"]}]}]))
        self.assertIn(out["on_hold"][0]["made_from"][0]["names"], (["Pia sister Quin"], ["Pia aunt Quin"]))
        self.assertNotIn("release_after_check", out)
        self.assertNotIn("on_hold", self.ben.ask())                    # It does not concern this question.
        self.store("cleo", "own", ("Quin", "brother", "Rosa"), self.source)
        self.assertEqual(self.ben.ask("Quin", "Sam")["relation"], "niece")      # A second support that is sound.

    def test_ask_names_who_gave_which_text_and_the_owner_removes_the_wrong_one(self):
        self.rule()
        self.store("eve", "two", ("Quin", "brother", "Rosa"), self.source)
        self.store("eve", "three", ("Rosa", "daughter", "Sam"), self.source)
        self.assertEqual(self.ben.ask("Quin", "Sam")["relation"], "niece")
        wrong = self.story("sent too", "Another letter.", "alice:1", "mallory")
        out = self.ben.ask("Quin", "Sam")
        self.assertEqual((out["status"], len(out["on_hold"])), ("missing", 2))
        for view in out["on_hold"]:
            self.assertEqual((view["reason"], view["made_from"]), (REASON, [{"origin": "alice:1", "texts": view["made_from"][0]["texts"]}]))
            self.assertEqual(sorted((t["names"], t["supplied_by"]) for t in view["made_from"][0]["texts"]), [(["sent"], ["alice"]), (["sent too"], ["mallory"])])
            (record,) = [t["records"] for t in view["made_from"][0]["texts"] if t["supplied_by"] == ["mallory"]]
            self.assertEqual(record, [{"store": wrong.store, "record": wrong.record, "revision": 1}])
        with World(self.ben.world) as w:
            w.remove_alias(v3.OWNER, record[0]["store"], record[0]["store"] + "/" + record[0]["record"], record[0]["revision"])
        self.assertEqual(self.ben.ask("Quin", "Sam")["relation"], "niece")

    def test_a_rule_that_rests_on_a_disputed_origin(self):
        """Ben's own rule stays beside it. Only what rests on the disputed story stops."""
        self.rule()
        self.assertEqual(self.ben.answer()[:2], ("answered", "niece"))
        with World(self.ben.world) as w:
            root = next(o["root"] for o in w.originals(v3.OWNER, v3.GRAPH_SCOPE) if o["payload"].get("name") == "west")
        self.story("west", "Something else.", root, "mallory")
        out = self.ben.ask()
        self.assertEqual(out["status"], "missing")
        views = [view for view in out["on_hold"] if view["kind"] == "rule"]
        self.assertEqual([(view["names"], view["reason"], view["made_from"][0]["origin"]) for view in views], [(["brother daughter niece"], REASON, root)])
        self.ben.tell("south")
        self.ben.teach("Omid", "south")
        self.assertEqual(self.ben.answer()[:2], ("answered", "niece"))
        self.assertEqual(self.ben.answer()[2], "provisional")

    # A story that is read again under its name, with a corrected text --------------------------------
    EDGES = (("Ava", "brother", "Ben"), ("Ben", "daughter", "Cleo"))

    def read(self, name, text):
        region = people.Region(name, text, "kinship_text")
        reading = people.Reading(name, tuple(people.Binding(head, tail, word, (0, 3)) for head, word, tail in self.EDGES))
        with World(self.ben.world) as w:
            return people.store_reading(w, v3.OWNER, v3.GRAPH_SCOPE, region, people.FixtureReader({region.digest: reading}).read(region)).outcomes

    def confirm(self, name):
        return [v3.handle({"v": 1, "op": "confirm", "world": self.ben.world, "relation": list(edge), "source": name, "by": "Mina"}, {}).get(
            "reason", "confirmed") for edge in self.EDGES]

    def test_a_corrected_text_under_the_old_name_and_the_way_out(self):
        """This needs no other program. Each relation that is read again has two contents: the same words from two texts."""
        self.rule()
        self.assertEqual(self.ben.ask("Ava", "Cleo")["relation"], "niece")
        self.assertEqual(self.read("west", "The corrected text."), ("conflict", "conflict"))
        self.assertEqual((self.ben.ask("Ava", "Cleo")["status"], self.confirm("west")), ("missing", ["disputed"] * 2))
        self.ben.direct("withdraw", story="west", by="Ben")            # The old text falls. The new reading is left, as a proposal.
        self.assertEqual(self.ben.ask("Ava", "Cleo")["status"], "missing")
        self.assertEqual(self.confirm("west"), ["confirmed"] * 2)
        self.ben.teach("Nima", "west")
        self.assertEqual(self.ben.ask("Ava", "Cleo")["relation"], "niece")
        with World(self.ben.world) as w:                               # It has an origin of its own, so it can be withdrawn too.
            self.assertFalse([r for r in w.project(v3.OWNER, v3.GRAPH_SCOPE)["records"] if "head" in r["payload"] and not w.bound_to(r["key"])])
        self.ben.direct("withdraw", story="west", by="Ben")
        self.assertEqual((self.ben.ask("Ava", "Cleo")["status"], self.confirm("west")), ("missing", ["source_withdrawn"] * 2))

    def test_two_files_from_one_sender_with_one_number_and_the_way_out(self):
        """An earlier version of ``share`` could give a corrected rule the number of the wrong one."""
        folder = Path(self.ben.world).parent
        alice = people.Brain(self, folder, "alice")
        alice.tell("north")
        alice.teach("Omid", "north")
        good = alice.share()
        for name, order in (("one", 1), ("two", -1)):
            ben = people.Brain(self, folder, name)
            for content in [good, people.sealed(good, rule=["mother", "sister", "aunt"])][::order]:
                ben.receive(content, "alice")
            out = ben.ask()
            self.assertEqual(out["status"], "missing")
            if order == 1:                                             # Only the rule that came first is named.
                self.assertEqual([(view["names"], view["reason"]) for view in out["on_hold"]], [(["brother daughter niece"], REASON)])
            ben.receive(alice.take_back(), "alice")
            self.assertEqual(ben.ask()["status"], "missing")
            ben.receive(alice.share(), "alice")
            self.assertEqual(ben.answer()[:2], ("answered", "niece"))

    def test_a_corrected_text_under_a_new_name(self):
        """The simple way: nothing is disputed, and the old name can be withdrawn. Also if nobody confirmed it before."""
        for confirmed in (True, False):
            if confirmed:
                self.ben.tell("east")
            else:
                self.read("east2", "Never confirmed.")
            old, new = ("east", "east3") if confirmed else ("east2", "east4")
            text = "Corrected " + new
            self.assertEqual(self.read(old, text), ("conflict", "conflict"))
            self.ben.direct("withdraw", story=old, by="Ben")
            self.assertEqual(self.read(new, text), ("imported", "imported"))
            self.assertEqual(self.confirm(new), ["confirmed"] * 2)


if __name__ == "__main__":
    unittest.main()
