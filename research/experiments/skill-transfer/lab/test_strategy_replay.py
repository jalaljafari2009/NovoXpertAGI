# SPDX-License-Identifier: MIT
import csv
import json
import unittest
from collections import Counter, defaultdict

from strategy_replay import (HIDDEN, PUBLIC_CAL, REFERENCE, VISIBLE, aggregate,
                             execute, replay, solve, summarize, wrapped_programs)


class StrategyReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = replay()
        cls.libraries, _ = aggregate()

    def test_all_outputs_match(self):
        self.assertEqual(set(self.files), {'summary.json', 'trials.csv', 'wrapped.csv'})
        for name, data in self.files.items():
            with self.subTest(file=name):
                self.assertEqual(data, (REFERENCE / name).read_bytes())

    def test_original_controls_match_lab(self):
        rows = csv.DictReader(self.files['trials.csv'].decode().splitlines())
        by_id = {(r['group'], r['task']): r for r in rows}
        self.assertEqual(len(by_id), 430)
        comparisons = 0
        with (REFERENCE.parent / 'results' / 'trials.csv').open(encoding='utf-8') as f:
            for trial in csv.DictReader(f):
                if trial['arm'] in ('personal', 'shared_6') and trial['budget'] in ('600', '1500'):
                    row = by_id[trial['group'], trial['task']]
                    key = trial['arm'] + '_' + trial['budget']
                    self.assertEqual(row[key], trial['status'])
                    self.assertEqual(row[key + '_ops'], trial['operations'])
                    comparisons += 1
        self.assertEqual(comparisons, 264)

    def test_finite_filter_and_ambiguity(self):
        programs = list(wrapped_programs(self.libraries['shared_6']))
        self.assertEqual(len(programs), 364)
        self.assertEqual(len({execute(p, PUBLIC_CAL + VISIBLE) for p in programs}), 364)
        hidden = defaultdict(Counter)
        for program in programs:
            hidden[execute(program, VISIBLE)][execute(program, HIDDEN)] += 1
        self.assertEqual(len(hidden), 338)
        conflicts = [counts for counts in hidden.values() if len(counts) > 1]
        self.assertEqual(len(conflicts), 13)
        self.assertTrue(all(sorted(c.values()) == [1, 1] for c in conflicts))
        # One deterministic answer for each distinct visible target can earn
        # at most the largest hidden-label multiplicity within that group.
        self.assertEqual(sum(max(c.values()) for c in hidden.values()), 351)
        self.assertEqual(execute(programs[36], VISIBLE), execute(programs[42], VISIBLE))
        self.assertNotEqual(execute(programs[36], HIDDEN), execute(programs[42], HIDDEN))

    def test_probe_preserves_prefix_and_charges_fallback(self):
        first, second = self.libraries['shared_6'][:2]
        target = execute(first + second, VISIBLE)
        self.assertEqual(solve(VISIBLE, target, self.libraries, 'probe', 9), (first + second, 9))
        self.assertEqual(solve(VISIBLE, target, self.libraries, 'probe', 8), (None, 6))
        wrapped = list(wrapped_programs(self.libraries['shared_6']))
        y = execute(wrapped[31], VISIBLE)
        self.assertEqual(solve(VISIBLE, y, self.libraries, 'personal', 1500)[1], 1397)
        self.assertEqual(solve(VISIBLE, y, self.libraries, 'probe', 1500), (None, 1500))

    def test_budget_diagnostic_on_wrapped_tasks(self):
        # These are extra-budget diagnostics. Keep them out of the headline comparisons.
        rows = [r for r in csv.DictReader(self.files['trials.csv'].decode().splitlines())
                if r['group'] == 'wrapped']
        programs = list(wrapped_programs(self.libraries['shared_6']))
        for budget, expected_lost, expected_counts in [
            (600, {229}, (21, 4, 339)),
            (1500, {32, 34, 37, 38, 39, 40}, (54, 9, 301)),
        ]:
            lost, restored = set(), Counter()
            for row in rows:
                number = int(row['task'])
                goal = programs[number - 1]
                target = execute(goal, VISIBLE)
                personal, probe = f'personal_{budget}', f'probe_{budget}'
                path, _ = solve(VISIBLE, target, self.libraries, 'probe', budget + 126)
                status = 'abstain' if path is None else (
                    'pass' if execute(path, HIDDEN) == execute(goal, HIDDEN) else 'hidden_fail')
                restored[status] += 1
                if row[personal] == 'pass' and row[probe] != 'pass':
                    lost.add(number)
                    self.assertEqual(row[probe], 'abstain')
                    self.assertGreater(int(row[personal + '_ops']), budget - 126)
                    self.assertIsNone(solve(VISIBLE, target, self.libraries,
                                            'personal', budget - 126)[0])
                    self.assertEqual(status, 'pass')
            self.assertEqual(lost, expected_lost)
            self.assertEqual(tuple(restored[k] for k in ('pass', 'hidden_fail', 'abstain')),
                             expected_counts)

    def test_losses_concentrate_where_the_personal_skill_applies(self):
        # Wrapped tasks are clustered by their middle triple, so they are not 364
        # independent samples. Nearly all negative transfer sits in the cluster the
        # personal library already covers: a larger library widens every search step.
        rows = csv.DictReader(self.files['trials.csv'].decode().splitlines())
        programs = list(wrapped_programs(self.libraries['shared_6']))
        personal = set(self.libraries['personal'])
        clusters = {True: Counter(), False: Counter()}
        unrelated = Counter()
        for row in rows:
            if row['group'] == 'other':
                for policy in ('personal', 'shared_6', 'probe'):
                    unrelated[policy] += row[policy + '_1500'] == 'pass'
            if row['group'] != 'wrapped':
                continue
            c = clusters[programs[int(row['task']) - 1][1:4] in personal]
            c['n'] += 1
            c['personal'] += row['personal_1500'] == 'pass'
            c['shared'] += row['shared_6_1500'] == 'pass'
            c['hidden_fail'] += row['shared_6_1500'] == 'hidden_fail'
            c['losses'] += row['personal_1500'] == 'pass' and row['shared_6_1500'] != 'pass'
        keys = ('n', 'personal', 'shared', 'hidden_fail', 'losses')
        self.assertEqual(tuple(clusters[True][k] for k in keys), (53, 47, 17, 0, 30))
        self.assertEqual(tuple(clusters[False][k] for k in keys), (311, 4, 88, 30, 1))
        # On the 30 original controls built without any familiar triple.
        self.assertEqual(dict(unrelated), {'personal': 11, 'shared_6': 3, 'probe': 9})

    def test_metrics_and_pairs(self):
        scores = json.loads(self.files['summary.json'])
        self.assertEqual(len(scores), 12)
        for row in scores:
            self.assertEqual(row['assigned'], row['accepted'] + row['abstained'])
            self.assertEqual(row['accepted'], row['passed'] + row['hidden_fail'])
            self.assertEqual(row['wrong_per_accept'], row['hidden_fail'] / row['accepted'])
            self.assertEqual(row['wrong_per_assigned'], row['hidden_fail'] / row['assigned'])
        data = [(r['passed'], r['hidden_fail'], r['abstained'],
                 r['wins_vs_personal'], r['losses_vs_personal']) for r in scores]
        self.assertEqual(data, [
            (4, 5, 57, 0, 0), (24, 4, 38, 21, 1), (30, 6, 30, 27, 1),
            (17, 7, 42, 0, 0), (32, 7, 27, 23, 8), (38, 8, 20, 23, 2),
            (17, 2, 345, 0, 0), (42, 21, 301, 32, 7), (20, 4, 340, 4, 1),
            (51, 8, 305, 0, 0), (105, 30, 229, 85, 31), (48, 8, 308, 3, 6)
        ])
        empty = summarize([{'personal_600': 'abstain', 'personal_600_ops': 600}], 600, 'personal')
        self.assertIsNone(empty['wrong_per_accept'])
        self.assertEqual(empty['wrong_per_assigned'], 0)


if __name__ == '__main__':
    unittest.main()
