# SPDX-License-Identifier: MIT
"""Compare two reviewed external sources with local synthetic behavior, offline."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.orchestration.model import View
from core.orchestration.planning import project
from research.experiments.orchestration.catalogue import suite, summary


def checked_copy(root, dest, record):
    # Copy only reviewed Python source bytes. Hash checks cannot establish trust.
    for name, expected in record["sha256"].items():
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Invalid source path")
        data = (root / relative).read_bytes()
        if sha256(data).hexdigest() != expected:
            raise SystemExit(f"Source drift in {record['id']}/{name}")
        if name.endswith(".py"):
            target = dest / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)


def compare_missing():
    with redirect_stdout(StringIO()):
        import gtpyhop as gt

    fields = ("checked", "localized", "preview")
    for mask in range(8):
        facts = frozenset(name for i, name in enumerate(fields) if mask & (1 << i))
        view = View(facts, frozenset(fields), frozenset(), frozenset(), 0)
        _, gaps = project(view, ())
        state = gt.State("local", present={k: k in facts for k in fields})
        goal = gt.Multigoal("ready", present=dict.fromkeys(fields, True))
        proposed = gt.m_split_multigoal(state, goal)
        if proposed and proposed[-1] is not goal:
            raise SystemExit("Expected a joint goal recheck")
        missing = tuple(sorted("missing:" + name for _, name, value in proposed[:-1] if value))
        if gaps != missing or bool(gaps) != bool(proposed):
            raise SystemExit(f"Different missing goals for mask {mask}")
    print("GTPyhop: all eight subsets agree on outstanding goals.")


def compare_plans():
    from adapters.goapauto_bridge.solver import search_goap
    native = suite()
    other = suite(search_goap)
    if summary(native) != summary(other):
        raise SystemExit("Planner outcomes, costs or executed steps differ")
    print("goapauto: ten cases match native outcomes, action costs and steps.")
    for name, rows in (("native", native), ("goapauto", other)):
        print(name, "reported node expansions:", sum(row["expanded"] for row in rows.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goapauto", type=Path, help="Reviewed goapauto source root")
    parser.add_argument("--gtpyhop", type=Path, help="Reviewed GTPyhop source root")
    args = parser.parse_args()
    if not (args.goapauto or args.gtpyhop):
        parser.error("Select at least one reviewed source tree")
    inventory = ROOT / "docs/architecture/source-pins.json"
    pins = {s["id"]: s for s in json.loads(inventory.read_text("utf-8"))["sources"]}
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp)
        for name, source in vars(args).items():
            if source:
                checked_copy(source, dest, pins[name])
        sys.path[:0] = [str(dest / "src"), str(dest)]
        if args.gtpyhop:
            compare_missing()
        if args.goapauto:
            compare_plans()


if __name__ == "__main__":
    main()
