# SPDX-License-Identifier: MIT
"""Evidence roots: a withdrawn origin takes its copies and derivatives with it, whatever the order."""
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sqlite3
import subprocess
import sys
import unittest

from core.orchestration.world import Key, UnsupportedWorld, World, WorldError

ROOT = Path(__file__).resolve().parents[2]
OWNER, SCOPE, OTHER, BY = "owner-a", "scope/one", "scope/two", {"provider": "local-verifier"}


def key(name, store="verifier:x", revision=1):
    return Key(OWNER, store, "test.receipt/1", name, revision)


def observe(w, name, root, value="v", scope=SCOPE):
    """Every origin has content of its own. Equal content under two origins is the subject of T47."""
    return w.admit_evidence(key(name), "observation", scope, {"name": name, "value": value}, BY,
                            "supported", root=root, content=[root, value]).outcome


def copy(w, name, *of, scope=SCOPE, **more):
    return w.admit_evidence(key(name), "observation", scope, {"name": name, "copy": True}, BY, "supported",
                            upstream=[key(o) for o in of], **more).outcome


def teach(w, name, *clauses, scope=SCOPE, revision=1):
    k = key(name, "rules", revision)
    return w.admit_evidence(k, "lesson", scope, {"rule": name}, BY, "supported", clauses=clauses, quorum=2).outcome


def lessons(w, scope=SCOPE):
    return {r["payload"]["rule"] for r in w.project(OWNER, scope)["records"] if r["kind"] == "lesson"}


def active(w, scope=SCOPE):
    return set(w.evidence(OWNER, scope)["active"])


class RootTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "w.sqlite3"

    def open(self, name="w.sqlite3"):
        w = World(Path(self.tmp.name) / name)
        self.addCleanup(w.close)
        return w

    def test_copy_falls_with_the_original(self):
        w = self.open()
        observe(w, "a", "A"), observe(w, "b", "B"), copy(w, "a2", "a"), copy(w, "a3", "a2")
        teach(w, "r", ["A", "B"])
        self.assertEqual(lessons(w), {"r"})
        w.withdraw(OWNER, "verifier:x", "verifier:x/a", 1)
        self.assertEqual((lessons(w), active(w)), (set(), {"B"}))
        self.assertEqual(copy(w, "a4", "a3"), "revoked")
        self.assertEqual(observe(w, "again", "A"), "revoked")
        self.assertEqual((lessons(w), active(w)), (set(), {"B"}))

    def test_a_copy_in_memory_follows_its_own_writes_and_forgets_an_undone_one(self):
        with World(":memory:") as w:
            observe(w, "a", "root:a")
            with w.copy() as trial:
                self.assertEqual(active(trial), active(w))
                observe(trial, "b", "root:b")
                self.assertEqual((len(active(trial)), len(trial.project(OWNER, SCOPE)["records"])), (2, 2))
                with self.assertRaises(RuntimeError), trial._transaction():
                    trial._db.execute("DELETE FROM records")
                    self.assertEqual(trial.project(OWNER, SCOPE)["records"], [])
                    raise RuntimeError("undone")
                self.assertEqual(len(trial.project(OWNER, SCOPE)["records"]), 2)
                trial.revoke_root(OWNER, SCOPE, "root:a", "test")
                self.assertEqual((len(active(trial)), len(active(w))), (1, 1))
            self.assertEqual(len(w.project(OWNER, SCOPE)["records"]), 1)

    def test_a_renamed_receipt_keeps_a_rule_alive_only_while_nothing_is_bound(self):
        w = self.open()
        for k, kind, payload in ((key("a"), "observation", {"name": "a"}), (key("a2"), "observation", {"name": "a2"}),
                                 (key("r", "rules"), "lesson", {"rule": "r", "depends_on": [key("a2").text]})):
            w.admit(k, kind, SCOPE, payload, BY, "supported")
        w.withdraw(OWNER, "verifier:x", "verifier:x/a", 1)
        self.assertEqual(lessons(w), {"r"})                                   # plain records: the known defect
        for k, kind in ((key("b"), "observation"), (key("b2"), "observation"), (key("s", "rules"), "lesson")):
            w.admit(k, kind, SCOPE, {"rule": "s"} if kind == "lesson" else {"name": k.record}, BY, "supported")
        w.bind(key("b"), root="B"), w.bind(key("b2"), upstream=[key("b")]), w.bind(key("s", "rules"), upstream=[key("b2")])
        self.assertEqual(lessons(w), {"r", "s"})
        w.withdraw(OWNER, "verifier:x", "verifier:x/b", 1)
        self.assertEqual(lessons(w), {"r"})                                   # bound records fall with their source

    def test_a_removed_name_can_still_be_withdrawn(self):
        w = self.open()
        observe(w, "a", "A"), observe(w, "b", "B"), copy(w, "a2", "a"), teach(w, "r", ["A", "B"])
        w.remove_alias(OWNER, "verifier:x", "verifier:x/a", 1)
        self.assertEqual(lessons(w), {"r"})
        w.withdraw(OWNER, "verifier:x", "verifier:x/a", 1)
        self.assertEqual((lessons(w), active(w)), (set(), {"B"}))

    def test_a_product_of_support_sets_is_bounded(self):
        w = self.open()
        names = [str(i) for i in range(20)]
        for n in names:
            observe(w, n, n)
        for i in range(4):
            teach(w, "r%d" % i, *[[n, names[i - 1]] for n in names[i:i + 12] if n != names[i - 1]])
        with self.assertRaises(WorldError):
            w.admit_evidence(key("x"), "decision", SCOPE, {}, BY, upstream=[key("r%d" % i, "rules") for i in range(4)])

    def test_removing_an_alias_is_not_a_withdrawal(self):
        w = self.open()
        observe(w, "a", "A"), observe(w, "b", "B"), copy(w, "a2", "a"), teach(w, "r", ["A", "B"])
        w.withdraw(OWNER, "verifier:x", "verifier:x/a2", 1)
        self.assertEqual((lessons(w), active(w)), ({"r"}, {"A", "B"}))
        observe(w, "a-renamed", "A")
        w.remove_alias(OWNER, "verifier:x", "verifier:x/a", 1)                 # the first name goes, the source stays
        self.assertEqual((lessons(w), active(w)), ({"r"}, {"A", "B"}))
        w.remove_alias(OWNER, "verifier:x", "verifier:x/a-renamed", 1)         # no record shows it any more
        self.assertEqual((lessons(w), active(w)), (set(), {"B"}))

    def test_what_was_made_from_a_source_that_lost_its_last_name(self):
        """Made from it alone it goes on counting. Made from it and another one it needs such a record beside it."""
        shown = lambda w: {r["payload"]["name"] for r in w.project(OWNER, SCOPE)["records"]}
        for i, (alone, expected) in enumerate(((True, {"b", "both", "alone"}), (False, {"b"}))):
            w = self.open(f"{i}.sqlite3")
            observe(w, "a", "A"), observe(w, "b", "B"), copy(w, "both", "a", "b")
            if alone:
                copy(w, "alone", "a")
            w.remove_alias(OWNER, "verifier:x", "verifier:x/a", 1)
            self.assertEqual(shown(w), expected)

    def test_a_late_third_origin_a_corrected_receipt_and_a_dependent_decision(self):
        w = self.open()
        observe(w, "a", "A"), observe(w, "b", "B"), teach(w, "r", ["A", "B"])
        w.admit_evidence(key("answer"), "decision", SCOPE, {"name": "answer"}, BY, "supported", upstream=[key("r", "rules")])
        shown = lambda: {r["payload"].get("name") for r in w.project(OWNER, SCOPE)["records"] if r["kind"] == "decision"}
        self.assertEqual(shown(), {"answer"})
        observe(w, "c", "C"), teach(w, "r", ["A", "B"], ["B", "C"], revision=2)
        w.revoke_root(OWNER, SCOPE, "A")
        self.assertEqual((lessons(w), shown()), ({"r"}, set()))               # the rule is re-based, the old answer is not
        w.admit_evidence(key("b", revision=2), "observation", SCOPE, {"name": "b", "value": "new"}, BY, "supported", root="B", content="new")
        self.assertEqual(w.evidence(OWNER, SCOPE)["disputed"], [])            # a correction replaces, it does not dispute

    def test_a_derivative_that_comes_too_early(self):
        w = self.open()
        self.assertEqual((copy(w, "a3", "a2"), copy(w, "a2", "a"), teach(w, "r", ["A", "B"])), ("unresolved",) * 3)
        self.assertEqual((w.counts()["records"], w.counts()["quarantine"], active(w)), (0, 3, set()))
        observe(w, "a", "A")
        self.assertEqual((w.counts()["records"], lessons(w)), (3, set()))      # both copies settled, the rule still waits
        observe(w, "b", "B")
        self.assertEqual((w.counts()["quarantine"], lessons(w)), (0, {"r"}))
        w.revoke_root(OWNER, SCOPE, "A")
        self.assertEqual((active(w), copy(w, "a5", "a2"), lessons(w)), ({"B"}, "revoked", set()))

    def test_third_origin_keeps_one_rule_and_not_the_other(self):
        w = self.open()
        observe(w, "a", "A"), observe(w, "b", "B"), observe(w, "c", "C")
        teach(w, "stays", ["A", "B"], ["B", "C"]), teach(w, "goes", ["A", "B"], ["A", "C"])
        w.revoke_root(OWNER, SCOPE, "A")
        self.assertEqual(lessons(w), {"stays"})
        w.revoke_root(OWNER, SCOPE, "C")
        self.assertEqual(lessons(w), set())

    def test_every_order_gives_the_same_state(self):
        steps = {"a": lambda w: observe(w, "a", "A"), "alias": lambda w: observe(w, "a2", "A"), "b": lambda w: observe(w, "b", "B"),
                 "c": lambda w: observe(w, "c", "C"), "revoke": lambda w: w.revoke_root(OWNER, SCOPE, "A")}
        steps["copy"] = lambda w: copy(w, "a3", "a")
        steps["rules"] = lambda w: (teach(w, "r", ["A", "B"]), teach(w, "s", ["B", "C"]))
        seen, orders = set(), list(permutations(steps))
        for order in orders:
            with World(":memory:") as w:
                for s in order:
                    steps[s](w)
                seen.add((tuple(sorted(active(w))), tuple(sorted(lessons(w))), w.counts()["records"], w.counts()["quarantine"], w.state_digest(OWNER)))
        self.assertEqual((len(orders), len(seen)), (5040, 1))
        self.assertEqual(next(iter(seen))[:4], (("B", "C"), ("s",), 7, 0))

    def test_one_origin_is_one_vote(self):
        w = self.open()
        observe(w, "a", "A"), copy(w, "a2", "a")
        with self.assertRaises(WorldError):
            teach(w, "r", ["A", "A"])
        self.assertEqual(lessons(w), set())

    def test_conflict_under_one_origin_is_disputed(self):
        w = self.open()
        observe(w, "a", "A"), observe(w, "b", "B"), teach(w, "r", ["A", "B"])
        observe(w, "a-other", "A", "different")
        e = w.evidence(OWNER, SCOPE)
        self.assertEqual((e["disputed"], set(e["active"])), (["A"], {"B"}))
        self.assertEqual([r["state"] for r in w.project(OWNER, SCOPE)["records"] if r["kind"] == "lesson"], ["on_hold"])
        self.assertEqual({r["state"] for r in w.project(OWNER, SCOPE)["records"] if r["kind"] == "observation" and r["payload"]["name"][0] == "a"}, {"disputed"})

    def test_unknown_origin_is_quarantined(self):
        w = self.open()
        observe(w, "a", "A")
        self.assertEqual(copy(w, "x", "never-seen"), "unresolved")
        self.assertEqual(w.admit_evidence(key("y"), "observation", SCOPE, {}, BY).outcome, "unresolved")
        self.assertEqual(teach(w, "r", ["A", "Z"]), "unresolved")
        self.assertEqual((active(w), lessons(w), w.counts()["records"]), ({"A"}, set(), 1))
        observe(w, "b", "B", scope=OTHER)
        self.assertEqual(copy(w, "z", "b"), "unresolved")                     # no evidence across scopes

    def test_a_binding_cannot_be_edited(self):
        """Other origins are another content of the record. It is disputed until one of them is withdrawn."""
        w = self.open()
        observe(w, "a", "A")
        self.assertEqual(w.bind(key("a"), root="FRESH"), "conflict")
        self.assertEqual(w.admit_evidence(key("a"), "observation", SCOPE, {"name": "a", "value": "v"}, BY, "supported", root="FRESH", content="v").outcome, "conflict")
        self.assertEqual((active(w), w.evidence(OWNER, SCOPE)["disputed"]), (set(), ["A", "FRESH"]))
        self.assertEqual([r["state"] for r in w.project(OWNER, SCOPE)["records"]], ["disputed"])
        self.assertEqual(w.bind(key("a"), root="FRESH"), "conflict")
        w.revoke_root(OWNER, SCOPE, "FRESH")
        self.assertEqual((active(w), [r["state"] for r in w.project(OWNER, SCOPE)["records"]]), ({"A"}, ["supported"]))

    def test_scopes_are_separate_and_unrelated_rules_stay(self):
        w = self.open()
        for scope, p in ((SCOPE, "one-"), (OTHER, "two-")):
            for r in "ABCD":
                observe(w, p + r, r, scope=scope)
            teach(w, p + "r", ["A", "B"], scope=scope), teach(w, p + "unrelated", ["C", "D"], scope=scope)
        w.revoke_root(OWNER, SCOPE, "A")
        self.assertEqual((lessons(w), lessons(w, OTHER)), ({"one-unrelated"}, {"two-r", "two-unrelated"}))
        with self.assertRaises(ValueError):
            w.revoke_root(OWNER, SCOPE, " ")

    def test_derivatives_need_all_their_sources(self):
        w = self.open()
        for r in "abc":
            observe(w, r, r.upper())
        copy(w, "ab", "a", "b"), teach(w, "r", ["A", "B"], ["B", "C"])
        w.admit_evidence(key("from-lesson"), "lesson", SCOPE, {"rule": "child"}, BY, "supported", upstream=[key("r", "rules"), key("c")])
        w.revoke_root(OWNER, SCOPE, "A")
        self.assertEqual(lessons(w), {"r", "child"})
        self.assertNotIn("ab", {r["payload"].get("name") for r in w.project(OWNER, SCOPE)["records"]})
        w.revoke_root(OWNER, SCOPE, "C")
        self.assertEqual(lessons(w), set())

    def test_an_older_revision_does_not_return(self):
        w = self.open()
        for r in "abcd":
            observe(w, r, r.upper())
        teach(w, "r", ["A", "B"]), teach(w, "r", ["C", "D"], revision=2)
        w.revoke_root(OWNER, SCOPE, "C")
        self.assertEqual(lessons(w), set())

    def test_restart_replay_and_rebuild(self):
        with World(self.path) as w:
            observe(w, "a", "A"), copy(w, "a2", "a"), observe(w, "b", "B"), observe(w, "c", "C")
            teach(w, "r", ["A", "B"], ["B", "C"])
            w.withdraw(OWNER, "verifier:x", "verifier:x/a", 1)
        code = ("import sys, json; sys.path.insert(0, sys.argv[1]); from tests.integration.test_world_roots import *\n"
                "w = World(sys.argv[2]); print(json.dumps([observe(w, 'a', 'A'), observe(w, 'late', 'A'), copy(w, 'a9', 'a2'), sorted(active(w)), sorted(lessons(w))]))")
        p = subprocess.run([sys.executable, "-B", "-c", code, str(ROOT), str(self.path)], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        self.assertEqual(json.loads(p.stdout or "null"), ["withdrawn", "revoked", "revoked", ["B", "C"], ["r"]], p.stderr[-500:])
        clean = self.open("clean.sqlite3")
        observe(clean, "b", "B"), observe(clean, "c", "C"), teach(clean, "r", ["B", "C"])
        with World(self.path) as w:
            self.assertEqual((active(w), lessons(w)), (active(clean), lessons(clean)))

    def test_old_files(self):
        with World(self.path) as w:
            w.admit(key("a"), "observation", SCOPE, {"name": "a"}, BY, "supported")
            w.admit(key("a2"), "observation", SCOPE, {"name": "a2"}, BY, "supported")
            before = w.state_digest(OWNER)
        with World(self.path) as w:
            self.assertFalse(w.rooted)
            self.assertEqual((w.state_digest(OWNER), len(w.evidence(OWNER, SCOPE)["unbound"])), (before, 2))
            self.assertEqual(w.bind(key("a"), root="A", content="v"), "bound")
            self.assertEqual(w.state_digest(OWNER), before)
            w.bind(key("a2"), upstream=[key("a")])
            w.withdraw(OWNER, "verifier:x", "verifier:x/a", 1)
            self.assertEqual(w.project(OWNER, SCOPE)["records"], [])
        db = sqlite3.connect(self.path)
        self.assertEqual(db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0], "novoxpert.world.v2")
        db.execute("UPDATE meta SET value='novoxpert.world.v9' WHERE key='schema'"), db.commit(), db.close()
        with self.assertRaises(UnsupportedWorld):
            World(self.path)

    def test_a_failed_write_leaves_nothing(self):
        w = self.open()
        observe(w, "a", "A"), observe(w, "b", "B")
        before = w.state_digest(OWNER), w.counts()

        def stop():
            raise RuntimeError("fault")
        w._before_commit = stop
        for act in (lambda: observe(w, "c", "C"), lambda: teach(w, "r", ["A", "B"]), lambda: w.revoke_root(OWNER, SCOPE, "A")):
            with self.assertRaises(RuntimeError):
                act()
        w._before_commit = None
        self.assertEqual((w.state_digest(OWNER), w.counts(), active(w)), (*before, {"A", "B"}))


if __name__ == "__main__":
    unittest.main()
