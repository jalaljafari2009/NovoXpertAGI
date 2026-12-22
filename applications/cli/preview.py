# SPDX-License-Identifier: MIT
"""Preview a deduplication patch for invented deliveries (M3). Dry run by default.

The goal is a checked patch that suppresses a repeat delivery and keeps every
distinct intention. Candidate rules are data. Nothing is written to any project.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from difflib import unified_diff
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adapters.test_runners.fixture import indistinguishable, run_check
from agents.orchestrator.dispatch import Binding, dispatch
from core.orchestration.evidence import LocalHistory
from core.orchestration.model import Skill, View
from core.orchestration.planning import decide

F = frozenset
GOAL = F({"verified_patch"})
CHECK = "dedupe-behavior-v1"
GRANTS = F({"read", "draft", "test"})
REQUIRED = ("different-intents", "retry", "reused-key", "single")
# Candidate rules as data. The charge is the number of compared fields.
CANDIDATES = (
    {"id": "by-item", "fields": ("item",)},
    {"id": "by-key", "fields": ("delivery_key",)},
    {"id": "by-key-item", "fields": ("delivery_key", "item")},
)


@dataclass(frozen=True)
class Task:
    """Immutable task input. The evaluator's intentions are not part of it."""
    required: tuple[str, ...] = REQUIRED
    budget: int = 12


@dataclass(frozen=True)
class Job:
    task: Task
    draft: tuple[str, ...] | None = None


def patch_text(fields):
    before = json.dumps({"dedupe_on": []}, indent=2).splitlines()
    after = json.dumps({"dedupe_on": list(fields)}, indent=2).splitlines()
    return "\n".join(unified_diff(before, after, "a/inbox_policy.json",
                                  "b/inbox_policy.json", lineterm=""))


def registry(candidates=CANDIDATES, log=None):
    """Trusted local functions. Each draft worker only returns its own rule."""
    log = log if log is not None else []

    def check(job):
        text = json.dumps(run_check(job.draft, job.task.required).__dict__)
        log.append(json.loads(text))
        return text

    bindings = [Binding(Skill("read_cases", F({"task"}), F({"cases_known"}), "read",
                              "fixture-v1", 1), "case_reader",
                        lambda job: ",".join(sorted(job.task.required)),
                        lambda job, value: value == ",".join(sorted(job.task.required)))]
    for rule in candidates:
        fields = tuple(rule["fields"])
        bindings.append(Binding(
            Skill("draft:" + rule["id"], F({"cases_known"}), F({"patch_draft"}), "draft",
                  "fields-allowlist-v1", len(fields)), "drafter:" + rule["id"],
            lambda job, fields=fields: json.dumps(fields),
            lambda job, value, fields=fields: tuple(json.loads(value)) == fields))
    bindings.append(Binding(
        Skill("run_check", F({"patch_draft"}), GOAL, "test", CHECK, 2), "test_runner",
        check,
        lambda job, value: json.loads(value)["status"] == "pass"))
    return {b.skill.name: b for b in bindings}


def preview(task: Task, *, approve=False, history=None, grants=GRANTS,
            candidates=CANDIDATES, cancel=lambda: False, recorder=None):
    checks = []
    bindings = registry(candidates, checks)
    skills = tuple(b.skill for b in bindings.values())
    history = history if history is not None else LocalHistory()
    scope = "dedupe/" + ",".join(sorted(task.required))
    facts, trace, objections = {"task"}, [], []
    units, draft, maker, last_check = 0, None, None, None

    def view():
        # Cancellation changes the view, so a late result can never be applied.
        return View(F(facts), GOAL, F(grants), F(bindings), task.budget - units,
                    len(trace) + (10_000 if cancel() else 0),
                    excluded=history.excluded(scope, CHECK))

    def finish(status, decision=None, gaps=()):
        planned = [s.skill.name for s in decision.steps] if decision else []
        return {"status": status, "units": units, "budget": task.budget,
                "missing": sorted((GOAL | {"cases_known", "patch_draft"}) - facts),
                "planned": planned, "gaps": list(gaps),
                "workers": sorted(b.worker_id for b in bindings.values()
                                  if b.skill.capability in grants),
                "patch": patch_text(draft) if status == "verified" else None,
                "objections": objections, "last_check": last_check, "trace": trace}

    while len(trace) < 16:
        if cancel():
            return finish("cancelled")
        decision = decide(view(), skills)
        if decision.status == "complete":
            return finish("verified")
        if decision.status != "ready":
            return finish(decision.status, gaps=decision.gaps)
        if not approve:
            first = decision.steps[0].skill
            draft_rule = next((c["fields"] for c in candidates
                               if "draft:" + c["id"] in {s.skill.name for s in decision.steps}),
                              None)
            row = finish("dry_run", decision)
            row["first_patch"] = patch_text(draft_rule) if draft_rule else None
            row["next_worker"] = bindings[first.name].worker_id
            return row
        first = decision.steps[0].skill
        receipt = dispatch(decision, view, bindings, Job(task, draft))
        units += receipt.charged
        trace.append({"skill": first.name, "outcome": receipt.status,
                      "charged": receipt.charged})
        if first.name == "run_check" and checks:
            last_check = checks[-1]
        objection = receipt.status == "rejected" and first.name == "run_check" and maker
        if recorder is not None:
            recorder(len(trace) - 1, first, bindings[first.name].worker_id, receipt,
                     scope, maker if objection else None)
        if objection:
            history.observe_failure(maker, scope, CHECK)
            objections.append({"against": maker, "failures": last_check["failures"]})
            facts.discard("patch_draft")
            draft = maker = None
            continue
        if receipt.status != "confirmed":
            return finish("cancelled" if cancel() else receipt.status)
        facts.update(receipt.confirmed)
        pairs = indistinguishable(task.required) if first.name == "read_cases" else ()
        if pairs:
            # No rule over visible fields can satisfy both cases. Ask before drafting.
            return finish("ask_for_distinction", gaps=[
                f"indistinguishable:{a}|{b}" for a, b in pairs])
        if first.name.startswith("draft:"):
            draft, maker = tuple(json.loads(receipt.value)), first.name
    return finish("turn_limit")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approve", action="store_true",
                        help="Run the synthetic workers. Without it nothing is dispatched")
    parser.add_argument("--budget", type=int, default=12)
    parser.add_argument("--require-unstable", action="store_true",
                        help="Also require the unstable-key case")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    required = REQUIRED + (("unstable-key",) if args.require_unstable else ())
    row = preview(Task(tuple(sorted(required)), args.budget), approve=args.approve)
    if args.json:
        print(json.dumps(row, indent=2, sort_keys=True))
        return
    print(f"status   {row['status']}   units {row['units']} of {row['budget']}"
          "   invented data, nothing written")
    print("missing  " + (", ".join(row["missing"]) or "-"))
    print("workers  " + ", ".join(row["workers"]))
    if row["planned"]:
        print("planned  " + " -> ".join(row["planned"]))
    for step in row["trace"]:
        print(f"  {step['skill']:18} {step['outcome']:10} {step['charged']}")
    for item in row["objections"]:
        print(f"objection {item['against']}: lost an intention in {', '.join(item['failures'])}")
    if row["gaps"]:
        print("gaps     " + ", ".join(row["gaps"]))
    patch = row["patch"] or row.get("first_patch")
    if patch:
        print(patch)


if __name__ == "__main__":
    main()
