# SPDX-License-Identifier: MIT
"""What was made from a record that was taken back waits, and an early withdrawal is remembered (T53).

Alice sends a story, and Dana reads a relation in it. Ben makes a record of his own from Dana's
reading. If Dana takes her reading back, because she misread the story, Ben's record must no longer
count. It is not deleted: it is on hold with a reason. ``every_order`` opens the journal again for
every step. People and stories are invented. Nothing here runs or measures ERGT.
"""
from itertools import permutations
import json
from pathlib import Path
import sqlite3
import sys
import unittest
from unittest import mock

from applications.cli import v3
from core.orchestration.world import CONTRADICTED_SCHEMA, HELD_SCHEMA, ROOTED_SCHEMA, SUPPLIED_SCHEMA, TRACED_SCHEMA, Key, World
sys.path.insert(0, str(Path(__file__).parent))
import test_copies_on_hold as base  # noqa: E402
import test_shared_rule as people  # noqa: E402

ME, SCOPE = base.ME, base.SCOPE
by_name, held, release, revoke, states, supply, then = (getattr(base, n) for n in (
    "by_name", "held", "release", "revoke", "states", "supply", "then"))
REASON = "made from a record that was taken back"
READ = {"head": "Ava", "relation": "sister", "tail": "Ben"}
TURNED = {"head": "Ben", "relation": "brother", "tail": "Ava"}


def made(by, payload, *sources, name="relation", kind="observation", state="supported", revision=1):
    """A record that somebody made from others. sources: (store, record)."""
    keys = [Key(ME, store, "invented/1", record, 1) for store, record in sources]
    return lambda w: w.admit_evidence(
        Key(ME, "reader:" + by, "invented/1", name, revision), kind, SCOPE, payload,
        {"provider": "reader", **({"supplier": by} if by != "me" else {})}, state, upstream=keys).outcome


def take_back(who, name="relation", by=True, revision=1):
    return lambda w: w.withdraw(ME, "reader:" + who, f"reader:{who}/{name}", revision, by=who if by else None)


STORY, DANA, BEN = ("peer:alice", "story"), ("reader:dana", "relation"), ("reader:ben", "relation")
tell = supply("alice", "A")
read, back = made("dana", READ, STORY), take_back("dana")
turn = made("ben", TURNED, DANA)


def look(w):
    """({record: state}, {record: (reason, who took what back)}) of what is shown."""
    why = {"/".join(json.loads(r["key"])[1:4:2]): (r["reason"], [
        ("/".join(json.loads(m["record"])[1:4:2]), m["taken_back_by"]) for m in r["made_from"]])
        for r in w.project(ME, SCOPE)["records"] if "reason" in r}
    return states(w), why


