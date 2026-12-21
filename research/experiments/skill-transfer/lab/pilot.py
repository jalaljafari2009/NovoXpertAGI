# SPDX-License-Identifier: MIT
"""Local-only descriptive scorecard for a real paired study. No model calls or telemetry."""
import argparse
import csv
import json
from pathlib import Path

ARMS = ('control', 'personal', 'shared')
KEYS = ('cohort', 'repo_family', 'task', 'arm')
FLAGS = ('passed_holdout', 'regression', 'human_help', 'stopped', 'unauthorized_export')
COSTS = ('local_calls', 'remote_calls', 'tokens', 'human_seconds', 'cpu_seconds', 'gpu_seconds', 'wall_seconds')
FIELDS = KEYS + FLAGS + COSTS


def score(rows):
    records = {}
    for i, r in enumerate(rows, 2):
        if set(r) != set(FIELDS) or any(r[k] is None or not r[k].strip() for k in FIELDS):
            raise ValueError(f'Row {i} incomplete or unknown columns')
        if r['arm'] not in ARMS:
            raise ValueError(f'Row {i} unknown arm')
        key = tuple(r[k] for k in KEYS)
        if key in records:
            raise ValueError(f'Duplicate row {i}')
        v = {k: int(r[k]) for k in FLAGS + COSTS}
        if any(v[k] not in (0, 1) for k in FLAGS) or min(v.values()) < 0:
            raise ValueError(f'Invalid counters at row {i}')
        calls = v['local_calls'] + v['remote_calls']
        if (v['tokens'] and not calls) or (v['stopped'] and v['passed_holdout']):
            raise ValueError(f'Inconsistent counters at row {i}')
        if v['human_seconds'] > 0 and not v['human_help']:
            raise ValueError(f'Unreported human help in row {i}')
        v['correct'] = int(bool(v['passed_holdout']) and not v['regression'] and not v['stopped'])
        v['independent'] = int(v['correct'] and not calls and not v['human_help'] and not v['unauthorized_export'])
        v['any_model'] = int(calls > 0)
        records[key] = v
    if not records:
        raise ValueError('No observations. Enter real results for all three arms.')
    samples = {k[:3] for k in records}
    if any((*sample, arm) not in records for sample in samples for arm in ARMS):
        raise ValueError('Missing arm. Keep stopped and referred tasks in the denominator.')
    result = {}
    for cohort in sorted({k[0] for k in samples}):
        cases = sorted(s for s in samples if s[0] == cohort)
        report = {}
        for arm in ARMS:
            data = [records[(*sample, arm)] for sample in cases]
            n = len(data)
            total = {k: sum(x[k] for x in data) for k in data[0]}
            report[arm] = dict(
                n=n, ratio_solo=total['independent'] / n,
                ratio_correct=total['correct'] / n, ratio_using_model=total['any_model'] / n,
                tokens_per_correct=total['tokens'] / total['correct'] if total['correct'] else None,
                totals=total,
            )
        report['delta_shared_vs_personal_pp'] = {
            k: 100 * (report['shared'][k] - report['personal'][k])
            for k in ('ratio_solo', 'ratio_correct', 'ratio_using_model')
        }
        report['safety_hold'] = any(report[k]['totals']['unauthorized_export'] for k in ARMS)
        report['families'] = len({case[1] for case in cases})
        result[cohort] = report
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('csv_file', type=Path)
    args = ap.parse_args()
    with args.csv_file.open(newline='', encoding='utf-8-sig') as f:
        print(json.dumps(score(csv.DictReader(f)), indent=2, ensure_ascii=False))
