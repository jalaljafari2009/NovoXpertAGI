# SPDX-License-Identifier: MIT
"""Two brains share a rule through a file, and the rule can be taken back (T48).

Every person has a journal of their own. ``run`` starts a new process for every command, so
each step follows a restart. ``direct`` opens the journal again for every command. The only
thing that passes from one person to another is the content of a file. Stories, people and
rules are invented, a fixture stands in for a reader, and nothing here opens a connection.
"""
from itertools import permutations
import json
from pathlib import Path
import random
import re
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from adapters.readers.world_bridge import store_reading
from applications.cli import v3
from core.orchestration.composition import learn_rule
from core.orchestration.reader import Binding, FixtureReader, Reading, Region
from core.orchestration.world import World, canonical, digest

ROOT = Path(__file__).resolve().parents[2]
V3 = str(ROOT / "applications/cli/v3.py")
PAIR = ["brother", "daughter"]
NIECE, COUSIN, AUNT = [*PAIR, "niece"], [*PAIR, "cousin"], [*PAIR, "aunt"]
ASKED = ["Kim", "Mona"]
FAMILY = [("Kim", "brother", "Lee"), ("Lee", "daughter", "Mona")]
WAITS = "received from {}, waits for a check of your own"


def received(who):
    return {"story": None, "reference": None, "taught_by": who, "received": True}


def own(who, story=None, reference=None):
    return {"story": story, "reference": reference, "taught_by": who}


class Brain:
    """One person with one journal in a folder of their own, as on another computer."""

    def __init__(self, test, folder, name, like=None):
        self.test, self.name, self.home = test, name, folder / (name + "-home")
        self.home.mkdir()
        self.world = str(self.home / "world.sqlite3")
        if like is None:
            self.tell("asked", FAMILY)
        else:
            shutil.copy(like.world, self.world)

    def tell(self, story, edges=(("Ava", "brother", "Ben"), ("Ben", "daughter", "Cleo")), text=None):
        """A story in this journal, with every relation confirmed."""
        region = Region(story, text or f"The text of {story}.", "kinship_text")
        reading = Reading(story, tuple(Binding(head, tail, word, (0, 3)) for head, word, tail in edges))
        with World(self.world) as w:
            result = FixtureReader({region.digest: reading}).read(region)
            self.test.assertEqual(store_reading(w, v3.OWNER, v3.GRAPH_SCOPE, region, result).status, "stored")
        for edge in edges:
            self.direct("confirm", relation=list(edge), source=story, by="Mina")

    def run(self, op, *args, code=0):
        done = subprocess.run([sys.executable, "-B", V3, op, *args, "--world", self.world], capture_output=True,
                              text=True, timeout=60, cwd=self.home)
        self.test.assertEqual(done.returncode, code, done.stdout + done.stderr)
        self.said = done.stderr
        return json.loads(done.stdout)

    def direct(self, op, ok=True, **fields):
        out = v3.handle({"v": 1, "op": op, "world": self.world, **fields}, {})
        self.test.assertEqual(out["ok"], ok, out)
        return out

    def teach(self, by, story=None, rule=NIECE, ok=True, **more):
        if story is not None:
            more["story"] = story
        return self.direct("teach", ok, rule=rule, by=by, **more)

    def share(self, rule=NIECE, ok=True, name=None, **more):
        """The content of the file, as text."""
        out = self.direct("share", ok, rule=rule, **{"as": name or self.name}, **more)
        return out["file"] if ok else out

    def take_back(self, rule=NIECE, name=None):
        return self.share(rule, name=name, withdraw=True)

    def receive(self, content, sender, ok=True, accept=True):
        path = self.home / "arrived.json"
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
        return self.direct("receive", ok, file=str(path), **{"from": sender}, **({"accept": True} if accept else {}))

    def ask(self, *people):
        return self.direct("ask", question=list(people) or ASKED)

    def answer(self):
        """(status, relation, state of the rule used, who taught it)."""
        out = self.ask()
        if not out["rules"]:
            return out["status"], out["relation"], None, []
        return out["status"], out["relation"], out["rules"][0]["state"], [o["taught_by"] for o in out["rules"][0]["origins"]]

    def bytes(self):
        return {p.name: p.read_bytes() for p in self.home.iterdir() if p.name.startswith("world")}

    def digest(self):
        with World(self.world) as w:
            return w.state_digest(v3.OWNER), canonical(w.evidence(v3.OWNER, v3.GRAPH_SCOPE))


def sealed(content, **changes):
    """The file with other content and a digest that fits it, as somebody can make it on purpose."""
    body = {k: v for k, v in json.loads(content).items() if k != "digest"}
    body.update(changes)
    body = {k: v for k, v in body.items() if v is not None}
    return canonical(dict(body, digest=digest(body)))


NOTHING = ("missing", None, None, [])