class MadeFromTakenBack(unittest.TestCase):
    setUp, run_steps, every_order, schema = (getattr(base.CopiesInTheJournal, name) for name in (
        "setUp", "run_steps", "every_order", "schema"))

    # The case of the task ---------------------------------------------------------------------
    def test_ben_built_on_a_misreading_and_his_record_waits_with_the_reason(self):
        found = self.every_order(tell, read, turn, back, look=look)
        self.assertEqual(found, ({"peer:alice/story": "supported", "reader:ben/relation": "on_hold"},
                                 {"reader:ben/relation": (REASON, [("reader:dana/relation", ["dana"])])}))
        self.assertEqual(self.run_steps(tell, read, turn, look=look)[0]["reader:ben/relation"], "supported")

    def test_it_counts_again_when_ben_reads_the_text_himself(self):
        """His own reading says the same about the same story, so his other record has something to rest on."""
        own = made("ben", READ, STORY, name="own reading")
        found = self.every_order(tell, read, turn, back, own, look=look)
        self.assertEqual(found, ({"peer:alice/story": "supported", "reader:ben/own reading": "supported",
                                  "reader:ben/relation": "supported"}, {}))

    def test_it_counts_again_when_another_record_that_stands_supports_it(self):
        eve = made("eve", READ, STORY)
        self.assertEqual(self.every_order(tell, read, turn, back, eve, look=look)[0]["reader:ben/relation"], "supported")
        self.assertEqual(self.run_steps(tell, read, turn, back, eve, take_back("eve"), look=look)[0]["reader:ben/relation"],
                         "on_hold")
        for other in (made("eve", {**READ, "relation": "aunt"}, STORY), made("eve", READ, ("peer:bob", "story"))):
            found = self.run_steps(tell, supply("bob", "B", "Another story."), read, turn, back, other, look=look)
            self.assertEqual(found[0]["reader:ben/relation"], "on_hold")   # It says something else, or about another story.
        for state in ("proposed", "disputed"):
            found = self.run_steps(tell, read, turn, back, made("eve", READ, STORY, state=state), look=look)
            self.assertEqual(found[0]["reader:ben/relation"], "on_hold")

    def test_everything_further_on_waits_too(self):
        second = made("eve", {"said": "Ava has a brother"}, BEN, name="second")
        lesson = made("me", {"rule": "from Ben"}, BEN, name="lesson", kind="lesson")
        both = made("eve", {"said": "Both"}, STORY, DANA, name="both")
        found, why = self.run_steps(tell, read, turn, second, lesson, both, back, look=look)
        self.assertEqual({name for name, state in found.items() if state == "on_hold"},
                         {"reader:ben/relation", "reader:eve/second", "reader:me/lesson", "reader:eve/both"})
        self.assertEqual({tuple(who) for _, ((_, who),) in why.values()}, {("dana",)})     # Each names the first cause.
        self.assertEqual(self.every_order(tell, read, turn, second, back, look=look)[0]["reader:eve/second"], "on_hold")

    def test_a_chain_of_any_length_can_be_taken_back_and_comes_back(self):
        """Longer than Python lets a function call itself. The withdrawal must not fail there and leave all of it standing."""
        with World(":memory:") as w:
            tell(w), read(w)
            before = DANA
            for i in range(1200):
                made("ben", {"step": i}, before, name=f"r{i}")(w)
                before = ("reader:ben", f"r{i}")
            self.assertEqual(back(w).status, "withdrawn")
            self.assertEqual(made("ben", {"step": 1200}, before, name="r1200")(w), "on_hold")       # It arrives afterwards.
            found, why = look(w)
            self.assertEqual((found.pop("peer:alice/story"), set(found.values()), len(why)), ("supported", {"on_hold"}, 1201))
            self.assertEqual({str(reason) for reason in why.values()}, {str((REASON, [("reader:dana/relation", ["dana"])]))})
            made("eve", READ, STORY)(w)
            self.assertEqual(look(w)[1], {})

    def test_a_record_that_was_taken_back_stays_so_when_its_own_source_is_replaced(self):
        """Eve takes hers back, and Cleo says the same. Dana took back what she had made from Eve's, so Ben's waits."""
        steps = (tell, made("eve", READ, STORY), made("dana", TURNED, ("reader:eve", "relation")),
                 made("ben", {"said": "Ben has a sister"}, DANA), take_back("eve"), made("cleo", READ, STORY))
        self.assertEqual(self.run_steps(*steps, look=look)[0]["reader:ben/relation"], "supported")
        found, why = self.run_steps(*steps, back, look=look)
        self.assertEqual((found["reader:ben/relation"], why),
                         ("on_hold", {"reader:ben/relation": (REASON, [("reader:dana/relation", ["dana"])])}))

    def test_a_circle_supports_nothing(self):
        """Eve says the same as Dana, but she has it from Ben, who has it from Dana."""
        circle = made("eve", READ, BEN)
        found, _ = self.every_order(tell, read, turn, circle, back, look=look)
        self.assertEqual((found["reader:ben/relation"], found["reader:eve/relation"]), ("on_hold", "on_hold"))

    # What does not change -----------------------------------------------------------------------
    def test_only_a_takeback_of_the_reading_itself_does_this(self):
        everything = self.run_steps(tell, read, turn, look=look)
        for step in (lambda w: base.CopiesInTheJournal.assertRaises(self, base.WithdrawalRefused, w.withdraw, ME, "reader:dana",
                                                                   "reader:dana/relation", 1, by="mallory"),
                     take_back("eve")):
            self.assertEqual(self.run_steps(tell, read, turn, step, look=look), everything)
        for by in (None, "dana"):                                           # Only the name goes, and not what it says.
            found = self.run_steps(tell, read, turn, lambda w: w.remove_alias(ME, "reader:dana", "reader:dana/relation", 1, by=by),
                                   look=look)
            self.assertEqual(found, ({k: s for k, s in everything[0].items() if k != "reader:dana/relation"}, {}))

    def test_a_source_that_somebody_else_supplies_too_still_stands(self):
        """Dana also sent the story. What was made from her copy rests on the story, and Alice still stands behind it."""
        steps = [tell, supply("dana", "A"), made("ben", READ, ("peer:dana", "story")), by_name("dana", by="dana")]
        self.assertEqual(self.every_order(*steps, look=look),
                         ({"peer:alice/story": "supported", "reader:ben/relation": "supported"}, {}))
        self.assertEqual(self.run_steps(*steps, by_name("alice", by="alice"), look=look), ({}, {}))

    def test_the_owner_takes_a_reading_back(self):
        found = self.every_order(tell, read, turn, look=then(take_back("dana", by=False), look))
        self.assertEqual(found[1], {"reader:ben/relation": (REASON, [("reader:dana/relation", [None])])})

    def test_a_record_of_the_owner_waits_too_and_the_owner_has_a_way_out(self):
        """A participant's withdrawal reaches what the owner built on it, and nothing else of the owner."""
        mine, own = made("me", TURNED, DANA), ("reader:me/relation", "reader:me/own reading")
        found = self.every_order(tell, read, mine, made("me", TURNED, STORY, name="own reading"), back, look=look)
        self.assertEqual(([found[0][name] for name in own], list(found[1])), (["on_hold", "supported"], [own[0]]))
        found = self.every_order(tell, read, mine, made("me", READ, STORY, name="own reading"), back, look=look)
        self.assertEqual(([found[0][name] for name in own], found[1]), (["supported", "supported"], {}))

    def test_a_disputed_record_stays_disputed(self):
        """It did not count before either, and the dispute is what a person has to settle first."""
        self.assertEqual(self.every_order(tell, read, made("ben", TURNED, DANA, state="disputed"), back, look=look),
                         ({"peer:alice/story": "supported", "reader:ben/relation": "disputed"}, {}))

    def test_a_later_revision_is_taken_back_only_when_it_is_meant(self):
        """A withdrawal goes up to one revision. A second one that names less does not undo it."""
        second = made("dana", {**READ, "relation": "aunt"}, STORY, revision=2)

        def from_second(w):
            return w.admit_evidence(Key(ME, "reader:ben", "invented/1", "relation", 1), "observation", SCOPE, TURNED,
                                    {"provider": "reader", "supplier": "ben"}, "supported",
                                    upstream=[Key(ME, "reader:dana", "invented/1", "relation", 2)])
        for by in (True, False):                                             # Dana, and the owner.
            first, both = (take_back("dana", by=by, revision=n) for n in (1, 2))
            for steps, state in (((first,), "supported"), ((both,), "on_hold"), ((both, first), "on_hold"), ((first, both), "on_hold")):
                found = self.run_steps(tell, second, from_second, *steps, look=look)
                self.assertEqual(found[0]["reader:ben/relation"], state)

    # Files ----------------------------------------------------------------------------------------
    def test_only_a_record_made_from_a_taken_back_one_changes_the_file_format(self):
        for steps, expected in (((tell, read, turn), ROOTED_SCHEMA), ((tell, read, back), SUPPLIED_SCHEMA),
                                ((tell, read, back, made("ben", READ, STORY)), SUPPLIED_SCHEMA),
                                ((tell, read, turn, back), TRACED_SCHEMA), ((tell, read, back, turn), TRACED_SCHEMA),
                                ((back, turn, read, tell), TRACED_SCHEMA), ((tell, supply("eve", "B"), revoke("A")), HELD_SCHEMA)):
            self.assertEqual(self.run_steps(*steps, look=self.schema), expected)

    def test_no_way_to_a_hold_leaves_the_old_file_format(self):
        """Eve says the same as Dana, so Ben's record never waits. Then hers falls, in one of many ways. An older
        program knows nothing about Ben's sources and would count his record. So the format changes before that."""
        eve, aunt = made("eve", READ, STORY), {**READ, "relation": "aunt"}

        def admit(w):
            return w.admit(Key(ME, "reader:eve", "invented/1", "relation", 2), "observation", SCOPE, aunt,
                           {"provider": "reader", "supplier": "eve"}, "supported")
        steps = (tell, read, eve, turn, back)
        self.assertEqual(self.run_steps(*steps, look=lambda w: (self.schema(w), look(w)[1])), (TRACED_SCHEMA, {}))
        second = made("eve", aunt, STORY)                                          # Two contents need a newer format.
        for falls in (take_back("eve"), take_back("eve", by=False), second, made("eve", aunt, STORY, revision=2),
                      admit, lambda w: w.remove_alias(ME, "reader:eve", "reader:eve/relation", 1)):
            self.assertEqual(self.run_steps(*steps, falls, look=lambda w: (self.schema(w), states(w)["reader:ben/relation"])),
                             (CONTRADICTED_SCHEMA if falls is second else TRACED_SCHEMA, "on_hold"))
        for order in permutations((read, eve, turn, back)):                       # The same format in every order.
            self.assertEqual(self.run_steps(tell, *order, look=self.schema), TRACED_SCHEMA)

    def test_a_record_that_has_nothing_to_do_with_it_costs_no_look_at_the_whole_journal(self):
        """Counted and not timed. Only a record that was made from one in doubt needs that look."""
        with World(":memory:") as w:
            for step in (tell, read, turn, back):
                step(w)
            with mock.patch.object(World, "project", autospec=True, side_effect=World.project) as whole:
                for i in range(5):
                    supply("bob", f"B{i}", f"Story {i}", name=f"s{i}")(w)
                    self.assertEqual(made("eve", {"n": i}, ("peer:bob", f"s{i}"), name=f"r{i}")(w), "imported")
                self.assertEqual(made("eve", READ, STORY)(w), "imported")          # Even if Ben's counts again.
                self.assertEqual(whole.call_count, 0)
                take_back("eve")(w)
                before = whole.call_count
                self.assertEqual(made("cleo", {"said": "more"}, BEN)(w), "on_hold")
                self.assertEqual(whole.call_count - before, 1)

    def test_copies_on_hold_and_releases_work_in_a_file_of_the_new_format(self):
        steps = (tell, read, turn, back, supply("mallory", "B"), by_name("alice", by="alice"))
        self.assertEqual(self.run_steps(*steps, look=lambda w: (self.schema(w), states(w)["peer:mallory/story"], held(w))),
                         ("novoxpert.world.v5", "on_hold", {"B": {"A": ["alice"]}}))
        self.assertEqual(self.run_steps(*steps, release("B"), look=lambda w: (self.schema(w), states(w), held(w))),
                         ("novoxpert.world.v5", {"peer:mallory/story": "supported"}, {}))

    def test_a_record_from_an_older_program_does_not_say_what_it_was_made_from(self):
        path = self.folder / "old.sqlite3"
        with World(path) as w:
            for step in (tell, read, turn):
                step(w)
        db = sqlite3.connect(path)
        with db:
            db.execute("DROP TABLE IF EXISTS made_from")
        db.close()
        with World(path) as w:
            back(w)
            self.assertEqual(look(w), ({"peer:alice/story": "supported", "reader:ben/relation": "supported"}, {}))

    def test_the_answer_of_admission_says_that_it_waits(self):
        with World(":memory:") as w:
            self.assertEqual([step(w) for step in (tell, read)], ["imported", "imported"])
            back(w)
            self.assertEqual(turn(w), "on_hold")
            self.assertEqual(supply("bob", "B", "Another story.")(w), "imported")    # It has nothing to do with it.
            self.assertEqual(made("eve", READ, STORY)(w), "imported")
            self.assertEqual(made("eve", TURNED, DANA, name="turned")(w), "imported")

    # The commands --------------------------------------------------------------------------------
    def test_ask_names_the_record_and_the_reason_and_suggests_no_release(self):
        ben = people.Brain(self, self.folder, "ben")
        ben.tell("west")
        ben.teach("Nima", "west")

        def store(who, name, edge, *upstream):
            with World(ben.world) as w:
                key = Key(v3.OWNER, "peer:" + who, "invented/1", name, 1)
                w.admit_evidence(key, "observation", v3.GRAPH_SCOPE, dict(zip(("head", "relation", "tail"), edge), source="sent"),
                                 {"provider": "peer", "supplier": who}, "supported", upstream=upstream)
                return key
        with World(ben.world) as w:
            source, _ = base.admit_story(w, v3.OWNER, v3.GRAPH_SCOPE, "sent", "A letter.", root="alice:1", supplier="alice")
        misread = store("dana", "one", ("Pia", "sister", "Quin"), source)
        store("ben", "two", ("Quin", "brother", "Rosa"), misread)
        store("eve", "three", ("Rosa", "daughter", "Sam"), source)
        self.assertEqual(ben.ask("Quin", "Sam")["status"], "answered")
        with World(ben.world) as w:
            w.withdraw(v3.OWNER, "peer:dana", "peer:dana/one", 1, by="dana")
        out = ben.ask("Quin", "Sam")
        self.assertEqual((out["status"], out["on_hold"]), ("missing", [{
            "record": "two", "kind": "relation", "names": ["Quin brother Rosa"], "supplied_by": ["ben"], "reason": REASON,
            "made_from": [{"record": "one", "kind": "relation", "names": ["Pia sister Quin"], "taken_back_by": ["dana"]}]}]))
        self.assertNotIn("release_after_check", out)
        self.assertNotIn("on_hold", ben.ask())                                # It does not concern this question.
        store("dana", "one again", ("Pia", "sister", "Quin"), source)
        self.assertEqual(ben.ask("Quin", "Sam")["status"], "answered")        # A record that stands says the same.
        out = ben.direct("withdraw", relation=["Pia", "sister", "Quin"], source="sent", by="Mina")
        self.assertEqual([(view["names"], view["made_from"][0]["taken_back_by"]) for view in out["on_hold"]],
                         [(["Quin brother Rosa"], ["dana"])])                 # Mina withdrew the second one.

    def test_withdraw_lists_what_waits_because_of_it(self):
        ben = people.Brain(self, self.folder, "ben")
        with World(ben.world) as w:
            (row,) = [e for e in base.relations(w, v3.OWNER, v3.GRAPH_SCOPE) if e[0] == "Kim"]
            w.admit_evidence(Key(v3.OWNER, "notes", "invented/1", "turned", 1), "observation", v3.GRAPH_SCOPE,
                             {"head": "Lee", "relation": "sister", "tail": "Kim", "source": "asked"},
                             {"provider": "local"}, "supported", upstream=[row[3]])
        out = ben.direct("withdraw", relation=list(people.FAMILY[0]), source="asked", by="Mina")
        self.assertEqual([(view["names"], view["reason"], view["made_from"][0]["taken_back_by"]) for view in out["on_hold"]],
                         [(["Lee sister Kim"], REASON, ["Mina"])])

    def test_withdrawing_a_relation_does_not_list_its_confirmation(self):
        ben = people.Brain(self, self.folder, "ben")
        self.assertNotIn("on_hold", ben.direct("withdraw", relation=list(people.FAMILY[0]), source="asked", by="Mina"))


