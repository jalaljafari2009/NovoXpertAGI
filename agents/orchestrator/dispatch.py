# SPDX-License-Identifier: MIT
"""Single-step dispatch for trusted, pure local functions. No sandbox is provided."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from core.orchestration.model import Decision, Route, Skill
from core.orchestration.planning import validate


@dataclass(frozen=True)
class Binding:
    skill: Skill
    worker_id: str
    propose: Callable[[object], str]
    verify: Callable[[object, str], bool]


@dataclass(frozen=True)
class Receipt:
    status: str
    charged: int = 0
    value: str | None = None
    confirmed: frozenset[str] = frozenset()


def dispatch(decision: Decision, read_view, bindings, job) -> Receipt:
    """Reject stale work. Only the first proposal is evaluated, then control returns."""
    live = read_view()
    if decision.view != live:
        return Receipt("stale")
    if decision.status != "ready" or not decision.steps:
        return Receipt("no_dispatch")
    names = tuple(step.skill.name for step in decision.steps)
    for step in decision.steps:
        binding = bindings.get(step.skill.name)
        if (not binding or binding.skill != step.skill or not binding.worker_id
                or not callable(binding.propose) or not callable(binding.verify)):
            return Receipt("missing_binding")
    checked = validate(live, [bindings[n].skill for n in names], Route(names, 0))
    if checked.status != "ready" or checked.steps != decision.steps:
        return Receipt("invalid_route")
    binding = bindings[names[0]]
    skill = binding.skill
    try:
        proposal = binding.propose(job)
        if read_view() != live:
            return Receipt("stale", skill.cost)
        valid = isinstance(proposal, str) and binding.verify(job, proposal) is True
    except Exception:
        # An unavailable checker is a local failure, never counterevidence.
        return Receipt("worker_or_verifier_error", skill.cost)
    if read_view() != live or bindings.get(skill.name) != binding:
        return Receipt("stale", skill.cost)
    if not valid:
        return Receipt("rejected", skill.cost)
    return Receipt("confirmed", skill.cost, proposal, skill.produces)
