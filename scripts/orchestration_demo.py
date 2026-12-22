# SPDX-License-Identifier: MIT
"""Run the synthetic orchestration cases. No private inputs are accepted."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.orchestration.planning import search
from core.orchestration.evidence import LocalHistory
from research.experiments.orchestration.catalogue import fixed, preview, suite, summary

REFERENCE = ROOT / "research/experiments/orchestration/outcomes.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planner", choices=["native", "fixed", "goapauto"], default="native")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Compare with the reviewed outcomes")
    mode.add_argument("--trace", action="store_true", help="Print structured decisions and receipts")
    mode.add_argument("--replay-demo", action="store_true",
                      help="Restore a private journal in a new process (temporary directory)")
    parser.add_argument("--journal-phase", nargs=2, metavar=("PHASE", "PATH"),
                        help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.journal_phase:
        return journal_phase(*args.journal_phase)
    if args.replay_demo:
        return replay_demo()
    if args.planner == "goapauto":
        from adapters.goapauto_bridge.solver import search_goap
        solver = search_goap
    else:
        solver = fixed if args.planner == "fixed" else search
    try:
        rows = suite(solver)
    except ModuleNotFoundError as exc:
        if args.planner != "goapauto":
            raise
        parser.error(f"{exc}. See adapters/goapauto_bridge/README.md for optional setup.")
    observed = summary(rows)
    if args.check:
        ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
        key = "fixed" if args.planner == "fixed" else "native"
        expected = {**ref["shared"], **ref[key]}
        if observed != expected:
            changed = sorted(k for k in set(expected) | set(observed)
                             if expected.get(k) != observed.get(k))
            raise SystemExit(f"Unexpected outcomes in {changed}")
        print(f"{args.planner}: {len(rows)} outcomes and step sequences match.")
    elif args.trace:
        print(json.dumps(rows, sort_keys=True, indent=2))
    else:
        print(f"{args.planner} | invented data | action units exclude planner overhead")
        for name, row in observed.items():
            print(f"{name:18} {row['status']:20} {row['units']}  "
                  f"{row['preview'] or '-':4} {' -> '.join(row['steps'])}")


# Each case: (label, journal owner, task, value, role). The first runs before the restart.
PHASES = {
    "before": [("007 identifier", "owner-a", "t1", "007", "identifier")],
    "after": [("042 identifier, same owner", "owner-a", "t2", "042", "identifier"),
              ("042 quantity, same owner", "owner-a", "t3", "042", "quantity"),
              ("042 identifier, another owner", "owner-b", "t4", "042", "identifier")],
}


def journal_phase(phase, path):
    """Run one phase in its own process. Print summaries only, never raw inputs."""
    from core.orchestration.journal import Journal, JournalHistory
    rows = []
    with Journal(path) as journal:
        for label, owner, task, value, role in PHASES[phase]:
            history = JournalHistory(journal, owner, task)
            row = preview(value, role, history, recorder=history.record)
            journal.audit(owner)
            rows.append([label, row["status"], row["units"], row["preview"],
                         [e["skill"] for e in row["trace"]]])
    print(json.dumps(rows))


def replay_demo():
    """Compare a restored private journal with one uninterrupted in-memory history."""
    memory = LocalHistory()
    expected = []
    for phase in ("before", "after"):
        for label, owner, task, value, role in PHASES[phase]:
            row = preview(value, role, memory if owner == "owner-a" else LocalHistory())
            expected.append([label, row["status"], row["units"], row["preview"],
                             [e["skill"] for e in row["trace"]]])
    observed = []
    with TemporaryDirectory(prefix="novo-journal-") as tmp:
        path = str(Path(tmp) / "journal.sqlite")
        for phase in ("before", "after"):
            result = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()),
                                     "--journal-phase", phase, path],
                                    capture_output=True, text=True, check=True)
            observed.extend(json.loads(result.stdout))
            if phase == "before":
                print("process 1 exited; a new process reopens the journal")
    print("restored journal | invented data | action units exclude planner overhead")
    for label, status, units, value, steps in observed:
        print(f"{label:31} {status:9} {units}  {value or '-':4} {' -> '.join(steps)}")
    if observed != expected:
        raise SystemExit("restored outcomes differ from the uninterrupted history")
    print("restored outcomes match the uninterrupted in-memory history")


if __name__ == "__main__":
    main()
