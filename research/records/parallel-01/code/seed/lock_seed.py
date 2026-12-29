"""All questions of all arms before any reply. Opens no sealed file.
python -B lock_seed.py part SPLIT ROUTE K N        episodes K, K+N, ...
python -B lock_seed.py join SPLIT ROUTE N          one file with one digest"""
from lane import *
from diagnosis import second
import forecasts


def matrix(W, P, first, second_):
    return {(a, b): policy.pair_value(W, P[a], P[b]) for a in first for b in second_}


def split_of(p):
    n = Counter(t for t in p.terms if t is not None)
    return sum(x * (sum(n.values()) - x) for x in n.values())


def historical(ep, D):
    """The learner's own choice of 01.9 with its second-stage menu, on the same 24 stories."""
    from lock19 import flow, own_choice
    o = ep["order"]
    e = own_choice(dict(ep, prior=o[0], menu=sorted(o[1::2]), unscreened=sorted(o[2::2]), stress=[]), D)
    return dict(first=e["prior"], second={f["first"]: f["second"] for f in flow(e, D)}, otherwise=None)


def plans(name, W, P, ids, D, ep, salt="p01/seed|"):
    """{arm: plan}. A plain plan has a and b; a tree has first and a second question per first term."""
    one, two = pools(ids)
    A, B = [P[u] for u in one], [P[u] for u in two]
    M = matrix(W, P, one, two)
    out = {}
    def put(arm, a, b, v):
        out[arm] = dict(a=a, b=b, value=[v.numerator, v.denominator], split_a=split_of(P[a]), true_value=[M[a, b].numerator, M[a, b].denominator])
    for arm in CHOSEN:
        a, b, v = policy.choose(W, A, B, arm, salt + name)
        put(arm, a.uid, b.uid, v)
    every = frozenset(range(len(W[0])))
    donors = sorted(P)
    moved = donors[:]
    random.Random(f"{salt}{name}|traces").shuffle(moved)
    for arm, trace in (("forecast_only", lambda u: (every,) * len(W)), ("trace_shuffled", lambda u: P[moved[donors.index(u)]].traces)):
        Q = {u: policy.Prediction(u, P[u].root, P[u].terms, trace(u)) for u in P}
        a, b, v = policy.choose(W, [Q[u] for u in one], [Q[u] for u in two], "pair", salt + name)
        put(arm, a.uid, b.uid, v)
    a, mate = out["split"]["a"], out["split"]["b"]
    d = lambda u: Donor(u, P[u].root, P[u].terms, P[u].traces)
    then = {t: second(W, d(a), t, [d(u) for u in two], every, salt=salt + name) for t in sorted({t for t in P[a].terms if t})}
    out["adaptive2"] = dict(first=a, second={t: x.uid if x else mate for t, x in then.items()}, otherwise=mate)
    if ep is not None:
        out["own_choice"] = historical(ep, D)
    return out, digest([[x, y, v.numerator, v.denominator] for (x, y), v in sorted(M.items())])


def part(split, route, k, n):
    s = begin(split)
    folder, out, times = s["folder"], {}, {}
    if (folder / f"locked-{route}.json").exists():
        raise SystemExit("Already locked")
    stories, reg = view_of(folder, route), load(folder / "registry.json")
    for ep in load(folder / "episodes.json")[int(k)::int(n)]:
        ids, t0 = ep["order"], time.perf_counter()
        if len(ids) != DONORS or len({reg[u] for u in ids}) != DONORS:
            raise SystemExit("24 donors of 24 families are needed")
        D = forecasts.desk(ep, stories, reg, ids)
        W, P, t1 = tuple(map(tuple, D["worlds"])), predictions(D["standard"]), time.perf_counter()
        matrix(W, P, *pools(ids))
        t2 = time.perf_counter()
        p, dig = plans(ep["episode"], W, P, ids, D, ep)
        out[ep["episode"]] = dict(pair=ep["pair"], twin=ep["twin"], order=ids, worlds=D["worlds"], standard=D["standard"], plans=p, matrix_digest=dig)
        times[ep["episode"]] = dict(forecasts=round(t1 - t0, 4), matrix=round(t2 - t1, 4), matrix_cells=144)
        print(ep["episode"], times[ep["episode"]], flush=True)
    save(folder / f"part-{route}-{k}.json", dict(episodes=out, times=times))


def join(split, route, n):
    s = begin(split)
    folder, body, times = s["folder"], {}, {}
    if (folder / f"locked-{route}.json").exists():
        raise SystemExit("Already locked")
    parts = [folder / f"part-{route}-{k}.json" for k in range(int(n))]
    for p in parts:
        x = load(p)
        body.update(x["episodes"])
        times.update(x["times"])
    if set(body) != {e["episode"] for e in load(folder / "episodes.json")}:
        raise SystemExit("Episodes are missing")
    save(folder / f"lock-times-{route}.json", times)
    save(folder / f"locked-{route}.json", dict(episodes=body, digest=digest(body), route=route))
    for p in parts:
        p.unlink()
    print(split, route, "episodes", len(body), "digest", digest(body))


if __name__ == "__main__":
    dict(part=part, join=join)[sys.argv[1]](*sys.argv[2:])
