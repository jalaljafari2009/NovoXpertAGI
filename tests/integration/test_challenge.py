# SPDX-License-Identifier: MIT
"""Challenge a rule, hold it under doubt and remember the refutation (T38).

``cli`` starts a new process for every command, so each step of the table follows a restart.
``direct`` opens the journal again for every command. Stories, people and rules are invented.
Every checker here is simulated, and nothing runs or measures ERGT.
"""
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

from adapters.readers import teachings
from adapters.readers.world_bridge import relations
from applications.cli import v3
from core.orchestration.composition import answer, held_rules, rules, stored_rules
from core.orchestration.world import World
sys.path.insert(0, str(Path(__file__).parent))
import test_provisional_rules as base  # noqa: E402
from test_real_read import reply  # noqa: E402

ASKED, COUSIN, NIECE, PAIR, origin = base.ASKED, base.COUSIN, base.NIECE, base.PAIR, base.origin


def against(by, story=None, reference=None, note=None):
    return {"story": story, "reference": reference, "by": by, "note": note}


class Challenge(unittest.TestCase):
    setUp, cli, ask, direct, add, story, asked, teach, answer, before = (
        getattr(base.ProvisionalRules, name) for name in (
            "setUp", "cli", "ask", "direct", "add", "story", "asked", "teach", "answer", "before"))

    def challenge(self, by, rule=NIECE, ok=True, **where):
        out = self.direct("challenge", rule=rule, by=by, **where)
        self.assertEqual(out["ok"], ok, out)
        return out

    def prepare(self, confirmed=False):
        """A story in question, seven others, and a rule taught by Omid, and by Sara when confirmed."""
        self.asked()
        for i in range(1, 8):
            self.add(f"s{i}")
        self.teach("Omid", story="s1")
        if confirmed:
            self.teach("Sara", story="s2")

    def run_challenge(self, by, story, *more, code=0):
        return self.cli("challenge", "--rule", *NIECE, "--story", story, "--by", by, *more, code=code)

    def seen(self):
        """What a new process answers: (status, relation, who challenged, held)."""
        out = self.ask("Kim", "Mona")
        (view,) = out.get("held") or out["rules"] or [{}]
        return (out["status"], out["relation"], [c["by"] for c in view.get("challenged_by", [])],
                view.get("held", False))

    # The table of the task, one new process per command ----------------------------------
    def test_one_challenge_holds_a_provisional_rule(self):
        self.prepare()
        with World(self.world) as w:
            before = {r["key"] for r in w.project(v3.OWNER)["records"]}
        out = self.run_challenge("Reza", "s3", "--note", "a counterexample")
        self.assertEqual((out["status"], out["state"], out["held"]), ("challenged", "provisional", True))
        out = self.ask("Kim", "Mona")
        self.assertEqual((out["status"], out["relation"], out["rules"], out["missing"]), ("held", None, [], []))
        (held,) = out["held"]
        self.assertEqual((held["rule"], held["state"], held["origins"], held["challenged_by"]),
                         (NIECE, "provisional", [origin("Omid", "s1")],
                          [against("Reza", "s3", note="a counterexample")]))
        with World(self.world) as w:                                       # nothing is deleted
            self.assertLessEqual(before, {r["key"] for r in w.project(v3.OWNER)["records"]})

    def test_one_challenge_is_listed_on_a_confirmed_rule(self):
        self.prepare(confirmed=True)
        self.assertEqual(self.run_challenge("Reza", "s3")["held"], False)
        out = self.ask("Kim", "Mona")
        self.assertEqual((out["status"], out["relation"], out["rules"][0]["state"]), ("answered", "niece", "confirmed"))
        self.assertEqual(out["rules"][0]["challenged_by"], [against("Reza", "s3")])
        self.assertNotIn("held", out)

    def test_two_independent_challenges_hold_a_confirmed_rule(self):
        self.prepare(confirmed=True)
        self.run_challenge("Reza", "s3")
        self.assertEqual(self.run_challenge("Nima", "s4")["held"], True)
        self.assertEqual(self.seen(), ("held", None, ["Nima", "Reza"], True))
        self.assertEqual(self.ask("Kim", "Mona")["held"][0]["state"], "confirmed")

    def test_two_dependent_challenges_do_not_hold_a_confirmed_rule(self):
        for second in (dict(by="Reza", story="s4"), dict(by="Nima", story="s3"), dict(by="Nima", story="copy")):
            with self.subTest(second=second):
                self.setUp()
                self.prepare(confirmed=True)
                self.add("copy", "Text  of s3")
                self.challenge("Reza", story="s3")
                self.assertFalse(self.challenge(**second)["held"])
                self.assertEqual(self.answer()["status"], "answered")
        self.setUp()
        self.prepare(confirmed=True)
        self.challenge("Reza", reference="a table")
        self.assertFalse(self.challenge("Nima", reference="another table")["held"])
        self.assertTrue(self.challenge("Lale", story="s5")["held"])

    def test_the_person_or_the_origin_that_taught_the_rule_cannot_challenge_it(self):
        self.prepare(confirmed=True)
        with World(self.world) as w:
            before = w.state_digest(v3.OWNER)
        for by, story, taught in (("Omid", "s3", origin("Omid", "s1")), ("Reza", "s2", origin("Sara", "s2"))):
            out = self.run_challenge(by, story, code=1)
            self.assertEqual((out["reason"], out["taught"]), ("not_independent", [taught]))
            self.assertIn("withdraw", out["hint"])
        with World(self.world) as w:
            self.assertEqual(w.state_digest(v3.OWNER), before)

    def test_teaching_a_held_rule_again_does_not_lift_the_hold(self):
        for by, story in (("Omid", "s1"), ("Omid", "s5"), ("Sara", "s1")):
            with self.subTest(by=by, story=story):
                self.setUp()
                self.prepare()
                self.run_challenge("Reza", "s3")
                out = self.cli("teach", "--rule", *NIECE, "--story", story, "--by", by)
                self.assertEqual((out["state"], out["held"]), ("provisional", True))
                self.assertEqual(self.seen(), ("held", None, ["Reza"], True))
        self.cli("withdraw", "--rule", *PAIR, "--by", "Mina")
        self.assertEqual(self.ask("Kim", "Mona")["status"], "missing")
        self.assertTrue(self.cli("teach", "--rule", *NIECE, "--story", "s1", "--by", "Omid")["held"])
        self.assertEqual(self.seen(), ("held", None, ["Reza"], True))      # the refutation is remembered

    def test_a_withdrawn_challenge_leaves_exactly_the_state_from_before(self):
        for confirmed in (False, True):
            with self.subTest(confirmed=confirmed):
                self.setUp()
                self.prepare(confirmed)
                before = self.ask("Kim", "Mona")
                self.run_challenge("Reza", "s3")
                once = self.ask("Kim", "Mona")
                if confirmed:
                    self.run_challenge("Nima", "s4")
                    several = self.cli("withdraw", "--challenge", *NIECE, "--by", "Mina", code=1)
                    self.assertEqual((several["reason"], [c["by"] for c in several["candidates"]]),
                                     ("several_records", ["Nima", "Reza"]))
                    self.cli("withdraw", "--challenge", *NIECE, "--record", several["candidates"][0]["record"],
                             "--by", "Mina")
                    self.assertEqual(self.ask("Kim", "Mona"), once)
                out = self.cli("withdraw", "--challenge", *NIECE, "--by", "Mina")
                self.assertEqual((out["status"], out["target"]["by"]), ("withdrawn", "Reza"))
                self.assertEqual(self.ask("Kim", "Mona"), before)
                self.assertEqual(self.cli("withdraw", "--challenge", *NIECE, "--by", "Mina", code=1)["reason"],
                                 "not_found")
                self.assertEqual(self.run_challenge("Reza", "s3")["status"], "challenged")       # and once more
                self.assertEqual(self.ask("Kim", "Mona"), once)

    def test_one_false_checker_overwrites_nothing_and_silences_no_confirmed_rule(self):
        """The case of Brain 01.9. The checker is simulated, and every challenge it makes is false."""
        count = 8
        edges = [edge for i in range(count) for edge in ((f"A{i}", f"r{i}", f"B{i}"), (f"B{i}", "next", f"C{i}"))]
        self.story("asked", edges, "The story in question.")
        for i in range(1, 5):
            self.add(f"s{i}")
        taught = [[f"r{i}", "next", f"result{i}"] for i in range(count)]
        for i, rule in enumerate(taught):
            self.teach("Omid", rule, story="s1")
            if i % 2:
                self.teach("Sara", rule, story="s2")

        def answers():
            return [self.direct("ask", question=[f"A{i}", f"C{i}"])["relation"] for i in range(count)]
        before = answers()
        with World(self.world) as w:
            rules_before = stored_rules(w, v3.OWNER, v3.GRAPH_SCOPE)
        for rule in taught:
            for story in ("s3", "s4"):
                self.challenge("False", rule, story=story)
        after = answers()
        with World(self.world) as w:
            self.assertEqual(stored_rules(w, v3.OWNER, v3.GRAPH_SCOPE), rules_before)
        self.assertEqual(before, [r[2] for r in taught])
        self.assertEqual(after[1::2], before[1::2])                        # every confirmed rule answers
        # The price: every provisional rule is lost, so 4 of 8 answers, and none became wrong.
        self.assertEqual((sum(a is None for a in after), after[::2]), (4, [None] * 4))

    def test_a_restart_changes_nothing(self):
        self.prepare(confirmed=True)
        with World(self.world) as w:                 # one open journal, against one process per command
            for by, story, status in (("Reza", "s3", "answered"), ("Nima", "s4", "held")):
                v3._challenge(w, v3.GRAPH_SCOPE, {"rule": NIECE, "by": by, "story": story})
                same = v3._ask(w, v3.GRAPH_SCOPE, {"question": ["Kim", "Mona"]})
                self.assertEqual(same["status"], status)
                again = self.ask("Kim", "Mona")
                self.assertEqual({k: again[k] for k in same}, same)
            before = w.state_digest(v3.OWNER), w.generation
        self.ask("Kim", "Mona")
        with World(self.world) as w:                 # and asking writes nothing
            self.assertEqual((w.state_digest(v3.OWNER), w.generation), before)

    def stopped_at_every_write(self, prepare, command, allowed, final):
        """Stop one command at each of its writes in turn, then run it again."""
        plain, stopped, done = World._bump, 0, False
        while not done:
            self.setUp()
            prepare()
            seen = 0

            def bump(world):
                nonlocal seen
                seen += 1
                if seen > stopped:
                    raise KeyboardInterrupt
                return plain(world)
            with self.subTest(stopped=stopped):
                with mock.patch.object(World, "_bump", bump):
                    try:
                        command()
                        done = True
                    except KeyboardInterrupt:
                        pass
                if not done:
                    self.assertIn(self.answer()["status"], allowed)
                    self.assertTrue(command()["ok"])
                self.assertEqual(self.answer()["status"], final)
            stopped += 1
        return stopped - 1

    def test_a_stop_between_the_writes_of_a_challenge_takes_all_of_it_back(self):
        def second():
            return self.direct("challenge", rule=NIECE, by="Nima", story="s4")

        def two():
            self.prepare(confirmed=True)
            self.challenge("Reza", story="s3")
        self.assertGreaterEqual(self.stopped_at_every_write(two, second, ("answered", "held"), "held"), 2)
        self.stopped_at_every_write(self.prepare, second, ("answered", "held"), "held")

        # The stop comes after the first write. Nothing of the second challenge is left, and the command works again.
        self.setUp()
        two()
        with mock.patch("adapters.readers.challenges.settle_pairs", side_effect=KeyboardInterrupt), \
                self.assertRaises(KeyboardInterrupt):
            second()
        self.assertEqual(self.seen(), ("answered", "niece", ["Reza"], False))
        self.assertEqual(second()["status"], "challenged")
        self.assertEqual(self.seen(), ("held", None, ["Nima", "Reza"], True))

    def test_a_stop_while_a_challenge_is_withdrawn(self):
        def held():
            self.prepare()
            self.challenge("Reza", story="s3")
        self.stopped_at_every_write(held, lambda: self.direct("withdraw", challenge=NIECE, by="Mina"),
                                    ("held",), "answered")

    # What lifts a hold, and what does not ------------------------------------------------------
    def test_an_independent_teaching_lifts_the_hold_on_a_provisional_rule_only(self):
        self.prepare()
        self.challenge("Reza", story="s3")
        for by, story in (("Reza", "s5"), ("Sara", "s3")):                 # the challenger, or that origin
            out = self.teach(by, ok=False, story=story)
            self.assertEqual((out["reason"], out["challenged_by"]), ("not_independent", [against("Reza", "s3")]))
        out = self.teach("Sara", story="s2")
        self.assertEqual((out["state"], out["challenged_by"]), ("confirmed", [against("Reza", "s3")]))
        self.assertEqual(self.answer()["relation"], "niece")
        self.challenge("Nima", story="s4")
        self.assertEqual(self.answer()["status"], "held")
        self.assertTrue(self.teach("Lale", story="s6")["held"])            # three teachings are no vote
        self.assertEqual(self.answer()["status"], "held")

    def test_withdrawing_the_story_of_a_challenge_withdraws_the_challenge(self):
        self.prepare()
        before = self.answer()
        self.challenge("Reza", story="s3")
        self.direct("withdraw", story="s3", by="Mina")
        self.assertEqual(self.answer(), before)
        self.add("late copy", "Text of s3")
        self.assertEqual(self.challenge("Reza", ok=False, story="late copy")["reason"], "source_withdrawn")

    def test_a_confirmed_rule_that_loses_a_teaching_is_held_by_the_challenge_left(self):
        self.prepare(confirmed=True)
        self.challenge("Reza", story="s3")
        self.assertEqual(self.answer()["status"], "answered")
        self.direct("withdraw", story="s2", by="Mina")
        self.assertEqual(self.answer()["status"], "held")

    # Rivals and other paths -----------------------------------------------------------------------
    def test_a_held_rule_beside_a_rival_is_a_conflict_and_the_rival_does_not_win(self):
        self.prepare()
        self.teach("Reza", COUSIN, story="s3")
        self.assertEqual(self.answer()["status"], "conflict")
        self.challenge("Reza", story="s3")                                 # the rival's own teacher
        out = self.answer()
        self.assertEqual((out["status"], out["relation"]), ("conflict", None))
        self.assertEqual({r["rule"][2]: r.get("held", False) for r in out["rules"]}, {"niece": True, "cousin": False})
        self.challenge("Omid", COUSIN, story="s1")                         # both held
        self.assertEqual(self.answer()["status"], "conflict")

    def test_a_confirmed_rule_beside_a_held_one(self):
        self.prepare(confirmed=True)
        self.teach("Reza", COUSIN, story="s3")
        self.challenge("Omid", COUSIN, story="s1")                         # the held one is unconfirmed
        out = self.answer()
        self.assertEqual((out["relation"], [c["result"] for c in out["rules"][0]["contested_by"]]), ("niece", ["cousin"]))
        self.challenge("Reza", story="s3")
        self.challenge("Nima", story="s4")                                 # now the confirmed one is held too
        self.assertEqual(self.answer()["status"], "conflict")
        self.teach("Nima", COUSIN, story="s4")                             # the other one is confirmed and not held
        out = self.answer()
        self.assertEqual((out["relation"], out["rules"][0]["state"]), ("cousin", "confirmed"))
        self.assertEqual([(c["result"], c["held"]) for c in out["rules"][0]["contested_by"]], [("niece", True)])

    def test_an_answer_on_another_path_is_given(self):
        path = [("Kim", "sister", "Nora"), ("Nora", "daughter", "Mona")]
        self.prepare()
        self.story("path", path, "Another way to the same person.")
        self.challenge("Reza", story="s3")
        self.assertEqual(self.answer()["status"], "held")
        self.teach("Omid", ["sister", "daughter", "niece"], reference="a table")
        out = self.answer()
        self.assertEqual((out["status"], out["relation"], [r["rule"][0] for r in out["rules"]]),
                         ("answered", "niece", ["sister"]))
        self.assertNotIn("held", out)

    def test_a_held_rule_and_a_missing_one_on_the_same_path(self):
        self.prepare()
        self.story("more", [("Mona", "son", "Nils")], "One more relation.")
        self.challenge("Reza", story="s3")
        out = self.direct("ask", question=["Kim", "Nils"])
        self.assertEqual((out["status"], [h["rule"] for h in out["held"]]), ("missing", [NIECE]))
        self.assertIn(["niece", "son"], out["missing"])
        self.assertNotIn(PAIR, out["missing"])                             # it is held, not missing
        self.teach("Omid", ["niece", "son", "grandnephew"], reference="a table")
        self.assertEqual(self.direct("ask", question=["Kim", "Nils"])["status"], "held")

    # The question that draft prepares ----------------------------------------------------------------
    def draft(self, *people):
        before = Path(self.world).read_bytes()
        out = self.cli("draft", "--question", *people)
        self.assertEqual(Path(self.world).read_bytes(), before)            # it only reads
        return out

    def test_draft_says_that_the_rule_it_asks_for_is_under_doubt(self):
        self.prepare()
        self.challenge("Reza", story="s3", note="a counterexample")
        out = self.draft("Kim", "Mona")
        self.assertEqual((out["status"], out["missing_rule"]), ("drafted", PAIR))
        self.assertEqual(out["held"], self.ask("Kim", "Mona")["held"])     # the same words as in ask
        (held,) = out["held"]
        self.assertEqual((held["rule"], held["challenged_by"]), (NIECE, [against("Reza", "s3", note="a counterexample")]))
        self.assertIn({"result": "niece", "final_answer": "niece"}, out["rivals"])     # one rival among the others
        self.teach("Sara", story="s2")
        self.assertEqual(self.draft("Kim", "Mona")["status"], "already_answered")

    def test_draft_lists_a_held_rule_when_another_one_is_missing_too(self):
        self.prepare()
        self.story("more", [("Mona", "son", "Nils")], "One more relation.")
        self.challenge("Reza", story="s3")
        out = self.draft("Kim", "Nils")
        self.assertEqual((out["status"], [h["rule"] for h in out["held"]]), ("no_single_rule", [NIECE]))
        self.assertIn(PAIR, out["missing_rules"])

    def test_draft_and_ask_agree_when_a_held_rule_has_a_rival(self):
        self.prepare()
        self.teach("Reza", COUSIN, story="s3")
        self.challenge("Reza", story="s3")
        self.assertEqual((self.draft("Kim", "Mona")["status"], self.answer()["status"]), ("conflict", "conflict"))

    def test_draft_does_not_mention_doubt_without_a_challenge(self):
        self.prepare()
        self.direct("withdraw", rule=PAIR, by="Mina")
        out = self.draft("Kim", "Mona")
        self.assertEqual(out["status"], "drafted")
        self.assertNotIn("held", out)

    # Other code ----------------------------------------------------------------------------------------
    def test_other_code_sees_a_held_rule_as_absent_and_can_ask_for_it(self):
        self.assertEqual(teachings.TAUGHT, v3.TAUGHT)                      # one label, named in two files
        self.prepare()
        with World(self.world) as w:
            key = stored_rules(w, v3.OWNER, v3.GRAPH_SCOPE)[tuple(PAIR)]
            self.assertEqual((rules(w, v3.OWNER, v3.GRAPH_SCOPE)[tuple(PAIR)], held_rules(w, v3.OWNER, v3.GRAPH_SCOPE)),
                             (key, {}))
        self.challenge("Reza", story="s3")
        with World(self.world) as w:
            table = rules(w, v3.OWNER, v3.GRAPH_SCOPE)
            self.assertEqual((table, held_rules(w, v3.OWNER, v3.GRAPH_SCOPE)), ({}, {tuple(PAIR): key}))
            self.assertEqual(answer(relations(w, v3.OWNER, v3.GRAPH_SCOPE), table, "Kim", "Mona").missing, (tuple(PAIR),))

    def test_a_reading_with_a_question_says_held(self):
        self.prepare()
        self.challenge("Reza", story="s3")
        (self.home / "reply.json").write_text(json.dumps(reply(edges=ASKED)), encoding="utf-8")
        out = v3.handle({"v": 1, "op": "read", "task": "kinship_text", "text": "The story in question.",
                         "source": "asked", "world": self.world, "context": {"question": ["Kim", "Mona"]}},
                        {v3.ENV: str(self.home)})
        for part in ("answer", "proposal"):
            self.assertEqual((out[part]["status"], out[part]["held"]), ("held", [NIECE]))

    def test_a_rule_from_before_can_be_challenged(self):
        self.asked()
        for i in range(1, 4):
            self.add(f"s{i}")
        self.before("Omid", story="s1")
        self.assertEqual(self.challenge("Omid", ok=False, story="s3")["reason"], "not_independent")
        self.assertTrue(self.challenge("Reza", story="s3")["held"])
        self.assertEqual(self.answer()["status"], "held")

    def test_many_challenges_stay_within_the_limit_of_support_sets(self):
        self.prepare(confirmed=True)
        many = 13                                                          # 78 pairs, and 64 are allowed
        for i in range(many):
            self.add(f"c{i}")
            self.assertEqual(self.challenge(f"P{i}", story=f"c{i}")["held"], i > 0)
        for i in range(many):
            self.direct("withdraw", story=f"c{i}", by="Mina")
            self.assertEqual(self.answer()["status"], "held" if many - 1 - i > 1 else "answered")

    def test_what_cannot_be_challenged_is_refused(self):
        self.prepare()
        self.assertEqual(self.challenge("Reza", COUSIN, ok=False, story="s3")["reason"], "not_found")
        self.assertEqual(self.challenge("Reza", ok=False, story="none")["reason"], "unknown_story")
        self.challenge("Reza", story="s3")
        self.assertEqual(self.challenge("Reza", story="s3")["status"], "already_challenged")
        for op, bad in (("challenge", {"rule": PAIR, "by": "M", "story": "s3"}), ("challenge", {"rule": NIECE, "by": "M"}),
                        ("challenge", {"rule": NIECE, "story": "s3"}),
                        ("challenge", {"rule": NIECE, "by": "M", "story": "s3", "reference": "x"}),
                        ("withdraw", {"by": "M", "challenge": PAIR}),
                        ("withdraw", {"by": "M", "challenge": NIECE, "rule": PAIR}),
                        ("withdraw", {"by": "M", "challenge": NIECE, "source": "s3"})):
            with self.subTest(op=op, bad=bad), self.assertRaises(ValueError):
                self.direct(op, **bad)
        self.cli("challenge", "--rule", *NIECE, "--story", "s3", code=2)   # no --by


if __name__ == "__main__":
    unittest.main()
