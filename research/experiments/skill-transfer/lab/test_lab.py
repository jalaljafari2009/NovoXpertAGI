# SPDX-License-Identifier: MIT
import json
import unittest
from collections import Counter
from skills import Registry, mine, prepare, release, decode, Record, search
from fixtures import clients, make_tasks
from experiment import aggregate, measure, summarize, PRIMARY
from robustness import random_library, unique_targets
from pilot import score, ARMS, FIELDS


class SkillTests(unittest.TestCase):
    def setUp(self):
        self.sites = clients()
        self.key = mine(self.sites['site0'])[0]
        self.msg = prepare(self.key)

    def test_public_packet_contains_no_free_text(self):
        self.assertEqual(set(json.loads(self.msg)), {'dsl', 'terms', 'ops'})
        self.assertNotIn(b'LOCAL', self.msg)
        self.assertEqual(decode(self.msg), self.key)

    def test_mit_packets(self):
        _, packets = aggregate()
        self.assertEqual(len(set(packets)), 6)
        for packet in packets:
            self.assertEqual(json.loads(packet)['terms'], 'MIT')
            self.assertRaises(ValueError, decode, packet.replace(b'MIT', b'other'))

    def test_exact_consent(self):
        self.assertRaises(PermissionError, release, self.key)
        self.assertRaises(PermissionError, release, self.key, self.msg + b' ')
        self.assertEqual(release(self.key, self.msg), self.msg)

    def test_reject_unknown_text_or_operator(self):
        for text in [b'{}', b'abc', b'a' * 257, self.msg + b' ', self.msg.replace(b'{', b'{"file":"secret",'),
                     self.msg.replace(self.key[0].encode(), b'arbitrary')]:
            self.assertRaises(ValueError, decode, text)

    def test_site_dedup_and_revocation(self):
        r = Registry(self.sites)
        for _ in range(3):
            r.submit('site0', self.msg)
        self.assertFalse(r.candidates())
        self.assertRaises(PermissionError, r.submit, 'unregistered', self.msg)
        r.submit('site5', self.msg)
        self.assertEqual(r.candidates(), (self.key,))
        r.revoke(self.key)
        self.assertFalse(r.candidates())

    def test_failed_and_repeated_trace(self):
        x = self.sites['site0'][0]
        y = self.sites['site0'][1]
        self.assertFalse(mine([x, x, x, Record(y.local_label, y.program, y.observed, ('wrong',))]))

    def test_budget_and_hidden_inputs(self):
        t = make_tasks()[0]
        selected = search(t[3], t[4], (t[2][:3], t[2][3:]), budget=600)
        self.assertLessEqual(selected.work, 600)
        self.assertTrue(selected.path)
        self.assertIsNone(search(t[3], t[4], budget=0).path)

    def test_separate_task_programs(self):
        old = {r.program for rows in clients().values() for r in rows}
        self.assertTrue(all(task[2] not in old for task in make_tasks()))
        self.assertEqual(len(unique_targets(make_tasks())), 59)

    def test_shuffle_comparison(self):
        libraries, _ = aggregate()
        shuffled = random_library(libraries, 3)
        self.assertEqual(len(shuffled), 6)
        self.assertEqual(Counter(sum(shuffled, ())), Counter(sum(libraries['shared_6'], ())))

    def test_recorded_result(self):
        libs, _, trial = measure()
        self.assertEqual([len(v) for v in libs.values()], [0, 1, 3, 6])
        self.assertTrue(all(row['operations'] <= row['budget'] for row in trial))
        scores = summarize(trial)
        totals = [r for r in scores if r['budget'] == PRIMARY and r['group'] == 'all']
        self.assertEqual([r['passed'] for r in totals], [3, 4, 13, 24])
        self.assertTrue(all(r['n'] == 66 for r in totals))


class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.cases = [dict(dict.fromkeys(FIELDS, '0'), arm=a, passed_holdout='1') for a in ARMS]

    def test_incomplete_not_ignored(self):
        self.assertRaises(ValueError, score, self.cases[:2])
        self.assertRaises(ValueError, score, self.cases + self.cases)

    def test_calls_human_and_stops(self):
        self.cases[0].update(local_calls='1', tokens='1000')
        self.cases[1].update(stopped='1', passed_holdout='0')
        out = score(self.cases)['0']
        self.assertEqual(out['control']['ratio_solo'], 0)
        self.assertEqual(out['personal']['n'], 1)
        self.assertEqual(out['delta_shared_vs_personal_pp']['ratio_solo'], 100)
        self.cases[2].update(human_help='1')
        self.assertEqual(score(self.cases)['0']['shared']['ratio_solo'], 0)

    def test_safety_hold_and_regression(self):
        self.cases[1].update(regression='1')
        self.cases[2].update(unauthorized_export='1')
        result = score(self.cases)['0']
        self.assertTrue(result['safety_hold'])
        self.assertEqual(result['shared']['ratio_solo'], 0)
        self.assertEqual(result['personal']['ratio_correct'], 0)
