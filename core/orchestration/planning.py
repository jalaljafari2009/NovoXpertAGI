# SPDX-License-Identifier: MIT
"""Backward relevance, bounded forward search, then local validation."""
from __future__ import annotations

from collections import defaultdict
from heapq import heappop, heappush

from .model import Decision, Route, Skill, Step, View


def unavailable(skill: Skill, view: View):
    if skill.capability not in view.grants:
        return "permission"
    if skill.name not in view.available:
        return "binding"
    if skill.name in view.excluded:
        return "counterexample"
    if skill.produces & view.disputed:
        return "disputed"
    return None


def project(view, skills):
    """Find eligible producers, walking backward from unresolved effects."""
    producers = defaultdict(list)
    for skill in skills:
        for effect in skill.produces:
            producers[effect].append(skill)
    pending = set(view.goals - view.facts)
    visited, kept, gaps = set(), {}, set()
    while pending:
        need = pending.pop()
        if need in visited or need in view.facts:
            continue
        visited.add(need)
        if need in view.disputed:
            gaps.add("disputed:" + need)
            continue
        if not producers[need]:
            gaps.add("missing:" + need)
        for skill in producers[need]:
            why = unavailable(skill, view)
            if why:
                gaps.add(why + ":" + skill.name)
            elif skill.name not in kept:
                kept[skill.name] = skill
                pending.update(skill.needs)
    return tuple(kept[k] for k in sorted(kept)), tuple(sorted(gaps))


def search(facts, goals, skills, limit):
    """Uniform-cost search over a finite monotone state space. Never run a worker."""
    queue = [(0, (), facts)]
    visited = set()
    while queue:
        spent, path, state = heappop(queue)
        if state in visited:
            continue
        if goals <= state:
            return Route(path, len(visited))
        if len(visited) >= limit:
            return Route(None, len(visited), limited=True)
        visited.add(state)
        for skill in skills:
            if skill.needs <= state and not skill.produces <= state:
                heappush(queue, (spent + skill.cost, path + (skill.name,),
                                 state | skill.produces))
    return Route(None, len(visited))


def validate(view, skills, route):
    """Build dependency edges from actual producers, never from solver assertions."""
    by_name = {s.name: s for s in skills}
    state = view.facts
    sources, steps = {}, []
    invalid = Decision(view, "invalid_route", expanded=route.expanded)
    if not route.names or len(route.names) > len(by_name):
        return invalid
    for name in route.names:
        skill = by_name.get(name)
        if (skill is None or unavailable(skill, view) or
                not skill.needs <= state or skill.produces <= state):
            return invalid
        dependencies = {sources[k] for k in skill.needs if k in sources}
        steps.append(Step(skill, tuple(sorted(dependencies))))
        for fact in skill.produces - state:
            sources[fact] = skill.name
        state |= skill.produces
    if not view.goals <= state:
        return invalid
    # Reject a route padded with actions that contribute nothing to this goal.
    used = {sources[goal] for goal in view.goals - view.facts}
    for step in reversed(steps):
        if step.skill.name not in used:
            return invalid
        used.update(step.depends_on)
    decision = Decision(view, "ready", expanded=route.expanded, steps=tuple(steps))
    if decision.cost > view.budget:
        return Decision(view, "insufficient_budget", expanded=route.expanded)
    return decision


def decide(view: View, skills, *, solver=search, limit=128, project_edges=True):
    """Return an inspectable route or a reason for declining work.

    Fixed controls use the eligible list without the backward graph projection.
    Diagnostic gaps enumerate rejected alternatives, not necessarily minimal causes.
    """
    if type(limit) is not int or limit <= 0:
        raise ValueError("A positive expansion cap is required")
    skills = tuple(skills)
    if len({s.name for s in skills}) != len(skills):
        raise ValueError("Duplicate skill ID")
    if view.goals <= view.facts:
        return Decision(view, "complete")
    if project_edges:
        candidates, gaps = project(view, skills)
    else:
        candidates = tuple(s for s in skills if not unavailable(s, view))
        gaps = ()
    route = solver(view.facts, view.goals, candidates, limit)
    if (not isinstance(route, Route) or type(route.expanded) is not int
            or type(route.limited) is not bool or
            (route.names is not None and
             (not isinstance(route.names, tuple) or not all(
                 isinstance(n, str) and n.strip() for n in route.names)))):
        return Decision(view, "invalid_route")
    if route.limited or not 0 <= route.expanded <= limit:
        return Decision(view, "search_limit", expanded=route.expanded)
    if route.names is None:
        if not project_edges:
            _, gaps = project(view, skills)
        return Decision(view, "blocked", gaps or ("no_path",), route.expanded)
    return validate(view, candidates, route)
