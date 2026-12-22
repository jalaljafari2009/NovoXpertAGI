# SPDX-License-Identifier: MIT
"""Review two in-memory snapshots. Project code and saved instructions never run."""
from __future__ import annotations

import ast
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
import json
import warnings

from agents.orchestrator.dispatch import Binding, dispatch
from core.orchestration.model import Skill, View
from core.orchestration.planning import decide

MAX_BYTES = 200 * 1024
MAX_LINES = 10_000
MAX_FINDINGS = 8
MESSAGES = {
    "inclusive": ("boundary", "A comparison now includes equality.",
                  "Try the exact boundary and a value on either side. Should equality match?"),
    "exclusive": ("boundary", "A comparison now excludes equality.",
                  "Try the exact boundary and a value on either side. Should equality match?"),
    "removed_test": ("removed_test", "A test disappeared or changed its name.",
                     "Locate its replacement and confirm that it covers the original case."),
    "skipped_test": ("skipped_test", "A test gained a skip or expected-failure marker.",
                     "Check whether the test still runs and can fail for the original bug."),
    "fewer_assertions": ("fewer_assertions", "A scope now contains fewer assertions.",
                         "Check that the original expectation is still enforced."),
    "weak_assertion": ("weak_assertion", "An assertion now checks a literal true value.",
                       "Make the assertion depend on the actual outcome."),
    "syntax": ("syntax", "The current Python buffer could not be parsed.",
               "Check this line and confirm that the interpreter supports the syntax."),
    "change": ("change", "The selected file changed.",
               "Compare the observable result before and after on one typical case and one edge case."),
}
NO_TESTS = "No tests were run. Runtime behavior remains unverified."
LIMIT = "Input exceeds the local analysis limit. Review a smaller change."
AST_GAPS = {
    "old": "The baseline could not be parsed. Python comparisons are unavailable.",
    "new": "The current buffer could not be parsed. Python comparisons are unavailable.",
    "limit": LIMIT,
    "truncated": "Only the first eight findings are shown.",
}


@dataclass(frozen=True)
class Snapshot:
    old: tuple[str, ...]
    new: tuple[str, ...]
    saved: bool


def _compare(job):
    """Trim common ends before applying a bounded line comparison."""
    old, new = job.old, job.new
    common = min(len(old), len(new))
    start = end = 0
    while start < common and old[start] == new[start]:
        start += 1
    while end < common - start and old[-1-end] == new[-1-end]:
        end += 1
    old = old[start:len(old)-end]
    new = new[start:len(new)-end]
    # Count the whole middle as replaced if pairwise matching would be expensive.
    limited = len(old) * len(new) > 1_000_000
    matches = 0
    if not limited:
        matcher = SequenceMatcher(None, old, new, autojunk=False)
        matches = sum(block.size for block in matcher.get_matching_blocks())
    return json.dumps([len(new) - matches, len(old) - matches, start + 1, limited])


def _valid_counts(job, result):
    added, removed, anchor, limited = json.loads(result)
    return (0 <= added <= len(job.new) and 0 <= removed <= len(job.old)
            and len(job.new) - added == len(job.old) - removed
            and 1 <= anchor <= min(len(job.old), len(job.new)) + 1
            and type(limited) is bool)


def _name(node):
    if isinstance(node, ast.Call):
        node = node.func
    return getattr(node, "attr", getattr(node, "id", ""))


