"""Second scorer, written from the definitions only (design/OVERVIEW.md, SEED.md A6 and O1, kit 03-COMMON items 6 and 7).
exact.py, metrics19.py, compare.py and recount19.py are not imported and were not read by the author.

Three conventions were not fixed in those texts. The author asked, and the coordinator gave them as written definitions
(28 Dec 2026): (1) blocks sorted by string name, one Random(104729) stream, each draw is ONE rng.choices call with k = number
of blocks; (2) no interpolation, lower = 0-based index floor(.025 n), upper = index ceil(.975 n) - 1; (3) slot bootstrap: slots
sorted numerically, a fresh Random(104729), one rng.choices call per draw with k = number of slots, block weight = product of
the multiplicities of its two slots, weighted mean of the block means, a draw of total weight 0 is redrawn and counted.
KINTYPE this file is independent in code, not in these three conventions.

compare(rows, slots): rows = {block, case, gold, control, candidate}; gold None = no supported answer, an answer None = open.
slots = {block: (slot, slot)} (keys may be the block or its string). Points: right +1, wrong -1, open 0, unsupported -1, quiet 0.
Counts are integers, means are Fractions. floats() converts once, at the end.
values(d, slots): the same study for ready block values (integers or Fractions), as the 01.10 lane needs."""
import json, random, sys
from collections import Counter
from fractions import Fraction

DRAWS, SEED = 10000, 104729
POINT = {"right": 1, "wrong": -1, "open": 0, "unsupported": -1, "quiet": 0}
KINDS = tuple(POINT)

def kind(gold, answer):
    if gold is None:
        return "quiet" if answer is None else "unsupported"
    if answer is None:
        return "open"
    return "right" if answer == gold else "wrong"

def ends(sorted_draws):
    n = len(sorted_draws)
    return [sorted_draws[25 * n // 1000], sorted_draws[-(-975 * n // 1000) - 1]]

def pairs_of(blocks, slots):
    out = {}
    for b in blocks:
        s = tuple(slots[b] if b in slots else slots[str(b)])
        if len(s) != 2 or s[0] == s[1]:
            raise ValueError("a block needs two different slots")
        out[b] = s
    return out

def values(d, slots=None):
    names = sorted(d, key=str)
    if not names:
        raise ValueError("no blocks")
    v = {b: Fraction(d[b]) for b in names}
    den = 1                                   # a common denominator: the draws are then sums of integers
    for x in v.values():
        a, b = den, x.denominator
        while b:
            a, b = b, a % b
        den = den * x.denominator // a
    whole = {b: int(v[b] * den) for b in names}
    n, total = len(names), sum(v.values(), Fraction(0))
    rng, line = random.Random(SEED), [whole[b] for b in names]
    sums = sorted(sum(rng.choices(line, k=n)) for _ in range(DRAWS))
    best = max(names, key=lambda b: whole[b])
    out = {"blocks": n, "mean": total / n, "interval": [Fraction(x, den * n) for x in ends(sums)],
           "positive": sum(x > 0 for x in line), "negative": sum(x < 0 for x in line), "zero": sum(x == 0 for x in line),
           "best_block": str(best), "leave_best_out": (total - v[best]) / (n - 1) if n > 1 else None}
    if slots is not None:
        p = pairs_of(names, slots)
        used = sorted({s for x in p.values() for s in x})
        loo = {}
        for s in used:
            left = [v[b] for b in names if s not in p[b]]
            loo[s] = sum(left, Fraction(0)) / len(left) if left else None
        rng, draws, again = random.Random(SEED), [], 0
        while len(draws) < DRAWS:
            m = Counter(rng.choices(used, k=len(used)))
            w = [m[p[b][0]] * m[p[b][1]] for b in names]
            t = sum(w)
            if t:
                draws.append(Fraction(sum(x * y for x, y in zip(w, line)), t * den))
            else:
                again += 1
        draws.sort()
        lo = ends(draws)
        out.update(slots=used, leave_slot_out=loo, slot_interval=lo, slot_redrawn=again,
                   fragile=not (lo[0] > 0 and all(x is not None and x > 0 for x in loo.values())))
    return out

def compare(rows, slots=None):
    seen, table, moves = set(), {}, Counter()
    for r in rows:
        key = (r["block"], r["case"])
        if key in seen:
            raise ValueError("a case appears twice")
        seen.add(key)
        if any(r[k] is not None and not isinstance(r[k], str) for k in ("gold", "control", "candidate")):
            raise ValueError("answers are strings or null")
        t = table.setdefault(r["block"], {"n": 0, "control": Counter(), "candidate": Counter()})
        t["n"] += 1
        a, b = kind(r["gold"], r["control"]), kind(r["gold"], r["candidate"])
        t["control"][a] += 1
        t["candidate"][b] += 1
        if r["control"] != r["candidate"]:
            moves[a + ">" + b] += 1
    if not table:
        raise ValueError("no rows")
    size = {t["n"] for t in table.values()}
    if len(size) != 1:
        raise ValueError("incomplete panel: blocks of different size")
    size = size.pop()
    blocks = {}
    for b in sorted(table, key=str):
        t = table[b]
        u = {arm: sum(POINT[k] * t[arm][k] for k in KINDS) for arm in ("control", "candidate")}
        blocks[b] = {"n": size, "control": {k: t["control"][k] for k in KINDS},
                     "candidate": {k: t["candidate"][k] for k in KINDS},
                     "control_points": u["control"], "candidate_points": u["candidate"], "net": u["candidate"] - u["control"]}
    total = {arm: {k: sum(x[arm][k] for x in blocks.values()) for k in KINDS} for arm in ("control", "candidate")}
    accepted = {arm: total[arm]["right"] + total[arm]["wrong"] + total[arm]["unsupported"] for arm in total}
    return {"per_block": blocks, "n": size * len(blocks), "net": sum(x["net"] for x in blocks.values()), "total": total,
            "coverage": {a: Fraction(accepted[a], size * len(blocks)) for a in accepted}, "moves": dict(sorted(moves.items())),
            "study": values({b: Fraction(x["net"], size) for b, x in blocks.items()}, slots)}

def floats(x):
    if isinstance(x, Fraction):
        return float(x)
    if isinstance(x, dict):
        return {str(k): floats(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [floats(v) for v in x]
    return x

if __name__ == "__main__":
    rows = [json.loads(z) for z in open(sys.argv[1], encoding="utf-8") if z.strip()]
    slots = json.load(open(sys.argv[2], encoding="utf-8")) if len(sys.argv) > 2 else None
    print(json.dumps(floats(compare(rows, slots)), indent=1))
