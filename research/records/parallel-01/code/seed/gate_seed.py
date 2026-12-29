"""The same two-family gate for all arms, by two implementations. No sealed file. python -B gate_seed.py SPLIT ROUTE"""
from lane import *


def candidates(lock, receipts):
    by, out = defaultdict(list), []
    for r in sorted(receipts, key=lambda r: (r["episode"], r["arm"], r["step"])):
        by[r["episode"], r["arm"]].append((r["uid"], r["reply"]))
    for name, x in sorted(lock["episodes"].items()):
        W, P = tuple(map(tuple, x["worlds"])), predictions(x["standard"])
        for arm in ARMS:
            asked = by.get((name, arm), [])
            z = resolve(W, P, asked)
            g = gate(W, [(Donor(u, P[u].root, P[u].terms, P[u].traces), t) for u, t in asked if t is not None])
            if z["candidate"] != g[0] or set(z["alive"]) != set(g[2]):
                raise SystemExit("The two gates disagree")
            fixed = {} if not z["alive"] else {j: W[z["alive"][0]][j] for j in range(len(W[0])) if len({W[i][j] for i in z["alive"]}) == 1}
            out.append(dict(episode=name, arm=arm, calls=len(asked), unknown=sum(t is None for _, t in asked), alive=z["alive"], conflict=not z["alive"], candidate={str(j): v for j, v in z["candidate"].items()}, fixed={str(j): v for j, v in fixed.items()} if asked else {}, positive_roots={str(j): v for j, v in z["positive_roots"].items()}, key=key(z["candidate"])))
    return out


if __name__ == "__main__":
    split, route = sys.argv[1:]
    f = begin(split)["folder"]
    out = candidates(load(f / f"locked-{route}.json"), rows(f / f"receipts-{route}.jsonl"))
    write_rows(f / f"candidates-{route}.jsonl", out)
    print(split, route, {a: sum(bool(r["key"]) for r in out if r["arm"] == a) for a in ARMS})
