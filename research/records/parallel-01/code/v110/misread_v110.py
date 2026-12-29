"""Bad rule or misread story? python -B misread_v110.py dev2|main [read]      Evaluator only.
For every clean or mixed lesson whose ordinary agreed replies contradict it: the links on the cheapest proofs of the challenged forecast (safety19.Doubt.proof), lowest reader margin first, against the true links and, where a reading exists, against reader 23509. `read` first reads only those stories with 23509 in <split>/other.
Another reader seed is another view with the same design and training texts, not an independent checker."""
from lane110 import *
from safety19 import Doubt


def cases(split):
    s = SPLITS[split]
    lock, sealed = opened(s["folder"] / f"locked-{ROUTE}.json"), opened(s["sealed"] / f"replies-{ROUTE}.json")
    said = defaultdict(dict)
    for r in sealed["replies"]:
        said[r["episode"]][r["probe"]] = r
    for e, p in sorted(sealed["picks"].items()):
        if p["lesson"] and p["kind"] != "double-fault":
            c = lock[e]["lessons"][p["lesson"]]["checks"]["standard"]
            for u, y in zip(c["probes"], c["expected"]):
                t = said[e][u]["A"][0] if said[e][u]["A"][0] == said[e][u]["B"][0] else None
                yield p, lock[e], u, y, t


def main(split, how=""):
    begin(split)
    s = SPLITS[split]
    folder, other = s["folder"], s["folder"] / "other"
    against = [(p, ep, u, y, t) for p, ep, u, y, t in cases(split) if t is not None and t != y]
    if how == "read" and against and not other.exists():
        import reader
        want = {u for _, _, u, _, _ in against}
        other.mkdir()
        save(other / "items.json", [i for i in load(folder / "items.json") if i["id"] in want])
        reader.read(other, "23509")
    X = Doubt.__new__(Doubt)
    X.panel, X.stories, X.gold = {r["id"]: r for r in rows(folder / f"panel-{READER}.jsonl")}, view_of(folder, ROUTE), load(s["sealed"] / "gold.json")["stories"]
    second, out = view_of(other, "23509-B") if (other / "panel-23509.jsonl").exists() else None, []
    for p, ep, u, y, t in against:
        row = dict(seen=dict(where={}, worlds=ep["seen"]["worlds"]), pair=ep["pair"])
        d, q, links = X.proof(row, {int(j): v for j, v in ep["lessons"][p["lesson"]]["rules"].items()}, u)
        true = set(map(tuple, X.gold[d]["edges"]))
        r = dict(episode=ep["episode"], block=p["block"], kind=p["kind"], probe=u, links=len(links), misread=[l not in true for l in links], story_read_right=set(map(tuple, X.stories(d)[0])) == true)
        if second:
            word = {(a, b): w for a, b, w in second(d)[0]}
            r["second_view_same"] = [word.get(l[:2]) == l[2] for l in links]
        out.append(r)
    n = {k: dict(contradictions=len(z), with_a_misread_link_on_the_proof=sum(any(r["misread"]) for r in z), lowest_margin_link_is_misread=sum(r["misread"][:1] == [True] for r in z), second_view_differs_on_the_lowest=sum(r["second_view_same"][:1] == [False] for r in z if "second_view_same" in r), second_view_differs_somewhere=sum(not all(r["second_view_same"]) for r in z if "second_view_same" in r)) for k in ("clean", "mixed") for z in [[r for r in out if r["kind"] == k]]}
    probes = Counter(p["kind"] for p, *_ in cases(split))
    save(folder / "misread.json", dict(summary=n, probes=dict(probes), rows=out))
    print(json.dumps(dict(summary=n, probes=dict(probes))))


if __name__ == "__main__":
    main(*sys.argv[1:])
