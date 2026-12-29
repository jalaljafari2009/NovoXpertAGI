"""Exact scoring. Integers per block, Fractions for means; a float is made once, when printed. Standard library only.
Blocks are not independent (nine slots make all of them): every study also reports a two-way bootstrap over slots and leave-one-slot-out."""
from collections import Counter, defaultdict
from fractions import Fraction
import random

GRADES = ("right", "wrong", "open", "unsupported", "quiet")
POINTS = dict(right=1, wrong=-1, unsupported=-1, quiet=0, open=0)
SEED, DRAWS = 104729, 10000


def grade(gold, answer):
    if gold is None:
        return "quiet" if answer is None else "unsupported"
    return "open" if answer is None else "right" if answer == gold else "wrong"


def points(g):
    return POINTS[g]


def utility(counts):
    return counts["right"] - counts["wrong"] - counts["unsupported"]


def edge(values):
    """2.5 and 97.5 per cent positions of the kit: index floor(.025 n) and ceil(.975 n) - 1."""
    s, n = sorted(values), len(values)
    return [s[25 * n // 1000], s[-(-975 * n // 1000) - 1]]


def text(x):
    """Fractions as [numerator, denominator], once also as a float."""
    if isinstance(x, Fraction):
        return dict(exact=[x.numerator, x.denominator], value=float(x))
    if isinstance(x, dict):
        return {str(k): text(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [text(v) for v in x]
    return x


def study(deltas, slots=None, draws=DRAWS):
    """deltas: {block: Fraction or int}, the mean per target of every block. slots: {block: (a, b)}."""
    names = sorted(deltas)
    x = [Fraction(deltas[b]) for b in names]
    n = len(x)
    if n < 2:
        return dict(blocks=n, by_block=dict(zip(names, x)), note="too few blocks")
    scale = 1
    for v in x:
        scale = scale * v.denominator // __import__("math").gcd(scale, v.denominator)
    whole = [int(v * scale) for v in x]                                                    # one common denominator: all sums are integers
    rng = random.Random(SEED)
    boot = edge([sum(rng.choices(whole, k=n)) for _ in range(draws)])
    out = dict(blocks=n, positive=sum(v > 0 for v in whole), negative=sum(v < 0 for v in whole), zero=sum(v == 0 for v in whole), mean=Fraction(sum(whole), n * scale), interval95=[Fraction(v, n * scale) for v in boot],
               leave_best_block_out=Fraction(sum(whole) - max(whole), (n - 1) * scale), by_block=dict(zip(names, x)))
    if slots:
        pairs = [tuple(slots[b]) for b in names]
        every = sorted({s for p in pairs for s in p})
        rng, got, again = random.Random(SEED), [], 0
        while len(got) < draws:
            m = Counter(rng.choices(every, k=len(every)))
            w = [m[a] * m[b] for a, b in pairs]
            if sum(w):
                got.append(Fraction(sum(a * b for a, b in zip(w, whole)), sum(w)))
            else:
                again += 1
        left = {s: [v for v, p in zip(whole, pairs) if s not in p] for s in every}
        left = {s: Fraction(sum(v), len(v) * scale) if v else None for s, v in left.items()}
        mass = {s: sum((v for v, p in zip(whole, pairs) if s in p), 0) for s in every}
        out.update(slots=len(every), slot_interval95=[v / scale for v in edge(got)], slot_draws_repeated=again, leave_one_slot_out=left, leave_one_slot_out_least=min(v for v in left.values() if v is not None), slot_sums={s: Fraction(v, scale) for s, v in mass.items()})
    return out


def compare(rows, slots=None, per=None, blocks=None):
    """rows: block, case, gold, control, candidate (the kit's columns). Integers first."""
    before, after, moves, sums, size, seen, bad = Counter(), Counter(), Counter(), Counter(), Counter(), set(), []
    for r in rows:
        if r["case"] in seen:
            raise ValueError("target repeated")
        seen.add(r["case"])
        a, b = grade(r["gold"], r["control"]), grade(r["gold"], r["candidate"])
        before[a] += 1
        after[b] += 1
        moves[a + " -> " + b] += 1
        sums[r["block"]] += points(b) - points(a)
        size[r["block"]] += 1
        if (a, b) in HARM:
            bad.append(dict(block=r["block"], case=r["case"], move=a + " -> " + b))
    if blocks is not None and len(size) != blocks or per is not None and set(size.values()) != {per}:
        raise ValueError("incomplete panel")
    n = len(seen)
    cover = lambda c: Fraction(c["right"] + c["wrong"] + c["unsupported"], n)
    return dict(targets=n, control={g: before[g] for g in GRADES}, candidate={g: after[g] for g in GRADES}, moves=dict(sorted(moves.items())), block_sums={b: sums[b] for b in sorted(size)}, block_sizes={b: size[b] for b in sorted(size)}, net=sum(sums.values()),
                coverage_control=cover(before), coverage_candidate=cover(after), harms=bad, study=study({b: Fraction(sums[b], size[b]) for b in size}, slots))


HARM = {("right", "wrong"), ("right", "open"), ("open", "wrong"), ("quiet", "unsupported")}


def power(blocks, shift, per=1, planned=24, studies=DRAWS):
    """Planning only. Centre the development differences, draw `planned` blocks, add the shift, count studies with mean - 1.96 SE > 0. None: no variance to plan with."""
    x = [float(Fraction(b, per)) for b in blocks]
    m = sum(x) / len(x)
    x = [v - m for v in x]
    if not any(abs(v) > 1e-15 for v in x):
        return None
    rng, hit = random.Random(SEED), 0
    for _ in range(studies):
        s = [v + shift for v in rng.choices(x, k=planned)]
        a = sum(s) / planned
        se = (sum((v - a) ** 2 for v in s) / (planned - 1) / planned) ** .5
        hit += a - 1.96 * se > 0
    return Fraction(hit, studies)
