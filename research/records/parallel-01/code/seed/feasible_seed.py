"""Development feasibility and power, before the freeze. Reads the dev panel and the already seen stream of 01.9 (12 slot pairs). python -B feasible_seed.py
Writes feasibility.json. The 01.9 rows are computed here again from its own locked forecasts with the kit's pilot salt and must equal evidence/pilot19.json."""
from lane import *
import exact
from oracle import Oracle
from score_seed import Scored, served
from tables import read_tables


def branches(W, P, plan):
    """The candidate under every world, if the replies are what the forecasts of that world say."""
    return [resolve(W, P, [(u, P[u].terms[h]) for u in (plan["a"], plan["b"])])["candidate"] for h in range(len(W))]


def structure(W, P, plans_):
    a, b = plans_["pair"], plans_["split"]
    q = (a["a"], a["b"]) != (b["a"], b["b"])
    return q, q and branches(W, P, a) != branches(W, P, b)


def summary(rows_, slots, sums):
    """rows_: {episode: (block, differ_q, differ_state)}."""
    out = {}
    for b in sorted(slots):
        mine = [r for r in rows_.values() if r[0] == b]
        out[b] = dict(pair=slots[b], different_questions=sum(r[1] for r in mine), different_states=sum(r[2] for r in mine), informative=any(r[2] for r in mine), points=sums[b])
    return out


def dev(route):
    s = SPLITS["dev"]
    lock, S = load(s["folder"] / f"locked-{route}.json")["episodes"], Scored(s["folder"], s["sealed"], route, served(s["folder"], route))
    r = {e: (x["twin"], *structure(tuple(map(tuple, x["worlds"])), predictions(x["standard"]), x["plans"])) for e, x in lock.items()}
    c = exact.compare(S.paired("split", "pair"), S.slots, 96, 6)
    return summary(r, S.slots, c["block_sums"]), c


def seen(route):
    """The 24 stream episodes of 01.9 with the kit's pools."""
    from lock_seed import plans
    run, sealed = Path("<local>"), "<local>"
    lock, O, gold = load(run / f"locked-{route}.json")["episodes"], Oracle(sealed, run), load(Path(sealed) / "gold.json")["stories"]
    t, r, slots, sums, n = read_tables(run, route.split("-")[0]), {}, {}, Counter(), {a: Counter() for a in ("split", "pair")}
    for e in load(run / "episodes.json"):
        if e["panel"] != "stream":
            continue
        name, D, ids = e["episode"], lock[e["episode"]]["seen"], e["order"][:24]
        W, P = tuple(map(tuple, D["worlds"])), predictions(D["standard"])
        p, _ = plans(name, W, P, ids, D, None, "pilot-v1|")
        r[name], slots[e["twin"]] = (e["twin"], *structure(W, P, p)), tuple(e["pair"])
        got = {}
        for arm in n:
            k = key(resolve(W, P, [(u, O.raw_reply(u)) for u in (p[arm]["a"], p[arm]["b"])])["candidate"])
            got[arm] = Counter(exact.grade(gold[u]["answer"], by["B"]) for u, by in t[name, k].items())
            n[arm].update(got[arm])
        sums[e["twin"]] += exact.utility(got["pair"]) - exact.utility(got["split"])
    kit = load(P01 / "kit/NovoXpertAGI-Parallel-01/evidence/pilot19.json")["results"][route]
    same = all(n[a][g] == kit["arms"][a][g] for a in n for g in exact.GRADES) and abs(sum(sums.values()) / 1152 - kit["pair_vs_split"]["exploratory"]["mean"]) < 1e-12
    if not same:
        raise SystemExit("The 01.9 pilot is not reproduced")
    return summary(r, slots, {b: sums[b] for b in slots})


def main():
    begin("dev")
    out = dict(source=dict(dev="6 blocks, new", seen="12 slot pairs of 01.9, seen before, development evidence only"), routes={})
    for route in ROUTES:
        d, c = dev(route)
        h = seen(route)
        both = {**{"dev " + b: x for b, x in d.items()}, **{"01.9 " + b: x for b, x in h.items()}}
        x, inf = [v["points"] for v in both.values()], sum(v["informative"] for v in both.values())
        projected = Fraction(24 * inf, len(both))
        q = Fraction(24 * sum(v["different_questions"] > 0 for v in both.values()), len(both))
        few = sum(v["informative"] for v in d.values()) < 3 or len(set(x)) == 1
        p30, p18 = (exact.power(x, z, 96) for z in (.03, .018))
        m = Fraction(sum(x), len(x))
        out["routes"][route] = dict(blocks=both, informative_dev=sum(v["informative"] for v in d.values()), informative_seen=sum(v["informative"] for v in h.values()), projected_informative_of_24=projected, projected_blocks_with_different_questions=q, zero_blocks=sum(v == 0 for v in x), dev_mean=c["study"]["mean"], all_mean=m / 96,
                                    variance=sum((v - m) ** 2 for v in x) / (len(x) - 1) / 96 ** 2, power_at_030=p30, power_at_018=p18, power_unknown=few, opportunity=projected >= 8, powered=not few and p30 is not None and p30 >= Fraction(4, 5))
    a = out["routes"][PRIMARY]
    out["confirmatory"] = bool(a["opportunity"] and a["powered"])
    out["label"] = "CONFIRMATORY" if out["confirmatory"] else "FEASIBILITY_ONLY"
    save(LANE / "feasibility.json", exact.text(out))
    print(json.dumps(exact.text({k: ({q: v for q, v in x.items() if q != "blocks"} | {"points": [v["points"] for v in x["blocks"].values()]}) for k, x in out["routes"].items()})), out["label"])


if __name__ == "__main__":
    main()
