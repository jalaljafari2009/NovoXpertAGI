"""After the freeze, read only: every arm and episode whose surviving worlds do not hold the true values. Which probe removed the true world, was the reading or the reply at fault, and was a rule served? python -B left_out.py SPLIT"""
import sys
sys.path.insert(0, "<local>")
from lane import *
import oracle
split = sys.argv[1]
s = begin(split)
F = s["folder"]
desk, gold, o, stories = load(F / "desk.json"), load(s["sealed"] / "gold.json"), oracle.Oracle(s["sealed"], F), view_of(F, ROUTE)
seen, n = {}, Counter()
for ep in load(F / "episodes.json"):
    e = ep["episode"]
    W = [list(w) for w in desk[e]["worlds"]]
    t = W.index(gold["truth"][e])
    for arm, r in load(F / "episodes" / f"{e}.json")["arms"].items():
        if arm not in STORE_ARMS:
            continue
        out = []
        for u in r["selected"]:
            y, x = o.raw_reply(u), desk[e]["standard"][u][2]
            if y is not None and x[t] not in (None, y):
                g = gold["stories"][u]
                q = stories(u)[1]
                on_true = L.solve([tuple(a) for a in g["edges"]], q, RULES)["answer"]
                kind = "the reply differs from the table on true links" if on_true != y else "the links were misread"
                out.append((u, kind, tuple(sorted(map(tuple, g["edges"]))) == tuple(sorted(map(tuple, stories(u)[0])))))
        if out:
            n["arm episodes"] += 1
            n["with a served rule"] += bool(r["key"])
            for u, k, same in out:
                seen[u] = dict(episode=e, cause=k, links_equal_true=same)
print(split, dict(n), "distinct probes", len(seen), dict(Counter(v["cause"] for v in seen.values())), "links equal to the true links:", sum(v["links_equal_true"] for v in seen.values()), "blocks", len({load(F / "episodes" / (v["episode"] + ".json"))["block"] for v in seen.values()}))
save(LANE / f"logs/left-out-{split}.json", dict(counts=n, probes=[dict(v) for v in seen.values()]))
