# SPDX-License-Identifier: MIT
"""Replay two post hoc search comparisons. Only the grader receives held-out examples."""
import argparse
import csv
import io
import json
from itertools import permutations
from pathlib import Path

from experiment import aggregate
from fixtures import HIDDEN, PUBLIC_CAL, VISIBLE, clients, history, make_tasks
from skills import OPS, execute, search

REFERENCE = Path(__file__).resolve().parent / 'strategy_results'
BUDGETS = (600, 1500)
POLICIES = ('personal', 'shared_6', 'probe')


def wrapped_programs(shared):
    """Keep the first new output vector on the ten public inputs, in generation order."""
    inputs = PUBLIC_CAL + VISIBLE
    seen = {execute(t[2], inputs) for t in make_tasks() if t[2] is not None}
    for rows in [*clients().values(), history('recipient', [0])]:
        seen.update(execute(r.program, inputs) for r in rows)
    for triple in shared:
        for before, after in permutations(sorted(set(OPS) - set(triple)), 2):
            program = (before,) + triple + (after,)
            signature = execute(program, inputs)
            if signature not in seen:
                seen.add(signature)
                yield program


def solve(x, y, libraries, policy, budget):
    """Return the first visible match and the cost, including unsuccessful probes."""
    spent = 0
    if policy == 'probe':
        for first in libraries['shared_6']:
            if spent + len(first) > budget:
                return None, spent
            intermediate = execute(first, x)
            spent += len(first)
            if intermediate == y:
                return first, spent
            for second in libraries['shared_6']:
                if spent + len(second) > budget:
                    return None, spent
                result = execute(second, intermediate)
                spent += len(second)
                if result == y:
                    return first + second, spent
        policy = 'personal'
    trial = search(x, y, libraries[policy], budget=budget - spent)
    return trial.path, spent + trial.work


def score(task, libraries):
    group, number, _, x, y, h, hy = task
    row = {'group': group, 'task': number}
    for budget in BUDGETS:
        for policy in POLICIES:
            key = f'{policy}_{budget}'
            path, work = solve(x, y, libraries, policy, budget)
            if not 0 <= work <= budget:
                raise ValueError('search budget exceeded')
            row[key] = 'abstain' if path is None else (
                'pass' if execute(path, h) == hy else 'hidden_fail')
            row[key + '_ops'] = work
    return row


def summarize(rows, budget, policy):
    key = f'{policy}_{budget}'
    baseline = f'personal_{budget}'
    n = len(rows)
    passed = sum(r[key] == 'pass' for r in rows)
    wrong = sum(r[key] == 'hidden_fail' for r in rows)
    accepted = passed + wrong
    wins = sum(r[key] == 'pass' and r[baseline] != 'pass' for r in rows)
    losses = sum(r[key] != 'pass' and r[baseline] == 'pass' for r in rows)
    return dict(assigned=n, passed=passed, hidden_fail=wrong, abstained=n - accepted,
                accepted=accepted, wrong_per_accept=wrong / accepted if accepted else None,
                wrong_per_assigned=wrong / n, wins_vs_personal=wins,
                losses_vs_personal=losses, ops=sum(r[key + '_ops'] for r in rows))


def csv_bytes(rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode('utf-8')


def replay():
    libraries, _ = aggregate()
    original = [score(t, libraries) for t in make_tasks()]
    manifest, wrapped = [], []
    for number, program in enumerate(wrapped_programs(libraries['shared_6']), 1):
        manifest.append(dict(task=number, program=' '.join(program)))
        task = ('wrapped', number, program, VISIBLE, execute(program, VISIBLE),
                HIDDEN, execute(program, HIDDEN))
        wrapped.append(score(task, libraries))
    summary = [
        dict(suite=suite, budget=b, policy=p, **summarize(rows, b, p))
        for suite, rows in [('original', original), ('wrapped', wrapped)]
        for b in BUDGETS for p in POLICIES
    ]
    return {'wrapped.csv': csv_bytes(manifest),
            'trials.csv': csv_bytes(original + wrapped),
            'summary.json': (json.dumps(summary, indent=2) + '\n').encode('utf-8')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true', help='compare reference bytes in memory')
    action.add_argument('--out', type=Path, help='create a new output directory')
    args = parser.parse_args()
    if args.check:
        mismatches = [name for name, data in replay().items()
                      if (REFERENCE / name).read_bytes() != data]
        if mismatches:
            parser.error('replay differs in ' + ', '.join(mismatches))
        print('Strategy replay matches all three reference files.')
    else:
        if args.out.exists():
            parser.error('choose a new output directory')
        artifacts = replay()
        args.out.mkdir()
        for name, data in artifacts.items():
            with (args.out / name).open('xb') as f:
                f.write(data)


if __name__ == '__main__':
    main()
