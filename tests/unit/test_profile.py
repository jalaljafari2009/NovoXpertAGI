# SPDX-License-Identifier: MIT
"""Admission, support and lessons on one invented function. Fixture readings are declared fixtures."""
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
from random import Random
import sys
import unittest

from adapters.readers.keyed_filter import ParserReader, syntax_checker
from core.orchestration.lesson import apply, validate
from core.orchestration.profile import PROFILE, admit, dedup, support
from core.orchestration.reader import Binding, ErgtReader, FixtureReader, Reading, ReadResult, Region
from core.orchestration.world import Key, World
sys.path.insert(0, str(Path(__file__).parent))
from test_ast_reader import KEEP_FIRST, UNSUPPORTED  # noqa: E402

# W1 is the worked example used throughout: keep the first row of each id.
W1 = '''def process(rows):
    seen = set()
    out = []
    for pos, row in enumerate(rows):
        k = row["id"]
        if k not in seen:
            seen.add(k)
            out.append(row)
    return out
'''
SPANS = {"position": (57, 60), "record": (62, 65), "key": (98, 107), "field": (102, 106),
         "condition": (119, 132), "insert_key": (146, 157), "append_record": (170, 185)}
EDGES = [("record", "provides", "field"), ("field", "component_0", "key"),
         ("key", "tested_by", "condition"), ("key", "stored_by", "insert_key"),
         ("record", "emitted_by", "append_record"), ("condition", "guards_unseen", "insert_key"),
         ("condition", "guards_unseen", "append_record")]
CASES = [([{"id": 1}], [0]), ([{"id": 1}, {"id": 1}], [0]), ([{"id": 1}, {"id": 2}], [0, 1])]


def region(text=W1):
    return Region("w1", text, PROFILE)


def reading(spans=SPANS, edges=EDGES):
    return Reading("w1", tuple([Binding(m, m, "type", s) for m, s in spans.items()]
                               + [Binding(h, t, r, spans[t]) for h, r, t in edges]))


def fixture(text=W1, spans=SPANS, edges=EDGES, checker=syntax_checker):
    r = region(text)
    result = FixtureReader({r.digest: reading(spans, edges)}).read(r)
    return admit(r, result, "fixture", checker)


def spans_of(text, **pieces):
    """Spans by unique text piece, or by (piece, occurrence)."""
    out = {}
    for kind, piece in pieces.items():
        piece, nth = piece if isinstance(piece, tuple) else (piece, 0)
        at = -1
        for _ in range(nth + 1):
            at = text.index(piece, at + 1)
        out[kind] = (at, at + len(piece))
    return out


def evidence(event, cases=CASES, **more):
    """Cases of one call, and the last case run twice in a row with the same result."""
    rows, kept = cases[-1]
    return dict({"origin": "reviewed-fixture-run", "region": event.region, "state_scope": "call",
                 "order": "input", "cases": [{"rows": r, "kept": k} for r, k in cases],
                 "repeat": {"rows": rows, "kept": [kept, kept]}}, **more)


def helper(condition="not (k in seen)"):
    text = W1.replace("k not in seen", condition)
    return text, spans_of(text, position="pos", record=("row", 1), key='row["id"]', field='"id"',
                          condition=condition, insert_key="seen.add(k)", append_record="out.append(row)")


