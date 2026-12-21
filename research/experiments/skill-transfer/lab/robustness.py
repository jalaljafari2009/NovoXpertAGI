# SPDX-License-Identifier: MIT
"""Secondary checks. Declared after the first run, exploratory only."""
import json
import random
import statistics
from pathlib import Path
from skills import execute, search
from experiment import PRIMARY, aggregate, write_csv
from fixtures import PUBLIC_CAL, VISIBLE, HIDDEN, history, clients, make_tasks


def unique_targets(tasks):
    # Only the evaluator sees output fingerprints. Equal finite outputs cannot prove equivalence.
    training = list(clients().values()) + [history('recipient', [0])]
    probe = VISIBLE + HIDDEN + PUBLIC_CAL
    seen = {execute(r.program, probe) for rows in training for r in rows}
    keep = []
    for task in tasks:
        g, t, p, *_ = task
        if p is None:
            keep.append(task)
            continue
        signature = execute(p, probe)
        if signature not in seen:
            keep.append(task)
            seen.add(signature)
    return keep


def random_library(libs, seed):
    personal = libs['personal']
    ref = libs['shared_6']
    ops = [op for skill in ref if skill not in personal for op in skill]
    rng = random.Random(seed)
    for _ in range(1000):
        rng.shuffle(ops)
        parts = {tuple(ops[i:i + 3]) for i in range(0, len(ops), 3)}
        if len(parts) == len(ref) - len(personal) and parts.isdisjoint(ref):
            return tuple(sorted(set(personal) | parts))
    raise RuntimeError('No eligible shuffle')


def grade(task, lib, budget=PRIMARY):
    # Neither the hidden labels nor the real target trace is passed to the solver.
    grp, ident, _, x, y, h, hy = task
    query = search(x, y, lib, budget=budget)
    ok = bool(query.path is not None and execute(query.path, h) == hy)
    return ok, query.work


def evaluate():
    libs, _ = aggregate()
    tasks = make_tasks()
    unique = unique_targets(tasks)
    compare = {}
    for key, lib in libs.items():
        compare[key] = sum(grade(t, lib)[0] for t in unique)
    ablation = []
    for t in tasks:
        group, n, p, *_ = t
        if group != 'compositions':
            continue
        one, two = p[:3], p[3:]
        row = {'task': n}
        for name, lib in [('neither', ()), ('first', (one,)), ('second', (two,)), ('both', (one, two))]:
            ok, ops = grade(t, lib)
            row[name] = int(ok)
            row[name + '_ops'] = ops
        ablation.append(row)
    shuffles = []
    for seed in range(20):
        lib = random_library(libs, seed)
        shuffles.append(dict(seed=seed, passes=sum(grade(t, lib)[0] for t in tasks)))
    counts = [r['passes'] for r in shuffles]
    comp = {k: sum(row[k] for row in ablation) for k in ['neither', 'first', 'second', 'both']}
    comb = sum(bool(r['both']) and not (r['first'] or r['second'] or r['neither']) for r in ablation)
    pairs = [(grade(t, libs['personal'])[0], grade(t, libs['shared_6'])[0]) for t in tasks]
    out = dict(budget=PRIMARY, filtered_n=len(unique), filtered_pass=compare,
             shuffled_trials=len(shuffles), shuffled_pass_min=min(counts),
             shuffled_pass_max=max(counts), shuffled_pass_mean=statistics.mean(counts),
             oracle_pair_diagnostic=comp, only_combination_passes=comb,
             newly_solved=sum(b and not a for a, b in pairs),
             lost_solutions=sum(a and not b for a, b in pairs),
             both_solve=sum(a and b for a, b in pairs))
    return out, shuffles, ablation


if __name__ == '__main__':
    out, shuffles, ablation = evaluate()
    root = Path(__file__).resolve().parent / 'results'
    root.mkdir(exist_ok=True)
    write_csv(root / 'shuffles.csv', shuffles)
    write_csv(root / 'paired_interventions.csv', ablation)
    encoded = json.dumps(out, indent=2)
    (root / 'secondary.json').write_text(encoded + '\n')
    print(encoded)
