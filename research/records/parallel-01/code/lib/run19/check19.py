"""Checks that need nobody's trust in the main code path. python -B check19.py PART FOLDER SEALED
solver   a second solver under other names for all words and types, every target, rule set and readout of every table
numbers  people renumbered: every locked choice of some episodes again
apart    families, wordings, chains: train, development, donors, siblings, earlier panels
frozen   see freeze19.py"""
from lock19 import *
from score19 import sets_of
import csv
import mini_kin
from collections import Counter


def solver(folder, sealed):
    folder, bad, n = Path(folder), Counter(), Counter()
    words = {w: "w" + tie("alias", w)[:8] for w in L.words}
    types = {t: "t" + tie("alias", t)[:8] for t in {x[0] for x in L.words.values()}}
    W2 = {words[w]: (types[t], s) for w, (t, s) in L.words.items()}
    of = {x: w for w, x in W2.items()}
    solve = mini_kin.make(W2, of)
    inv = {types[a]: types[b] for a, b in L.inverse.items()}
    items, eps = {i["id"]: i for i in load(folder / "items.json")}, {e["episode"]: e for e in load(folder / "episodes.json")}
    for path in sorted(folder.glob("tables-*.jsonl")):
        reader = path.name.split("-")[1].split(".")[0]
        g = graphs(folder, reader) if reader not in KEPT_ else KEPT_[reader]
        KEPT_[reader] = g
        for r in rows(path):
            ep, i = eps[r["episode"]], items[r["case"]]
            table = {(types[a], types[b]): types[t] for (a, b), t in L.partial(ep["pair"]).items()}
            for x in filter(None, r["rules"].split(",")):
                j, v = x.split("=")
                ks = L.slots[ep["pair"][int(j)]]
                table[types[ks[0][0]], types[ks[0][1]]] = types[v]
                if len(ks) == 2:
                    table[types[ks[1][0]], types[ks[1][1]]] = inv[types[v]]
            q = [i["people"].index(x) for x in i["question"]]
            sex = [i["genders"][x] for x in i["people"]]
            done = {}
            for k, y in r["by"].items():
                e = [(a, b, words[w]) for a, b, w in g[r["case"]][k[0]]]
                if k.endswith("2"):                                          # the reciprocal part, written out again here
                    have = set(e)
                    e = [(a, b, w) for a, b, w in e if W2[w][1] == sex[b] and (b, a, of[inv[W2[w][0]], sex[a]]) in have]
                f = frozenset(e)
                if f not in done:
                    done[f] = solve(e, *q, table)["answer"]
                n[reader] += 1
                bad[reader] += done[f] != (words[y] if y else None)
    return dict(answers=dict(n), different=dict(bad))


KEPT_ = {}


def numbers(folder, sealed, most=6):
    """People get other numbers; the prior, the menu, the lock and all trees must stay the same."""
    folder = Path(folder)
    stories, reg, locked = view_of(folder, MAIN), load(folder / "registry.json"), load(folder / f"locked-{MAIN}.json")["episodes"]
    perm = {}
    def other(uid):
        e, q, sex = stories(uid)
        if uid not in perm:
            p = list(range(len(sex)))
            random.Random("renumber" + uid).shuffle(p)
            perm[uid] = p
        p = perm[uid]
        back = [0] * len(p)
        for i, x in enumerate(p):
            back[x] = sex[i]
        return sorted((p[a], p[b], w) for a, b, w in e), (p[q[0]], p[q[1]]), back
    eps = [e for e in load(folder / "episodes.json") if e["panel"] == "challenge"]
    eps = sorted(eps, key=lambda e: tie("renumbered", e["episode"]))[:most]
    out = Counter()
    for ep in eps:
        D = desk(ep, other, reg, MAIN, None, {})
        row = locked[ep["episode"]]
        F = flow(ep, D)
        out["flows"] += 1
        out["flows different"] += [(f["first"], f["second"], f["terms"]) for f in F] != [(f["first"], f["second"], f["terms"]) for f in row["flow"]]
        for sid, s in row["snapshots"].items():
            if s["rules"]:
                t = json.loads(json.dumps(plan(ep, D, s["receipts"])))
                out["histories"] += 1
                out["histories different"] += any(t[k] != s[k] for k in ("id", "rules", "first", "cover", "cover_old", "historical"))
    return dict(out)


def apart(folder, sealed):
    folder, out = Path(folder), {}
    items, gold, eps = load(folder / "items.json"), load(Path(sealed) / "gold.json")["stories"], load(folder / "episodes.json")
    fam = {i["id"]: frozenset(i["people"]) for i in items}
    train = set()
    for p in sorted((old.NT3 / "data/nt3").glob("*.csv")):
        for r in csv.DictReader(open(p, encoding="utf-8")):
            if "genders" in r:
                train.add(frozenset(x.split(":")[0] for x in r["genders"].split(",")))
    B0 = Path("<local>")
    others = {f: load(B0 / f) for f in ("brain017/run/items.json", "brain018/run/items.json", "brain018/rehearsal/run/items.json", "brain019/dev/run/items.json", "brain019/dev2/run/items.json") if (B0 / f).resolve() != (folder / "items.json").resolve()}
    before = {frozenset(i.get("people") or i["genders"]) for v in others.values() for i in v}
    said = {old.masked(i["text"]) for v in others.values() for i in v}
    out["stories"], out["families"] = len(items), len(set(fam.values()))
    out["families in the reader's training or test files"], out["training families looked at"] = len(set(fam.values()) & train), len(train)
    out["families in earlier or development panels"] = len(set(fam.values()) & before)
    out["wordings in earlier or development panels"] = sum(old.masked(i["text"]) in said for i in items)
    out["wordings used twice"] = len(items) - len({old.masked(i["text"]) for i in items})
    chains = {r: {tuple(g["chain"]) for g in gold.values() if g["answer"] is not None and (g["role"] == "target") == (r == "siblings")} for r in ("donors", "siblings")}
    out["chains"] = dict({k: len(v) for k, v in chains.items()}, shared_by_donors_and_siblings=len(chains["donors"] & chains["siblings"]))
    out["lengths of supported siblings"] = dict(sorted(Counter(g["k"] for g in gold.values() if g["role"] == "target" and g["answer"] is not None).items()))
    out["slot use"] = {p: dict(sorted(Counter(s for e in eps[::2] if e["panel"] == p for s in e["pair"]).items())) for p in ("stream", "challenge")}
    out["donors whose reference proof touches a hidden slot"] = {p: sum(bool((g.get("tag") or "").split(",")[0].replace("slots", "").strip()) for g in gold.values() if g["panel"] == p and g["role"] in ("prior", "menu", "bank")) for p in ("stream", "challenge")}
    out["donors"] = {p: sum(g["panel"] == p and g["role"] in ("prior", "menu", "bank") for g in gold.values()) for p in ("stream", "challenge")}
    return out


if __name__ == "__main__":
    part, folder, sealed = sys.argv[1:4]
    r = globals()[part](folder, sealed)
    save(Path(folder) / f"check-{part}.json", r)
    print(part, json.dumps(r))
