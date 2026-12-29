"""Planted changes: one value is changed in a copy of the development rows, and the replay must notice it in the check that is named beside it.
    python -I tamper.py            all changes, two at a time
Needs about 150 MB in the temporary folder; the package itself is not changed. Exit code 0 only when every change is noticed and the untouched copy passes."""
import json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
TOP = HERE.parent


def js(f):
    """An edit of a JSON file: f changes the structure in place."""
    def go(p):
        x = json.loads(p.read_text(encoding="utf-8"))
        f(x)
        return json.dumps(x, sort_keys=True, separators=(",", ":")) + "\n"
    return go


def line(want, f):
    """An edit of the first line of a JSON-lines file for which want(row) holds. f changes the row, or returns False to drop it."""
    def go(p):
        out, done = [], False
        with open(p, encoding="utf-8") as h:
            for t in h:
                if not done:
                    x = json.loads(t)
                    if want(x):
                        done, keep = True, f(x)
                        if keep is False:
                            continue
                        t = json.dumps(x, sort_keys=True, separators=(",", ":")) + "\n"
                out.append(t)
        if not done:
            raise SystemExit("Nothing to change in " + p.name)
        return "".join(out)
    return go


def put(*path, to):
    """x[path] = to(old value)"""
    def f(x):
        for k in path[:-1]:
            x = x[k]
        x[path[-1]] = to(x[path[-1]])
    return f


def best(x):
    """The strongest word of one read link loses its place."""
    a, b, _ = x["edges"][0]
    x["scores"][a][b][x["scores"][a][b].index(max(x["scores"][a][b]))] = -1.0


def first_of(d):
    return d[sorted(d)[0]]


def swap(x):
    x["plans"]["pair"]["a"], x["plans"]["pair"]["b"] = x["plans"]["pair"]["b"], x["plans"]["pair"]["a"]


def merge(x):
    """Two donors of one episode are said to be one family."""
    e = json.loads(MERGE.read_text(encoding="utf-8"))[0]["order"]
    x[e[0]] = x[e[1]]


def other_term(t):
    return "L01" if t != "L01" else "L02"


MERGE = TOP / "rows/seed/dev/episodes.json"
S, V, C, Z, I = "rows/seed/dev/", "rows/v110/dev2/", "rows/coll/dev/", "rows/scale/", "rows/integ/fixture/"
CHANGES = [("a score of a reading", "seed", S + "panel-21101.jsonl", line(lambda x: x["edges"], best), "read links from scores"),
           ("a rule of the visible table", "seed", S + "visible/S00.json", js(lambda x: x["rules"].update({k: ("T01" if v != "T01" else "T02") for k, v in x["rules"].items()})), "answers of the tables"),
           ("two families merged into one", "seed", S + "registry.json", js(merge), "forecasts"),
           ("the two questions of a choice swapped", "seed", S + "locked-21101-B.json", js(lambda x: swap(first_of(x))), "choices"),
           ("a reply of the checker", "seed", S + "receipts-21101-B.jsonl", line(lambda x: x["arm"] == "split" and x["reply"], put("reply", to=other_term)), "rules of the gate"),
           ("a target row left out", "seed", S + "tables-21101.jsonl", line(lambda x: x["rules"] == "", lambda x: False), "rows of the tables"),
           ("a reference answer", "seed", S + "targets.jsonl", line(lambda x: x["gold"], put("gold", to=other_term)), "paired rows of a contrast"),
           ("the sign of a contrast", "seed", S + "metrics-21101-B.json", js(put("contrasts", "split - no_lesson", "net", to=lambda v: -v - 1)), "contrasts with block and slot intervals"),
           ("an answer that the store gave", "seed", S + "store-outcome.json", js(lambda x: first_of(x["ask"])["answers"].update({sorted(first_of(x["ask"])["answers"])[0]: "L99"})), "answers that the store gave (not run again)"),
           ("a stale answer after a withdrawal", "coll", C + "episodes.jsonl", line(lambda x: x["arms"]["shared_graph"]["without_first"]["sent"], lambda x: x["arms"]["shared_graph"]["without_first"]["answers"].update({sorted(x["arms"]["shared_graph"]["without_first"]["answers"])[0]: "L99"})), "after a withdrawal: no rule and the base answers"),
           ("a delivery order", "coll", "rows/coll/mech/rows.jsonl", line(lambda x: x["permutation"] == 7, put("schedule", to=lambda v: v[::-1])), "mechanics: delivery order"),
           ("a rule that stands on a copy", "coll", "rows/coll/mech/rows.jsonl", line(lambda x: x["type"] == "renamed copy", put("rule0", to=lambda v: not v)), "mechanics: rules that must stand or fall"),
           ("a right value called wrong", "coll", C + "judged.jsonl", line(lambda x: any(x["right"].values()), lambda x: x["right"].update({k: False for k in x["right"]})), "table of the arms"),
           ("one numerator of an expectation", "v110", V + "expected-21101-B.jsonl", line(lambda x: x["p"] == "0.20" and x["policy"] == "W", put("expected", "harm", 0, to=lambda v: v + 1)), "expectations"),
           ("a reply to a probe", "v110", V + "replies-21101-B.jsonl", line(lambda x: x["B"][1], put("B", 1, to=other_term)), "cells: agreed replies, status, rules, counts"),
           ("an interval of a registered row", "v110", V + "score.json", js(put("rows", "0.20", "coverage", "slot_interval95", 0, "exact", 0, to=lambda v: v + 1)), "registered rows (FEASIBILITY_ONLY; B equals the relation by construction)"),
           ("one measured time", "scale", Z + "measured/1000-1/rows.jsonl", line(lambda x: x["kind"] == "event", put("C", "ns", to=lambda v: v * 1000)), "scale: recorded sha256 of the rows"),
           ("a reported percentile", "scale", Z + "summary.json", js(put("rungs", "100000", "ms", "update local C", "p95", to=lambda v: round(v - 0.001, 3))), "scale: n, p50, p95, p99"),
           ("a known product defect called as expected", "scale", Z + "e2e1b/1000.jsonl", line(lambda x: x.get("as_expected") is False, put("as_expected", to=lambda v: True)), "scale, step 1b (SUPPLEMENTARY): every row says as expected exactly when it is"),
           ("a rule that outlives its support", "integ", I + "5-alone.json", js(lambda x: x["one_support_set"]["steps"][1].update(rules=x["one_support_set"]["steps"][0]["rules"])), "integ: state after every delivery"),
           ("an answer of the integrated run", "integ", I + "4-carry.json", js(lambda x: x["D"]["answers"].update({sorted(x["D"]["answers"])[1]: "L99"})), "integ: answers of D"),
           ("a scored row of the integrated run", "integ", I + "rows.jsonl", line(lambda x: x["candidate"], put("candidate", to=other_term)), "integ: scored rows")]


