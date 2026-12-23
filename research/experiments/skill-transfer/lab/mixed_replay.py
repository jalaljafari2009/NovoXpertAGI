# SPDX-License-Identifier: MIT
"""Roadmap step 2: equal-budget baselines on the five frozen skill-transfer-v1 mixes.

Development evidence only. The manifest is read and checked, never edited, and the
evaluation split stays sealed. Search, scoring and the summary fields come unchanged
from strategy_replay.py. Only the grader receives held-out examples.

    python -B mixed_replay.py --check
    python -B mixed_replay.py --table
    python -B mixed_replay.py --out my-mixed-replay
"""
import argparse
import csv
import hashlib
import importlib.util
import io
import json
from collections import namedtuple
from pathlib import Path

from experiment import aggregate
from fixtures import HIDDEN, VISIBLE, make_tasks
from skills import checked, execute
from strategy_replay import BUDGETS, POLICIES, csv_bytes, score, solve, summarize, wrapped_programs

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BENCHMARK = ROOT / 'research' / 'benchmarks' / 'skill-transfer-v1'
MANIFEST = BENCHMARK / 'manifest.json'
REFERENCE = HERE / 'mixed_results' / 'skill-transfer-v1'
OUTPUTS = ('trials.csv', 'summary.json', 'families.csv', 'inputs.json')
PRIMARY = 600

Task = namedtuple('Task', 'id family relation program x y h hy')


class ReplayError(ValueError):
    """The frozen manifest no longer describes this lab. No policy was run."""


