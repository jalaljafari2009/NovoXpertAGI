# SPDX-License-Identifier: MIT
"""``read`` and ``teach`` say when a story has the same text as another one.

Both names stand for one origin. Without a word about it, two people could teach one rule on two names and
wonder why it stays provisional. Stories, people and rules are invented.
"""
from pathlib import Path
import json
import sys
import unittest

from applications.cli import v3
from core.orchestration.world import Key, World
sys.path.insert(0, str(Path(__file__).parent))
import test_provisional_rules as people  # noqa: E402

TEXT, SPACED, OTHER = "The first story.", "The  first\nstory. ", "Another story."
NOTE = '"two" is the same text as "one": both count once, and withdrawing one withdraws both.'


class SameText(unittest.TestCase):
    setUp, direct, add, teach = (getattr(people.ProvisionalRules, name) for name in ("setUp", "direct", "add", "teach"))

    def read(self, name, text, ok=True, **more):
        (self.home / "reply.json").write_text(json.dumps(people.reply(edges=people.ONE)), encoding="utf-8")
        request = {"v": 1, "op": "read", "task": "kinship_text", "text": text, "source": name, "world": self.world, **more}
        out = v3.handle({k: v for k, v in request.items() if v is not None}, {v3.ENV: str(self.home)})
        self.assertEqual(out["ok"], ok, out)
        return out

    def test_read_names_the_other_story(self):
        alone = self.read("two", SPACED, world=None)
        self.assertNotIn("same_text", self.read("one", TEXT))
        out = self.read("two", SPACED)
        self.assertEqual(out.pop("same_text"), {"names": ["one"], "note": NOTE})
        out["stored"]["persisted"] = False
        self.assertEqual(out, alone, "the rest of the reply stays as it was")
        self.assertNotIn("same_text", self.read("three", OTHER))

    def test_three_names_for_one_text(self):
        for name in ("one", "two", "three"):
            out = self.read(name, TEXT)
        self.assertEqual(out["same_text"], {"names": ["one", "two"], "note":
            '"three" is the same text as "one" and "two": all count once, and withdrawing one withdraws all.'})

    def test_nothing_is_said_without_another_story(self):
        self.read("one", TEXT)
        self.assertNotIn("same_text", self.read("one", TEXT))
        self.assertNotIn("same_text", self.read("two", TEXT, scope="somewhere else"))
        self.assertNotIn("same_text", self.read("two", TEXT, world=None))
        self.read("three", SPACED)
        self.assertNotIn("same_text", self.read("three", OTHER, ok=False), "another text under a name that is taken is not stored")

    def test_teach_says_why_the_rule_stays_provisional(self):
        self.read("one", TEXT), self.read("two", SPACED), self.read("three", OTHER)
        for name in ("one", "two", "three"):
            for edge in people.ONE:
                self.direct("confirm", relation=list(edge), source=name, by="Mina")
        first, second = self.teach("Omid", story="one"), self.teach("Sara", story="two")
        self.assertEqual((first["same_text"]["names"], second["state"], second["same_text"]), (["two"], "provisional", {"names": ["one"], "note": NOTE}))
        again = self.teach("Sara", story="two")
        self.assertEqual((again["status"], again["same_text"]["note"]), ("already_taught", NOTE))
        third = self.teach("Vera", story="three")
        self.assertEqual((third["state"], "same_text" in third), ("confirmed", False))
        self.assertNotIn("same_text", self.teach("Nora", reference="A book of families"))

    def test_a_story_that_was_made_from_another_one_is_not_the_same_text(self):
        """Another program can bind the relations of a story to the text that the story was made from."""
        self.read("one", TEXT), self.direct("confirm", relation=list(people.ONE[0]), source="one", by="Mina")
        self.read("two", OTHER)
        with World(self.world) as w:
            [first] = [o["key"] for o in w.originals(v3.OWNER, v3.GRAPH_SCOPE) if o["payload"].get("name") == "one"]
            for r in w.project(v3.OWNER, v3.GRAPH_SCOPE)["records"]:
                if r["payload"].get("source") == "two":
                    self.assertEqual(w.bind(Key(*json.loads(r["key"])), upstream=[Key(*json.loads(first))]), "bound")
        self.teach("Omid", story="one")
        out = self.teach("Sara", story="two")
        self.assertEqual((out["state"], "same_text" in out), ("provisional", False))

    def test_the_sentence_is_true_and_is_not_said_when_it_is_not(self):
        self.read("one", TEXT), self.read("two", SPACED)
        for edge in people.ONE:
            self.direct("confirm", relation=list(edge), source="two", by="Mina")
        self.teach("Omid", story="one"), self.teach("Sara", story="two")
        out = self.direct("withdraw", story="two", by="Mina")
        self.assertEqual((out["target"]["same_origin"], out["target"]["rules_stopped"]), (["one"], [people.NIECE]))
        for name in ("one", "two"):
            self.assertEqual(self.direct("teach", rule=people.NIECE, by="Omid", story=name)["reason"], "source_withdrawn")
        self.assertNotIn("same_text", self.read("two", SPACED), "this text does not count any more, not even once")
        self.read("four", TEXT)
        self.assertNotIn("same_text", self.read("five", TEXT), "four has the same text, and it does not count either")


if __name__ == "__main__":
    unittest.main()
