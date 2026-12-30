# SPDX-License-Identifier: MIT
"""What ``ask`` says beside the answer (T52).

Three things must not stay silent: every waiting copy that concerns the question, the longer
path that was not looked at, and the doubt about a rule of one's own when a rule from a file
answers over another path. ``draft`` and ``pursue`` say the same.

Every person has a journal of their own, as in test_shared_rule.py. Stories, people and rules
are invented, and nothing here opens a connection.
"""
from itertools import combinations, permutations
import json
from pathlib import Path
import random
import shutil
import sys
import unittest
from unittest import mock

from adapters.readers.origins import admit_story
from applications.cli import v3
from core.orchestration.world import Key, World
sys.path.insert(0, str(Path(__file__).parent))
import test_shared_rule as base  # noqa: E402

ASKED, AUNT, COUSIN, NIECE, PAIR = base.ASKED, base.AUNT, base.COUSIN, base.NIECE, base.PAIR
OTHER_PATH = [("Kim", "friend", "Nora"), ("Nora", "friend", "Mona")]
STRANGER = ["friend", "friend", "stranger"]


def chain(links, first="Kim", last="Mona", word="neighbour"):
    """Relations in a row over people who occur nowhere else."""
    people = [first, *(f"{first} {i}" for i in range(1, links)), last]
    return [(a, word, b) for a, b in zip(people, people[1:])]


def both_ways(links):
    """Every link in both directions, as a journal can hold them."""
    return [edge for a, b in links for edge in ((a, "friend", b, f"{a}-{b}"), (b, "friend", a, f"{b}-{a}"))]


def family(name, children, generations=4):
    """Links from one person to children, grandchildren and so on."""
    out, now = [], [name]
    for _ in range(generations):
        new = [(parent, f"{parent}.{i}") for parent in now for i in range(children)]
        out, now = out + new, [child for _, child in new]
    return out


def steps(work, *args):
    """How many lines of composition.py run. Unlike seconds, that is the same on every computer."""
    from core.orchestration import composition
    count, before = 0, sys.gettrace()

    def line(frame, event, _):
        nonlocal count
        count += event == "line"
        return line
    sys.settrace(lambda frame, *_: line if frame.f_code.co_filename == composition.__file__ else None)
    try:
        result = work(*args)
    finally:
        sys.settrace(before)
    return result, count


