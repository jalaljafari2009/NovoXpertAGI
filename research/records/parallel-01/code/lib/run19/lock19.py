"""Every question of every history, before any reply. Opens no reference, no truth and no teacher reply.
python -B lock19.py part FOLDER ROUTE K N     the episodes K, K+N, K+2N ... (parts can run side by side)
python -B lock19.py join FOLDER ROUTE N       one file with one digest
Histories are all pairs of receipts that any reply could have produced (first story, then the story the 01.6 selector picks after that reply), KINTYPE the list says nothing about which one is true.
Pairs that would admit two values of one coherent world are listed for every world, in a fixed hash order inside each tier; the evaluator later takes the first one whose world is wrong in both slots."""
from common19 import *
from tree19 import *

MENU = "locked-" + MAIN + ".json"


def other_questions(uid, story, route, fixed):
    """At most 24 other endpoints. The primary graph gives them for the A and S routes too, KINTYPE that all three readouts of one reading see the same menu; another reader has its own."""
    e, q, sex = story
    if fixed is not None:
        near = {(a, b) for a, b, _ in e} | {(b, a) for a, b, _ in e}
        return [(u, (a, b), (a, b) in near) for u, (d, a, b) in sorted(fixed.items()) if d == uid], None
    got, lawful, twins = endpoints(uid, e, sex, q)
    return [(u, ab, False) for u, ab in got], dict(lawful=lawful, tried=len(got), people_not_distinguishable=twins)


def desk(ep, stories, registry, route, fixed, kept):
    """Everything a chooser may see in one episode. kept: finished forecasts of the same episode, shared by the nested dose rows."""
    W, pair = tuple(product(*ep["domains"])), tuple(ep["pair"])
    T = tables_of(pair, W)
    standard, more, where, doubt, searched = {}, {}, {}, {}, {}
    def one(uid, root, e, ab, direct=False):
        if uid in kept:
            return kept[uid][0]
        d = forecast(uid, root, e, ab, pair, W) if not direct else Donor(uid, root, (None,) * len(W), (frozenset(),) * len(W))
        return [d.uid, d.root, list(d.ans), [sorted(s) for s in d.slots]]
    bank = {*ep["menu"], *ep["unscreened"]}
    for u in sorted({ep["prior"], *bank, *ep["stress"]}):
        e, q, sex = story = stories(u)
        back = reciprocal(e, sex)
        def unsure(p, ab):
            if p[0] not in kept:
                kept[p[0]] = p, [i for i, t in enumerate(T) if L.solve(back, ab, t)["answer"] != p[2][i]]
            bad = kept[p[0]][1]
            if bad:
                doubt[p[0]] = bad
        standard[u] = one(u, registry[u], e, q)
        unsure(standard[u], q)
        if u in bank:
            got, searched[u] = other_questions(u, story, route, fixed)
            for v, ab, direct in got:
                more[v] = one(v, registry[u], e, ab, direct)
                where[v] = [u, *ab]
                if not direct:
                    unsure(more[v], ab)
    return dict(worlds=[list(w) for w in W], standard=standard, other=more, where=where, doubt=doubt, searched=searched)


def flow(ep, D):
    """Every pair of receipts the real flow can reach: the prior first, then the story ranked for that first term."""
    W, S = tuple(map(tuple, D["worlds"])), {u: donor(p) for u, p in D["standard"].items()}
    B, out = bridge(ep["domains"], [S[u] for u in (ep["prior"], *ep["menu"])]), []
    for a in sorted({x for x in S[ep["prior"]].ans if x is not None}):
        u = B.rank(((ep["prior"], a),), ep["menu"], policy="trace")[0]
        out.append(dict(first=a, second=u, terms=sorted({x for x in S[u].ans if x is not None}) if u else []))
    return out


def coherent(ep, D):
    """For every world: pairs of stories whose forecasts of that world admit both of its values. Tier 1 the real flow, 2 any first story and the ranked second, 3 any pair. First in hash order per tier and world."""
    W, S = tuple(map(tuple, D["worlds"])), {u: donor(p) for u, p in D["standard"].items()}
    all_ = [ep["prior"], *ep["menu"], *ep["unscreened"], *ep["stress"]]
    B, out, count = bridge(ep["domains"], [S[u] for u in all_]), [], []
    for w in range(len(W)):
        able = [u for u in all_ if S[u].ans[w] is not None and len(S[u].slots[w]) == len(W[w])]
        def passes(x, y):
            return x in able and y in able and gate(W, [(S[x], S[x].ans[w]), (S[y], S[y].ans[w])])[0] == dict(enumerate(W[w]))
        picks = {f: B.rank(((f, S[f].ans[w]),), [u for u in all_[1:] if u != f], policy="trace")[0] for f in all_ if S[f].ans[w] is not None}
        a = S[ep["prior"]].ans[w]
        tiers = {1: [(ep["prior"], B.rank(((ep["prior"], a),), ep["menu"], policy="trace")[0])] if a else [], 2: list(picks.items()), 3: list(combinations(able, 2))}
        for t, pairs in tiers.items():
            good = sorted((p for p in pairs if p[1] and passes(*p)), key=lambda p: tie("two wrong", ep["episode"], w, sorted(p)))
            count.append(dict(world=w, tier=t, candidates=len(pairs), admitted=len(good)))
            if good:
                out.append(dict(world=w, tier=t, receipts=sorted([u, S[u].ans[w]] for u in good[0])))
    return out, count


