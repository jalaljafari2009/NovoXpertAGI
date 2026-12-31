# SPDX-License-Identifier: MIT
"""A rule under doubt that leads to another result stands beside the answer (T61).

``ask`` gives an answer that needs no rule under doubt. Before, it did not say when such a rule
leads somewhere else, so withdrawing a challenge could turn an answer into a conflict without a
warning. ``held_disagrees`` names these rules. Stories, people and rules are invented.
"""
from contextlib import redirect_stdout
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from adapters.readers.challenges import challenges, record_view
from adapters.readers.origins import admit_story
from applications.cli import v3
from core.orchestration import composition
from core.orchestration.composition import held_rules
from core.orchestration.world import Key, World
sys.path.insert(0, str(Path(__file__).parent))
import test_shared_rule as base  # noqa: E402

SCOPE, COUSIN, NIECE = v3.GRAPH_SCOPE, base.COUSIN, base.NIECE
ASKED = ("Kim", "Mona")
FAMILY = [("Kim", "brother", "Lee"), ("Lee", "daughter", "Mona")]
FRIENDS = [("Kim", "friend", "Nora"), ("Nora", "friend", "Mona")]
LONG = [("Kim", "guest", "Olga"), ("Olga", "host", "Pavel"), ("Pavel", "guest", "Mona")]
STRANGER, FIRST, SECOND = ["friend", "friend", "stranger"], ["guest", "host", "visitor"], ["visitor", "guest", "colleague"]


def supply(w, story, edges=()):
    """One story with its relations, all supported."""
    source, _ = admit_story(w, v3.OWNER, SCOPE, story, "Text of " + story, root="text:" + story, supplier="mina")
    for i, (head, relation, tail) in enumerate(edges):
        w.admit_evidence(Key(v3.OWNER, "peer:mina", "invented/1", f"{story}-{i}", 1), "observation", SCOPE,
                         {"head": head, "relation": relation, "tail": tail, "source": story}, {"provider": "peer", "supplier": "mina"},
                         "supported", upstream=[source])


def ask(w, question=ASKED):
    return v3._ask(w, SCOPE, {"question": list(question)})


def doubted(w, rule, *others):
    """What an ``ask`` says once every challenge against these rules is withdrawn, on a copy."""
    with w.copy() as later:
        for one in (rule, *others):
            for c in challenges(later, v3.OWNER, SCOPE, one):
                out = v3._withdraw(later, SCOPE, {"challenge": list(one), "record": record_view(c)["record"], "by": "x"})
                assert out["ok"], out
        return ask(later)


