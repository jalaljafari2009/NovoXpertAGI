# SPDX-License-Identifier: MIT
"""One exception to a lesson: value, trace, and withdrawal in the world journal. All cases are invented."""
from collections import Counter
from itertools import permutations
import json
from random import Random
import sys
import unittest

from core.orchestration import lesson as program
from core.orchestration.lesson import EXCEPTION, UNLESS, _excepted, _statements, apply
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
    """h is one field, or several that fix g together."""
    said = fact(str(h), "belongs_to_one:" + g, value)
    return said if isinstance(h, str) else dict(said, subject="fields:" + spelled(h))


def spelled(fields):
    return json.dumps(sorted(fields), ensure_ascii=False, separators=(",", ":"))


def exception(lesson=LESSON):
    return {"schema": EXCEPTION, "lesson": digest(lesson), "unless": UNLESS}


# Key (warehouse, order_no). The order number is unique inside one shop only.
FACTS = {"nw": fact("warehouse", "namespace", "global"), "no": fact("order_no", "namespace", "local_to:shop"),
         "ps": fact("shop", "partitioned_upstream", "no")}
EVENT = event("warehouse", "order_no")


def counted(run):
    """(result, lines of the program that ran). The machine and its load do not change this number."""
    lines, before = [0], sys.gettrace()

    def trace(frame, what, _):
        lines[0] += what == "line"
        return trace if frame.f_code.co_filename == program.__file__ else None
    sys.settrace(trace)
    try:
        return run(), lines[0]
    finally:
        sys.settrace(before)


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
CLASH = ("abstain", "exception_unknown", "conflict:belongs_to_one:warehouse:shop")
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

    def test_a_contrary_direct_step_outweighs_a_path(self):
        a = step("warehouse", "shop")
        self.assertEqual(says(go(chain(2))), EXCEPTED)
        got = go(dict(chain(2), a=dict(a, value="no")))
        self.assertEqual((says(got), named(got)), (CLASH, {"no", "ps", "e", "a", "c00", "c01"}))
        # What is malformed, or a doubt about something that nobody denies, contradicts nothing.
        self.assertEqual(says(go(chain(2), in_doubt={(a["subject"], a["predicate"])})), EXCEPTED)
        self.assertEqual(says(go(dict(chain(2), a=dict(a, value="maybe")))), EXCEPTED)

    def test_direction_counts(self):
        self.assertEqual(says(go({"a": step("shop", "warehouse")})), ASKS)

    def test_the_group_of_this_field_counts(self):
        self.assertEqual(says(go({"a": step("warehouse", "region")})), ASKS)
        self.assertEqual(says(go({"a": step("warehouse", "region"), "b": step("warehouse", "shop", "no")})), DEFECT)

    def test_every_other_key_field_is_asked(self):
        three, facts = event("a", "b", "order_no"), dict(FACTS, na=fact("a", "namespace", "global"), nb=fact("b", "namespace", "global"))
        self.assertEqual(says(go({"y": step("b", "shop"), "x": step("a", "shop", "no")}, of=three, facts=facts)), EXCEPTED)
        # Two single no's are no joint no. One question is left: do all key fields together fix the group?
        for more in ({"x": step("a", "shop", "no")}, {"x": step("a", "shop", "no"), "y": step("b", "shop", "no")}):
            self.assertEqual(says(go(more, of=three, facts=facts)), ASKS[:2] + ('fact:belongs_to_one:["a","b","order_no"]:shop',))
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


# f is unique inside g only, g is not partitioned, x, y and z are global. "xy>m:no": x and y together do not fix m.
# Without ">" the target is g. Facts in another form have a name of their own in ODD.
ODD = {
    "swapped": dict(step(["x", "y"], "g"), subject='fields:["y","x"]'), "twice": dict(step(["x", "y"], "g"), subject='fields:["x","x","y"]'),
    "comma": dict(step(["x", "y"], "g"), subject="fields:x,y"), "deep": dict(step(["x", "y"], "g"), subject="fields:" + "[" * 200000),
    "group_inside": step(["g", "x", "y"], "g", "no"), "group_beside": step(["g", "z"], "g", "no"), "bad": fact("f", "namespace", "banana"), "p2": fact("g", "partitioned_upstream", "maybe"),
    "x2": fact("x", "namespace", "local_to:h")}