def plan(ep, D, receipts, coherent_world=False):
    W = tuple(map(tuple, D["worlds"]))
    rules, support, alive = gate(W, [(donor(D["standard"][u]), a) for u, a in receipts])
    s = dict(id=tie("snapshot", ep["episode"], sorted(map(tuple, receipts)))[:12], receipts=receipts, rules=rules, support={j: sorted(v) for j, v in support.items()}, alive=sorted(alive))
    if not rules:
        return s
    used = {u for u, _ in receipts}
    bank = sorted({*ep["menu"], *ep["unscreened"]} - used)
    std = [D["standard"][u] for u in bank]
    case = make_case(ep["episode"], s["id"], W, rules, [(D["standard"][u], a) for u, a in receipts], std, std + [p for u, p in sorted(D["other"].items()) if D["where"][u][0] in bank], D["doubt"])
    s.update(bank=bank, first=firsts(case), cover=cover(case), cover_old=cover(case, True), historical=historical(case))
    n = 0
    for asked in paths(case, s["cover"]):
        n += 1
        if not same_gate(case, asked):
            raise SystemExit("The two gates disagree")
    s["gate_paths_checked"] = n
    return s


def variants(ep, route):
    """The episode itself; for the stream also the nested dose rows on the primary route. Roles follow the place in the draw."""
    if ep["panel"] != "stream":
        return [("", ep)]
    cut = lambda n: dict(ep, menu=sorted(ep["order"][1:n:2]), unscreened=sorted(ep["order"][2:n:2]))
    more = route == MAIN
    return [("", cut(24)), ("/own", cut(24))] + ([("/12", cut(12)), ("/48", cut(48)), ("/own12", cut(12)), ("/own48", cut(48))] if more else [])


def own_choice(ep, D):
    """The learner picks its first story itself: the first in the order of the draw whose own forecast depends on the missing rules (two different definite terms). Read links only, no reference.
    The other stories keep their roles. Without such a story the episode stays as it is."""
    have = {ep["prior"], *ep["menu"], *ep["unscreened"]}
    u = next((u for u in ep["order"] if u in have and len({x for x in D["standard"][u][2] if x is not None}) > 1), None)
    if u is None or u == ep["prior"]:
        return ep
    return dict(ep, prior=u, menu=sorted(({*ep["menu"], ep["prior"]} if u in ep["menu"] else {*ep["menu"]}) - {u}), unscreened=sorted(({*ep["unscreened"], ep["prior"]} if u in ep["unscreened"] else {*ep["unscreened"]}) - {u}))


def part(folder, route, k, n):
    folder, began = Path(folder), time.time()
    stories, reg, out = view_of(folder, route), load(folder / "registry.json"), {}
    fixed = load(folder / MENU)["episodes"] if route.split("-")[0] == MAIN.split("-")[0] and route != MAIN else None
    for i, ep in enumerate(load(folder / "episodes.json")):
        if i % int(n) != int(k):
            continue
        kept, menu = {}, fixed and {u: x for t in ("", "/own") if ep["episode"] + t in fixed for u, x in fixed[ep["episode"] + t]["seen"]["where"].items()}
        for tag, e in variants(ep, route):
            D = desk(e, stories, reg, route, menu, kept)
            if tag.startswith("/own"):
                e = own_choice(e, D)
                D = desk(e, stories, reg, route, menu, kept)
            F, seen = flow(e, D), {}
            for f in F:
                f["snapshots"] = {}
                for b in f["terms"]:
                    s = plan(e, D, sorted([[e["prior"], f["first"]], [f["second"], b]]))
                    seen[s["id"]] = s
                    f["snapshots"][b] = s["id"]
            row = dict(panel=e["panel"], pair=e["pair"], twin=e["twin"], domains=e["domains"], prior=e["prior"], menu=e["menu"], unscreened=e["unscreened"], stress=e["stress"], flow=F, seen=D)
            if e["panel"] == "challenge":
                row["coherent"], row["coherent_search"] = coherent(e, D)
                for c in row["coherent"]:
                    s = plan(e, D, c["receipts"])
                    seen.setdefault(s["id"], s)
                    c["snapshot"] = s["id"]
            row["snapshots"] = seen
            out[ep["episode"] + tag] = row
            print(ep["episode"] + tag, "histories", len(seen), "with rules", sum(bool(s["rules"]) for s in seen.values()), "endpoints", len(D["other"]), round(time.time() - began, 1), "s", flush=True)
    (folder / f"part-{route}-{k}.json").write_text(json.dumps(out), encoding="utf-8")


def join(folder, route, n):
    folder, body = Path(folder), {}
    if (folder / f"locked-{route}.json").exists():
        raise SystemExit("Already locked")
    parts = [folder / f"part-{route}-{k}.json" for k in range(int(n))]
    for p in parts:
        body.update(load(p))
    want = {e["episode"] + t for e in load(folder / "episodes.json") for t, _ in variants(e, route)}
    if set(body) != want:
        raise SystemExit("Episodes are missing")
    body = json.loads(json.dumps(body))
    (folder / f"locked-{route}.json").write_text(json.dumps(dict(episodes=body, digest=digest(body), route=route)), encoding="utf-8")
    for p in parts:
        p.unlink()
    print(route, "episodes", len(body), "digest", digest(body)[:12])


if __name__ == "__main__":
    dict(part=part, join=join)[sys.argv[1]](*sys.argv[2:])
