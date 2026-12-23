# SPDX-License-Identifier: MIT
"""A non-learned AST baseline reader for one code task. Standard library only.

This is NOT ERGT, not a design 3.0 learned reader and not a real reader. It is a
hand-written rule over Python's ``ast`` module, identified as ``ast-baseline``. It
exists for two reasons: to exercise the ReaderPort JSON contract with a reader of
code, and to give a learned code reader the trivially strong baseline it must be
compared with, because AST-defined targets are exactly what this program extracts.

It parses and never executes, compiles, imports or evaluates the code it reads.
It reads one task, ``python_duplicate_filter``: a single Python function with a
single loop that keeps the first record of each key. The whole function is matched,
not only the loop: empty containers, the loop over a parameter, then ``return out``.
Any other task, a syntax error or any other shape gives a contract status with a
precise reason. The rule is syntactic. It assumes that field reads have no side
effects and that keys are hashable, which no parser can establish.

It is never selected by ``reader_for`` and never replaces the ERGT provider. As a
program it speaks the contract on standard input and output::

  python -I -B adapters/readers/ast_baseline.py < request.json

The program part imports nothing from the core, so it also runs under ``-I``.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

REQUEST = "novoxpert.reader.request/1"
RESPONSE = "novoxpert.reader.response/1"
PROVIDER = "ast-baseline"
FAMILY = "ast-baseline"
VERSION = "ast-baseline/1"
TASK = "python_duplicate_filter"
MAX_TEXT = 64 * 1024
MAX_COMPONENTS = 8
FINGERPRINT = "sha256:" + sha256(Path(__file__).read_bytes()).hexdigest()
IDENTITY = {"family": FAMILY, "version": VERSION, "fingerprint": FINGERPRINT,
            "tasks": [TASK]}
_NEWLINE = re.compile(r"\r\n|\r|\n")
_BUILTINS = {"set", "dict", "list", "enumerate"}
_LOOPS = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp,
          ast.GeneratorExp)


class Unsupported(Exception):
    """The code is not the supported shape. The message is the machine reason."""


class _Spans:
    """Map ast positions (line, UTF-8 byte column) to character offsets of the text."""

    def __init__(self, text):
        self.text = text
        self.starts = [0] + [m.end() for m in _NEWLINE.finditer(text)]

    def _offset(self, line, column):
        start = self.starts[line - 1]
        end = self.starts[line] if line < len(self.starts) else len(self.text)
        prefix = self.text[start:end].encode("utf-8")[:column]
        return start + len(prefix.decode("utf-8"))

    def __call__(self, node):
        return [self._offset(node.lineno, node.col_offset),
                self._offset(node.end_lineno, node.end_col_offset)]


def _fail(reason, node=None):
    raise Unsupported(reason + (":line_%d" % node.lineno if node is not None else ""))


def _name(node, label):
    if type(node) is not ast.Name:
        _fail("unsupported_shape:" + label, node)
    return node.id


def _call(node, method):
    """Return (receiver name, single argument) of ``receiver.method(argument)``."""
    if (type(node) is not ast.Call or type(node.func) is not ast.Attribute
            or node.func.attr != method or type(node.func.value) is not ast.Name
            or len(node.args) != 1 or node.keywords):
        return None
    return node.func.value.id, node.args[0]


def _fields(key, record):
    """The field reads that make up a key, in order. Each must read the record."""
    parts = key.elts if type(key) is ast.Tuple else [key]
    if not 1 <= len(parts) <= MAX_COMPONENTS:
        _fail("unsupported_shape:key_components", key)
    for part in parts:
        if type(part) is ast.Subscript:
            ok = (type(part.slice) is ast.Constant and type(part.slice.value) is str)
            base = part.value
        elif type(part) is ast.Attribute:
            ok, base = True, part.value
        else:
            ok, base = False, part
        if not ok or type(base) is not ast.Name or base.id != record:
            _fail("unsupported_shape:key_field", part)
    return parts


def _same(a, b):
    return ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)


def _insert(statement, seen, key):
    """``seen.add(key)`` or ``seen[key] = value``; return the statement or None."""
    if type(statement) is ast.Expr:
        found = _call(statement.value, "add")
        if found and found[0] == seen and _same(found[1], key):
            return statement.value
    if (type(statement) is ast.Assign and len(statement.targets) == 1
            and type(statement.targets[0]) is ast.Subscript
            and type(statement.targets[0].value) is ast.Name
            and statement.targets[0].value.id == seen
            and type(statement.value) in (ast.Name, ast.Constant)
            and _same(statement.targets[0].slice, key)):
        return statement
    return None


def _append(statement, record):
    if type(statement) is ast.Expr:
        found = _call(statement.value, "append")
        if found and type(found[1]) is ast.Name and found[1].id == record:
            return statement.value
    return None


def _guarded(statements, seen, key, record):
    """Exactly one insert and one append, in either order, and nothing else."""
    if len(statements) != 2:
        _fail("unsupported_shape:guarded_statements", statements[0] if statements else None)
    insert = [s for s in (_insert(x, seen, key) for x in statements) if s is not None]
    append = [s for s in (_append(x, record) for x in statements) if s is not None]
    if len(insert) != 1:
        _fail("unsupported_shape:insert_key", statements[0])
    if len(append) != 1:
        _fail("unsupported_shape:append_record", statements[0])
    return insert[0], append[0]


def _empty(node):
    """The container type of an empty literal or constructor call, or None."""
    if type(node) is ast.List and not node.elts:
        return "list"
    if type(node) is ast.Dict and not node.keys:
        return "dict"
    if (type(node) is ast.Call and type(node.func) is ast.Name and not node.args
            and not node.keywords and node.func.id in ("set", "dict", "list")):
        return node.func.id
    return None


def _frame(tree, function, loop, seen, out, inserted, names):
    """Everything around the loop. Without this a matching loop proves nothing."""
    imported = {(a.asname or a.name).split(".")[0] for n in tree.body
                if type(n) in (ast.Import, ast.ImportFrom) for a in n.names}
    args = function.args
    parameters = {a.arg for a in args.posonlyargs + args.args + args.kwonlyargs}
    every = parameters | {a.arg for a in (args.vararg, args.kwarg) if a is not None}
    if function.decorator_list:
        _fail("unsupported_shape:decorator", function)
    if (imported | every | {function.name} | set(names)) & _BUILTINS or "*" in imported:
        _fail("unsupported_shape:shadowed_builtin", function)
    rows = loop.iter
    if type(rows) is ast.Call:
        if (type(rows.func) is not ast.Name or rows.func.id != "enumerate"
                or len(rows.args) != 1 or rows.keywords or type(loop.target) is not ast.Tuple):
            _fail("unsupported_shape:loop_input", loop)
        rows = rows.args[0]
    if type(rows) is not ast.Name or rows.id not in parameters:
        _fail("unsupported_shape:loop_input", loop)
    if len(set(names + [seen, out, rows.id])) != len(names) + 3:
        _fail("unsupported_shape:name_reuse", loop)
    at = function.body.index(loop)
    before, after = function.body[:at], function.body[at + 1:]
    if (before and type(before[0]) is ast.Expr and type(before[0].value) is ast.Constant
            and type(before[0].value.value) is str):
        before = before[1:]
    kinds = {}
    for statement in before:
        if type(statement) is not ast.Assign or len(statement.targets) != 1:
            _fail("unsupported_shape:initialisation", statement)
        target, value = statement.targets[0], statement.value
        pairs = [(target, value)]
        if type(target) is ast.Tuple and type(value) is ast.Tuple:
            if len(target.elts) != len(value.elts):
                _fail("unsupported_shape:initialisation", statement)
            pairs = list(zip(target.elts, value.elts))
        for name, empty in pairs:
            if (type(name) is not ast.Name or name.id not in (seen, out)
                    or name.id in kinds or _empty(empty) is None):
                _fail("unsupported_shape:initialisation", statement)
            kinds[name.id] = _empty(empty)
    if kinds != {seen: "set" if type(inserted) is ast.Call else "dict", out: "list"}:
        _fail("unsupported_shape:initialisation", loop)
    if (len(after) != 1 or type(after[0]) is not ast.Return
            or type(after[0].value) is not ast.Name or after[0].value.id != out):
        _fail("unsupported_shape:return_value", after[0] if after else loop)


def extract(text):
    """Return the mentions and relations of the supported shape, or raise Unsupported."""
    try:
        tree = ast.parse(text, mode="exec")
    except SyntaxError as exc:
        raise Unsupported("syntax_error" + (":line_%d" % exc.lineno if exc.lineno else ""))
    except (ValueError, RecursionError, MemoryError):
        raise Unsupported("parse_failed")
    functions = [n for n in tree.body if type(n) is ast.FunctionDef]
    others = [n for n in tree.body if type(n) not in (ast.FunctionDef, ast.Import,
                                                       ast.ImportFrom)
              and not (type(n) is ast.Expr and type(n.value) is ast.Constant
                       and type(n.value.value) is str)]
    if len(functions) != 1 or others:
        _fail("unsupported_shape:expected_one_function", (others or [None])[0])
    function = functions[0]
    loops = [n for n in ast.walk(function) if isinstance(n, _LOOPS)]
    if len(loops) != 1 or type(loops[0]) is not ast.For:
        _fail("unsupported_shape:expected_one_loop",
              loops[1] if len(loops) > 1 else (loops or [function])[0])
    loop = loops[0]
    if loop not in function.body:
        _fail("unsupported_shape:loop_not_top_level", loop)
    if loop.orelse:
        _fail("unsupported_shape:loop_else", loop)
    position = None
    if type(loop.target) is ast.Name:
        record_node = loop.target
    elif (type(loop.target) is ast.Tuple and len(loop.target.elts) == 2
          and type(loop.iter) is ast.Call and type(loop.iter.func) is ast.Name
          and loop.iter.func.id == "enumerate"):
        position = loop.target.elts[0]
        record_node = loop.target.elts[1]
        _name(position, "loop_target")
        _name(record_node, "loop_target")
    else:
        _fail("unsupported_shape:loop_target", loop)
    record = record_node.id
    body = list(loop.body)
    key_name = None
    key = None
    if (body and type(body[0]) is ast.Assign and len(body[0].targets) == 1
            and type(body[0].targets[0]) is ast.Name):
        key_name = body[0].targets[0].id
        key = body[0].value
        body = body[1:]
    if not body or type(body[0]) is not ast.If or body[0].orelse:
        _fail("unsupported_shape:condition", body[0] if body else loop)
    branch = body[0]
    test = branch.test
    if (type(test) is not ast.Compare or len(test.ops) != 1
            or type(test.ops[0]) not in (ast.In, ast.NotIn)
            or type(test.comparators[0]) is not ast.Name):
        _fail("unsupported_shape:condition", branch)
    seen = test.comparators[0].id
    used = test.left
    if key_name is not None:
        if type(used) is not ast.Name or used.id != key_name:
            _fail("unsupported_shape:condition_key", branch)
    else:
        key = used
    if record in (seen, key_name) or (position is not None
                                      and position.id in (record, seen, key_name)):
        _fail("unsupported_shape:name_reuse", loop)
    fields = _fields(key, record)
    if type(test.ops[0]) is ast.In:
        if len(branch.body) != 1 or type(branch.body[0]) is not ast.Continue:
            _fail("unsupported_shape:condition_branch", branch)
        insert, append = _guarded(body[1:], seen, used, record)
    else:
        if len(body) != 1:
            _fail("unsupported_shape:unexpected_statement", body[1])
        insert, append = _guarded(branch.body, seen, used, record)
    names = [record] + ([position.id] if position is not None else [])
    _frame(tree, function, loop, seen, append.func.value.id, insert,
           names + ([key_name] if key_name is not None else []))

    spans = _Spans(text)
    mentions = [("record", "record", record_node)]
    if position is not None:
        mentions.append(("position", "position", position))
    mentions.append(("key", "key", key))
    mentions.extend(("field:%d" % i, "field", f) for i, f in enumerate(fields))
    mentions += [("condition", "condition", test), ("insert_key", "insert_key", insert),
                 ("append_record", "append_record", append)]
    relations = []
    for i, f in enumerate(fields):
        relations.append(("record", "field:%d" % i, "provides", f))
    for i, f in enumerate(fields):
        relations.append(("key", "field:%d" % i, "component_%d" % i, f))
    relations += [("key", "condition", "tested_by", test),
                  ("key", "insert_key", "stored_by", insert),
                  ("record", "append_record", "emitted_by", append),
                  ("condition", "insert_key", "guards", insert),
                  ("condition", "append_record", "guards", append)]
    bindings = [{"head": m, "tail": kind, "relation": "type", "span": spans(node)}
                for m, kind, node in mentions]
    bindings += [{"head": h, "tail": t, "relation": r, "span": spans(node)}
                 for h, t, r, node in relations]
    return bindings


def _answer(status, reason, reading=None):
    value = {"schema": RESPONSE, "status": status, "reason": reason, "reader": IDENTITY}
    if reading is not None:
        value["reading"] = reading
    return value


def respond(request):
    """One request dictionary in, one response dictionary out. Never raises."""
    if type(request) is not dict or request.get("schema") != REQUEST:
        return _answer("invalid_request", "request_schema")
    region, task, accept = request.get("region"), request.get("task"), request.get("accept_readers")
    if (type(region) is not dict or not isinstance(region.get("source"), str)
            or not region["source"] or not isinstance(region.get("text"), str)
            or len(region["text"]) > MAX_TEXT or "\0" in region["text"]
            or not isinstance(task, str)
            or (accept is not None and (type(accept) is not list
                                        or not all(isinstance(a, str) for a in accept)))):
        return _answer("invalid_request", "request_fields")
    if accept is not None and VERSION not in accept:
        return _answer("incompatible", "reader_version")
    if task != TASK:
        return _answer("unsupported_task", "task_not_read:" + task[:64])
    try:
        bindings = extract(region["text"])
    except Unsupported as exc:
        return _answer("unavailable", str(exc))
    except RecursionError:
        return _answer("unavailable", "parse_failed")
    return _answer("proposed", "ast_rule", {"source": region["source"], "bindings": bindings,
                                            "alternatives": [], "unresolved": []})


class AstBaselineReader:
    """In-process provider. Every answer passes the core's contract validator."""

    provider = PROVIDER
    version = VERSION

    def read(self, region, accept=None):
        from core.orchestration.reader import check_response
        request = {"schema": REQUEST, "task": region.task,
                   "region": {"source": region.source, "text": region.text,
                              "start": 0, "end": len(region.text)},
                   "context": {}, "accept_readers": None if accept is None else list(accept)}
        return check_response(respond(request), region, accept, self.provider)


def main():
    try:
        request = json.loads(sys.stdin.buffer.read(MAX_TEXT * 12 + 4096).decode("utf-8"))
    except (UnicodeError, ValueError):
        request = None
    sys.stdout.write(json.dumps(respond(request), sort_keys=True))


if __name__ == "__main__":
    main()