def _profile(lines):
    """Keep identifiers inside this comparison. Only fixed codes and lines may leave."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse("".join(lines))
    tests, skipped, assertions, trivials, comparisons = {}, {}, Counter(), {}, defaultdict(list)
    pending = [(tree, ())]
    while pending:
        node, scope = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            scope += (node.name,)
            if node.name.startswith("test") and not isinstance(node, ast.ClassDef):
                tests[scope] = node.lineno
                if any(_name(d) in {"skip", "skipif", "skipIf", "skipUnless", "xfail",
                                    "expectedFailure"} for d in node.decorator_list):
                    skipped[scope] = node.lineno
        if isinstance(node, ast.Assert):
            assertions[scope] += 1
            if isinstance(node.test, ast.Constant) and node.test.value is True:
                trivials[scope] = node.lineno
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr.startswith("assert"):
                assertions[scope] += 1
            elif node.func.attr in {"skip", "skipTest", "xfail"} and scope in tests:
                skipped[scope] = node.lineno
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            op = node.ops[0]
            values = (node.left, node.comparators[0])
            if (isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE))
                    and all(isinstance(v, (ast.Name, ast.Constant)) for v in values)):
                key = (scope, isinstance(op, (ast.Lt, ast.LtE)), *(ast.dump(v) for v in values))
                comparisons[key].append((isinstance(op, (ast.LtE, ast.GtE)), node.lineno))
        pending.extend((child, scope) for child in ast.iter_child_nodes(node))
    return tests, skipped, assertions, trivials, comparisons


def _inspect(job):
    try:
        try:
            tests, skips, counts, truths, comparisons = _profile(job.new)
        except SyntaxError as exc:
            return json.dumps(["new", [["syntax", max(1, min(exc.lineno or 1, len(job.new)))]]])
        old_tests, old_skips, old_counts, old_truths, old_comparisons = _profile(job.old)
    except SyntaxError:
        return json.dumps(["old", []])
    except (RecursionError, ValueError, OverflowError, MemoryError):
        return json.dumps(["limit", []])

    findings = []
    for key, values in comparisons.items():
        before = old_comparisons.get(key, [])
        # Do not guess which occurrence moved when a scope has duplicate comparisons.
        if len(before) == len(values) == 1 and before[0][0] != values[0][0]:
            findings.append(("inclusive" if values[0][0] else "exclusive", values[0][1]))
    for scope in old_tests.keys() - tests.keys():
        findings.append(("removed_test", min(old_tests[scope], max(1, len(job.new)))))
    for scope in skips.keys() - old_skips.keys():
        findings.append(("skipped_test", skips[scope]))
    for scope in truths.keys() - old_truths.keys():
        findings.append(("weak_assertion", truths[scope]))
    for scope in old_counts:
        if counts[scope] < old_counts[scope] and (not scope or scope in tests):
            findings.append(("fewer_assertions", tests.get(scope, 1)))
    findings.sort(key=lambda item: (item[1], item[0]))
    flag = "truncated" if len(findings) > MAX_FINDINGS else ""
    return json.dumps([flag, findings[:MAX_FINDINGS]])


def _valid_findings(job, result):
    flag, pairs = json.loads(result)
    return (flag in ("", *AST_GAPS) and len(pairs) <= MAX_FINDINGS
            and all(code in MESSAGES and type(line) is int and 1 <= line <= max(1, len(job.new))
                    for code, line in pairs))


def _bind(name, needs, effect, propose, verify):
    skill = Skill(name, frozenset(needs), frozenset({effect}), "local", name + ".v1", 1)
    return Binding(skill, "editor", propose, verify)


def _finding(code, line):
    kind, message, check = MESSAGES[code]
    return {"kind": kind, "line": line, "message": message, "check": check}


def review(before: str, after: str, language: str, reminders: list[str]) -> dict:
    """Plan a static review. Receipts verify report shape, never application behavior."""
    out = dict(status="incomplete", added=0, removed=0, findings=[], gaps=[NO_TESTS], route=[])
    if any(len(s) > MAX_BYTES or len(s.encode("utf-8")) > MAX_BYTES
           or s.count("\n") > MAX_LINES or "\x00" in s for s in (before, after)):
        out["gaps"].append(LIMIT)
        return out

    def lines(source):
        return tuple(source.replace("\r\n", "\n").replace("\r", "\n").splitlines(True))

    job = Snapshot(lines(before), lines(after), bool(reminders))
    if max(len(job.old), len(job.new)) > MAX_LINES:
        out["gaps"].append(LIMIT)
        return out
    changed = job.old != job.new
    python = language.lower() == "python"
    steps = [
        _bind("recall_checks", {"saved"}, "context", lambda _: "pending",
              lambda j, value: j.saved and value == "pending"),
        _bind("compare_lines", {"context"}, "counted", _compare, _valid_counts),
        _bind("inspect_python", {"python", "counted"}, "inspected", _inspect, _valid_findings),
    ]
    bindings = {b.skill.name: b for b in steps}
    facts = {"saved" if job.saved else "context"}
    goals = {"counted"}
    if python and changed:
        facts.add("python")
        goals.add("inspected")

    def view():
        return View(frozenset(facts), frozenset(goals), frozenset({"local"}),
                    frozenset(bindings), len(steps) - len(out["route"]), len(out["route"]))

    first = 1
    limited = False
    while True:
        decision = decide(view(), [b.skill for b in steps])
        if decision.status == "complete":
            break
        receipt = dispatch(decision, view, bindings, job)
        if receipt.status != "confirmed":
            out["gaps"].append("A local review step could not be confirmed.")
            return out
        name = decision.steps[0].skill.name
        out["route"].append(name)
        facts.update(receipt.confirmed)
        if name == "recall_checks":
            out["gaps"].append("Recheck the saved expectations. They are unverified reminders.")
        elif name == "compare_lines":
            out["added"], out["removed"], first, limited = json.loads(receipt.value)
            if limited:
                out["gaps"].append("Large change. Counts include the entire replaced block.")
        elif name == "inspect_python":
            flag, pairs = json.loads(receipt.value)
            out["findings"] = [_finding(code, line) for code, line in pairs]
            if flag:
                out["gaps"].append(AST_GAPS[flag])
                limited = True
    if changed and not python:
        out["gaps"].append("Only line changes were inspected for this language.")
    if changed and not out["findings"]:
        out["findings"].append(_finding("change", max(1, min(first, len(job.new)))))
    if not limited:
        out["status"] = "reviewed" if changed else "unchanged"
    return out
