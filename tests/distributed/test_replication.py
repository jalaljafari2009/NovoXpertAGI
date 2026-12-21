"""Design check for a future record merge. No transport or authentication."""
import itertools
import unittest


class ReplicaContract(unittest.TestCase):
    def test_opposite_order_and_duplicate_arrivals_keep_both_sides(self):
        claim = ("claim", "v1")
        objection = ("challenges", "v1")
        withdrawal = ("withdraws", "v1")
        for order in itertools.permutations([claim, objection, withdrawal]):
            a, b, c = [{record} for record in order]
            # Disconnect one replica, exchange the remaining evidence twice, reconnect.
            a |= b
            b |= a
            b |= a
            self.assertEqual(len(c), 1)
            b |= c
            c |= b
            a |= c
            for replica in (a, b, c):
                self.assertEqual(replica, {claim, objection, withdrawal})
