# SPDX-License-Identifier: MIT
"""What does the package change? Three journals answer the same questions on new families.

  python -B research/benchmarks/family-rules-1/effect.py --check    compare with the stored files
  python -B research/benchmarks/family-rules-1/effect.py --write    write them again

A question is a path of two to four relations between different people. The journals are
empty, with the group "always", and with "always" and "usual". The real commands install the
rules, and the shared decision behind ``ask`` answers. The seed and the sizes were committed
before the first run. The families come from the same generator as the rules, with other
seeds, so this shows what the package does and not how families are.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import io
import json
from pathlib import Path
import random
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
from applications.cli import v3  # noqa: E402
from core.orchestration.composition import rules, settled_answer  # noqa: E402
from core.orchestration.world import World  # noqa: E402
from families import Family, words_for  # noqa: E402

SEED, FAMILIES, LENGTHS = "effect-1", 500, (2, 3, 4)       # One question of each length per family.
KINDS = ("both_sides", "blended")
JOURNALS = {"empty": None, "always": {}, "always_and_usual": {"also": "usual"}}
FIELDS = ["families", "number", "path", "true", *JOURNALS]


def table_of(journal):
    """The rules of one journal after the real command."""
    with tempfile.TemporaryDirectory() as folder:
        path = str(Path(folder) / "world.sqlite3")
        with World(path):
            pass
        if JOURNALS[journal] is not None:
            done = v3.handle({"v": 1, "op": "install", "world": path, "package": "family-rules-1", "by": "measurement",
                              **JOURNALS[journal]})
            assert done["ok"] and not done["skipped"]
        with World(path) as world:
            return rules(world, v3.OWNER, v3.GRAPH_SCOPE)


def reply(table, path):
    """The relation, or the status when there is none."""
    edges = [(str(i), word, str(i + 1), f"edge-{i}") for i, word in enumerate(path)]
    now = settled_answer(edges, table, "0", str(len(path)))
    return now.relation or now.status


def long_enough(relations):
    """Whether some path of the greatest length visits different people. Tiny families have none."""
    def walk(seen):
        return len(seen) > max(LENGTHS) or any(
            walk([*seen, p]) for near in relations[seen[-1]].values() for p in near if p not in seen)
    return any(walk([p]) for p in relations)


def questions(kind):
    out, number, families = [], -1, 0
    while families < FAMILIES:
        number += 1
        rnd = random.Random(f"{SEED}/{kind}/{number}")
        relations = Family(f"{SEED}/{number}", kind).relations()
        if not long_enough(relations):
            continue
        families += 1
        for length in LENGTHS:
            while True:
                people, path = [rnd.randrange(len(relations))], []
                while len(path) < length:
                    steps = [(word, p) for word, near in sorted(relations[people[-1]].items())
                             for p in sorted(near) if p not in people]
                    if not steps:
                        break
                    word = rnd.choice(sorted({w for w, _ in steps}))
                    path.append(word)
                    people.append(rnd.choice([p for w, p in steps if w == word]))
                if len(path) == length:
                    break
            out.append((kind, number, path, sorted(words_for(relations, people[0], people[-1]))))
    return out


def summary(rows):
    """Wrong answers first. ``open_known``: no answer although one of the 20 words is true."""
    out = []
    for kind in KINDS:
        for length in LENGTHS:
            mine = [r for r in rows if r["families"] == kind and r["path"].count("+") == length - 1]
            for journal in JOURNALS:
                n = Counter()
                for r in mine:
                    true, given = r["true"].split("|"), r[journal]
                    n["open_known" if given in ("missing", "conflict", "held") and r["true"] else
                      "open_no_word" if given in ("missing", "conflict", "held") else
                      "right" if given in true else "wrong"] += 1
                out.append({"families": kind, "relations": length, "journal": journal, "questions": len(mine),
                            **{k: n[k] for k in ("wrong", "right", "open_known", "open_no_word")}})
    return out


def measure():
    with ProcessPoolExecutor(3) as pool:
        tables = dict(zip(JOURNALS, pool.map(table_of, JOURNALS)))
        asked = [q for part in pool.map(questions, KINDS) for q in part]
    rows = [{"families": kind, "number": number, "path": "+".join(path), "true": "|".join(true),
             **{j: reply(table, path) for j, table in tables.items()}} for kind, number, path, true in asked]
    text = io.StringIO()
    writer = csv.DictWriter(text, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    lines = ",\n".join("  " + json.dumps(r) for r in summary(rows))
    return {"effect-rows.csv": text.getvalue(),
            "effect.json": f'{{"seed": "{SEED}", "families": {FAMILIES}, "rows": [\n{lines}\n]}}\n'}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--check", action="store_true")
    what.add_argument("--write", action="store_true")
    args = parser.parse_args()
    for name, text in measure().items():
        if args.write:
            (HERE / name).write_bytes(text.encode("ascii"))
        elif (HERE / name).read_bytes() != text.encode("ascii"):
            raise SystemExit(name + " differs from a new run")
    print("OK")


if __name__ == "__main__":
    main()
