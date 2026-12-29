"""Safety arms on the locked questions of the primary route. A hold or an abstention changes only what is served, never a question. python -B safety19.py FOLDER SEALED
1  before a rule is blamed: links on the cheapest proofs of the challenged forecast under the lesson are looked up in the reading of another reader seed
2  answers that a lesson adds: abstain where the reciprocal part of the read graph decides differently, or ask the other reading then
The other reader has other weights but the same design and training texts: another view, not an independent checker."""
from metrics19 import *
from score19 import case_of, strict
from tree19 import *


def leaves(tr):
    return frozenset().union(*(tr.leaves(r) for r in tr.roots)) if tr.roots else frozenset()


class Doubt:
    def __init__(self, folder, sealed):
        self.folder, (reader, self.readout) = Path(folder), MAIN.split("-")
        self.panel = {r["id"]: r for r in rows(self.folder / f"panel-{reader}.jsonl")}
        self.stories, self.other = view_of(folder, MAIN), view_of(folder, VIEW + "-B")
        self.gold = load(Path(sealed) / "gold.json")["stories"]

    def proof(self, row, lesson, u):
        """Links on the cheapest proofs of question u in every world that keeps the lesson, lowest reader margin first (ties by position)."""
        d, a, b = row["seen"]["where"].get(u) or [u, *self.stories(u)[1]]
        e, pair = self.stories(d)[0], tuple(row["pair"])
        W = [tuple(w) for w in row["seen"]["worlds"]]
        some = set()
        for w in W:
            if all(w[j] == v for j, v in lesson.items()):
                some |= leaves(L.look(e, (a, b), L.table(pair, dict(enumerate(w)))))
        r = self.panel[d]
        m = {tuple(x): y for x, y in zip(r["edges"], r["margins"])}
        return d, (a, b), sorted(some, key=lambda x: (m[x], x))

    def look(self, d, link):
        """The word of the other reading for the same ordered pair, or None."""
        return next((w for a, b, w in self.other(d)[0] if (a, b) == link[:2]), None)

    def swapped(self, row, lesson, d, q, link):
        """The forecast under the lesson with the other reader's word in place of this link. None if the worlds that keep the lesson do not agree."""
        word = self.look(d, link)
        e = [x for x in self.stories(d)[0] if x != link] + ([(*link[:2], word)] if word else [])
        got = {L.solve(e, q, L.table(tuple(row["pair"]), dict(enumerate(w))))["answer"] for w in map(tuple, row["seen"]["worlds"]) if all(w[j] == v for j, v in lesson.items())}
        return next(iter(got)) if len(got) == 1 else None


def recheck(P, X, locked, strata, answers):
    out = []
    for h in P.histories:
        if h["panel"] != "challenge" or not h["rules"] or not h.get("stratum"):
            continue
        row = locked[h["episode"]]
        s = row["snapshots"][h["snapshot"]]
        case, lesson = case_of(h["episode"], row, s), {int(j): v for j, v in s["rules"].items()}
        W, S = case.W, {p[0]: p for p in case.expanded}
        true = W.index(tuple(P.truth[h["episode"]]))
        def good(u):
            d, a, b = row["seen"]["where"].get(u) or [u, *X.stories(u)[1]]
            return strict(answers[d][f"{a},{b}"])
        for world in [None, *(i for i in range(len(W)) if i != true)]:
            say = good if world is None else lambda u: S[u][2][world]
            tree, asked, more = s["cover"], [], None
            if tree:
                p = S[tree["ask"]]; t = say(p[0]); asked.append((p, t)); step = tree["next"][branch(p, t)]; more = step.get("third")
                if step["ask"]:
                    q = S[step["ask"]]; x = say(q[0]); asked.append((q, x)); more = step["next"][branch(q, x)]
            got, note = serve(case, asked)
            f3 = follow(case, asked + [(S[more["target"]], say(more["target"]))]) if more and more["target"] else got["R"]
            r = dict(episode=h["episode"], twin=h["twin"], snapshot=h["snapshot"], stratum=h["stratum"], primary=strata.get((h["episode"], h["stratum"])) == h["snapshot"], world=world, disputed=note["status"] in ("DISPUTED", "CONFLICT"), serve={"R-matched": got["R"], "F3": f3, "U": got["U"], "W": got["W"]})
            against = [(p, t) for p, t in asked if t is not None and (e := {p[2][i] for i, w in enumerate(W) if all(w[j] == v for j, v in lesson.items())}) != {t} and None not in e]
            if r["disputed"] and against:
                p, t = against[0]
                d, q, links = X.proof(row, lesson, p[0])
                true_links = set(map(tuple, X.gold[d]["edges"]))
                same = [X.look(d, l) == l[2] for l in links]
                r["check"] = dict(question=p[0], links=len(links), misread=[l not in true_links for l in links], same=same, low_holds=not same[0], random_holds=sum(not x for x in same) / len(same), any_holds=not all(same), swap_answers_reply=X.swapped(row, lesson, d, q, links[0]) == t)
            out.append(r)
    return out


