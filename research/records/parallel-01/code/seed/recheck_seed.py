"""Every selection once more with separate code: own split, value, mate and hash rule; the gate of pair19.py; forecast terms from the small solver. Opens no sealed file. python -B recheck_seed.py SPLIT ROUTE
policy.py is loaded by lane.py but not used here."""
from lane import *
from hashlib import sha256
import mini_kin
from pair19 import evidence


def values(W, S, one, two):
    out = {}
    for a in one:
        for b in two:
            p, q, n = S[a], S[b], 0
            for h in range(len(W)):
                if p[2][h] is not None and q[2][h] is not None:
                    n += len(evidence([list(w) for w in W], [(p, p[2][h]), (q, q[2][h])])[3])
            out[a, b] = n
    return out


def separated(p):
    return sum(x is not None and y is not None and x != y for x in p[2] for y in p[2])


def again(name, x, swap=False, salt="p01/seed|"):
    """{arm: (a, b)} from the forecasts in the lock and the order of the draw alone."""
    W, S, ids = x["worlds"], x["standard"], x["order"]
    one, two = [u for i, u in enumerate(ids) if i % 2 == swap], [u for i, u in enumerate(ids) if i % 2 != swap]
    h = lambda u: (sha256(f"{salt}{name}|{u}".encode()).digest(), u)
    def rule(T):
        V = values(W, T, one, two)
        mate = {a: sorted(two, key=lambda b: (-V[a, b], h(b)))[0] for a in one}
        return V, mate
    V, mate = rule(S)
    able = [a for a in one if separated(S[a])] or one
    top = lambda T, V, mate: sorted(one, key=lambda a: (-V[a, mate[a]], -separated(T[a]), h(a)))[0]
    first = dict(split=sorted(one, key=lambda a: (-separated(S[a]), h(a)))[0], pair=top(S, V, mate), first=one[0], informative=able[0], hash_eligible=sorted(able, key=h)[0])
    out = {k: (a, mate[a]) for k, a in first.items()}
    free = {u: [p[0], p[1], p[2], [list(range(len(W[0])))] * len(W)] for u, p in S.items()}
    donors = sorted(S)
    moved = list(donors)
    random.Random(f"{salt}{name}|traces").shuffle(moved)
    mixed = {u: [S[u][0], S[u][1], S[u][2], S[v][3]] for u, v in zip(donors, moved)}
    for arm, T in (("forecast_only", free), ("trace_shuffled", mixed)):
        V2, m2 = rule(T)
        a = top(T, V2, m2)
        out[arm] = a, m2[a]
    return out, V


def main(split, route):
    s = begin(split)
    lock, stories, bad, n = load(s["folder"] / f"locked-{route}.json"), view_of(s["folder"], route), [], Counter()
    if digest(lock["episodes"]) != lock["digest"]:
        raise SystemExit("The lock changed")
    solve = mini_kin.make(L.words, L.word_of)
    for name, x in sorted(lock["episodes"].items()):
        got, V = again(name, x)
        for arm, ab in got.items():
            n["choices"] += 1
            if ab != (x["plans"][arm]["a"], x["plans"][arm]["b"]):
                bad.append([name, arm])
        for arm in CHOSEN:
            v = x["plans"][arm]["value"]
            n["values"] += 1
            if Fraction(*v) != Fraction(V[got[arm]], len(x["worlds"])):
                bad.append([name, arm, "value"])
        T = tables_of(tuple(x["pair"]), [tuple(w) for w in x["worlds"]])
        for u, p in x["standard"].items():
            e, q, _ = stories(u)
            n["terms"] += len(T)
            if [solve(e, *q, t)["answer"] for t in T] != p[2]:
                bad.append([name, "term"])
    out = dict(checked=dict(n), different=bad)
    save(s["folder"] / f"recheck-{route}.json", out)
    print(json.dumps(out))
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main(*sys.argv[1:])
