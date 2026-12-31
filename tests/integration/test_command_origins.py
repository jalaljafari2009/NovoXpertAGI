# SPDX-License-Identifier: MIT
"""Withdrawing a story takes its renamed copies and the rules taught on it, command by command.

Every step is a new process, so every step follows a restart. A stub worker stands in for a
local install. Stories, people and rules are invented. Nothing here runs or measures ERGT.
"""
import json
from pathlib import Path
import sys
import unittest
from unittest import mock

from adapters.readers.origins import admit_story, bind_origins
from applications.cli import v3
from core.orchestration.composition import learn_rule
from core.orchestration.world import Key, World
sys.path.insert(0, str(Path(__file__).parent))
import test_graph_commands as base  # noqa: E402
from test_real_read import reply  # noqa: E402

NIECE, ONE, OTHER, TWO = base.NIECE, base.ONE, base.OTHER, base.TWO
NIECE_ROW = ["brother", "daughter", "niece"]


class CommandOrigins(unittest.TestCase):
    setUp, cli, confirm, ask, direct = (getattr(base.GraphCommands, name) for name in (
        "setUp", "cli", "confirm", "ask", "direct"))

    def read(self, name, edges, text, code=0):
        (self.home / "reply.json").write_text(json.dumps(reply(edges=edges)), encoding="utf-8")
        return self.cli("read", "kinship_text", "--text", text, "--source", name, reader=True, code=code)

    def story(self, name, edges, text):
        self.read(name, edges, text)
        self.confirm(name, edges)

    def test_a_renamed_copy_does_not_keep_the_rule_alive(self):
        self.story("one", ONE, "The first story.")
        self.story("renamed", ONE, "The  first\nstory. ")           # same words, other name and spacing
        self.story("two", TWO, "Another story.")
        self.story("other", OTHER, "A third story.")
        self.cli("teach", *NIECE, "--story", "one", "--by", "Omid")
        self.cli("teach", "--rule", "mother", "father", "grandfather", "--reference", "a table", "--by", "Omid")
        self.assertEqual(self.ask("Gina", "Iris")["relation"], "niece")
        unrelated = self.ask("Dan", "Fred")
        self.assertEqual(unrelated["relation"], "grandfather")

        out = self.cli("withdraw", "--story", "one", "--by", "Sara", "--note", "invented")
        self.assertEqual(out["target"], {"story": "one", "same_origin": ["renamed"], "relations_stopped": 4,
                                         "rules_stopped": [NIECE_ROW]})
        for source in ("one", "renamed"):
            self.assertEqual(self.ask("Ava", "Cleo", source=source)["status"], "missing")
        gone = self.ask("Gina", "Iris")                              # its own relations are untouched
        self.assertEqual((gone["status"], gone["missing"]), ("missing", [["brother", "daughter"]]))
        self.assertEqual(self.ask("Dan", "Fred"), unrelated)

        # Neither the old name nor a copy that arrives later brings anything back.
        self.read("one", ONE, "The first story.")
        self.read("late copy", ONE, "The first story.")
        self.assertEqual(self.ask("Gina", "Iris"), gone)
        late = self.cli("confirm", "--source", "late copy", "--relation", *ONE[0], "--by", "Mina", code=1)
        self.assertEqual(late["reason"], "source_withdrawn")
        taught = self.cli("teach", *NIECE, "--story", "late copy", "--by", "Omid", code=1)
        self.assertEqual(taught["reason"], "source_withdrawn")
        self.assertEqual(self.cli("withdraw", "--story", "one", "--by", "Sara", code=1)["reason"], "not_found")

        # An independent story can teach the same rule again.
        self.cli("teach", *NIECE, "--story", "two", "--by", "Omid")
        self.assertEqual(self.ask("Gina", "Iris")["relation"], "niece")

    def test_withdrawing_the_copy_withdraws_the_text(self):
        self.story("one", ONE, "The first story.")
        self.story("renamed", ONE, "The first story.")
        self.story("two", TWO, "Another story.")
        self.cli("teach", *NIECE, "--story", "one", "--by", "Omid")
        self.assertEqual(self.cli("withdraw", "--story", "renamed", "--by", "Sara")["target"]["same_origin"], ["one"])
        self.assertEqual(self.ask("Gina", "Iris")["status"], "missing")

    def test_the_same_relations_from_another_text_are_another_origin(self):
        self.story("one", ONE, "The first story.")
        self.story("reworded", ONE, "A different wording.")
        self.cli("teach", *NIECE, "--story", "reworded", "--by", "Omid")
        out = self.cli("withdraw", "--story", "one", "--by", "Sara")
        self.assertEqual((out["target"]["same_origin"], out["target"]["rules_stopped"]), ([], []))
        self.assertEqual(self.ask("Ava", "Cleo")["relation"], "niece")

    def test_a_reference_takes_its_rules_with_it(self):
        self.story("one", ONE, "The first story.")
        self.cli("teach", *NIECE, "--reference", "a table", "--by", "Omid")
        self.assertEqual(self.ask("Ava", "Cleo")["relation"], "niece")
        out = self.cli("withdraw", "--reference", "a table", "--by", "Sara")
        self.assertEqual(out["target"]["rules_stopped"], [NIECE_ROW])
        self.assertEqual(self.ask("Ava", "Cleo")["status"], "missing")
        self.assertEqual(self.cli("teach", *NIECE, "--reference", "a table", "--by", "Omid", code=1)["reason"],
                         "source_withdrawn")

    def test_a_journal_from_before_the_bindings_is_bound_on_withdrawal(self):
        with mock.patch("adapters.readers.origins.bind_origins"):      # as the earlier commands left it
            (self.home / "reply.json").write_text(json.dumps(reply(edges=ONE)), encoding="utf-8")
            for name in ("one", "renamed"):
                v3.handle({"v": 1, "op": "read", "task": "kinship_text", "text": "The first story.",
                           "source": name, "world": self.world}, {v3.ENV: str(self.home)})
                for edge in ONE:
                    self.direct("confirm", relation=list(edge), source=name, by="Mina")
        with World(self.world) as w:
            learn_rule(w, v3.OWNER, v3.GRAPH_SCOPE, ("brother", "daughter"), "niece",
                       {"schema": v3.TAUGHT, "rule": NIECE_ROW, "taught_by": "Omid", "story": "one",
                        "reference": None, "note": None}, "Omid")
            self.assertFalse(w.rooted)
        self.assertEqual(self.ask("Ava", "Cleo")["relation"], "niece")
        out = self.cli("withdraw", "--story", "one", "--by", "Sara")
        self.assertEqual((out["target"]["relations_stopped"], out["target"]["rules_stopped"]), (4, [NIECE_ROW]))

    def test_an_older_story_without_a_text_digest_is_withdrawn_but_its_copy_is_not_recognized(self):
        with mock.patch("adapters.readers.world_bridge._text_digest", return_value=None):
            (self.home / "reply.json").write_text(json.dumps(reply(edges=ONE)), encoding="utf-8")
            for name in ("one", "renamed"):
                v3.handle({"v": 1, "op": "read", "task": "kinship_text", "text": "The first story.",
                           "source": name, "world": self.world}, {v3.ENV: str(self.home)})
        for name in ("one", "renamed"):
            for edge in ONE:
                self.direct("confirm", relation=list(edge), source=name, by="Mina")
        self.direct("teach", rule=NIECE_ROW, story="one", by="Omid")
        out = self.direct("withdraw", story="one", by="Sara")["target"]
        self.assertEqual((out["same_origin"], out["relations_stopped"], out["rules_stopped"]), ([], 2, [NIECE_ROW]))

    def test_an_interrupted_withdrawal_can_be_repeated_and_binding_twice_changes_nothing(self):
        self.story("one", ONE, "The first story.")
        self.cli("teach", *NIECE, "--story", "one", "--by", "Omid")
        with World(self.world) as w:
            before = w.state_digest(v3.OWNER), w.counts()
            bind_origins(w, v3.OWNER, v3.GRAPH_SCOPE, v3.TAUGHT)
            self.assertEqual((w.state_digest(v3.OWNER), w.counts()), before)
        with mock.patch.object(World, "revoke_root", side_effect=KeyboardInterrupt), \
                self.assertRaises(KeyboardInterrupt):
            self.direct("withdraw", story="one", by="Sara")
        self.assertEqual(self.direct("withdraw", story="one", by="Sara")["status"], "withdrawn")
        self.assertEqual(self.ask("Ava", "Cleo")["status"], "missing")

    # The name of a story that was withdrawn ------------------------------------------------------------
    def answers(self, name, edge=ONE[0], **more):
        """What confirm, teach and challenge say about one story name."""
        return [self.direct(op, by="Reza", **what, **more).get("reason", "done") for op, what in (
            ("confirm", {"source": name, "relation": list(edge)}), ("teach", {"story": name, "rule": NIECE_ROW}),
            ("challenge", {"story": name, "rule": NIECE_ROW}))]

    def test_a_withdrawn_story_is_called_withdrawn_and_not_unknown(self):
        self.story("one", ONE, "The first story.")
        self.cli("teach", *NIECE, "--story", "one", "--by", "Omid")
        self.assertEqual(self.answers("none"), ["not_found", "unknown_story", "unknown_story"])
        self.cli("withdraw", "--story", "one", "--by", "Sara")
        for op, what in (("teach", (*NIECE, "--story", "one")), ("confirm", ("--source", "one", "--relation", *ONE[0]))):
            self.assertEqual(self.cli(op, *what, "--by", "Mina", code=1)["reason"], "source_withdrawn")
        self.assertEqual(self.answers("one"), ["source_withdrawn"] * 3)
        self.assertEqual(self.answers("none"), ["not_found", "unknown_story", "unknown_story"])     # It never existed.
        self.assertEqual(self.answers("one", ("Zoe", "mother", "Kim"))[0], "source_withdrawn")     # It never said this.
        self.assertEqual(self.answers("one", scope="elsewhere"), ["not_found", "unknown_story", "unknown_story"])
        self.assertEqual(self.direct("withdraw", relation=list(ONE[0]), source="one", by="Sara")["reason"], "not_found")

    def test_the_same_text_read_again_under_the_old_name_stays_withdrawn(self):
        self.story("one", ONE, "The first story.")
        self.read("renamed", ONE, "The first story.")                # Nobody confirmed anything in it.
        self.cli("withdraw", "--story", "one", "--by", "Sara")
        for name in ("one", "renamed"):
            self.assertEqual(self.read(name, ONE, "The first story.")["stored"]["already_seen"], 2)
            self.assertEqual(self.answers(name), ["source_withdrawn"] * 3)
        self.read("one", [*ONE, OTHER[0]], "The first story.")      # A relation that was not found before.
        for edge in (ONE[0], OTHER[0]):
            self.assertEqual(self.answers("one", edge), ["source_withdrawn"] * 3)

    def test_a_corrected_text_under_the_name_of_a_withdrawn_story_counts(self):
        self.story("one", ONE, "The first story.")
        self.cli("withdraw", "--story", "one", "--by", "Sara")
        self.read("one", ONE[:1], "The corrected story.", code=1)    # Another text under one name is a conflict for ``read``.
        self.assertEqual(self.answers("one", ONE[1]), ["not_found", "done", "not_independent"])     # Only the old text said this.
        self.assertEqual(self.answers("one")[0], "done")
        self.cli("withdraw", "--story", "one", "--by", "Sara")
        self.assertEqual(self.answers("one"), ["source_withdrawn"] * 3)

    def test_a_story_that_only_lost_its_relations_is_not_called_withdrawn(self):
        self.story("one", ONE, "The first story.")
        for edge in ONE:
            self.cli("withdraw", "--source", "one", "--relation", *edge, "--by", "Sara")
        self.assertEqual(self.answers("one"), ["not_found", "unknown_story", "unknown_story"])

    def test_what_a_participant_took_back_is_not_told_and_what_waits_is_on_hold(self):
        def receive(name, root, who):
            with World(self.world) as w:
                story, _ = admit_story(w, v3.OWNER, v3.GRAPH_SCOPE, name, "Text of " + name, root=root, supplier=who)
                w.admit_evidence(Key(v3.OWNER, "peer:" + who, "invented/1", name, 1), "observation", v3.GRAPH_SCOPE,
                                 dict(zip(("head", "relation", "tail"), ONE[0]), source=name),
                                 {"provider": "peer", "supplier": who}, "supported", upstream=[story])
        receive("letter", "dana:1", "dana")
        receive("sent", "dana:2", "dana")
        with World(self.world) as w:
            w.revoke_root(v3.OWNER, v3.GRAPH_SCOPE, "dana:1", by="dana")
        self.assertEqual(self.answers("letter"), ["not_found", "unknown_story", "unknown_story"])   # As if it had never come.
        self.assertEqual(self.direct("withdraw", story="sent", by="Sara")["status"], "withdrawn")
        self.assertEqual(self.answers("sent"), ["source_withdrawn"] * 3)                            # Here Sara did it.
        self.read("sent", ONE, "Text of sent")                      # The same text from another source under the same name.
        self.assertEqual(self.answers("sent"), ["source_on_hold"] * 3)
        self.story("one", ONE, "The first story.")
        self.direct("withdraw", story="one", by="Sara")
        receive("one", "dana:3", "dana")                            # Another text of somebody else under this name.
        self.assertEqual(self.answers("one"), ["done", "done", "not_independent"])

    def test_an_unknown_story_or_two_targets_are_refused(self):
        self.story("one", ONE, "The first story.")
        self.assertEqual(self.direct("withdraw", story="none", by="Sara")["reason"], "not_found")
        for bad in ({"story": "one", "reference": "a table"}, {"story": "one", "source": "one"}, {"story": " "}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.direct("withdraw", by="Sara", **bad)
        self.assertEqual(self.direct("withdraw", story="one", by="Sara", scope="elsewhere")["reason"], "not_found")


if __name__ == "__main__":
    unittest.main()