class Admission(unittest.TestCase):
    def test_w1_admits_from_parser_and_fixture_with_separate_credit(self):
        parser = admit(region(), ParserReader().read(region()), "parser", syntax_checker)
        declared = fixture()
        for event in (parser, declared):
            self.assertEqual((event.status, event.attrs), ("admitted", {
                "key_fields": ["id"], "uses_position": False, "effect": "keep_unseen",
                "state_scope": "call", "order": "input"}))
            self.assertTrue(all(v == "confirmed" for _, v in event.assertions))
            self.assertEqual(event.roles["field"], [[102, 106]])
        self.assertEqual(parser.supplied, {"parser": ["bindings", "frame", "spans"]})
        self.assertEqual(declared.supplied, {"parser": ["frame"]})
        self.assertNotEqual(parser.digest, declared.digest)

    def test_order_of_bindings_is_irrelevant_and_import_is_idempotent(self):
        r = region()
        shuffled = Reading("w1", tuple(reversed(reading().bindings)))
        a = fixture()
        b = admit(r, FixtureReader({r.digest: shuffled}).read(r), "fixture", syntax_checker)
        self.assertEqual(a.digest, b.digest)
        with World(":memory:") as world:
            key = Key("a", "reader:fixture/1", "novoxpert.event/2", r.digest, 1)
            for outcome in ("imported", "already_seen"):
                self.assertEqual(world.admit(key, "observation", "s", a.as_dict(),
                                             {"provider": "fixture"}).outcome, outcome)

    def test_every_single_mutation_of_w1_is_blocked(self):
        whole = list(reading().bindings)
        changed = []
        for i, b in enumerate(whole):
            rest = whole[:i] + whole[i + 1:]
            if b.head != "position":      # Optional and unused here: omission claims nothing.
                changed.append(rest)
            changed.append(whole + [b])
            for shift in ((1, 0), (0, 1), (0, -1), (-1, 0)):   # A one-character shift cuts something.
                if b.relation == "type":
                    changed.append(rest + [replace(b, span=(b.span[0] + shift[0], b.span[1] + shift[1]))])
            for name in ("condition", "key") if b.relation == "type" else ("guards_seen", "provides"):
                other = replace(b, tail=name) if b.relation == "type" else replace(b, relation=name)
                if other != b:
                    changed.append(rest + [other])
            if b.relation != "type":
                changed.append(rest + [replace(b, head=b.tail, tail=b.head)])
        r = region()
        for bindings in changed:
            event = admit(r, FixtureReader({r.digest: Reading("w1", tuple(bindings))}).read(r),
                          "fixture", syntax_checker)
            with self.subTest(reason=event.reason, n=len(bindings)):
                self.assertIn(event.status, ("rejected", "disputed", "unresolved"))
                self.assertFalse(event.usable)
        self.assertGreater(len(changed), 70)

    def test_refusal_of_the_shape_is_no_veto_and_no_support(self):
        text, spans = helper()
        self.assertEqual(admit(region(text), ParserReader().read(region(text)), "parser",
                               syntax_checker).status, "unavailable")
        event = fixture(text, spans)
        self.assertEqual((event.status, event.reason, event.usable),
                         ("unresolved", "not_established", False))
        self.assertTrue(all(v == "confirmed" for _, v in event.assertions))
        self.assertEqual(event.attrs["state_scope"], "unknown")

        supported = support(event, evidence(event))
        self.assertTrue(supported.usable)
        self.assertEqual((supported.status, supported.attrs["state_scope"]), ("unresolved", "call"))
        self.assertFalse(support(event, evidence(event, CASES[:1])).usable)
        for bad in ({"origin": "reader:x"}, {"origin": "parser:x"}, {"origin": "teacher:x"},
                    {"origin": event.reader}, {"region": "other"},
                    {"origin": " reviewed-fixture-run"}, {"origin": "Reader:x"}, {"origin": "teacher"},
                    {"state_scope": "banana"}, {"origin": []}, {"state_scope": {}}, {"order": None}, {"cases": 5}, {"cases": [{"rows": [{}], "kept": [0]}]},
                    {"cases": [{"kept": [0]}]}, {"cases": [{"rows": [{"id": []}], "kept": [0]}]}):
            self.assertFalse(support(event, dict(evidence(event), **bad)).usable, bad)
        again = support(supported, evidence(event))
        self.assertEqual(len(again.support), 1)
        self.assertEqual(support(supported, evidence(event, state_scope="process")).reason, "frame_conflict")
        for rival in ([CASES[0], CASES[1]], [CASES[0], CASES[2]]):   # Position rival, then dropped field.
            self.assertFalse(support(event, evidence(event, rival)).usable)
        conflict = support(event, evidence(event, [([{"id": 1}, {"id": 1}], [0, 1])]))
        self.assertEqual(conflict.status, "disputed")

    def test_only_keep_unseen_can_show_what_came_before_a_call(self):
        """As the page says: the code runs again with the earlier rows at the front, and that run is the case."""
        def verdict(event, rows, kept):               # One case alone, without a second call.
            found = support(event, {k: v for k, v in evidence(event, [(rows, kept)]).items() if k != "repeat"})
            return found.status, found.reason
        a, b, disputed = {"id": "a"}, {"id": "b"}, ("disputed", "behaviour_conflict")
        unseen, (text, spans) = fixture(*helper()), helper("k in seen")
        self.assertEqual(dedup(unseen.attrs, [a, b], {("a",)}), [1])                  # The memory holds a, so only b is kept.
        self.assertTrue(support(unseen, evidence(unseen, [([a, a, b], [0, 2])])).usable)
        self.assertEqual(verdict(unseen, [a, a, b], [2]), disputed)                   # The front row is not marked.
        twice = evidence(unseen, [([a, a, b], [0, 2])], state_scope="process", repeat={"rows": [a, b], "kept": [[0, 1], []]})
        self.assertTrue(support(unseen, twice).usable)

        seen = fixture(text, spans, [(h, r.replace("unseen", "seen"), t) for h, r, t in EDGES])
        self.assertEqual((seen.attrs["effect"], {v for _, v in seen.assertions}), ("keep_seen", {"confirmed"}))
        self.assertEqual(dedup(seen.attrs, [a], {("a",)}), [0])                       # The memory holds a, so a is kept.
        self.assertEqual(verdict(seen, [a, a], [1]), disputed)                        # Although the reading is right.
        self.assertFalse(support(seen, evidence(seen, [([a, a], [])])).usable)        # As one call would keep them. It shows nothing.
        twice = evidence(seen, [([a, a], [])], state_scope="process", repeat={"rows": [a], "kept": [[0], [0]]})
        self.assertEqual(support(seen, twice).status, "disputed")

    def test_same_condition_text_opposite_branch(self):
        text = W1.replace("        if k not in seen:\n            seen.add(k)\n            out.append(row)\n",
                          "        if k not in seen:\n            continue\n        seen.add(k)\n        out.append(row)\n")
        spans = spans_of(text, position="pos", record=("row", 1), key='row["id"]', field='"id"',
                         condition="k not in seen", insert_key="seen.add(k)", append_record="out.append(row)")
        wrong = fixture(text, spans)
        self.assertEqual((wrong.status, wrong.reason), ("disputed", "syntax_conflict"))
        self.assertEqual({c[0] for c, v in wrong.assertions if v == "contradicted"}, {"guards_unseen"})
        flipped = [(h, r.replace("unseen", "seen"), t) for h, r, t in EDGES]
        right = fixture(text, spans, flipped)
        self.assertEqual((right.status, right.attrs["effect"]), ("unresolved", "keep_seen"))
        self.assertEqual(dedup(right.attrs, [{"id": 1}, {"id": 1}]), [])

    def test_all_reviewed_gate_forms_have_the_declared_effect(self):
        forms = {"k not in seen": True, "k in seen": False, "not (k in seen)": True,
                 "not (k not in seen)": False, "(k in seen) is False": True, "(k not in seen) == False": False}
        for condition, unseen in forms.items():
            text, spans = helper(condition)
            for relation, truth in (("guards_unseen", unseen), ("guards_seen", not unseen)):
                self.assertEqual(syntax_checker(text).verdict((relation, spans["condition"], spans["insert_key"])),
                                 "confirmed" if truth else "contradicted", condition)

    def test_shifted_occurrence_shadowed_name_and_syntax_conflict(self):
        shifted = dict(SPANS, record=spans_of(W1, r=("row", 3))["r"])
        self.assertEqual(W1[slice(*shifted["record"])], "row")
        self.assertEqual(fixture(spans=shifted).status, "disputed")
        text = W1.replace('        k = row["id"]\n', '        k = row["id"]\n        row = dict(row)\n')
        spans = spans_of(text, position="pos", record=("row", 1), key='row["id"]', field='"id"',
                         condition="k not in seen", insert_key="seen.add(k)", append_record="out.append(row)")
        event = fixture(text, spans)
        self.assertEqual((event.status, event.usable), ("unresolved", False))
        silent = {c[0] for c, v in event.assertions if v == "silent"}
        self.assertEqual(silent, {"provides", "emitted_by"})
        # The counter cannot be the record. A name bound nowhere here might still be an alias.
        for base, status in (("pos", "disputed"), ("other", "unresolved")):
            text = W1.replace('row["id"]', base + '["id"]')
            spans = spans_of(text, position="pos", record=("row", 1), key=base + '["id"]', field='"id"',
                             condition="k not in seen", insert_key="seen.add(k)", append_record="out.append(row)")
            event = fixture(text, spans)
            self.assertEqual((event.status, event.usable), (status, False))

    def test_refused_controls_never_become_verified_events(self):
        head = "def f(rows):\n    seen, out = set(), []\n"
        loop = ('    for r in rows:\n        k = r["k"]\n        if k in seen:\n            continue\n'
                "        seen.add(k)\n        out.append(r)\n")
        good = head + loop + "    return out\n"
        as_dict = good.replace("set()", "{}").replace("seen.add(k)", "seen[k] = True")
        cases = {
            "wrong_return": head + loop + "    return []\n", "no_return": head + loop,
            "early_return": head + "    return rows\n" + loop + "    return out\n",
            "cleared_after": head + loop + "    out.clear()\n    return out\n",
            "stored_side_effect": as_dict.replace("= True", "= out.clear()"),
            "appends_to_input": good.replace("out.append", "rows.append"),
            "appends_to_seen": good.replace("out.append", "seen.append"),
            "seen_undefined": good.replace("seen, out = set(), []", "out = []"),
            "seen_not_empty": good.replace("set()", "set(rows)"),
            "set_used_as_dict": good.replace("seen.add(k)", "seen[k] = True"),
            "dict_used_as_set": good.replace("set()", "{}"),
            "shared_container": good.replace("seen, out = set(), []", "seen = out = []"),
            "initialised_twice": good.replace("    for", "    out = []\n    for"),
            "reordered_input": good.replace("in rows", "in reversed(rows)"),
            "not_the_input": good.replace("in rows", "in other"), "decorated": "@wrap\n" + good,
            "shadowed_builtin": good.replace("f(rows)", "f(rows, set)"),
            "imported_shadow": "from tools import fake as set\n" + good,
            "star_import": "from tools import *\n" + good}
        cases.update(UNSUPPORTED)
        self.assertEqual(len(cases), 27)
        for name, text in cases.items():
            r = region(text)
            with self.subTest(name=name):
                self.assertFalse(ParserReader().read(r).usable)
                claim = {"record": "r", "key": 'r["k"]', "field": '"k"', "condition": "k in seen",
                         "insert_key": "seen[k]" if "seen[k]" in text else "seen.add(k)",
                         "append_record": next((s for s in ("out.append(r)", "rows.append(r)", "seen.append(r)")
                                                if s in text), "out.append(r)")}
                if name in UNSUPPORTED:
                    spans = {k: (0, 3) for k in SPANS}     # a false claim over the wrong text
                else:
                    at = text.index("for r in") + 4
                    spans = dict(spans_of(text, **{k: v for k, v in claim.items() if k != "record"}),
                                 record=(at, at + 1))
                event = admit(r, FixtureReader({r.digest: reading(spans, [
                    e for e in EDGES])}).read(r), "fixture", syntax_checker)
                self.assertNotEqual(event.status, "admitted")
                self.assertFalse(event.usable)

    def test_a_partial_key_is_never_usable(self):
        text = W1.replace('row["id"]', '(row["id"], row["shop"])')
        base = dict(position="pos", record=("row", 1), field='"id"', condition="k not in seen",
                    insert_key="seen.add(k)", append_record="out.append(row)")
        event = fixture(text, spans_of(text, key='(row["id"], row["shop"])', **base))
        self.assertEqual((event.status, event.open_fields), ("disputed", ("shop",)))
        self.assertIn("covers", {c[0] for c, v in event.assertions if v == "contradicted"})
        # Where syntax is silent, evidence has to vary the field the reading left out.
        text = W1.replace('row["id"]', 'make(row["id"], row["shop"])')
        event = fixture(text, spans_of(text, key='make(row["id"], row["shop"])', **base))
        self.assertEqual((event.status, event.open_fields), ("unresolved", ("shop",)))
        self.assertFalse(support(event, evidence(event)).usable)
        rows = [{"id": 1, "shop": "a"}, {"id": 1, "shop": "b"}]
        self.assertEqual(support(event, evidence(event, CASES + [(rows, [0, 1])])).status, "disputed")

    def test_malformed_spans_and_foreign_sources_are_rejected(self):
        self.assertEqual(fixture(spans=dict(SPANS, position=SPANS["record"])).reason, "span")
        r = region()
        moved = replace(reading(), bindings=tuple(
            b if b.relation == "type" else replace(b, span=(0, 3)) for b in reading().bindings))
        self.assertEqual(admit(r, FixtureReader({r.digest: moved}).read(r), "fixture").reason, "span")
        other = replace(reading(), source="elsewhere")
        self.assertEqual(admit(r, FixtureReader({r.digest: other}).read(r), "fixture").reason, "source")
        with self.assertRaises(ValueError):
            admit(r, ParserReader().read(r), "pure", syntax_checker)

    def test_true_claims_about_valid_code_are_never_contradicted(self):
        """Silence is allowed, a veto is not."""
        base = dict(position="pos", record=("row", 1), key='row["id"]', field='"id"',
                    condition="k not in seen", insert_key="seen.add(k)", append_record="out.append(row)")
        forms = [
            (W1.replace("set()", "[]").replace("seen.add(k)", "seen.append(k)"), {"insert_key": "seen.append(k)"}),
            (W1.replace("out = []", "out = set()").replace("out.append", "out.add"), {"append_record": "out.add(row)"}),
            (W1.replace("out.append(row)", "await out.append(row)").replace("def", "async def"),
             {"append_record": "await out.append(row)"}),
            (W1.replace("if k not in seen:", "if (k not in seen):"), {"condition": "(k not in seen)"}),
            (W1.replace("k not in seen:", "ready and k not in seen:"), {}),
            (W1.replace('row["id"]', 'CANON[row["id"]]'), {"key": 'CANON[row["id"]]'}),
            (W1.replace('row["id"]', 'tuple([row["id"]])'), {"key": 'tuple([row["id"]])'}),
            (W1.replace("set()", "set(pending)").replace("k not in seen", "k in seen").replace("seen.add", "seen.discard"),
             {"condition": "k in seen", "insert_key": "seen.discard(k)"}),
            (W1.replace("        k =", "        for r in (row,):\n            pass\n        k =").replace('row["id"]', 'r["id"]'),
             {"key": 'r["id"]'}),
            (W1.replace("set()", "dict(pending)").replace("k not in seen", "k in seen").replace("seen.add(k)", "del seen[k]"),
             {"condition": "k in seen", "insert_key": "del seen[k]"}),
            (W1.replace("seen.add(k)", "(seen := seen | {k})"), {"insert_key": "seen := seen | {k}"}),
            (W1.replace("seen.add(k)", "seen: set = seen | {k}"), {"insert_key": "seen: set = seen | {k}"}),
            (W1.replace('row["id"]', '(cfg["salt"], row["id"])'), {"key": '(cfg["salt"], row["id"])'}),
            (W1.replace('row["id"]', '(row["id"], row["id"])'), {"key": '(row["id"], row["id"])'}),
            (W1.replace('row["id"]', '(row["id("])'), {"key": '(row["id("])', "field": '"id("'}),
            (W1.replace("    out = []", "    type T = int\n    out = []") if sys.version_info >= (3, 12) else
             W1.replace("out.append(row)", "emit(row)"),
             {"insert_key": "seen.add(k)"} if sys.version_info >= (3, 12) else {"append_record": "emit(row)"}),
            (W1.replace("        if k not in seen:\n            seen.add(k)\n            out.append(row)\n",
                        "        k in seen or (seen.add(k), out.append(row))\n"), {"condition": "k in seen"})]
        for text, change in forms:
            event = fixture(text, spans_of(text, **dict(base, **change)))
            with self.subTest(text=text):
                self.assertEqual([c for c, v in event.assertions if v == "contradicted"], [])
                self.assertEqual((event.status, event.usable), ("unresolved", False))

    def test_one_statement_may_store_and_emit(self):
        text = (W1.replace("    out = []\n", "").replace("set()", "{}").replace("return out", "return list(seen.values())")
                .replace("seen.add(k)\n            out.append(row)", "seen[k] = row"))
        for piece, body in (("seen[k] = row", text),
                            ("keep(seen, out, k, row)", W1.replace("seen.add(k)\n            out.append(row)",
                                                                   "keep(seen, out, k, row)"))):
            event = fixture(body, spans_of(body, position="pos", record=("row", 1), key='row["id"]', field='"id"',
                                           condition="k not in seen", insert_key=piece, append_record=piece))
            self.assertEqual((event.status, event.usable), ("unresolved", False))
            self.assertTrue(support(event, evidence(event)).usable)
        for one, other in (("append_record", "key"), ("insert_key", "condition"), ("position", "record")):
            self.assertEqual(fixture(spans=dict(SPANS, **{one: SPANS[other]})).reason, "span")

    def test_an_unproved_key_needs_every_column_varied(self):
        """The reading names id. The code also groups by shop in ways the checker cannot settle."""
        shop = [{"id": 1, "shop": "a"}, {"id": 1, "shop": "b"}]
        wide = [([dict(r, shop="a") for r in rows], kept) for rows, kept in CASES]
        for key, before in (('(row["id"], row.shop)', ""), ('(row["id"], row[SHOP])', ""),
                            ('(row["id"], shop)', '        shop = row["shop"]\n'),
                            ('(row["id"], cfg["salt"])', ""), ('make(row["id"])', "")):
            text = W1.replace('        k = row["id"]', before + "        k = " + key)
            spans = spans_of(text, position="pos", record=("row", 1), key=key, field='"id"',
                             condition="k not in seen", insert_key="seen.add(k)", append_record="out.append(row)")
            event = fixture(text, spans)
            with self.subTest(key=key):
                self.assertEqual({v for c, v in event.assertions if c[0] == "covers"}, {"silent"})
                self.assertFalse(support(event, evidence(event)).usable)
                self.assertFalse(support(event, evidence(event, row_fields=["id", "shop"])).usable)
                self.assertFalse(support(event, evidence(event, wide, row_fields=["id", "shop"])).usable)
                self.assertEqual(support(event, evidence(event, wide + [(shop, [0, 1])],
                                                         row_fields=["id", "shop"])).status, "disputed")
                self.assertTrue(support(event, evidence(event, wide + [(shop, [0])],
                                                        row_fields=["id", "shop"])).usable)

    def test_unrelated_text_inside_a_key_blocks_nothing(self):
        for key in ('row.get("id", "none")', 'norm(row["id"], mode="lower")', 'row["id"].strip(" ")'):
            text = W1.replace('row["id"]', key)
            event = fixture(text, spans_of(text, position="pos", record=("row", 1), key=key, field='"id"',
                                           condition="k not in seen", insert_key="seen.add(k)",
                                           append_record="out.append(row)"))
            self.assertEqual(len(event.open_fields), 1)
            self.assertTrue(support(event, evidence(event, row_fields=["id"])).usable, key)

    def test_lifetime_needs_two_calls_and_evidence_can_refute_syntax(self):
        text, spans = helper()
        event = fixture(text, spans)
        once = evidence(event)
        del once["repeat"]
        self.assertFalse(support(event, once).usable)
        rows = [{"id": 1}]
        for repeat in (None, {"rows": [], "kept": [[], []]}, {"rows": rows, "kept": [[0]]}, {"rows": rows, "kept": 5}):
            self.assertFalse(support(event, evidence(event, repeat=repeat)).usable, repeat)
        kept = {"rows": rows, "kept": [[0], []]}
        self.assertEqual(support(event, evidence(event, repeat=kept)).reason, "frame_conflict")
        process = support(event, evidence(event, repeat=kept, state_scope="process"))
        self.assertEqual((process.usable, process.attrs["state_scope"]), (True, "process"))
        sound = fixture()
        self.assertEqual(support(sound, evidence(sound)), sound)
        for contrary in (evidence(sound, [([{"id": 1}, {"id": 1}], [0, 1])]), evidence(sound, state_scope="process"),
                         evidence(sound, repeat=kept)):
            refuted = support(sound, contrary)
            self.assertEqual((refuted.status, refuted.usable), ("disputed", False))

    def test_parser_facts_are_declared_on_the_route_that_uses_them(self):
        r = region()
        learned = ReadResult("ergt", "proposed", "x", "ergt/1", None, reading())
        self.assertEqual(admit(r, learned, "pure", syntax_checker).status, "admitted")
        self.assertEqual(admit(r, learned, "hybrid", syntax_checker, {"parser": ["spans"]}).supplied,
                         {"parser": ["frame", "spans"]})
        for route, supplied in (("hybrid", None), ("hybrid", {"lexer": ["tokens"]}), ("pure", {"parser": ["spans"]})):
            with self.assertRaises(ValueError):
                admit(r, learned, route, syntax_checker, supplied)

    def test_the_checker_confirms_only_what_it_established(self):
        """Each change leaves one claim unproved."""
        def verdict(text, relation, **pieces):
            spans = spans_of(text, **dict(dict(position="pos", record=("row", 1), key='row["id"]', field='"id"',
                                               condition="k not in seen", insert_key="seen.add(k)",
                                               append_record="out.append(row)"), **pieces))
            event = fixture(text, spans)
            return {v for c, v in event.assertions if (c[:2] if c[0] == "type" else c[0]) == relation}
        for change in (("            out", "            seen.clear()\n            out"),
                       ("            out", "            other = seen\n            out"),
                       ("    out = []", "    global seen\n    out = []"), ("set()", "set(rows)")):
            self.assertEqual(verdict(W1.replace(*change, 1), "guards_unseen"), {"silent"}, change)
        for change in (("        if k", "        k = 1\n        if k"), ("    out = []", "    global k\n    out = []")):
            self.assertEqual(verdict(W1.replace(*change, 1), "tested_by"), {"silent"}, change)
        for change in (("enumerate(rows)", "zip(rows, rows)"), ("        k =", "        pos = row\n        k =")):
            text = W1.replace(*change, 1).replace('row["id"]', 'pos["id"]')
            self.assertEqual(verdict(text, "provides", key='pos["id"]'), {"silent"}, change)
        self.assertEqual(verdict(W1.replace('row["id"]', "norm(row, 'id')"), ("type", "field"),
                                 key="norm(row, 'id')", field="'id'"), {"silent"})
        self.assertEqual(verdict(W1.replace("k = row", "k = use(row").replace('"]', '"])'), ("type", "key")), {"silent"})

    def test_a_key_of_three_fields_is_read_and_five_are_refused(self):
        for names, status in ((["id", "shop", "day"], "admitted"), (list("abcde"), "unavailable")):
            text = W1.replace('row["id"]', "(%s)" % ", ".join('row["%s"]' % n for n in names))
            event = admit(region(text), ParserReader().read(region(text)), "parser", syntax_checker)
            self.assertEqual(event.status, status)
            self.assertEqual(event.attrs.get("key_fields", names), names)

    def test_wrong_claims_the_parser_can_prove_are_contradicted(self):
        checks = syntax_checker(W1)
        s = SPANS
        for cut in ((99, 107), (98, 106), (122, 132), (98, 102)):   # A token or a bracket pair is cut.
            self.assertEqual(checks.verdict(("type", "key", cut)), "contradicted", cut)
        twice = W1.replace("    out = []", '    out = []\n    note = {"id": 1}["id"]')
        base = dict(position="pos", record=("row", 1), key='row["id"]', condition="k not in seen",
                    insert_key="seen.add(k)", append_record="out.append(row)")
        self.assertEqual(fixture(twice, spans_of(twice, field='"id"', **base)).reason, "span")
        text = W1.replace('row["id"]', '(row["id"], row["id"])')
        spans = spans_of(text, field='"id"', second=('"id"', 1), **dict(base, key='(row["id"], row["id"])'))
        r, types = region(text), dict({k: k for k in SPANS}, second="field")
        edges = EDGES + [("record", "provides", "second"), ("second", "component_1", "key")]
        same = Reading("w1", tuple([Binding(m, types[m], "type", x) for m, x in spans.items()]
                                   + [Binding(h, t, q, spans[t]) for h, q, t in edges]))
        self.assertEqual(admit(r, FixtureReader({r.digest: same}).read(r), "fixture").reason, "pattern")
        for claim in (("component_1", s["field"], s["key"]), ("tested_by", s["position"], s["condition"]),
                      ("provides", s["position"], s["field"]), ("emitted_by", s["position"], s["append_record"]),
                      ("type", "record", s["key"]), ("type", "key", s["record"]), ("type", "condition", s["field"]),
                      ("type", "insert_key", s["condition"]), ("guards_seen", s["condition"], s["insert_key"])):
            self.assertNotEqual(checks.verdict(claim), "confirmed", claim)
        for rebind in ("import x as row", "from x import row", "import row"):
            text = W1.replace("        k =", "        " + rebind + "\n        k =")
            shift = len("        " + rebind + "\n")
            claim = ("emitted_by", s["record"], tuple(x + shift for x in s["append_record"]))
            self.assertEqual(syntax_checker(text).verdict(claim), "silent", rebind)

    def test_silence_is_not_contradiction(self):
        """Valid code the profile's parser does not model keeps every plausible claim open."""
        base = dict(position="pos", record=("row", 1), key='row["id"]', field='"id"',
                    condition="k not in seen", insert_key="seen.add(k)", append_record="out.append(row)")
        variants = {
            "alias": (W1.replace("seen.add(k)", "kk = k\n            seen.add(kk)"), {"insert_key": "seen.add(kk)"}),
            "helper": (W1.replace("out.append(row)", "emit(row)"), {"append_record": "emit(row)"}),
            "dict": (W1.replace("set()", "{}").replace("seen.add(k)", "seen[k] = True"), {"insert_key": "seen[k] = True"}),
            "getter": (W1.replace('row["id"]', 'row.get("id")'), {"key": 'row.get("id")'}),
            "rekeyed": (W1.replace("        if k", "        k = norm(k)\n        if k"), {}),
            "nested": (W1.replace("            seen.add(k)", "            if ready:\n                seen.add(k)"), {})}
        for name, (text, change) in variants.items():
            event = fixture(text, spans_of(text, **dict(base, **change)))
            with self.subTest(name=name):
                self.assertEqual((event.status, event.usable), ("unresolved", False))
                self.assertIn("silent", {v for _, v in event.assertions})

    def test_unparsed_text_stays_unresolved(self):
        event = fixture(W1.replace("process(rows):", "process(rows) "), {
            k: v for k, v in SPANS.items()})
        self.assertEqual((event.status, event.usable), ("unresolved", False))

    def test_absent_worker_wrong_version_malformed_reply_and_mislabelled_fixture(self):
        r = region()
        absent = admit(r, ErgtReader(environ={}).read(r), "pure", syntax_checker)
        self.assertEqual((absent.status, absent.reason), ("unavailable", "reader_unavailable:not_configured"))
        self.assertEqual(admit(r, ParserReader().read(r, ["x/1"]), "parser").reason,
                         "reader_incompatible:reader_version")
        bad = ErgtReader(environ={})._interpret(b"{", r, None)
        self.assertEqual(admit(r, bad, "pure").reason, "reader_unavailable:malformed_response")
        good = FixtureReader({r.digest: reading()}).read(r)
        for route in ("pure", "hybrid", "parser"):
            with self.assertRaises(ValueError):
                admit(r, good, route)
        alternatives = replace(reading(), unresolved=("issuer",))
        event = admit(r, FixtureReader({r.digest: alternatives}).read(r), "fixture", syntax_checker)
        self.assertEqual((event.status, event.usable), ("unresolved", False))
        self.assertFalse(support(event, evidence(event)).usable)


