# SPDX-License-Identifier: MIT
import json
import unittest

from cluster_intervals import (REFERENCE, SEED, analyze, cluster_bootstrap, difference,
                               load, render)
from strategy_replay import REFERENCE as REPLAY


class ClusterIntervalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clusters = load()
        cls.report = analyze(cls.clusters)
        cls.by_key = {(e['policy'], e['budget']): e for e in cls.report['results']}

    def test_frozen_output_matches(self):
        self.assertEqual(render(self.report), REFERENCE.read_bytes())
        self.assertEqual(render(analyze()), render(self.report))

    def test_six_clusters_by_middle_triple(self):
        sizes = {name: len(rows) for name, rows in self.clusters.items()}
        self.assertEqual(len(sizes), 6)
        self.assertEqual(sum(sizes.values()), 364)
        self.assertEqual(sizes['collapse casefold dash_spaces'], 53)
        self.assertEqual(sorted(sizes.values()), [43, 53, 56, 66, 69, 77])

    def test_cluster_totals_match_pooled_summary(self):
        summary = [r for r in json.loads((REPLAY / 'summary.json').read_text(encoding='utf-8'))
                   if r['suite'] == 'wrapped']
        for row in summary:
            total = self.by_key[row['policy'], row['budget']]['total']
            with self.subTest(policy=row['policy'], budget=row['budget']):
                self.assertEqual(
                    (total['tasks'], total['passed'], total['hidden_fail'],
                     total['wins_vs_personal'], total['losses_vs_personal']),
                    (row['assigned'], row['passed'], row['hidden_fail'],
                     row['wins_vs_personal'], row['losses_vs_personal']))

    def test_pinned_intervals(self):
        pinned = {
            ('shared_6', 600): (0.068681, -0.00542, 0.140541),
            ('probe', 600): (0.008242, -0.005714, 0.025496),
            ('shared_6', 1500): (0.148352, -0.130435, 0.31202),
            ('probe', 1500): (-0.008242, -0.051873, 0.022277),
        }
        for key, expected in pinned.items():
            interval = self.by_key[key]['pass_rate_difference']
            with self.subTest(policy=key[0], budget=key[1]):
                self.assertEqual((interval['estimate'], interval['low'], interval['high']),
                                 expected)
                self.assertEqual(interval['seed'], SEED)
                # Six clusters allow only 462 distinct multisets.
                self.assertLessEqual(interval['distinct_resamples'], 462)
        self.assertNotIn('pass_rate_difference', self.by_key['personal', 1500])

    def test_resamples_clusters_not_tasks(self):
        # Identical clusters leave nothing to vary, however many tasks they hold.
        cell = dict(tasks=50, passed=10, hidden_fail=0, wins_vs_personal=8,
                    losses_vs_personal=3)
        low, high, distinct = cluster_bootstrap([cell] * 6, seed=1, resamples=200)
        self.assertEqual((low, high), (0.1, 0.1))
        self.assertEqual(difference([cell]), 0.1)
        self.assertGreater(distinct, 1)


if __name__ == '__main__':
    unittest.main()
