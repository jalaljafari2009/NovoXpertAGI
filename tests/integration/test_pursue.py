# SPDX-License-Identifier: MIT
"""Follow one goal with the stored graph, one new process per step.

A stub worker stands in for a local install. Stories, people and rules are invented.
Nothing here runs or measures ERGT.
"""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import threading
import unittest
from unittest import mock

from applications.cli import v3
from core.orchestration.world import World
sys.path.insert(0, str(Path(__file__).parent))
import test_draft_command as base  # noqa: E402

ASKED, SAME, CHAIN, PAIR = base.ASKED, base.SAME, base.CHAIN, base.PAIR
QUESTION = "What is the father of a mother?"


class Pursue(unittest.TestCase):
    setUp, cli, direct, read, confirm, story, rival = (getattr(base.DraftCommand, name) for name in (
        "setUp", "cli", "direct", "read", "confirm", "story", "rival"))

    def teach(self, *rule, by="Omid", **origin):
        out = self.direct("teach", rule=list(rule), by=by, **(origin or {"reference": "a table"}))
        self.assertTrue(out["ok"], out)

    def rest(self):
        """Everything in the journal except the goals."""
        with World(self.world) as w:
            return [r for r in w.project(v3.OWNER)["records"] if r["origin"] != "pursuit"]

    def goals(self):
        with World(self.world) as w:
            return [r for r in w.project(v3.OWNER)["records"] if r["origin"] == "pursuit"]

    def pursue(self, *people, budget=2, **options):
        """One step in a new process. No step may change anything but its own goal."""
        before = self.rest()
        extra = [x for k, v in options.items() for x in ("--" + k, v)]
        out = self.cli("pursue", "--question", *(people or ("Dan", "Fred")), "--budget", str(budget), *extra)
        self.assertEqual(self.rest(), before)
        return out

    def unchanged(self, *people, **options):
        """A step that must not write a single byte."""
        before = Path(self.world).read_bytes()
        out = self.pursue(*people, **options)
        self.assertEqual(Path(self.world).read_bytes(), before)
        return out

    def brief(self, out):
        return out["status"], out.get("reason"), out["spent"]

    # The rows of the task ----------------------------------------------------
    def test_an_answer_finishes_the_goal_and_names_its_support(self):
        self.story("asked", ASKED)
        self.teach(*PAIR, "grandfather")
        out = self.pursue()
        self.assertEqual((out["status"], out["relation"], out["spent"], out["budget"]), ("done", "grandfather", 0, 2))
        self.assertEqual([f["relation"] for f in out["facts"]], [list(e) for e in ASKED])
        self.assertEqual([(r["rule"], r["state"]) for r in out["rules"]], [([*PAIR, "grandfather"], "provisional")])
        self.assertEqual(self.unchanged(), out)
        goal, = self.goals()
        self.assertEqual(goal["payload"]["rests_on"], {"relations": [[*e, "asked"] for e in ASKED],
                                                       "rules": [[*PAIR, "grandfather"]]})

    def test_one_missing_rule_is_asked_once(self):
        self.story("asked", ASKED)
        self.story("same", SAME)
        draft = self.direct("draft", question=["Dan", "Fred"])
        out = self.pursue()
        self.assertEqual((out["status"], out["spent"], out["ask"]), ("asked", 1, QUESTION))
        for name in ("missing_rule", "ask", "rivals", "rivals_complete", "could_settle", "most_frequent"):
            self.assertEqual(out[name], draft[name], name)
        self.assertEqual(self.unchanged(), dict(out, status="waiting"))
        self.assertEqual(self.unchanged(), dict(out, status="waiting"))

    def test_unrelated_teaching_does_not_ask_again(self):
        self.story("asked", ASKED)
        self.pursue()
        self.teach("aunt", "son", "cousin")
        self.assertEqual(self.brief(self.unchanged()), ("waiting", "no_story_can_settle", 1))

    def test_an_open_question_is_kept_when_another_would_now_be_chosen(self):
        self.story("asked", ASKED)
        self.assertEqual(self.pursue()["missing_rule"], PAIR)
        self.story("more", [("Dan", "aunt", "Ida"), ("Ida", "brother", "Fred")])
        self.assertEqual(self.direct("draft", question=["Dan", "Fred"])["missing_rule"], ["aunt", "brother"])
        out = self.unchanged()
        self.assertEqual((out["status"], out["missing_rule"], out["spent"]), ("waiting", PAIR, 1))

    def test_new_teaching_moves_the_goal_on(self):
        self.story("asked", CHAIN)
        self.teach("father", "brother", "uncle")
        out = self.pursue("Dan", "Gil")
        self.assertEqual((out["status"], out["missing_rule"], out["spent"]), ("asked", ["mother", "uncle"], 1))
        self.teach("mother", "uncle", "great-uncle")
        out = self.pursue("Dan", "Gil")
        self.assertEqual((out["status"], out["relation"], out["spent"]), ("done", "great-uncle", 1))

    def test_a_withdrawal_plans_again_and_says_that_the_answer_fell(self):
        self.story("asked", ASKED)
        self.story("same", SAME)
        self.teach(*PAIR, "grandfather", story="same")
        self.assertEqual(self.pursue()["status"], "done")
        self.direct("withdraw", story="same", by="Sara")
        out = self.pursue()
        self.assertEqual((out["status"], out["ask"], out["spent"]), ("asked", QUESTION, 1))
        self.assertEqual(out["no_longer_supported"], {"relation": "grandfather", "lost": [[*PAIR, "grandfather"]]})
        self.assertEqual(self.unchanged(), dict(out, status="waiting"))       # said until there is a new answer
        self.teach(*PAIR, "grandfather")
        self.assertNotIn("no_longer_supported", self.pursue())

    def test_a_withdrawn_relation_under_an_open_question(self):
        self.story("asked", ASKED)
        self.pursue()
        self.direct("withdraw", relation=list(ASKED[1]), by="Sara")
        out = self.pursue()
        self.assertEqual(self.brief(out), ("stopped", "no_path", 1))
        self.assertEqual(self.unchanged(), out)
        self.story("again", ASKED, "Told once more.")          # the question was never answered
        out = self.pursue()
        self.assertEqual((out["status"], out["ask"], out["spent"]), ("waiting", QUESTION, 1))

    def test_a_rule_under_doubt_is_asked_for_once_and_shown(self):
        self.story("asked", ASKED)
        self.story("same", SAME)
        self.teach(*PAIR, "grandfather")
        self.assertEqual(self.pursue()["status"], "done")
        doubt = self.direct("challenge", rule=[*PAIR, "grandfather"], story="same", by="Reza", note="not so")
        self.assertTrue(doubt["ok"] and doubt["held"], doubt)
        ask = self.direct("ask", question=["Dan", "Fred"])
        self.assertEqual(ask["status"], "held")
        stopped = self.pursue(budget=0)
        self.assertEqual(self.brief(stopped), ("stopped", "budget_spent", 0))
        self.assertEqual(stopped["held"], ask["held"])
        out = self.pursue()
        self.assertEqual((out["status"], out["missing_rule"], out["ask"], out["spent"]), ("asked", PAIR, QUESTION, 1))
        self.assertEqual(out["held"], ask["held"])
        self.assertEqual(out["held"][0]["challenged_by"][0]["by"], "Reza")
        self.assertEqual(out["no_longer_supported"], {"relation": "grandfather", "lost": [[*PAIR, "grandfather"]]})
        self.assertNotIn("relation", out)                      # the doubted answer is not given
        self.assertEqual(self.unchanged(), dict(out, status="waiting"))
        self.teach(*PAIR, "grandfather", by="Omid", reference="a table")       # a repetition is no answer
        self.assertEqual(self.unchanged(), dict(out, status="waiting"))
        self.story("third", [("Kim", "mother", "Lea"), ("Lea", "father", "Max")])
        self.teach(*PAIR, "grandfather", by="Sara", story="third")
        done = self.pursue()
        self.assertEqual((done["status"], done["relation"], done["spent"]), ("done", "grandfather", 1))
        self.assertNotIn("held", done)

    def test_it_stops_with_a_reason(self):
        self.story("asked", CHAIN)
        self.story("same", SAME)
        self.assertEqual(self.brief(self.pursue("Dan", "Gil")), ("stopped", "several_rules_needed", 0))
        self.assertEqual(self.brief(self.pursue("Gil", "Dan")), ("stopped", "no_path", 0))
        self.assertEqual(self.brief(self.pursue(budget=0)), ("stopped", "budget_spent", 0))
        self.teach(*PAIR, "grandfather")
        self.rival(*PAIR, "uncle")
        self.assertEqual(self.brief(self.pursue()), ("stopped", "conflict", 0))
        self.assertEqual(self.brief(self.pursue("Dan", "Gil")), ("stopped", "conflicting_rules", 0))

    def test_the_budget_covers_the_whole_goal(self):
        self.story("asked", ASKED)
        self.story("same", SAME)
        self.assertEqual(self.pursue(budget=1)["status"], "asked")
        self.teach(*PAIR, "grandfather", story="same")
        self.assertEqual(self.pursue(budget=1)["status"], "done")
        self.direct("withdraw", rule=PAIR, by="Omid")
        out = self.pursue(budget=1)
        self.assertEqual(self.brief(out), ("stopped", "budget_spent", 1))
        self.assertEqual((out["missing_rule"], out["no_longer_supported"]["relation"]), (PAIR, "grandfather"))
        self.assertNotIn("ask", out)                           # not asked, so not shown as asked
        self.assertEqual(self.unchanged(budget=1), out)
        self.assertEqual(self.brief(self.pursue(budget=2))[::2], ("asked", 2))

    # The four additions of the owner -----------------------------------------
    def test_the_same_answer_on_other_rules_stays_done(self):
        self.story("asked", [*ASKED, ("Dan", "aunt", "Ida"), ("Ida", "brother", "Fred")])
        self.teach(*PAIR, "grandfather")
        self.teach("aunt", "brother", "grandfather", reference="another table")
        first = self.pursue()["rules"][0]["rule"]
        self.direct("withdraw", rule=first[:2], by="Sara")
        out = self.pursue()
        self.assertEqual((out["status"], out["relation"], out["support_changed"]),
                         ("done", "grandfather", {"lost": [first]}))
        goal, = self.goals()
        self.assertEqual(goal["payload"]["rests_on"]["rules"], [out["rules"][0]["rule"]])
        self.assertNotEqual(out["rules"][0]["rule"], first)

    def test_a_changed_answer_shows_the_old_and_the_new_one(self):
        self.story("asked", ASKED)
        self.teach(*PAIR, "uncle")
        self.pursue()
        self.direct("withdraw", rule=PAIR, by="Sara")
        self.teach(*PAIR, "grandfather")
        out = self.pursue()
        change = {"old": "uncle", "new": "grandfather", "lost": [[*PAIR, "uncle"]]}
        self.assertEqual((out["status"], out["relation"], out["answer_changed"]), ("done", "grandfather", change))
        self.assertEqual(self.unchanged(), out)

    def test_a_changed_answer_is_shown_after_a_question_in_between_too(self):
        self.story("asked", ASKED)
        self.teach(*PAIR, "uncle")
        self.pursue()
        self.direct("withdraw", rule=PAIR, by="Sara")
        self.assertEqual(self.pursue()["status"], "asked")
        self.teach(*PAIR, "grandfather")
        out = self.pursue()
        self.assertEqual((out["answer_changed"]["old"], out["answer_changed"]["new"]), ("uncle", "grandfather"))

    def test_a_budget_below_what_is_spent_changes_nothing(self):
        self.story("asked", ASKED)
        self.pursue()
        self.teach(*PAIR, "grandfather")
        self.assertEqual(self.brief(self.unchanged(budget=0)), ("stopped", "budget_spent", 1))
        self.assertEqual(self.pursue(budget=1)["status"], "done")

    def test_a_stop_after_the_write_shows_the_question_again(self):
        self.story("asked", ASKED)
        with mock.patch.object(v3.json, "dumps", side_effect=KeyboardInterrupt), \
                mock.patch("core.orchestration.world.canonical", base.json.JSONEncoder(
                    sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode), \
                self.assertRaises(KeyboardInterrupt):
            v3.main(["pursue", "--world", self.world, "--question", "Dan", "Fred", "--budget", "2"])
        self.assertEqual([g["payload"]["spent"] for g in self.goals()], [1])
        out = self.unchanged()
        self.assertEqual((out["status"], out["ask"], out["spent"]), ("waiting", QUESTION, 1))

    def test_a_stop_before_the_write_spends_nothing(self):
        self.story("asked", ASKED)
        with mock.patch.object(World, "admit", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.direct("pursue", question=["Dan", "Fred"], budget=2)
        self.assertEqual(self.goals(), [])
        self.assertEqual(self.brief(self.pursue())[::2], ("asked", 1))

    # Around the edges ----------------------------------------------------------
    def beside(self, op, **fields):
        """One step of the goal. In its middle another command starts, which has to wait for its end."""
        from applications.cli import pursue
        self.story("asked", ASKED)
        draft, late = pursue.draft, []

        def slow(*args):
            if not late:
                late.append(threading.Thread(target=lambda: late.append(self.direct(op, **fields))))
                late[0].start()
                late[0].join(.3)
                self.assertTrue(late[0].is_alive())
            return draft(*args)
        with mock.patch.object(pursue, "draft", slow):
            mine = self.direct("pursue", question=["Dan", "Fred"], budget=2)
        late[0].join()
        return mine, late[1]

    def test_two_writers_never_charge_one_question_twice(self):
        for budget in (2, 3):
            with self.subTest(budget=budget):
                mine, other = self.beside("pursue", question=["Dan", "Fred"], budget=budget)
                self.assertEqual((self.brief(mine)[::2], self.brief(other)[::2]), (("asked", 1), ("waiting", 1)))
                self.assertEqual(self.brief(self.unchanged())[::2], ("waiting", 1))
            self.setUp()

    def test_a_rule_taught_while_a_step_is_planned_comes_after_it(self):
        mine, other = self.beside("teach", rule=[*PAIR, "grandfather"], by="Omid", reference="a table")
        self.assertEqual((self.brief(mine)[::2], other["status"]), (("asked", 1), "taught"))
        self.assertEqual(self.brief(self.pursue())[::2], ("done", 1))

    def test_a_writer_that_waited_too_long_says_so_and_changes_nothing(self):
        self.story("asked", ASKED)
        before, opened = Path(self.world).read_bytes(), sqlite3.connect
        for op, fields in (("withdraw", {"story": "asked"}), ("teach", {"rule": [*PAIR, "uncle"], "reference": "a table"})):
            for held in ("BEGIN IMMEDIATE", "BEGIN"):
                with self.subTest(op, held=held), closing(opened(self.world, isolation_level=None)) as other:
                    other.execute(held)
                    other.execute("SELECT * FROM meta").fetchall()
                    with mock.patch.object(sqlite3, "connect", lambda *a, timeout, **k: opened(*a, timeout=.1, **k)):
                        out = self.direct(op, by="Mina", **fields)
                    self.assertEqual((out["ok"], out["status"], out["reason"]), (False, "refused", "world_busy"))
                self.assertEqual(Path(self.world).read_bytes(), before)

    def test_a_locked_journal_is_told_from_a_broken_one_in_python_3_10_too(self):
        """An error made here has no ``sqlite_errorcode``, like every error before Python 3.11."""
        self.story("asked", ASKED)
        for text, reason in (*((text, "world_busy") for text in v3.LOCKED), ("disk I/O error", "world_unusable"),
                             ("file is not a database", "world_unusable")):
            error = sqlite3.OperationalError(text)
            self.assertFalse(hasattr(error, "sqlite_errorcode"))
            for place in ("_open", "one_state"):                          # Opening the journal wraps the error.
                with self.subTest(text, place=place), mock.patch.object(World, place, side_effect=error):
                    self.assertEqual(self.direct("ask", question=["Dan", "Fred"])["reason"], reason)

    def test_goals_are_kept_apart(self):
        self.story("asked", ASKED)
        self.story("same", SAME)
        self.assertEqual(self.pursue()["spent"], 1)
        self.assertEqual(self.pursue("Lena", "Omar")["spent"], 1)              # the documented limit: asked again
        self.assertEqual(self.pursue(source="asked")["spent"], 1)
        self.assertEqual(len(self.goals()), 3)

    def test_malformed_requests(self):
        self.story("asked", ASKED)
        self.cli("pursue", "--question", "Dan", "Fred", code=2)
        self.cli("pursue", "--question", "Dan", "Fred", "--budget", "-1", code=2)
        self.cli("pursue", "--question", "Dan", "Fred", "--budget", "2", "--by", "Mina", code=2)
        for bad in ({}, {"budget": True}, {"budget": "2"}, {"budget": 2, "by": "Mina"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.direct("pursue", question=["Dan", "Fred"], **bad)
        with self.assertRaises(ValueError):
            self.direct("ask", question=["Dan", "Fred"], budget=2)

    def test_one_goal_over_many_restarts(self):
        """Two rules are learned, one source falls, and the plan takes another way to the answer."""
        goal, seen = ("Dan", "Gil"), []

        def step(budget=3):
            out = self.pursue(*goal, budget=budget)
            seen.append((out["status"], out.get("missing_rule"), out.get("relation"), out["spent"]))
            return out
        self.story("asked", CHAIN)
        self.story("same", SAME)
        step()
        self.teach("father", "brother", "uncle", story="same", by="Mina")
        step()
        step()
        self.teach("mother", "uncle", "great-uncle")
        step()
        self.direct("withdraw", story="same", by="Sara")
        fallen = step()
        self.teach(*PAIR, "grandfather")
        step()
        self.teach("grandfather", "brother", "great-uncle")
        last = step()
        self.assertEqual(seen, [
            ("stopped", None, None, 0), ("asked", PAIR, None, 1), ("waiting", PAIR, None, 1),
            ("done", None, "great-uncle", 1), ("asked", ["father", "brother"], None, 2),
            ("waiting", ["father", "brother"], None, 2), ("done", None, "great-uncle", 2)])
        self.assertEqual(fallen["no_longer_supported"],
                         {"relation": "great-uncle", "lost": [["father", "brother", "uncle"]]})
        self.assertEqual({tuple(r["rule"]) for r in last["rules"]},
                         {(*PAIR, "grandfather"), ("grandfather", "brother", "great-uncle")})


if __name__ == "__main__":
    unittest.main()
