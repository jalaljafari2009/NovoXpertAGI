"""Evaluator: why each right answer was lost and each bad answer appeared. One row per such target. python -B diagnose_seed.py SPLIT ROUTE
Classes, in this order: rule_wrong (a served value differs from the truth and is on a cheapest proof), read_broken (the same rules give the reference answer on the true links), solver_misuse (rules right, links of the cheapest proofs right, answer still wrong), mixed_read (the true links do not give the reference answer either, and the proof holds a misread link).
Flag scope: the proof uses a served slot only through its mirrored key while no counted receipt used that key."""
from lane import *
import exact
from score_seed import Scored, rules_of_key, served
PAIRS = (("no_lesson", "split"), ("no_lesson", "pair"), ("split", "pair"))


def proof(edges, q, table):
    """Links and rule keys on all cheapest proofs."""
    tr = L.look(edges, q, table)
    links = set().union(*(tr.leaves(r) for r in tr.roots)) if tr.roots else set()
    seen, stack, used = set(), list(tr.roots), set()
    while stack:
        n = stack.pop()
        if n not in seen:
            seen.add(n)
            for i, j in tr.parents[n] if tr.costs[n] > 1 else ():
                used.add((L.words[i[2]][0], L.words[j[2]][0]))
                stack += [i, j]
    return tr.outcome["answer"], tr.outcome["status"], sorted(links), used


def main(split, route):
    s = begin(split)
    S, stories, lock = Scored(s["folder"], s["sealed"], route, served(s["folder"], route)), view_of(s["folder"], route), load(s["folder"] / f"locked-{route}.json")["episodes"]
    asked = defaultdict(list)
    for r in rows(s["folder"] / f"receipts-{route}.jsonl"):
        asked[r["episode"], r["arm"]].append(r["uid"])
    out, bad = [], {"wrong", "unsupported"}
    for a, b in PAIRS:
        for r in S.paired(a, b):
            g, h = exact.grade(r["gold"], r["control"]), exact.grade(r["gold"], r["candidate"])
            if g == h or not (g == "right" or h in bad):
                continue
            u, e = r["case"], S.stories[r["case"]]["episode"]
            pair, k = tuple(lock[e]["pair"]), S.serve[e, b]
            rules, truth = rules_of_key(k), S.truth[e]
            T, (links, q, _) = L.table(pair, rules), stories(u)
            ans, status, on, used = proof(links, q, T)
            if ans != r["candidate"]:
                raise SystemExit("The proof and the table disagree")
            true = set(map(tuple, S.stories[u]["edges"]))
            on_true = L.solve(sorted(true), q, T)["answer"]
            wrong = [j for j, v in rules.items() if truth[j] != v]
            used_slots = sorted({j for j, z in enumerate(pair) if used & set(L.slots[z])})
            misread = sum(l not in true for l in on)
            why = "rule_wrong" if set(wrong) & set(used_slots) or wrong and not on else "read_broken" if on_true == r["gold"] else "solver_misuse" if not misread else "mixed_read"
            seen_keys = set().union(*(proof(stories(d)[0], stories(d)[1], T)[3] for d in asked[e, b])) if asked[e, b] else set()
            out.append(dict(block=r["block"], episode=e, case=u, control=a, candidate=b, move=f"{g} -> {h}", cause=why, scope=any(used & set(L.slots[pair[j]]) and not used & set(L.slots[pair[j]]) & seen_keys for j in rules), rules=k, wrong_values=len(wrong), used_new_slots=[j for j in used_slots if j in rules], proof_links=len(on), misread_links=misread, status=status, k=S.stories[u]["k"]))
    write_rows(s["folder"] / f"diagnosis-{route}.jsonl", out)
    tot = {f"{b} - {a}": dict(Counter(f"{r['move']}: {r['cause']}" + (", untested key" if r["scope"] else "") for r in out if (r["control"], r["candidate"]) == (a, b))) for a, b in PAIRS}
    save(s["folder"] / f"diagnosis-{route}.json", dict(counts=tot, by_block={f"{b} - {a}": dict(Counter(r["block"] for r in out if (r["control"], r["candidate"]) == (a, b))) for a, b in PAIRS}))
    print(split, route, json.dumps(tot))


if __name__ == "__main__":
    main(*sys.argv[1:])
