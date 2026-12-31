# SPDX-License-Identifier: MIT
"""Two costs that came up in reviews of other changes, with and without the index.

  python -B research/benchmarks/world-index-1/reviews.py --out FILE

``storing``: a participant took one source back. Then that participant stores more sources, each
with one relation that was read in it, until 300, 600 or 1,200 records have been added.
``relatives``: one question in a journal where every relation is stored in both directions and
one person has 100, 200 or 400 children, each with a child of their own.

Both ways get the same journal and the same steps, and the script stops if one result differs.
Run it on a quiet computer. The sizes were committed before the first run.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import tempfile
import time
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journals  # noqa: E402
from journals import SCOPE, World, v3  # noqa: E402
from measure import Plain  # noqa: E402
from adapters.readers.origins import admit_story  # noqa: E402
from core.orchestration import world as world_module  # noqa: E402
from core.orchestration.world import Key  # noqa: E402

STORED, RELATIVES, RUNS, LAST = (300, 600, 1200), (100, 200, 400), 5, 50
WAYS = {"with": lambda: mock.patch.object(world_module, "Index", world_module.Index),
        "without": lambda: mock.patch.object(world_module, "Index", Plain)}


def store(path, records):
    """Seconds for all records, the median in ms of the last ones, and the state at the end."""
    times = []

    def source(number):
        at = time.perf_counter()
        key, outcome = admit_story(world, v3.OWNER, SCOPE, f"sent {number}", f"Text {number}.",
                                   root=f"peer:{number}", supplier="peer")
        middle = time.perf_counter()
        done = world.admit_evidence(
            Key(v3.OWNER, "from:peer", "invented/1", str(number), 1), "observation", SCOPE,
            {"head": f"A{number}", "relation": "son", "tail": f"B{number}", "source": f"sent {number}"},
            {"provider": "peer", "supplier": "peer"}, "supported", upstream=[key])
        assert outcome == done.outcome == "imported", (outcome, done)
        times.extend([middle - at, time.perf_counter() - middle])
    with World(path) as world:
        source(0)
        world.revoke_root(v3.OWNER, SCOPE, "peer:0", by="peer")
        times.clear()
        for number in range(1, records // 2 + 1):
            source(number)
        return ({"total_s": round(sum(times), 2), "last_median_ms": round(1000 * statistics.median(times[-LAST:]), 2)},
                (world.project(v3.OWNER), world.evidence(v3.OWNER, SCOPE)))


def family(_, number):
    """One child of the same person, with a child. Every relation is there in both directions."""
    top, child, grandchild = "Hub", f"C{number}", f"G{number}"
    return f"family {number}", [(top, "son", child), (child, "father", top), (child, "daughter", grandchild),
                                (grandchild, "father", child), (top, "granddaughter", grandchild),
                                (grandchild, "grandfather", top)]


def relatives(path, number):
    with World(path) as world:
        journals.teach(world)
        done = v3._teach(world, SCOPE, {"rule": ["father", "son", "brother"], "by": "Omid", "reference": "book 0"})
        assert done["ok"], done
        journals.copy_in(world, journals.rows_of(("", range(number), True), family))
        world.revoke_root(v3.OWNER, SCOPE, "nothing")          # Any write builds the index.
        return world.counts()["records"]


def ask(path, first, second):
    return v3.handle({"v": 1, "op": "ask", "world": path, "question": [first, second]}, {})


def compare(folder, stored=STORED, sizes=RELATIVES, runs=RUNS):
    out = {"storing": [], "relatives": []}
    for records in stored:
        row, states = {"records": records}, []
        for way, patch in WAYS.items():
            with patch():
                row[way], state = store(str(Path(folder) / f"{way}-{records}"), records)
            states.append(state)
        assert states[0] == states[1], records
        out["storing"].append(row)
    for number in sizes:
        path = str(Path(folder) / f"relatives-{number}")
        row, given = {"relatives": number, "records": relatives(path, number)}, []
        # Two brothers, and two cousins, for whom a rule is missing.
        questions = {"answered": [(f"C{i}", f"C{i + 1}") for i in range(runs)],
                     "missing": [(f"G{i}", f"G{i + 1}") for i in range(runs)]}
        for way, patch in WAYS.items():
            row[way], found = {}, []
            with patch():
                for status, pairs in questions.items():
                    times = []
                    for pair in pairs:
                        at = time.perf_counter()
                        found.append(ask(path, *pair))
                        times.append(round(1000 * (time.perf_counter() - at), 1))
                        assert found[-1]["status"] == status, found[-1]
                    row[way][status] = {"median_ms": statistics.median(times), "all_ms": times}
            given.append(found)
        assert given[0] == given[1], number
        out["relatives"].append(row)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        out = {"python": platform.python_version(), "system": platform.system(), "processors": os.cpu_count(),
               **compare(folder)}
    args.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for row in out["storing"] + out["relatives"]:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
