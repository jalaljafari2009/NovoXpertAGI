# SPDX-License-Identifier: MIT
"""Immutable positive-fact planning contracts for a trusted, in-memory caller."""
from __future__ import annotations

from dataclasses import dataclass, field


def _labels(values):
    if not isinstance(values, frozenset) or not all(
            isinstance(item, str) and item.strip() for item in values):
        raise ValueError("Expected an immutable set of nonempty strings")


@dataclass(frozen=True)
class Skill:
    """The name includes its version. A maintained fact must already hold at entry."""
    name: str
    requires: frozenset[str]
    produces: frozenset[str]
    capability: str
    verifier: str
    cost: int
    maintains: frozenset[str] = frozenset()

    def __post_init__(self):
        for values in (self.requires, self.produces, self.maintains):
            _labels(values)
        if not all(isinstance(s, str) and s.strip() for s in
                   (self.name, self.capability, self.verifier)):
            raise ValueError("A skill needs an ID, capability and verifier")
        if not self.produces or type(self.cost) is not int or self.cost <= 0:
            raise ValueError("A skill needs an effect and a positive integer charge")

    @property
    def needs(self):
        return self.requires | self.maintains


@dataclass(frozen=True)
class View:
    """Only locally accepted facts enter the plan. An absent fact is unknown."""
    facts: frozenset[str]
    goals: frozenset[str]
    grants: frozenset[str]
    available: frozenset[str]
    budget: int
    revision: int = 0
    disputed: frozenset[str] = frozenset()
    excluded: frozenset[str] = frozenset()

    def __post_init__(self):
        for labels in (self.facts, self.goals, self.grants, self.available,
                       self.disputed, self.excluded):
            _labels(labels)
        if not self.goals or self.disputed & self.facts:
            raise ValueError("A goal is required and disputed facts cannot be accepted")
        if any(type(x) is not int or x < 0 for x in (self.budget, self.revision)):
            raise ValueError("Budget and revision must be nonnegative integers")


@dataclass(frozen=True)
class Route:
    """A search result is a proposal. The local validator reconstructs every step."""
    names: tuple[str, ...] | None
    expanded: int
    limited: bool = False


@dataclass(frozen=True)
class Step:
    skill: Skill
    depends_on: tuple[str, ...]


@dataclass(frozen=True)
class Decision:
    view: View
    status: str
    gaps: tuple[str, ...] = ()
    expanded: int = 0
    steps: tuple[Step, ...] = field(default_factory=tuple)

    @property
    def cost(self):
        return sum(step.skill.cost for step in self.steps)
