# SPDX-License-Identifier: MIT
"""A rule falls with the revision of the check that it cites. Relations are invented."""
import unittest

from core.orchestration.composition import learn_rule, rules
from core.orchestration.world import Key, World

ME, SCOPE, PAIR = "owner", "plant-a", ("feeds", "drains")


class CitedRevision(unittest.TestCase):
    def test_a_later_check_that_says_something_else_does_not_keep_the_rule(self):
        with World(":memory:") as w:
            rule = learn_rule(w, ME, SCOPE, PAIR, "bypasses", {"case": "bench-1", "seen": "bypasses"}, "bench")
            self.assertEqual(rules(w, ME, SCOPE), {PAIR: {"bypasses": rule.text}})
            store, record = "verifier:bench", f"{SCOPE}/{PAIR[0]}/{PAIR[1]}"
            w.admit(Key(ME, store, "novoxpert.check/1", record, 2), "observation", SCOPE,
                    {"case": "bench-1", "seen": "nothing"}, {"provider": "local-verifier"}, "supported")
            w.withdraw(ME, store, f"{store}/{record}", 1)
            self.assertEqual(rules(w, ME, SCOPE), {})


if __name__ == "__main__":
    unittest.main()
