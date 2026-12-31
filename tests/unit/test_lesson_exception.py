# SPDX-License-Identifier: MIT
"""One exception to a lesson: value, trace, and withdrawal in the world journal. All cases are invented."""
from itertools import permutations
import json
import unittest

from core.orchestration.lesson import EXCEPTION, UNLESS, apply
from core.orchestration.lesson_journal import decide
from core.orchestration.profile import PROFILE, Event
from core.orchestration.world import Key, World, digest

ME, SCOPE = "me", "shop-b"
LESSON = {
    "schema": "novoxpert.lesson/2", "lineage": "L1", "revision": 1,
    "applies": {"profile": PROFILE, "effect": "keep_unseen"},
    "guard": [["fact", "namespace", "$f", "local_to:$g"], ["in", "$f", "key_fields"], ["not_in", "$g", "key_fields"]],
    "claim": {"include": ["$g"]},
    "check": {"probe": [{"$g": "g1", "$f": "v"}, {"$g": "g2", "$f": "v"}], "expected_kept": [0, 1]},
    "requires": {"primitives": ["dedup_first/1"], "profiles": [PROFILE]},
    "class": "authored_rule", "state": "proposed"}
OLD = dict(LESSON, lineage="L2")


def event(*keys):
    return Event("admitted", "syntax_established", "r", "fixture", attrs={
        "key_fields": list(keys), "uses_position": False, "effect": "keep_unseen", "state_scope": "call", "order": "input"})


def fact(field, predicate, value):
    return {"schema": "novoxpert.fact/1", "subject": "field:" + field, "predicate": predicate, "value": value, "scope": SCOPE}


def step(h, g, value="yes"):
    return fact(h, "belongs_to_one:" + g, value)


def exception(lesson=LESSON):
    return {"schema": EXCEPTION, "lesson": digest(lesson), "unless": UNLESS}


# Key (warehouse, order_no). The order number is unique inside one shop only.
FACTS = {"nw": fact("warehouse", "namespace", "global"), "no": fact("order_no", "namespace", "local_to:shop"),
         "ps": fact("shop", "partitioned_upstream", "no")}
EVENT = event("warehouse", "order_no")


def chain(length):
    names = ["warehouse", *(f"n{i}" for i in range(1, length)), "shop"]
    return {f"c{i:02}": step(a, b) for i, (a, b) in enumerate(zip(names, names[1:]))}


def go(more=(), state="supported", of=EVENT, facts=FACTS, **options):
    return apply(LESSON, of, dict(facts, **dict(more)), SCOPE, exceptions=[("e", exception(), state)], **options)


def says(finding):
    return finding["verdict"], finding["reason"], finding["needs"]


def named(finding):
    return set(finding["consumed"]) - {finding["event"], finding["lesson"]}


DEFECT = ("predicted_defect", "guard_holds", None)
EXCEPTED = ("inapplicable", "exception", None)
ASKS = ("abstain", "exception_unknown", "fact:belongs_to_one:warehouse:shop")
HELD = ("abstain", "exception_held", "exception:e")


