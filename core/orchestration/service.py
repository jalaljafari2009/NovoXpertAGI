# SPDX-License-Identifier: MIT
"""One local service for the three actions of design 3.0 (rehearsal slice).

Check My Fix: read the receipts through the ReaderPort, admit the reading as a
proposal, let the M0 planner choose one next observation, revalidate permission,
versions and budget at dispatch, store the observation in the world journal before
replanning, then compare observed state with each hypothesis.

The CLI (applications/cli/v3.py) and the editor worker call these functions. No
network, model service or teacher is contacted. Unsupported cases are returned to
the caller as explicit statuses.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
import json
import re

from agents.orchestrator.dispatch import Binding as WorkerBinding, dispatch
from .model import Skill, View
from .planning import decide
from .reader import Region
from .rehearsal import Message
from .world import Key, World, canonical, digest

VERSION = "novoxpert.service.v3-rehearsal/1"
MODES = {"fixture": "rehearsal", "ast-baseline": "baseline"}  # Never call these "real".
F = frozenset
GOAL = F({"balance_observed"})
INSPECT = Skill("inspect_balance", F({"order_read"}), GOAL, "inspect", "balance-inspector-v1", 1)
ASK_OWNER = Skill("ask_owner", F({"order_read"}), GOAL, "owner", "owner-statement-v1", 5)
# A teacher can supply a general contrast. It can never establish a private balance.
ASK_TEACHER = Skill("ask_teacher", F({"gap_stated"}), F({"rule_contrast"}), "teacher",
                    "teacher-reply-v1", 4)
SKILLS = (INSPECT, ASK_OWNER, ASK_TEACHER)
CONTRACTS = {"shop_local": "issuer_and_number", "global": "number_only"}
RIVALS = ("issuer_and_number", "number_only", "none")


def joint_versions(version_sets):
    """Intersect the applicable versions of every dependency on one route.

    Pairwise overlap is not enough: {1,2}, {2,3} and {1,3} share no common version.
    """
    sets = [frozenset(s) for s in version_sets]
    if not sets:
        return frozenset()
    common = sets[0]
    for item in sets[1:]:
        common &= item
    return common


def predict(initial, messages, implementation):
    """Balance predicted by one hypothesis about how repeats are identified."""
    seen, balance = set(), initial
    for m in messages:
        if implementation == "issuer_and_number":
            if m.issuer is None:
                return None  # Identity unknown: this hypothesis cannot predict.
            key = (m.issuer, m.number)
        elif implementation == "number_only":
            key = m.number
        else:
            key = object()
        if key not in seen:
            seen.add(key)
            balance -= m.amount
    return balance


def messages_from(reading):
    """Rebuild order messages from a reading. Ambiguous identity stays unknown."""
    by_head = {}
    for b in reading.bindings:
        if not re.fullmatch(r"msg:[0-9]+", b.head):
            return None  # Some other kind of reading, such as code or kinship text.
        by_head.setdefault(b.head, {})[b.relation] = b.tail
    disputed = {u.split(":", 1)[1] for u in reading.unresolved if u.startswith("issuer:")}
    out = []
    for head in sorted(by_head, key=lambda h: int(h.split(":")[1])):
        row = by_head[head]
        try:
            number, amount = int(row["order_number"]), int(row["amount"])
        except (KeyError, ValueError):
            return None
        issuer = None if head in disputed else row.get("issued_by")
        out.append(Message(issuer, number, amount, row.get("via_endpoint", "api")))
    return tuple(out)


@dataclass
class Check:
    """Inputs of one Check My Fix request. The evaluator's answer is never an input."""
    owner: str
    scope: str
    initial: int
    region: Region
    contract: str | None = "shop_local"  # None: contract revised away or withdrawn
    observed: int | None = None  # An independently observed balance, if any
    balance_reader: bool = True
    teacher_budget: int = 0
    execute: bool = False
    budget: int = 10
    route_versions: tuple = ()  # Applicable version sets of every route dependency