ROWS = """
1  | f    |                          | supported | DEF  | e nf pg                          | none_applies
2  | f    |                          | none      | DEF  | nf pg                            | none_applies
3  | fx   | x:no                     | supported | DEF  | e nf pg x:no                     | whole_key_open
4  | fx   | x:yes                    | none      | DEF  | nf pg                            | none_known
5  | fx   |                          | supported | ASK  | e nf pg                          |
6  | fx   | x:no fx:yes              | supported | EXC  | e fx:yes nf nx pg                |
7  | fxy  | x:no y:no                | supported | ASK  | e nf pg x:no y:no                |
8  | fxy  | y:yes                    | supported | EXC  | e nf nx ny pg y:yes              |
9  | fxy  | x:no y:no xy:yes         | supported | EXC  | e nf nx ny pg xy:yes             |
10 | fxy  | fxy:no                   | supported | DEF  | e fxy:no nf pg                   | none_applies
11 | fxy  | xy:no                    | supported | DEF  | e nf pg xy:no                    | whole_key_open
12 | fxy  | x:yes fxy:no             | supported | CON fxy>g | e fxy:no nf pg x:yes        |
13 | fxy  | xy:yes xy:no             | supported | ASK  | e nf pg xy:no xy:yes             |
14 | fxy  | xy:yes                   | in_doubt  | ASK  | e nf pg xy:yes                   |
15 | fxy  | xy:yes swapped           | supported | ASK  | swapped e nf pg xy:yes           |
16 | fxy  | xy:maybe                 | supported | ASK  | e nf pg xy:maybe                 |
17 | fxy  | comma                    | supported | ASK  | e nf pg                          |
18 | fxy  | xy:yes                   | held      | HELD | e nf pg xy:yes                   |
19 | fxy  | fxy:no                   | older     | DEF  | e fxy:no nf pg                   | none_applies
20 | fxy  | x:no y:no xy:yes         | none      | DEF  | nf pg                            | none_known
21 | fxyz | x:no y:no z:no xy:yes    | supported | EXC  | e nf nx ny nz pg xy:yes          |
22 | fxyz | x:no y:no z:no xy:no     | supported | ASK  | e nf pg x:no xy:no y:no z:no     |
23 | fxyz | fwxyz:no                 | supported | DEF  | e fwxyz:no nf pg                 | none_applies
24 | fx   | bad                      | supported | abstain unknown_fact conflict:namespace:f | bad nf nx |
25 | f    | p2                       | none      | abstain unknown_partition conflict:partitioned_upstream:g | nf p2 pg |
26 | xf   | x2 x:no                  | supported | DEF  | e nf nx pg x2 x:no               | whole_key_open
27 | fxy  | x:no                     | supported | ASK  | e nf pg x:no                     |
28 | fxy  | fxy:yes                  | older     | HELD | e fxy:yes nf pg                  |
29 | fx   | fx:no                    | supported | DEF  | e fx:no nf pg                    | none_applies
30 | fx   | f>k:yes kx:yes x:no      | supported | DEF  | e kx:yes nf pg x:no              | whole_key_open
31 | fxy  | x:no x>m:yes m:yes y:yes | supported | EXC  | e nf nx ny pg y:yes              |
32 | fxy  | x:no x>m:yes m:yes       | supported | CON x>g | e m:yes nf pg x:no x>m:yes    |
33 | fxy  | twice                    | supported | ASK  | e nf pg                          |
34 | fxy  | deep                     | supported | ASK  | e nf pg                          |
35 | fx   | x:yes                    | old_text  | DEF  | nf pg                            | none_known
36 | fxy  | group_inside xy:yes      | supported | EXC  | e nf nx ny pg xy:yes             |
37 | fxy  | fxy:no xy:yes            | held      | HELD | e fxy:no nf pg xy:yes            |
38 | fxy  | x>m:yes m:yes xy>m:no    | supported | CON xy>m | e m:yes nf pg x>m:yes xy>m:no |
39 | fxy  | x>m:yes m:yes mz:no      | supported | CON mz>g | e m:yes mz:no nf pg x>m:yes  |
40 | fxy  | x>m:yes m:yes xz:no      | supported | CON xz>g | e m:yes nf pg x>m:yes xz:no  |
41 | fxy  | x>m:yes m:yes yz>m:no    | supported | EXC  | e m:yes nf nx ny pg x>m:yes      |
42 | fxy  | x>k:yes k>m:yes m:yes x>m:no | supported | CON x>m | e k>m:yes m:yes nf pg x>k:yes x>m:no |
43 | fxy  | x>m:yes m:yes xy>m:no y:yes | supported | EXC | e nf nx ny pg y:yes |
44 | fx   | x>m:yes m:yes fx>m:no    | supported | CON fx>m | e fx>m:no m:yes nf pg x>m:yes |
45 | fxy  | xy>m:yes m:yes xyz>m:no  | supported | CON xyz>m | e m:yes nf pg xy>m:yes xyz>m:no |
46 | fxy  | x>m:yes m:yes xy>m:maybe | supported | EXC  | e m:yes nf nx ny pg x>m:yes      |
47 | fxy  | x>m:yes m:yes xy>m:no mz:no | supported | CON mz>g | e m:yes mz:no nf pg x>m:yes xy>m:no |
48 | fxy  | group_beside x:yes       | supported | EXC  | e nf nx ny pg x:yes              |
49 | fxy  | x:yes y>x:yes y:no       | supported | CON y>g | e nf pg x:yes y>x:yes y:no    |
50 | fxy  | x:yes g>k:yes x>k:no     | supported | CON x>k | e g>k:yes nf pg x:yes x>k:no  |
51 | fxyz | xy:yes z>x:yes yz:no     | supported | CON yz>g | e nf pg xy:yes yz:no z>x:yes |
52 | fxy  | x:yes y>x:yes y:no y>m:yes m:yes | supported | CON y>g | e m:yes nf pg x:yes y:no y>m:yes y>x:yes |
53 | fxyz | x:yes y>x:yes y:no z:yes | supported | EXC  | e nf nx ny nz pg z:yes           |
54 | fxy  | x:yes y>x:yes y:maybe    | supported | EXC  | e nf nx ny pg x:yes              |
55 | fx   | x:yes w>k:yes k>m:yes w>m:no | supported | EXC | e nf nx pg x:yes              |
56 | fxy  | x>a:yes a:yes x>b:yes b:yes xw>a:no | supported | EXC | b:yes e nf nx ny pg x>b:yes |
57 | fxy  | x:yes w>x:yes w>x:no w:no | supported | EXC | e nf nx ny pg w>x:no w>x:yes x:yes |
58 | fxy  | x:yes w>k:yes w>k:no w:no | supported | EXC | e nf nx ny pg x:yes              |
"""
RECORDS = {
    "none": [], "supported": [("e", exception(), "supported")], "in_doubt": [("e", exception(), "supported")],
    "held": [("e", exception(), "held")], "older": [("e", exception(OLD), "earlier")],
    "old_text": [("e", dict(exception(), unless="another_key_field_belongs_to_one_group"), "supported")]}


def written(name):
    """The fact that a short name stands for."""
    if name in ODD:
        return ODD[name]
    left, value = name.split(":")
    fields, _, group = left.partition(">")
    return step(fields if len(fields) == 1 else list(fields), group or "g", value)


def setting(key, more=""):
    """Facts for the key fields, one letter each, and the ones in ``more``."""
    return {"nf": fact("f", "namespace", "local_to:g"), "pg": fact("g", "partitioned_upstream", "no"),
            **{"n" + k: fact(k, "namespace", "global") for k in key if k != "f"}, **{name: written(name) for name in more.split()}}


def answer(result, key):
    """(verdict, reason, needs) of a short result."""
    if result.startswith("CON "):       # Two statements contradict each other: this one is named.
        fields, group = result[4:].split(">")
        return ASKS[:2] + (f"conflict:belongs_to_one:{fields if len(fields) == 1 else spelled(fields)}:{group}",)
    asked = spelled(key) if len(key) > 2 else key.replace("f", "")
    return {"DEF": DEFECT, "EXC": EXCEPTED, "HELD": HELD, "ASK": ASKS[:2] + (f"fact:belongs_to_one:{asked}:g",)}.get(
        result) or tuple(result.split())


def look(key, facts, record="supported", doubt=()):
    return apply(LESSON, event(*key), facts, SCOPE, exceptions=RECORDS[record], in_doubt=doubt)


