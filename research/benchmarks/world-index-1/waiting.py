# SPDX-License-Identifier: MIT
"""How long does another process wait that withdraws something while ``ask``, ``draft`` or ``pursue`` runs?

  python -B research/benchmarks/world-index-1/waiting.py --records 10000 --out FILE

One process runs the question. As soon as it has chosen its state of the journal, a second one
starts ``withdraw`` of a relation that has nothing to do with it. Both are timed, and each one alone too.
It also runs on code without ``one_state``. There the second one starts together with the first.
Run it on a quiet computer.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import multiprocessing
from pathlib import Path
import statistics
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journals  # noqa: E402
from journals import World, v3  # noqa: E402
from reviews import WAYS  # noqa: E402

SEED, RUNS, SLOW = "index-1", 10, 3


def handle(way, path, op, fields):
    with WAYS[way]():
        at = time.perf_counter()
        out = v3.handle({"v": 1, "op": op, "world": path, **fields}, {})
        return round(1000 * (time.perf_counter() - at), 1), out


def worker(pipe):
    for job in iter(pipe.recv, None):
        pipe.send(handle(*job))


def withdrawal(number):
    name, edges = journals.story(SEED, number)
    return "withdraw", {"relation": list(edges[0]), "source": name, "by": "Mina"}


def question(op, number, answered=True):
    _, edges = journals.story(SEED, number)
    # The last person of one story and the first one of the next have no path.
    people = [edges[0][0], edges[1][2]] if answered else [edges[0][0], journals.story(SEED, number + 1)[1][0][0]]
    return op, {"question": people, **({"budget": 3} if op == "pursue" else {})}


def middle(times):
    return {"median_ms": statistics.median(times), "max_ms": max(times), "runs": len(times)}


def measure(path, stories, pipe, ways=WAYS):
    out, free = {}, iter(range(0, len(stories), 2))
    for way in ways:
        runs = RUNS if way == "with" else SLOW
        rows = out[way] = {}
        for warm in (question("ask", next(free)), withdrawal(next(free))):       # Python loads its modules.
            handle(way, path, *warm)
            pipe.send((way, path, *withdrawal(next(free))))
            pipe.recv()
        alone = []
        for _ in range(runs):
            pipe.send((way, path, *withdrawal(next(free))))
            took, done = pipe.recv()
            assert done["ok"], done
            alone.append(took)
        rows["withdraw alone"] = middle(alone)
        for op, answered in (("ask", True), ("draft", True), ("draft", False), ("pursue", True), ("pursue", False)):
            name, single, mine, waited, refused = f"{op}{'' if answered else ', no answer'}", [], [], [], 0
            for _ in range(runs):
                single.append(handle(way, path, *question(op, next(free), answered))[0])
                job, real = (way, path, *withdrawal(next(free))), getattr(World, "one_state", None)
                if real is None:
                    pipe.send(job)
                else:
                    @contextmanager
                    def begun(world, *args, **kwargs):
                        with real(world, *args, **kwargs):
                            world.generation                       # Only the first read fixes the state.
                            pipe.send(job)
                            yield
                    World.one_state = begun
                try:
                    took, found = handle(way, path, *question(op, next(free), answered))
                finally:
                    if real is not None:
                        World.one_state = real
                assert (found["status"] in ("answered", "already_answered", "done")) == answered, found
                mine.append(took)
                took, done = pipe.recv()
                assert done["ok"] or done["reason"] == "world_busy", done
                waited.append(took)
                refused += not done["ok"]
            rows[name] = {"alone": middle(single), "beside withdraw": middle(mine), "withdraw beside it": dict(middle(waited), refused=refused)}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--records", type=int, default=10000)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    spawn = multiprocessing.get_context("spawn")
    pipe, end = spawn.Pipe()
    other = spawn.Process(target=worker, args=(end,), daemon=True)
    other.start()
    with tempfile.TemporaryDirectory() as folder:
        path = str(Path(folder) / "world")
        stories, _ = journals.build(path, SEED, args.records)
        handle("with", path, *withdrawal(stories[-1]))             # The first write builds the index.
        out = {"records": args.records, "one_state": hasattr(World, "one_state"), **measure(path, stories, pipe)}
        pipe.send(None)
        other.join(60)
    args.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out))


if __name__ == "__main__":
    main()