class EarlyWithdrawal(unittest.TestCase):
    """The owner withdraws a record by its name. What was there goes with its source. What comes afterwards goes alone."""
    setUp, run_steps, every_order, schema = (getattr(base.CopiesInTheJournal, name) for name in (
        "setUp", "run_steps", "every_order", "schema"))

    def before_and_after(self, *others, look):
        """What ``look`` says if Alice's story was there when the owner withdrew it, and if it came later. Each in every order."""
        withdrawn, out = by_name("alice"), []
        for was_there in (True, False):
            seen = [self.run_steps(*order, look=look) for order in permutations((tell, withdrawn, *others))
                    if (order.index(tell) < order.index(withdrawn)) == was_there]
            self.assertTrue(all(found == seen[0] for found in seen), seen)
            out.append(seen[0])
        return out

    def test_a_copy_waits_only_for_a_source_that_was_there(self):
        found = self.before_and_after(supply("mallory", "B"), look=lambda w: (states(w), held(w)))
        self.assertEqual(found, [({"peer:mallory/story": "on_hold"}, {"B": {"A": [None]}}), ({"peer:mallory/story": "supported"}, {})])

    def test_another_record_of_the_same_origin_falls_only_with_a_source_that_was_there(self):
        found = self.before_and_after(supply("bob", "A"), made("eve", READ, ("peer:bob", "story")), look=states)
        self.assertEqual(found, [{}, {"peer:bob/story": "supported", "reader:eve/relation": "supported"}])

    def test_what_was_made_from_a_record_that_comes_too_late_is_not_shown(self):
        found = self.before_and_after(made("eve", READ, STORY), look=lambda w: (states(w), w.counts()["quarantine"]))
        self.assertEqual(found, [({}, 0), ({}, 1)])                            # It waits for a source that nobody else brings.

    def test_a_rule_on_two_sources_waits_until_somebody_else_brings_the_one_that_came_too_late(self):
        steps = supply("bob", "C", "Another story."), base.rule(["A"], ["C"])
        fine = {"peer:bob/story": "supported", "rules/rule": "supported"}
        self.assertEqual(self.before_and_after(*steps, look=states), [fine, {"peer:bob/story": "supported"}])
        self.assertEqual(self.run_steps(by_name("alice"), tell, *steps, supply("eve", "A"), look=states), {**fine, "peer:eve/story": "supported"})

    def test_a_name_that_is_only_removed_takes_no_source_with_it(self):
        def remove(w):
            w.remove_alias(ME, "peer:alice", "peer:alice/story", 1)
        found = self.every_order(tell, remove, supply("bob", "A"), supply("mallory", "B"), look=lambda w: (states(w), held(w)))
        self.assertEqual(found, ({"peer:bob/story": "supported", "peer:mallory/story": "supported"}, {}))

    def test_the_withdrawn_record_itself_never_counts(self):
        with World(":memory:") as w:
            by_name("alice")(w)
            self.assertEqual([tell(w), tell(w)], ["withdrawn", "withdrawn"])
            self.assertEqual((states(w), w.evidence(ME, SCOPE)["revoked"]), ({}, []))
            plain = Key(ME, "notes", "invented/1", "n", 1)
            w.withdraw(ME, "notes", "notes/n", 1)
            self.assertEqual(w.admit(plain, "prediction", SCOPE, {"about": "Ava"}, {"provider": "local"}).outcome, "withdrawn")
            self.assertEqual(states(w), {})
            later = supply("alice", "C", "A third story.", revision=2)        # Only what was withdrawn is blocked.
            self.assertEqual((later(w), states(w)), ("imported", {"peer:alice/story": "supported"}))

    def test_a_withdrawal_noted_by_an_older_program_blocks_the_name_only(self):
        """It did not note whether the source was meant, so nothing more is concluded."""
        path = self.folder / "old.sqlite3"
        with World(path) as w:
            by_name("alice")(w)
        db = sqlite3.connect(path)
        with db:
            db.execute("DROP TABLE IF EXISTS source_floors")
        db.close()
        with World(path) as w:
            for step in (tell, supply("mallory", "B")):
                step(w)
            self.assertEqual((states(w), held(w)), ({"peer:mallory/story": "supported"}, {}))

    def test_a_stop_before_the_end_of_the_write_changes_nothing(self):
        def stop():
            raise RuntimeError("stopped")
        with World(":memory:") as w:
            supply("mallory", "B")(w), tell(w)
            before = base.state(w), self.schema(w)
            w._before_commit = stop
            self.assertRaises(RuntimeError, by_name("alice"), w)
            w._before_commit = None
            self.assertEqual((base.state(w), self.schema(w)), before)
            by_name("alice")(w)
            self.assertEqual((states(w), self.schema(w)), ({"peer:mallory/story": "on_hold"}, HELD_SCHEMA))


if __name__ == "__main__":
    unittest.main()
