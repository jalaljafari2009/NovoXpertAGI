# SPDX-License-Identifier: MIT
"""Per-cluster counts and cluster-bootstrap intervals for the wrapped strategy replay.

The 364 wrapped tasks are built around six middle triples, so they form six clusters.
This script reads the frozen replay files, groups the wrapped tasks by middle triple
and resamples whole clusters, never single tasks. It reads CSV files only and runs
offline with the standard library.
"""
import argparse
import csv
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIALS = HERE / 'strategy_results' / 'trials.csv'
WRAPPED = HERE / 'strategy_results' / 'wrapped.csv'
REFERENCE = HERE / 'cluster_results' / 'cluster_intervals.json'
BUDGETS = (600, 1500)
POLICIES = ('personal', 'shared_6', 'probe')
SEED = 20260101
RESAMPLES = 10000


def load(trials=TRIALS, wrapped=WRAPPED):
    """Return {middle triple: [trial row, ...]} for the wrapped suite, in task order."""
    with Path(wrapped).open(encoding='utf-8', newline='') as f:
        middle = {r['task']: ' '.join(r['program'].split()[1:4]) for r in csv.DictReader(f)}
    clusters = {}
    with Path(trials).open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            if row['group'] == 'wrapped':
                clusters.setdefault(middle[row['task']], []).append(row)
    if sum(map(len, clusters.values())) != len(middle):
        raise ValueError('trials and manifest disagree on the wrapped tasks')
    return dict(sorted(clusters.items()))


def counts(rows, policy, budget):
    key, base = f'{policy}_{budget}', f'personal_{budget}'
    return dict(
        tasks=len(rows),
        passed=sum(r[key] == 'pass' for r in rows),
        hidden_fail=sum(r[key] == 'hidden_fail' for r in rows),
        wins_vs_personal=sum(r[key] == 'pass' and r[base] != 'pass' for r in rows),
        losses_vs_personal=sum(r[key] != 'pass' and r[base] == 'pass' for r in rows),
    )


def difference(cells):
    """Pass-rate difference against personal search, pooled over the given clusters."""
    return sum(c['wins_vs_personal'] - c['losses_vs_personal'] for c in cells) / sum(
        c['tasks'] for c in cells)


def cluster_bootstrap(cells, seed=SEED, resamples=RESAMPLES):
    """Percentile 95% interval from resampling clusters with replacement."""
    rng = random.Random(seed)
    k = len(cells)
    stats, distinct = [], set()
    for _ in range(resamples):
        picks = [rng.randrange(k) for _ in range(k)]
        distinct.add(tuple(sorted(picks)))
        stats.append(difference([cells[i] for i in picks]))
    stats.sort()
    low = stats[int(0.025 * resamples)]
    high = stats[int(0.975 * resamples) - 1]
    return low, high, len(distinct)


def analyze(clusters=None):
    clusters = load() if clusters is None else clusters
    results = []
    for budget in BUDGETS:
        for policy in POLICIES:
            cells = [counts(rows, policy, budget) for rows in clusters.values()]
            entry = dict(budget=budget, policy=policy,
                         clusters=[dict(middle_triple=name, **cell)
                                   for name, cell in zip(clusters, cells)],
                         total={k: sum(c[k] for c in cells) for k in cells[0]})
            if policy != 'personal':
                low, high, distinct = cluster_bootstrap(cells)
                entry['pass_rate_difference'] = dict(
                    estimate=round(difference(cells), 6), low=round(low, 6),
                    high=round(high, 6), level=0.95, method='percentile cluster bootstrap',
                    seed=SEED, resamples=RESAMPLES, distinct_resamples=distinct)
            results.append(entry)
    return dict(suite='wrapped', cluster_key='middle triple', clusters=len(clusters),
                tasks=sum(map(len, clusters.values())), results=results)


def render(report):
    return (json.dumps(report, indent=2) + '\n').encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true', help='compare with the frozen output')
    action.add_argument('--out', type=Path, help='write a new file that does not yet exist')
    args = parser.parse_args()
    report = analyze()
    if args.check:
        if REFERENCE.read_bytes() != render(report):
            parser.error('cluster intervals differ from ' + REFERENCE.name)
        for entry in report['results']:
            interval = entry.get('pass_rate_difference')
            if interval:
                print(f"{entry['policy']:>8} at {entry['budget']:>4}: "
                      f"{interval['estimate']:+.3f} [{interval['low']:+.3f}, {interval['high']:+.3f}]")
        print('Cluster intervals match the frozen reference.')
    else:
        with args.out.open('xb') as f:
            f.write(render(report))


if __name__ == '__main__':
    main()
