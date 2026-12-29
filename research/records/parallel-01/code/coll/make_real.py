"""Three real base cases for the mechanics, from the first development episodes that hold the needed structure, taken in order. Evaluator. python -B make_real.py
Structure: in one episode two origins that give one slot (r1, r2) and three that give the other in every pair (r3, r4, r5), two readings that leave the first slot open (a1, a2); from the next episode with a disjoint slot pair two origins of a rule (u1, u2)."""
from lane import *
import oracle, procs, reference
from itertools import combinations as comb


def main():
    s = begin("dev")
    F = s["folder"]
    eps, desk, items, sib, stories, reg = load(F / "episodes.json"), load(F / "desk.json"), load(F / "items.json"), load(F / "siblings.json"), view_of(F, ROUTE), load(F / "registry.json")
    o, out, log = oracle.Oracle(s["sealed"], F), [], []

    def events(ep):
        """{uid: (compatible, votes by slot position)} with the teacher's replies, by the reference's own arithmetic."""
        D, got = desk[ep["episode"]], {}
        W = [tuple(w) for w in D["worlds"]]
        for u in ep["order"]:
            _, _, terms, traces = D["standard"][u]
            y = o.raw_reply(u)
            keep = [i for i, t in enumerate(terms) if t is None or t == y]
            if y is None or not keep:
                continue
            near = lambda i, j: [k for k, v in enumerate(W) if v[j] != W[i][j] and all(v[q] == W[i][q] for q in range(len(v)) if q != j)]
            got[u] = (set(keep), {j: {i for i in keep if terms[i] == y and j in traces[i] and any(terms[k] not in (None, y) for k in near(i, j))} for j in range(len(W[0]))})
        return W, got

    give = lambda W, E, us: reference.rules(W, list(range(len(W[0]))), {u: E[u] for u in us})
    ready = [(ep, *events(ep)) for ep in eps]
    for n, (ep, W, E) in enumerate(ready):
        if len(out) == 3:
            break
        us, found = [u for u in ep["order"] if u in E], None
        for one in (0, 1):
            two = 1 - one
            A = next((c for c in comb(us, 2) if set(give(W, E, c)) == {one}), None)
            if A is None:
                continue
            rest = [u for u in us if u not in A]
            B = next((c for c in comb(rest, 3) if all(set(give(W, E, q)) == {two} for q in comb(c, 2)) and set(give(W, E, A + c)) == {0, 1} and all(one not in give(W, E, c + (a,)) for a in A)), None)
            if B is None:
                continue
            free = [u for u in rest if u not in B]
            C = next((c for c in comb(free, 2) if one not in give(W, E, c + B[:2]) and two in give(W, E, c + B[:2]) and len(E[c[0]][0]) < len(W)), None)
            if C:
                found = one, A, B, C
                break
        if not found:
            log.append(dict(episode=ep["episode"], reason="structure not present"))
            continue
        other = next(((e2, c) for k in range(1, len(ready)) for e2, W2, E2 in [ready[(n + k) % len(ready)]] if not set(e2["pair"]) & set(ep["pair"]) for c in [next((c for c in comb([u for u in e2["order"] if u in E2], 2) if give(W2, E2, c)), None)] if c), None)
        if not other:
            log.append(dict(episode=ep["episode"], reason="no unrelated rule"))
            continue
        one, A, B, C = found
        e2, U = other
        flip = (lambda x: x) if one == 0 else (lambda x: x[::-1])                          # rule 0 is always the one with two supports
        story = lambda u: dict(uid=u, root=reg[u], reply=o.raw_reply(u), edges=stories(u)[0], query=stories(u)[1])
        targets = sorted(x["id"] for x in sib if x["episode"] == ep["episode"])[:12] + sorted(x["id"] for x in sib if x["episode"] == e2["episode"])[:6]
        out.append(dict(name=f"real-{len(out)}", episode=ep["episode"], other=e2["episode"], scopes=[[flip(list(ep["pair"])), flip(ep["domains"])], [e2["pair"], e2["domains"]]], donors={r: story(u) for r, u in zip(("r1", "r2", "r3", "r4", "r5", "a1", "a2", "u1", "u2"), (*A, *B, *C, *U))}, cases={u: dict(edges=stories(u)[0], query=stories(u)[1]) for u in targets}))
        log.append(dict(episode=ep["episode"], reason="taken", unrelated=e2["episode"]))
    save(LANE / "mech/real-cases.json", out)
    save(LANE / "mech/real-cases-log.json", log)
    print(len(out), log)
    if len(out) != 3:
        raise SystemExit("Fewer than three real cases")


main()