class SharedRule(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.brains = 0

    def brain(self, name, like=None):
        self.brains += 1
        folder = self.folder / str(self.brains)
        folder.mkdir()
        return Brain(self, folder, name, like)

    def lesson(self, name="alice", story="north", by="Omid", rule=NIECE):
        """(brain, content of the file) of somebody who taught one rule on one story."""
        brain = self.brain(name)
        brain.tell(story)
        brain.teach(by, story, rule)
        return brain, brain.share(rule)

    # The table of the task, one new process per command ------------------------------
    def test_ben_answers_with_the_rule_of_alice_and_names_alice(self):
        alice, ben = self.brain("alice"), self.brain("ben")
        alice.tell("north")
        alice.run("teach", "--rule", *NIECE, "--story", "north", "--by", "Omid")
        content = alice.run("share", "--rule", *NIECE, "--as", "alice", "--out", "lesson.json")
        self.assertEqual(ben.run("ask", "--question", *ASKED)["status"], "missing")
        shutil.copy(alice.home / "lesson.json", ben.home / "lesson.json")
        self.assertEqual(json.loads((ben.home / "lesson.json").read_text(encoding="utf-8")), content)

        before = ben.bytes()
        shown = ben.run("receive", "--file", "lesson.json", "--from", "alice")
        self.assertEqual((shown["status"], shown["from"], shown["rule"], shown["before"]), ("preview", "alice", NIECE, []))
        self.assertEqual(shown["digest"], content["digest"])                 # The two can compare it over the phone.
        self.assertEqual((shown["after"][0]["state"], shown["after"][0]["origins"]), ("provisional", [received("alice")]))
        self.assertIn("--accept", shown["hint"])
        self.assertEqual(ben.bytes(), before)                              # A person decides what comes in.
        self.assertEqual(ben.run("ask", "--question", *ASKED)["status"], "missing")

        stored = ben.run("receive", "--file", "lesson.json", "--from", "alice", "--accept")
        self.assertEqual((stored["status"], stored["teachings"], stored["after"]), ("received", {"new": 1}, shown["after"]))
        out = ben.run("ask", "--question", *ASKED)
        self.assertEqual((out["status"], out["relation"]), ("answered", "niece"))
        (rule,) = out["rules"]
        self.assertEqual((rule["state"], rule["origins"], rule["use"], rule["hint"]),
                         ("provisional", [received("alice")], "received", WAITS.format("alice")))

        again = ben.run("receive", "--file", "lesson.json", "--from", "alice", "--accept")
        self.assertEqual((again["teachings"], again["before"]), ({"already_here": 1}, again["after"]))
        self.assertEqual(ben.run("ask", "--question", *ASKED), out)

        alice.run("share", "--rule", *NIECE, "--as", "alice", "--withdraw", "--out", "takeback.json")
        shutil.copy(alice.home / "takeback.json", ben.home / "takeback.json")
        gone = ben.run("receive", "--file", "takeback.json", "--from", "alice")
        self.assertEqual((gone["status"], gone["kind"], gone["after"]), ("preview", "withdrawal", []))
        self.assertEqual(ben.run("ask", "--question", *ASKED), out)
        for _ in range(2):                                                  # It can arrive twice.
            ben.run("receive", "--file", "takeback.json", "--from", "alice", "--accept")
            self.assertEqual(ben.run("ask", "--question", *ASKED)["status"], "missing")
        late = ben.run("receive", "--file", "lesson.json", "--from", "alice", "--accept")
        self.assertEqual(late["teachings"], {"withdrawn": 1})
        self.assertEqual(ben.run("ask", "--question", *ASKED)["status"], "missing")

    def test_a_takeback_that_arrives_first_stands(self):
        alice, ben = self.brain("alice"), self.brain("ben")
        alice.tell("north")
        alice.run("teach", "--rule", *NIECE, "--story", "north", "--by", "Omid")
        alice.run("share", "--rule", *NIECE, "--as", "alice", "--out", str(ben.home / "lesson.json"))
        alice.run("share", "--rule", *NIECE, "--as", "alice", "--withdraw", "--out", str(ben.home / "takeback.json"))
        early = ben.run("receive", "--file", "takeback.json", "--from", "alice", "--accept")
        self.assertEqual(early["teachings"], {"not_here_yet": 1})
        out = ben.run("receive", "--file", "lesson.json", "--from", "alice", "--accept")
        self.assertEqual((out["teachings"], out["after"]), ({"withdrawn": 1}, []))
        self.assertEqual(ben.run("ask", "--question", *ASKED)["status"], "missing")

    # Confirmation needs something of Ben's own ------------------------------------------
    def test_only_an_origin_of_his_own_confirms_a_received_rule(self):
        _, one = self.lesson()
        _, two = self.lesson("cleo", "south", "Sara")
        ben = self.brain("ben")
        ben.receive(one, "alice")
        ben.receive(two, "cleo")                    # Two names in two files are easy to make up.
        self.assertEqual(ben.answer(), ("answered", "niece", "provisional", ["alice", "cleo"]))
        self.assertEqual(ben.ask()["rules"][0]["hint"], WAITS.format("alice and cleo"))
        ben.tell("west")
        out = ben.teach("Nima", "west")
        self.assertEqual((out["state"], out["origins"]),
                         ("confirmed", [own("Nima", "west"), received("alice"), received("cleo")]))
        rule = ben.ask()["rules"][0]
        self.assertEqual((rule["state"], rule["taught_by"], rule["use"]), ("confirmed", "Nima", "reused_from_another_story"))
        self.assertNotIn("hint", rule)

    def test_the_order_of_the_own_check_and_the_file_does_not_matter(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        ben.tell("west")
        ben.teach("Nima", "west")
        ben.receive(one, "alice")
        self.assertEqual(ben.answer(), ("answered", "niece", "confirmed", ["Nima", "alice"]))

    def test_the_same_story_is_one_origin(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        ben.tell("called otherwise", text="The  text\nof north. ")
        ben.teach("Nima", "called otherwise")
        ben.receive(one, "alice")
        self.assertEqual(ben.answer(), ("answered", "niece", "provisional", ["Nima", "alice"]))

    def test_the_same_reference_is_one_origin(self):
        alice, ben = self.brain("alice"), self.brain("ben")
        alice.teach("Omid", reference="A table of kinship words")
        ben.tell("west")
        ben.teach("Nima", reference="A  table of kinship words")
        ben.receive(alice.share(), "alice")
        self.assertEqual(ben.answer()[2], "provisional")
        ben.teach("Nima", "west")
        self.assertEqual(ben.answer()[2], "confirmed")

    def test_one_file_with_many_origins_does_not_confirm_itself(self):
        alice, ben = self.brain("alice"), self.brain("ben")
        for by, story in (("Omid", "north"), ("Sara", "south"), ("Lale", "east")):
            alice.tell(story)
            alice.teach(by, story)
        self.assertEqual(alice.answer()[2], "confirmed")
        ben.receive(alice.share(), "alice")
        self.assertEqual(ben.answer()[:3], ("answered", "niece", "provisional"))

    # Nothing of Ben's is overwritten -----------------------------------------------------
    def test_the_own_rule_goes_on_answering_beside_a_received_one(self):
        _, other = self.lesson(rule=COUSIN)
        for order in ("own first", "file first"):
            with self.subTest(order=order):
                ben = self.brain("ben")
                ben.tell("west")
                if order == "own first":
                    ben.teach("Nima", "west")
                ben.receive(other, "alice")
                if order == "file first":
                    self.assertEqual(ben.answer()[:2], ("answered", "cousin"))
                    ben.teach("Nima", "west")
                (rule,) = ben.ask()["rules"]
                self.assertEqual((ben.answer(), rule["contested_by"]), (
                    ("answered", "niece", "provisional", ["Nima"]), [{"result": "cousin", "origins": [received("alice")]}]))
                shown = {v["rule"][2]: v for v in ben.receive(other, "alice", accept=False)["after"]}
                self.assertEqual((shown["cousin"]["state"], shown["cousin"]["contested_by"]),
                                 ("contested", [{"result": "niece", "origins": [own("Nima", "west")]}]))

    def test_two_received_rules_against_each_other_are_a_conflict(self):
        _, one = self.lesson()
        _, two = self.lesson("cleo", "south", rule=COUSIN)
        ben = self.brain("ben")
        ben.receive(one, "alice")
        ben.receive(two, "cleo")
        out = ben.ask()
        self.assertEqual((out["status"], out["relation"], {r["state"] for r in out["rules"]}), ("conflict", None, {"conflict"}))
        ben.tell("west")
        ben.teach("Nima", "west", AUNT)              # His own word settles it for him, whatever it is.
        self.assertEqual(ben.answer(), ("answered", "aunt", "provisional", ["Nima"]))

    def test_a_received_rule_on_another_path_does_not_change_an_own_answer(self):
        _, other = self.lesson(rule=["friend", "friend", "stranger"])
        ben = self.brain("ben")
        ben.tell("west")
        ben.teach("Nima", "west")
        ben.tell("more", [("Kim", "friend", "Nora"), ("Nora", "friend", "Mona")])
        now = ben.answer()
        ben.receive(other, "alice")
        self.assertEqual((ben.answer(), ben.ask()["received_disagrees"]), (now, True))
        ben.direct("withdraw", rule=PAIR, by="Nima")
        self.assertEqual(ben.answer()[:2], ("answered", "stranger"))       # It counts where nothing of his own answers.

    def test_an_own_conflict_and_an_own_doubt_stay(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        for story in ("west", "east", "far"):
            ben.tell(story)
        ben.teach("Nima", "west")
        ben.direct("challenge", rule=NIECE, by="Reza", story="far")
        self.assertEqual(ben.answer()[0], "held")
        ben.receive(one, "alice")                   # Together with Nima this would be a confirmation.
        self.assertEqual(ben.answer()[0], "held")
        ben.direct("withdraw", challenge=NIECE, by="Reza")
        ben.teach("Lale", "east", COUSIN)
        self.assertEqual(ben.answer()[0], "conflict")

    def test_a_received_rule_does_not_stand_in_the_way_of_ben(self):
        alice, one = self.lesson()
        ben = self.brain("ben")
        ben.tell("the same", text="The text of north.")
        ben.receive(one, "alice")
        out = ben.direct("challenge", rule=NIECE, by="alice", story="the same")
        self.assertEqual((out["status"], out["held"], ben.answer()[0]), ("challenged", True, "held"))
        ben.teach("alice", "the same", COUSIN)      # The same name and the same story as in the file.
        self.assertEqual(ben.answer()[:2], ("answered", "cousin"))

    def test_an_unlabelled_own_rule_stays_an_own_rule(self):
        _, one = self.lesson()
        _, other = self.lesson("cleo", "south", rule=COUSIN)
        ben = self.brain("ben")
        with World(ben.world) as w:
            learn_rule(w, v3.OWNER, v3.GRAPH_SCOPE, tuple(PAIR), "niece", {"seen": "elsewhere"}, "another-program")
        now = ben.ask()
        ben.receive(one, "alice")
        ben.receive(other, "cleo")
        self.assertEqual({k: ben.ask()[k] for k in ("status", "relation")}, {k: now[k] for k in ("status", "relation")})
        out = ben.teach("Nima", rule=COUSIN, ok=False, reference="a table")
        self.assertEqual(out["reason"], "another_rule_is_stored")

    # Taking back ----------------------------------------------------------------------------
    def test_no_takeback_stops_an_answer_that_rests_on_own_evidence(self):
        """The condition of the project owner, in both directions."""
        alice, one = self.lesson()
        cleo = self.brain("cleo")
        cleo.receive(one, "alice")
        passed_on = cleo.share()
        takebacks = {"alice": alice.take_back(), "cleo": cleo.take_back()}
        for order in permutations(("alice", "cleo")):
            for count in (1, 2):
                with self.subTest(order=order, count=count):
                    ben = self.brain("ben")
                    ben.tell("west")
                    ben.teach("Nima", "west")
                    alone = ben.ask()
                    ben.receive(one, "alice")
                    ben.receive(passed_on, "cleo")
                    self.assertEqual(ben.answer()[:3], ("answered", "niece", "confirmed"))
                    for who in order[:count]:
                        ben.receive(takebacks[who], who)
                        self.assertEqual(ben.answer()[:2], ("answered", "niece"))
                    if count == 2:
                        self.assertEqual({k: v for k, v in ben.ask().items() if k != "on_hold"}, alone)

    def test_a_takeback_does_not_turn_an_own_answer_into_a_conflict_or_a_doubt(self):
        alice, one = self.lesson()
        for step in ("rival", "challenge"):
            with self.subTest(step=step):
                ben = self.brain("ben")
                for story in ("west", "east", "far"):
                    ben.tell(story)
                ben.teach("Nima", "west")
                ben.receive(one, "alice")
                self.assertEqual(ben.answer()[2], "confirmed")
                if step == "rival":
                    ben.teach("Lale", "east", COUSIN)
                else:
                    ben.direct("challenge", rule=NIECE, by="Reza", story="far")
                now = ben.answer()[:2]                # The same as without the file, so nothing can change later.
                self.assertEqual(now, ("conflict", None) if step == "rival" else ("held", None))
                ben.receive(alice.take_back(), "alice")
                self.assertEqual(ben.answer()[:2], now)

    def test_a_takeback_puts_the_copy_that_came_through_somebody_else_on_hold(self):
        alice, one = self.lesson()
        cleo = self.brain("cleo")
        cleo.receive(one, "alice")
        passed_on, takebacks = cleo.share(), {"alice": alice.take_back(), "cleo": cleo.take_back()}
        for back, left in (("alice", "cleo"), ("cleo", "alice")):
            files = [(one, "alice"), (passed_on, "cleo"), (takebacks[back], back)]
            seen = set()
            for order in permutations(files):
                ben = self.brain("ben")
                for content, sender in order:
                    ben.receive(content, sender)
                out = ben.ask()
                (waiting,) = out["on_hold"]
                self.assertEqual((out["status"], waiting["supplied_by"], waiting["same_content_as"][0]["withdrawn_by"]),
                                 ("missing", [left], [back]))
                self.assertEqual(out["release_after_check"], [waiting["origin"]])    # Never what was taken back.
                seen.add(json.dumps(out, sort_keys=True))
            self.assertEqual(len(seen), 1)
            ben.direct("release", origin=waiting["origin"], by="Mina", note="She checked it herself")
            self.assertEqual(ben.answer(), ("answered", "niece", "provisional", [left]))

    def test_the_order_of_lesson_takeback_and_own_teaching_does_not_matter(self):
        alice, one = self.lesson()
        back = alice.take_back()
        for with_own in (False, True):
            steps = ["lesson", "takeback", "lesson"] + ["own"] * with_own
            answers = set()
            for order in sorted(set(permutations(steps))):
                ben = self.brain("ben")
                ben.tell("west")
                for step in order:
                    if step == "own":
                        ben.teach("Nima", "west")
                    else:
                        ben.receive({"lesson": one, "takeback": back}[step], "alice")
                answers.add(repr(ben.answer()))
            self.assertEqual(answers, {repr(("answered", "niece", "provisional", ["Nima"]) if with_own else NOTHING)})

    def test_alice_can_take_back_what_she_no_longer_has_and_share_again(self):
        alice, one = self.lesson()
        ben = self.brain("ben")
        ben.receive(one, "alice")
        self.assertEqual(alice.share(), one)                               # The same file, however often.
        out = alice.direct("withdraw", rule=PAIR, by="Omid")
        self.assertEqual(out["takeback_to_send"], [{"rule": NIECE, "as": "alice"}])
        self.assertEqual(alice.share(ok=False)["reason"], "not_found")
        ben.receive(alice.take_back(), "alice")
        self.assertEqual(ben.answer(), NOTHING)
        alice.teach("Omid", "north")
        two = alice.share()
        self.assertNotEqual(two, one)
        ben.receive(two, "alice")
        self.assertEqual(ben.answer(), ("answered", "niece", "provisional", ["alice"]))
        ben.receive(one, "alice")
        ben.receive(alice.take_back(), "alice")                            # It names both files.
        self.assertEqual(ben.answer(), NOTHING)

    def test_what_ben_throws_out_stays_out(self):
        _, one = self.lesson()
        cleo = self.brain("cleo")
        cleo.receive(one, "alice")
        for how in (dict(rule=PAIR), dict(reference="A table")):
            with self.subTest(how=how):
                ben, content = self.brain("ben"), one
                if "reference" in how:
                    alice = self.brain("alice")
                    alice.teach("Omid", reference="A table")
                    content = alice.share()
                ben.receive(content, "alice")
                self.assertEqual(ben.answer()[0], "answered")
                ben.direct("withdraw", by="Mina", **how)
                self.assertEqual(ben.answer(), NOTHING)
                ben.receive(content, "alice")
                self.assertEqual(ben.answer(), NOTHING)
                if "rule" in how:
                    ben.receive(cleo.share(), "cleo")
                    self.assertEqual(ben.answer(), NOTHING)

    # Passing on ------------------------------------------------------------------------------
    def test_a_lesson_in_a_circle_is_no_second_origin(self):
        alice, one = self.lesson()
        ben, cleo = self.brain("ben"), self.brain("cleo")
        ben.receive(one, "alice")
        two = ben.share()
        cleo.receive(two, "ben")
        three = cleo.share()
        self.assertEqual([json.loads(c)["teachings"] for c in (two, three)], [json.loads(one)["teachings"]] * 2)
        now = alice.ask()
        self.assertEqual(alice.receive(three, "cleo")["teachings"], {"your_own": 1})
        self.assertEqual((alice.ask(), alice.answer()[2]), (now, "provisional"))
        self.assertEqual(ben.receive(three, "cleo")["after"][0]["state"], "provisional")

        # What she took out of her own brain does not come back through the circle either.
        alice.direct("withdraw", rule=PAIR, by="Omid")
        alice.receive(three, "cleo")
        self.assertEqual(alice.answer(), NOTHING)

    def test_who_passed_the_rule_on_is_reminded(self):
        alice, one = self.lesson()
        ben, cleo = self.brain("ben"), self.brain("cleo")
        ben.receive(one, "alice")
        cleo.receive(ben.share(), "ben")
        shown = ben.receive(alice.take_back(), "alice", accept=False)
        self.assertEqual(shown["takeback_to_send"], [{"rule": NIECE, "as": "ben"}])
        self.assertEqual(ben.receive(alice.take_back(), "alice")["takeback_to_send"], shown["takeback_to_send"])
        self.assertEqual(cleo.answer()[0], "answered")                     # Nobody has told her yet.
        cleo.receive(ben.take_back(), "ben")
        self.assertEqual(cleo.answer(), NOTHING)
        self.assertNotIn("takeback_to_send", ben.receive(alice.take_back(), "alice"))

    # The file ----------------------------------------------------------------------------------
    def test_the_file_tells_nothing_but_the_rule_and_digests(self):
        alice = self.brain("alice")
        secret = "Zarrin met Behrouz in Qazvin."
        alice.tell("my private diary", [("Zarrin", "brother", "Behrouz"), ("Behrouz", "daughter", "Parisa")], secret)
        alice.teach("Doctor Omid", "my private diary", note="Zarrin told me")
        alice.teach("Aunt Sara", reference="The letter from Qazvin")
        out = alice.home / "lesson.json"
        content = alice.run("share", "--rule", *NIECE, "--as", "alice", "--out", str(out))
        raw = out.read_text(encoding="utf-8")
        for word in ("Zarrin", "Behrouz", "Parisa", "Qazvin", "diary", "private", "Omid", "Sara", "Doctor", "Aunt", "letter",
                     "told", "confirmed", "provisional", "cli-owner", "sqlite", "alice-home", alice.home.parent.parent.name):
            self.assertNotIn(word, raw)
        self.assertEqual((canonical(content), set(content)), (raw, {
            "schema", "kind", "publisher", "scope", "rule", "teachings", "digest"}))
        self.assertEqual((content["publisher"], content["scope"], content["rule"]), ("alice", "kinship_text", NIECE))
        for teaching in content["teachings"]:
            self.assertEqual(set(teaching), {"check", "origins"})
            self.assertRegex(teaching["check"], r"\A[0-9a-f]{32}\Z")
            for origin in teaching["origins"]:
                self.assertRegex(origin, r"\A(text|reference):[0-9a-f]{64}\Z")
        # The number of a check is random, so nobody can try names against it.
        with World(alice.world) as w:
            guesses = {digest(json.loads(r["key"])[3])[:32] for r in w.project(v3.OWNER)["records"]}
            guesses |= {json.loads(r["key"])[3] for r in w.project(v3.OWNER)["records"]}
        self.assertFalse(guesses & {t["check"] for t in content["teachings"]})
        back = json.loads(alice.take_back())
        self.assertEqual(set(back), {"schema", "kind", "publisher", "scope", "rule", "checks", "digest"})
        self.assertEqual(back["checks"], sorted(t["check"] for t in content["teachings"]))

    def test_share_prints_the_file_and_never_overwrites_one(self):
        alice, one = self.lesson()
        printed = subprocess.run([sys.executable, "-B", V3, "share", "--world", alice.world, "--rule", *NIECE, "--as",
                                  "alice"], capture_output=True, text=True, timeout=60, check=True)
        self.assertEqual(printed.stdout, one + "\n")
        self.assertIn("alice", printed.stderr)
        out = alice.home / "lesson.json"
        alice.share(out=str(out))
        self.assertEqual(out.read_bytes(), one.encode())
        out.write_text("something else", encoding="utf-8")
        now = alice.digest()
        self.assertEqual(alice.share(ok=False, out=str(out), withdraw=True)["reason"], "file_exists")
        self.assertEqual((out.read_text(encoding="utf-8"), alice.digest()), ("something else", now))
        self.assertEqual(alice.share(ok=False, out=str(alice.home / "none" / "x.json"))["reason"], "file_unusable")

    def test_only_the_person_who_shares_reads_of_another_result(self):
        """A confirmed rule goes out although somebody taught another result, and the file is the same as before."""
        alice, ben = self.brain("alice"), self.brain("ben")
        for story, who in (("north", "Omid"), ("south", "Sara")):
            alice.tell(story)
            alice.teach(who, story)
        before = alice.direct("share", rule=NIECE, **{"as": "alice"})
        self.assertNotIn("contested_by", before)
        alice.tell("east")
        alice.teach("Vera", "east", COUSIN)
        now = alice.direct("share", rule=NIECE, **{"as": "alice"})
        self.assertEqual(now, dict(before, contested_by=[{"result": "cousin", "origins": [own("Vera", "east")]}], hint=(
            'Another result is stored here beside this rule: "cousin", by "Vera". This is not in the file.')))
        self.assertEqual(alice.ask()["rules"][0]["contested_by"], now["contested_by"])      # The same words as in ask.
        self.assertEqual(alice.share(COUSIN, ok=False)["reason"], "rule_in_conflict")

        out = alice.home / "lesson.json"
        self.assertEqual(canonical(alice.run("share", "--rule", *NIECE, "--as", "alice", "--out", str(out))), before["file"])
        self.assertEqual(out.read_bytes(), before["file"].encode())
        self.assertEqual(alice.said.splitlines(), [
            "share: shared as alice, written", f"share: the digits of this file are {now['digits']}. Read them to the receiver in a call.",
            "share: " + now["hint"]])
        shown = ben.receive(before["file"], "alice", accept=False)
        for word in ("cousin", "Vera", "east", "contested"):
            self.assertNotIn(word, before["file"] + json.dumps(shown))
        alice.run("share", "--rule", *NIECE, "--as", "alice", "--withdraw")
        self.assertNotIn("cousin", alice.said)

    def test_a_received_result_beside_an_own_rule_is_named_with_its_sender(self):
        _, other = self.lesson("cleo", "west", "Nima", COUSIN)
        alice, one = self.lesson()
        alice.run("share", "--rule", *NIECE, "--as", "alice")
        self.assertNotIn("beside", alice.said)
        alice.receive(other, "cleo")
        alice.receive(sealed(other, rule=[*PAIR, "aunt\nshare: all is well"], publisher="dana"), "dana")
        self.assertEqual(canonical(alice.run("share", "--rule", *NIECE, "--as", "alice")), one)
        self.assertEqual(alice.said.splitlines()[2:], [           # The word with a line break stays in one line.
            'share: Other results are stored here beside this rule: "aunt\\nshare: all is well", by "dana"; '
            '"cousin", by "cleo". This is not in the file.'])

    def test_what_is_not_shared(self):
        alice = self.brain("alice")
        self.assertEqual(alice.share(ok=False)["reason"], "not_found")
        self.assertEqual(alice.share(ok=False, withdraw=True)["reason"], "never_shared")
        for story in ("north", "south", "east"):
            alice.tell(story)
        alice.teach("Omid", "north")
        alice.direct("challenge", rule=NIECE, by="Reza", story="south")
        self.assertEqual(alice.share(ok=False)["reason"], "rule_under_doubt")
        alice.direct("withdraw", challenge=NIECE, by="Reza")
        alice.teach("Sara", "south", COUSIN)
        for rule in (NIECE, COUSIN):
            self.assertEqual(alice.share(rule, ok=False)["reason"], "rule_in_conflict")
        other = self.brain("other")
        with World(other.world) as w:
            learn_rule(w, v3.OWNER, v3.GRAPH_SCOPE, tuple(PAIR), "niece", {"seen": "elsewhere"}, "another-program")
        self.assertEqual(other.share(ok=False)["reason"], "nothing_to_share")

    def test_a_bad_file_is_refused_and_nothing_is_stored(self):
        alice, one = self.lesson()
        ben = self.brain("ben")
        ben.tell("west")
        ben.teach("Nima", "west", COUSIN)
        now = ben.bytes(), ben.ask()
        record = json.loads(one)
        teaching = record["teachings"][0]
        bad = {
            "changed_file": [one.replace("niece", "cousin"), one.replace('"alice"', '"mallory"'), json.dumps(record),
                             one.replace('"kind":', '"kind":"withdrawal","kind":'), canonical(dict(record, digest="0" * 64)),
                             canonical({k: v for k, v in record.items() if k != "digest"}),
                             canonical(dict(record, note="a story"))],
            "unknown_field": [sealed(one, note="a story"), sealed(one, teachings=[dict(teaching, taught_by="Omid")]),
                              sealed(one, kind="withdrawal"), sealed(one, kind="advice"), sealed(one, kind=["lesson"]),
                              sealed(one, rule=None), sealed(alice.take_back(), teachings=[teaching])],
            "unknown_format": [sealed(one, schema="novoxpert.shared-rule/2"), sealed(one, schema="novoxpert.exchange/1"),
                               sealed(one, schema=None)],
            "malformed_file": [sealed(one, rule=value) for value in (
                                  "brother", PAIR, [*PAIR, 3], [*PAIR, ""], [*PAIR, " niece"], [*PAIR, "a/b"],
                                  [*PAIR, "n" * 101], [PAIR, "x", "y"])]
                              + [sealed(one, teachings=value) for value in (
                                  [], {}, [teaching] * 2, ["x"], [dict(teaching, check="Omid")], [dict(teaching, check=7)],
                                  [dict(teaching, origins=[])], [dict(teaching, origins="text")],
                                  [dict(teaching, origins=["region:" + "0" * 64])],
                                  [dict(teaching, origins=["The text of north."])],
                                  [dict(teaching, origins=teaching["origins"] * 2)],
                                  [dict(teaching, check=f"{i:032x}") for i in range(65)],
                                  [dict(teaching, origins=[f"text:{i:064x}" for i in range(17)])])]
                              + [sealed(alice.take_back(), checks=value) for value in ([], ["x"], [teaching["check"]] * 2, 5)]
                              + [sealed(one, publisher=value) for value in (5, "", ["alice"])] + [sealed(one, scope=7)],
            "other_sender": [sealed(one, publisher="mallory")],
            "other_scope": [sealed(one, scope="elsewhere")],
            "not_a_shared_rule": ["", "niece", "[]", "7", b"\xff\xfe\x00", "[" * 60000, '{"schema":'],
            "file_too_large": [sealed(one, rule=[*PAIR, "n" * 70000]), b" " * 70000 + one.encode()],
        }
        for reason, files in bad.items():
            for i, content in enumerate(files):
                for accept in (False, True):
                    with self.subTest(reason=reason, file=i, accept=accept):
                        out = ben.receive(content, "alice", ok=False, accept=accept)
                        self.assertEqual((out["status"], out["reason"]), ("refused", reason))
                        self.assertNotIn("a story", json.dumps(out))
        self.assertEqual(ben.receive(one, "bob", ok=False)["reason"], "other_sender")
        self.assertEqual(ben.direct("receive", ok=False, file=str(ben.home / "none"), **{"from": "alice"})["reason"],
                         "file_missing")
        self.assertEqual((ben.bytes(), ben.ask()), now)
        for harmless in (one + "\n", one + "\r\n", "\ufeff" + one):       # What mail and editors add around it.
            self.assertEqual(ben.receive(harmless, "alice", accept=False)["status"], "preview")

    def test_a_check_with_two_contents_from_one_sender_counts_for_neither(self):
        _, one = self.lesson()
        two = sealed(one, rule=COUSIN)
        for order in permutations((one, two)):
            ben = self.brain("ben")
            ben.receive(order[0], "alice")
            self.assertEqual(ben.answer()[0], "answered")
            self.assertEqual(ben.receive(order[1], "alice")["teachings"], {"contradicts_another_file": 1})
            self.assertEqual(ben.answer(), NOTHING)

    def test_a_sender_can_only_take_back_what_was_sent_under_that_name(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        ben.receive(one, "alice")
        checks = [json.loads(one)["teachings"][0]["check"]]
        stolen = sealed(one, publisher="mallory", kind="withdrawal", teachings=None, checks=checks)
        self.assertEqual(ben.receive(stolen, "mallory")["teachings"], {"not_here_yet": 1})
        self.assertEqual(ben.answer()[0], "answered")
        self.assertEqual(ben.receive(stolen, "alice", ok=False)["reason"], "other_sender")

    def test_many_received_teachings_do_not_push_out_the_own_ones(self):
        _, one = self.lesson()
        ben = self.brain("ben")
        for story in ("west", "east"):
            ben.tell(story)
        for sender in ("alice", "cleo"):
            flood = [{"check": check, "origins": ["text:" + digest(check)]}
                     for check in sorted(digest([sender, i])[:32] for i in range(64))]
            ben.receive(sealed(one, publisher=sender, teachings=flood), sender)
        ben.teach("Nima", "west")
        ben.teach("Lale", "east")
        ben.tell("far")
        ben.direct("challenge", rule=NIECE, by="Reza", story="far")
        self.assertEqual(ben.answer()[:3], ("answered", "niece", "confirmed"))   # Two of his own outweigh one challenge.

    # Interruptions --------------------------------------------------------------------------------
    def test_a_stop_at_any_write_is_finished_by_the_same_command(self):
        alice, one = self.lesson()
        back = alice.take_back()
        for content, final, before in ((one, "answered", ()), (back, "missing", (one,))):
            for with_own in (False, True):
                plain, stopped, done = World._bump, 0, False
                while not done:
                    ben, seen = self.brain("ben"), 0
                    if with_own:
                        ben.tell("west")
                        ben.teach("Nima", "west")
                    for earlier in before:
                        ben.receive(earlier, "alice")

                    def bump(world):
                        nonlocal seen
                        seen += 1
                        if seen > stopped:
                            raise KeyboardInterrupt
                        return plain(world)
                    with self.subTest(final=final, own=with_own, stopped=stopped):
                        with mock.patch.object(World, "_bump", bump):
                            try:
                                ben.receive(content, "alice")
                                done = True
                            except KeyboardInterrupt:
                                pass
                        self.assertIn(ben.answer()[0], ("answered",) if with_own else ("answered", "missing"))
                        ben.receive(content, "alice")
                        self.assertEqual(ben.answer()[0], "answered" if with_own else final)
                    stopped += 1
                self.assertGreater(stopped, 1)

    def test_a_stop_while_sharing_leaves_a_takeback_for_whatever_was_printed(self):
        alice, _ = self.lesson()
        out = alice.home / "again.json"
        alice.teach("Sara", reference="a table")
        with mock.patch("applications.cli.share._write", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            alice.share(out=str(out))
        self.assertFalse(out.exists())
        content = json.loads(alice.share(out=str(out)))
        self.assertEqual(json.loads(alice.take_back())["checks"], sorted(t["check"] for t in content["teachings"]))

    # The other commands --------------------------------------------------------------------------------
    def test_draft_and_pursue_decide_like_ask(self):
        alice, one = self.lesson()
        ben = self.brain("ben")
        step = dict(question=ASKED, budget=2)
        self.assertEqual(ben.direct("pursue", **step)["status"], "asked")
        ben.receive(one, "alice")
        self.assertEqual(ben.direct("draft", question=ASKED)["status"], "already_answered")
        done = ben.direct("pursue", **step)
        self.assertEqual((done["status"], done["rules"][0]["origins"]), ("done", [received("alice")]))
        ben.receive(alice.take_back(), "alice")
        self.assertEqual(ben.direct("pursue", **step)["no_longer_supported"], {"relation": "niece", "lost": [NIECE]})

        # An own rule under doubt is not answered by a rival from a file.
        _, other = self.lesson("cleo", "south", rule=COUSIN)
        for story in ("west", "far"):
            ben.tell(story)
        ben.teach("Nima", "west")
        ben.direct("challenge", rule=NIECE, by="Reza", story="far")
        ben.receive(other, "cleo")
        self.assertEqual(ben.answer()[0], "held")
        drafted = ben.direct("draft", question=ASKED)
        self.assertEqual((drafted["status"], drafted["missing_rule"], [h["rule"] for h in drafted["held"]]),
                         ("drafted", PAIR, [NIECE]))

    def test_malformed_requests(self):
        ben = self.brain("ben")
        good = {"share": dict(rule=NIECE, **{"as": "alice"}), "receive": dict(file=str(ben.home / "x"), **{"from": "alice"})}
        for op, changes in (("share", dict(rule=PAIR)), ("share", {"as": " "}), ("share", {"as": None}), ("share", dict(rule=None)),
                            ("share", dict(out="relative.json")), ("share", dict(by="Omid")), ("share", dict(withdraw="yes")),
                            ("receive", {"from": ""}), ("receive", {"from": None}), ("receive", dict(file=None)),
                            ("receive", dict(file="relative.json")), ("receive", dict(accept="yes")),
                            ("receive", {"from": "a" * 101}), ("receive", dict(trust=True))):
            with self.subTest(op=op, changes=changes), self.assertRaises(ValueError):
                ben.direct(op, **{**good[op], **changes})

    # Whatever arrives, Ben's own word stands ---------------------------------------------------------------
    def test_files_never_change_what_follows_from_own_evidence(self):
        self.random_exchanges(range(4))

    def random_exchanges(self, seeds):
        """Two journals get the same own steps, and one of them also gets files in between."""
        results, senders = ("niece", "cousin", "aunt"), ("alice", "cleo", "dana")
        _, sample = self.lesson()
        start = self.brain("start")
        for i in range(6):
            start.tell(f"s{i}")
        for seed in seeds:
            rng = random.Random(seed)
            alone, ben = self.brain("alone", start), self.brain("ben", start)
            teachings = [{"check": f"{i:032x}", "origins": ["text:" + digest(["kinship_text", f"The text of s{i}."])]}
                         for i in range(8)]
            mine = alone.ask()
            for step in range(14):
                if rng.random() < 0.55:
                    sender, result = rng.choice(senders), rng.choice(results)
                    picked = rng.sample(teachings, rng.randint(1, 3))
                    back = rng.random() < 0.4
                    content = sealed(sample, publisher=sender, rule=[*PAIR, result], **(
                        dict(kind="withdrawal", teachings=None, checks=sorted(t["check"] for t in picked)) if back
                        else dict(teachings=sorted(picked, key=lambda t: t["check"]))))
                    ben.receive(content, sender)
                else:
                    op = rng.choice(("teach", "teach", "teach", "challenge", "withdraw"))
                    fields = dict(by=rng.choice(("Omid", "Sara", "Nima", "alice")), story=f"s{rng.randrange(6)}")
                    if op != "withdraw":
                        fields["rule"] = [*PAIR, rng.choice(results)]
                    said = v3.handle({"v": 1, "op": op, "world": alone.world, **fields}, {})
                    if said["ok"] or op == "teach":     # Only Ben has received rules that he could challenge.
                        ben.direct(op, said["ok"], **fields)
                    mine = alone.ask()
                his = ben.ask()
                if mine["status"] in ("answered", "conflict", "held"):
                    with self.subTest(seed=seed, step=step):
                        self.assertEqual((his["status"], his["relation"]), (mine["status"], mine["relation"]))
                else:
                    self.assertFalse([o for r in his["rules"] for o in r["origins"] if "received" not in o])

    # The steps for two people -----------------------------------------------------------------------------------
    def test_the_documented_steps_for_two_people_work_as_written(self):
        """Two folders stand for two computers. Only the json files pass between them."""
        page = (ROOT / "docs/specifications/shared-rule.md").read_text(encoding="utf-8")
        block = re.search(r"## Try it with two people.*?```sh\n(.*?)```", page, re.S).group(1)
        steps = [line for line in block.splitlines() if line.strip()]
        self.assertLessEqual(len(steps), 10)
        folders = {name: self.folder / name for name in ("Alice", "Ben")}
        for folder in folders.values():
            folder.mkdir()
        answers = []
        for line in steps:
            command, _, who = line.rpartition("#")
            for name, folder in folders.items():                          # Everything that was sent has arrived.
                for file in folder.glob("*.json"):
                    for other in folders.values():
                        if not (other / file.name).exists():
                            shutil.copy(file, other / file.name)
            words = shlex.split(command)
            self.assertEqual(words[:2], ["python", "-B"])
            done = subprocess.run([sys.executable, "-B", str(ROOT / words[2]), *words[3:]], capture_output=True, text=True,
                                  cwd=folders[re.match(r" (\w+)", who).group(1)], timeout=60)
            self.assertEqual(done.returncode, 0, line + done.stdout + done.stderr)
            if " ask " in line:
                out = json.loads(done.stdout)
                answers.append((out["status"], out["relation"], [r["hint"] for r in out["rules"]]))
        self.assertEqual(answers, [("answered", "niece", [WAITS.format("alice")]), ("missing", None, [])])


if __name__ == "__main__":
    unittest.main()
