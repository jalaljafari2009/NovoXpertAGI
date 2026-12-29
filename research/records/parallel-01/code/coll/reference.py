"""What must be true at D, computed from the SET of delivered packets with sets and dictionaries. No store, no order, no import of the node or of the kit's gate.
Written separately from node.py, by the same author: an independent algorithm, not an independent person."""
from itertools import combinations
from packet import canonical, content, genuine, problem


def family(root):
    return root.split("~")[0]


def accepted(p, reg):
    if problem(p) or p["publisher"] not in reg["publishers"] or not genuine(p, reg["publishers"][p["publisher"]]["key"]) or p["scope"] not in reg["scopes"]:
        return False
    if p["kind"] == "withdrawal":
        return True
    s, who = reg["scopes"][p["scope"]], reg["publishers"][p["publisher"]]
    if p["coordinates"] != s["coordinates"] or p["worlds_digest"] != s["worlds_digest"] or max(p["compatible"]) >= len(s["worlds"]) or p["mechanism"] != who["mechanism"] or p["ancestry"] != who["ancestry"] or p["root"] not in reg["origins"]:
        return False
    if p["lineage"].startswith("cp-"):
        return True
    mine = [(o["revision"], r) for r, o in reg["origins"].items() if (o["publisher"], o["lineage"]) == (p["publisher"], p["lineage"]) and o["revision"] <= p["revision"]]
    return bool(mine) and max(mine)[1] == p["root"]


def rules(worlds, coordinates, events):
    """events {root: (compatible set, {rule: set})} -> {rule: value} by the definition, world by world."""
    alive = [i for i in range(len(worlds)) if all(i in c for c, _ in events.values())]
    out = {}
    for j, r in enumerate(coordinates):
        if alive and len({worlds[i][j] for i in alive}) == 1 and sum(all(i in v.get(r, ()) for i in alive) for _, v in events.values()) >= 2:
            out[r] = worlds[alive[0]][j]
    return out


def state(packets, reg, clock):
    """{scope: dict(live, disputed, expired, revoked, candidate, supports)}"""
    good = {canonical(p): p for p in packets if accepted(p, reg)}.values()
    out = {}
    for sc, s in reg["scopes"].items():
        floor, seen = {}, {}
        for p in good:
            if p["scope"] == sc:
                k = p["publisher"], p["lineage"]
                if p["kind"] == "withdrawal":
                    floor[k] = max(floor.get(k, 0), p["revision"])
                else:
                    seen.setdefault(k, {}).setdefault(p["revision"], []).append(p)
        revoked = {r for r, o in reg["origins"].items() if o["scope"] == sc and o["revision"] <= floor.get((o["publisher"], o["lineage"]), 0)}
        by = {}
        for k, revisions in seen.items():
            n = max(revisions)
            if n > floor.get(k, 0):
                for p in revisions[n]:
                    by.setdefault(p["root"], []).append((len(revisions[n]) > 1, p, (reg["origins"][p["root"]]["publisher"], reg["origins"][p["root"]]["lineage"]) == k))
        live, disputed, expired = {}, set(), set()
        for r, ps in by.items():
            if r in revoked:
                continue
            if any(d for d, _, _ in ps) or len({canonical(content(p)) for _, p, _ in ps}) > 1:
                disputed.add(r)
                continue
            until = [p["valid_until"] for _, p, own in ps if own] or [min(p["valid_until"] for _, p, _ in ps)]
            if until[0] < clock:
                expired.add(r)
            else:
                live[r] = (set(ps[0][1]["compatible"]), {a: set(b) for a, b in ps[0][1]["votes"].items()})
        newest = {}
        for r in live:
            newest[family(r)] = max(newest.get(family(r), r), r, key=lambda x: reg["origins"][x]["revision"])
        live = {r: live[r] for r in newest.values()}
        have, supports = rules(s["worlds"], s["coordinates"], live), {}
        for q, v in have.items():
            found = []
            for n in range(2, len(live) + 1):
                for c in combinations(sorted(live), n):
                    if not any(set(f) <= set(c) for f in found) and rules(s["worlds"], s["coordinates"], {r: live[r] for r in c}).get(q) == v:
                        found.append(list(c))
            supports[q] = sorted(found)
        out[sc] = dict(live=sorted(live), disputed=sorted(disputed), expired=sorted(expired), revoked=sorted(revoked), candidate=have, supports=supports)
    return out
