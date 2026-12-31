# SPDX-License-Identifier: MIT
"""Three cases in which the index has the most to do.

  python -B research/benchmarks/world-index-1/limits.py --case odd --out FILE

``odd``: 0, 1, 10, 100 and 101 records of a form that the index does not know, among 10,000 others.
One more than index.MAX_ODD makes every request read the whole journal.
``chain``: 1,200 records, each made from the one before. One more is added on top, and then 1, 10 and
100 records of the chain are taken back.
``hint``: a question that only sources on hold could answer. Eight of them wait, and no set of them
leads to an answer, so ``ask`` tries all 255. ``--records`` gives the size of the journal.

Where both ways run, the script stops if one result differs. Run it on a quiet computer.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import statistics
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import journals  # noqa: E402
from journals import SCOPE, World, v3  # noqa: E402
from reviews import WAYS, ask  # noqa: E402
from adapters.readers.origins import admit_story  # noqa: E402
from core.orchestration.world import Key  # noqa: E402

SEED, ODD, CHAIN, TAKEN, RUNS, SLOW = "index-1", (0, 1, 10, 100, 101), 1200, (1, 10, 100), 10, 3
PEER = {"provider": "peer", "supplier": "peer"}


def timed(step, jobs):
    times = []
    for job in jobs:
        at = time.perf_counter()
        step(job)
        times.append(round(1000 * (time.perf_counter() - at), 1))
    return {"median_ms": statistics.median(times), "max_ms": max(times), "runs": len(times)}


def odd(folder, records=10000, counts=ODD, runs=RUNS):
    path, out, have = str(Path(folder) / "odd"), [], 0
    stories, spare = journals.build(path, SEED, records, spare=len(counts) * runs + 1)

    def question(number):
        _, edges = journals.story(SEED, number)
        found = ask(path, edges[0][0], edges[1][2])
        assert found["relation"] == journals.RULES[number % len(journals.RULES)][2], found
        slow.add("read_everything" in found)

    def confirm(number):
        name, edges = journals.story(SEED, number)
        done = v3.handle({"v": 1, "op": "confirm", "world": path, "relation": list(edges[0]), "source": name, "by": "Mina"}, {})
        assert done["ok"], done
    confirm(spare[-1])                        # The first write builds the index.
    for i, count in enumerate(counts):
        with World(path) as world:
            for number in range(have, count):
                world.admit(Key(v3.OWNER, "from:peer", "invented/1", f"odd {number}", 1), "decision", SCOPE,
                            {"head": f"S{number:06}-0", "relation": "son", "tail": number, "said": ["a", "few", "words"]}, PEER)
            have = count
        slow, times = set(), SLOW if count > 100 else runs
        row = {"odd": count, "question": timed(question, stories[i * runs:i * runs + times]),
               "confirm": timed(confirm, spare[i * runs:i * runs + times])}
        out.append(dict(row, reads_everything=slow == {True}))
    return out


def chain(folder, length=CHAIN, taken=TAKEN):
    base = str(Path(folder) / "chain")

    def link(world, number, source):
        key = Key(v3.OWNER, "from:peer", "invented/1", f"link {number}", 1)
        done = world.admit_evidence(key, "observation", SCOPE, {
            "head": f"C{number}", "relation": "son", "tail": f"D{number}", "source": "sent"}, PEER, "supported", upstream=[source])
        assert done.outcome in ("imported", "on_hold"), done
        return key
    with World(base) as world:
        last, _ = admit_story(world, v3.OWNER, SCOPE, "sent", "A story.", root="peer:1", supplier="peer")
        at = time.perf_counter()
        for number in range(length):
            last = link(world, number, last)
        built = time.perf_counter() - at
    out, states = {"length": length, "built_with_index_s": round(built, 1)}, []
    for way, patch in WAYS.items():
        path = base + way
        shutil.copy(base, path)
        row, state = {}, []
        with patch(), World(path) as world:
            row["one more on top"] = timed(lambda n: link(world, n, last), range(length, length + 5))
            gone = 0
            for count in taken:
                every = length // count
                row[f"take back {count}"] = timed(lambda n: world.withdraw(
                    v3.OWNER, "from:peer", f"from:peer/link {n}", 1, by="peer"), [every // 2 + n * every for n in range(count)])
                row[f"one more after {count}"] = timed(lambda n: link(world, n, last), range(2 * length + gone, 2 * length + gone + 5))
                gone += 5
                state.append(world.state_digest(v3.OWNER))
        row["question"] = timed(lambda n: state.append(ask(path, f"C{n}", f"D{n}")), range(3))
        states.append(state)
        out[way] = row
    assert states[0] == states[1]
    return out


def hint(folder, records, ways=("with",)):
    path = str(Path(folder) / "hint")
    journals.build(path, SEED, records)
    first, second, result = "aunt", "cousin", "friend"            # No other story uses this pair.
    with World(path) as world:
        done = v3._teach(world, SCOPE, {"rule": [first, second, result], "by": "Omid", "reference": "book 0"})
        assert done["ok"], done
        for i, who in enumerate(["alice", *["mallory"] * 8]):
            key, _ = admit_story(world, v3.OWNER, SCOPE, f"sent {i}", "One text.", root=f"{who}:{i}", supplier=who)
            for at, (a, r, b) in enumerate((("Kim", first, "Lee"), ("Lee", second, "Mona"))):
                world.admit_evidence(Key(v3.OWNER, "from:" + who, "invented/1", f"{i}-{at}", 1), "observation", SCOPE,
                                     {"head": a, "relation": r, "tail": b, "source": f"sent {i}"},
                                     {"provider": "peer", "supplier": who}, "supported", upstream=[key])
        done = v3._challenge(world, SCOPE, {"rule": [first, second, result], "by": "Sara", "reference": "book 1"})
        assert done["ok"], done
        world.revoke_root(v3.OWNER, SCOPE, "alice:0")
    out, given, copies = {"records": records}, [], []
    real = World.copy

    def counted(world):
        copies.append(1)
        return real(world)
    for way in ways:
        World.copy = counted
        copies.clear()
        try:
            with WAYS[way]():
                out[way] = timed(lambda _: given.append(ask(path, "Kim", "Mona")), range(SLOW if records < 100000 else 1))
        finally:
            World.copy = real
        out[way]["copies_per_question"] = len(copies) // out[way]["runs"]
    assert all(g == given[0] for g in given) and given[0]["status"] == "missing" and len(given[0]["on_hold"]) == 8, given[0]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", choices=("odd", "chain", "hint"), required=True)
    parser.add_argument("--records", type=int, default=10000)
    parser.add_argument("--without", action="store_true", help="hint: measure it without the index as well")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        out = (odd(folder, args.records) if args.case == "odd" else chain(folder) if args.case == "chain" else
               hint(folder, args.records, ("with", "without") if args.without else ("with",)))
    args.out.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    for row in out if isinstance(out, list) else [out]:
        print(json.dumps(row))


if __name__ == "__main__":
    main()
