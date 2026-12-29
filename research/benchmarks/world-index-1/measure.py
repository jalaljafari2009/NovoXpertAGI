# SPDX-License-Identifier: MIT
"""How long do one change and one question take in a large journal?

  python -B research/benchmarks/world-index-1/measure.py --records 1000 --index yes --out FILE

Every step opens the file again, as a command does. Starting Python is not included. An
operation runs up to ``SAMPLES`` times and stops early after ``SECONDS``, but never before
``LEAST`` runs. The seed, the sizes and these numbers were committed before the first run.
``--index no`` reads the whole journal, as before T45, with the same code and an index that does
nothing. With ``--index yes`` the first write builds the index and is timed by itself.
Run one size at a time on a quiet computer. Times from two computers cannot be compared.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import random
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journals  # noqa: E402
from journals import SCOPE, World, v3  # noqa: E402
from core.orchestration import world as world_module  # noqa: E402
from core.orchestration.world import Key  # noqa: E402

SEED, SIZES = "index-1", (1000, 10000, 100000)
SAMPLES, SECONDS, LEAST = 20, 60, 3


class Plain:
    """What the store did before T45: no lookup tables and no slice."""
    sliced = False

    def __init__(self, db):
        pass

    def begin(self):
        return False

    def open(self, *_):
        return False

    def nothing(self, *_):
        pass
    finish = ended = fresh = file = file_origins = close = nothing


def timed(step, jobs):
    """Times in ms of one operation. ``step`` returns what it did, and that is checked by the caller."""
    times, started = [], time.perf_counter()
    for job in jobs:
        if len(times) >= LEAST and time.perf_counter() - started > SECONDS or len(times) == SAMPLES:
            break
        at = time.perf_counter()
        step(job)
        times.append(round((time.perf_counter() - at) * 1000, 2))
    ordered = sorted(times)
    return {"runs": len(times), "median_ms": ordered[len(ordered) // 2],
            "p95_ms": ordered[min(len(ordered) - 1, int(.95 * len(ordered)))], "all_ms": times}


class Steps:
    def __init__(self, path):
        self.path = str(path)

    def command(self, op, want, **fields):
        out = v3.handle({"v": 1, "op": op, "world": self.path, **fields}, {})
        assert out["status"] == want, out
        return out

    def ask(self, number):
        _, edges = journals.story(SEED, number)
        out = self.command("ask", "answered", question=[edges[0][0], edges[1][2]])
        assert out["relation"] == journals.RULES[number % len(journals.RULES)][2]

    def confirm(self, number):
        name, edges = journals.story(SEED, number)
        self.command("confirm", "confirmed", relation=list(edges[0]), source=name, by="Mina")

    def withdraw(self, number):
        name, edges = journals.story(SEED, number)
        self.command("withdraw", "withdrawn", relation=list(edges[-1]), source=name, by="Mina")

    def admit(self, number, supplier="peer"):
        """One original record of a participant, straight into the store."""
        with World(self.path) as world:
            done = world.admit_evidence(Key(v3.OWNER, "peer", "invented/1", str(number), 1), "observation", SCOPE,
                                        {"said": number}, {"provider": "peer", "supplier": supplier}, "supported",
                                        root=f"peer:{number}", content=f"said {number}")
            assert done.outcome == "imported", done


def measure(records, folder, index=True):
    path = Path(folder) / "world.sqlite3"
    at = time.perf_counter()
    stories, spare = journals.build(path, SEED, records, spare=SAMPLES)
    built, steps = time.perf_counter() - at, Steps(path)
    with World(steps.path) as world:
        have = world.counts()["records"]
    rnd = random.Random(f"{SEED}/{records}")
    chosen = rnd.sample(stories, min(len(stories) - 1, 4 * SAMPLES))
    part = [chosen[i::4] for i in range(4)]
    size, at = path.stat().st_size, time.perf_counter()
    steps.admit(1000)                               # The first write. It builds the index.
    first = time.perf_counter() - at
    with World(steps.path) as world:
        assert not index or world._index.current()
    out = {"records": have, "stories": len(stories), "file_mb": round(size / 1e6, 1),
           "file_mb_after_first_write": round(path.stat().st_size / 1e6, 1), "first_write_s": round(first, 2),
           "journal_built_in_s": round(built, 1), "times": {
               "question": timed(steps.ask, part[0]),
               "confirm one relation": timed(steps.confirm, spare),
               "admit one record": timed(steps.admit, range(SAMPLES)),
               "withdraw one relation": timed(steps.withdraw, part[1])}}
    with World(steps.path) as world:                # The owner takes one origin back.
        world.revoke_root(v3.OWNER, SCOPE, "peer:0")
    out["times"]["admit one record, after a withdrawal by the owner"] = timed(steps.admit, range(100, 100 + SAMPLES))
    with World(steps.path) as world:
        world.revoke_root(v3.OWNER, SCOPE, "peer:1", by="peer")
    out["times"]["admit one record, after a withdrawal by a participant"] = timed(steps.admit, range(200, 200 + SAMPLES))
    out["times"]["question, after both withdrawals"] = timed(steps.ask, part[2])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--records", type=int, choices=SIZES, required=True)
    parser.add_argument("--index", choices=("yes", "no"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.index == "no":
        world_module.Index = Plain
    with tempfile.TemporaryDirectory() as folder:
        result = {"index": args.index, "seed": SEED, "python": platform.python_version(), "system": platform.system(),
                  "processors": os.cpu_count(), **measure(args.records, folder, args.index == "yes")}
    args.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{result['records']:>7} first write {result['first_write_s']} s, file {result['file_mb']} MB, "
          f"then {result['file_mb_after_first_write']} MB")
    for name, t in result["times"].items():
        print(f"{result['records']:>7} {name:<55} {t['median_ms']:>10} ms  p95 {t['p95_ms']:>10}  ({t['runs']} runs)")


if __name__ == "__main__":
    main()
