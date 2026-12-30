# SPDX-License-Identifier: MIT
"""One number in a shared file stands for one teaching (T56).

A file names every teaching by a number. ``share`` looks at what a number stands for, and not only
at whose number it is. So a corrected rule gets a number of its own, and what came to Ben under one
number for two teachings is not passed on. People, stories and rules are invented. Nothing here opens a
connection, and nothing here runs or measures ERGT.
"""
import json
from pathlib import Path
import random
import shlex
import subprocess
import sys
import unittest
from unittest import mock

from adapters.readers import sharing
from applications.cli.share import _command
from applications.cli.v3 import GRAPH_SCOPE, OWNER
from core.orchestration.world import Key, World, digest
sys.path.insert(0, str(Path(__file__).parent))
import test_shared_rule as people  # noqa: E402

PAIR, NIECE, COUSIN, NOTHING, sealed = people.PAIR, people.NIECE, people.COUSIN, people.NOTHING, people.sealed
AUNT = ["mother", "sister", "aunt"]
HAS_AUNT = ("Nora", "Sara")
INVENTED = "text:" + "0" * 64


def numbers(content):
    record = json.loads(content)
    return record["checks"] if record["kind"] == "withdrawal" else [t["check"] for t in record["teachings"]]


class OneNumber(unittest.TestCase):
    brain, lesson = people.SharedRule.brain, people.SharedRule.lesson

    def setUp(self):
        people.SharedRule.setUp(self)
        self.empty = self.brain("empty")
        self.empty.tell("mothers", [("Nora", "mother", "Lea"), ("Lea", "sister", "Sara")])
        self.alice = self.brain("alice", self.empty)
        self.alice.tell("north")
        self.alice.teach("Omid", "north")
        self.good = self.alice.share()
        self.other = sealed(self.good, publisher="mallory", rule=AUNT)

    def someone(self, name, *files):
        """A new person who received these files: (content, sender)."""
        brain = self.brain(name, self.empty)
        for content, sender in files:
            brain.receive(content, sender)
        return brain

    def both(self, brain):
        """What this person answers with the rule of Alice and with the other one."""
        return brain.answer()[:2], brain.ask(*HAS_AUNT)["relation"]

    def run_as_printed(self, command):
        words = shlex.split(command)                                          # As a POSIX shell reads it, Git Bash too.
        self.assertEqual(words[:2], ["python", "-B"])
        done = subprocess.run([sys.executable, "-B", str(people.ROOT / words[2]), *words[3:]], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    # Alice corrects herself -------------------------------------------------------------------
    def test_a_corrected_rule_gets_a_number_of_its_own(self):
        """Nobody means harm here. She taught ``niece``, and ``cousin`` is right."""
        dave = self.someone("dave", (self.good, "alice"))
        out = self.alice.direct("withdraw", rule=PAIR, by="Omid")
        self.assertEqual(out["takeback_to_send"], [{"rule": NIECE, "as": "alice"}])
        self.alice.teach("Omid", "north", COUSIN)
        two = self.alice.share(COUSIN)
        self.assertFalse(set(numbers(self.good)) & set(numbers(two)))
        self.assertEqual(self.alice.share(COUSIN), two)                                # The same file, however often.
        self.assertEqual(dave.receive(two, "alice")["teachings"], {"new": 1})
        self.assertEqual(dave.answer()[0], "conflict")                                 # Two rules, and Dave sees both.
        back = self.alice.take_back(NIECE)
        self.assertEqual(numbers(back), numbers(self.good))
        dave.receive(back, "alice")
        self.assertEqual(dave.answer()[:2], ("answered", "cousin"))
        dave.receive(self.alice.take_back(COUSIN), "alice")
        self.assertEqual(dave.answer(), NOTHING)

    def test_who_forgot_the_takeback_is_still_reminded_after_the_correction(self):
        self.alice.direct("withdraw", rule=PAIR, by="Omid")
        self.alice.teach("Omid", "north", COUSIN)
        self.alice.share(COUSIN)
        out = self.alice.receive(self.other, "mallory")
        self.assertEqual(out["takeback_to_send"], [{"rule": NIECE, "as": "alice"}])

    # Ben passes on what came to him -------------------------------------------------------------
    def test_two_rules_under_one_number_are_not_passed_on_and_the_refusal_says_how_it_ends(self):
        for files in ([(self.good, "alice"), (self.other, "mallory")], [(self.other, "mallory"), (self.good, "alice")]):
            for mine, wrong in ((NIECE, "mallory"), (AUNT, "alice")):
                ben = self.someone("ben", *files)
                self.assertEqual(self.both(ben), (("answered", "niece"), "aunt"))        # Here each sender has numbers of their own.
                before = ben.digest()
                for rule in (NIECE, AUNT):
                    out = ben.share(rule, ok=False)
                    self.assertEqual((out["reason"], out["rule"]), ("number_used_twice", rule))
                    self.assertEqual([(u["rule"], u["from"]) for u in out["used_for"]], [(NIECE, ["alice"]), (AUNT, ["mallory"])])
                self.assertEqual(ben.digest(), before)
                command = next(u["command"] for u in out["used_for"] if u["from"] == [wrong])
                self.run_as_printed(command)
                dave = self.someone("dave", (ben.share(mine), "ben"))
                self.assertEqual(self.both(dave), ((("answered", "niece"), None) if mine == NIECE else (NOTHING[:2], "aunt")))
                self.assertEqual(self.both(ben), self.both(dave))

    def test_the_same_teaching_from_two_people_is_no_contradiction(self):
        cleo = self.someone("cleo", (self.good, "alice"))
        ben = self.someone("ben", (self.good, "alice"), (cleo.share(), "cleo"))
        self.assertEqual(numbers(ben.share()), numbers(self.good))

    def test_the_same_rule_with_an_invented_origin(self):
        """Which of the two was passed on used to depend on how the sender's name is spelled."""
        teaching = json.loads(self.good)["teachings"][0]
        for name in ("aaron", "mallory", "zoe"):
            fake = sealed(self.good, publisher=name, teachings=[dict(teaching, origins=[INVENTED])])
            for files in ([(self.good, "alice"), (fake, name)], [(fake, name), (self.good, "alice")]):
                ben = self.someone("ben", *files)
                out = ben.share(ok=False)
                self.assertEqual(out["reason"], "number_used_twice")
                self.assertEqual(sorted((u["rule"], u["from"]) for u in out["used_for"]), sorted([(NIECE, ["alice"]), (NIECE, [name])]))
                self.run_as_printed(next(u["command"] for u in out["used_for"] if u["from"] == [name]))
                self.assertEqual(json.loads(ben.share())["teachings"], [teaching])

    def test_the_way_through_two_three_and_five_people(self):
        """At every place somebody sends the other rule, before or after the right one."""
        for length in (2, 3, 5):
            for place in range(length):
                for first in (True, False) if length < 5 else (place % 2 == 0,):
                    with self.subTest(length=length, place=place, first=first):
                        content, sender, way = self.good, "alice", []
                        for i in range(length):
                            files = [(content, sender)]
                            if i == place:
                                files.insert(0 if first else 1, (self.other, "mallory"))
                            person = self.someone(f"p{i}", *files)
                            if i == place:
                                self.assertEqual(person.share(ok=False)["reason"], "number_used_twice")
                                person.direct("withdraw", rule=AUNT[:2], by=person.name, **{"from": "mallory"})
                            content, sender = person.share(), person.name
                            way.append(person)
                        dave = self.someone("dave", (content, sender))
                        self.assertEqual(self.both(dave), (("answered", "niece"), None))
                        back, sender = self.alice.take_back(), "alice"                  # And the whole way back.
                        for person in way:
                            self.assertEqual(person.receive(back, sender)["takeback_to_send"], [{"rule": NIECE, "as": person.name}])
                            back, sender = person.take_back(), person.name
                        dave.receive(back, sender)
                        self.assertEqual(self.both(dave), (NOTHING[:2], None))

    def test_dave_loses_exactly_the_rule_that_ben_takes_back(self):
        fresh = sealed(self.other, teachings=[{"check": "a" * 32, "origins": [INVENTED]}])
        for gone, left in ((NIECE, (NOTHING[:2], "aunt")), (AUNT, (("answered", "niece"), None))):
            ben = self.someone("ben", (self.good, "alice"), (fresh, "mallory"))
            dave = self.someone("dave", (ben.share(), "ben"), (ben.share(AUNT), "ben"))
            self.assertEqual(self.both(dave), (("answered", "niece"), "aunt"))
            dave.receive(ben.take_back(gone), "ben")
            self.assertEqual(self.both(dave), left)

    def test_a_number_that_went_out_for_another_rule_needs_another_name(self):
        """The wrong rule came first, and Ben had passed it on already. Dave refuses the number from him for good."""
        ben = self.someone("ben", (self.other, "mallory"))
        dave = self.someone("dave", (ben.share(AUNT), "ben"))
        ben.receive(self.good, "alice")
        self.assertEqual([u.get("passed_on_as") for u in ben.share(ok=False)["used_for"]], [None, None, "ben"])
        out = ben.direct("withdraw", rule=AUNT[:2], by="ben", **{"from": "mallory"})
        self.assertEqual(out["takeback_to_send"], [{"rule": AUNT, "as": "ben"}])
        for taken_back in (False, True):
            if taken_back:
                dave.receive(ben.take_back(AUNT), "ben")
                self.assertEqual(self.both(dave), (NOTHING[:2], None))
            out = ben.share(ok=False)
            self.assertEqual((out["reason"], [(u["rule"], u.get("from"), u.get("passed_on_as")) for u in out["used_for"]]),
                             ("number_used_twice", [(NIECE, ["alice"], None), (AUNT, None, "ben")]))
        self.assertIn('--as ben-2', out["command"])
        content = self.run_as_printed(out["command"]).strip()
        dave.receive(content, "ben-2")
        self.assertEqual(self.both(dave), (("answered", "niece"), None))
        self.assertIn('--as ben-3', ben.share(ok=False)["command"])                     # Every proposed name is unused.

    def test_the_same_rule_went_out_with_another_origin(self):
        """Ben passed on what Alice sent and withdrew it. What came later has her number and rule, and another origin."""
        ben = self.someone("ben", (self.good, "alice"))
        dave = self.someone("dave", (ben.share(), "ben"))
        teaching = json.loads(self.good)["teachings"][0]
        ben.receive(sealed(self.good, publisher="mallory", teachings=[dict(teaching, origins=[INVENTED])]), "mallory")
        out = ben.direct("withdraw", rule=PAIR, by="ben", **{"from": "alice"})
        self.assertEqual(out["takeback_to_send"], [{"rule": NIECE, "as": "ben"}])
        for taken_back in (False, True):
            if taken_back:
                dave.receive(ben.take_back(), "ben")
            out = ben.share(ok=False)
            self.assertEqual((out["reason"], [(u.get("from"), u.get("passed_on_as")) for u in out["used_for"]]),
                             ("number_used_twice", [(["mallory"], None), (None, "ben")]))
        dave.receive(ben.share(name="ben-2"), "ben-2")
        self.assertEqual(self.both(dave), (("answered", "niece"), None))

    def test_one_number_in_two_scopes(self):
        """That stopped ``share`` with an error. A number belongs to one scope."""
        ben = self.someone("ben", (self.good, "alice"))
        path = ben.home / "elsewhere.json"
        path.write_text(sealed(self.good, publisher="mallory", scope="elsewhere"), encoding="utf-8")
        ben.direct("receive", file=str(path), scope="elsewhere", accept=True, **{"from": "mallory"})
        for scope in ("elsewhere", GRAPH_SCOPE):
            self.assertEqual(json.loads(ben.share(scope=scope))["scope"], scope)
            self.assertEqual(numbers(ben.direct("share", rule=NIECE, scope=scope, withdraw=True, **{"as": "ben"})["file"]), numbers(self.good))

    # Withdraw only what one sender supplied --------------------------------------------------------
    def test_withdraw_from_one_sender_leaves_the_others(self):
        for order in ((0, 1), (1, 0)):
            ben = self.brain("ben", self.empty)
            ben.tell("west")
            ben.teach("Nima", "west")
            teaching = json.loads(self.good)["teachings"][0]
            files = [(self.good, "alice"), (sealed(self.good, publisher="mallory", teachings=[dict(teaching, origins=[INVENTED])]), "mallory")]
            for i in order:
                ben.receive(*files[i])
            self.assertEqual(sorted(ben.answer()[3]), ["Nima", "alice", "mallory"])
            out = ben.direct("withdraw", rule=PAIR, by="ben", **{"from": "mallory"})
            self.assertEqual((out["status"], out["target"]), ("withdrawn", {"from": "mallory", "rules": [NIECE], "rules_stopped": []}))
            self.assertEqual((ben.answer()[:3], sorted(ben.answer()[3])), (("answered", "niece", "confirmed"), ["Nima", "alice"]))
            ben.receive(*files[1])                                                       # What he threw out stays out.
            self.assertEqual(sorted(ben.answer()[3]), ["Nima", "alice"])
            out = ben.direct("withdraw", ok=False, rule=PAIR, by="ben", **{"from": "mallory"})
            self.assertEqual(out["reason"], "not_found")

    def test_withdraw_from_who_passed_it_on_holds_the_same_teaching_of_the_other(self):
        """Cleo passed on what Alice had sent to Ben too. It is one teaching, so the copy of Alice waits for a release."""
        cleo = self.someone("cleo", (self.good, "alice"))
        for order in (1, -1):
            ben = self.someone("ben", *[(self.good, "alice"), (cleo.share(), "cleo")][::order])
            self.assertEqual(ben.answer()[:2], ("answered", "niece"))
            (waits,) = ben.direct("withdraw", rule=PAIR, by="ben", **{"from": "cleo"})["on_hold"]
            self.assertEqual(ben.answer(), NOTHING)
            ben.direct("release", origin=waits["origin"], by="ben", note="Alice sent it to me herself")
            self.assertEqual((ben.answer()[:2], ben.answer()[3]), (("answered", "niece"), ["alice"]))

    def test_a_stop_at_any_write_is_finished_by_the_same_command(self):
        teaching = json.loads(self.good)["teachings"][0]
        wrong = sealed(self.good, publisher="mallory", teachings=[dict(teaching, check=c * 32, origins=[INVENTED]) for c in "ab"])
        like, plain, stopped, done = self.someone("ben", (self.good, "alice"), (wrong, "mallory")), World._bump, 0, False
        while not done:
            ben, seen = self.brain("ben", like), 0

            def bump(world):
                nonlocal seen
                seen += 1
                if seen > stopped:
                    raise KeyboardInterrupt
                return plain(world)
            fields = {"v": 1, "op": "withdraw", "world": ben.world, "rule": PAIR, "by": "ben", "from": "mallory"}
            with mock.patch.object(World, "_bump", bump):
                try:
                    people.v3.handle(fields, {})
                    done = True
                except KeyboardInterrupt:
                    pass
            people.v3.handle(fields, {})
            self.assertEqual(ben.answer(), ("answered", "niece", "provisional", ["alice"]))
            self.assertEqual(numbers(ben.share()), numbers(self.good))
            stopped += 1
        self.assertGreater(stopped, 3)

    def test_withdraw_from_a_sender_with_very_many_teachings(self):
        """A stored rule names at most ``MAX_SETS`` teachings. The one of Alice came later and is not among them."""
        many = [{"check": f"{i:032x}", "origins": [f"text:{i:064x}"]} for i in range(sharing.MAX_SETS)]
        ben = self.someone("ben", (sealed(self.good, publisher="mallory", teachings=many), "mallory"), (self.good, "alice"))
        out = ben.direct("withdraw", rule=PAIR, by="ben", **{"from": "mallory"})
        self.assertEqual(out["target"], {"from": "mallory", "rules": [NIECE], "rules_stopped": []})
        self.assertEqual(ben.answer(), ("answered", "niece", "provisional", ["alice"]))

    def test_withdraw_from_the_only_sender_ends_the_rule(self):
        ben = self.someone("ben", (self.good, "alice"))
        out = ben.direct("withdraw", rule=PAIR, by="ben", **{"from": "alice"})
        self.assertEqual(out["target"], {"from": "alice", "rules": [NIECE], "rules_stopped": [NIECE]})
        self.assertEqual(ben.answer(), NOTHING)
        self.assertEqual(ben.direct("withdraw", ok=False, rule=PAIR, by="ben", **{"from": "nobody"})["reason"], "not_found")

    def test_withdraw_from_a_sender_never_means_an_own_teaching(self):
        """Somebody here has the same name as the sender."""
        ben = self.brain("ben", self.empty)
        ben.tell("west")
        ben.teach("alice", "west")
        self.assertEqual(ben.direct("withdraw", ok=False, rule=PAIR, by="ben", **{"from": "alice"})["reason"], "not_found")
        ben.receive(self.good, "alice")
        ben.direct("withdraw", rule=PAIR, by="ben", **{"from": "alice"})
        self.assertEqual(ben.answer()[:3], ("answered", "niece", "provisional"))

    def test_from_goes_only_with_a_rule(self):
        for fields in (dict(story="north"), dict(challenge=NIECE), dict(relation=["Kim", "brother", "Lee"]), dict(reference="x")):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.alice.direct("withdraw", by="Omid", **{"from": "alice"}, **fields)
        for name in ("", " ", 3):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.alice.direct("withdraw", by="Omid", rule=PAIR, **{"from": name})

    # The printed command ------------------------------------------------------------------------------
    def test_a_word_from_a_file_never_becomes_part_of_a_command(self):
        """The words of a rule come from somebody else. A person copies the command into a shell."""
        for word in ('x" & del y', "$(id)", "`id`", "a;b", "%PATH%", "a|b", "--by", "x\ny", "it's", "a>b"):
            rule = [word, "sister", "aunt"]
            ben = self.someone("ben", (self.good, "alice"), (sealed(self.other, rule=rule), "mallory"))
            used = ben.share(ok=False)["used_for"]
            entry = next(u for u in used if u["rule"] == rule)
            self.assertNotIn(word, entry["command"].replace("--by ben", ""))
            self.assertIn("--rule FIRST SECOND", entry["command"])
            self.assertIn("brother daughter", next(u for u in used if u["rule"] == NIECE)["command"])

    def test_a_printed_path_arrives_in_every_shell_as_it_was(self):
        """Git Bash drops a backslash outside of quotes, and it makes one out of two inside of them."""
        for path in ("ben.sqlite3", "data/ben.sqlite3", r"C:\data\ben.sqlite3", r"C:\my data\ben.sqlite3", "my data/ben.sqlite3"):
            with self.subTest(path=path):
                words = shlex.split(_command({"world": path}, "share"))
                self.assertEqual(words[-2:], ["--world", path])
        for path in (r"\\server\data\ben.sqlite3", "C:\\data\\", 'a"b', "$HOME/ben.sqlite3", "a;b"):
            with self.subTest(path=path):                                                 # No quotes are right in every shell.
                self.assertTrue(_command({"world": path}, "share").endswith(" --world W"))

    # A journal from before ----------------------------------------------------------------------------------
    def note(self, brain, name, rule, check, identity=None):
        """What an earlier version remembered about a number: the rule that went out first, and no origins."""
        identity = identity or ["check", check]
        with World(brain.world) as w:
            w.admit(Key(OWNER, sharing.STORE, sharing.SHARE, digest([name, identity, 0])[:32], 1), "decision", GRAPH_SCOPE, {
                "schema": sharing.SHARE, "as": name, "identity": identity, "rule": rule, "check": check, "count": 0,
                "taken_back": False}, {"provider": "local-share"}, "proposed")

    def test_an_earlier_version_gave_out_both_under_one_number(self):
        (check,) = numbers(self.good)
        for first, second, sender in ((NIECE, AUNT, "mallory"), (AUNT, NIECE, "alice")):
            for wrong, right in ((first, second), (second, first)):
                with self.subTest(noted=first, wrong=wrong):
                    ben = self.someone("ben", (self.good, "alice"), (self.other, "mallory"))
                    self.note(ben, "ben", first, check)
                    files = [sealed(self.good, publisher="ben", rule=rule) for rule in (first, second)]
                    had_one = [self.someone("one", (file, "ben")) for file in files]
                    self.assertEqual([self.both(b) != (NOTHING[:2], None) for b in had_one], [True, True])
                    out = ben.direct("withdraw", rule=wrong[:2], by="ben", **{"from": "alice" if wrong == NIECE else "mallory"})
                    expected = {"rule": wrong, "as": "ben", "also_taken_back": [right]}
                    if wrong == second:                                                   # It is not noted, so it is not certain.
                        expected["only_if_shared"] = True
                    self.assertEqual(out["takeback_to_send"], [expected])
                    out = ben.direct("share", rule=wrong, withdraw=True, **{"as": "ben"})
                    self.assertEqual((numbers(out["file"]), out["also_taken_back"]), ([check], [right]))
                    for brain in had_one:                                                 # The number is gone, and says so.
                        brain.receive(out["file"], "ben")
                        self.assertEqual(self.both(brain), (NOTHING[:2], None))
                    self.assertNotIn("takeback_to_send", ben.receive(self.good, "alice"))
                    self.assertEqual(ben.share(right, ok=False)["reason"], "number_used_twice" if right == second else "nothing_to_share")
                    # Under another name it counts. Who had it before got a takeback for the same content and decides.
                    content, answer = ben.share(right, name="ben-2"), (("answered", "niece"), None) if right == NIECE else (NOTHING[:2], "aunt")
                    before, other = had_one if right == first else had_one[::-1]
                    self.assertEqual(other.receive(content, "ben-2")["teachings"], {"new": 1})
                    self.assertEqual(self.both(other), answer)
                    self.assertEqual(before.receive(content, "ben-2")["teachings"], {"on_hold": 1})
                    (waits,) = before.ask(*(people.ASKED if right == NIECE else HAS_AUNT))["on_hold"]
                    before.direct("release", origin=waits["origin"], by="Dave", note="Ben says that this one is right")
                    self.assertEqual(self.both(before), answer)

    def test_an_earlier_version_gave_the_corrected_rule_the_old_number(self):
        cleo, old = self.brain("cleo", self.empty), "c" * 32
        cleo.tell("north")
        cleo.teach("Omid", "north")
        with World(cleo.world) as w:
            key = next(json.loads(r["key"]) for r in w.project(OWNER, GRAPH_SCOPE)["records"] if r["payload"].get("taught_by"))
        self.note(cleo, "cleo", NIECE, old, ["teaching", key[1], key[3]])
        self.assertEqual(numbers(cleo.share()), [old])
        cleo.direct("withdraw", rule=PAIR, by="Omid")
        cleo.teach("Omid", "north", COUSIN)
        for rule, other in ((COUSIN, NIECE), (NIECE, COUSIN)):                            # Both may have gone out under it.
            brain = self.brain("copy", cleo)
            out = brain.direct("share", rule=rule, withdraw=True, **{"as": "cleo"})
            self.assertEqual((numbers(out["file"]), out["also_taken_back"]), ([old], [other]))
        self.assertNotIn(old, numbers(cleo.share(COUSIN)))
        out = cleo.receive(self.other, "mallory")
        self.assertEqual(out["takeback_to_send"], [{"rule": NIECE, "as": "cleo", "also_taken_back": [COUSIN]}])

        # What was only taught before the first file never went out, so nobody is asked to take it back.
        dana = self.brain("dana", self.empty)
        dana.tell("north")
        dana.teach("Omid", "north")
        dana.direct("withdraw", rule=PAIR, by="Omid")
        dana.teach("Omid", "north", COUSIN)
        self.note(dana, "dana", COUSIN, old, ["teaching", key[1], key[3]])
        self.assertNotIn("takeback_to_send", dana.receive(self.other, "mallory"))
        self.assertEqual(dana.share(NIECE, ok=False, withdraw=True)["reason"], "never_shared")

    def test_an_earlier_version_and_nothing_wrong(self):
        ben = self.someone("ben", (self.good, "alice"))
        self.note(ben, "ben", NIECE, *numbers(self.good))
        self.assertEqual(numbers(ben.share()), numbers(self.good))
        self.assertEqual(ben.receive(self.alice.take_back(), "alice")["takeback_to_send"], [{"rule": NIECE, "as": "ben"}])
        out = ben.direct("share", rule=NIECE, withdraw=True, **{"as": "ben"})
        self.assertNotIn("also_taken_back", out)
        self.assertEqual(ben.share(AUNT, ok=False, withdraw=True)["reason"], "never_shared")

    # Any order of steps ----------------------------------------------------------------------------------------
    def test_no_number_ever_stands_for_two_teachings(self):
        """Random steps of one person. Over all files under one name, a number has one rule and one set of origins."""
        senders, rules = ("alice", "cleo", "dana"), (NIECE, COUSIN, AUNT)
        start = self.brain("start", self.empty)
        for story in ("s0", "s1"):
            start.tell(story)
        refused = shared = 0
        for seed in range(8):
            rng, ben, said, given = random.Random(seed), self.brain("ben", start), {}, {}
            for _ in range(24):
                rule = rng.choice(rules)
                step, name = rng.choice(("receive", "receive", "teach", "withdraw", "share", "share", "share", "back")), rng.choice(("ben", "b"))
                if step == "receive":
                    sender = rng.choice(senders)
                    teaching = {"check": f"{rng.randrange(3):032x}", "origins": ["text:" + f"{rng.randrange(2):064x}"]}
                    ben.receive(sealed(self.good, publisher=sender, rule=rule, teachings=[teaching]), sender)
                elif step in ("teach", "withdraw"):
                    more = {"story": rng.choice(("s0", "s1")), "rule": rule} if step == "teach" else {
                        "rule": rule[:2], **({"from": rng.choice(senders)} if rng.random() < 0.7 else {})}
                    people.v3.handle({"v": 1, "op": step, "world": ben.world, "by": rng.choice(("Omid", "Sara")), **more}, {})
                elif step == "share":
                    out = people.v3.handle({"v": 1, "op": "share", "world": ben.world, "rule": rule, "as": name}, {})
                    refused += out.get("reason") == "number_used_twice"
                    for t in json.loads(out["file"])["teachings"] if out["ok"] else ():
                        shared += 1
                        content = (tuple(rule), tuple(t["origins"]))
                        self.assertEqual(said.setdefault((name, t["check"]), content), content)
                        given.setdefault((name, tuple(rule)), set()).add(t["check"])
                else:
                    out = people.v3.handle({"v": 1, "op": "share", "world": ben.world, "rule": rule, "as": name, "withdraw": True}, {})
                    self.assertEqual(set(numbers(out["file"])) if out["ok"] else set(), given.get((name, tuple(rule)), set()))
        self.assertGreater(refused, 3)
        self.assertGreater(shared, 20)


if __name__ == "__main__":
    unittest.main()