def _validator():
    spec = importlib.util.spec_from_file_location('skill_transfer_v1_generate',
                                                  BENCHMARK / 'generate.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def load(raw=None):
    """Check the manifest against this lab, then rebuild every mixed assignment.

    Input rule, fixed before any policy ran on the mixes: a task from make_tasks()
    keeps its own visible and hidden examples, including the per-task substitution.
    Wrapped and dev-unrelated tasks use the unmodified VISIBLE and HIDDEN examples,
    as strategy_replay.py and generate.py do. Returns (manifest, libraries, mixes,
    tasks), where mixes is a list of (percent related, task IDs in slot order).
    """
    raw = MANIFEST.read_bytes() if raw is None else raw
    gen = _validator()
    try:
        manifest = json.loads(raw)
        gen.validate(manifest)
    except (ValueError, KeyError, TypeError) as exc:
        raise ReplayError(f'manifest rejected: {exc}') from None
    # The generator pins the hashed lab inputs, seeds, programs and mixes. Any edit
    # to the manifest or drift in the lab makes the bytes differ.
    if gen.encode(gen.build()) != raw:
        raise ReplayError('the manifest differs from the generator output for this lab')
    if (manifest['status'] != 'development-only'
            or manifest['splits']['evaluation']['status'] != 'missing'):
        raise ReplayError('this replay runs development tasks only')
    if (tuple(manifest['accounting']['caps']) != BUDGETS
            or tuple(manifest['policies']['arms']) != POLICIES):
        raise ReplayError('caps or arms differ from the replay')
    libraries, _ = aggregate()
    if manifest['policies']['library_order'] != [' '.join(t) for t in libraries['shared_6']]:
        raise ReplayError('shared library order differs from the manifest')

    original = {(t[0], int(t[1])): t for t in make_tasks()}
    wrapped = list(wrapped_programs(libraries['shared_6']))
    entries = {task['id']: (fam, task) for fam in manifest['families'] for task in fam['tasks']}

    def build(tid):
        fam, entry = entries[tid]
        if entry['program'] is None:
            raise ReplayError(f'{tid} has no program')
        ops = entry['program'].split()
        try:
            program = checked(tuple(ops), len(ops))
        except ValueError:
            raise ReplayError(f'{tid} uses an unsupported operation') from None
        number = int(tid.rsplit(':', 1)[1])
        if fam['id'].startswith('lab-'):
            source = original.get((fam['id'][4:], number))
            if source is None or source[2] != program:
                raise ReplayError(f'{tid} differs from make_tasks()')
            _, _, _, x, y, h, hy = source
        elif fam['id'].startswith('wrapped-'):
            middle = tuple(fam['id'][len('wrapped-'):].split('+'))
            if not 1 <= number <= len(wrapped) or wrapped[number - 1] != program \
                    or program[1:4] != middle:
                raise ReplayError(f'{tid} differs from wrapped_programs()')
            x, h = VISIBLE, HIDDEN
            y, hy = execute(program, x), execute(program, h)
        elif fam['id'] == 'dev-unrelated-v1':
            x, h = VISIBLE, HIDDEN
            y, hy = execute(program, x), execute(program, h)
        else:
            raise ReplayError(f'no input rule for family {fam["id"]}')
        return Task(tid, fam['id'], fam['relation'], program, x, y, h, hy)

    spec = manifest['mixes']
    size, mixes, tasks = spec['size'], [], {}
    for percent in spec['ratios_percent_related']:
        if (size * percent) % 100:
            raise ReplayError(f'{percent}% of {size} is not a whole number of tasks')
        related = size * percent // 100
        ids = spec['related_order'][:related] + spec['unrelated_order'][:size - related]
        for tid in ids:
            if tid not in tasks:
                tasks[tid] = build(tid)
        mixes.append((percent, ids))
    return manifest, libraries, mixes, tasks


def _outcomes(task, libraries):
    """Solve one task once per policy and cap with the unchanged strategy replay."""
    row = score((task.family, task.id, task.program, task.x, task.y, task.h, task.hy),
                libraries)
    return {key: value for key, value in row.items() if key not in ('group', 'task')}


def _paired(rows, budget, policy):
    counts = summarize(rows, budget, policy)
    baseline = sum(r[f'personal_{budget}'] == 'pass' for r in rows)
    counts['passes_per_assignment'] = counts['passed'] / counts['assigned']
    counts['paired_difference_vs_personal'] = (counts['passed'] - baseline) / counts['assigned']
    return counts


def replay(raw=None):
    """Return the four result files as bytes. Each task is solved once per policy and cap.

    The mixes are nested and the solver is deterministic, so a task that appears in
    several mixes reuses its single outcome.
    """
    manifest, libraries, mixes, tasks = load(raw)
    outcomes = {tid: _outcomes(task, libraries) for tid, task in tasks.items()}
    trials, summary, families = [], [], []
    for percent, ids in mixes:
        rows = []
        for slot, tid in enumerate(ids, 1):
            task = tasks[tid]
            rows.append(dict(mix=percent, slot=slot, task=tid, family=task.family,
                             relation=task.relation, **outcomes[tid]))
        trials.extend(rows)
        related = sum(r['relation'] == 'related' for r in rows)
        for budget in BUDGETS:
            for policy in POLICIES:
                summary.append(dict(mix=percent, related=related, unrelated=len(rows) - related,
                                    budget=budget, policy=policy,
                                    **_paired(rows, budget, policy)))
                for family in dict.fromkeys(r['family'] for r in rows):
                    part = [r for r in rows if r['family'] == family]
                    counts = summarize(part, budget, policy)
                    families.append(dict(
                        mix=percent, budget=budget, policy=policy, family=family,
                        relation=part[0]['relation'], assigned=counts['assigned'],
                        passed=counts['passed'], hidden_fail=counts['hidden_fail'],
                        abstained=counts['abstained'], wins_vs_personal=counts['wins_vs_personal'],
                        losses_vs_personal=counts['losses_vs_personal'], ops=counts['ops']))
    report = {
        'benchmark': manifest['benchmark'],
        'evidence': 'development only; no family is independent',
        'primary_effect': manifest['primary_effect'],
        'primary_budget': PRIMARY,
        'rows': summary,
    }
    hashes = {'manifest.json': _sha256(MANIFEST.read_bytes() if raw is None else raw)}
    hashes.update((name, _sha256((HERE / name).read_bytes()))
                  for name in manifest['inputs']['sha256'])
    return {'trials.csv': csv_bytes(trials),
            'summary.json': (json.dumps(report, indent=2) + '\n').encode('utf-8'),
            'families.csv': csv_bytes(families),
            'inputs.json': (json.dumps(hashes, indent=2) + '\n').encode('utf-8')}


def table(summary_bytes):
    """A plain-text view of summary.json for reviewers."""
    report = json.loads(summary_bytes)
    out = io.StringIO()
    out.write('mix  cap   policy    pass  hidden_fail  abstain  wins  losses  '
              'fail/returned  fail/assigned  paired_diff\n')
    for r in report['rows']:
        per_accept = ('undefined' if r['wrong_per_accept'] is None
                      else f"{r['hidden_fail']}/{r['accepted']}")
        out.write(f"{r['mix']:>3}% {r['budget']:>5} {r['policy']:<9} {r['passed']:>4} "
                  f"{r['hidden_fail']:>12} {r['abstained']:>8} {r['wins_vs_personal']:>5} "
                  f"{r['losses_vs_personal']:>7} {per_accept:>14} "
                  f"{r['hidden_fail']:>8}/{r['assigned']:<5} "
                  f"{r['paired_difference_vs_personal']:>+11.4f}\n")
    return out.getvalue()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true', help='compare reference bytes in memory')
    action.add_argument('--table', action='store_true', help='print the per-mix summary')
    action.add_argument('--out', type=Path, help='create a new output directory')
    args = parser.parse_args(argv)
    if args.out is not None and args.out.exists():
        parser.error('choose a new output directory')
    try:
        files = replay()
    except ReplayError as exc:
        parser.error(str(exc))
    if args.check:
        mismatches = [name for name in OUTPUTS
                      if not (REFERENCE / name).is_file()
                      or (REFERENCE / name).read_bytes() != files[name]]
        if mismatches:
            parser.error('replay differs in ' + ', '.join(mismatches))
        print(f'Mixed replay matches all {len(OUTPUTS)} reference files.')
    elif args.table:
        print(table(files['summary.json']), end='')
    else:
        args.out.mkdir(parents=True)
        for name in OUTPUTS:
            with (args.out / name).open('xb') as f:
                f.write(files[name])


if __name__ == '__main__':
    main()
