"""Exploratory, outside every decision: the jointly planned pair of the kit (choose_pair) on the prequalified histories. The pair is chosen before any reply is looked up.
python -B explore19.py FOLDER SEALED K N   (then: python -B explore19.py FOLDER SEALED join N)"""
from metrics19 import *
from pair19 import choose_pair
from score19 import case_of, strict
from tree19 import *


def main(folder, sealed, k, n):
    folder = Path(folder)
    if k == "join":
        R = [r for i in range(int(n)) for r in rows(folder / f"pairs.{i}.jsonl")]
        P = Panel(folder, sealed, MAIN)
        H = {(h["episode"], h["snapshot"]): h for h in P.histories}
        out = {}
        for s in ("clean", "mixed", "two wrong"):
            S = [r for r in R if r["stratum"] == s]
            if S:
                u = {m: mean(list(nest([dict(H[r["episode"], r["snapshot"]], serve=r["serve"][m]) for r in S], lambda h: P.utility(h["episode"], h["serve"])).values())) for m in S[0]["serve"]}
                c = {m: dict(sum((Counter(P.count(r["episode"], r["serve"][m])) for r in S), Counter())) for m in S[0]["serve"]}
                out[s] = dict(histories=len(S), questions=sum(len(r["asked"]) for r in S), utility=u, counts=c)
        save(folder / "explore.json", out)
        return print(json.dumps(out))
    P = Panel(folder, sealed, MAIN)
    locked, answers, stories = load(folder / f"locked-{MAIN}.json")["episodes"], load(Path(sealed) / "answers.json"), view_of(folder, MAIN)
    out = []
    for (e, s), h in sorted(first_per_stratum(P.histories).items())[int(k)::int(n)]:
        row = locked[e]
        case = case_of(e, row, row["snapshots"][h["snapshot"]])
        S = {p[0]: p for p in case.expanded}
        pick = choose_pair(case.W, case.lesson, case.expanded, spent(case))
        def good(u):
            d, a, b = row["seen"]["where"].get(u) or [u, *stories(u)[1]]
            return strict(answers[d][f"{a},{b}"])
        asked = [(S[u], good(u)) for u in pick]
        got, note = serve(case, asked)
        out.append(dict(episode=e, stratum=s, snapshot=h["snapshot"], asked=[[p[0], t] for p, t in asked], status=note["status"], serve=dict(planned_pair_forced=got["W"], planned_pair_two_families=got["R"], F3=next(iter(h["conditions"]["truthful"]["F3"])), W=got and next(iter(h["conditions"]["truthful"]["W"])))))
    write_rows(folder / f"pairs.{k}.jsonl", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
