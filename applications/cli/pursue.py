# SPDX-License-Identifier: MIT
"""Follow one goal, one step per call: answer, ask the one missing question, wait or stop.

  python -B applications/cli/v3.py pursue --world W --question Dan Fred --budget 2 [--source S]

``ask`` and ``draft`` say what the stored graph allows. The planner of M0 chooses between
finishing, asking and stopping within the budget. Asking a person is the only skill, and it
costs one unit. Nothing here answers a question, confirms a relation or teaches a rule.

The goal is one ``decision`` record in the world journal, with a new revision for each step
that changes it. The step is stored before it is printed. A repeated call finds the same
outcome, writes nothing and spends nothing, so a stop at any point never charges one open
question twice.
"""
from __future__ import annotations

import json

from adapters.readers.world_bridge import relations
from core.orchestration.composition import rules
from core.orchestration.model import Skill, View
from core.orchestration.planning import decide
from core.orchestration.world import Key, digest
from .draft import draft

SCHEMA = "novoxpert.pursuit/1"
STORE = "pursuit"
GOAL = "supported_answer"
ASK = Skill("ask-person/1", frozenset({"one_rule_missing", "question_not_open"}), frozenset({GOAL}),
            "ask", "person", 1)
NEW = {"status": None, "reason": None, "asked": None, "open": [], "answer": None, "rests_on": None,
       "fallen": None, "spent": 0}
# What makes one outcome differ from another. The budget and the messages do not.
OUTCOME = ("status", "reason", "asked", "open", "answer", "rests_on")


def _plan(answered, drafted, already_open, budget):
    """(status, reason, units) of the next step, from the existing planner."""
    facts, disputed = set(), set()
    if answered["status"] == "answered":
        facts.add(GOAL)
    elif answered["status"] == "conflict":
        disputed.add(GOAL)
    elif drafted["status"] == "drafted":
        facts.add("one_rule_missing")
    if not already_open:
        facts.add("question_not_open")
    plan = decide(View(frozenset(facts), frozenset({GOAL}), frozenset({ASK.capability}), frozenset({ASK.name}),
                       budget, disputed=frozenset(disputed)), [ASK])
    if plan.status == "complete":
        return "done", None, 0
    if plan.status == "ready":
        return "asked", None, plan.cost
    if plan.status == "insufficient_budget":
        return "stopped", "budget_spent", 0
    if disputed:
        return "stopped", "conflict", 0
    return ("waiting", None, 0) if already_open else ("stopped", drafted["reason"], 0)


def _lost(rests_on, world, owner, scope, live_relations):
    """The relations and rules of an earlier answer that the graph no longer offers."""
    table = rules(world, owner, scope)
    return ([r[:3] for r in rests_on["relations"] if tuple(r) not in live_relations]
            + [r for r in rests_on["rules"] if r[2] not in table.get(tuple(r[:2]), {})])


def pursue(world, owner, scope, request, answered):
    """Take one step. ``answered`` is what ``ask`` says about the same question."""
    source, budget = request.get("source"), request["budget"]
    record = digest([scope, *request["question"], source])[:32]
    records = {r["key"]: r for r in world.project(owner, scope)["records"]}
    last, revision = next(((r["payload"], r["revision"]) for r in records.values()
                           if r["origin"] == STORE and json.loads(r["key"])[3] == record), (NEW, 0))
    out = {"ok": True, "question": request["question"], "source": source, "budget": budget}
    if budget < last["spent"]:                              # Nothing is planned and nothing changes.
        return dict(out, status="stopped", reason="budget_spent", spent=last["spent"])

    # A question stays open until a rule for its pair is stored.
    table = rules(world, owner, scope)
    still_open = [pair for pair in last["open"] if tuple(pair) not in table]
    drafted = draft(world, owner, scope, request, [tuple(p) for p in still_open])
    changed = dict(out, ok=False, status="refused", reason="goal_changed_meanwhile", spent=last["spent"])
    if answered["status"] in ("missing", "held") and drafted["status"] not in ("drafted", "no_single_rule"):
        return changed                                      # The graph moved between the two readings.
    pair = drafted.get("missing_rule")
    status, reason, units = _plan(answered, drafted, pair in still_open, budget - last["spent"])
    now = dict(NEW, status=status, reason=reason, asked=pair, open=still_open, spent=last["spent"] + units)
    if status == "asked":
        now["open"] = [*still_open, pair]
    if status == "done":
        now.update(answer=answered["relation"], rests_on={
            "relations": [[*f["relation"], f["source"]] for f in answered["facts"]],
            "rules": [r["rule"] for r in answered["rules"]]})

    if status == "waiting" and last["status"] == "asked" and last["asked"] == pair and last["open"] == still_open:
        kept = last                                         # Asked before. Only the word differs.
    elif all(now[k] == last[k] for k in OUTCOME):
        kept = last
    else:
        live = {(*e[:3], records[e[3]]["payload"].get("source")) for e in relations(world, owner, scope)
                if e[3] in records}
        fallen = last["fallen"]
        if last["answer"] is not None:
            fallen = {"relation": last["answer"], "lost": _lost(last["rests_on"], world, owner, scope, live)}
        kept = dict(now, schema=SCHEMA, question=request["question"], source=source, budget=budget,
                    fallen=_still_told(fallen, now, last))
        # The revision after the one that was read. A call that came in between holds it already.
        stored = world.admit(Key(owner, STORE, SCHEMA, record, revision + 1), "decision", scope, kept,
                             {"provider": "local-planner"}, "proposed")
        if stored.outcome == "conflict":                    # Another call took a different step meanwhile.
            return changed
    out.update(status=status, spent=kept["spent"], **_told(kept))
    if status == "done":
        return dict(out, relation=answered["relation"], facts=answered["facts"], rules=answered["rules"],
                    **{k: answered[k] for k in ("held", "held_disagrees", "search_limit") if k in answered})
    if status in ("asked", "waiting"):
        return {**drafted, **out}
    out["reason"] = reason
    return dict(out, **{k: drafted[k] for k in ("missing_rule", "missing_rules", "held", "search_limit") if k in drafted})


def _still_told(fallen, now, last):
    """Keep an earlier answer in the record while it says something that the new one does not."""
    if fallen is None or now["answer"] is None:
        return fallen
    if now["answer"] != fallen["relation"]:
        return fallen
    return fallen if last["answer"] is not None and fallen["lost"] else None


def _told(kept):
    fallen = kept["fallen"]
    if fallen is None:
        return {}
    if kept["answer"] is None:
        return {"no_longer_supported": fallen}
    if kept["answer"] != fallen["relation"]:
        return {"answer_changed": {"old": fallen["relation"], "new": kept["answer"], "lost": fallen["lost"]}}
    return {"support_changed": {"lost": fallen["lost"]}}