@dataclass
class Outcome:
    provider: str
    decision: str = "unresolved"
    reason: str = ""
    next: str | None = None
    reader: str | None = None
    expected: int | None = None
    observed: int | None = None
    hypotheses: dict = field(default_factory=dict)
    planned: list = field(default_factory=list)
    planned_cost: int = 0
    actions_executed: int = 0
    external_calls: int = 0
    external_writes: int = 0
    trace: list = field(default_factory=list)
    recorded: list = field(default_factory=list)

    @property
    def recorded_before_replan(self):
        """Every dispatch is followed by a journal write, or an explicit refusal of its
        reply, before the next plan."""
        pending = False
        for event in self.trace:
            if event == "dispatch":
                pending = True
            elif event in ("record", "refuse"):
                pending = False
            elif event == "plan" and pending:
                return False
        return not pending

    def as_dict(self):
        return {"version": VERSION, "mode": MODES.get(self.provider, "real"), "provider": self.provider, "reader": self.reader,
                "decision": self.decision, "reason": self.reason, "next": self.next,
                "expected": self.expected, "observed": self.observed,
                "hypotheses": self.hypotheses, "planned": self.planned,
                "planned_cost": self.planned_cost, "actions_executed": self.actions_executed,
                "external_calls": self.external_calls, "external_writes": self.external_writes,
                "recorded_before_replan": self.recorded_before_replan, "trace": self.trace,
                "offline": True}


def judge(out: Outcome, check: Check, messages):
    out.hypotheses = {name: predict(check.initial, messages, name) for name in RIVALS}
    if check.contract not in CONTRACTS:
        out.decision, out.reason, out.next = "blocked", "dependency_withdrawn:contract", "ask_owner"
        return
    out.expected = out.hypotheses[CONTRACTS[check.contract]]
    if out.expected is None:
        out.decision, out.reason, out.next = "unresolved", "identity_unknown:issuer", "ask_owner"
        return
    if out.observed is None:
        return
    if out.observed == out.expected:
        rivals = sorted(n for n, v in out.hypotheses.items()
                        if v == out.observed and n != CONTRACTS[check.contract])
        out.decision = "verified"
        out.reason = "matches_contract" + (";not_excluded:" + ",".join(rivals) if rivals else "")
        out.next = None
    elif out.observed in out.hypotheses.values():
        wrong = sorted(n for n, v in out.hypotheses.items() if v == out.observed)
        out.decision, out.reason, out.next = "rejected", "matches:" + ",".join(wrong), None
    else:
        out.decision, out.reason, out.next = "unresolved", "unexplained_observation", "ask_owner"


def check_my_fix(check: Check, reader, *, world: World | None = None,
                 permission=lambda: True, worker=None, accept=None) -> Outcome:
    """Run one bounded decision loop. At most one worker effect is dispatched.

    Without a world journal the observations go to a private in-memory journal
    that is closed when the call returns.
    """
    if world is not None:
        return _check(check, reader, world, permission, worker, accept)
    with World(":memory:") as scratch:
        return _check(check, reader, scratch, permission, worker, accept)


def _check(check, reader, world, permission, worker, accept):
    result = reader.read(check.region, accept)
    out = Outcome(result.provider, reader=result.reader)
    if not result.usable:
        out.decision, out.reason = "blocked", f"reader_{result.status}:{result.reason}"
        out.next = "abstain"
        return out
    reading_key = Key(check.owner, "reader:" + (result.reader or result.provider),
                      "novoxpert.reader.response/1", check.region.digest, 0)
    world.admit(reading_key, "observation", check.scope,
                {"source": check.region.source, "bindings": len(result.reading.bindings)},
                {"provider": result.provider, "reader": result.reader})
    messages = messages_from(result.reading)
    if messages is None:
        out.decision, out.reason, out.next = "unresolved", "reading_incomplete", "abstain"
        return out
    out.observed = check.observed
    judge(out, check, messages)
    if out.decision != "unresolved" or out.next == "ask_owner" or out.observed is not None:
        return out
    facts = {"order_read"}
    if check.route_versions and not joint_versions(check.route_versions):
        out.decision, out.reason, out.next = "blocked", "incompatible_versions", "abstain"
        return out

    def view(grant_inspect):
        grants = {"owner"} | ({"inspect"} if grant_inspect else set())
        available = {"ask_owner"} | ({"inspect_balance"} if check.balance_reader else set())
        if check.teacher_budget > 0:
            grants.add("teacher")
            available.add("ask_teacher")
        return View(F(facts), GOAL, F(grants), F(available), check.budget - out.actions_executed,
                    len(out.recorded))

    granted = permission()
    out.trace.append("plan")
    decision = decide(view(granted), SKILLS)
    if decision.status != "ready":
        out.decision, out.reason, out.next = "unresolved", "no_route:" + ",".join(decision.gaps), "abstain"
        return out
    out.planned = [s.skill.name for s in decision.steps]
    out.planned_cost = decision.cost
    first = decision.steps[0].skill
    out.next = first.name
    if not check.execute or first is not INSPECT or worker is None:
        return out
    bindings = {INSPECT.name: WorkerBinding(
        INSPECT, "balance-inspector", lambda job: str(int(worker())),
        lambda job, value: value.lstrip("-").isdigit())}
    out.trace.append("supervise")
    # The supervisor rebuilds the live view immediately before dispatch.
    receipt = dispatch(decision, lambda: view(permission()), bindings, check.region.digest)
    if receipt.charged:
        out.actions_executed += 1
        out.trace.append("dispatch")
    if receipt.status != "confirmed":
        if receipt.charged and receipt.status in ("stale", "rejected"):
            out.trace.append("refuse")  # A reply arrived, was dropped and is never journaled.
        out.decision, out.reason = "blocked", "dispatch_" + receipt.status
        out.next = "ask_owner" if receipt.status == "stale" else "abstain"
        return out
    observed = int(receipt.value)
    key = Key(check.owner, "local-worker:balance-inspector", "novoxpert.world.v1",
              check.scope + "/balance/" + check.region.digest[:16], len(out.recorded) + 1)
    world.admit(key, "observation", check.scope, {"balance": observed},
                {"provider": "local-worker", "verifier": INSPECT.verifier}, "supported")
    out.recorded.append(key.text)
    out.trace.append("record")
    facts.update(receipt.confirmed)
    out.trace.append("plan")
    if decide(view(permission()), SKILLS).status != "complete":
        out.decision, out.reason = "unresolved", "goal_not_reached"
        return out
    out.observed = observed
    judge(out, check, messages)
    return out