class Value(unittest.TestCase):
    def test_what_does_not_count_changes_nothing(self):
        today = apply(LESSON, EVENT, FACTS, SCOPE)
        self.assertEqual(says(today), DEFECT)
        for payload, state in ((exception(OLD), "supported"), (exception(OLD), "held"), (dict(exception(), more=1), "supported"),
                               (dict(exception(), unless="x"), "held"), (None, "supported"), (dict(exception(), lesson=5), "earlier")):
            got = apply(LESSON, EVENT, dict(FACTS, a=step("warehouse", "shop")), SCOPE, exceptions=[("e", payload, state)])
            self.assertEqual(got, today)
        with self.assertRaises(ValueError):
            go(state="proposed")
        # A belongs_to_one fact is not listed where it was not listed before.
        self.assertEqual(apply(LESSON, event("warehouse"), dict(FACTS, a=step("warehouse", "shop")), SCOPE),
                         apply(LESSON, event("warehouse"), FACTS, SCOPE))

    def test_a_missing_fact_is_a_question(self):
        self.assertEqual(says(go()), ASKS)
        self.assertEqual(go()["bindings"], {"$f": "order_no", "$g": "shop"})

    def test_yes_excepts_and_no_does_not(self):
        got = go({"a": step("warehouse", "shop")})
        self.assertEqual((says(got), got["bindings"], got["check"]), (EXCEPTED, {}, None))
        self.assertEqual(named(got), {"nw", "no", "ps", "e", "a"})
        got = go({"a": step("warehouse", "shop", "no")})
        self.assertEqual((says(got), named(got)), (DEFECT, {"no", "ps", "e", "a"}))
        self.assertEqual(got["check"]["intended"], [0, 1])

    def test_a_doubtful_step_is_never_a_yes(self):
        a = step("warehouse", "shop")
        for more, doubt in (({"a": a, "b": dict(a, value="no")}, ()), ({"a": a, "b": dict(a, value="YES")}, ()), ({"a": dict(a, schema="x")}, ()),
                            ({"a": a}, {(a["subject"], a["predicate"])})):
            got = go(more, in_doubt=doubt)
            self.assertEqual((says(got), named(got)), (ASKS, {"no", "ps", "e", *more}))

    def test_an_open_or_contrary_direct_step_outweighs_a_path(self):
        a = step("warehouse", "shop")
        self.assertEqual(says(go(chain(2))), EXCEPTED)
        self.assertEqual(says(go(chain(2), in_doubt={(a["subject"], a["predicate"])})), ASKS)
        for value in ("no", "maybe"):
            got = go(dict(chain(2), a=dict(a, value=value)))
            self.assertEqual((says(got), named(got)), (ASKS, {"no", "ps", "e", "a", "c00", "c01"}))

    def test_direction_counts(self):
        self.assertEqual(says(go({"a": step("shop", "warehouse")})), ASKS)

    def test_the_group_of_this_field_counts(self):
        self.assertEqual(says(go({"a": step("warehouse", "region")})), ASKS)
        self.assertEqual(says(go({"a": step("warehouse", "region"), "b": step("warehouse", "shop", "no")})), DEFECT)

    def test_every_other_key_field_is_asked(self):
        three, facts = event("a", "b", "order_no"), dict(FACTS, na=fact("a", "namespace", "global"), nb=fact("b", "namespace", "global"))
        self.assertEqual(says(go({"y": step("b", "shop"), "x": step("a", "shop", "no")}, of=three, facts=facts)), EXCEPTED)
        self.assertEqual(says(go({"x": step("a", "shop", "no")}, of=three, facts=facts))[2], "fact:belongs_to_one:b:shop")
        self.assertEqual(says(go({"x": step("a", "shop", "no"), "y": step("b", "shop", "no")}, of=three, facts=facts)), DEFECT)
        # Both are true: the path of the first one in key order is shown, also if it is longer.
        got = go({"x1": step("a", "m"), "x2": step("m", "shop"), "y": step("b", "shop")}, of=three, facts=facts)
        self.assertEqual(named(got), {"na", "nb", "no", "ps", "e", "x1", "x2"})
        self.assertEqual(says(go(of=event("order_no"))), DEFECT)

    def test_the_shortest_path_and_then_the_first_by_name_is_shown(self):
        more = {"p1": step("warehouse", "z"), "p2": step("z", "shop"), "q1": step("warehouse", "b"), "q2": step("b", "shop"),
                "r1": step("warehouse", "a"), "r2": step("a", "a2"), "r3": step("a2", "shop")}
        self.assertEqual(named(go(more)), {"nw", "no", "ps", "e", "q1", "q2"})

    def test_a_held_or_earlier_exception_asks_and_never_excepts(self):
        for state, payload in (("held", exception()), ("earlier", exception(OLD))):
            for more, want in (({"a": step("warehouse", "shop")}, HELD), ({}, HELD), ({"a": step("warehouse", "shop", "no")}, DEFECT)):
                got = apply(LESSON, EVENT, dict(FACTS, **more), SCOPE, exceptions=[("e", payload, state)])
                self.assertEqual((says(got), named(got)), (want, {"no", "ps", "e", *more}))

    def test_a_supported_record_counts_before_held_ones(self):
        records = [("b", exception(), "held"), ("a", exception(OLD), "earlier"), ("d", exception(), "supported"), ("c", exception(), "supported")]
        more = dict(FACTS, a1=step("warehouse", "shop"))
        got = apply(LESSON, EVENT, more, SCOPE, exceptions=records)
        self.assertEqual((says(got), named(got)), (EXCEPTED, {"nw", "no", "ps", "c", "d", "a1"}))
        got = apply(LESSON, EVENT, more, SCOPE, exceptions=records[:2])
        self.assertEqual((says(got)[2], named(got)), ("exception:a", {"no", "ps", "a", "b", "a1"}))

    def test_order_over_the_key_fields(self):
        two = event("a", "b")
        facts = {"na": fact("a", "namespace", "local_to:g"), "pg": fact("g", "partitioned_upstream", "no"),
                 "nb": fact("b", "namespace", "local_to:h"), "ph": fact("h", "partitioned_upstream", "no"),
                 "bg": step("b", "g"), "ah": step("a", "h", "no")}
        got = go(of=two, facts=facts)
        self.assertEqual((says(got), got["bindings"]), (DEFECT, {"$f": "b", "$g": "h"}))
        self.assertEqual(named(got), {"e", *facts})
        self.assertEqual(says(go({"ah": step("a", "h")}, of=two, facts=facts)), EXCEPTED)
        self.assertEqual(says(go({"ph": fact("h", "partitioned_upstream", "yes")}, of=two, facts=facts))[1], "infeasible_probe")
        less = {k: v for k, v in facts.items() if k != "nb"}
        got = go(of=two, facts=less)
        self.assertEqual((says(got), named(got)), (("abstain", "unknown_fact", "fact:namespace:b"), {"na", "pg", "bg", "e"}))
        got = go(of=two, facts={k: v for k, v in less.items() if k != "bg"})
        self.assertEqual(says(got), ("abstain", "exception_unknown", "fact:belongs_to_one:b:g"))
        self.assertEqual(got["bindings"], {"$f": "a", "$g": "g"})

    def test_doubt_about_a_namespace_or_partition_counts_as_malformed(self):
        for subject, predicate, reason in (("order_no", "namespace", "unknown_fact"), ("shop", "partitioned_upstream", "unknown_partition")):
            got = go(in_doubt={("field:" + subject, predicate)})
            self.assertEqual(says(got), ("abstain", reason, f"conflict:{predicate}:{subject}"))


