# SPDX-License-Identifier: MIT
"""Two different contents under one record name are disputed, whatever came first (T54).

Dana sends two different readings of one story under one name. If both came before the story,
the journal used to keep one of them as ``supported`` and forgot the other one. ``every_order``
plays every order in memory, and two of them with a restart after each step. People and stories
are invented. Nothing here runs or measures ERGT.
"""
from itertools import permutations
import json
from pathlib import Path
import random
import sys
import unittest

from applications.cli.v3 import GRAPH_SCOPE, OWNER
from core.orchestration.composition import RECEIVED
from core.orchestration.world import Key, World
sys.path.insert(0, str(Path(__file__).parent))
import test_made_from_taken_back as made_from  # noqa: E402
import test_shared_rule as people  # noqa: E402

ME, SCOPE = made_from.ME, made_from.SCOPE
BEN, DANA, STORY = made_from.BEN, made_from.DANA, made_from.STORY
made, states, supply, take_back, then = made_from.made, made_from.states, made_from.supply, made_from.take_back, made_from.then
SAYS = [{"head": "Ava", "relation": word, "tail": "Ben"} for word in ("sister", "aunt", "niece")]
OTHER = ("peer:bob", "story")
tell, tell_other = supply("alice", "A"), supply("bob", "B", "Another story.")
one, two, three = (made("dana", says, STORY) for says in SAYS)


def look(w):
    """({record: state}, the names with several contents, how many contents are kept aside)."""
    return (states(w), ["/".join(json.loads(k)[1:4:2]) for k in w.project(ME, SCOPE)["conflicts"]], w.counts()["quarantine"])


