# SPDX-License-Identifier: MIT
"""What ``ask`` says beside the answer (T52).

Three things must not stay silent: every waiting copy that concerns the question, the longer
path that was not looked at, and the doubt about a rule of one's own when a rule from a file
answers over another path. ``draft`` and ``pursue`` say the same.

Every person has a journal of their own, as in test_shared_rule.py. Stories, people and rules
are invented, and nothing here opens a connection.
"""
from itertools import permutations
import json
from pathlib import Path
import random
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

    def test_both_copies_are_named_when_there_is_no_answer(self):
        """Without Dan's first check nothing answers. Each of the two copies would do."""
        ben = self.brain("ben")
        for sender, checks, back in self.FOUR:
            ben.receive(self.file(sender, *checks.replace("1", ""), back=back), sender)
        out = ben.ask()
        self.assertEqual((out["status"], len(out["on_hold"]), len(out["release_after_check"])), ("missing", 2, 2))
        self.assertIn("One of them is enough", out["hint"])
        ben.direct("release", origin=out["release_after_check"][0], by="Mina", note="She asked Dan")
        now = ben.ask()
        self.assertEqual((now["status"], now["on_hold"][0]["origin"]), ("answered", out["release_after_check"][1]))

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

    def test_every_source_that_is_enough_by_itself_is_suggested(self):
        """Two rules for two different paths wait, and both lead to the same relation."""
        ben = self.brain("ben")
        ben.tell("more", OTHER_PATH)
        for check, rule in (("1", NIECE), ("2", [*STRANGER[:2], "niece"])):
            for sender, back in (("dan", False), ("cleo", False), ("cleo", True)):
                ben.receive(self.file(sender, check, rule=rule, back=back), sender)
        out = ben.ask()
        self.assertEqual((out["status"], out["release_after_check"]), ("missing", [c["origin"] for c in out["on_hold"]]))
        self.assertEqual(len(out["on_hold"]), 2)
        self.assertIn("One of them is enough", out["hint"])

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
