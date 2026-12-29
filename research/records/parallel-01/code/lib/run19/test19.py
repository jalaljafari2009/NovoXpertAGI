"""Fixtures of 01.9: the four invariants of the plan, the trees, the store scenarios. Made-up two-slot worlds, no panel. python -B test19.py"""
import sys, tempfile, unittest
from itertools import product
from pathlib import Path
from store19 import *
from tree19 import *

W = list(product("ab", "cd"))
def q(uid, slot, root=None, flip=False):
    return (uid, root or uid, [("no" if flip else "is ") + w[slot] for w in W], [[slot] for _ in W])
def both(uid):
    return (uid, uid, ["".join(w) for w in W], [[0, 1] for _ in W])
def case(expanded, standard=None, lesson=None, doubt=None):
    r = [(both("r1"), "ac"), (both("r2"), "ac")]
    return make_case("e", "s", W, lesson or {0: "a", 1: "c"}, r, standard if standard is not None else expanded, expanded, doubt)


class Policies(unittest.TestCase):
    def test_yes_for_one_value_confirms_no_other(self):
        c = case([q("x", 0)])
        got, note = serve(c, [(q("x", 0), "is a")])
        self.assertEqual(note["fresh_families"], {0: 1, 1: 0})
    def test_one_no_makes_no_replacement(self):
        c = case([q("x", 0)])
        got, note = serve(c, [(q("x", 0), "is b")])
        self.assertEqual((note["status"], got["R"], got["W"]), ("DISPUTED", "", ""))
    def test_no_world_left_is_a_conflict(self):
        c = case([q("x", 0), q("y", 0)])
        got, note = serve(c, [(q("x", 0), "is a"), (q("y", 0), "is b")])
        self.assertEqual((note["status"], got["R"], got["W"], got["D"]), ("CONFLICT", "", "", ""))
    def test_a_forced_value_is_no_second_origin(self):
        c = case([q("x", 0), q("y", 1)])
        got, note = serve(c, [(q("x", 0), "is a"), (q("y", 1), "is d")])
        self.assertEqual((got["W"], got["W1"], got["W2"], got["R"]), ("0=a", "0=a", "", ""))
        self.assertEqual(note["fresh_families"][0], 1)
    def test_cover_goes_to_the_untested_slot(self):
        t = cover(case([q("x", 0), q("y", 1), q("z", 0)]))
        first_, other = t["ask"], {"x": 1, "z": 1, "y": 0}
        step = t["next"][t["expected"]]
        self.assertEqual(step["why"], "untested slot")
        self.assertEqual({"x": 0, "z": 0, "y": 1}[step["ask"]], other[first_])
    def test_unknown_tests_nothing(self):
        t = cover(case([both("m"), q("x", 0)]))
        self.assertEqual((t["ask"], t["next"][UNKNOWN]["ask"], t["next"]["ac"]["ask"]), ("m", "x", None))
    def test_third_question(self):
        c = case([q("x", 0), q("y", 1), q("z", 0), q("v", 1)])
        got = third(c, [(q("x", 0), "is a"), (q("y", 1), "is d")])
        self.assertEqual((got["target"], got["uniform"], got["eligible"]), ("z", "z", ["z"]))
        self.assertEqual(follow(c, [(q("x", 0), "is a"), (q("y", 1), "is d"), (q("z", 0), "is a")]), "0=a")
        self.assertEqual(follow(c, [(q("x", 0), "is a"), (q("y", 1), "is d"), (q("z", 0), None)]), "")
        self.assertEqual(third(c, [(q("x", 0), "is a")])["why"], "lesson not contradicted")
    def test_doubtful_story_is_passed_over(self):
        c = case([q("x", 0), q("y", 1), q("z1", 0), q("z2", 0)], doubt={"z1": [0, 1, 2, 3]})
        got = third(c, [(q("x", 0), "is a"), (q("y", 1), "is d")])
        self.assertEqual((got["calm"], sorted(got["eligible"])), ("z2", ["z1", "z2"]))
    def test_uniform_draw_ignores_the_ranking(self):
        many = [q(f"z{i}", 0) for i in range(40)]
        c = case([q("x", 0), q("y", 1), *many])
        got = [third(make_case("e", f"s{k}", W, c.lesson, c.receipts, c.standard, c.expanded), [(q("x", 0), "is a"), (q("y", 1), "is d")]) for k in range(60)]
        self.assertGreater(len({g["uniform"] for g in got}), 25)
        self.assertEqual(len({g["target"] for g in got}), 1)
    def test_gates_agree_everywhere(self):
        c = case([q("x", 0), q("y", 1), q("z", 0), both("m")])
        self.assertTrue(all(same_gate(c, a) for a in paths(c, cover(c))))
        self.assertTrue(same_gate(c, [(q("x", 0), None)]))
    def test_two_wrong_and_a_shared_checker(self):
        c = case([q("x", 0), q("y", 0)])                       # truth b, d; the checker answers from a, d
        self.assertEqual(follow(c, [(q("x", 0), "is a"), (q("y", 0), "is a")]), "0=a")
        got, _ = serve(c, [(q("x", 0), "is b"), (q("y", 0), "is b")])
        self.assertEqual((got["R"], got["D"]), ("0=b", ""))         # the experimental view follows one checker, the durable one is held


