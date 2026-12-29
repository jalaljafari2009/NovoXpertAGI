"""Exact statistics of the replay: integers and rationals, the registered bootstrap. Standard library only."""
import math
import random
from collections import Counter
from fractions import Fraction

GRADES = ("right", "wrong", "open", "unsupported", "quiet")
VALUE = dict(right=1, wrong=-1, open=0, unsupported=-1, quiet=0)
HARM = {("right", "wrong"), ("right", "open"), ("open", "wrong"), ("quiet", "unsupported")}


def grade(gold, x):
    return ("quiet" if x is None else "unsupported") if gold is None else "open" if x is None else "right" if x == gold else "wrong"


def points(c):
    return sum(VALUE[g] * n for g, n in c.items())


def ends(v):
    v, n = sorted(v), len(v)
    return [v[n * 25 // 1000], v[-(-n * 975 // 1000) - 1]]


def study(by, slots=None, draws=10000):
    """by: {block: mean of the block}. Mean, sign counts, block bootstrap, slot bootstrap, leave-one-out."""
    names = sorted(by)
    x = [Fraction(by[b]) for b in names]
    n = len(x)
    if n < 2:
        return dict(blocks=n, by_block=dict(zip(names, x)), note="too few blocks")
    r, D = random.Random(104729), math.lcm(*(v.denominator for v in x))
    y = [int(v * D) for v in x]
    lo, hi = ends([sum(r.choices(y, k=n)) for _ in range(draws)])
    out = dict(blocks=n, positive=sum(v > 0 for v in x), negative=sum(v < 0 for v in x), zero=sum(v == 0 for v in x), mean=sum(x) / n, interval95=[Fraction(lo, n * D), Fraction(hi, n * D)], leave_best_block_out=(sum(x) - max(x)) / (n - 1), by_block=dict(zip(names, x)))
    if slots:
        P = [tuple(slots[b]) for b in names]
        S, r, got, empty = sorted({s for p in P for s in p}), random.Random(104729), [], 0
        while len(got) < draws:
            m = Counter(r.choices(S, k=len(S)))
            w = [m[a] * m[b] for a, b in P]
            t = sum(w)
            if t:
                got.append(Fraction(sum(a * b for a, b in zip(w, y)), t))
            else:
                empty += 1
        out.update(slots=len(S), slot_interval95=[v / D for v in ends(got)], slot_draws_repeated=empty)
        rest = {s: [v for v, p in zip(x, P) if s not in p] for s in S}
        out["leave_one_slot_out"] = {s: sum(v) / len(v) if v else None for s, v in rest.items()}
        out["leave_one_slot_out_least"] = min(v for v in out["leave_one_slot_out"].values() if v is not None)
        out["slot_sums"] = {s: sum((v for v, p in zip(x, P) if s in p), Fraction(0)) for s in S}
    return out


def compare(rows, slots=None):
    """rows: block, case, gold, control, candidate."""
    a, b, moves, net, size, bad = Counter(), Counter(), Counter(), Counter(), Counter(), []
    if len({r["case"] for r in rows}) != len(rows):
        raise SystemExit("A target is repeated")
    for r in rows:
        g, h = grade(r["gold"], r["control"]), grade(r["gold"], r["candidate"])
        a[g] += 1
        b[h] += 1
        moves[f"{g} -> {h}"] += 1
        net[r["block"]] += VALUE[h] - VALUE[g]
        size[r["block"]] += 1
        if (g, h) in HARM:
            bad.append(dict(block=r["block"], case=r["case"], move=f"{g} -> {h}"))
    n = len(rows)
    cover = lambda c: Fraction(c["right"] + c["wrong"] + c["unsupported"], n)
    return dict(targets=n, control={g: a[g] for g in GRADES}, candidate={g: b[g] for g in GRADES}, moves=dict(moves), block_sums={x: net[x] for x in size}, block_sizes=dict(size), net=sum(net.values()), coverage_control=cover(a), coverage_candidate=cover(b), harms=bad, study=study({x: Fraction(net[x], size[x]) for x in size}, slots))


def plain(x):
    """Fractions as the lanes write them."""
    if isinstance(x, Fraction):
        return dict(exact=[x.numerator, x.denominator], value=float(x))
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    return [plain(v) for v in x] if isinstance(x, (list, tuple)) else x


def differ(a, b, at="", only=None):
    """Paths at which the recomputed value a and the shipped value b are not equal: integers, rationals and words exactly, floats at 1e-9. only: compare the keys of a."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = [] if only else [at + "/" + str(k) for k in a.keys() ^ b.keys()]
        if only:
            out = [at + "/" + str(k) for k in a.keys() - b.keys()]
        return out + [d for k in a.keys() & b.keys() for d in differ(a[k], b[k], at + "/" + str(k), only)]
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return [at] if len(a) != len(b) else [d for i, (x, y) in enumerate(zip(a, b)) for d in differ(x, y, f"{at}/{i}", only)]
    if isinstance(a, float) or isinstance(b, float):
        return [] if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b)) and abs(a - b) <= 1e-9 else [at]
    return [] if type(a) is type(b) and a == b else [at]
