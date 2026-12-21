# SPDX-License-Identifier: MIT
"""Paired skill availability audit for the public NovoXpertAGI text lab.
Run from a reviewed checkout. No network, credentials or model are required.
Run with --check to verify the reference files, or --out DIR for a new run.
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
OUTPUTS = ("paired.csv", "effects.csv", "inputs.json")


def save_csv(dst, records):
    with dst.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def run(lab, out):
    """Rebuild the full and six reduced searches against one reviewed lab."""
    sys.path.insert(0, str(lab))
    try:
        from experiment import aggregate
        from fixtures import HIDDEN, VISIBLE, make_tasks
        from skills import execute, search
        from strategy_replay import wrapped_programs
    finally:
        sys.path.pop(0)

    libs, _ = aggregate()
    full = tuple(libs["shared_6"])
    assert len(full) == len(set(full)) == 6
    personal = set(libs["personal"])
    tasks = list(make_tasks())
    for idx, program in enumerate(wrapped_programs(full), 1):
        tasks.append(("wrapped", idx, program, VISIBLE, execute(program, VISIBLE),
                      HIDDEN, execute(program, HIDDEN)))
    with (lab / "strategy_results" / "trials.csv").open(encoding="utf-8") as fh:
        original = list(csv.DictReader(fh))
    reference = {(r["group"], int(r["task"])): r for r in original}
    assert len(reference) == len(original) == len(tasks) == 430
    assert set(reference) == {(t[0], int(t[1])) for t in tasks}

    def grade(task, available, limit):
        _, _, _, inputs, targets, withheld_inputs, withheld_targets = task
        ans = search(inputs, targets, available, budget=limit)
        assert 0 <= ans.work <= limit
        if ans.path is None:
            return "abstain", ans.work
        correct = execute(ans.path, withheld_inputs) == withheld_targets
        return ("pass" if correct else "hidden_fail"), ans.work

    rows, results = [], []
    for limit in (600, 1500):
        complete = [grade(t, full, limit) for t in tasks]
        for task, (status, cost) in zip(tasks, complete):
            old = reference[(task[0], int(task[1]))]
            expected = old[f"shared_6_{limit}"], int(old[f"shared_6_{limit}_ops"])
            if expected != (status, cost):
                raise SystemExit(f"Baseline mismatch for {task[:2]} at cap {limit}: "
                                 f"expected {expected}, got {(status, cost)}")
        for i, omitted in enumerate(full):
            smaller = full[:i] + full[i + 1:]
            partial = [grade(t, smaller, limit) for t in tasks]
            for suite in ("original", "wrapped"):
                pairs = []
                for t, (yes, yops), (no, nops) in zip(tasks, complete, partial):
                    g, task_no = t[:2]
                    if (g == "wrapped") != (suite == "wrapped"):
                        continue
                    row = dict(suite=suite, group=g, task=task_no, budget=limit,
                               macro=" ".join(omitted), also_personal=int(omitted in personal),
                               full=yes, without=no, ops_full=yops, ops_without=nops)
                    rows.append(row)
                    pairs.append(row)
                wins = sum(p["full"] == "pass" and p["without"] != "pass" for p in pairs)
                losses = sum(p["full"] != "pass" and p["without"] == "pass" for p in pairs)
                ok = sum(p["full"] == "pass" for p in pairs)
                reduced = sum(p["without"] == "pass" for p in pairs)
                assert ok - reduced == wins - losses
                results.append(dict(
                    suite=suite, budget=limit, macro=" ".join(omitted),
                    also_personal=int(omitted in personal), tasks=len(pairs), passes_full=ok,
                    passes_without=reduced, gains_when_present=wins, losses_when_present=losses,
                    net=wins - losses,
                    hidden_fail_full=sum(p["full"] == "hidden_fail" for p in pairs),
                    hidden_fail_without=sum(p["without"] == "hidden_fail" for p in pairs),
                ))
    assert len(rows) == 5160 and len(results) == 24
    out.mkdir(parents=True, exist_ok=True)
    save_csv(out / "paired.csv", rows)
    save_csv(out / "effects.csv", results)
    inputs = ["experiment.py", "fixtures.py", "skills.py", "strategy_replay.py",
              "strategy_results/trials.csv"]
    hashes = {s: hashlib.sha256((lab / s).read_bytes()).hexdigest() for s in inputs}
    (out / "inputs.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("860 reference status and operation counts matched. Wrote 5,160 paired comparisons.")


def main():
    if not __debug__:
        raise SystemExit("Run without -O so the reference checks are active.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", type=Path, default=HERE.parent / "lab",
                        help="Trusted Python lab directory, defaults to the sibling lab")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--out", type=Path, help="New or empty output directory")
    action.add_argument("--check", action="store_true", help="Rebuild and compare to frozen files")
    args = parser.parse_args()
    lab = args.lab.resolve(strict=True)
    if args.check:
        with TemporaryDirectory() as tmp:
            run(lab, Path(tmp))
            for name in OUTPUTS:
                if (Path(tmp) / name).read_bytes() != (HERE / "results" / name).read_bytes():
                    raise SystemExit(f"Frozen audit mismatch in {name}")
        print("All three frozen audit files match byte for byte.")
    else:
        dest = args.out.resolve()
        if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
            parser.error("Select a fresh, empty results directory.")
        run(lab, dest)


if __name__ == "__main__":
    main()