class TwoContents(unittest.TestCase):
    setUp, run_steps = (getattr(made_from.MadeFromTakenBack, name) for name in ("setUp", "run_steps"))

    def every_order(self, *steps, look=look):
        """The one result of ``look`` in all orders.

        Orders that begin alike share these steps. The given order and the reverse one, in which the source comes
        last, also run in a file that is closed and opened again after every step.
        """
        found = {json.dumps(self.run_steps(*order, look=look)): order for order in (steps, steps[::-1])}

        def go_on(w, left, order):
            if not left:
                found.setdefault(json.dumps(look(w)), order)
            for i, step in enumerate(left):
                with w.copy() as later:
                    step(later)
                    go_on(later, left[:i] + left[i + 1:], (*order, step))
        with World(":memory:") as w:
            go_on(w, steps, ())
        self.assertEqual(len(found), 1, list(found))
        return json.loads(next(iter(found)))

    def disputed(self, aside=1, **more):
        return [{"peer:alice/story": "supported", "reader:dana/relation": "disputed", **more}, ["reader:dana/relation"], aside]

    # The cases of the task ----------------------------------------------------------------------
    def test_two_contents_are_disputed_whether_they_come_before_or_after_their_source(self):
        for order in ((one, two, tell), (two, one, tell), (one, tell, two), (two, tell, one), (tell, one, two), (tell, two, one)):
            self.assertEqual(list(self.run_steps(*order, look=look)), self.disputed())

    def test_three_contents(self):
        self.assertEqual(self.every_order(tell, one, two, three), self.disputed(aside=2))

    def test_the_same_content_twice_is_no_conflict(self):
        self.assertEqual(self.every_order(tell, one, one),
                         [{"peer:alice/story": "supported", "reader:dana/relation": "supported"}, [], 0])
        self.assertEqual(self.every_order(tell, one, one, two), self.disputed())

    def test_the_source_of_one_content_comes_later_or_never(self):
        both = made("dana", SAYS[1], STORY, OTHER)
        self.assertEqual(self.every_order(tell, tell_other, one, both), self.disputed(**{"peer:bob/story": "supported"}))
        self.assertEqual(self.every_order(tell, one, both), self.disputed())

    def test_a_rule_with_two_contents_that_waits_for_its_origin(self):
        def rule(says):
            return lambda w: w.admit_evidence(Key(ME, "rules", "invented/1", "rule", 1), "lesson", SCOPE, says,
                                              {"provider": "local"}, "supported", clauses=[["A"]])
        self.assertEqual(self.every_order(tell, rule({"r": 1}), rule({"r": 2})),
                         [{"peer:alice/story": "supported", "rules/rule": "disputed"}, ["rules/rule"], 1])

    def test_the_source_comes_in_a_file_from_somebody_else(self):
        """The same through ``receive``: Dana's two records were made from a teaching that Alice sends later."""
        folder = self.folder / "people"
        folder.mkdir()
        alice, first, ben = (people.Brain(self, folder, name) for name in ("alice", "first", "ben"))
        alice.tell("north")
        alice.teach("Alice", "north")
        content = alice.share()
        first.receive(content, "alice")
        with World(first.world) as w:
            teaching = next(r["key"] for r in w.project(OWNER, GRAPH_SCOPE)["records"] if r["origin"] == RECEIVED + "alice")

        def read(says):
            with World(ben.world) as w:
                return w.admit_evidence(Key(OWNER, "reader:dana", "invented/1", "relation", 1), "observation", GRAPH_SCOPE, says,
                                        {"provider": "reader", "supplier": "dana"}, "supported", upstream=[teaching]).outcome
        self.assertEqual([read(says) for says in SAYS[:2]], ["unresolved"] * 2)
        ben.receive(content, "alice")
        with World(ben.world) as w:
            found = w.project(OWNER, GRAPH_SCOPE)
        self.assertEqual([r["state"] for r in found["records"] if r["origin"] == "reader:dana"], ["disputed"])
        self.assertEqual(len(found["conflicts"]), 1)
        self.assertEqual(ben.answer()[0], "answered")                          # Alice's rule itself is not touched.

    def test_files_with_two_contents_under_one_check(self):
        """That was right before. It stays so in every order, also with three contents and with one file twice."""
        folder = self.folder / "people"
        folder.mkdir()
        alice, empty = people.Brain(self, folder, "alice"), people.Brain(self, folder, "empty")
        alice.tell("north")
        alice.teach("Alice", "north")
        content = alice.share()
        files = [content, *(people.sealed(content, rule=rule) for rule in (people.COUSIN, people.AUNT))]
        for i, order in enumerate((*permutations(files), *permutations(files[:2]), (content, *files[:2]))):
            ben = people.Brain(self, folder, f"ben{i}", like=empty)
            for file in order:
                ben.receive(file, "alice")
            self.assertEqual(ben.answer(), people.NOTHING)
        ben = people.Brain(self, folder, "twice", like=empty)
        ben.receive(content, "alice"), ben.receive(content, "alice")
        self.assertEqual(ben.answer()[0], "answered")

    # What rests on it ---------------------------------------------------------------------------
    def test_a_disputed_record_supports_nothing(self):
        """Eve's reading was taken back. Dana says the same, but under that name she also says something else."""
        eve, ben = made("eve", SAYS[0], STORY), made("ben", {"from": "Eve"}, ("reader:eve", "relation"))
        self.assertEqual(self.every_order(tell, eve, ben, take_back("eve"), one)[0]["reader:ben/relation"], "supported")
        self.assertEqual(self.every_order(tell, eve, ben, take_back("eve"), one, two)[0],
                         self.disputed(**{"reader:ben/relation": "on_hold"})[0])

    def test_both_contents_have_to_be_said_again(self):
        """Dana takes both back. Nobody knows which one Ben used, so one of them is not enough."""
        ben = made("ben", {"from": "Dana"}, DANA)
        waits = {"peer:alice/story": "supported", "reader:ben/relation": "on_hold"}
        self.assertEqual(self.every_order(tell, one, two, ben, take_back("dana"))[0], waits)
        eve, cleo = made("eve", SAYS[0], STORY), made("cleo", SAYS[1], STORY)
        self.assertEqual(self.every_order(tell, one, two, ben, take_back("dana"), eve)[0], dict(waits, **{"reader:eve/relation": "supported"}))
        self.assertEqual(self.run_steps(tell, one, two, ben, take_back("dana"), eve, cleo, look=states)["reader:ben/relation"], "supported")

    def test_a_new_revision_settles_it(self):
        found = self.every_order(tell, one, two, made("dana", SAYS[2], STORY, revision=2))
        self.assertEqual(found, [{"peer:alice/story": "supported", "reader:dana/relation": "supported"}, ["reader:dana/relation"], 1])

    def test_the_contradiction_is_noted_also_when_the_owner_withdrew_the_name(self):
        noted = [{"peer:alice/story": "supported"}, ["reader:dana/relation"], 1]
        for back in (take_back("dana"), lambda w: w.remove_alias(ME, "reader:dana", "reader:dana/relation", 1)):
            self.assertEqual(self.every_order(tell, one, two, back), noted)
        self.assertEqual(self.every_order(tell, one, two, look=then(take_back("dana", by=False), look)), noted)
        for order in ((tell, one, two), (one, two, tell)):
            again = self.run_steps(*order, take_back("dana", by=False), look=lambda w: [one(w), two(w), look(w)[2]])
            self.assertEqual(again, ["withdrawn", "withdrawn", 1])

    def test_random_journals_end_the_same_in_every_order(self):
        """Readings of two stories and what was made from them, withdrawals, and one name that is used twice."""
        for seed in range(150):
            rng = random.Random(seed)
            names = [f"r{i}" for i in range(rng.randint(3, 7))]
            who = {name: rng.choice(("dana", "ben", "eve")) for name in names}

            def record(i, says):
                sources = [STORY, OTHER, *(("reader:" + who[n], n) for n in names[:i])]
                return made(who[names[i]], {"says": says}, *rng.sample(sources, rng.choice((1, 1, 2))), name=names[i])
            steps = [tell, tell_other, *(record(i, rng.choice("XY")) for i in range(len(names)))]
            i = rng.randrange(len(names))
            state = rng.getstate()                                              # The second content has the same sources.
            steps[2 + i] = record(i, "X")
            rng.setstate(state)
            steps.append(record(i, "Z"))
            taken = [(n, rng.random() < .7) for n in rng.sample(names, rng.randint(1, 3))]
            steps += [take_back(who[n], n) for n, by in taken if by]
            last = [take_back(who[n], n, by=False) for n, by in taken if not by]          # The owner takes back what is there.
            found = set()
            for _ in range(5):
                rng.shuffle(steps)
                with World(":memory:") as w:
                    for step in (*steps, *last):
                        step(w)
                    found.add(json.dumps([look(w), w.project(ME, SCOPE)]))
            self.assertEqual(len(found), 1, (seed, found))

    # The notes ----------------------------------------------------------------------------------
    def test_a_note_for_another_reason_does_not_hide_the_contradiction(self):
        """A program had put the second content aside by hand before it arrived."""
        def aside(w):
            w.quarantine(Key(ME, "reader:dana", "invented/1", "relation", 1), SAYS[1], "looks wrong")
        for order in ((tell, one, aside, two), (tell, aside, one, two), (aside, one, two, tell)):
            self.assertEqual(list(self.run_steps(*order, look=look))[:2], self.disputed()[:2])

    def test_repeating_the_messages_changes_nothing(self):
        def replay(w):
            before = look(w), w._db.execute("SELECT * FROM quarantine").fetchall()
            self.assertEqual(sorted(step(w) for step in (one, two)), ["already_seen", "conflict"])
            self.assertEqual(tell(w), "already_seen")
            return before, (look(w), w._db.execute("SELECT * FROM quarantine").fetchall())
        for order in permutations((tell, one, two)):
            before, after = self.run_steps(*order, look=replay)
            self.assertEqual(before, after)
            self.assertEqual(list(after[0]), self.disputed())


if __name__ == "__main__":
    unittest.main()
