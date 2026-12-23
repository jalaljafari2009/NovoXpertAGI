# SPDX-License-Identifier: MIT
"""T24 causality: hold the rule fixed and change one binding, then the converse.

The decision path is the design 3.0 rehearsal: reading -> world journal -> rule ->
decision (service.check_my_fix). The rule is the namespace contract that selects
which repeat-identification hypothesis is expected. The bindings are the reader's
typed relations. The independently observed balance is held fixed per probe, so
only the reading or the rule can move a decision. Invented data, offline.
"""
import unittest

from core.orchestration.reader import Binding, FixtureReader, Reading
from core.orchestration.rehearsal import Message, region_and_reading
from core.orchestration.service import CONTRACTS, Check, check_my_fix

A = Message("shop-a", 27, 100)
B = Message("shop-b", 27, 17)
# Observed balances of the three invented shops: issuer-scoped, number-only, no dedup.
PROBES = (883, 900, 783)


def decisions(reading, region, contract):
    """Decision per probe, plus the rule-independent hypotheses of the reading."""
    reader = FixtureReader({region.digest: reading})
    table, hypotheses = {}, None
    for observed in PROBES:
        out = check_my_fix(Check("case-t24", "shop-retries/v1", 1000, region,
                                 contract=contract, observed=observed), reader)
        table[observed] = (out.decision, out.reason)
        hypotheses = out.hypotheses
        # A supplied observation decides without dispatching anything.
        self_check = (out.actions_executed, out.external_calls, out.provider)
        assert self_check == (0, 0, "fixture"), self_check
    return table, hypotheses


def rebind(reading, head, relation, tail):
    """Change exactly one binding; every other binding and the region stay identical."""
    changed = [b for b in reading.bindings if b.head == head and b.relation == relation]
    assert len(changed) == 1
    return Reading(reading.source, tuple(
        Binding(b.head, tail, b.relation, b.span, b.score) if b in changed else b
        for b in reading.bindings))


def compare(before, after):
    return {p: ("changed" if before[p] != after[p] else "unchanged", before[p], after[p])
            for p in PROBES}


class Causality(unittest.TestCase):
    def setUp(self):
        self.region, self.reading = region_and_reading((A, A, B))
        self.base, self.base_hyp = decisions(self.reading, self.region, "shop_local")
        self.assertEqual(self.base, {
            883: ("verified", "matches_contract"),
            900: ("rejected", "matches:number_only"),
            783: ("rejected", "matches:none")})

    def test_rule_fixed_one_binding_changed(self):
        # The third receipt is reread as issued by shop-a instead of shop-b.
        edited = rebind(self.reading, "msg:2", "issued_by", "shop-a")
        self.assertEqual(sum(x != y for x, y in zip(self.reading.bindings, edited.bindings)), 1)
        after, hyp = decisions(edited, self.region, "shop_local")
        record = compare(self.base, after)
        self.assertEqual(record, {
            883: ("changed", ("verified", "matches_contract"),
                  ("unresolved", "unexplained_observation")),
            900: ("changed", ("rejected", "matches:number_only"),
                  ("verified", "matches_contract;not_excluded:number_only")),
            783: ("unchanged", ("rejected", "matches:none"), ("rejected", "matches:none"))})
        # The binding moves only the prediction that reads the issuer.
        self.assertEqual({k for k in hyp if hyp[k] != self.base_hyp[k]}, {"issuer_and_number"})

    def test_bindings_fixed_rule_changed(self):
        after, hyp = decisions(self.reading, self.region, "global")
        record = compare(self.base, after)
        self.assertEqual(record, {
            883: ("changed", ("verified", "matches_contract"),
                  ("rejected", "matches:issuer_and_number")),
            900: ("changed", ("rejected", "matches:number_only"),
                  ("verified", "matches_contract")),
            783: ("unchanged", ("rejected", "matches:none"), ("rejected", "matches:none"))})
        # The rule selects which prediction is expected; it changes no prediction.
        self.assertEqual(hyp, self.base_hyp)
        self.assertNotEqual(CONTRACTS["shop_local"], CONTRACTS["global"])

    def test_no_change_leaves_every_decision_unchanged(self):
        again, hyp = decisions(self.reading, self.region, "shop_local")
        self.assertEqual({p: v[0] for p, v in compare(self.base, again).items()},
                         dict.fromkeys(PROBES, "unchanged"))
        self.assertEqual(hyp, self.base_hyp)


if __name__ == "__main__":
    unittest.main()
