# SPDX-License-Identifier: MIT
"""Check the local decision-to-receipt boundary with two synthetic workers."""
from dataclasses import replace
import unittest
from unittest.mock import Mock

from agents.orchestrator.dispatch import Binding, Receipt, dispatch
from core.orchestration.model import Skill, Step, View
from core.orchestration.planning import decide


class DispatchTests(unittest.TestCase):
    def setUp(self):
        read = Skill("read@1", frozenset({"input"}), frozenset({"number"}),
                     "read", "check-number", 2)
        double = Skill("double@1", read.produces, frozenset({"result"}),
                       "compute", "check-double", 3)
        self.skills = (read, double)
        self.live = View(read.requires, double.produces, frozenset({"read", "compute"}),
                         frozenset({read.name, double.name}), budget=5)
        self.decision = decide(self.live, self.skills)
        self.assertEqual(self.decision.status, "ready")
        self.first = Binding(read, "reader", Mock(return_value="4"), Mock(return_value=True))
        self.last = Binding(double, "calculator", Mock(return_value="8"), Mock(return_value=True))
        self.bindings = {b.skill.name: b for b in (self.first, self.last)}

    def send(self, decision=None):
        return dispatch(decision or self.decision, lambda: self.live, self.bindings, "04")

    def assert_idle(self):
        for binding in (self.first, self.last):
            binding.propose.assert_not_called()
            binding.verify.assert_not_called()

    def test_one_confirmed_step_then_replan_from_updated_facts_and_budget(self):
        receipt = self.send()
        self.assertEqual(receipt, Receipt("confirmed", 2, "4", frozenset({"number"})))
        self.first.propose.assert_called_once_with("04")
        self.first.verify.assert_called_once_with("04", "4")
        self.last.propose.assert_not_called()
        self.last.verify.assert_not_called()

        self.live = replace(self.live, facts=self.live.facts | receipt.confirmed,
                            budget=self.live.budget - receipt.charged, revision=1)
        self.assertEqual(self.send(), Receipt("stale"))
        fresh = decide(self.live, self.skills)
        self.assertEqual(self.send(fresh), Receipt("confirmed", 3, "8", self.live.goals))
        self.first.propose.assert_called_once()
        self.last.propose.assert_called_once()

    def test_unrelated_step_cannot_spend_a_granted_budget(self):
        extra = replace(self.first.skill, name="unused", produces=frozenset({"noise"}))
        self.bindings[extra.name] = replace(self.first, skill=extra)
        self.live = replace(self.live, available=frozenset(self.bindings), budget=10)
        padded = replace(self.decision, view=self.live,
                         steps=(Step(extra, ()),) + self.decision.steps)
        self.assertEqual(self.send(padded), Receipt("invalid_route"))
        self.assert_idle()

    def test_revision_change_alone_is_stale(self):
        self.live = replace(self.live, revision=1)
        self.assertEqual(self.send(), Receipt("stale"))
        self.assert_idle()

    def test_denial_and_forged_ready_status_cannot_bypass_grants_or_budget(self):
        original = self.live
        for changes in ({"grants": frozenset({"read"})}, {"budget": 4}):
            with self.subTest(changes=changes):
                self.live = replace(original, **changes)
                denied = decide(self.live, self.skills)
                self.assertEqual(self.send(denied), Receipt("no_dispatch"))
                forged = replace(self.decision, view=self.live)
                self.assertEqual(self.send(forged), Receipt("invalid_route"))
                self.assert_idle()

    def test_reject_reordered_incomplete_or_forged_dependency_graph(self):
        first, last = self.decision.steps
        for steps in ((last, first), (first,), (first, replace(last, depends_on=()))):
            with self.subTest(steps=steps):
                self.assertEqual(self.send(replace(self.decision, steps=steps)),
                                 Receipt("invalid_route"))
                self.assert_idle()

    def test_preflight_entire_route_before_running_first_worker(self):
        del self.bindings[self.last.skill.name]
        self.assertEqual(self.send(), Receipt("missing_binding"))
        for broken in (replace(self.last, skill=replace(self.last.skill, cost=1)),
                       replace(self.last, worker_id=""), replace(self.last, verify=None),
                       replace(self.last, propose=None)):
            with self.subTest(binding=broken):
                self.bindings[self.last.skill.name] = broken
                self.assertEqual(self.send(), Receipt("missing_binding"))
        self.assert_idle()

    def test_worker_exception_charges_attempt_and_skips_verification(self):
        self.first.propose.side_effect = RuntimeError("cannot read input")
        self.assertEqual(self.send(), Receipt("worker_or_verifier_error", 2))
        self.first.verify.assert_not_called()

    def test_verifier_exception_is_distinct_from_rejection(self):
        self.first.verify.side_effect = RuntimeError("checker unavailable")
        self.assertEqual(self.send(), Receipt("worker_or_verifier_error", 2))

    def test_only_literal_true_confirms_the_effect(self):
        for verdict in (False, None, 1, "true"):
            with self.subTest(verdict=verdict):
                self.first.verify.return_value = verdict
                self.assertEqual(self.send(), Receipt("rejected", 2))

    def test_non_string_proposal_never_reaches_checker(self):
        self.first.propose.return_value = 4
        self.assertEqual(self.send(), Receipt("rejected", 2))
        self.first.verify.assert_not_called()

    def test_revocation_during_proposal_stops_before_verification(self):
        def propose(job):
            self.live = replace(self.live, grants=frozenset())
            return "4"

        self.first.propose.side_effect = propose
        self.assertEqual(self.send(), Receipt("stale", 2))
        self.first.verify.assert_not_called()

    def test_revocation_during_verification_discards_success(self):
        def verify(job, value):
            self.live = replace(self.live, grants=frozenset())
            return True

        self.first.verify.side_effect = verify
        self.assertEqual(self.send(), Receipt("stale", 2))

    def test_rebinding_during_verification_discards_success(self):
        def verify(job, value):
            self.bindings[self.first.skill.name] = replace(self.first, worker_id="other")
            return True

        self.first.verify.side_effect = verify
        self.assertEqual(self.send(), Receipt("stale", 2))


if __name__ == "__main__":
    unittest.main()
