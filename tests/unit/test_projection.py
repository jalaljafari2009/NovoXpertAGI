# SPDX-License-Identifier: MIT
"""M2: derive a task view from owner-scoped observations and explain every choice."""
import random
import unittest

from agents.orchestrator.dispatch import dispatch
from core.orchestration.model import Route, Skill
from core.orchestration.planning import decide
from core.orchestration.projection import Observation, Policy, explain, project_view, resolve
from research.experiments.orchestration.catalogue import GOAL, GRANTS, Job, registry

F = frozenset
OWNER = "owner-a"


def obs(event_id, subject, relation="supports", kind="observed", revision=1,
        owner=OWNER, check="local-check-v1", supersedes=None):
    return Observation(event_id, owner, subject, relation, kind, "invented", check,
                       revision, supersedes)


BASE = (obs("o1", "digits"), obs("o2", "private"), obs("o3", "dictionary", revision=2))
POLICY = Policy(OWNER, GOAL, GRANTS, budget=8)


def skills_of(bindings):
    return tuple(b.skill for b in bindings.values())


def plan(observations, bindings, policy=POLICY, **options):
    skills = skills_of(bindings)
    projection = project_view(observations, skills, F(bindings), policy)
    decision = decide(projection.view, skills, **options)
    return projection, decision, explain(projection, skills, decision)


def names(decision):
    return [step.skill.name for step in decision.steps]


class ResolveTests(unittest.TestCase):
    def test_only_local_checked_observations_become_facts(self):
        rows = BASE + (obs("p1", "schema", kind="predicted"),
                       obs("i1", "schema", kind="imported"),
                       obs("u1", "schema", check=None),
                       obs("x1", "schema", owner="owner-b"))
        resolved = resolve(rows, OWNER)
        self.assertEqual(resolved.facts, F({"digits", "private", "dictionary"}))
        self.assertEqual(dict(resolved.ignored), {
            "p1": "unverified:predicted", "i1": "unverified:imported", "u1": "unchecked"})
        self.assertEqual(resolved.revision, 2)

    def test_conflicting_claims_stay_inspectable(self):
        resolved = resolve(BASE + (obs("c1", "dictionary", "opposes", revision=3),), OWNER)
        self.assertNotIn("dictionary", resolved.facts)
        self.assertEqual(resolved.disputed, F({"dictionary"}))
        self.assertEqual(resolved.disputes["dictionary"], ("o3", "c1"))

    def test_a_correction_supersedes_without_deleting_history(self):
        fix = obs("o4", "dictionary", "opposes", revision=3, supersedes="o3")
        resolved = resolve(BASE + (fix,), OWNER)
        self.assertNotIn("dictionary", resolved.facts | resolved.disputed)
        self.assertEqual(resolved.refuted, F({"dictionary"}))
        self.assertIn(("o3", "superseded"), resolved.ignored)

    def test_revision_cut_and_input_order_do_not_change_the_result(self):
        rows = list(BASE + (obs("o9", "weather", revision=5),))
        reference = resolve(rows, OWNER)
        for seed in range(5):
            random.Random(seed).shuffle(rows)
            self.assertEqual(resolve(rows, OWNER), reference)
        self.assertNotIn("weather", resolve(rows, OWNER, at_revision=4).facts)

    def test_invalid_observations_are_refused(self):
        with self.assertRaises(ValueError):
            obs("o1", "digits", relation="likes")
        with self.assertRaises(ValueError):
            obs("o1", "digits", kind="rumour")
        with self.assertRaises(ValueError):
            resolve(BASE + (obs("o1", "schema"),), OWNER)


