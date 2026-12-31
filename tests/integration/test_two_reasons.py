# SPDX-License-Identifier: MIT
"""One fact with two complete reasons, (a and b) or (c and d). What is left when some of them are withdrawn?

With commands the fact is a rule that two people taught: a and c are the stories, b and d are the notes that
Omid and Sara taught it. There c has a text of its own, or it is the text of a under another name. In the journal
c can also be a record that was made from a. Each state stands with and without an unrelated fact beside it.

A state is missing here when an older test holds it. Stories, people and rules are invented.
"""
from itertools import permutations
from pathlib import Path
import sys
import unittest

from applications.cli import v3
from core.orchestration.composition import confirmed_rules, rules
from core.orchestration.world import World
sys.path.insert(0, str(Path(__file__).parent))
import test_provisional_rules as people  # noqa: E402
import test_world_roots as journal  # noqa: E402

NIECE, PAIR, ONE = people.NIECE, tuple(people.PAIR), people.ONE
FAR, OTHER = [("Dan", "mother", "Eva"), ("Eva", "father", "Fred")], ["mother", "father", "grandfather"]
FALLS = None


class ByCommand(unittest.TestCase):
    setUp, direct, add, story, teach, withdraw_check = (getattr(people.ProvisionalRules, name) for name in (
        "setUp", "direct", "add", "story", "teach", "withdraw_check"))
    WITHDRAW = {"a": lambda self: self.direct("withdraw", story="one", by="Mina"), "b": lambda self: self.withdraw_check("Omid"),
                "c": lambda self: self.direct("withdraw", story="two", by="Mina"), "d": lambda self: self.withdraw_check("Sara")}

    def start(self, text_of_c, unrelated):
        self.setUp()
        self.story("one", ONE, "The first story.")
        self.story("two", ONE, text_of_c)
        if unrelated:
            self.story("far", FAR, "A story about somebody else.")
            self.teach("Vera", OTHER, story="far")
        self.teach("Omid", story="one")
        self.teach("Sara", story="two")

    def fact(self):
        """(how the fact stands, who still has a note on it, the unrelated rule)"""
        with World(self.world) as w:
            table, sure = rules(w, v3.OWNER, v3.GRAPH_SCOPE), confirmed_rules(w, v3.OWNER, v3.GRAPH_SCOPE)
            notes = {r["payload"]["taught_by"] for r in w.project(v3.OWNER, v3.GRAPH_SCOPE)["records"]
                     if r["payload"].get("rule") == NIECE and r["kind"] == "observation"}
        stands = list(table.get(PAIR, ())) == ["niece"]
        return ("confirmed" if tuple(NIECE) in sure else "provisional") if stands else FALLS, notes, list(table.get(tuple(OTHER[:2]), ()))

    def look(self, text_of_c, states):
        for gone, unrelated, expected in states:
            for order in permutations(gone):
                with self.subTest(withdrawn=order, unrelated=unrelated):
                    self.start(text_of_c, unrelated)
                    for name in order:
                        self.WITHDRAW[name](self)
                    notes = {who for name, who in (("b", "Omid"), ("d", "Sara")) if name not in gone}
                    self.assertEqual(self.fact(), (expected, notes, ["grandfather"] if unrelated else []))

    def test_two_texts(self):
        self.look("Another story.", [("a", False, "provisional"), ("c", False, "provisional"), ("ac", False, FALLS)])

    def test_the_same_text_under_another_name(self):
        self.look("The  first\nstory. ", [
            ("", False, "provisional"), *((gone, unrelated, FALLS) for gone in ("a", "c", "ac", "bd") for unrelated in (False, True))])

    def test_an_unrelated_withdrawal_changes_nothing_that_is_said_about_the_fact(self):
        self.start("Another story.", unrelated=True)
        self.story("asked", people.ASKED, "The story in question.")
        about = lambda *two: self.direct("ask", question=list(two))
        before = about("Kim", "Mona")
        self.assertEqual((before["status"], before["relation"], about("Dan", "Fred")["relation"]), ("answered", "niece", "grandfather"))
        out = self.direct("withdraw", story="far", by="Mina")
        self.assertEqual((out["status"], out["target"]["rules_stopped"]), ("withdrawn", [OTHER]))
        self.assertEqual((about("Kim", "Mona"), about("Dan", "Fred")["status"]), (before, "missing"))
        self.assertEqual(self.fact(), ("confirmed", {"Omid", "Sara"}, []))


class InTheJournal(unittest.TestCase):
    """The same fact as the journal alone holds it. No command stores a reason anew after a withdrawal."""

    def look(self, store_c, origin_of_c, states):
        for gone, stands, left in states:
            for order in permutations(gone):
                for unrelated in (False, True):
                    with self.subTest(withdrawn=order, unrelated=unrelated), World(":memory:") as w:
                        for name in "abd" + "xy" * unrelated:
                            journal.observe(w, name, name.upper())
                        store_c(w)
                        journal.teach(w, "fact", ["A", "B"], [origin_of_c, "D"])
                        if unrelated:
                            journal.teach(w, "other", ["X", "Y"])
                        for name in order:
                            w.withdraw(journal.OWNER, "verifier:x", "verifier:x/" + name, 1)
                        records = {r["payload"]["name"] for r in w.project(journal.OWNER, journal.SCOPE)["records"]
                                   if r["kind"] == "observation"}
                        self.assertEqual((journal.lessons(w), records), (
                            {*["fact"] * stands, *["other"] * unrelated}, {*left, *"xy" * unrelated}))

    def test_two_records(self):
        self.look(lambda w: journal.observe(w, "c", "C"), "C", [
            ("", True, "abcd"), ("a", True, "bcd"), ("c", True, "abd"), ("ac", False, "bd"), ("bd", False, "ac"),
            ("ad", False, "bc"), ("bc", False, "ad")])          # One half of each reason does not make a whole one.

    def test_a_record_made_from_the_other(self):
        """The copy falls with a, and a does not fall with the copy."""
        self.look(lambda w: journal.copy(w, "c", "a"), "A", [
            ("", True, "abcd"), ("a", False, "bd"), ("c", True, "abd"), ("ac", False, "bd"), ("bd", False, "ac")])


if __name__ == "__main__":
    unittest.main()
