# SPDX-License-Identifier: MIT
"""Fixed budgets, no model. Held-out labels are only used for scoring."""
import csv
import json
from pathlib import Path
from collections import Counter
from skills import Registry, mine, prepare, release, execute, search
from fixtures import history, clients, make_tasks

LEVELS = (100, 300, 600, 1500)
PRIMARY = 600


def aggregate():
    sources = clients()
    ring = Registry(sources)
    personal = mine(history("recipient", [0]))
    libraries = {'base': (), 'personal': personal}
    packets = []
    for i, (site, rows) in enumerate(sources.items(), 1):
        for candidate in mine(rows):
            # Synthetic approvals are explicit. Never auto-approve private histories in production.
            blob = release(candidate, approved=prepare(candidate))
            ring.submit(site, blob)
            packets.append(blob)
        if i in (3, 6):
            libraries['shared_' + str(i)] = tuple(sorted(set(personal) | set(ring.candidates())))
    return libraries, packets


def measure():
    libs, packets = aggregate()
    tasks = make_tasks()
    results = []
    for budget in LEVELS:
        for arm, library in libs.items():
            for group, number, _, x, y, h, hy in tasks:
                trial = search(x, y, library, budget=budget)
                status = 'abstain' if trial.path is None else (
                    'pass' if execute(trial.path, h) == hy else 'hidden_fail')
                results.append(dict(budget=budget, arm=arm, skills=len(library),
                                    group=group, task=number, status=status,
                                    operations=trial.work, states=trial.states,
                                    program=' '.join(trial.path or ())))
    return libs, packets, results


def summarize(rows):
    out = []
    for budget in LEVELS:
        for arm in dict.fromkeys(r['arm'] for r in rows):
            for group in ('all', 'compositions', 'other', 'unsupported'):
                parts = [r for r in rows if r['budget'] == budget and r['arm'] == arm and
                       (group == 'all' or r['group'] == group)]
                counts = Counter(r['status'] for r in parts)
                out.append(dict(budget=budget, arm=arm, group=group, n=len(parts),
                          passed=counts['pass'], abstained=counts['abstain'],
                          held_out_fail=counts['hidden_fail'],
                          ops=sum(r['operations'] for r in parts)))
    return out


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    labs, packets, rows = measure()
    summary = summarize(rows)
    root = Path(__file__).resolve().parent / 'results'
    root.mkdir(exist_ok=True)
    write_csv(root / 'trials.csv', rows)
    write_csv(root / 'summary.csv', summary)
    (root / 'shared.json').write_text(json.dumps([json.loads(p) for p in sorted(set(packets))], indent=2) + '\n')
    print('Library sizes:', {k: len(v) for k, v in labs.items()})
    for row in summary:
        if row['group'] == 'all' or row['budget'] == PRIMARY:
            print(*row.values())
