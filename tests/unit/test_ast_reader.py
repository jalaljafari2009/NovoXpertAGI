# SPDX-License-Identifier: MIT
"""T21: the non-learned AST baseline reader speaks the ReaderPort contract.

Every snippet is invented. The reader is labelled ast-baseline, never ERGT, and is
never reached through reader_for or NOVOX_ERGT_HOME.
"""
import ast
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from adapters.readers import ast_baseline
from adapters.readers.ast_baseline import TASK, VERSION, AstBaselineReader, respond
from core.orchestration.reader import (ENTRY, ENV, ErgtReader, Region, check_response,
                                       reader_for)

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "adapters/readers/ast_baseline.py"

KEEP_FIRST = '''def keep_first(orders):
    seen = set()
    kept = []
    for order in orders:
        key = (order["issuer"], order["number"])
        if key in seen:
            continue
        seen.add(key)
        kept.append(order)
    return kept
'''

NOT_IN_ENUMERATE = '''def unique_rows(rows):
    out, seen = [], {}
    for index, row in enumerate(rows):
        if row.code not in seen:
            out.append(row)
            seen[row.code] = index
    return out
'''

UNSUPPORTED = {
    "syntax_error:line_1": "def broken(:\n    pass\n",
    "unsupported_shape:expected_one_function:line_1": "items = [1, 2]\n",
    "unsupported_shape:expected_one_loop:line_2": "def f(rows):\n    return [r for r in rows]\n",
    "unsupported_shape:expected_one_loop:line_3": (
        "def f(rows):\n    for a in rows:\n        for b in a:\n            pass\n"),
    "unsupported_shape:loop_not_top_level:line_3": (
        "def f(rows, on):\n    if on:\n        for r in rows:\n            pass\n"),
    "unsupported_shape:key_field:line_4": (
        "def f(rows):\n    seen, out = set(), []\n    for r in rows:\n"
        "        if len(r) in seen:\n            continue\n"
        "        seen.add(len(r))\n        out.append(r)\n"),
    "unsupported_shape:append_record:line_6": (
        "def f(rows):\n    seen, out = set(), []\n    for r in rows:\n"
        "        if r.k in seen:\n            continue\n"
        "        seen.add(r.k)\n        out.append(r.k)\n"),
    "unsupported_shape:insert_key:line_6": (
        "def f(rows):\n    seen, out = set(), []\n    for r in rows:\n"
        "        if r.k in seen:\n            continue\n"
        "        seen.add(r.j)\n        out.append(r)\n"),
}


def region(text, task=TASK, source="snippet-1"):
    return Region(source, text, task)


def request(text, task=TASK, accept=None):
    return {"schema": "novoxpert.reader.request/1", "task": task,
            "region": {"source": "snippet-1", "text": text, "start": 0, "end": len(text)},
            "context": {}, "accept_readers": accept}


