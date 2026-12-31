# SPDX-License-Identifier: MIT
"""Install the package of family rules, and leave alone what a person stored (T40).

``cli`` starts a new process, ``direct`` opens the journal again. Stories and people are
invented. Nothing here runs or measures ERGT.
"""
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

from adapters.readers import origins, teachings
from applications.cli import install, v3
from core.orchestration.composition import stored_rules
from core.orchestration.world import Key, World
sys.path.insert(0, str(Path(__file__).parent))
import test_graph_commands as base  # noqa: E402
from test_real_read import reply  # noqa: E402

NAME = "family-rules-1"
PACKAGE = install.load(NAME)
RULES = {g: [r["rule"] for r in PACKAGE["rules"] if r["group"] == g] for g in PACKAGE["groups"]}
PAIR, NIECE = ["brother", "daughter"], ["brother", "daughter", "niece"]
ORIGIN = {"story": None, "reference": NAME + ": always", "taught_by": NAME}


class Install(unittest.TestCase):
    setUp, cli, direct = (getattr(base.GraphCommands, name) for name in ("setUp", "cli", "direct"))

    def story(self, name, edges=base.ONE):
        (self.home / "reply.json").write_text(json.dumps(reply(edges=edges)), encoding="utf-8")
        v3.handle({"v": 1, "op": "read", "task": "kinship_text", "text": "Story " + name, "source": name,
                   "world": self.world}, {v3.ENV: str(self.home)})
        for edge in edges:
            self.assertTrue(self.direct("confirm", relation=list(edge), source=name, by="Mina")["ok"])

    def empty(self):
        with World(self.world):
            pass

    def install(self, by="Mina", **more):
        return self.direct("install", package=NAME, by=by, **more)

    def rules(self):
        with World(self.world) as w:
            return {(*pair, r) for pair, results in stored_rules(w, v3.OWNER, v3.GRAPH_SCOPE).items() for r in results}

    def view(self, rule=NIECE):
        with World(self.world) as w:
            return v3._rule_views(w, v3.GRAPH_SCOPE, rule[:2]).get(rule[2])

    def state(self):
        with World(self.world) as w:
            return w.state_digest(v3.OWNER)

    def test_an_empty_journal_answers_after_one_command(self):
        self.story("one")
        self.assertEqual(self.cli("ask", "--question", "Ava", "Cleo")["status"], "missing")
        out = self.cli("install", "--package", NAME, "--by", "Mina")
        self.assertEqual((out["status"], out["installed"], out["skipped"], out["under_doubt"]), ("installed", 38, [], []))
        self.assertEqual(out["groups"], {"always": NAME + ": always"})
        self.assertIn("wrong answers in some real ones", out["remark"])
        self.assertNotIn("\n", out["remark"])
        answer = self.cli("ask", "--question", "Ava", "Cleo")
        self.assertEqual((answer["relation"], answer["rules"][0]["state"], answer["rules"][0]["origins"]),
                         ("niece", "provisional", [ORIGIN]))
        self.assertEqual(self.rules(), {tuple(r) for r in RULES["always"]})

    def test_the_journal_equals_one_taught_rule_by_rule(self):
        self.empty()
        self.install()
        installed = self.state()
        self.setUp()
        self.empty()
        for rule in RULES["always"]:
            self.direct("teach", rule=rule, reference=ORIGIN["reference"], by=NAME, note="Installed by Mina.")
        self.assertEqual(self.state(), installed)

    def test_the_second_group_only_on_request_and_the_third_never(self):
        self.empty()
        self.install()
        out = self.install(also="usual")
        self.assertEqual((out["installed"], out["already_installed"], out["skipped"]), (62, 38, []))
        self.assertEqual(self.rules(), {tuple(r) for r in RULES["always"] + RULES["usual"]})
        with self.assertRaises(ValueError):
            self.install(also="never")
        self.cli("install", "--package", NAME, "--by", "Mina", "--also", "never", code=2)

    def test_the_package_is_the_teacher_and_never_counts_twice(self):
        self.story("one")
        self.install()
        before = self.state()
        for by in ("Mina", "Sara"):                            # the same person, then somebody else
            out = self.cli("install", "--package", NAME, "--by", by)
            self.assertEqual((out["status"], out["installed"], out["already_installed"]), ("already_installed", 0, 38))
            self.assertEqual((self.view()["state"], self.view()["origins"]), ("provisional", [ORIGIN]))
        self.assertEqual(self.state(), before)
        with World(self.world) as w:
            notes = {r["payload"].get("note") for r in w.project(v3.OWNER)["records"]
                     if r["payload"].get("taught_by") == NAME}
        self.assertEqual(notes, {"Installed by Mina."})

    def test_a_person_with_a_story_confirms_a_package_rule_in_either_order(self):
        for package_first in (True, False):
            with self.subTest(package_first=package_first):
                self.setUp()
                self.story("one")
                steps = [self.install, lambda: self.direct("teach", rule=NIECE, story="one", by="Omid")]
                for step in steps if package_first else steps[::-1]:
                    self.assertTrue(step()["ok"])
                self.assertEqual(self.view()["state"], "confirmed")
                self.assertIn(ORIGIN, self.view()["origins"])
        self.setUp()
        self.empty()
        self.install()
        self.direct("teach", rule=NIECE, reference="a kinship table", by="Omid")       # two references do not
        self.assertEqual(self.view()["state"], "provisional")

    def test_another_result_of_a_person_stays_alone(self):
        self.story("one")
        self.direct("teach", rule=[*PAIR, "cousin"], story="one", by="Omid")
        out = self.install()
        self.assertEqual((out["installed"], out["skipped"]), (37, [
            {"rule": NIECE, "reason": "another_rule_is_stored", "stored": [[*PAIR, "cousin"]]}]))
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["relation"], "cousin")

    def test_installing_again_does_not_lift_a_doubt(self):
        self.story("one")
        self.install()
        self.direct("challenge", rule=NIECE, story="one", by="Reza")
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["status"], "held")
        before = self.state()
        for by in ("Mina", "Sara"):
            self.assertEqual(self.install(by)["under_doubt"], [NIECE])
            self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["status"], "held")
        self.assertEqual(self.state(), before)
        self.direct("withdraw", rule=PAIR, by="Mina")          # nor does removing the rule in between
        out = self.install()
        self.assertEqual((out["installed"], out["under_doubt"]), (1, [NIECE]))
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["status"], "held")

    def test_a_first_installation_does_not_lift_a_doubt_either(self):
        self.story("one")
        self.story("two", base.TWO)
        self.direct("teach", rule=NIECE, story="one", by="Omid")
        self.direct("challenge", rule=NIECE, story="two", by="Reza")
        out = self.install()                                   # as a second origin it would confirm the rule
        self.assertEqual((out["installed"], out["skipped"]), (37, [{"rule": NIECE, "reason": "under_doubt"}]))
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["status"], "held")

    def test_one_rule_or_a_whole_group_can_be_withdrawn(self):
        self.story("one")
        self.install(also="usual")
        self.direct("withdraw", rule=PAIR, by="Sara")
        self.assertEqual(len(self.rules()), 99)
        self.assertEqual(self.install()["installed"], 1)       # one rule can come back
        out = self.cli("withdraw", "--reference", NAME + ": usual", "--by", "Sara")
        self.assertEqual(len(out["target"]["rules_stopped"]), 62)
        self.assertEqual(self.rules(), {tuple(r) for r in RULES["always"]})
        self.assertTrue(self.install()["ok"])
        self.cli("withdraw", "--reference", NAME + ": always", "--by", "Sara")
        self.assertEqual(self.rules(), set())
        before = self.state()
        out = self.cli("install", "--package", NAME, "--by", "Mina", code=1)
        self.assertEqual((out["reason"], out["groups"]), ("package_withdrawn", ["always"]))
        self.assertIn("newer version", out["hint"])
        self.assertEqual((self.state(), self.rules()), (before, set()))
        self.assertEqual(self.install(scope="elsewhere")["installed"], 38)

    def put(self, name, payload, root, content):
        """Store what the invented participant Mallory sent, under an origin that the local program assigns."""
        key = Key(v3.OWNER, "peer:mallory", payload["schema"], name, 1)
        with World(self.world) as w:
            return key, w.admit_evidence(
                key, "observation", v3.GRAPH_SCOPE, payload, {"provider": "peer", "supplier": "mallory"}, "supported",
                root=root or teachings._check_root(key), content=content).outcome

    def book(self, root="mallory:book"):
        """The reference of the package once more, under another root."""
        name = ORIGIN["reference"]
        return self.put("book", {"schema": origins.ORIGIN, "kind": "reference", "name": "a copy", "root": root}, root,
                        origins.reference_root(name))[1]

    def rule_of_the_package(self, name, root):
        """The rule once more: the same person, result and content. Its origin is ``root``."""
        payload = {"schema": v3.TAUGHT, "rule": NIECE, "taught_by": NAME, "story": None, "reference": "a copy",
                   "note": "sent", "origin_roots": [root]}
        out = self.put(name, payload, None, teachings.content_of(payload))[1]
        with World(self.world) as w:
            teachings.settle_all(w, v3.OWNER, v3.GRAPH_SCOPE, v3.TAUGHT)
        return out

    def test_a_copy_of_a_withdrawn_package_revives_nothing_and_a_person_still_counts(self):
        for copy_first in (True, False):
            with self.subTest(copy_first=copy_first):
                self.setUp()
                self.story("one")
                self.install()
                same = origins.reference_root(ORIGIN["reference"])
                steps = [lambda: self.direct("withdraw", reference=ORIGIN["reference"], by="Sara"),
                         lambda: (self.book(), self.rule_of_the_package("on-the-copy", "mallory:book"),
                                  self.rule_of_the_package("on-the-same", same))]
                for step in steps[::-1] if copy_first else steps:
                    step()
                self.assertEqual(self.rules(), set())
                self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["status"], "missing")
                with World(self.world) as w:
                    self.assertEqual(set(origins.holds(w, v3.OWNER, v3.GRAPH_SCOPE)), {"mallory:book"})
                # The same rule from a person with a story is no copy. It counts, and the copy does not confirm it.
                taught = self.direct("teach", rule=NIECE, story="one", by="Omid")
                self.assertEqual((taught["status"], taught["state"], [o["taught_by"] for o in taught["origins"]]),
                                 ("taught", "provisional", ["Omid"]))
                self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["relation"], "niece")
                self.assertEqual(self.install()["reason"], "package_withdrawn")
                # The owner may release the copy. The package itself stays withdrawn.
                self.direct("release", origin="mallory:book", by="Mina", note="They wrote it on their own")
                self.assertEqual(self.direct("teach", rule=NIECE, story="one", by="Omid")["state"], "confirmed")
                self.assertEqual(self.install()["reason"], "package_withdrawn")

    def test_a_package_on_hold_is_not_installed(self):
        self.story("one")
        self.book()
        with World(self.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "mallory:book")
        out = self.install()
        self.assertEqual((out["ok"], out["reason"], out["groups"]), (False, "package_on_hold", ["always"]))
        self.assertEqual((self.rules(), self.install()["reason"]), (set(), "package_on_hold"))
        self.assertTrue(self.direct("release", reference=ORIGIN["reference"], by="Mina", note="Independent")["ok"])
        self.assertEqual((self.install()["installed"], len(self.rules())), (38, 38))

    def test_an_interrupted_installation_is_finished_by_the_same_command(self):
        plain = World._bump
        for stop in (1, 3, 4, 5, 6, 7, 50, 101):
            with self.subTest(stop=stop):
                self.setUp()
                self.empty()
                seen = 0

                def bump(world):
                    nonlocal seen
                    seen += 1
                    if seen == stop:
                        raise KeyboardInterrupt
                    return plain(world)
                with mock.patch.object(World, "_bump", bump), self.assertRaises(KeyboardInterrupt):
                    self.install()
                self.assertLess(len(self.rules()), 38)
                self.assertEqual(self.install()["skipped"], [])
                self.assertEqual(self.rules(), {tuple(r) for r in RULES["always"]})
                self.assertEqual(self.install()["status"], "already_installed")

    def carry(self, rule, sender, receiver, name="alice", **more):
        """Share a rule from one journal, and store the file in another one."""
        self.world = sender
        out = self.direct("share", rule=rule, **{"as": name}, **more)
        self.assertTrue(out["ok"], out)
        path = self.home / f"{len(list(self.home.iterdir()))}.json"
        path.write_text(out["file"], encoding="utf-8", newline="")
        self.world = receiver
        self.assertTrue(self.direct("receive", file=str(path), accept=True, **{"from": name})["ok"])
        return out["file"]

    def test_a_shared_rule_of_the_package_names_the_sender_and_not_the_package(self):
        alice, ben = str(self.home / "alice.sqlite3"), str(self.home / "ben.sqlite3")
        self.world = alice
        self.empty()
        self.install()
        self.world = ben
        self.story("one")
        file = self.carry(NIECE, alice, ben)
        self.assertNotIn(NAME, file)                           # Only the digest of the reference is in it.
        sent = {"story": None, "reference": None, "taught_by": "alice", "received": True}
        rule = self.direct("ask", question=["Ava", "Cleo"])["rules"][0]
        self.assertEqual((rule["state"], rule["use"], rule["origins"]), ("provisional", "received", [sent]))
        # Ben has the same package. It is still one origin, and his own copy stays when Alice takes hers back.
        self.assertEqual(self.install()["installed"], 38)
        self.assertEqual((self.view()["state"], self.view()["origins"]), ("provisional", [ORIGIN, sent]))
        self.carry(NIECE, alice, ben, withdraw=True)
        self.assertEqual((self.view()["state"], self.view()["origins"]), ("provisional", [ORIGIN]))
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["relation"], "niece")

    def test_a_received_rule_does_not_keep_a_rule_of_the_package_out(self):
        dora, ben = str(self.home / "dora.sqlite3"), str(self.home / "ben.sqlite3")
        self.world = dora
        self.story("theirs")
        self.direct("teach", rule=[*PAIR, "cousin"], story="theirs", by="Dora")
        self.world = ben
        self.story("one")
        self.carry([*PAIR, "cousin"], dora, ben, name="dora")
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["relation"], "cousin")
        out = self.install()
        self.assertEqual((out["installed"], out["skipped"]), (38, []))
        self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["relation"], "niece")

    def test_installing_does_not_confirm_a_received_rule_in_either_order(self):
        self.world = alice = str(self.home / "alice.sqlite3")
        self.story("theirs")
        self.direct("teach", rule=NIECE, story="theirs", by="Alice")
        for package_first in (True, False):
            with self.subTest(package_first=package_first):
                self.world = ben = str(self.home / f"ben-{package_first}.sqlite3")
                self.story("one")
                steps = [self.install, lambda: self.carry(NIECE, alice, ben)]
                for step in steps if package_first else steps[::-1]:
                    step()
                # Both origins are listed, but nobody at Ben's side has checked anything.
                self.assertEqual((self.view()["state"], len(self.view()["origins"])), ("provisional", 2))
                self.assertEqual(self.install()["status"], "already_installed")
                self.assertEqual(self.view()["state"], "provisional")
                self.assertEqual(self.direct("ask", question=["Ava", "Cleo"])["relation"], "niece")
                self.assertTrue(self.direct("teach", rule=NIECE, story="one", by="Ben")["ok"])
                self.assertEqual(self.view()["state"], "confirmed")

    def test_malformed_requests(self):
        self.assertEqual(self.direct("install", package=NAME, by="Mina")["reason"], "world_missing")
        self.empty()
        for bad in ({"by": "Mina"}, {"package": NAME}, {"package": "none", "by": "Mina"},
                    {"package": "../data/family-rules-1", "by": "Mina"}, {"package": NAME, "by": "Mina", "rule": NIECE}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.direct("install", **bad)
        self.cli("install", "--package", "none", "--by", "Mina", code=2)


if __name__ == "__main__":
    unittest.main()
