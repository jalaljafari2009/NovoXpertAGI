# SPDX-License-Identifier: MIT
"""Run the synthetic orchestration cases. No private inputs are accepted."""
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.orchestration.planning import search
from research.experiments.orchestration.catalogue import fixed, suite, summary

REFERENCE = ROOT / "research/experiments/orchestration/outcomes.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planner", choices=["native", "fixed", "goapauto"], default="native")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Compare with the reviewed outcomes")
    mode.add_argument("--trace", action="store_true", help="Print structured decisions and receipts")
    args = parser.parse_args()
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


if __name__ == "__main__":
    main()