class DoubtBesideAnswer(unittest.TestCase):
    def setUp(self):
        self.w = World(":memory:")
        self.addCleanup(self.w.close)
        self.stories = 0

    def new_story(self, rule):
        """A story of its own for one teaching or challenge."""
        self.stories += 1
        name = f"s{self.stories}"
        supply(self.w, name, [(f"{name}a", rule[0], f"{name}b"), (f"{name}b", rule[1], f"{name}c")])
        return name

    def say(self, what, rule, *people):
        for by in people:
            out = what(self.w, SCOPE, {"rule": list(rule), "by": by, "story": self.new_story(rule)})
            self.assertTrue(out["ok"], out)

    def teach(self, rule, *people):
        self.say(v3._teach, rule, *people)

    def challenge(self, rule, *people):
        self.say(v3._challenge, rule, *people)

    def named(self, out):
        """[(rule, the others that it needs)]"""
        return [(d["rule"], d.get("only_with", [])) for d in out.get("held_disagrees", ())]

    def both_paths(self):
        supply(self.w, "asked", FAMILY)
        supply(self.w, "more", FRIENDS)
        self.teach(NIECE, "Nima")
        self.teach(STRANGER, "Omid")

    # The case of the task ------------------------------------------------------------------------
    def test_a_doubt_on_another_path_is_named_and_the_answer_stays(self):
        self.both_paths()
        self.assertEqual(ask(self.w)["status"], "conflict")
        self.challenge(NIECE, "Reza")
        out = ask(self.w)
        self.assertEqual((out["status"], out["relation"], "held" in out), ("answered", "stranger", False))
        (view,) = out["held_disagrees"]
        self.assertEqual(view, v3._rule_views(self.w, SCOPE, NIECE[:2])["niece"])           # The form of ``held``.
        self.assertEqual((view["rule"], view["held"], [c["by"] for c in view["challenged_by"]]), (NIECE, True, ["Reza"]))
        self.assertEqual(doubted(self.w, NIECE)["status"], "conflict")
        self.assertNotIn("held_disagrees", doubted(self.w, NIECE))

    def test_a_confirmed_rule_that_was_refuted_is_named_too(self):
        self.both_paths()
        self.teach(NIECE, "Sara")
        self.challenge(NIECE, "Reza")
        self.assertEqual((ask(self.w)["status"], self.named(ask(self.w))), ("conflict", []))        # One challenge is no doubt here.
        self.challenge(NIECE, "Vera")
        self.assertEqual((ask(self.w)["relation"], self.named(ask(self.w))), ("stranger", [(NIECE, [])]))

    def under_doubt(self, *rules):
        for rule in rules:
            self.teach(rule, "Nima")
            self.challenge(rule, "Reza")

    def test_rules_that_lead_there_only_together_are_named_with_each_other(self):
        supply(self.w, "more", FRIENDS)
        supply(self.w, "long", LONG)
        self.teach(STRANGER, "Omid")
        self.under_doubt(FIRST, SECOND)
        both = [(FIRST, [SECOND]), (SECOND, [FIRST])]
        self.assertEqual(self.named(ask(self.w)), both)
        self.assertEqual([doubted(self.w, *some)["status"] for some in ((FIRST,), (SECOND,), (FIRST, SECOND))], ["answered", "answered", "conflict"])
        self.under_doubt(["host", "guest", "nobody"], ["aunt", "aunt", "x"])      # One more on this path, and one that is nowhere.
        self.assertEqual(self.named(ask(self.w)), both)
        with mock.patch("core.orchestration.composition.MAX_TOGETHER", 1):                # The limit that the page names.
            self.assertEqual(self.named(ask(self.w)), [])
        with mock.patch("core.orchestration.composition.MAX_TOGETHER", 3):                # Only rules on a path count for it.
            self.assertEqual(self.named(ask(self.w)), both)
            supply(self.w, "nowhere", [("Kim", "a", "D"), ("D", "b", "E"), ("E", "c", "Mona")])
            self.under_doubt(["a", "b", "ab"])                                            # Here no rule leads on to Mona.
            self.assertEqual(self.named(ask(self.w)), both)

    def test_three_rules_together(self):
        supply(self.w, "more", FRIENDS)
        supply(self.w, "longer", [("Kim", "a", "X"), ("X", "b", "Y"), ("Y", "c", "Z"), ("Z", "d", "Mona")])
        self.teach(STRANGER, "Omid")
        rules = ["a", "b", "ab"], ["ab", "c", "abc"], ["abc", "d", "abcd"]
        self.under_doubt(*rules)
        self.assertEqual(self.named(ask(self.w)), [(rule, [other for other in rules if other != rule]) for rule in rules])

    def test_the_answer_rests_on_a_confirmed_rule_with_a_rival(self):
        """The rival is outweighed. The rule under doubt on the other path is not."""
        supply(self.w, "asked", FAMILY)
        supply(self.w, "more", FRIENDS)
        self.teach(NIECE, "Nima", "Sara")
        self.teach(COUSIN, "Omid")
        self.under_doubt(STRANGER)
        self.assertEqual((ask(self.w)["relation"], self.named(ask(self.w))), ("niece", [(STRANGER, [])]))

    def test_a_refuted_rival_that_leads_nowhere_is_named(self):
        """Both rules of this pair were confirmed. Once the challenges are withdrawn, neither outweighs the other."""
        supply(self.w, "long", LONG)
        rival = [*FIRST[:2], "nobody"]
        self.teach(SECOND, "Omid")
        self.teach(FIRST, "Nima", "Sara")
        self.teach(rival, "Dan", "Eve")
        self.challenge(rival, "Reza", "Vera")
        self.assertEqual((ask(self.w)["relation"], self.named(ask(self.w)), doubted(self.w, rival)["status"]),
                         ("colleague", [(rival, [])], "conflict"))

    # What is not named ---------------------------------------------------------------------------
    def test_a_doubt_about_the_same_result_is_not_named(self):
        supply(self.w, "asked", FAMILY)
        supply(self.w, "more", FRIENDS)
        self.teach(NIECE, "Nima")
        self.teach([*STRANGER[:2], "niece"], "Vera")
        self.challenge(NIECE, "Reza")
        self.assertEqual((ask(self.w)["relation"], self.named(ask(self.w)), doubted(self.w, NIECE)["relation"]), ("niece", [], "niece"))

    def test_a_doubt_that_concerns_another_question_is_not_named(self):
        self.both_paths()
        self.teach(["aunt", "aunt", "x"], "Sara")
        self.challenge(["aunt", "aunt", "x"], "Reza")
        self.assertEqual(ask(self.w)["status"], "conflict")
        self.challenge(STRANGER, "Vera")
        self.assertEqual((ask(self.w)["relation"], self.named(ask(self.w))), ("niece", [(STRANGER, [])]))

    def test_a_rival_that_would_not_win_is_not_named(self):
        """Two independent teachings outweigh a provisional result for the same pair, with a challenge or without."""
        supply(self.w, "asked", FAMILY)
        self.teach(NIECE, "Nima", "Sara")
        self.teach(COUSIN, "Omid")
        self.challenge(COUSIN, "Reza")
        self.assertEqual((ask(self.w)["relation"], self.named(ask(self.w)), doubted(self.w, COUSIN)["relation"]), ("niece", [], "niece"))

    def test_a_doubt_that_changes_an_answer_from_a_file_without_a_conflict_is_not_named(self):
        """A rule of the owner comes before one from a file. So ``held`` names it, and no conflict is promised."""
        with TemporaryDirectory() as folder:
            alice, ben = base.Brain(self, Path(folder), "alice"), base.Brain(self, Path(folder), "ben")
            alice.tell("north", FRIENDS)
            alice.teach("Omid", "north", STRANGER)
            ben.tell("more", FRIENDS)
            for story in ("west", "east"):
                ben.tell(story)
            ben.teach("Nima", "west")
            ben.receive(alice.share(STRANGER), "alice")
            ben.direct("challenge", rule=NIECE, by="Reza", story="east")
            out = ben.ask()
            self.assertEqual((out["status"], out["relation"], [rule["rule"] for rule in out["held"]], "held_disagrees" in out),
                             ("answered", "stranger", [NIECE], False))
            with World(ben.world) as w:
                later = doubted(w, NIECE)
            self.assertEqual((later["status"], later["relation"], "held" in later), ("answered", "niece", False))

    def test_it_stands_only_beside_an_answer(self):
        self.both_paths()
        self.challenge(NIECE, "Reza")
        self.challenge(STRANGER, "Reza")
        self.assertEqual([(out["status"], "held_disagrees" in out) for out in (ask(self.w), ask(self.w, ("Kim", "Nobody")))],
                         [("conflict", False), ("missing", False)])

    # In general ----------------------------------------------------------------------------------
    def test_the_command_prints_it_and_ends_as_before(self):
        self.both_paths()
        self.challenge(NIECE, "Reza")
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "w.sqlite3")
            with World(path) as file:
                self.w._db.backup(file._db)

            def run():
                printed = StringIO()
                with redirect_stdout(printed):
                    code = v3.main(["ask", "--world", path, "--question", *ASKED])
                return code, json.loads(printed.getvalue())
            code, out = run()
            with mock.patch("core.orchestration.composition.doubts_against", return_value=[]):
                before = run()
            self.assertEqual([d["rule"] for d in out.pop("held_disagrees")], [NIECE])
            self.assertEqual((code, out), before)

    def test_pursue_shows_it_when_the_goal_is_reached(self):
        self.both_paths()
        self.challenge(NIECE, "Reza")
        request = {"question": list(ASKED), "budget": 3}
        out = v3._pursue(self.w, SCOPE, request)
        self.assertEqual((out["status"], out["relation"], self.named(out)), ("done", "stranger", [(NIECE, [])]))
        self.assertEqual(out["held_disagrees"], ask(self.w)["held_disagrees"])
        with self.w.copy() as other:                          # What is stored is the same with and without the field.
            with mock.patch("core.orchestration.composition.doubts_against", return_value=[]):
                self.assertEqual(v3._pursue(other, SCOPE, request), {k: v for k, v in out.items() if k != "held_disagrees"})
            self.assertEqual(other.project(v3.OWNER, SCOPE), self.w.project(v3.OWNER, SCOPE))

    # What it costs. Counted and not timed ----------------------------------------------------------
    def test_more_rules_do_not_read_the_journal_more_often(self):
        supply(self.w, "more", FRIENDS)
        self.teach(STRANGER, "Omid")
        reads = []
        for i in range(4):
            supply(self.w, f"way-{i}", [("Kim", f"r{i}", f"P{i}"), (f"P{i}", "guest", "Mona")])
            self.under_doubt([f"r{i}", "guest", "visitor"])
            with mock.patch.object(World, "project", autospec=True, side_effect=World.project) as read:
                self.assertEqual(len(ask(self.w)["held_disagrees"]), i + 1)
            reads.append(read.call_count)
        self.assertEqual(reads, reads[:1] * 4)

    def test_many_paths_with_the_same_relations_are_decided_as_one(self):
        self.both_paths()
        supply(self.w, "many", [edge for i in range(20) for edge in (("Kim", "brother", f"P{i}"), (f"P{i}", "daughter", "Mona"))])
        self.challenge(NIECE, "Reza")
        with mock.patch.object(composition, "settled_answer", side_effect=composition.settled_answer) as decided:
            self.assertEqual(self.named(ask(self.w)), [(NIECE, [])])
        self.assertEqual([len(call.args[0]) for call in decided.call_args_list][1:], [4, 4])    # After the answer itself.

    def random_graph(self, rng):
        """Two or three paths from Kim to Mona, the rules that they need, some rivals and some challenges."""
        rules, edges = [], []
        for n in range(rng.choice((2, 2, 3))):
            a, b, c = rng.sample("pqrs", 3)
            if rng.random() < .5:
                edges += [("Kim", a, f"A{n}"), (f"A{n}", b, "Mona")]
                rules += [(a, b)]
            else:
                edges += [("Kim", a, f"A{n}"), (f"A{n}", b, f"B{n}"), (f"B{n}", c, "Mona")]
                rules += [(a, b, "m"), ("m", c)] if rng.random() < .7 else [(b, c, "m"), (a, "m")]
        supply(self.w, "asked", edges)
        rules = [[*rule, rng.choice("xxy")][:3] for rule in rules]
        rules += [[*rng.choice(rules)[:2], rng.choice("xym")] for _ in range(rng.choice((0, 0, 1)))]
        for i, rule in enumerate(map(list, sorted({tuple(rule) for rule in rules}))):
            for what, people in ((v3._teach, ("Nima", "Sara")[:rng.choice((1, 1, 2))]), (v3._challenge, ("Reza", "Vera")[:rng.choice((0, 1, 1, 2))])):
                for by in people:                    # Another result for a pair is stored only if it comes from somebody else.
                    out = what(self.w, SCOPE, {"rule": rule, "by": f"{by} {rule[2]}", "reference": f"{by} on {i}"})
                    self.assertTrue(out["ok"], out)

    def test_random_small_graphs(self):
        """For every set of rules under doubt, all their challenges are really withdrawn, and ``ask`` is asked again."""
        self.check_random_graphs(range(90))

    def check_random_graphs(self, seeds, enough=2):
        seen = {"alone": 0, "together": 0, "nothing": 0, "no answer": 0}
        for seed in seeds:
            with World(":memory:") as self.w:
                self.random_graph(random.Random(seed))
                out = ask(self.w)
                if out["status"] != "answered":
                    self.assertNotIn("held_disagrees", out)
                    seen["no answer"] += 1
                    continue
                with mock.patch("core.orchestration.composition.doubts_against", return_value=[]):
                    self.assertEqual({k: v for k, v in out.items() if k != "held_disagrees"}, ask(self.w))
                under = sorted((*pair, result) for pair, results in held_rules(self.w, v3.OWNER, SCOPE).items() for result in results)
                smallest = []
                for some in (set(some) for size in range(1, len(under) + 1) for some in combinations(under, size)):
                    if not any(known <= some for known in smallest):
                        now = doubted(self.w, *some)
                        if now["status"] == "conflict":
                            smallest.append(some)
                        else:                                # The answer does not turn into another one without a word either.
                            self.assertEqual((now["status"], now["relation"]), ("answered", out["relation"]), (seed, some))
                named = {tuple(rule): {tuple(rule), *map(tuple, others)} for rule, others in self.named(out)}
                self.assertEqual(set(named), set().union(*smallest), seed)
                self.assertTrue(all(together in smallest for together in named.values()), (seed, named, smallest))
                seen["nothing" if not named else "alone" if any(len(t) == 1 for t in named.values()) else "together"] += 1
        self.assertGreaterEqual(min(seen.values()), enough, seen)
        return seen


if __name__ == "__main__":
    unittest.main()