class Joint(unittest.TestCase):
    """Facts about several key fields together, and what a finding says about the exception."""

    def test_every_example(self):
        for row in ROWS.strip().splitlines():
            number, key, more, record, result, names, known = (cell.strip() for cell in row.split("|"))
            with self.subTest(number):
                doubt = {("fields:" + spelled("xy"), "belongs_to_one:g")} if record == "in_doubt" else ()
                got = look(key, setting(key, more), record, doubt)
                self.assertEqual((says(got), named(got)), (answer(result, key), set(names.split())))
                self.assertEqual(got.get("exception", ""), known)
                binds = result[:3] in ("DEF", "ASK", "HEL", "CON")
                self.assertEqual(got["bindings"], {"$f": "f", "$g": "g"} if binds else {})
                self.assertEqual(got["check"] is not None, result == "DEF")

    def test_a_no_about_any_step_of_a_long_chain_stops_it(self):
        for length in (2, 4, 8, 16, 32):
            names = ["x", *(f"n{i}" for i in range(1, length)), "g"]
            links = {f"c{i:02}": step(a, b) for i, (a, b) in enumerate(zip(names, names[1:]))}
            for i, target in enumerate(names[1:]):
                for fields in ([names[i], "z"], ["x", "y"]):     # against the step, and against all steps up to here
                    facts = dict(setting("fxy"), **links, against=step(fields, target, "no"))
                    self.assertEqual(says(look("fxy", facts))[2], f"conflict:belongs_to_one:{spelled(fields)}:{target}", (length, i))
            facts = dict(setting("fxy"), **links, beside=step(["y", "z"], "n1", "no"))
            self.assertEqual(says(look("fxy", facts)), EXCEPTED)

    def test_long_chains_into_and_out_of_a_joint_fact(self):
        for length in (2, 4, 8, 16, 32):
            def run(first, last, mark):
                names = [first, *(f"{mark}{i}" for i in range(1, length)), last]
                return {f"{mark}{i:02}>": step(a, b) for i, (a, b) in enumerate(zip(names, names[1:]))}
            for links in ({**run("x", "m", "a"), **run("y", "k", "b"), "joint": step(["m", "k"], "g")},
                          {"joint": step(["x", "y"], "c"), **run("c", "g", "c")}):
                others = {f"d{i:02}": step(f"d{i}", f"d{i + 1}") for i in range(len(links))}
                facts = {**setting("fxy"), **links, **others}
                got = look("fxy", facts)
                self.assertEqual((says(got), named(got)), (EXCEPTED, {"e", "nf", "nx", "ny", "pg", *links}))
                for cut in links:
                    got = look("fxy", {k: f for k, f in facts.items() if k != cut})
                    self.assertEqual(says(got), answer("ASK", "fxy"), (length, cut))
                    self.assertFalse(named(got) & {cut, *others})

    def test_the_boundary_set(self):
        """One change at a time: a cut, a deciding fact, a harmless one, a contradiction, no answer, and the smallest flips."""
        for more, result, known in (
                ("x:no y:no xy:yes", "EXC", None), ("x:no y:no", "ASK", None),                   # whole, cut
                ("x:no y:no xy:no", "DEF", "whole_key_open"),                                    # the deciding fact
                ("x:no y:maybe xy:yes", "EXC", None), ("x:no y:no xy:yes w:no", "EXC", None),    # harmless ones
                ("x:no y:no xy:yes xy:no", "ASK", None), ("", "ASK", None),                      # contradiction, nothing known
                ("fxy:no", "DEF", "none_applies"), ("fxy:yes", "EXC", None),                     # one word flips the verdict
                ("fxy:no y:yes", "CON fxy>g", None)):
            got = look("fxy", setting("fxy", more))
            self.assertEqual((says(got), got.get("exception")), (answer(result, "fxy"), known), more)

    def test_without_an_exception_joint_facts_change_nothing(self):
        for key in ("f", "fx", "fxy"):
            plain = look(key, setting(key), "none")
            for more in ("xy:yes", "fxy:yes", "fxy:no x:yes", "swapped", "deep"):
                self.assertEqual(look(key, setting(key, more), "none"), plain)
                self.assertEqual(look(key, setting(key, more), "old_text"), plain)

    def test_text_that_names_no_fields_says_nothing(self):
        for text in ("", "[]", '["x"]', '["x",""]', '["x",1]', '["x","x"]', '{"x":1}', '["x","y"', "[" * 200000, "1" * 5000):
            facts = dict(setting("fxy"), odd=dict(step(["x", "y"], "g"), subject="fields:" + text))
            self.assertEqual(look("fxy", facts), look("fxy", setting("fxy")), text[:20])
        # Another spelling of the same fields is a malformed fact about them.
        for text in ('["y","x"]', '["x", "y"]', '["\\u0078","y"]'):
            got = look("fxy", dict(setting("fxy", "xy:yes"), odd=dict(step(["x", "y"], "g"), subject="fields:" + text)))
            self.assertEqual((says(got), named(got)), (answer("ASK", "fxy"), {"e", "nf", "pg", "xy:yes", "odd"}), text)
        # Names in another script are written as they are.
        far, facts = "\u0634", {k: f for k, f in setting("fx").items() if k != "nx"}
        facts.update(n=fact(far, "namespace", "global"), j=step(["f", far], "g"))
        self.assertIn(far, facts["j"]["subject"])
        self.assertEqual(says(look(["f", far], facts)), EXCEPTED)

    def test_the_lowest_statement_in_key_order_is_shown(self):
        got = look("fxy", setting("fxy", "x>b:yes y>a:yes ax:yes by:yes"))
        # From x and y come first b, then a. The statement with x is lower than the one with b and y.
        self.assertEqual(named(got), {"e", "nf", "nx", "ny", "pg", "y>a:yes", "ax:yes"})

    def test_taking_away_facts_that_are_not_named_changes_nothing(self):
        draw, reasons, removed = Random(20261231), Counter(), 0

        def core(finding):
            return {k: v for k, v in finding.items() if k != "consumed"}
        for _ in range(900):
            key, likely = draw.sample("fxyz", draw.randint(1, 4)), draw.choice([.05, .1, .5])
            facts = {f"n{k}{i}": fact(k, "namespace", "local_to:g" if k == "f" else draw.choice(["global"] * 6 + ["local_to:g", "local_to:h", "banana"]))
                     for k in key for i in range(draw.choice([1] * 7 + [2]))}
            facts.update({f"p{g}{i}": fact(g, "partitioned_upstream", draw.choice(["no"] * 9 + ["yes", "maybe"]))
                          for g in "gh" for i in range(draw.choice([1, 1, 1, 2]))})
            for i in range(draw.choice([0, 3, 6, 10])):
                fields, value = draw.sample("fxyzmk", draw.choice([1, 1, 2, 3])), "no" if draw.random() < likely else "yes"
                facts[f"s{i}"] = step(fields if len(fields) > 1 else fields[0], draw.choice("gghmk"), draw.choice([value] * 9 + ["maybe"]))
            others = [k for k in key if k != "f"]
            if others and draw.random() < .2:
                facts["o"] = step(others if len(others) > 1 else others[0], "g", "no")
            record = draw.choice(["supported", "supported", "held", "none"])
            doubt = {(f["subject"], f["predicate"]) for f in facts.values() if draw.random() < .02}
            whole = look(key, facts, record, doubt)
            reasons[whole.get("exception", whole["reason"])] += 1
            unnamed = [k for k in facts if k not in whole["consumed"]]
            for gone in [{k} for k in unnamed] + [set(unnamed), {k for k in unnamed if draw.random() < .5}]:
                removed += 1
                less = look(key, {k: f for k, f in facts.items() if k not in gone}, record, doubt)
                self.assertEqual(core(less), core(whole), (key, facts, gone))
        self.assertGreater(removed, 1000)
        for reason in ("exception", "exception_unknown", "exception_held", "unknown_fact", "unknown_partition", "none_known",
                       "none_applies", "whole_key_open"):
            self.assertGreater(reasons[reason], 5, reason)