class ProjectionTests(unittest.TestCase):
    def test_registering_a_compatible_reader_selects_a_new_route_and_removal_stops(self):
        _, before, why = plan(BASE, registry())
        self.assertEqual(before.status, "blocked")
        self.assertIn("missing:schema", why["diagnostics"])
        projection, added, why = plan(BASE, registry(extra_reader=True))
        self.assertEqual(names(added), ["read_dictionary", "compact", "check"])
        self.assertEqual(projection.producers["role_known"], ("read_dictionary", "read_schema"))
        self.assertEqual(projection.dependents["role_known"], ("compact", "preserve"))
        first = why["steps"][0]
        self.assertEqual(first["fills"], ["role_known"])
        self.assertEqual(first["needs"], {"dictionary": ["o3"], "private": ["o2"]})
        self.assertEqual(why["steps"][1]["needs"]["role_known"], ["step:read_dictionary"])
        self.assertEqual(why["excluded"]["preserve"], "higher_cost")
        self.assertEqual(why["excluded"]["read_schema"], "unreachable:schema")
        self.assertEqual(why["charge"], 3)
        _, removed, _ = plan(BASE, registry())
        self.assertEqual(removed, before)

    def test_a_disputed_prerequisite_stops_the_route(self):
        rows = BASE + (obs("c1", "dictionary", "opposes", revision=3),)
        _, decision, why = plan(rows, registry(extra_reader=True))
        self.assertEqual(decision.status, "blocked")
        self.assertIn("disputed:dictionary", why["diagnostics"])
        self.assertEqual(why["disputed"], {"dictionary": ["o3", "c1"]})

    def test_an_imported_endorsement_cannot_satisfy_a_precondition(self):
        rows = (obs("o1", "digits"), obs("o2", "private"),
                obs("i1", "dictionary", kind="imported"))
        _, decision, why = plan(rows, registry(extra_reader=True))
        self.assertEqual(decision.status, "blocked")
        self.assertIn(["i1", "unverified:imported"], why["ignored"])

    def test_an_unrelated_observation_gives_the_same_decision_as_a_fresh_rebuild(self):
        bindings = registry(extra_reader=True)
        projection, decision, why = plan(BASE, bindings)
        changed = BASE + (obs("o9", "weather", revision=7),)
        later, after, why_after = plan(changed, bindings)
        fresh, rebuilt, _ = plan(tuple(reversed(changed)), bindings)
        self.assertEqual(later, fresh)
        self.assertEqual(after, rebuilt)
        self.assertEqual(names(after), names(decision))
        self.assertEqual({k: v for k, v in why_after.items() if k != "revision"},
                         {k: v for k, v in why.items() if k != "revision"})
        self.assertEqual((why["revision"], why_after["revision"]), (2, 7))

    def test_revoking_a_grant_stops_with_a_typed_reason(self):
        policy = Policy(OWNER, GOAL, GRANTS - {"format"}, budget=8)
        _, decision, why = plan(BASE, registry(extra_reader=True), policy)
        self.assertEqual(decision.status, "blocked")
        self.assertEqual((why["excluded"]["compact"], why["excluded"]["preserve"]),
                         ("permission", "permission"))
        self.assertEqual(why["steps"], [])

    def test_a_stale_decision_is_never_dispatched(self):
        bindings = registry(extra_reader=True)
        projection, decision, _ = plan(BASE, bindings)
        newer, _, _ = plan(BASE + (obs("o9", "weather", revision=7),), bindings)
        job = Job("042", dictionary="quantity")
        self.assertEqual(dispatch(decision, lambda: newer.view, bindings, job).status, "stale")
        receipt = dispatch(decision, lambda: projection.view, bindings, job)
        self.assertEqual((receipt.status, receipt.value), ("confirmed", "quantity"))

    def test_an_unseeded_cycle_never_proves_a_goal(self):
        a = Skill("a@1", F({"y"}), F({"x"}), "work", "v", 1)
        b = Skill("b@1", F({"x"}), F({"y"}), "work", "v", 1)
        policy = Policy(OWNER, F({"y"}), F({"work"}), budget=5)
        projection = project_view((), (a, b), F({"a@1", "b@1"}), policy)
        decision = decide(projection.view, (a, b))
        self.assertEqual(decision.status, "blocked")
        why = explain(projection, (a, b), decision)
        self.assertEqual(why["excluded"], {"a@1": "unreachable:y", "b@1": "unreachable:x"})

    def test_equal_cost_alternatives_are_deterministic_and_explained(self):
        one = Skill("one@1", F({"x"}), F({"y"}), "work", "v", 2)
        two = Skill("two@1", F({"x"}), F({"y"}), "work", "v", 2)
        policy = Policy(OWNER, F({"y"}), F({"work"}), budget=5)
        rows = (obs("o1", "x"),)
        for skills in ((one, two), (two, one)):
            projection = project_view(rows, skills, F({"one@1", "two@1"}), policy)
            decision = decide(projection.view, skills)
            self.assertEqual(names(decision), ["one@1"])
            self.assertEqual(explain(projection, skills, decision)["excluded"],
                             {"two@1": "equal_cost_tie"})

    def test_a_route_with_a_useless_step_is_rejected(self):
        bindings = registry(extra_reader=True)
        skills = skills_of(bindings)
        projection = project_view(BASE, skills, F(bindings), POLICY)

        def padded(facts, goals, candidates, limit):
            return Route(("read_dictionary", "compact", "preserve", "check"), 1)

        decision = decide(projection.view, skills, solver=padded)
        self.assertEqual(decision.status, "invalid_route")
        self.assertEqual(explain(projection, skills, decision)["steps"], [])

    def test_the_explanation_never_contains_authority_or_raw_values(self):
        _, _, why = plan(BASE, registry(extra_reader=True))
        self.assertEqual(set(why), {"goal", "status", "gaps", "diagnostics", "candidates",
                                    "steps", "charge", "budget", "excluded", "disputed",
                                    "ignored", "revision"})
        self.assertNotIn("042", repr(why))


if __name__ == "__main__":
    unittest.main()
