# SPDX-License-Identifier: MIT
"""Invented in-memory catalogue previews. No network, file imports or model calls."""
from __future__ import annotations

from dataclasses import dataclass

from agents.orchestrator.dispatch import Binding, dispatch
from core.orchestration.evidence import LocalHistory
from core.orchestration.model import Route, Skill, View
from core.orchestration.planning import decide, search

F = frozenset
GOAL = F({"verified"})
GRANTS = F({"read", "format", "judge"})
CHECK = "catalogue-v1"


@dataclass(frozen=True)
class Job:
    text: str
    schema: str | None = None
    dictionary: str | None = None
    draft: str | None = None


def judge(job, answer):
    # Compare the staged output independently of the formatter's success claim.
    role = job.schema or job.dictionary
    if role == "identifier":
        expected = job.text
    elif role == "quantity":
        expected = job.text.lstrip("0") or "0"
    else:
        return False
    return answer == "ok" and job.draft == expected


def registry(extra_reader=False):
    """An explicit local table of trusted functions. No remote registration."""
    def bind(name, needs, effect, capability, verifier, cost, worker, propose, verify):
        skill = Skill(name, F(needs), F({effect}), capability, verifier, cost, F({"private"}))
        return Binding(skill, worker, propose, verify)

    def digits(job, result):
        return result.isascii() and result.isdigit()

    bindings = [
        bind("read_schema", {"schema"}, "role_known", "read", "schema-v1", 1,
             "metadata", lambda j: j.schema, lambda j, r: r == j.schema),
        bind("compact", {"role_known", "digits"}, "draft", "format", "digits-v1", 1,
             "numeric", lambda j: str(int(j.text)), digits),
        bind("preserve", {"role_known", "digits"}, "draft", "format", "digits-v1", 2,
             "verbatim", lambda j: j.text, digits),
        bind("check", {"draft"}, "verified", "judge", CHECK, 1,
             "reviewer", lambda j: "ok", judge),
    ]
    if extra_reader:
        bindings.append(bind("read_dictionary", {"dictionary"}, "role_known", "read",
                             "dictionary-v1", 1, "dictionary_reader",
                             lambda j: j.dictionary, lambda j, r: r == j.dictionary))
    return {b.skill.name: b for b in bindings}


def fixed(facts, goals, skills, limit):
    """A fixed route with identical access to permissions, evidence and checking."""
    names = {s.name for s in skills}
    path = []
    if "role_known" not in facts:
        if "schema" not in facts:
            return Route(None, 0)
        path.append("read_schema")
    if "draft" not in facts:
        path.append("compact" if "compact" in names else "preserve")
    path.append("check")
    return Route(tuple(path) if set(path) <= names else None, 0)


def preview(text, schema, history, *, dictionary=None, extra_reader=False, budget=8,
            grants=GRANTS, revoke=False, solver=search, limit=128, recorder=None):
    """Run one task. An optional recorder journals each receipt before it is applied."""
    if not (text.isascii() and text.isdigit() and 1 <= len(text) <= 8):
        raise ValueError("Expected one to eight ASCII digits")
    if any(x not in (None, "identifier", "quantity") for x in (schema, dictionary)):
        raise ValueError("Unsupported field role")
    if schema is not None and dictionary is not None:
        raise ValueError("Use one metadata source per trial")
    bindings = registry(extra_reader)
    skills = tuple(b.skill for b in bindings.values())
    facts = {"digits", "private"}
    if schema:
        facts.add("schema")
    if dictionary:
        facts.add("dictionary")
    trace = []
    units = expanded = 0
    role = maker = draft = None

    def scope():
        leading = len(text) > 1 and text.startswith("0")
        return f"{role}/leading_zero={leading}"

    def view():
        return View(F(facts), GOAL, grants, F(bindings), budget - units, len(trace),
                    excluded=history.excluded(scope(), CHECK) if role else F())

    def finish(status, gaps=()):
        return {"status": status, "units": units, "expanded": expanded,
                "preview": draft if status == "verified" else None,
                "gaps": list(gaps), "trace": trace}

    # Work is charged even when a check rejects a draft. Never re-enter indefinitely.
    while len(trace) < 16:
        decision = decide(view(), skills, solver=solver, limit=limit, project_edges=solver is not fixed)
        expanded += decision.expanded
        if decision.status == "complete":
            return finish("verified")
        if decision.status != "ready":
            status = decision.status
            if status == "blocked" and "missing:schema" in decision.gaps:
                status = "ask_for_role"
            return finish(status, decision.gaps)
        first = decision.steps[0].skill
        event = {"revision": decision.view.revision, "skill": first.name,
                 "worker": bindings[first.name].worker_id, "verifier": first.verifier,
                 "expected": sorted(first.produces), "excluded": sorted(decision.view.excluded),
                 "proposed_plan": [{"skill": s.skill.name, "after": list(s.depends_on)}
                                   for s in decision.steps]}
        receipt = dispatch(decision, view, bindings, Job(text, schema, dictionary, draft))
        units += receipt.charged
        event.update(outcome=receipt.status, charged=receipt.charged)
        trace.append(event)
        objection = receipt.status == "rejected" and first.name == "check" and maker
        if recorder is not None:
            recorder(len(trace) - 1, first, event["worker"], receipt,
                     scope() if role else None, maker if objection else None)
        if objection:
            history.observe_failure(maker, scope(), first.verifier)
            facts.discard("draft")
            draft = maker = None
            continue
        if receipt.status != "confirmed":
            return finish(receipt.status)
        facts.update(receipt.confirmed)
        if "role_known" in receipt.confirmed:
            role = receipt.value
            if revoke:
                grants = grants - {"format"}
        if "draft" in receipt.confirmed:
            maker = first.name
            draft = receipt.value
    return finish("turn_limit")


def suite(solver=search):
    history = LocalHistory()

    def run(value="042", role="identifier", *, memory=None, **options):
        return preview(value, role, memory if memory is not None else LocalHistory(),
                       solver=solver, **options)

    return {
        "first_objection": run("007", memory=history),
        "new_id_cold": run(),
        "new_id_warm": run(memory=history),
        "new_quantity": run(role="quantity", memory=history),
        "missing_role": run(role=None),
        "no_judge": run(grants=GRANTS - {"judge"}),
        "revoked": run(revoke=True),
        "budget": run(budget=2),
        "no_reader": run(role=None, dictionary="quantity"),
        "new_reader": run(role=None, dictionary="quantity", extra_reader=True),
    }


def summary(rows):
    return {name: {"status": row["status"], "units": row["units"], "preview": row["preview"],
                   "steps": [e["skill"] for e in row["trace"]]} for name, row in rows.items()}
