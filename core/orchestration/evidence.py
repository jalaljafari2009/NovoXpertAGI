# SPDX-License-Identifier: MIT
"""One narrow, deliberately conservative local policy for the experiment."""
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Objection:
    skill: str
    scope: str
    verifier: str


class LocalHistory:
    """A set of scoped exclusions, not a distributed trust service."""

    def __init__(self):
        self._failures = set()

    def observe_failure(self, skill, scope, verifier):
        self._failures.add(Objection(skill, scope, verifier))

    def excluded(self, scope, verifier):
        return frozenset(row.skill for row in self._failures
                         if row.scope == scope and row.verifier == verifier)

    @property
    def rows(self):
        return tuple(sorted(self._failures))