# Two lists of facts by Farhad Valipour, and one with a dispute away from the key. A letter is a field, s is the group, o the accused field.
LISTS = (("abo", "a>s:yes b>a:yes b>s:no a>m:yes m>s:yes ab>m:no z>a:yes z>s:no s>k:yes a>k:no ab>s:yes bz>s:no ao>s:no m>s:maybe", 4759, 0),
         ("aobc", "ab>s:yes ab>m:yes cm>s:yes m>s:yes c>a:yes bc>s:no abz>m:no z>m:yes az>s:no abc>s:no a>m:no ao>m:yes m>b:yes cm>b:no", 5852, 36),
         ("abo", "a>s:yes z>a:yes z>a:no z>s:no b>s:yes b>m:yes m>s:yes b>s:no ab>s:yes w>m:yes w>m:maybe w>s:no", 3295, 0))


class Contested(unittest.TestCase):
    """A no contests every yes on its ways. All cases are invented."""

    def test_every_subset_of_three_lists(self):
        """Against another method: the smallest sets of yes that lead from the fields of a no to its target, by trying all sets."""
        def leads(first, goal, steps):
            reached, before = set(first), 0
            while len(reached) > before:
                before = len(reached)
                reached |= {target for fields, target in steps if reached.issuperset(fields)}
            return goal in reached
        for key, text, excepted, too_many in LISTS:
            names = text.split()
            parts = [(set(n.split(">")[0]), n[n.index(">") + 1], n.split(":")[1]) for n in names]
            yes = [i for i, p in enumerate(parts) if p[2] == "yes"]
            sets = [sum(1 << i for j, i in enumerate(yes) if n >> j & 1) for n in range(1 << len(yes))]
            smallest = {}
            for i, (fields, target, value) in enumerate(parts):
                if value == "no":
                    lead = {s for s in sets if leads(fields, target, [parts[j][:2] for j in yes if s >> j & 1])}
                    smallest[i] = [s for s in lead if not any(s >> j & 1 and s & ~(1 << j) in lead for j in yes)]
            spoiled = {i: sum(1 << j for j, p in enumerate(parts) if p[:2] == parts[i][:2] and p[2] != "yes") for i in yes}
            facts = {n: step(list(f) if len(f) > 1 else min(f), t, v) for n, (f, t, v) in zip(names, parts)}
            setup = {"n" + k: fact(k, "namespace", "local_to:s" if k == "o" else "global") for k in key}
            setup["p"] = fact("s", "partitioned_upstream", "no")
            fixes, answers, counts, others = {}, [], Counter(), [k for k in key if k != "o"]
            for chosen in range(1 << len(names)):
                here = {n: facts[n] for i, n in enumerate(names) if chosen >> i & 1}
                value, rests, whole, against = _excepted(_statements(here, SCOPE, ()), list(key), "o", "s")
                answers.append(((value, whole, against), set(rests)))
                if chosen % 16 == 5:            # The whole finding says the same.
                    got = go(of=event(*key), facts=dict(setup, **here))
                    reason = {"true": "exception", "unknown": "exception_unknown", "false": "guard_holds"}[value]
                    self.assertEqual((got["reason"], named(got) - {*setup, "e"}), (reason, set(rests)))
                stands = sum(1 << i for i in yes if chosen >> i & 1 and not chosen & spoiled[i])
                contested = 0
                for i, ways in smallest.items():
                    if chosen >> i & 1:
                        for way in ways:
                            contested |= way if way & ~stands == 0 else 0
                left = stands & ~contested
                if left not in fixes:
                    steps = [parts[i][:2] for i in yes if left >> i & 1]
                    fixes[left] = leads(others, "s", steps) or leads(key, "s", [s for s in steps if s[0] != {"o"}])
                want = fixes[left]
                counts[want, value == "true"] += 1
                if want and value != "true":    # Limit 5: only with the circle over m and b.
                    self.assertIn("m>b:yes", here)
            self.assertEqual((counts[True, True], counts[True, False], counts[False, True]), (excepted, too_many, 0))
            for chosen, (answer_, rests) in enumerate(answers):
                for i, name in enumerate(names):
                    if chosen >> i & 1 and name not in rests:
                        self.assertEqual(answers[chosen & ~(1 << i)][0], answer_, (chosen, name))

    def test_a_contradiction_at_every_place_of_a_long_chain(self):
        for length in (2, 4, 8, 16, 32):
            names = ["x", *(f"n{i}" for i in range(1, length)), "g"]
            links = {f"c{i:02}": step(a, b) for i, (a, b) in enumerate(zip(names, names[1:]))}
            for first in range(length):
                for last in range(first + 1, length + 1):
                    if length > 8 and first not in (0, length // 2, length - 1) and last != first + 1:
                        continue
                    # z leads into the chain at one place and is said not to lead to a later one.
                    clash = {"into": step("z", names[first]), "against": step("z", names[last], "no")}
                    facts, want = dict(setting("fxy"), **links, **clash), f"belongs_to_one:z:{names[last]}"
                    got = look("fxy", facts)
                    self.assertEqual((says(got), named(got)), (ASKS[:2] + ("conflict:" + want,), {"e", "nf", "pg", *links, *clash}))
                    # A second way of z to the same place takes nothing back.
                    more = dict(facts, w1=step("z", "way"), w2=step("way", names[last]))
                    self.assertEqual(says(look("fxy", more)), says(got))
                    # The no in doubt still contests, and the question says that it is in doubt.
                    doubt = {("field:z", "belongs_to_one:" + names[last])}
                    self.assertEqual(says(look("fxy", facts, doubt=doubt))[2], "conflict_in_doubt:" + want)
                    self.assertEqual(says(look("fxy", dict(facts, second=step("z", names[last], "maybe"))))[2], "conflict_in_doubt:" + want)
                    # Malformed alone, or withdrawn: the path excepts, and only the path is named.
                    fine = (EXCEPTED, {"e", "nf", "nx", "ny", "pg", *links})
                    for other in (dict(facts, against=step("z", names[last], "maybe")), {k: f for k, f in facts.items() if k != "against"}):
                        got = look("fxy", other)
                        self.assertEqual((says(got), named(got)), fine)
                    # Another key field has a path of its own.
                    got = look("fxy", dict(facts, own=step("y", "g")))
                    self.assertEqual((says(got), named(got)), (EXCEPTED, {"e", "nf", "nx", "ny", "pg", "own"}))
            far = {f"d{i:02}": step(f"d{i}", f"d{i + 1}") for i in range(length)}
            got = look("fxy", dict(setting("fxy"), **links, **far, no=step("d0", f"d{length}", "no")))
            self.assertEqual((says(got), named(got)), (EXCEPTED, {"e", "nf", "nx", "ny", "pg", *links}))

    def test_the_order_of_the_key_does_not_decide(self):
        more = setting("fxy", "x>m:yes y>k:yes xym:yes xyk:yes x>z:yes z>m:yes xz>m:no")
        self.assertEqual({says(look(key, more)) for key in permutations("fxy")}, {EXCEPTED})

    def test_a_circle_asks_once_too_often(self):
        """Limit 5: no shortest way from w to t uses x>u, but the walks go through the circle x, u."""
        facts = setting("fx", "x>u:yes u:yes w>x:yes x>t:yes u>x:yes w>t:no")
        self.assertEqual(says(look("fx", facts))[2], "conflict:belongs_to_one:w:t")
        del facts["u>x:yes"]
        self.assertEqual(says(look("fx", facts)), EXCEPTED)

    def test_many_no_walk_together(self):
        """Twice the facts, about twice the work. One no after the other would make it four times as much."""
        work = []
        for n in (200, 400):
            names, draw = ["warehouse", *(f"n{i}" for i in range(1, n)), "shop"], Random(1)
            facts = {f"c{i}": step(a, b) for i, (a, b) in enumerate(zip(names, names[1:]))}
            facts.update({f"no{i}": step(["warehouse", f"z{i}"], draw.choice(names[1:]), "no") for i in range(n)})
            got, lines = counted(lambda: go(facts))
            self.assertEqual((says(got)[1], len(named(got))), ("exception_unknown", 2 * n + 3))
            work.append(lines)
        self.assertLess(work[1], 2.5 * work[0])


class Settled(unittest.TestCase):
    """What the page says about doubt beside a sound no, several accused fields and the two walks. f is accused, w is the other key field."""
    WHOLE = ASKS[:2] + ('fact:belongs_to_one:["f","w"]:g',)

    def check_rows(self, rows):
        for key, more, want, known in rows:
            with self.subTest(key=key, more=more):
                got = look(key, setting(key, more))
                self.assertEqual((says(got), got.get("exception")), (want, known))
                if want == DEFECT:
                    self.assertEqual(named(got), {"e", "nf", "pg", *more.split()})

    def test_a_doubt_that_no_reply_could_use_does_not_stop_a_sound_no(self):
        self.check_rows((
            ("fw", "w:no kw:maybe", DEFECT, "whole_key_open"),              # wider than the key: says nothing about the key
            ("fw", "w:no kw:yes kw:no", DEFECT, "whole_key_open"),
            ("fxy", "xy:no kxy:maybe", DEFECT, "whole_key_open"),
            ("fw", "kw:no w:maybe", DEFECT, "whole_key_open"),              # narrower than the no: answered by it
            ("fw", "fw:no fkw:maybe", DEFECT, "none_applies"),              # the whole key is answered
            ("fw", "fw:no w:maybe fw>k:yes kw:maybe", DEFECT, "none_applies")))

    def test_a_doubt_about_the_whole_key_asks_about_the_whole_key(self):
        whole = ASKS[:2] + ('fact:belongs_to_one:["f","x","y"]:g',)
        self.check_rows((
            ("fw", "w:no fw:maybe", self.WHOLE, None), ("fw", "w:no fw:yes fw:no", self.WHOLE, None),
            ("fxy", "xy:no fxy:maybe", whole, None),
            ("fw", "w:no fw>k:yes kw:maybe", self.WHOLE, None),             # k follows from the key, so the doubt is about the key
            ("fw", "w:maybe", ASKS[:2] + ("fact:belongs_to_one:w:g",), None)))
        self.assertEqual(says(look("fw", setting("fw", "w:no f>k:yes kw:maybe"))), DEFECT)      # Limit 6: f>k is not followed.
        # Either reply settles it, so the question is worth asking.
        for start in ("w:no", "w:no fw>k:yes kw:maybe"):
            self.check_rows((("fw", start + " fw:yes", EXCEPTED, None),))
            self.assertEqual(says(look("fw", setting("fw", start + " fw:no"))), DEFECT)

    def test_several_doubts_on_one_way_ask_too(self):
        """With fkw>g both replies together give the exception. With kw>g they only end in a contradiction: a needless question."""
        self.check_rows((
            ("fw", "w:no w>k:maybe fkw:maybe", self.WHOLE, None),
            ("fw", "w:no w>k:maybe kw:maybe", self.WHOLE, None),
            ("fw", "w:no w>k:yes w>k:no fkw:maybe", self.WHOLE, None),
            ("fw", "w:no w>m:maybe m>k:maybe fkw:maybe", self.WHOLE, None),
            ("fw", "w:no w>k:no fkw:maybe", DEFECT, "whole_key_open")))
        self.check_rows((("fw", "w:no w>k:yes fkw:yes", EXCEPTED, None),))

    def test_a_doubt_on_any_way_to_the_group_asks(self):
        """The doubt need not be about all other key fields, nor about the group."""
        whole = ASKS[:2] + ('fact:belongs_to_one:["f","x","y"]:g',)
        self.check_rows((
            ("fxy", "xy:no fy:maybe", whole, None), ("fxy", "xy:no fy:yes fy:no", whole, None),
            ("fw", "w:no fk:yes w>k:maybe", self.WHOLE, None), ("fw", "w:no fk:maybe w>k:yes", self.WHOLE, None),
            ("fw", "w:no fw>a:maybe a>b:yes b:yes", self.WHOLE, None),
            ("fw", "w:no fk:yes w>k:maybe z>q:maybe z:maybe", self.WHOLE, None),
            # The no about z and a goes through a>b only by way of a, its target. The no about b and w goes through w>b only back to b.
            ("fw", "w:no fw>a:yes a>b:maybe b:yes z>q:yes q>a:yes z>a:no b>a:yes", self.WHOLE, None),
            ("fw", "w:no w>b:maybe fb:yes bw>m:no b>m:yes", self.WHOLE, None),
            # The no answers b>g only together with w>b. If w>b is withdrawn and b>g is yes, the key fixes g.
            ("fw", "w:no fw>b:yes b:maybe w>b:maybe", self.WHOLE, None), ("fw", "w:no fw>b:yes b:yes", EXCEPTED, None),
            # The no contests b>g, which is sound, only together with w>b. A doubt takes no sound yes off the way.
            ("fw", "w:no fw>b:maybe w>b:maybe b:yes", self.WHOLE, None), ("fw", "w:no fw>b:yes b:yes", EXCEPTED, None)))

    def test_what_is_on_no_open_way_accuses(self):
        for more in ("w:no fk:yes w>k:no", "w:no fb:maybe w>a:maybe",                   # a link denied, a link missing
                     "w:no fb:yes w>a:maybe a>b:yes w>b:no", "w:no fb:maybe w>a:yes a>b:yes w>b:no",    # a no contests a link
                     "w:no z>q:maybe", "w:no w>q:maybe", "w:no z:maybe",                 # a doubt beside the way
                     "kw:no w:maybe", "w:no k:maybe w>k:yes", "w:no w>b:maybe bw:yes",                            # the no answers the doubt already
                     "w:no kmw:no kw:maybe fw>k:yes", "w:no kw:maybe mw>k:yes",
                     "w:no gw:maybe", "w:no gw:maybe m:maybe w>m:yes",                   # g among the fields: never a yes
                     "w:no f:maybe", "w:no f>k:maybe k:yes"):                            # limit 6: the accused field alone
            got = look("fw", setting("fw", more))
            self.assertEqual((says(got), got["exception"]), (DEFECT, "whole_key_open"), more)
        self.check_rows((("fw", "w:no kw:maybe fw:maybe", self.WHOLE, None),))          # one doubt says nothing, the other does
        self.assertEqual(says(look("fw", setting("fw", "w:no fw:maybe"), "held")), HELD)

    def test_a_doubt_at_every_place_of_a_long_way(self):
        for length in (1, 2, 4, 8, 16, 32):
            names = ["w", *(f"n{i}" for i in range(1, length)), "k"]
            links = {f"c{i:02}": step(a, b) for i, (a, b) in enumerate(zip(names, names[1:]))}
            way = dict(setting("fw", "w:no fk:yes"), **links)
            self.assertEqual(says(look("fw", way)), EXCEPTED)
            broken = {name: dict(f, value="maybe") for name, f in links.items()}
            asked = look("fw", dict(way, **broken))
            self.assertEqual((says(asked), named(asked)), (self.WHOLE, {"e", *way} - {"nw"}))
            for i, name in enumerate(links):
                asked = look("fw", dict(way, **{name: broken[name]}))
                self.assertEqual((says(asked), named(asked)), (self.WHOLE, {"e", *way} - {"nw"}))
                self.assertEqual(says(look("fw", {k: f for k, f in dict(way, **broken).items() if k != name})), DEFECT)
                self.assertEqual(says(look("fw", dict(way, **dict(broken, **{name: dict(links[name], value="no")})))), DEFECT)
                # w leads to every place of the way, and this no denies it. All other links are sound. (To n1 it is the link itself.)
                if i:
                    self.assertEqual(says(look("fw", dict(way, **{name: broken[name]}, over=step("w", names[i + 1], "no")))), DEFECT)

    def test_the_state_after_each_reply(self):
        """A reply about the matter in doubt is two acts: it arrives, and the broken or contrary statement is withdrawn."""
        for key, start, doubt, whole in (("fxy", "xy:no", "fy", "fxy"), ("fw", "w:no fk:yes", "w>k", "fw"), ("fw", "w:no", "fw", "fw")):
            ask = ASKS[:2] + (f"fact:belongs_to_one:{spelled(whole)}:g",)
            for broken in (f"{doubt}:maybe", f"{doubt}:yes {doubt}:no"):
                for more, want in ((broken, ask), ("", DEFECT), (f"{doubt}:yes", EXCEPTED), (f"{doubt}:no", DEFECT)):
                    self.assertEqual(says(look(key, setting(key, start + " " + more))), want, (key, more))
            for reply in ("yes", "no"):                                                 # the first act only
                self.assertEqual(says(look(key, setting(key, f"{start} {doubt}:maybe {doubt}:{reply}"))), ask)
            if doubt != whole:                                                          # the question that is asked, answered
                self.assertEqual(says(look(key, setting(key, f"{start} {doubt}:maybe {whole}:yes"))), EXCEPTED)
                got = look(key, setting(key, f"{start} {doubt}:maybe {whole}:no"))
                self.assertEqual((says(got), got["exception"]), (DEFECT, "none_applies"))

    def test_a_no_away_from_the_key_that_answers_a_doubt_is_named(self):
        more = "w:no fw>k:yes k:maybe z>k:yes z:no"
        self.check_rows((("fw", more, DEFECT, "whole_key_open"),))                      # names the statements about z too
        for gone in ("z:no", "z>k:yes"):
            self.check_rows((("fw", more.replace(gone, ""), self.WHOLE, None),))
        # Beside a no about the whole key no doubt counts, and nothing about z is named.
        got = look("fw", setting("fw", more + " fw:no"))
        self.assertEqual((says(got), got["exception"], named(got)),
                         (DEFECT, "none_applies", {"e", "nf", "pg", "w:no", "fw>k:yes", "k:maybe", "fw:no"}))
        # z leads to k over q now. A statement with its target among its fields is of no use to anybody and is not named.
        more_, idle = "w:no fw>k:yes k:maybe z>q:yes q>k:yes z:no", "qz>q:maybe"
        got = look("fw", setting("fw", more_ + " " + idle))
        self.assertEqual((says(got), named(got)), (DEFECT, {"e", "nf", "pg", *more_.split()}))
        # A disputed no can become a sound one. Then it answers the doubt, so the question rests on both its voices.
        got = look("fw", setting("fw", more + " z:yes"))
        self.assertEqual((says(got), named(got)), (self.WHOLE, {"e", "nf", "pg", "z:yes", *more.split()}))

    def test_taking_away_what_is_not_named_beside_a_sound_no(self):
        draw, seen, removed = Random(7), Counter(), 0

        def core(finding):
            return {k: v for k, v in finding.items() if k != "consumed"}
        for _ in range(1500):
            key = draw.choice(("fw", "fxw"))
            facts = dict(setting(key), first=step(key[1:] if len(key) == 2 else list(key[1:]), "g", "no"))
            for i in range(draw.randint(2, 9)):
                target = draw.choice("gggkkmz")
                fields = draw.sample([n for n in key + "kmz" if n != target], draw.choice((1, 1, 2)))
                for j, value in enumerate(draw.choice((["yes"], ["yes"], ["no"], ["maybe"], ["yes", "no"], ["yes", "maybe"], ["no", "maybe"]))):
                    facts[f"s{i}{j}"] = step(fields if len(fields) > 1 else fields[0], target, value)
            whole = look(key, facts)
            seen[whole["reason"]] += 1
            unnamed = [k for k in facts if k not in whole["consumed"]]
            for gone in [{k} for k in unnamed] + [set(unnamed)]:
                removed += 1
                self.assertEqual(core(look(key, {k: f for k, f in facts.items() if k not in gone})), core(whole), (key, facts, gone))
        self.assertGreater(removed, 1500)
        self.assertGreater(min(seen["guard_holds"], seen["exception_unknown"]), 200)

    def test_a_malformed_namespace_alone_is_a_conflict_and_is_named(self):
        for key in ("f", "fw"):
            facts = dict(setting(key), nf=fact("f", "namespace", "local_to:"))
            got = look(key, facts)
            self.assertEqual((says(got), "nf" in got["consumed"]), (("abstain", "unknown_fact", "conflict:namespace:f"), True))

    def test_many_doubts_beside_many_no(self):
        """n doubts, n no and a way of n sound yes, where the no arrive one after another. Work: for each target of a doubt
        one walk along the way. A walk for each doubt and each no would make it more than six times as much for twice the facts."""
        def way(n, spread):
            facts = [step("warehouse", "shop", "no"), step(["k", "order_no"], "shop")]
            for i in range(n):
                facts += [step("warehouse", f"q{i}"), step(f"q{i}", f"a{i * spread}", "maybe"), step(f"a{i}", f"a{i + 1}"),
                          step([f"a{i}", f"z{i}"], "x0"), step(f"x{i}", f"x{i + 1}"), step(["warehouse", f"z{i}"], f"t{i}", "no")]
            return facts

        def doubts(n, _):
            names = ["warehouse", *(f"n{i}" for i in range(1, n)), "k"]
            return ([step(a, b, "maybe") for a, b in zip(names, names[1:])] + [step(f"z{i}", names[i + 1], "no") for i in range(n)]
                    + [step(["k", "order_no"], "shop"), step("warehouse", "shop", "no")])
        both = ASKS[:2] + ('fact:belongs_to_one:["order_no","warehouse"]:shop',)
        for name, build, spread, want, most in (("one target", way, 0, DEFECT, 2.5), ("n targets", way, 1, DEFECT, 5),
                                                ("only doubts", doubts, 0, both, 2.5)):
            with self.subTest(name):
                work = []
                for n in (40, 80):
                    got, lines = counted(lambda: go({f"r{i}": x for i, x in enumerate(build(n, spread))}))
                    self.assertEqual(says(got), want)
                    work.append(lines)
                self.assertLess(work[1], most * work[0])

    def test_a_global_key_field_is_named_beside_a_missing_namespace(self):
        """Its namespace is why the question is about the other field."""
        facts = {"n1": fact("order_no", "namespace", "global"), "n2": fact("day", "namespace", "local_to:")}
        got = go(of=event("order_no", "day"), facts=facts)
        self.assertEqual((says(got), named(got)), (("abstain", "unknown_fact", "conflict:namespace:day"), {"n1", "n2"}))
        del facts["n1"]
        self.assertEqual(says(go(of=event("order_no", "day"), facts=facts))[2], "fact:namespace:order_no")

    def test_a_no_does_not_walk_through_its_target_or_back_into_its_fields(self):
        doubt = {("fields:" + spelled("mn"), "belongs_to_one:a")}
        through = setting("fa", "a:yes m>a:yes gm>a:yes mn>a:no")
        self.assertEqual(says(look("fa", through, doubt=doubt)), EXCEPTED)
        self.check_rows((("fw", "w:yes g>m:yes gkw>m:no", EXCEPTED, None),))

    def test_the_no_with_the_fewest_fields_is_named(self):
        self.check_rows((("fw", "w>m:yes m:yes w:no mp:no", answer("CON w>g", "fw"), None),
                         ("fw", "w>a:yes a:yes w:no ap:no", answer("CON w>g", "fw"), None)))

    def test_a_no_with_its_target_among_its_fields_accuses_nobody(self):
        self.check_rows((("fw", "gw:no", ASKS[:2] + ("fact:belongs_to_one:w:g",), None),))

    def test_two_accused_fields(self):
        """Both are unique inside g only."""
        both = dict(setting("fe"), ne=fact("e", "namespace", "local_to:g"))
        ask = {k: ASKS[:2] + (f"fact:belongs_to_one:{k}:g",) for k in "fe"}
        self.assertEqual(says(look("fe", both)), ask["e"])                  # f comes first, and e is asked about
        self.assertEqual(says(look("ef", both)), ask["f"])
        # e alone fixes g, so f is excepted. Whether f fixes g is not known, and that keeps the lesson silent about e.
        for key in ("fe", "ef"):
            got = look(key, dict(both, x=step("e", "g")))
            self.assertEqual((says(got), got["bindings"]), (ask["f"], {"$f": "e", "$g": "g"}))
            self.assertEqual(says(look(key, dict(both, x=step("e", "g"), y=step("f", "g", "no")))), DEFECT)
            self.assertEqual(says(look(key, dict(both, x=step("e", "g"), y=step("f", "g")))), EXCEPTED)

    def test_two_accused_fields_with_one_question(self):
        """Whether e and f together fix g is in doubt for both of them. The question about e is the one already asked, and still open."""
        both = {**setting("fe", "e:no f:no"), "ne": fact("e", "namespace", "local_to:g")}
        whole = ASKS[:2] + ('fact:belongs_to_one:["e","f"]:g',)
        for key in ("fe", "ef"):
            for more, want in (("ef:maybe", whole), ("ef:yes", EXCEPTED), ("ef:no", DEFECT), ("", DEFECT)):
                self.assertEqual(says(look(key, {**both, **{name: written(name) for name in more.split()}})), want, (key, more))

    def test_several_no_that_meet_on_one_way(self):
        """The no about p and w answers w>a: it gets by way of a to t. The no about q and w meets it at x and gets nowhere."""
        ways = ("a>k:yes ap>x:yes aq>x:yes x>t:yes", "a>k:yes aq>x:yes a>b:yes bp>x:yes x>t:yes",
                "a>k:yes aq>x:yes x>y:yes y>x:yes a>b:yes bp>y:yes x>t:yes")            # the last one with a circle
        for way in ways:
            for order in (1, -1):
                start = "w:no fk:yes w>a:maybe pw>t:no qw>u:no".split()
                facts = setting("fw", " ".join((start + way.split())[::order]))
                self.assertEqual(says(look("fw", facts)), DEFECT, (way, order))
                del facts["pw>t:no"]
                self.assertEqual(says(look("fw", facts)), self.WHOLE, (way, order))

    def test_a_no_that_gets_there_without_the_doubt_does_not_answer_it(self):
        """w>t no is at x by w>x. By way of k it lacks p. The no that has p gets by way of k to x, but ends elsewhere."""
        facts = "w:no fk:yes w>k:maybe kp>x:yes w>x:yes x>t:yes w>t:no pw>u:no".split()
        for order in (1, -1):
            self.assertEqual(says(look("fw", setting("fw", " ".join(facts[::order])))), self.WHOLE)
        self.assertEqual(says(look("fw", setting("fw", " ".join([*facts, "w>p:yes"])))), DEFECT)

    def test_two_doubts_with_one_target(self):
        """Each is answered by the no that gets there by way of itself. a>t no says nothing about w>k."""
        facts = "w:no fk:yes w>k:maybe a>k:maybe a>t:no k>t:yes t>u:yes"
        self.assertEqual(says(look("fw", setting("fw", facts))), self.WHOLE)
        self.assertEqual(says(look("fw", setting("fw", facts + " w>u:no"))), DEFECT)

    def test_a_no_about_fields_outside_the_key(self):
        """z>g no answers k>g by way of k>m, also where z>m no contests k>m. Without k>m it does not, and z>k is named with it."""
        far = "w:no fw>k:yes k:maybe z:no "
        self.assertEqual(says(look("fw", setting("fw", far + "z>k:yes k>m:yes z>m:no"))), DEFECT)
        got = look("fw", setting("fw", far + "z>k:maybe"))
        self.assertEqual((says(got), named(got)), (self.WHOLE, {"e", "nf", "pg", *(far + "z>k:maybe").split()}))

    def test_a_missing_namespace_goes_before_an_exception_and_after_a_question(self):
        facts = {k: f for k, f in setting("fwz", "w:yes").items() if k != "nz"}
        self.assertEqual(says(look("fwz", facts)), ("abstain", "unknown_fact", "fact:namespace:z"))
        self.assertEqual(says(look("fwz", dict(facts, z1=fact("z", "namespace", "global"), z2=fact("z", "namespace", "local_to:h")))),
                         ("abstain", "unknown_fact", "conflict:namespace:z"))
        del facts["w:yes"]
        self.assertEqual(says(look("fwz", facts)), answer("ASK", "fwz"))

    def test_an_exception_on_hold_shows_in_the_field_exception(self):
        for record in ("held", "older"):
            for key, more, known in (("f", "", "none_applies"), ("fw", "w:no", "whole_key_open"), ("fw", "fw:no", "none_applies")):
                got = look(key, setting(key, more), record)
                self.assertEqual((says(got), got["exception"], "e" in named(got)), (DEFECT, known, True))

    def test_a_contest_over_a_yes_in_doubt_is_named(self):
        more = "w:yes abw:no a>c:yes c:yes"
        got = look("fw", setting("fw", more), doubt={("field:a", "belongs_to_one:c")})
        self.assertEqual((says(got), named(got)), (answer("CON abw>g", "fw"), {"e", "nf", "pg", *more.split()}))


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

    def test_a_no_in_doubt_contests_until_it_is_withdrawn(self):
        """z leads to the warehouse and is said not to lead to the shop. One of the three statements is wrong."""
        self.add_exception()
        self.put("a", step("warehouse", "shop"))
        self.put("b", step("z", "warehouse"))
        free = self.ask()
        self.assertEqual(says(free), EXCEPTED)
        self.put("c", step("z", "shop", "no"))
        firm, doubt = (ASKS[:2] + (kind + ":belongs_to_one:z:shop",) for kind in ("conflict", "conflict_in_doubt"))
        self.assertEqual(says(self.ask()), firm)
        self.put("copy", step("z", "shop", "no"))           # An equal text of another origin falls: c is on hold.
        self.world.revoke_root(ME, SCOPE, "root-copy")
        self.assertEqual(says(self.ask()), doubt)
        self.world.release_root(ME, SCOPE, "root-c", "seen twice")
        self.assertEqual(says(self.ask()), firm)
        self.put("c", step("z", "shop"), root="root-d")     # A second content under the same name: c is disputed.
        got = self.ask()
        self.assertEqual(says(got), doubt)
        self.assertLessEqual({"a", "b", "c"}, {json.loads(k)[3] for k in named(got)})
        self.world.revoke_root(ME, SCOPE, "root-c")         # The no is gone, and the exception is back.
        self.assertEqual(self.ask(), free)

    def test_a_withdrawn_origin_can_change_several_matters(self):
        """Limit 8: b>shop no, which is disputed, and k>b no were read from one story. The no about k>b contests the way to b,
        so the lesson accuses, although taking back this one story gives the exception."""
        self.add_exception()
        story = Key(ME, "story", "o/1", "story", 1)
        self.world.admit_evidence(story, "observation", SCOPE, {"text": "a story"}, {"provider": "x"}, "supported", root="wrong")
        for name, payload, root in (("n1", step("warehouse", "shop", "no"), None), ("s1", step(["order_no", "warehouse"], "k"), None),
                                    ("s2", step("k", "a"), None), ("s3", step("a", "b"), None), ("d", step("b", "shop"), "right")):
            self.put(name, payload, root=root)
        for name, payload in (("d", step("b", "shop", "no")), ("n2", step("k", "b", "no"))):
            self.world.admit_evidence(Key(ME, "f-" + name, payload["schema"], name, 1), "observation", SCOPE, payload, {"provider": "x"},
                                      "supported", upstream=[story])
        self.assertEqual(says(self.ask()), DEFECT)
        self.world.revoke_root(ME, SCOPE, "wrong")
        self.assertEqual(says(self.ask()), EXCEPTED)

    def test_a_withdrawn_content_of_a_disputed_record_is_absent(self):
        """Three contents came under one name. The two that are left are about other lessons."""
        today = self.ask()
        for root, lesson in (("r0", LESSON), ("r1", OLD), ("r2", dict(LESSON, lineage="L3"))):
            self.world.admit_evidence(Key(ME, "exceptions", EXCEPTION, "E", 1), "observation", SCOPE, exception(lesson), {"provider": "x"},
                                      "supported", root=root)
        self.assertEqual(says(self.ask())[:2], HELD[:2])
        self.world.revoke_root(ME, SCOPE, "r0")
        self.assertEqual(self.ask(), today)

    def test_a_joint_fact_from_proposal_to_withdrawal(self):
        self.put("nd", fact("day", "namespace", "global"))
        self.add_exception()
        pair, whole, seen = ["day", "warehouse"], ["day", "order_no", "warehouse"], []
        for change in (lambda: self.put("j1", step(pair, "shop"), "proposed"), lambda: self.put("j2", step(pair, "shop")),
                       lambda: self.put("j3", step(pair, "shop", "no")), lambda: self.take("j3"), lambda: self.take("j2"),
                       lambda: self.put("k", step(whole, "shop", "no")), lambda: self.world.withdraw(ME, "exceptions", "exceptions/E", 1)):
            change()
            got = self.ask(event("day", "warehouse", "order_no"))
            seen.append(got.get("exception", got["reason"]))
        self.assertEqual(seen, ["exception_unknown", "exception", "exception_unknown", "exception", "exception_unknown", "none_applies",
                                "none_known"])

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