class AstBaseline(unittest.TestCase):
    def test_reading_validates_and_is_labelled_as_a_baseline(self):
        result = AstBaselineReader().read(region(KEEP_FIRST))
        self.assertEqual((result.provider, result.status, result.reader),
                         ("ast-baseline", "proposed", VERSION))
        self.assertTrue(result.usable)
        self.assertFalse(result.reading.ambiguous)
        for label in (result.provider, result.reader, ast_baseline.IDENTITY["family"]):
            self.assertNotIn("ergt", label.lower())
        raw = respond(request(KEEP_FIRST))
        self.assertEqual(check_response(raw, region(KEEP_FIRST), None, "ast-baseline"), result)

    def test_typed_spans_and_relations(self):
        reading = AstBaselineReader().read(region(KEEP_FIRST)).reading
        text = {(b.head, b.relation, b.tail): KEEP_FIRST[b.span[0]:b.span[1]]
                for b in reading.bindings}
        self.assertEqual(text[("record", "type", "record")], "order")
        self.assertEqual(text[("key", "type", "key")], '(order["issuer"], order["number"])')
        self.assertEqual(text[("key", "component_0", "field:0")], 'order["issuer"]')
        self.assertEqual(text[("key", "component_1", "field:1")], 'order["number"]')
        self.assertEqual(text[("record", "provides", "field:1")], 'order["number"]')
        self.assertEqual(text[("key", "tested_by", "condition")], "key in seen")
        self.assertEqual(text[("key", "stored_by", "insert_key")], "seen.add(key)")
        self.assertEqual(text[("record", "emitted_by", "append_record")], "kept.append(order)")
        self.assertEqual(text[("condition", "guards", "append_record")], "kept.append(order)")
        self.assertNotIn(("position", "type", "position"), text)

        reading = AstBaselineReader().read(region(NOT_IN_ENUMERATE)).reading
        text = {(b.head, b.relation, b.tail): NOT_IN_ENUMERATE[b.span[0]:b.span[1]]
                for b in reading.bindings}
        self.assertEqual(text[("position", "type", "position")], "index")
        self.assertEqual(text[("key", "type", "key")], "row.code")
        self.assertEqual(text[("key", "tested_by", "condition")], "row.code not in seen")
        self.assertEqual(text[("key", "stored_by", "insert_key")], "seen[row.code] = index")
        self.assertNotIn(("key", "component_1", "field:1"), text)

    def test_spans_count_characters_not_bytes(self):
        name = "\u0633\u0641\u0627\u0631\u0634"  # An invented non-ASCII identifier.
        code = KEEP_FIRST.replace("order", name)
        reading = AstBaselineReader().read(region(code)).reading
        spans = {(b.head, b.relation): code[b.span[0]:b.span[1]] for b in reading.bindings}
        self.assertEqual(spans[("record", "type")], name)
        self.assertEqual(spans[("record", "emitted_by")], "kept.append(%s)" % name)
        crlf = KEEP_FIRST.replace("\n", "\r\n")
        reading = AstBaselineReader().read(region(crlf)).reading
        spans = {(b.head, b.relation): crlf[b.span[0]:b.span[1]] for b in reading.bindings}
        self.assertEqual(spans[("key", "stored_by")], "seen.add(key)")

    def test_unreadable_code_is_unavailable_with_a_precise_reason(self):
        for reason, code in UNSUPPORTED.items():
            with self.subTest(reason=reason):
                result = AstBaselineReader().read(region(code))
                self.assertEqual((result.provider, result.status, result.reason),
                                 ("unavailable", "unavailable", reason))
                self.assertEqual(result.reader, VERSION)
                self.assertIsNone(result.reading)
                self.assertNotIn("reading", respond(request(code)))

    def test_code_that_does_not_keep_first_records_is_refused(self):
        # The loop alone looks right in each case. The function around it is not the task.
        head = "def f(rows):\n    seen, out = set(), []\n"
        loop = ("    for r in rows:\n        if r.k in seen:\n            continue\n"
                "        seen.add(r.k)\n        out.append(r)\n")
        good = head + loop + "    return out\n"
        self.assertEqual(respond(request(good))["status"], "proposed")
        as_dict = good.replace("set()", "{}").replace("seen.add(r.k)", "seen[r.k] = True")
        self.assertEqual(respond(request(as_dict))["status"], "proposed")
        cases = {
            "wrong_return": head + loop + "    return []\n",
            "no_return": head + loop,
            "early_return": head + "    return rows\n" + loop + "    return out\n",
            "cleared_after": head + loop + "    out.clear()\n    return out\n",
            "stored_side_effect": as_dict.replace("= True", "= out.clear()"),
            "appends_to_input": good.replace("out.append", "rows.append"),
            "appends_to_seen": good.replace("out.append", "seen.append"),
            "seen_undefined": good.replace("seen, out = set(), []", "out = []"),
            "seen_not_empty": good.replace("set()", "set(rows)"),
            "set_used_as_dict": good.replace("seen.add(r.k)", "seen[r.k] = True"),
            "dict_used_as_set": good.replace("set()", "{}"),
            "shared_container": good.replace("seen, out = set(), []", "seen = out = []"),
            "initialised_twice": good.replace("    for", "    out = []\n    for"),
            "reordered_input": good.replace("in rows", "in reversed(rows)"),
            "not_the_input": good.replace("in rows", "in other"),
            "decorated": "@wrap\n" + good,
            "shadowed_builtin": good.replace("f(rows)", "f(rows, set)"),
            "imported_shadow": "from tools import fake as set\n" + good,
            "star_import": "from tools import *\n" + good,
        }
        for name, code in cases.items():
            with self.subTest(name=name):
                answer = respond(request(code))
                self.assertEqual(answer["status"], "unavailable")
                self.assertTrue(answer["reason"].startswith("unsupported_shape:"), answer["reason"])

    def test_deeply_nested_code_never_raises(self):
        code = KEEP_FIRST.replace("seen.add(key)", "seen.add(key%s)" % (".a" * 2000))
        self.assertEqual(respond(request(code))["status"], "unavailable")

    def test_program_accepts_every_text_the_contract_allows(self):
        code = "# " + "\U0001f600" * 60000 + "\n" + KEEP_FIRST
        proc = subprocess.run([sys.executable, "-I", "-B", str(MODULE)],
                              input=json.dumps(request(code)).encode("ascii"),
                              capture_output=True, timeout=30, cwd=str(MODULE.parent))
        self.assertEqual(json.loads(proc.stdout.decode("utf-8"))["status"], "proposed")

    def test_other_tasks_versions_and_requests(self):
        result = AstBaselineReader().read(region(KEEP_FIRST, task="kinship_text"))
        self.assertEqual((result.provider, result.status, result.reason),
                         ("unavailable", "unsupported_task", "task_not_read:kinship_text"))
        result = AstBaselineReader().read(region(KEEP_FIRST), accept=["ergt-nt3/example"])
        self.assertEqual((result.status, result.reason), ("incompatible", "reader_version"))
        self.assertTrue(AstBaselineReader().read(region(KEEP_FIRST), accept=[VERSION]).usable)
        for bad in (None, [], {"schema": "x"}, dict(request(KEEP_FIRST), region="text"),
                    dict(request(KEEP_FIRST), accept_readers="ast-baseline/1")):
            with self.subTest(bad=bad):
                self.assertEqual(respond(bad)["status"], "invalid_request")

    def test_reading_never_executes_the_code(self):
        with TemporaryDirectory() as folder:
            marker = Path(folder) / "ran.txt"
            code = KEEP_FIRST.replace(
                "def keep_first(orders):",
                "import os\ndef keep_first(orders, _=open(%r, 'w')):" % str(marker))
            result = AstBaselineReader().read(region(code))
            self.assertEqual(result.status, "proposed")
            self.assertFalse(marker.exists())
        tree = ast.parse(MODULE.read_text(encoding="utf-8"))
        forbidden = {"exec", "eval", "compile", "__import__", "open"}
        calls = {n.func.id for n in ast.walk(tree)
                 if type(n) is ast.Call and type(n.func) is ast.Name}
        self.assertFalse(calls & forbidden)
        imported = {a.name.split(".")[0] for n in ast.walk(tree)
                    if type(n) in (ast.Import, ast.ImportFrom)
                    for a in (n.names if type(n) is ast.Import else [ast.alias(n.module or "")])}
        self.assertFalse(imported & {"subprocess", "importlib", "os", "socket", "urllib",
                                     "runpy", "pickle", "ctypes"})

    def test_deterministic(self):
        first = json.dumps(respond(request(KEEP_FIRST)), sort_keys=True)
        for _ in range(3):
            self.assertEqual(json.dumps(respond(request(KEEP_FIRST)), sort_keys=True), first)

    def test_program_speaks_the_contract_in_isolation(self):
        proc = subprocess.run([sys.executable, "-I", "-B", str(MODULE)],
                              input=json.dumps(request(KEEP_FIRST)).encode("utf-8"),
                              capture_output=True, timeout=30, cwd=str(MODULE.parent))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        answer = json.loads(proc.stdout.decode("utf-8"))
        result = check_response(answer, region(KEEP_FIRST), None, "ast-baseline")
        self.assertEqual(result, AstBaselineReader().read(region(KEEP_FIRST)))

    def test_never_a_fallback_for_the_real_reader(self):
        self.assertNotEqual(MODULE.name, ENTRY)
        result = ErgtReader(environ={}).read(region(KEEP_FIRST))
        self.assertEqual((result.provider, result.reason), ("unavailable", "not_configured"))
        self.assertIsInstance(reader_for("real", environ={}), ErgtReader)
        with self.assertRaises(ValueError):
            reader_for("ast-baseline")
        result = ErgtReader(environ={ENV: str(MODULE.parent)}).read(region(KEEP_FIRST))
        self.assertEqual(result.reason, "not_installed")


if __name__ == "__main__":
    unittest.main()
