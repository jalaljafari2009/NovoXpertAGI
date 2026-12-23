# SPDX-License-Identifier: MIT
"""Roadmap step 2: the mixed replay reproduces byte for byte and follows the frozen manifest."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

from mixed_replay import (MANIFEST, OUTPUTS, REFERENCE, ROOT, ReplayError, _validator,
                          load, main, replay, table)
from strategy_replay import BUDGETS, POLICIES, REFERENCE as STRATEGY

OUTCOMES = [f'{p}_{b}{s}' for b in BUDGETS for p in POLICIES for s in ('', '_ops')]


def rows(data):
    return list(csv.DictReader(data.decode('utf-8').splitlines()))


class MixedReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = replay()
        cls.manifest = json.loads(MANIFEST.read_bytes())
        cls.trials = rows(cls.files['trials.csv'])
        cls.report = json.loads(cls.files['summary.json'])

    def test_all_outputs_match(self):
        self.assertEqual(set(self.files), set(OUTPUTS))
        for name, data in self.files.items():
            with self.subTest(file=name):
                self.assertEqual(data, (REFERENCE / name).read_bytes())

    def test_mixes_follow_the_frozen_manifest(self):
        mixes = self.manifest['mixes']
        by_mix = defaultdict(list)
        for row in self.trials:
            by_mix[int(row['mix'])].append(row)
        self.assertEqual(sorted(by_mix), [0, 25, 50, 75, 100])
        for percent, part in by_mix.items():
            related = 120 * percent // 100
            expected = mixes['related_order'][:related] + mixes['unrelated_order'][:120 - related]
            self.assertEqual([r['task'] for r in part], expected)
            self.assertEqual([int(r['slot']) for r in part], list(range(1, 121)))
            self.assertEqual(sum(r['relation'] == 'related' for r in part), related)
        families = {r['family'] for r in self.trials}
        self.assertNotIn('lab-compositions', families)
        self.assertNotIn('lab-unsupported', families)
        self.assertEqual(self.manifest['splits']['evaluation']['status'], 'missing')

    def test_overlap_matches_strategy_replay(self):
        # Wrapped and lab-other tasks also ran in the strategy replay. Same semantics,
        # same outcomes and operation counts.
        with (STRATEGY / 'trials.csv').open(encoding='utf-8') as f:
            reference = {(r['group'], r['task']): r for r in csv.DictReader(f)}
        compared = set()
        for row in self.trials:
            family, number = row['task'].rsplit(':', 1)
            group = {'lab-other': 'other'}.get(family, 'wrapped' if family.startswith('wrapped-')
                                               else None)
            if group:
                old = reference[group, number]
                self.assertEqual([row[k] for k in OUTCOMES], [old[k] for k in OUTCOMES], row['task'])
                compared.add(row['task'])
        self.assertEqual(len(compared), 150)

    def test_nested_mixes_share_one_outcome(self):
        seen = {}
        for row in self.trials:
            outcome = [row[k] for k in OUTCOMES]
            self.assertEqual(seen.setdefault(row['task'], outcome), outcome)
        self.assertEqual(len(seen), 240)

    def test_metrics_and_pairs(self):
        self.assertEqual(self.report['primary_budget'], 600)
        scores = self.report['rows']
        self.assertEqual(len(scores), 30)
        personal = {(r['mix'], r['budget']): r['passed'] for r in scores
                    if r['policy'] == 'personal'}
        for r in scores:
            self.assertEqual(r['assigned'], 120)
            self.assertEqual(r['related'], 120 * r['mix'] // 100)
            self.assertEqual(r['assigned'], r['accepted'] + r['abstained'])
            self.assertEqual(r['accepted'], r['passed'] + r['hidden_fail'])
            self.assertEqual(r['passed'] - personal[r['mix'], r['budget']],
                             r['wins_vs_personal'] - r['losses_vs_personal'])
            self.assertEqual(r['paired_difference_vs_personal'],
                             (r['wins_vs_personal'] - r['losses_vs_personal']) / 120)
        family = rows(self.files['families.csv'])
        for r in scores:
            part = [f for f in family if (int(f['mix']), int(f['budget']), f['policy'])
                    == (r['mix'], r['budget'], r['policy'])]
            for key in ('assigned', 'passed', 'hidden_fail', 'abstained',
                        'wins_vs_personal', 'losses_vs_personal', 'ops'):
                self.assertEqual(sum(int(f[key]) for f in part), r[key], key)
        data = [(r['passed'], r['hidden_fail'], r['abstained'],
                 r['wins_vs_personal'], r['losses_vs_personal']) for r in scores]
        self.assertEqual(data, [
            (14, 9, 97, 0, 0), (7, 5, 108, 1, 8), (10, 9, 101, 0, 4),
            (39, 14, 67, 0, 0), (19, 11, 90, 2, 22), (36, 14, 70, 0, 3),
            (13, 7, 100, 0, 0), (11, 4, 105, 6, 8), (9, 7, 104, 0, 4),
            (36, 10, 74, 0, 0), (39, 10, 71, 25, 22), (35, 10, 75, 0, 1),
            (10, 5, 105, 0, 0), (17, 5, 98, 14, 7), (5, 6, 109, 0, 5),
            (30, 8, 82, 0, 0), (51, 12, 57, 40, 19), (29, 8, 83, 0, 1),
            (5, 2, 113, 0, 0), (22, 6, 92, 20, 3), (4, 3, 113, 2, 3),
            (25, 5, 90, 0, 0), (61, 11, 48, 55, 19), (27, 5, 88, 2, 0),
            (3, 1, 116, 0, 0), (21, 6, 93, 20, 2), (4, 2, 114, 2, 1),
            (22, 5, 93, 0, 0), (67, 13, 40, 63, 18), (24, 5, 91, 2, 0),
        ])

    def test_losses_concentrate_in_unrelated_tasks_and_the_personal_cluster(self):
        # At 1,500 operations every loss of shared_6 against personal lies either on an
        # unrelated task or in the cluster built around the personal triple.
        personal_cluster = 'wrapped-collapse+casefold+dash_spaces'
        losses, per_mix = defaultdict(int), defaultdict(int)
        for row in self.trials:
            if row['personal_1500'] == 'pass' and row['shared_6_1500'] != 'pass':
                per_mix[int(row['mix'])] += 1
                self.assertTrue(row['family'] == personal_cluster
                                or row['relation'] == 'unrelated', row['task'])
                if row['mix'] in ('0', '100'):
                    losses[row['family']] += 1
        self.assertEqual(dict(per_mix), {0: 22, 25: 22, 50: 19, 75: 19, 100: 18})
        self.assertEqual(dict(losses), {personal_cluster: 18, 'dev-unrelated-v1': 14,
                                        'lab-other': 8})

    def test_drifted_manifests_are_refused(self):
        gen = _validator()
        original = MANIFEST.read_bytes()

        def corrupt(change):
            manifest = json.loads(original)
            change(manifest)
            return gen.encode(manifest)

        def edit_program(m):
            fam = next(f for f in m['families'] if f['id'] == 'dev-unrelated-v1')
            fam['tasks'][0]['program'] = 'casefold uppercase strip_edges'
            fam['digest'] = gen._digest(fam['tasks'])

        def claim_independent(m):
            next(f for f in m['families'] if f['id'] == 'lab-other')['independent'] = True

        def reorder(m):
            order = m['mixes']['unrelated_order']
            order[0], order[1] = order[1], order[0]

        for name, change in {'program': edit_program, 'independent': claim_independent,
                             'order': reorder}.items():
            with self.subTest(case=name), self.assertRaises(ReplayError):
                load(corrupt(change))
        with self.assertRaises(ReplayError):
            load(b'not json')
        self.assertEqual(len(load(original)[3]), 240)

    def test_out_refuses_an_existing_directory(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit) as stop:
                main(['--out', tmp])
            self.assertEqual(stop.exception.code, 2)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_table_reports_both_denominators(self):
        text = table(self.files['summary.json'])
        first = text.splitlines()[1].split()
        self.assertEqual(first[:4], ['0%', '600', 'personal', '14'])
        self.assertIn('9/23', first)
        self.assertIn('9/120', first)
        empty = dict(self.report, rows=[dict(self.report['rows'][0], passed=0, hidden_fail=0,
                                             accepted=0, abstained=120, wrong_per_accept=None)])
        self.assertIn('undefined', table(json.dumps(empty).encode()))

    def test_check_runs_from_the_repository_root(self):
        result = subprocess.run([sys.executable, '-B', str(Path(__file__).with_name('mixed_replay.py')),
                                 '--check'], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('matches all 4 reference files', result.stdout)


if __name__ == '__main__':
    unittest.main()
