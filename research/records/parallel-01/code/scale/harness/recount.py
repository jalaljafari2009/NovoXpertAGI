"""Independent recount of the rows. Imports no other file of this study. python -B recount.py RUNS_FOLDER [summary.json]
Checks row hashes, counts classes against the plan, recomputes every percentile, and compares with the summary if one is given."""
import hashlib, json, math, sys
from collections import Counter
from pathlib import Path
root = Path(sys.argv[1])
MIX = {"add": 10, "duplicate": 6, "withdraw": 4, "correct": 4, "alternative_loss": 2, "late": 2, "hub_down": 1, "open_to_answer": 1}


def family(c, batch):
    if c.startswith("add_") or c == "hub_up":
        return "add"
    if c in ("withdraw_used", "withdraw_unused", "revoke_used", "shared_rule"):
        return "withdraw"
    return "correct" if c.startswith("correct") else "late" if c.startswith("late") else c


def rank(values, p):
    """Nearest rank, in milliseconds."""
    v = sorted(values)
    return round(v[max(0, math.ceil(p * len(v)) - 1)] / 1e6, 3) if v else None


out, problems = {}, []
for done in sorted(root.glob("*/done.json")):
    d = json.loads(done.read_text())
    n, raw = d["ready"]["n"], (done.parent / "rows.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != d["rows_sha256"]:
        problems.append(done.parent.name + ": rows changed")
    rows = [json.loads(l) for l in raw.decode().splitlines()]
    events = [r for r in rows if r["kind"] == "event"]
    main = [r for r in events if not r["probe"]]
    for b in range(1, 11):
        got = Counter(family(r["cls"], b) for r in main if r["batch"] == b)
        if got != MIX:
            problems.append(f"{done.parent.name}: batch {b} has another mix {dict(got)}")
    if sorted(r["n"] for r in events) != list(range(1, len(events) + 1)):
        problems.append(done.parent.name + ": a delivery is missing or doubled")
    x = out.setdefault(str(n), dict(orders=0, changes=0, probes=0, answers_checked=dict(B=0, C=0), boundaries=0, t={}))
    x["orders"] += 1
    x["changes"] += len(main)
    x["probes"] += len(events) - len(main)
    for a in "BC":
        x["answers_checked"][a] += sum(r["checks_" + a] for r in events)
    x["boundaries"] += len({(r["batch"], r["after_restart"]) for r in rows if r["kind"] == "boundary"})
    x["hub_share_min"] = min([x.get("hub_share_min", 1)] + [r["changed"] / r["goals"] for r in main if r["cls"].startswith("hub")])
    put = lambda k, v: x["t"].setdefault(k, []).append(v)
    for r in main:
        group = "hub" if r["cls"].startswith("hub") else "shared rule" if r["cls"] == "shared_rule" else "local"
        for a in "BC":
            put(f"update {group} {a}", r[a]["ns"])
            if a + "_ask" in r:
                put(f"first answer {a}", r[a + "_ask"]["ns"])
                put(f"update and first answer {group} {a}", r[a]["ns"] + r[a + "_ask"]["ns"])
    for r in rows:
        if r["kind"] in ("lookup", "fresh"):
            for a in ("B", "C", "C_derived"):
                if a in r:
                    put(f"{r['kind']} {a}", r[a]["ns"])
        if r["kind"] == "cold":
            put(f"cold open and first answer {r['arm']}", r["open_ns"] + r["first_answer_ns"])
for x in out.values():
    x["ms"] = {k: dict(n=len(v), p50=rank(v, .5), p95=rank(v, .95), p99=rank(v, .99)) for k, v in sorted(x.pop("t").items())}
if len(sys.argv) > 2:
    s = json.loads(Path(sys.argv[2]).read_text())["rungs"]
    for n, x in out.items():
        for k, v in x["ms"].items():
            if s[n]["ms"].get(k) != v:
                problems.append(f"{n} {k}: {v} here, {s[n]['ms'].get(k)} in the summary")
print(json.dumps(dict(rungs=out, problems=problems), indent=1))
sys.exit(bool(problems))
