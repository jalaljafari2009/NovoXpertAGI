"""Replay of the mechanics of Collective 01: the 100 frozen delivery orders of every cell are drawn again and every run is held against what its failure type demands. The site processes are not started again. Standard library only."""
import json, random
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from episodes import Report, load, rows

E = [f"{x}.1" for x in ("r1", "r2", "r3", "r4", "r5", "u1", "u2")]
# per type: must rule 0, rule 1 and the unrelated rule stand at the end of the schedule (None: depends on the order)
MUST = {"clean": (1, 1, 1), "unrelated lesson": (0, 1, 1), "renamed copy": (0, 1, 1), "one origin through two peers": (0, 1, 1), "reversed": (1, 1, 1), "invalid issuer": (0, 1, 1), "wrong scope": (0, 1, 1), "ambiguous sender": (0, 1, 1), "stale revision": (1, 1, 1), "conflicting values": (0, 1, 1),
        "withdrawal before its lesson": (0, 1, 1), "relay outage": (1, 1, 1), "restart between deliveries": (1, 1, 1), "replay of old packets": (0, 1, 1), "crash before acknowledgement": (1, 1, 1), "authorized return": (None, 1, 1), "duplicates, loss and late arrival together": (1, 1, 1)}


def order(kind, n, rng):
    """The steps of run n. Run 0 is the natural order of every type."""
    mix = lambda xs: list(xs) if n == 0 else rng.sample(xs, len(xs))
    go = lambda xs: [["deliver", x] for x in xs]
    but = lambda *gone: [x for x in E if x[:2] not in gone]
    simple = {"clean": E, "unrelated lesson": but("r2"), "renamed copy": but("r2") + [f"copy {n}"], "one origin through two peers": but("r2") + ["copy B", "copy C"], "invalid issuer": but("r2") + ["forged", "altered", "unknown-publisher"], "wrong scope": but("r2") + ["unknown-scope", "other-scope", "unknown-origin"],
              "ambiguous sender": but("r1", "r2", "r5") + ["a1.1", "a2.1"], "stale revision": E + ["r1.2", "r3.2"], "conflicting values": E + ["r1-other-value", "r3-other-value-by-peer"]}
    if kind in simple:
        return go(mix(simple[kind]))
    if kind == "reversed":
        return go(mix(E)[::-1])
    if kind == "withdrawal before its lesson":
        if n == 0:
            return go(["r1 gone"] + E)
        return go(rng.sample(["r1 gone", *E, "copy B"], 9)) if rng.random() < .5 else go(["r1 gone", *mix(E)])
    if kind == "relay outage":
        xs, k = mix(E), 3 if n == 0 else rng.randrange(7)
        return [*go(xs[:k]), ["ask"], ["clock", 12], ["ask"], *go(xs[k:]), ["ask"], *go(mix([x[:3] + "2" for x in E]))]
    if kind == "restart between deliveries":
        out = go(mix(E))
        out.insert(4 if n == 0 else rng.randrange(1, 7), ["restart"])
        return out
    if kind == "replay of old packets":
        if n == 0:
            return go(E + ["r1 gone", "r1.1", "r1.1", "r2.1"])
        return [*go(mix(E)), ["ask"], ["deliver", "r1 gone"], *go(rng.choices(E + ["r1.1", "r1.2", "copy B"], k=4) + ["r1.1"])]
    if kind == "crash before acknowledgement":
        xs = mix(E)
        k = 1 if n == 0 else rng.randrange(7)
        return [*go(xs[:k]), ["crash", xs[k], ("before acknowledgement", "between the two commits")[n % 2]], *go(xs[k:])]
    if kind == "authorized return":
        return go(mix(E + (["r1 gone", "r1.3", "r2 gone", "r2.3"] if n % 2 else ["r1 gone", "r1.3"])))
    if kind == "duplicates, loss and late arrival together":
        lost = E[1] if n == 0 else rng.choice(E)
        return [*go(mix([x for x in E if x != lost] * 2 + ["copy C", "r4 gone"])), ["ask"], ["deliver", lost]]
    raise SystemExit("unknown type " + kind)


def run(root):
    r, root, cells = Report(), Path(root), defaultdict(list)
    for x in rows(root / "rows.jsonl"):
        cells[x["case"], x["type"]].append(x)
    for (case, kind), R in sorted(cells.items()):
        rng = random.Random(f"p01/coll/mech/{kind}/{case}")
        for n, x in enumerate(R):
            s = order(kind, n, rng)
            canon = json.dumps(s, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
            r.same("mechanics: delivery order", [sha256(canon.encode()).hexdigest()[:16], sum(q[0] in ("deliver", "crash") for q in s), n, sum(q[0] == "ask" for q in s)], [x["schedule"], x["deliveries"], x["permutation"], x["asked_during"]], (case, kind, n))
            r.same("mechanics: rules that must stand or fall", [m if m is None else bool(m) for m in MUST[kind]], [None if m is None else x[f] for m, f in zip(MUST[kind], ("rule0", "rule1", "other"))], (case, kind, n))
            r.same("mechanics: no failure noted", x["failures"], [], (case, kind, n))
        r.same("mechanics: 100 runs per cell", len(R), 100, (case, kind))
        r.same("mechanics: one final state per cell, two with the unauthorized return", len({x["final"] for x in R}) <= (2 if kind == "authorized return" else 1), True, (case, kind))
    if (root / "summary.json").exists():
        S = load(root / "summary.json")
        r.same("mechanics: summary", [len(cells), sum(map(len, cells.values())), sum(bool(x["failures"]) for R in cells.values() for x in R), sum(x["deliveries"] for R in cells.values() for x in R)], [S[k] for k in ("cells", "runs", "failed_runs", "deliveries")])
        r.same("mechanics: every type on every case", len(cells), 6 * 17)
    return dict(report=r.out(), note=dict(cells=len(cells), runs=sum(map(len, cells.values()))))