def lesson():
    return json.loads(json.dumps({
        "schema": "novoxpert.lesson/2", "lineage": "L1", "revision": 1,
        "applies": {"profile": PROFILE, "effect": "keep_unseen"},
        "guard": [["fact", "namespace", "$f", "local_to:$g"], ["in", "$f", "key_fields"],
                  ["not_in", "$g", "key_fields"]],
        "claim": {"include": ["$g"]},
        "check": {"probe": [{"$g": "g1", "$f": "v"}, {"$g": "g2", "$f": "v"}], "expected_kept": [0, 1]},
        "requires": {"primitives": ["dedup_first/1"], "profiles": [PROFILE]},
        "class": "authored_rule", "state": "proposed"}))


def fact(subject, predicate, value, scope="shop-b"):
    return {"schema": "novoxpert.fact/1", "subject": "field:" + subject, "predicate": predicate,
            "value": value, "origin": "owner-statement", "scope": scope}


class Lessons(unittest.TestCase):
    """A recipient with other names, the other gate, a two-part key and its own facts."""

    def setUp(self):
        text = KEEP_FIRST.replace("issuer", "region").replace("number", "order_no")
        self.event = admit(region(text), ParserReader().read(region(text)), "parser", syntax_checker)
        self.assertEqual(self.event.attrs["key_fields"], ["region", "order_no"])
        self.whole = {"r": fact("region", "namespace", "global"), "p": fact("shop", "partitioned_upstream", "no")}

    def go(self, **facts):
        return apply(lesson(), self.event, dict(self.whole, **facts), "shop-b")

    def test_three_outcomes_with_the_recipient_names(self):
        hit = self.go(n=fact("order_no", "namespace", "local_to:shop"))
        self.assertEqual((hit["verdict"], hit["bindings"]), ("predicted_defect", {"$f": "order_no", "$g": "shop"}))
        self.assertEqual((hit["check"]["observed"], hit["check"]["intended"]), ([0], [0, 1]))
        self.assertEqual([r["region"] for r in hit["check"]["rows"]], ["same", "same"])
        self.assertTrue({"n", "p"} <= set(hit["consumed"]))
        self.assertEqual(hit["check"]["source"], "n")
        self.assertEqual(self.go(n=fact("order_no", "namespace", "global"))["verdict"], "inapplicable")
        self.assertEqual(self.go(n=fact("order_no", "namespace", "local_to:region"))["verdict"], "inapplicable")
        unknown = self.go()
        self.assertEqual((unknown["verdict"], unknown["needs"]), ("abstain", "fact:namespace:order_no"))

    def test_wrong_scope_conflict_and_partition_abstain(self):
        self.assertEqual(self.go(n=fact("order_no", "namespace", "local_to:shop", "other"))["reason"], "unknown_fact")
        self.assertEqual(self.go(n=fact("order_no", "namespace", "local_to:shop"),
                                 m=fact("order_no", "namespace", "global"))["needs"], "conflict:namespace:order_no")
        self.assertTrue({"m", "n"} <= set(self.go(n=fact("order_no", "namespace", "local_to:shop"),
                                                  m=fact("order_no", "namespace", "global"))["consumed"]))
        hit = dict(n=fact("order_no", "namespace", "local_to:shop"))
        self.assertEqual(self.go(p=fact("shop", "partitioned_upstream", "yes"), **hit)["reason"], "infeasible_probe")
        del self.whole["p"]
        self.assertEqual(self.go(**hit)["reason"], "unknown_partition")

    def test_malformed_facts_are_unknown_and_never_false(self):
        good = fact("order_no", "namespace", "local_to:shop")
        for bad in ("banana", "local_to:", "local_to: shop", "", None, 5, ["global"]):
            self.assertEqual(self.go(n=dict(good, value=bad))["reason"], "unknown_fact", bad)
            self.assertEqual(self.go(n=good, m=dict(good, value=bad))["needs"], "conflict:namespace:order_no", bad)
        for bad in ("maybe", "YES", None):
            self.assertEqual(self.go(n=good, q=fact("shop", "partitioned_upstream", bad))["reason"], "unknown_partition")
        self.assertEqual(self.go(n=good, q=fact("shop", "partitioned_upstream", "yes"))["reason"], "infeasible_probe")
        self.assertEqual(self.go(n=fact("order_no", "namespace", "local_to:shop-id"),
                                 p=fact("shop-id", "partitioned_upstream", "no"))["verdict"], "predicted_defect")
        for bad in (None, 5, {}, {k: v for k, v in good.items() if k != "subject"},
                    {k: v for k, v in good.items() if k != "value"}, dict(good, schema="x")):
            self.assertEqual(self.go(n=bad)["reason"], "unknown_fact", bad)

    def test_a_result_names_the_facts_that_blocked_it(self):
        good = fact("order_no", "namespace", "local_to:shop")
        split = self.go(n=good, q=fact("shop", "partitioned_upstream", "maybe"))
        self.assertEqual(split["needs"], "conflict:partitioned_upstream:shop")
        self.assertTrue({"n", "p", "q"} <= set(split["consumed"]))
        name = self.go(n=good, m=dict(good, value="banana"))
        self.assertEqual(name["needs"], "conflict:namespace:order_no")
        self.assertTrue({"n", "m"} <= set(name["consumed"]))
        # The first key field is in conflict, the finding comes from the second one.
        for value in ("banana", "local_to:shop"):
            later = self.go(n=good, m=fact("region", "namespace", value))
            self.assertEqual((later["verdict"], later["bindings"]["$f"]), ("predicted_defect", "order_no"))
            self.assertTrue({"r", "m"} <= set(later["consumed"]), value)

    def test_taking_away_facts_that_are_not_named_changes_nothing(self):
        draw = Random(20261231)
        values = {"namespace": ["global", "local_to:shop", "local_to:region", "local_to:depot", "banana", None],
                  "partitioned_upstream": ["no", "no", "yes", "maybe", None]}
        reasons, removed = Counter(), 0
        for _ in range(600):
            facts = {}
            for key in "abcdefg"[:draw.randint(1, 7)]:
                predicate = draw.choice(["namespace", "namespace", "partitioned_upstream"])
                subject = draw.choice(["region", "order_no"] if predicate == "namespace" else ["shop", "shop", "depot", "region"])
                facts[key] = fact(subject, predicate, draw.choice(values[predicate]), draw.choice(["shop-b"] * 5 + ["other"]))
            whole = apply(lesson(), self.event, facts, "shop-b")
            reasons[whole["reason"]] += 1
            unnamed = sorted(set(facts) - set(whole["consumed"]))
            for gone in [{k} for k in unnamed] + [set(unnamed)]:
                removed += 1
                self.assertEqual(apply(lesson(), self.event, {k: f for k, f in facts.items() if k not in gone}, "shop-b"),
                                 whole, (facts, gone))
        self.assertGreater(removed, 600)
        for reason in ("guard_holds", "guard_false", "unknown_fact", "unknown_partition", "infeasible_probe"):
            self.assertGreater(reasons[reason], 5, reason)

    def test_a_check_that_separates_nothing_is_no_finding(self):
        facts = dict(self.whole, n=fact("order_no", "namespace", "local_to:shop"))
        for change in ({"expected_kept": [0]}, {"probe": [{"$g": "g1", "$f": "v"}, {"$g": "g1", "$f": "w"}]}):
            weak = lesson()
            weak["check"].update(change)
            self.assertEqual(apply(weak, self.event, facts, "shop-b")["reason"], "check_does_not_discriminate")

    def test_an_unsupported_or_opposite_event_is_never_used(self):
        facts = dict(self.whole, n=fact("order_no", "namespace", "local_to:shop"))
        for change in ({"status": "unresolved"}, {"status": "disputed"}, {"status": "rejected"}):
            self.assertEqual(apply(lesson(), replace(self.event, **change), facts, "shop-b")["verdict"], "abstain")
        seen = replace(self.event, attrs=dict(self.event.attrs, effect="keep_seen"))
        self.assertEqual(apply(lesson(), seen, facts, "shop-b")["reason"], "effect")
        frame = replace(self.event, attrs=dict(self.event.attrs, state_scope="unknown"))
        self.assertEqual(apply(lesson(), frame, facts, "shop-b")["reason"], "unknown_frame")
        self.assertEqual(apply(lesson(), self.event, facts, "shop-b", ("other/1",))["reason"], "incompatible_version")

    def test_a_known_frame_that_does_not_fit_is_inapplicable_and_an_unknown_one_is_asked_for(self):
        facts = dict(self.whole, n=fact("order_no", "namespace", "local_to:shop"))
        known, unknown = ("inapplicable", "frame", None), ("abstain", "unknown_frame", "frame")
        for change, expected in (({"state_scope": "process"}, known), ({"order": "other"}, known),
                                 ({"state_scope": "process", "order": "unknown"}, known),    # No answer about the order helps.
                                 ({"state_scope": "unknown"}, unknown), ({"order": "unknown"}, unknown)):
            out = apply(lesson(), replace(self.event, attrs=dict(self.event.attrs, **change)), facts, "shop-b")
            self.assertEqual((out["verdict"], out["reason"], out["needs"]), expected, change)
        event = fixture(*helper())                    # The same from evidence: two calls in a row show the longer life.
        rows = [{"id": 1}, {"id": 2}]
        event = support(event, evidence(event, state_scope="process", repeat={"rows": rows, "kept": [[0, 1], []]}))
        self.assertEqual((event.usable, event.attrs["state_scope"]), (True, "process"))
        self.assertEqual(apply(lesson(), event, facts, "shop-b")["verdict"], "inapplicable")

    def test_the_form_is_closed(self):
        validate(lesson())
        for path, value in ((("extra",), 1), (("schema",), "x"), (("state",), "supported"), (("class",), "best"),
                            (("guard",), [["run", "x"]]), (("claim",), {"include": ["$z"]}), (("claim",), 5), (("claim",), None),
                            (("class",), []), (("guard",), [["in", [], "key_fields"]]),
                            (("check",), {"probe": [{"$f": 1}, {"$f": "v"}], "expected_kept": [0]}),
                            (("revision",), True), (("requires",), {})):
            bad = lesson()
            bad[path[0]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate(bad)


if __name__ == "__main__":
    unittest.main()