class Store(unittest.TestCase):
    def job(self, challenges, probes=()):
        ps = [both("r1"), both("r2"), q("x", 0), q("y", 1), q("z", 0), q("w", 0), *probes]
        return dict(episode="e", snapshot="s", pair=[0, 1], slots=[["A", "A"], ["B", "B"]], worlds=W, receipts=[["r1", "ac"], ["r2", "ac"]], challenges=challenges, expected={}, register={p[0]: "root-" + p[1] for p in ps}, forecasts={p[0]: [p[2], p[3]] for p in ps})
    def run_(self, challenges):
        self.dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.path, j = Path(self.dir.name) / "w.sqlite3", self.job(challenges)
        learn(self.path, j)
        return j, challenge(self.path, j)
    def arms(self, x):
        return x["arms"]["arms"]
    def test_wrong_rule(self):
        j, got = self.run_([["x", "TERM", "is b"], ["z", "TERM", "is b"]])
        a = self.arms(got["after"])
        self.assertEqual((got["before_gate"]["experimental"], a["R"], a["D"]), ({}, "0=b", ""))
        self.assertEqual(got["delivered"], ["imported", "imported", "imported"])
        self.assertEqual(regate(self.path, j)["written"], 0)
        w = withdraw(self.path, j)
        self.assertEqual((w["late"], self.arms(w["after"])["R"]), (["withdrawn", "revoked", "revoked"], ""))
        self.assertTrue(rebuild_withdrawn(self.path, j)["same"])
        r = restore(self.path, j)
        self.assertEqual((r["without_authorization"], self.arms(r["still_withdrawn"])["R"], r["authorized"], self.arms(r["after"])["R"]), ("revoked", "", "imported", "0=b"))
    def test_unknown_reply_changes_nothing(self):
        _, got = self.run_([["x", "UNKNOWN", None]])
        self.assertEqual((self.arms(got["after"])["R"], self.arms(got["after"])["D"]), ("0=a,1=c", "0=a,1=c"))
    def test_wrong_teacher_or_wrong_read_holds_only(self):
        j, got = self.run_([["x", "TERM", "is b"]])
        a = self.arms(got["after"])
        self.assertEqual((a["R"], a["W"], a["D"]), ("", "", ""))
        self.assertIn("held", got["after"]["arms"]["durable"])
        self.assertEqual(self.arms(withdraw(self.path, j)["after"])["U"], "0=a,1=c")                 # the lesson itself was never removed
    def test_third_family_refutes_the_first(self):
        _, got = self.run_([["x", "TERM", "is b"], ["z", "TERM", "is a"]])
        self.assertEqual((got["after"]["arms"]["status"], self.arms(got["after"])["R"]), ("CONFLICT", ""))
    def test_other_scope_is_untouched(self):
        j, _ = self.run_([["x", "TERM", "is b"], ["z", "TERM", "is b"]])
        self.assertEqual({int(k): v for k, v in regate(self.path, j)["other"]["live"].items()}, {0: "a", 1: "c"})
    def test_second_question_of_one_family_is_refused(self):
        j = self.job([["x", "TERM", "is b"], ["x.2", "TERM", "is b"]], [("x.2", "x", q("x", 0)[2], q("x", 0)[3])])
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            learn(Path(d) / "w.sqlite3", j)
            self.assertTrue(challenge(Path(d) / "w.sqlite3", j)["delivered"][1].startswith("refused"))
    def test_order_and_single_sources(self):
        j, _ = self.run_([["x", "TERM", "is b"], ["z", "TERM", "is b"], ["w", "TERM", "is b"]])
        self.assertTrue(rebuild(self.path, j)["same"])
        self.assertEqual([a["arms"]["R"] for a in alone(self.path, j).values()], ["0=b"] * 3)


if __name__ == "__main__":
    unittest.main()
