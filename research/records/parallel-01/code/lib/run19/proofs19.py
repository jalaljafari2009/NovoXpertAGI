"""Record only, no score: proofs, costs and rivals of every asked question and of every target answer under what U, R-matched, W, F3 and UNI serve on the chosen histories.
Written after the freeze, reads the locked files and changes nothing. python -B proofs19.py FOLDER SEALED K N"""
from metrics19 import *


def proof(edges, q, table, hidden):
    tr = L.look(edges, q, table)
    links = sorted(frozenset().union(*(tr.leaves(r) for r in tr.roots))) if tr.roots else []
    seen, stack, rules = set(), list(tr.roots), set()
    while stack:
        n = stack.pop()
        if n not in seen:
            seen.add(n)
            for i, j in tr.parents[n] if tr.costs[n] > 1 else ():
                rules.add((L.words[i[2]][0], L.words[j[2]][0]))
                stack += [i, j]
    return dict(answer=tr.outcome["answer"], status=tr.outcome["status"], links=links, rules=sorted("+".join(r) for r in rules), hidden_slots=sorted({hidden[r] for r in rules if r in hidden}), candidates=[[c[2], tr.costs[c]] for c in tr.contenders])


def main(folder, sealed, k, n):
    folder = Path(folder)
    P, stories, locked = Panel(folder, sealed, MAIN), view_of(folder, MAIN), load(folder / f"locked-{MAIN}.json")["episodes"]
    items = load(folder / "siblings.json")
    out, done = [], set()
    for (e, s), h in ((x, h) for x, h in sorted(first_per_stratum(P.histories).items()) if sorted(locked).index(x[0]) % int(n) == int(k)):  # whole episodes, KINTYPE repeats are dropped whatever N is
        row = locked[e]
        pair = tuple(row["pair"])
        hidden = {x: j for j, a in enumerate(pair) for x in L.slots[a]}
        rules = lambda t: {int(x.split("=")[0]): x.split("=")[1] for x in t.split(",") if x}
        t = h["transcript"]
        third_ = t.get("third", {})
        for u in dict.fromkeys([r[0] for r in row["snapshots"][h["snapshot"]]["receipts"]] + [a["question"] for a in t["asked"] + t["natural"]] + [third_[x] for x in ("target", "uniform") if x in third_]):
            d, a, b = row["seen"]["where"].get(u) or [u, *stories(u)[1]]
            out.append(dict(kind="question", episode=e, stratum=s, snapshot=h["snapshot"], question=u, under=h["rules"], **proof(stories(d)[0], (a, b), L.table(pair, rules(h["rules"])), hidden)))
        for arm in ("U", "R-matched", "W", "F3", "UNI"):
            r = next(iter(h["conditions"]["truthful"][arm]))
            if (e, r) in done:
                continue
            done.add((e, r))
            for i in items:
                if i["episode"] == e:
                    g, q, _ = stories(i["id"])
                    p = proof(g, q, L.table(pair, rules(r)), hidden)
                    if p["answer"] != P.table[e, r][i["id"]][P.readout]:
                        raise SystemExit("The proof and the table disagree")
                    out.append(dict(kind="held_out", episode=e, case=i["id"], under=r, **p))
    write_rows(folder / f"proofs.{k}.jsonl", out)
    print(len(out))


if __name__ == "__main__":
    main(*sys.argv[1:])
