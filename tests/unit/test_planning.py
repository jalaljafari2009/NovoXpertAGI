# SPDX-License-Identifier: MIT
"""Offline, deterministic checks of local planning. No worker or provider is needed."""
from dataclasses import replace
import unittest

from core.orchestration.evidence import LocalHistory, Objection
from core.orchestration.model import Route, Skill, View
from core.orchestration.planning import decide, project


def labels(*values):
    return frozenset(values)


READ = Skill("read.v1", labels("file"), labels("role"), "read", "schema.v1", 1)
CHECK = Skill("check.v1", labels("role"), labels("checked"), "read", "check.v1", 2)
SHORTCUT = Skill("change.v1", labels("file"), labels("checked"), "write", "check.v1", 1)
SKILLS = (READ, CHECK, SHORTCUT)
VIEW = View(facts=labels("file"), goals=labels("checked"), grants=labels("read"),
            available=labels(*(s.name for s in SKILLS)), budget=3)


def route_names(decision):
    return tuple(step.skill.name for step in decision.steps)


class PlanningTests(unittest.TestCase):
    def test_cheaper_denied_action_does_not_block_allowed_route(self):
        candidates, gaps = project(VIEW, SKILLS)
        self.assertEqual(set(candidates), {READ, CHECK})
        self.assertEqual(gaps, ("permission:change.v1",))
        for projection in (True, False):
            result = decide(VIEW, SKILLS, project_edges=projection)
            self.assertEqual(result.status, "ready")
            self.assertEqual(route_names(result), (READ.name, CHECK.name))
            self.assertEqual(result.steps[1].depends_on, (READ.name,))
            self.assertEqual(result.cost, 3)
        granted = replace(VIEW, grants=labels("read", "write"))
        self.assertEqual(route_names(decide(granted, SKILLS)), (SHORTCUT.name,))

    def test_already_complete_requires_no_grants_or_search(self):
        complete = replace(VIEW, facts=VIEW.goals, grants=labels(), budget=0)
        result = decide(complete, (), solver=lambda *args: self.fail("unexpected search"))
        self.assertEqual((result.status, result.expanded, result.steps), ("complete", 0, ()))

    def test_cycle_needs_an_observed_starting_fact(self):
        cycle = (replace(READ, requires=labels("checked")), CHECK)
        blocked = decide(VIEW, cycle)
        self.assertEqual((blocked.status, blocked.steps), ("blocked", ()))
        observed = replace(VIEW, facts=labels("role"))
        self.assertEqual(route_names(decide(observed, cycle)), (CHECK.name,))

    def test_all_terminal_goals_must_be_reached(self):
        audit = Skill("audit.v1", labels("file"), labels("audited"), "read", "audit.v1", 1)
        view = replace(VIEW, goals=labels("checked", "audited"), budget=4,
                       available=VIEW.available | labels(audit.name))
        self.assertEqual(decide(view, SKILLS).status, "blocked")
        result = decide(view, SKILLS + (audit,))
        self.assertEqual(result.status, "ready")
        self.assertCountEqual(route_names(result), (READ.name, CHECK.name, audit.name))
        partial = replace(view, facts=view.facts | labels("checked"))
        self.assertEqual(route_names(decide(partial, SKILLS + (audit,))), (audit.name,))

    def test_mandatory_independent_effects_and_shared_ancestor(self):
        inspect = Skill("inspect.v1", labels("role"), labels("valid"), "read", "inspect.v1", 1)
        join = Skill("combine.v1", labels("checked", "valid"), labels("preview"),
                     "read", "join.v1", 1, maintains=labels("file"))
        skills = (READ, CHECK, inspect, join)
        view = replace(VIEW, goals=labels("role", "preview"), budget=5,
                       available=labels(*(s.name for s in skills)))
        result = decide(view, skills)
        self.assertEqual(result.status, "ready")
        self.assertEqual(result.cost, 5)
        self.assertEqual(route_names(result).count(READ.name), 1)
        self.assertEqual(result.steps[-1].depends_on, (CHECK.name, inspect.name))
        self.assertEqual(decide(view, tuple(reversed(skills))), result)
        partial = replace(view, facts=labels("file", "role"))
        self.assertEqual(decide(partial, (READ, CHECK)).status, "blocked")

    def test_unsupported_and_disputed_prerequisites(self):
        missing = decide(VIEW, (CHECK,))
        self.assertEqual((missing.status, missing.gaps), ("blocked", ("missing:role",)))
        disputed = replace(VIEW, disputed=labels("role"))
        result = decide(disputed, (READ, CHECK))
        self.assertEqual((result.status, result.gaps), ("blocked", ("disputed:role",)))
        self.assertEqual(result.steps, ())
        with self.assertRaises(ValueError):
            replace(VIEW, disputed=VIEW.facts)

    def test_maintenance_condition_is_required_at_entry(self):
        guarded = replace(CHECK, maintains=labels("staged"))
        decision = decide(VIEW, (READ, guarded))
        self.assertEqual((decision.status, decision.gaps), ("blocked", ("missing:staged",)))
        prepared = replace(VIEW, facts=labels("file", "staged"))
        self.assertEqual(decide(prepared, (READ, guarded)).status, "ready")

    def test_replanning_after_binding_withdrawal_keeps_prior_snapshot(self):
        prior = decide(VIEW, SKILLS)
        current = replace(VIEW, revision=1, available=labels(CHECK.name))
        updated = decide(current, (READ, CHECK))
        self.assertEqual(prior.view.revision, 0)
        self.assertEqual(prior.status, "ready")
        self.assertEqual(updated.view.revision, 1)
        self.assertEqual((updated.status, updated.gaps), ("blocked", ("binding:read.v1",)))

    def test_cost_and_search_limits_are_distinct(self):
        short = decide(replace(VIEW, budget=2), SKILLS)
        self.assertEqual((short.status, short.steps), ("insufficient_budget", ()))
        limited = decide(VIEW, SKILLS, limit=1)
        self.assertEqual((limited.status, limited.expanded, limited.steps), ("search_limit", 1, ()))
        self.assertEqual(decide(VIEW, SKILLS, limit=2).status, "ready")

    def test_unknown_out_of_order_denied_and_incomplete_routes(self):
        for names in ((), ("missing",), (CHECK.name, READ.name), (SHORTCUT.name,),
                      (READ.name,), (READ.name, READ.name)):
            with self.subTest(names=names):
                result = decide(VIEW, SKILLS, solver=lambda *args: Route(names, 1))
                self.assertEqual((result.status, result.steps), ("invalid_route", ()))

    def test_solver_cannot_bypass_its_expansion_cap(self):
        names = (READ.name, CHECK.name)
        for route in (Route(names, 4), Route(names, -1), Route(names, 1, True)):
            with self.subTest(route=route):
                result = decide(VIEW, SKILLS, solver=lambda *args: route, limit=3)
                self.assertEqual((result.status, result.steps), ("search_limit", ()))

    def test_malformed_solver_output_never_yields_steps(self):
        skills = (replace(READ, name="a"), replace(CHECK, name="b"))
        view = replace(VIEW, available=labels("a", "b"))
        names = ("a", "b")
        self.assertEqual(route_names(decide(view, skills)), names)
        for route in (None, Route("ab", 0), Route(list(names), 0), Route((["a"], "b"), 0),
                      Route(names, False), Route(names, 1.0), Route(names, 1, 0)):
            with self.subTest(route=route):
                result = decide(view, skills, solver=lambda *args: route)
                self.assertEqual((result.status, result.steps), ("invalid_route", ()))

    def test_contract_validation(self):
        for change in (dict(goals=labels()), dict(facts={"file"}), dict(revision=-1),
                       dict(budget=True), dict(available=labels("  "))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replace(VIEW, **change)
        for change in (dict(cost=0), dict(cost=True), dict(verifier=""), dict(produces=labels())):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replace(READ, **change)
        with self.assertRaises(ValueError):
            decide(VIEW, (READ, replace(READ, cost=5)))
        with self.assertRaises(ValueError):
            decide(VIEW, SKILLS, limit=0)

    def test_objections_are_local_idempotent_and_scoped(self):
        local = LocalHistory()
        for _ in range(2):
            local.observe_failure(READ.name, "ids", READ.verifier)
        self.assertEqual(local.rows, (Objection(READ.name, "ids", READ.verifier),))
        self.assertEqual(local.excluded("quantity", READ.verifier), labels())
        self.assertEqual(local.excluded("ids", "schema.v2"), labels())
        self.assertEqual(LocalHistory().excluded("ids", READ.verifier), labels())
        excluded = local.excluded("ids", READ.verifier)
        blocked = decide(replace(VIEW, excluded=excluded), (READ, CHECK))
        self.assertEqual((blocked.status, blocked.gaps), ("blocked", ("counterexample:read.v1",)))
        self.assertEqual(decide(VIEW, (READ, CHECK)).status, "ready")


if __name__ == "__main__":
    unittest.main()