def copy(lane, to):
    """The replay and the rows of one lane, development split only. Files are linked where the disk allows it."""
    shutil.copytree(HERE, to / "replay", ignore=shutil.ignore_patterns("__pycache__"))
    skip = {"seed": ("main", "oom", "build", "valid"), "v110": ("main", "prev", "obs"), "coll": ("main", "comp"), "scale": (), "integ": ("main",)}[lane]
    for p in sorted((TOP / "rows" / lane).rglob("*")):
        rel = p.relative_to(TOP)
        if p.is_file() and rel.parts[2] not in skip:
            q = to / rel
            q.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(p, q)
            except OSError:
                shutil.copyfile(p, q)


def run(change):
    name, lane, file, edit, check = change
    with tempfile.TemporaryDirectory(prefix="p01-planted-") as d:
        d = Path(d)
        copy(lane, d)
        if file:
            new = edit(d / file)
            (d / file).unlink()                                    # the link, not the file of the package
            (d / file).write_text(new, encoding="utf-8", newline="\n")
        p = subprocess.run([sys.executable, "-I", "-B", str(d / "replay/replay.py"), "--only", lane, "--parts", "2"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        out = [l for l in p.stdout.splitlines() if l.startswith("DIFFERENT")]
        if not file:
            return name, p.returncode in (0, 3) and not out, len(out)
        return name, p.returncode == 1 and any(f" {check}: " in l for l in out), len(out)


def main():
    lanes = ("seed", "v110", "coll", "scale", "integ")
    here = [x for x in lanes if (TOP / "rows" / x).is_dir()]
    changes = [c for c in CHANGES if c[1] in here]
    for x in lanes:
        if x not in here:
            print("NOT PRESENT", x, "(its planted changes are not tried)")
    jobs = [(f"untouched copy of {lane}", lane, None, None, None) for lane in here] + changes
    with ThreadPoolExecutor(2) as pool:
        got = list(pool.map(run, jobs))
    for name, ok, n in got:
        print("noticed " if ok and not name.startswith("untouched") else "passes  " if ok else "MISSED  ", name, f"({n} checks differ)" if not name.startswith("untouched") else "")
    print(f"planted changes: {len(changes)}, noticed: {sum(ok for n, ok, _ in got if not n.startswith('untouched'))}")
    return 0 if all(ok for _, ok, _ in got) else 1


if __name__ == "__main__":
    sys.exit(main())
