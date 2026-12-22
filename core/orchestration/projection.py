# SPDX-License-Identifier: MIT
"""Resolve owner-scoped observations into a planning view with provenance (M2).

The full rebuild is the correctness oracle. Nothing here is incremental yet.
A prediction, an imported endorsement or an unchecked report is kept for
inspection but never satisfies a precondition.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .model import Decision, Skill, View
from .planning import project, unavailable

KINDS = frozenset({"observed", "predicted", "imported"})
RELATIONS = frozenset({"supports", "opposes"})


def _text(value, label, optional=False):
    if optional and value is None:
        return
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Invalid {label}")


@dataclass(frozen=True)
class Observation:
    event_id: str
    owner_scope: str
    subject: str
    relation: str
    kind: str
    source: str
    check: str | None
    revision: int
    supersedes: str | None = None

    def __post_init__(self):
        for label in ("event_id", "owner_scope", "subject", "source"):
            _text(getattr(self, label), label)
        _text(self.check, "check", optional=True)
        _text(self.supersedes, "supersedes", optional=True)
        if self.relation not in RELATIONS or self.kind not in KINDS:
            raise ValueError("Unknown relation or kind")
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError("Revision must be a nonnegative integer")


@dataclass(frozen=True)
class Policy:
    """Set by the local owner. Grants never arrive through observations."""
    owner_scope: str
    goals: frozenset[str]
    grants: frozenset[str]
    budget: int


@dataclass(frozen=True)
class Resolved:
    facts: frozenset[str]
    disputed: frozenset[str]
    refuted: frozenset[str]
    support: dict  # fact -> supporting event IDs
    disputes: dict  # fact -> supporting then opposing event IDs
    ignored: tuple[tuple[str, str], ...]  # (event ID, reason)
    revision: int


@dataclass(frozen=True)
class Projection:
    view: View
    resolved: Resolved
    producers: dict  # fact -> skill IDs that predict it
    dependents: dict  # fact -> skill IDs that need it


def resolve(observations, owner_scope, at_revision=None) -> Resolved:
    rows = [o for o in observations if o.owner_scope == owner_scope
            and (at_revision is None or o.revision <= at_revision)]
    if len({o.event_id for o in rows}) != len(rows):
        raise ValueError("Duplicate event ID")
    superseded = {o.supersedes for o in rows if o.supersedes}
    pro, con, ignored = defaultdict(list), defaultdict(list), []
    for row in sorted(rows, key=lambda o: (o.revision, o.event_id)):
        if row.event_id in superseded:
            ignored.append((row.event_id, "superseded"))
        elif row.kind != "observed":
            ignored.append((row.event_id, "unverified:" + row.kind))
        elif row.check is None:
            ignored.append((row.event_id, "unchecked"))
        else:
            (pro if row.relation == "supports" else con)[row.subject].append(row.event_id)
    facts = frozenset(s for s in pro if s not in con)
    disputed = frozenset(s for s in pro if s in con)
    return Resolved(
        facts, disputed, frozenset(con) - disputed,
        {s: tuple(pro[s]) for s in sorted(facts)},
        {s: tuple(pro[s] + con[s]) for s in sorted(disputed)},
        tuple(sorted(ignored)), max((o.revision for o in rows), default=0))


def project_view(observations, skills, available, policy: Policy, *,
                 excluded=frozenset(), at_revision=None) -> Projection:
    """Build the view for one task revision and index producers and dependents."""
    resolved = resolve(observations, policy.owner_scope, at_revision)
    skills = tuple(skills)
    names = {s.name for s in skills}
    view = View(resolved.facts, frozenset(policy.goals), frozenset(policy.grants),
                frozenset(available) & names, policy.budget, resolved.revision,
                resolved.disputed, frozenset(excluded))
    producers, dependents = defaultdict(set), defaultdict(set)
    for skill in skills:
        for fact in skill.produces:
            producers[fact].add(skill.name)
        for fact in skill.needs:
            dependents[fact].add(skill.name)
    return Projection(view, resolved,
                      {k: tuple(sorted(v)) for k, v in sorted(producers.items())},
                      {k: tuple(sorted(v)) for k, v in sorted(dependents.items())})


def _reachable(view, skills):
    state, changed = set(view.facts), True
    while changed:
        changed = False
        for skill in skills:
            if skill.needs <= state and not skill.produces <= state:
                state |= skill.produces
                changed = True
    return state


def explain(projection: Projection, skills, decision: Decision) -> dict:
    """Justify each selected step and give one reason for every other skill."""
    view, resolved = projection.view, projection.resolved
    skills = tuple(skills)
    steps = decision.steps if decision.status == "ready" else ()
    chosen = {step.skill.name: step.skill for step in steps}
    candidates, _ = project(view, skills)
    relevant = {s.name for s in candidates}
    reachable = _reachable(view, [s for s in skills if not unavailable(s, view)])
    excluded = {}
    for skill in sorted(skills, key=lambda s: s.name):
        if skill.name in chosen:
            continue
        missing = sorted(skill.needs - reachable)
        rivals = [s for s in chosen.values() if s.produces & skill.produces]
        if unavailable(skill, view):
            excluded[skill.name] = unavailable(skill, view)
        elif missing:
            excluded[skill.name] = "unreachable:" + missing[0]
        elif skill.name not in relevant:
            excluded[skill.name] = "not_relevant"
        elif rivals and rivals[0].cost == skill.cost:
            excluded[skill.name] = "equal_cost_tie"
        elif rivals and rivals[0].cost < skill.cost:
            excluded[skill.name] = "higher_cost"
        else:
            excluded[skill.name] = "costlier_route" if rivals else "not_selected"
    produced_by, justified = {}, []
    for step in steps:
        needs = {fact: (list(resolved.support[fact]) if fact in resolved.support
                        else ["step:" + produced_by[fact]]) for fact in sorted(step.skill.needs)}
        justified.append({"skill": step.skill.name, "capability": step.skill.capability,
                          "verifier": step.skill.verifier, "charge": step.skill.cost,
                          "fills": sorted(step.skill.produces - view.facts), "needs": needs})
        for fact in step.skill.produces:
            produced_by.setdefault(fact, step.skill.name)
    return {
        "goal": sorted(view.goals), "status": decision.status,
        "gaps": sorted(view.goals - view.facts), "diagnostics": list(decision.gaps),
        "candidates": sorted(relevant), "steps": justified,
        "charge": sum(s["charge"] for s in justified), "budget": view.budget,
        "excluded": excluded,
        "disputed": {k: list(v) for k, v in resolved.disputes.items()},
        "ignored": [list(row) for row in resolved.ignored], "revision": view.revision,
    }