class Chain(unittest.TestCase):
    def test_every_link_is_named_and_every_cut_is_a_question(self):
        for length in (2, 4, 8, 16, 32):
            links = chain(length)
            others = {f"d{i:02}": step(f"d{i}", f"d{i + 1}") for i in range(length)}
            got = go(dict(links, **others))
            self.assertEqual((says(got), named(got)), (EXCEPTED, {"nw", "no", "ps", "e", *links}))
            for cut in links:
                got = go({k: v for k, v in dict(links, **others).items() if k != cut})
                self.assertEqual(says(got), ASKS)
                self.assertFalse(named(got) & {*others, cut})


class Journal(unittest.TestCase):
    def setUp(self):
        self.world = World(":memory:")
        self.addCleanup(self.world.close)
        self.world.admit(Key(ME, "lessons", "novoxpert.lesson/2", "L1", 1), "lesson", SCOPE, LESSON, {"provider": "x"}, "supported")
        for key, payload in FACTS.items():
            self.put(key, payload)

    def put(self, name, payload, state="supported", root=None, world=None, revision=1):
        return (world or self.world).admit_evidence(
            Key(ME, "f-" + name, payload["schema"], name, revision), "observation", SCOPE, payload, {"provider": "x"}, state,
            root=root or "root-" + name)

    def add_exception(self, state="supported", lesson=LESSON, name="E", clauses=(["s1"], ["s2"]), world=None, revision=1):
        world = world or self.world
        for source in sorted({s for c in clauses for s in c}):
            world.admit_evidence(Key(ME, source, "o/1", source, 1), "observation", SCOPE, {"seen": source}, {"provider": source},
                                 "supported", root=source)
        world.admit_evidence(Key(ME, "exceptions", EXCEPTION, name, revision), "lesson", SCOPE, exception(lesson), {"provider": "x"}, state,
                             clauses=clauses)

    def ask(self, of=EVENT, world=None):
        return decide(world or self.world, ME, SCOPE, "lessons", "L1", of)

    def take(self, name):
        self.world.withdraw(ME, "f-" + name, f"f-{name}/{name}", 1)

    def test_one_of_two_sources_may_go(self):
        self.put("a", step("warehouse", "shop"))
        today = self.ask()
        self.assertEqual(says(today), DEFECT)
        self.add_exception()
        before = self.ask()
        self.assertEqual(says(before), EXCEPTED)
        self.world.revoke_root(ME, SCOPE, "s1")
        self.assertEqual(self.ask(), before)
        self.world.revoke_root(ME, SCOPE, "s2")
        self.assertEqual(self.ask(), today)
        self.assertEqual(today["lesson"], digest(LESSON))

    def test_a_withdrawn_exception_is_absent_and_a_withdrawn_lesson_finds_nothing(self):
        self.add_exception()
        self.assertEqual(says(self.ask())[1], "exception_unknown")
        self.world.withdraw(ME, "exceptions", "exceptions/E", 1)
        self.assertEqual(says(self.ask()), DEFECT)
        self.world.withdraw(ME, "lessons", "lessons/L1", 1)
        self.assertIsNone(self.ask())

    def test_a_proposal_changes_nothing(self):
        today = self.ask()
        self.add_exception("proposed")
        self.put("a", step("warehouse", "shop"), "proposed")
        self.assertEqual(self.ask(), today)

    def test_on_hold_and_disputed(self):
        self.put("a", step("warehouse", "shop"))
        self.add_exception(clauses=(["s1"],))
        self.world.admit_evidence(Key(ME, "copy", "o/1", "copy", 1), "observation", SCOPE, {"seen": "s1"}, {"provider": "c"}, "supported",
                                  root="copy")
        self.world.revoke_root(ME, SCOPE, "copy")
        self.assertEqual(says(self.ask())[:2], HELD[:2])
        self.world.release_root(ME, SCOPE, "s1", "seen twice")
        self.assertEqual(says(self.ask()), EXCEPTED)
        self.world.admit(Key(ME, "exceptions", EXCEPTION, "E", 1), "lesson", SCOPE, exception(OLD), {"provider": "x"}, "supported")
        self.assertEqual(says(self.ask())[:2], HELD[:2])

    def test_a_disputed_fact_is_a_question(self):
        self.add_exception()
        self.put("a", step("warehouse", "shop"))
        self.put("a", step("warehouse", "shop", "no"), root="root-b")
        got = self.ask()
        self.assertEqual(says(got), ASKS)
        self.assertEqual(sorted(json.loads(k)[3] for k in named(got)), ["E", "a", "no", "ps"])

    def test_a_fact_on_hold_is_a_question(self):
        """An equal text of another origin was withdrawn, so nothing may rest on this one until the owner releases it."""
        self.add_exception()
        self.put("a", step("warehouse", "shop"))
        self.put("copy", step("warehouse", "shop"))
        self.world.revoke_root(ME, SCOPE, "root-copy")
        got = self.ask()
        self.assertEqual(says(got), ASKS)
        self.assertTrue(any(k[:1] == "[" and json.loads(k)[3] == "a" for k in named(got)))
        self.world.release_root(ME, SCOPE, "root-a", "seen twice")
        self.assertEqual(says(self.ask()), EXCEPTED)

    def test_an_exception_to_the_earlier_revision_is_held(self):
        self.put("a", step("warehouse", "shop"))
        self.add_exception()
        self.world.admit(Key(ME, "lessons", "novoxpert.lesson/2", "L1", 2), "lesson", SCOPE, dict(LESSON, revision=2), {"provider": "x"},
                         "supported")
        self.assertEqual(says(self.ask())[:2], HELD[:2])
        self.add_exception(lesson=dict(LESSON, revision=2), name="E2")
        self.assertEqual(says(self.ask()), EXCEPTED)

    def test_exceptions_to_other_lessons_change_nothing(self):
        today = self.ask()
        self.add_exception(lesson=OLD)
        self.assertEqual(self.ask(), today)

    def test_only_the_findings_that_named_a_fact_change(self):
        """Two events share the second half of the path."""
        self.add_exception()
        events = [event("w1", "order_no"), event("w2", "order_no")]
        for name, payload in {"n1": fact("w1", "namespace", "global"), "n2": fact("w2", "namespace", "global"), "a1": step("w1", "mid"),
                              "a2": step("w2", "mid"), "m1": step("mid", "end"), "m2": step("end", "shop")}.items():
            self.put(name, payload)
        before = [self.ask(e) for e in events]
        self.assertEqual([says(b) for b in before], [EXCEPTED] * 2)
        self.take("a1")
        after = [self.ask(e) for e in events]
        self.assertEqual((says(after[0])[1], after[1]), ("exception_unknown", before[1]))
        self.take("m2")
        self.assertEqual([says(self.ask(e))[1] for e in events], ["exception_unknown"] * 2)
        for name, both in (("a1", False), ("m2", True)):
            self.assertEqual([any(json.loads(k)[3] == name for k in named(b) if k[:1] == "[") for b in before], [True, both])

    def test_two_contents_of_one_record_give_the_same_trace_in_either_order(self):
        yes, no = (lambda w, v=v: self.put("a", step("warehouse", "shop", v), world=w, root="said-" + v) for v in ("yes", "no"))
        own, other = (lambda w, l=l: self.add_exception(lesson=l, world=w) for l in (LESSON, OLD))
        for one, two, reason in ((yes, no, "exception_unknown"), (own, other, "exception_held")):
            ends = []
            for order in ((one, two), (two, one)):
                with World(":memory:") as world:
                    self.world.close()
                    self.world = world
                    world.admit(Key(ME, "lessons", "novoxpert.lesson/2", "L1", 1), "lesson", SCOPE, LESSON, {"provider": "x"}, "supported")
                    for key, payload in FACTS.items():
                        self.put(key, payload)
                    if reason == "exception_unknown":
                        self.add_exception()
                    for arrive in order:
                        arrive(world)
                    ends.append(self.ask())
            self.assertEqual(ends[0], ends[1])
            self.assertEqual(ends[0]["reason"], reason)

    def test_the_order_of_arrival_does_not_show(self):
        """Every seventh of the 720 orders of six records."""
        steps = [lambda w: self.put("nw", FACTS["nw"], world=w), lambda w: self.put("no", FACTS["no"], world=w),
                 lambda w: self.put("ps", FACTS["ps"], world=w),
                 lambda w: w.admit(Key(ME, "lessons", "novoxpert.lesson/2", "L1", 1), "lesson", SCOPE, LESSON, {"provider": "x"}, "supported"),
                 lambda w: self.add_exception(world=w), lambda w: self.put("a", step("warehouse", "shop"), world=w)]
        ends = set()
        for order in list(permutations(steps))[::7]:
            with World(":memory:") as world:
                for arrive in order:
                    arrive(world)
                ends.add(json.dumps(self.ask(world=world), sort_keys=True))
        self.assertEqual(len(ends), 1)
        self.assertEqual(says(json.loads(ends.pop())), EXCEPTED)


if __name__ == "__main__":
    unittest.main()