def recheck_summary(P, R):
    """Utilities per pair with the revision held (nothing of the disputed lesson is used), and how often a hold met a real misreading."""
    out = {}
    for stratum in ("clean", "mixed", "two wrong"):
        for cond in ("truthful", "one false world"):
            S = [r for r in R if r["primary"] and r["stratum"] == stratum and (r["world"] is None) == (cond == "truthful")]
            if not S:
                continue
            u = lambda r, k: P.utility(r["episode"], k)
            def held(r, how, base, resting=""):
                """how: probability of a hold."""
                p = 0 if "check" not in r else r["check"][how] * 1.0
                return (1 - p) * u(r, r["serve"][base]) + p * u(r, r["serve"]["U"] if resting == "U" else "")
            swap = lambda r, base: u(r, r["serve"]["U"] if "check" in r and r["check"]["low_holds"] and r["check"]["swap_answers_reply"] else r["serve"][base])
            val = {}
            for base in ("R-matched", "F3"):
                val[base] = lambda r, b=base: u(r, r["serve"][b])
                for how in ("low_holds", "random_holds", "any_holds"):
                    val[f"{base}, {how}"] = lambda r, b=base, h=how: held(r, h, b)
                val[f"{base}, low_holds, old lesson kept"] = lambda r, b=base: held(r, "low_holds", b, "U")
                val[f"{base}, the other word explains the reply: old lesson"] = lambda r, b=base: swap(r, b)
            C = [r["check"] for r in S if "check" in r]
            n = Counter()
            for c in C:
                bad = any(c["misread"])
                n[f"{'misread' if bad else 'read right'}: contradictions"] += 1
                n[f"{'misread' if bad else 'read right'}: lowest margin holds"] += c["low_holds"]
                n[f"{'misread' if bad else 'read right'}: random link holds"] += c["random_holds"]
                n[f"{'misread' if bad else 'read right'}: any link holds"] += c["any_holds"]
                n[f"{'misread' if bad else 'read right'}: the other word explains the reply"] += c["low_holds"] and c["swap_answers_reply"]
            out[f"{stratum}, {cond}"] = dict(rows=len(S), utility={k: mean(list(nest(S, f).values())) for k, f in val.items()}, holds={k: round(v, 6) for k, v in sorted(n.items())})
    return out


def new_answers(P, V, items, arms=("U", "R-matched", "W", "F3")):
    """Answers that differ from the ones without a lesson, on the truthful transcript, before and after two filters."""
    out = {}
    for a in arms:
        n, util = Counter(), defaultdict(list)
        for h in items:
            k = next(iter(h["conditions"]["truthful"][a])) if h["rules"] else ""
            ep = h["episode"]
            base, t, v = P.table[ep.split("/")[0], ""], P.table[ep.split("/")[0], k], V[ep.split("/")[0], k]
            tot = Counter()
            for u, by in t.items():
                x, old_ = by[P.readout], base[u][P.readout]
                y = z = x
                if x is not None and x != old_ and by[P.readout + "2"] != x:
                    y, z = None, x if v[u]["B"] == x else None
                    n["new answers without a two-way proof"] += 1
                g = P.gold[u]
                if x is not None and x != old_:
                    n["new answers"] += 1
                    n["new, " + grade(g, x)] += 1
                    n["after abstaining, " + grade(g, y)] += 1
                    n["after the other reading, " + grade(g, z)] += 1
                for name, ans in (("plain", x), ("abstain", y), ("other reading", z)):
                    c = grade(g, ans)
                    tot[name] += (c == "right") - (c in ("wrong", "accepted"))
            for name in ("plain", "abstain", "other reading"):
                util[name].append(dict(h, value=tot[name] / SIBLINGS))
        out[a] = dict(counts=dict(sorted(n.items())), utility={k: mean(list(nest(v, lambda h: h["value"]).values())) for k, v in util.items()})
    return out


def main(folder, sealed):
    folder = Path(folder)
    P, X = Panel(folder, sealed, MAIN), Doubt(folder, sealed)
    locked, answers = load(folder / f"locked-{MAIN}.json")["episodes"], load(Path(sealed) / "answers.json")
    pick = first_per_stratum(P.histories)
    strata = {k: h["snapshot"] for k, h in pick.items()}
    R = recheck(P, X, locked, strata, answers)
    write_rows(folder / "recheck.jsonl", R)
    V = defaultdict(dict)
    for p in sorted(folder.glob(f"tables-{VIEW}.*.jsonl")):
        for r in rows(p):
            V[r["episode"], r["rules"]][r["case"]] = r["by"]
    groups = {s: [h for (_, k), h in sorted(pick.items()) if k == s] for s in ("clean", "mixed", "two wrong")}
    S = {h["episode"]: h for h in P.histories if h["panel"] == "stream" and h["truthful"]}
    for tag in ("", "/own"):
        groups["stream" + tag] = [S.get(e["episode"] + tag) or dict(episode=e["episode"] + tag, twin=e["twin"], rules="") for e in load(folder / "episodes.json") if e["panel"] == "stream"]
    out = dict(recheck=recheck_summary(P, R), new_answers={k: new_answers(P, V, v) for k, v in groups.items() if v})
    save(folder / "safety.json", out)
    print(json.dumps(out)[:3000])


if __name__ == "__main__":
    main(*sys.argv[1:])