# Remember This -------------------------------------------------------------
LESSON_FIELDS = ("condition", "effect", "contrast", "exception", "applies_to")


def propose_lesson(world: World, owner, lineage, revision, lesson, provenance):
    """Store a typed lesson as a proposal in the world journal, never in reminders."""
    if type(lesson) is not dict or set(lesson) != set(LESSON_FIELDS):
        raise ValueError("A lesson has exactly a condition, effect, verified contrast, "
                         "exception and applicable versions")
    if not all(isinstance(lesson[k], str) and lesson[k].strip() for k in LESSON_FIELDS[:4]):
        raise ValueError("Lesson text fields must be nonempty")
    if (type(lesson["applies_to"]) is not list or not lesson["applies_to"]
            or not all(type(v) is int for v in lesson["applies_to"])):
        raise ValueError("A lesson lists its applicable integer versions")
    key = Key(owner, "owner-lesson", "novoxpert.lesson/1", lineage, revision)
    return key, world.admit(key, "lesson", "lessons", lesson, dict(provenance))


def contract_in_world(world: World, owner):
    """The active namespace contract, or None when revised away or withdrawn."""
    for item in world.project(owner, "namespace-contract")["records"]:
        value = item["payload"].get("numbers")
        if value in CONTRACTS:
            return value
    return None


# Continue Elsewhere ---------------------------------------------------------
HANDOFF_FIELDS = ("goal", "last_change", "verified_facts", "unresolved", "next_check")
PRIVATE_FIELDS = ("owner", "receipts_text", "store_path", "reader_fingerprint")


def handoff_preview(outcome: Outcome, check: Check, goal, last_change):
    """Exact bytes of a portable handoff, and the fields deliberately excluded."""
    facts = []
    if outcome.observed is not None:
        facts.append(f"observed balance {outcome.observed} (independent inspector)")
    if outcome.decision in ("verified", "rejected"):
        facts.append(f"decision {outcome.decision}: {outcome.reason}")
    body = {"format": "novoxpert.handoff/1", "goal": goal, "last_change": last_change,
            "verified_facts": facts,
            "unresolved": [] if outcome.decision in ("verified", "rejected")
            else [outcome.reason or "single debit not yet observed"],
            "next_check": outcome.next, "provider": outcome.provider}
    data = (canonical(body) + "\n").encode("utf-8")
    return data, list(PRIVATE_FIELDS)


def approval_for(data: bytes, destination: str):
    """The digest binds the destination too, so relabelling it names no consent."""
    return (destination, digest([destination, sha256(data).hexdigest()]))


def export(data: bytes, destination: str, approval):
    """Return the approved bytes for a local write, or None. Nothing is transmitted."""
    if approval != approval_for(data, destination):
        return None
    return bytes(data)


def summary_json(outcome: Outcome) -> str:
    return json.dumps(outcome.as_dict(), sort_keys=True)
