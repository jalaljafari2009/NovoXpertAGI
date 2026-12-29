"""Lessons of two to four receipts for one complete world of the menu. Pure logic, no label.
A lesson of world w: the smallest set of families (2, then 3, then 4) whose forecasts of that world pass the ordinary two-source gate for both slots; sets of one size in hash order. The gate is unchanged: each slot needs two families of its own."""
from core17 import gate, tie
from itertools import combinations
TRIES = 4000


def lessons_of(W, w, F, episode, most=1):
    """F: {uid: Donor}. Up to `most` sets of uids, all of the smallest size that works, and the number of sets looked at."""
    size, looked, out = len(W[w]), 0, []
    able = [u for u, d in F.items() if d.ans[w] is not None and d.slots[w] and any(a not in (None, d.ans[w]) for a in d.ans)]
    able.sort(key=lambda u: tie("receipt", episode, w, u))
    has = {u: F[u].slots[w] for u in able}
    for n in range(2, 2 * size + 1):
        tried = 0
        for c in combinations(able, n):
            if any(sum(j in has[u] for u in c) < 2 for j in range(size)):
                continue
            tried += 1
            if gate(W, [(F[u], F[u].ans[w]) for u in c])[0] == dict(enumerate(W[w])):
                out.append(list(c))
            if len(out) == most or tried == TRIES:
                break
        looked += tried
        if out:
            break
    return out, looked


def lesson_of(W, w, F, episode):
    out, looked = lessons_of(W, w, F, episode)
    return (out[0] if out else None), looked