class WhatAskSays(unittest.TestCase):
    setUp, brain, lesson = (getattr(base.SharedRule, name) for name in ("setUp", "brain", "lesson"))

    def file(self, sender, *checks, rule=NIECE, text="The text of north.", back=False):
        """A file as ``share`` writes it, with checks that the test can name."""
        if not hasattr(self, "sample"):
            _, self.sample = self.lesson()
        if back:
            return base.sealed(self.sample, publisher=sender, rule=rule, kind="withdrawal", teachings=None,
                               checks=sorted(c * 32 for c in checks))
        root = "text:" + base.digest(["kinship_text", text])
        return base.sealed(self.sample, publisher=sender, rule=rule,
                           teachings=[{"check": c * 32, "origins": [root]} for c in sorted(checks)])

    def waiting(self, out):
        """Who sent what waits."""
        return sorted(name for copy in out.get("on_hold", ()) for name in copy["names"])

    def supply(self, brain, story, text, edges=(), who="mallory", root=None):
        """What a program does with a story from a participant."""
        with World(brain.world) as w:
            source, outcome = admit_story(w, v3.OWNER, v3.GRAPH_SCOPE, story, text, root=root or f"{who}:{story}",
                                          supplier=who)
            for i, (head, relation, tail) in enumerate(edges):
                w.admit_evidence(Key(v3.OWNER, "peer:" + who, "invented/1", f"{story}-{i}", 1), "observation",
                                 v3.GRAPH_SCOPE, {"head": head, "relation": relation, "tail": tail, "source": story},
                                 {"provider": "peer", "supplier": who}, "supported", upstream=[source])
        return outcome

    # 1. Every waiting copy ----------------------------------------------------------------------
    FOUR = (("dan", "12", False), ("cleo", "2", False), ("cleo", "2", True), ("alice", "2", False))

    def test_four_messages_and_both_waiting_copies_are_named_beside_the_answer(self):
        """Dan's first check answers. His second one and Alice's copy of it both wait, because Cleo took hers back."""
        seen = set()
        files = [(self.file(sender, *checks, back=back), sender) for sender, checks, back in self.FOUR]
        for order in permutations(files):
            ben = self.brain("ben")
            for content, sender in order:
                ben.receive(content, sender)
            out = ben.ask()
            self.assertEqual((out["status"], out["relation"], self.waiting(out)),
                             ("answered", "niece", ["brother daughter niece, by alice", "brother daughter niece, by dan"]))
            seen.add(json.dumps(out, sort_keys=True))
        self.assertEqual(len(seen), 1)                                     # The same output in every order.

    def test_both_copies_are_listed_and_one_is_named_when_there_is_no_answer(self):
        """Without Dan's first check nothing answers. Each of the two copies would do, so the hint names one."""
        ben = self.brain("ben")
        for sender, checks, back in self.FOUR:
            ben.receive(self.file(sender, *checks.replace("1", ""), back=back), sender)
        out = ben.ask()
        self.assertEqual((out["status"], len(out["on_hold"]), out["release_after_check"]),
                         ("missing", 2, [out["on_hold"][0]["origin"]]))
        ben.direct("release", origin=out["release_after_check"][0], by="Mina", note="She asked Dan")
        now = ben.ask()
        self.assertEqual((now["status"], now["on_hold"][0]["origin"]), ("answered", out["on_hold"][1]["origin"]))

    def test_waiting_copies_are_named_beside_a_conflict(self):
        ben = self.brain("ben")
        ben.receive(self.file("eve", "3", rule=COUSIN, text="Another text."), "eve")
        for sender, checks, back in self.FOUR:
            ben.receive(self.file(sender, *checks, back=back), sender)
        out = ben.ask()
        self.assertEqual((out["status"], self.waiting(out)),
                         ("conflict", ["brother daughter niece, by alice", "brother daughter niece, by dan"]))

    def test_a_waiting_copy_that_says_something_else_is_named_too(self):
        """Ben answers by himself. What waits speaks for another result, and he should know."""
        ben = self.brain("ben")
        ben.tell("west")
        ben.teach("Nima", "west")
        self.assertNotIn("on_hold", ben.ask())
        for sender, checks, back in self.FOUR:
            ben.receive(self.file(sender, *checks.replace("1", ""), rule=COUSIN, back=back), sender)
        out = ben.ask()
        self.assertEqual((out["status"], out["relation"], self.waiting(out)),
                         ("answered", "niece", ["brother daughter cousin, by alice", "brother daughter cousin, by dan"]))

    def test_a_waiting_copy_on_a_step_behind_a_missing_rule_is_named(self):
        """Only the rule that waits leads to the pair of the second one."""
        ben = self.brain("ben")
        ben.tell("long", [("Pia", "brother", "Quin"), ("Quin", "daughter", "Rosa"), ("Rosa", "friend", "Sam")])
        for check, rule in (("1", NIECE), ("2", ["niece", "friend", "stranger"]), ("3", ["friend", "niece", "stranger"])):
            for sender, back in (("dan", False), ("cleo", False), ("cleo", True)):
                ben.receive(self.file(sender, check, rule=rule, back=back), sender)
        out = ben.ask("Pia", "Sam")
        self.assertEqual((out["status"], self.waiting(out)),
                         ("missing", ["brother daughter niece, by dan", "niece friend stranger, by dan"]))
        self.assertIn("All of them are needed", out["hint"])

    def test_a_waiting_copy_that_would_lead_nowhere_is_named_too(self):
        """The pair comes up on the path, so the copy speaks about the question, although no rule goes on from there."""
        ben = self.brain("ben")
        ben.tell("west")
        ben.tell("long", [("Pia", "brother", "Quin"), ("Quin", "daughter", "Rosa"), ("Rosa", "friend", "Sam")])
        ben.teach("Nima", "west")
        ben.teach("Nima", "west", ["niece", "friend", "stranger"])
        for sender, back in (("dan", False), ("cleo", False), ("cleo", True)):
            ben.receive(self.file(sender, "1", rule=COUSIN, back=back), sender)
        out = ben.ask("Pia", "Sam")
        self.assertEqual((out["status"], out["relation"], self.waiting(out)),
                         ("answered", "stranger", ["brother daughter cousin, by dan"]))

    def test_a_waiting_challenge_is_named(self):
        """A hold can also silence a doubt. ``ask`` then answers, and names what waits."""
        ben = self.brain("ben")
        ben.tell("west")
        ben.teach("Nima", "west")
        self.supply(ben, "sent", "A counterexample.", [("Ada", "brother", "Bo")])
        ben.direct("challenge", rule=NIECE, story="sent", by="Reza")
        self.assertEqual(ben.ask()["status"], "held")
        self.supply(ben, "copy", "A counterexample.", who="eve")
        with World(ben.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "eve:copy", by="eve")
        out = ben.ask()
        self.assertEqual((out["status"], self.waiting(out)), ("answered", ["sent"]))
        ben.direct("withdraw", rule=PAIR, by="Nima")
        self.assertNotIn("on_hold", ben.ask())                              # A doubt about a rule that is not there.
        ben.teach("Nima", "west")
        self.assertEqual(self.waiting(ben.ask()), ["sent"])
        ben.direct("release", story="sent", by="Mina", note="Two people own the book")
        self.assertEqual(ben.ask()["status"], "held")

    def test_a_second_support_of_a_rule_that_stands_is_named(self):
        """Another program stored one rule on several stories. One of them waits, and the rule still counts.

        A story that waits together with a withdrawn one is not named. Its release would change nothing.
        """
        ben = self.brain("ben")
        for story, text, who in (("one", "The first story.", "dan"), ("two", "The second story.", "eve"),
                                 ("half", "The third story.", "eve"), ("gone", "The fourth story.", "dan")):
            self.supply(ben, story, text, who=who)
        with World(ben.world) as w:
            w.admit_evidence(Key(v3.OWNER, "rules", "novoxpert.composition-rule/1", "elsewhere", 1), "lesson", v3.GRAPH_SCOPE,
                             {"compose": PAIR, "result": "niece"}, {"provider": "invented"}, "supported",
                             clauses=[["dan:one"], ["eve:two"], ["eve:half", "dan:gone"]])
        for story, text in (("copy", "The second story."), ("copy of half", "The third story.")):
            self.supply(ben, story, text, who="mallory")
        with World(ben.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "dan:gone")
            for story in ("copy", "copy of half"):
                w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "mallory:" + story, by="mallory")
        out = ben.ask()
        self.assertEqual((out["status"], self.waiting(out)), ("answered", ["two"]))

    def test_what_does_not_concern_the_question_is_not_named(self):
        ben = self.brain("ben")
        for sender, checks, back in self.FOUR:
            ben.receive(self.file(sender, *checks, rule=["friend", "daughter", "stranger"], back=back), sender)
        self.assertNotIn("on_hold", ben.ask())

    def test_many_copies_of_one_rule_do_not_hide_the_other_source_that_is_needed(self):
        """``ask`` tries at most eight sources. One of each kind comes first."""
        ben = self.brain("ben")
        ben.direct("withdraw", story="asked", by="Mina")
        senders = [f"sender {i:02}" for i in range(12)]
        for sender in senders:
            ben.receive(self.file(sender, "2"), sender)
        ben.receive(self.file("cleo", "2"), "cleo")
        ben.receive(self.file("cleo", "2", back=True), "cleo")
        self.supply(ben, "sent", "The text of asked.", base.FAMILY, who="zoe")
        with mock.patch.object(World, "copy", autospec=True, side_effect=World.copy) as copies:
            out = ben.ask()
        self.assertLessEqual(copies.call_count, 17)
        self.assertEqual((out["status"], len(out["on_hold"]), len(out["release_after_check"])), ("missing", 13, 2))
        self.assertEqual(out["release_after_check"], [out["on_hold"][0]["origin"], "zoe:sent"])
        self.assertIn("All of them are needed", out["hint"])

    def test_one_of_two_sources_that_are_each_enough_is_suggested(self):
        """Two rules for two different paths wait, and both lead to the same relation."""
        ben = self.brain("ben")
        ben.tell("more", OTHER_PATH)
        for check, rule in (("1", NIECE), ("2", [*STRANGER[:2], "niece"])):
            for sender, back in (("dan", False), ("cleo", False), ("cleo", True)):
                ben.receive(self.file(sender, check, rule=rule, back=back), sender)
        out = ben.ask()
        self.assertEqual((out["status"], out["release_after_check"]), ("missing", [out["on_hold"][0]["origin"]]))
        self.assertEqual(len(out["on_hold"]), 2)
        self.assertNotIn("needed", out["hint"])

    def test_a_waiting_doubt_does_not_stand_in_the_way_of_the_suggestion(self):
        """The doubt is named. A release of the other source would lead to an answer, and only that is suggested."""
        ben = self.brain("ben")
        ben.tell("west")
        ben.teach("Nima", "west")
        self.supply(ben, "against", "A counterexample.", [("Ada", "brother", "Bo")])
        ben.direct("challenge", rule=NIECE, story="against", by="Reza")
        self.supply(ben, "sent", "The text of asked.", base.FAMILY)
        self.supply(ben, "copy", "A counterexample.", who="eve")
        ben.direct("withdraw", story="asked", by="Mina")
        with World(ben.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "eve:copy", by="eve")
        out = ben.ask()
        self.assertEqual((out["status"], self.waiting(out), out["release_after_check"]),
                         ("missing", ["against", "sent"], ["mallory:sent"]))

    # The hint: the smallest set of sources, or nothing --------------------------------------------
    def stories(self, *what):
        """Ben's journal with stories from participants that all wait. what: (name, rule or relations)."""
        ben = self.brain("ben")
        ben.direct("withdraw", story="asked", by="Mina")
        for name, says in what:
            taught = isinstance(says[0], str)
            self.supply(ben, name, "Story " + name, [(f"{name} 1", "brother", f"{name} 2")] if taught else says, who="dan")
            if taught:
                ben.teach("teacher " + name, name, list(says))
        for name, _ in what:
            self.supply(ben, "copy of " + name, "Story " + name, who="eve")
            with World(ben.world) as w:
                w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "eve:copy of " + name, by="eve")
        return ben

    def suggested(self, ben, *people):
        with mock.patch.object(World, "copy", autospec=True, side_effect=World.copy) as copies:
            out = ben.ask(*people)
        self.tried = copies.call_count
        self.assertEqual(out["status"], "missing")
        return [o.removeprefix("dan:") for o in out["release_after_check"]] if "release_after_check" in out else None, out

    def test_waiting_sources_that_lead_to_different_answers_are_not_suggested(self):
        """m1 and m2 say niece, m7 says cousin, and m6 tells the story. With m6, each side leads to its own answer.

        All four together give an answer too, because two independent teachings outweigh one.
        """
        ben = self.stories(("m1", NIECE), ("m2", NIECE), ("m6", base.FAMILY), ("m7", COUSIN))
        found, out = self.suggested(ben)
        self.assertEqual((found, "hint" in out, len(out["on_hold"])), (None, False, 4))
        ben = self.stories(("m1", NIECE), ("m2", NIECE), ("m6", base.FAMILY))        # The same without m7.
        found, out = self.suggested(ben)
        self.assertEqual(found, ["m1", "m6"])
        self.assertIn("All of them are needed", out["hint"])

    def test_two_rules_against_each_other_are_not_suggested(self):
        """Also when two teachings of the one would outweigh the other."""
        for niece in (["m1"], ["m1", "m2"]):
            ben = self.stories(*((name, NIECE) for name in niece), ("m7", COUSIN))
            ben.tell("asked again", base.FAMILY)
            found, out = self.suggested(ben)
            self.assertEqual((found, "hint" in out, len(out["on_hold"])), (None, False, len(niece) + 1))

    def test_one_source_that_is_enough_is_named_alone(self):
        ben = self.stories(("m1", NIECE), ("m2", NIECE), ("m3", NIECE))
        ben.tell("asked again", base.FAMILY)
        found, out = self.suggested(ben)
        self.assertEqual((found, len(out["on_hold"])), (["m1"], 3))
        self.assertNotIn("needed", out["hint"])
        self.assertEqual(self.tried, 1)                                      # Nothing else could come of the others.

    def test_the_smallest_set_is_named(self):
        """Three sources close the first path and two close the second one. Their names do not matter."""
        for three, two in ("ab", "ba"):
            ben = self.stories(*sorted([
                (three + "1", NIECE), (three + "2", base.FAMILY[:1]), (three + "3", base.FAMILY[1:]),
                (two + "1", [*STRANGER[:2], "niece"]), (two + "2", OTHER_PATH)], key=lambda story: story[0]))
            found, out = self.suggested(ben)
            self.assertEqual((found, len(out["on_hold"])), ([two + "1", two + "2"], 5))
            self.assertIn("All of them are needed", out["hint"])

    def test_with_more_than_eight_it_says_that_not_all_were_tried(self):
        many = [(f"m{i}", NIECE) for i in range(1, 9)]
        for more, expected in ((many[:7], ["m1", "z"]), (many, ["m1", "z"])):
            ben = self.stories(*more, ("z", base.FAMILY))
            found, out = self.suggested(ben)
            self.assertEqual((found, len(out["on_hold"])), (expected, len(more) + 1))
            self.assertEqual("were tried" in out["hint"], len(more) == 8)
        self.assertIn("9 sources on hold could help, and only 8 of them were tried", out["hint"])
        ben = self.stories(*many, ("n", COUSIN), ("z", base.FAMILY))         # Also when nothing is suggested.
        found, out = self.suggested(ben)
        self.assertEqual((found, "release_after_check" in out), (None, False))
        self.assertIn("10 sources on hold could help, and only 8 of them were tried", out["hint"])

    def test_a_source_that_cannot_help_does_not_count_among_the_eight(self):
        """The ninth one teaches again what a standing rule says, on a path that still has another gap."""
        again = ["sister", "son", "nephew"]
        ben = self.stories(*((f"m{i}", NIECE) for i in range(1, 8)), ("again", again), ("z", base.FAMILY))
        ben.tell("longer", [("Kim", "sister", "Eli"), ("Eli", "son", "Fay"), ("Fay", "friend", "Mona")])
        ben.tell("own", [("Kay", "brother", "Lou")])
        ben.teach("Nima", "own", again)
        found, out = self.suggested(ben)
        self.assertEqual((found, len(out["on_hold"])), (["m1", "z"], 9))
        self.assertNotIn("were tried", out["hint"])

    def test_a_rival_that_does_not_win_changes_nothing(self):
        """Two own teachings say niece. The rule that waits says cousin and is not needed, whether it counts or not."""
        ben = self.stories(("m1", COUSIN), ("z", base.FAMILY))
        for story, teacher in (("west", "Nima"), ("east", "Lale")):
            ben.tell(story)
            ben.teach(teacher, story)
        found, out = self.suggested(ben)
        self.assertEqual((found, len(out["on_hold"]), self.tried), (["z"], 2, 2))

    def test_the_suggestion_is_the_one_that_every_set_would_give(self):
        """``ask`` skips sets that cannot lead to another answer, and remembers what it worked out on its copy.

        Here every set is really released, each in a file of its own, on invented mixtures.
        """
        kinds = [NIECE, COUSIN, [*STRANGER[:2], "niece"], [*STRANGER[:2], "stranger"], base.FAMILY, base.FAMILY[:1],
                 base.FAMILY[1:], OTHER_PATH]
        seen = set()
        for seed in (4, 7, 12, 13, 24, 25):                                  # From one source up to three together.
            rng = random.Random(seed)
            ben = self.stories(*((f"m{i}", kinds[k]) for i, k in enumerate(rng.choices(range(len(kinds)), k=rng.randint(2, 5)))))
            if seed % 2:
                ben.tell("asked again", base.FAMILY)
            if ben.ask()["status"] != "missing":
                continue
            found, out = self.suggested(ben)
            answers, names = {}, sorted(view["origin"] for view in out.get("on_hold", ()))
            for some in (some for size in range(len(names)) for some in combinations(names, size + 1)):
                file = str(shutil.copy(ben.world, ben.home / "trial.sqlite3"))
                with World(file) as trial:
                    for origin in some:
                        v3._release(trial, v3.GRAPH_SCOPE, {"by": "x", "origin": origin, "note": "x"})
                    now = v3._ask(trial, v3.GRAPH_SCOPE, {"question": ASKED})
                if now["status"] == "answered":
                    answers.setdefault(now["relation"], []).append([o.removeprefix("dan:") for o in some])
            seen.add(len(answers))
            if len(answers) == 1:
                (sets,) = answers.values()
                self.assertIn(found, [s for s in sets if len(s) == len(sets[0])], (seed, sets))
            else:
                self.assertIsNone(found, (seed, answers))
        self.assertEqual(seen, {0, 1, 2})                                    # No answer, one, and two that differ.

    # 2. The limit ---------------------------------------------------------------------------------
    def limit(self, out):
        """The notice, checked for its form."""
        notice = out.get("search_limit")
        if notice is not None:
            self.assertEqual((notice["links"], sorted(notice)), (4, ["hint", "links"]))
            self.assertIn("not looked at", notice["hint"])
        return notice is not None

    def test_four_links_are_searched_and_five_are_not(self):
        for links, notice in ((1, False), (4, False), (5, True), (7, True)):
            with self.subTest(links=links):
                ben = self.brain("ben")
                ben.tell("row", chain(links, "Ada", "Zoe"))
                out = ben.ask("Ada", "Zoe")
                self.assertEqual((out["status"], self.limit(out)), ("answered" if links == 1 else "missing", notice))

    def test_a_longer_path_that_leads_nowhere_is_not_mentioned(self):
        ben = self.brain("ben")
        ben.tell("away", chain(5, "Kim", "Zoe"))                            # From Kim, and never to Mona.
        ben.tell("round", [*chain(4, "Mona", "Yan"), ("Yan", "neighbour", "Kim")])
        self.assertFalse(self.limit(ben.ask()))
        self.assertFalse(self.limit(ben.ask("Kim", "Nobody")))
        # The only way on leads back through Kim, who is on the path already.
        ben.tell("back", [("Kim 4", "neighbour", "Kim")])
        self.assertFalse(self.limit(ben.ask()))

    def test_a_short_answer_beside_a_longer_path_has_the_answer_and_the_notice(self):
        ben = self.brain("ben")
        ben.tell("west")
        ben.teach("Nima", "west")
        before = ben.ask()
        self.assertFalse(self.limit(before))
        ben.tell("row", chain(5))
        out = ben.ask()
        self.assertTrue(self.limit(out))
        self.assertEqual({k: v for k, v in out.items() if k != "search_limit"}, before)    # Nothing else changes.
        self.assertFalse(self.limit(ben.direct("ask", question=ASKED, source="asked")))    # That story has no longer path.
        ben.tell("far")
        ben.direct("challenge", rule=NIECE, by="Reza", story="far")
        out = ben.ask()
        self.assertEqual((out["status"], self.limit(out)), ("held", True))

    def test_draft_and_pursue_use_the_same_words(self):
        ben = self.brain("ben")
        ben.tell("row", chain(5, "Ada", "Zoe"))
        people = ["Ada", "Zoe"]
        said = ben.ask(*people)["search_limit"]
        drafted = ben.direct("draft", question=people)
        self.assertEqual((drafted["status"], drafted["reason"], drafted["search_limit"]), ("no_single_rule", "no_path", said))
        step = ben.direct("pursue", question=people, budget=1)
        self.assertEqual((step["status"], step["reason"], step["search_limit"]), ("stopped", "no_path", said))

        ben.tell("asked too", chain(5))
        self.assertEqual(ben.direct("draft", question=ASKED)["search_limit"], said)          # It drafts a question.
        self.assertEqual(ben.direct("pursue", question=ASKED, budget=1)["search_limit"], said)
        ben.tell("west")
        ben.teach("Nima", "west")
        drafted = ben.direct("draft", question=ASKED)
        self.assertEqual((drafted["status"], drafted["search_limit"]), ("already_answered", said))
        step = ben.direct("pursue", question=ASKED, budget=1)
        self.assertEqual((step["status"], step["search_limit"]), ("done", said))
        self.assertNotIn("search_limit", ben.direct("draft", question=["Lee", "Mona"]))

    def test_the_notice_is_given_exactly_when_a_longer_path_exists(self):
        """Random graphs, against a search without any limit."""
        from core.orchestration.composition import longer_path

        def longest(edges, node, goal, met):
            if node == goal:
                return len(met) - 1
            return max((longest(edges, t, goal, met | {t}) for h, _, t, _ in edges if h == node and t not in met), default=0)
        rng, seen = random.Random(0), {True: 0, False: 0}
        for _ in range(400):
            people = range(rng.randint(6, 9))
            edges = [(str(a), "friend", str(b), f"{a}-{b}") for a in people for b in people
                     if a != b and rng.random() < rng.choice((0.1, 0.2, 0.4))]
            expected = longest(edges, "0", "1", {"0"}) > 4
            self.assertEqual(longer_path(edges, "0", "1"), expected, edges)
            self.assertFalse(longer_path(edges, "0", "0"), edges)            # Round and back to the start is no path.
            seen[expected] += 1
        self.assertGreater(min(seen.values()), 50)

    def test_the_quick_search_finds_the_same_as_the_plain_one(self):
        """The plain one searches back from the goal for every way that is cut. Random graphs, and many circles."""
        from core.orchestration.composition import longer_path

        def plain(edges, start, goal):
            def leads_there(avoid):
                found, todo = {goal}, [goal]
                while todo:
                    node = todo.pop()
                    new = {h for h, _, t, _ in edges if t == node} - found - avoid
                    found |= new
                    todo.extend(new)
                return found

            def cut(way):
                if len(way) == 5:                                            # Four links, and not at the goal.
                    return way[-1] in leads_there(set(way[:-1]))
                return any(cut((*way, t)) for h, _, t, _ in edges if h == way[-1] and t not in (goal, *way))
            return cut((start,))
        rng, seen = random.Random(1), {}
        for i in range(3000):
            people = range(rng.randint(5, 10))
            if i % 3 == 0:                                                   # Anything.
                chance = rng.choice((0.1, 0.2, 0.3))
                edges = [(str(a), "friend", str(b), f"{a}-{b}") for a in people for b in people if rng.random() < chance]
            elif i % 3 == 1:                                                 # A tree with a few more links, both ways.
                links = [(rng.randrange(a), a) for a in people if a] + [rng.sample(people, 2) for _ in range(rng.randint(0, 2))]
                edges = both_ways([(str(a), str(b)) for a, b in links])
            else:                                                            # Circles that share people, some one way.
                edges = []
                for _ in range(rng.randint(1, 4)):
                    circle = rng.sample(people, rng.randint(2, min(4, len(people))))
                    links = [(str(a), str(b)) for a, b in zip(circle, circle[1:] + circle[:1])]
                    edges += both_ways(links) if rng.random() < 0.5 else [(a, "friend", b, a + b) for a, b in links]
            expected = plain(edges, "0", "1")
            self.assertEqual(longer_path(edges, "0", "1"), expected, edges)
            seen[i % 3, expected] = seen.get((i % 3, expected), 0) + 1
        self.assertEqual(len(seen), 6)
        self.assertGreater(min(seen.values()), 50, seen)

    def test_the_search_keeps_exactly_the_people_who_can_be_on_a_path(self):
        """The direction of the links does not count here."""
        from core.orchestration.composition import _between

        def on_a_path(near, way):
            if way[-1] == 1:
                return set(way)
            return set().union(*(on_a_path(near, (*way, p)) for p in near.get(way[-1], ()) if p not in way))
        rng, sizes = random.Random(2), set()
        for _ in range(1000):
            people, near = range(rng.randint(2, 9)), {}
            for _ in range(rng.randint(1, 12)):
                a, b = rng.choice(people), rng.choice(people)
                near.setdefault(a, set()).add(b)
                near.setdefault(b, set()).add(a)
            self.assertEqual(_between(near, 0, 1), on_a_path(near, (0,)) | {0, 1}, near)
            sizes.add(len(_between(near, 0, 1)))
        self.assertGreater(len(sizes), 6)

    def test_the_work_for_the_notice_stays_small_when_many_paths_have_four_links(self):
        """Everybody of one row is linked to everybody of the next one. No path is longer, and none is cut."""
        from core.orchestration.composition import answer, longer_path
        rows = [["S"], *([f"{row}{i}" for i in range(12)] for row in "abc"), ["G"]]
        links = [(a, b) for now, then in zip(rows, rows[1:]) for a in now for b in then]
        # Ways that lead only back: each of the last row has a partner, and one person of the first row knows them all.
        partners = [link for c in rows[3] for link in ((c, c + "+"), (c + "+", c), ("a0", c + "+"))]
        for more, share in (([], 0.05), (partners, 1)):                     # Of the work for the answer.
            edges = [(a, "friend", b, a + b) for a, b in links + more]
            found, count = steps(longer_path, edges, "S", "G")
            self.assertFalse(found)
            self.assertLess(count, share * steps(answer, edges, {}, "S", "G")[1])

    def test_the_work_for_the_notice_grows_with_the_relations_only(self):
        """Large families beside the path. Nobody in them can be on a way from S to G."""
        from core.orchestration.composition import longer_path
        for middle in ([("S", "G")], [("S", "M"), ("M", "G")], [("S", "M"), ("M", "G"), ("S", "N"), ("N", "G")]):
            for children in (4, 6):
                people = sorted({person for link in middle for person in link})
                edges = both_ways([*middle, *(link for person in people for link in family(person, children))])
                found, count = steps(longer_path, edges, "S", "G")
                self.assertFalse(found)
                self.assertLess(count / len(edges), 25, (middle, children))
                self.assertTrue(longer_path([*edges, *both_ways([("S.0.0.0", "G.0")])], "S", "G"))

    def test_the_notice_is_not_worked_out_for_the_trials_of_the_hint(self):
        from core.orchestration import composition
        ben = self.stories(("m1", NIECE), ("m2", NIECE), ("m6", base.FAMILY), ("m7", COUSIN))
        ben.tell("row", chain(5))
        with mock.patch.object(composition, "longer_path", side_effect=composition.longer_path) as search:
            found, out = self.suggested(ben)
        self.assertGreater(self.tried, 1)
        self.assertEqual((search.call_count, self.limit(out)), (1, True))

    # 3. The doubt beside the answer ---------------------------------------------------------------
    def doubted(self):
        """Ben's own rule is under doubt, and a second path joins the same two people."""
        ben = self.brain("ben")
        for story in ("west", "far"):
            ben.tell(story)
        ben.tell("more", OTHER_PATH)
        ben.teach("Nima", "west")
        ben.direct("challenge", rule=NIECE, by="Reza", story="far")
        return ben

    def test_the_doubt_about_an_own_rule_stands_beside_the_answer_from_a_file(self):
        ben = self.doubted()
        (doubt,) = ben.ask()["held"]
        _, other = self.lesson(rule=STRANGER)
        ben.receive(other, "alice")
        out = ben.ask()
        self.assertEqual((out["status"], out["relation"], out["held"]), ("answered", "stranger", [doubt]))
        self.assertEqual(([r["rule"] for r in out["rules"]], doubt["rule"], doubt["challenged_by"][0]["by"]),
                         ([STRANGER], NIECE, "Reza"))
        for op, status, more in (("draft", "already_answered", {}), ("pursue", "done", {"budget": 1})):
            said = ben.direct(op, question=ASKED, **more)
            self.assertEqual((said["status"], said["held"]), (status, [doubt]))
        ben.direct("withdraw", challenge=NIECE, by="Reza")
        out = ben.ask()
        self.assertEqual((out["status"], out["relation"], "held" in out), ("answered", "niece", False))

    def test_the_doubt_stands_beside_a_conflict_between_files_too(self):
        ben = self.doubted()
        for sender, result in (("alice", "stranger"), ("cleo", "colleague")):
            _, other = self.lesson(sender, "north " + sender, rule=[*STRANGER[:2], result])
            ben.receive(other, sender)
        out = ben.ask()
        self.assertEqual((out["status"], [h["rule"] for h in out["held"]]), ("conflict", [NIECE]))

    def test_a_doubt_that_is_not_the_only_gap_stands_beside_the_answer_too(self):
        """Ben's first path needs one more rule. The doubt is about his rule all the same."""
        ben = self.brain("ben")
        for story in ("west", "far"):
            ben.tell(story)
        ben.tell("row", [("Pia", "brother", "Quin"), ("Quin", "daughter", "Rosa"), ("Rosa", "cousin", "Sam")])
        ben.tell("more", [("Pia", "friend", "Tim"), ("Tim", "friend", "Sam")])
        ben.teach("Nima", "west")
        ben.direct("challenge", rule=NIECE, by="Reza", story="far")
        out = ben.ask("Pia", "Sam")
        self.assertEqual((out["status"], [h["rule"] for h in out["held"]]), ("missing", [NIECE]))
        _, other = self.lesson(rule=STRANGER)
        ben.receive(other, "alice")
        out = ben.ask("Pia", "Sam")
        self.assertEqual((out["status"], out["relation"], [h["rule"] for h in out["held"]]), ("answered", "stranger", [NIECE]))

    def test_an_own_answer_over_another_path_goes_without_the_notice(self):
        """As documented before: an answer that needs no rule under doubt is given as it is."""
        ben = self.doubted()
        ben.tell("friends", [("Ada", "friend", "Bo"), ("Bo", "friend", "Cy")])
        ben.teach("Nima", "friends", STRANGER)
        out = ben.ask()
        self.assertEqual((out["status"], out["relation"], "held" in out), ("answered", "stranger", False))


if __name__ == "__main__":
    unittest.main()
