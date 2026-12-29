"""One worker of the replay: everything that follows from the stored readings of some episodes. It streams the big files and keeps only its own stories. Standard library only."""
import json, re
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path
import mini
from study import HARM, VALUE, grade
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
ID, EP = re.compile(r'"id":"([^"]+)"'), re.compile(r'"episode":"([^"]+)"')


def rows(path, field=None, keep=None):
    """Lines of a file; with field and keep only those whose field is in keep, decided before the line is parsed."""
    if not Path(path).exists():
        return
    with open(path, encoding="utf-8") as h:
        for line in h:
            if field is None or (m := field.search(line)) and m[1] in keep:
                yield json.loads(line)


class Report:
    """Counts what was compared and keeps the first differences."""

    def __init__(self):
        self.n, self.bad, self.first, self.known = Counter(), Counter(), {}, {}

    def same(self, what, a, b, where=""):
        self.n[what] += 1
        if json.loads(json.dumps(a)) != json.loads(json.dumps(b)):
            self.bad[what] += 1
            self.first.setdefault(what, str(where))

    def out(self):
        return dict(n=dict(self.n), bad=dict(self.bad), first=self.first, known=self.known)


class Part:
    """The stories of the episodes k, k+n, k+2n, ... of one panel and reader."""

    def __init__(self, folder, reader, k, n):
        self.f, self.r = Path(folder), Report()
        self.eps = load(self.f / "episodes.json")[k::n]
        names = {e["episode"] for e in self.eps}
        self.T = {e["episode"]: mini.Tongue(self.f / "visible" / f"{e['twin']}.json") for e in self.eps}
        self.items = {i["id"]: i for i in rows(self.f / "items.jsonl", EP, names)}
        self.reg, self.graph, self.targets = load(self.f / "registry.json"), {}, defaultdict(dict)
        for t in rows(self.f / "targets.jsonl", EP, names):
            self.targets[t["episode"]][t["case"]] = t
        for r in rows(self.f / f"panel-{reader}.jsonl", ID, self.items):
            i = self.items[r["id"]]
            T, edges = self.T[i["episode"]], [tuple(e) for e in r["edges"]]
            self.r.same("read links from scores", sorted(mini.by_scores(T, r)), sorted(edges), r["id"])
            S = mini.by_claims(r)
            self.r.same("sharp links from claims", S, sorted(map(tuple, r["sharp"])), r["id"])
            G = dict(A=edges, B=mini.anchor(edges, r["evidence"]), S=S)
            G.update({x + "2": mini.mirrored(T, e, i["forms"]) for x, e in G.items()})
            self.graph[r["id"]] = G
        if set(self.graph) != set(self.items):
            raise SystemExit("A reading is missing in " + self.f.name)

    def forecasts(self, e, ids, W, shipped):
        """Recomputed forecasts, compared with the locked ones. The recomputed ones are used from here on."""
        P = {}
        for u in ids:
            i = self.items[u]
            a, s = mini.forecast(self.T[e], self.graph[u]["B"], tuple(i["question"]), W)
            self.r.same("forecasts", [u, self.reg[u], a, s], shipped[u], u)
            P[u] = self.reg[u], a, s
        self.r.same("stories in a forecast desk", sorted(ids), sorted(shipped), e)
        return mini.Desk(W, P)

    def tables(self, e, W, domains):
        """Every target under every partial rule set and six readouts. {(rules, case): {readout: answer}}"""
        T, out = self.T[e], {}
        sets = [{j: v for j, v in enumerate(w) if v is not None} for w in product(*[(None, *d) for d in domains])]
        for u in self.targets[e]:
            q = tuple(self.items[u]["question"])
            for x, g in self.graph[u].items():
                base, _, asked = mini.close(T, g, q, T.partial, T.hidden)
                for s in sets:
                    out.setdefault((mini.key(s), u), {})[x] = base if not s or not asked else mini.solve(T, g, q, T.table(s))
        return out


def table_check(p, e, got, reader):
    have = 0
    for r in p.shipped[e]:
        p.r.same("answers of the tables", got.get((r["rules"], r["case"])), r["by"], (e, r["case"], r["rules"]))
        have += 1
    p.r.same("rows of the tables", have, len(got), e)


def shipped_tables(p, reader):
    p.shipped = defaultdict(list)
    for r in rows(p.f / f"tables-{reader}.jsonl", EP, p.T):
        p.shipped[r["episode"]].append(r)


# Seed -------------------------------------------------------------------------------
CHOSEN = ("split", "pair", "first", "informative", "hash_eligible")
ARMS = ("no_lesson", *CHOSEN, "forecast_only", "trace_shuffled", "adaptive2", "own_choice", "all24")


def seed(folder, route, k, n):
    import random
    reader = route[:5]
    p = Part(folder, reader, k, n)
    shipped_tables(p, reader)
    lock, out = load(p.f / f"locked-{route}.json"), {}
    asked, cand = defaultdict(list), {}
    for r in rows(p.f / f"receipts-{route}.jsonl", EP, p.T):
        asked[r["episode"], r["arm"]].append((r["step"], r["uid"], r["reply"]))
    for r in rows(p.f / f"candidates-{route}.jsonl", EP, p.T):
        cand[r["episode"], r["arm"]] = r
    for ep in p.eps:
        e, ids = ep["episode"], ep["order"]
        x, salt = lock[e], "p01/seed|" + e
        W = [list(w) for w in product(*ep["domains"])]
        p.r.same("worlds", W, x["worlds"], e)
        D = p.forecasts(e, ids, W, x["standard"])
        one, two = ids[::2], ids[1::2]
        got, M = D.choose(one, two, salt)
        full = [list(range(D.w.k))] * D.w.n
        moved = sorted(ids)
        random.Random(salt + "|traces").shuffle(moved)
        whose = dict(zip(sorted(ids), moved))
        for arm, trace in (("forecast_only", lambda u: full), ("trace_shuffled", lambda u: D.P[whose[u]][2])):
            got[arm] = mini.Desk(W, {u: (f, a, trace(u)) for u, (f, a, _) in D.P.items()}).choose(one, two, salt)[0]["pair"]
        for arm, (a, b, v) in got.items():
            frac = lambda z: [z.numerator, z.denominator]
            p.r.same("choices", dict(a=a, b=b, value=frac(v), split_a=mini.split(D.P[a][1]), true_value=frac(M[a, b])), x["plans"][arm], (e, arm))
        p.r.same("matrix of 144 pair values", mini.digest([[a, b, v.numerator, v.denominator] for (a, b), v in sorted(M.items())]), x["matrix_digest"], e)
        a, mate = got["split"][0], got["split"][1]
        p.r.same("choices", dict(first=a, second={t: D.second(a, t, two, salt) or mate for t in {t for t in D.P[a][1] if t}}, otherwise=mate), x["plans"]["adaptive2"], (e, "adaptive2"))
        p.r.same("choices", D.own_choice(ids), x["plans"]["own_choice"], (e, "own_choice"))
        T = p.tables(e, W, ep["domains"])
        table_check(p, e, T, reader)
        arms = {}
        for arm in ARMS:
            q = [(u, t) for _, u, t in sorted(asked[e, arm], key=lambda z: z[0])]
            plan = x["plans"].get(arm)
            if plan:
                want = [plan["a"], plan["b"]] if "a" in plan else [plan["first"], plan["second"].get(q[0][1]) or plan["otherwise"]]
                want = [u for u in want if u]
            else:
                want = [] if arm == "no_lesson" else ids
            p.r.same("asked questions are the locked ones", [u for u, _ in q] if arm != "all24" else sorted(u for u, _ in q), want if arm != "all24" else sorted(want), (e, arm))
            rules, roots, alive = D.gate(q)
            idx = D.w.bits(alive)
            c = cand[e, arm]
            p.r.same("rules of the gate", [mini.key(rules), {str(j): v for j, v in rules.items()}, idx, len(q), sum(t is None for _, t in q), not idx], [c["key"], c["candidate"], c["alive"], c["calls"], c["unknown"], c["conflict"]], (e, arm))
            p.r.same("supporting families", {str(j): v for j, v in roots.items()} if any(t for _, t in q) else {}, c["positive_roots"] if any(t for _, t in q) else {}, (e, arm))
            arms[arm] = dict(key=mini.key(rules), calls=len(q), unknown=sum(t is None for _, t in q), conflict=not idx, answers={u: T[mini.key(rules), u]["B"] for u in p.targets[e]})
        out[e] = dict(block=ep["twin"], arms=arms, base={u: T["", u]["B"] for u in p.targets[e]}, different=got["pair"][:2] != got["split"][:2], digest=mini.digest([[k_, u, v] for (k_, u), v in sorted(T.items())]))
    return dict(episodes=out, report=p.r.out())


# Brain 01.10 ---------------------------------------------------------------------------
POLICIES = ("U", "W", "R", "E+", "D", "W2", "HOLD")
METRICS = ("harm", "utility", "coverage", "wrong", "unsupported", "right")


def laws():
    """Probability of every pair of source worlds: both checkers have the same margins, rho is the share of a common source."""
    out = {}
    for p, r in list(product(("0", "0.05", "0.20"), ("0", "0.5", "1"))) + [("1", "1")]:
        P, R = Fraction(p), Fraction(r)
        m = [1 - P] + [P / 8] * 8
        out[p, r] = {(i, j): m[i] * ((R if i == j else 0) + (1 - R) * m[j]) for i in range(9) for j in range(9)}
        if sum(out[p, r].values()) != 1:
            raise SystemExit("A law does not sum to one")
    return out


def v110(folder, route, k, n, salt):
    p = Part(folder, route[:5], k, n)
    shipped_tables(p, route[:5])
    lock, picks, said, L, out = load(p.f / f"locked-{route}.json"), load(p.f / "picks.json"), defaultdict(dict), laws(), {}
    for r in rows(p.f / f"replies-{route}.jsonl", EP, p.T):
        said[r["episode"]][r["probe"]] = r
    cells, exp = defaultdict(dict), defaultdict(dict)
    for r in rows(p.f / f"cells-{route}.jsonl", EP, p.T):
        cells[r["episode"]][r["menu"], r["arm"], tuple(r["index"])] = r
    for r in rows(p.f / f"expected-{route}.jsonl", EP, p.T):
        exp[r["episode"]][r["menu"], r["arm"], r["policy"], r["p"], r["rho"]] = r["expected"]
    for ep in p.eps:
        e, ids = ep["episode"], ep["order"]
        x, W = lock[e], [list(w) for w in product(*ep["domains"])]
        D = p.forecasts(e, ids, W, x["seen"]["standard"])
        T = p.tables(e, W, ep["domains"])
        table_check(p, e, T, route[:5])
        for w in range(9):
            sets, looked = mini.lessons(D, w, ids, e, salt)
            have = [x["lessons"][i] for i in x["by_world"][str(w)]]
            p.r.same("lessons of every world", [sorted(s) for s in sets], [sorted(u for u, _ in z["receipts"]) for z in have], (e, w))
            p.r.same("receipt sets looked at", looked, x["sets_looked_at"][str(w)], (e, w))
            for z in have:
                rec = [(u, D.P[u][1][w]) for u, _ in z["receipts"]]
                rules, who, alive = D.gate(rec)
                les = mini.Lesson(D, rules, rec)
                bank = sorted(set(ids) - {u for u, _ in rec})
                law, pick = les.lawful(bank, les.spent), les.pair(bank, les.spent)
                four, gone = list(pick), les.spent | {D.P[u][0] for u in pick}
                while 2 <= len(four) < 4 and (u := les.first(bank, gone)):
                    four.append(u)
                    gone.add(D.P[u][0])
                bits = D.w.bits
                mine = dict(receipts=sorted(map(list, rec)), rules={str(j): v for j, v in rules.items()}, support={str(j): v for j, v in who.items()}, alive=bits(alive), bank=bank, four=four, probes=pick, lawful=len(law), expected=[law[u][0] for u in pick], rivals=[bits(law[u][1]) for u in pick], targets=[sorted(j for j, m in law[u][2].items() if m) for u in pick])
                s = z["checks"]["standard"]
                p.r.same("lesson, gate and locked checks", mine, dict({q: z[q] for q in ("rules", "support", "alive", "bank", "four")}, receipts=sorted(z["receipts"]), **{q: s[q] for q in ("probes", "lawful", "expected", "rivals", "targets")}), z["id"])
        pick = picks[e]
        if pick["kind"] != "clean" and pick["lesson"]:
            p.r.same("the picked lesson is the first locked one of its world", pick["lesson"][-2:], "-0", e)
        done = {}
        if pick["lesson"]:
            z = x["lessons"][pick["lesson"]]
            les, gold = mini.Lesson(D, z["rules"], z["receipts"]), {u: t["gold"] for u, t in p.targets[e].items()}
            lesson = mini.key(les.rules)
            before, counted = {u: grade(g, T[lesson, u]["B"]) for u, g in gold.items()}, {}
            def count(key):
                if key not in counted:
                    g = {u: grade(gold[u], T[key, u]["B"]) for u in gold}
                    c = Counter(g.values())
                    counted[key] = dict({q: c[q] for q in ("right", "wrong", "open", "unsupported", "quiet")}, harm=sum((before[u], g[u]) in HARM for u in g), utility=sum(VALUE[q] for q in g.values()), coverage=c["right"] + c["wrong"] + c["unsupported"])
                return counted[key]
            std = z["checks"]["standard"]["probes"]
            for menu, arm, who, uids in (("standard", "A+B", "AB", std), ("standard", "A+A2", ("A", "A2"), std), ("standard", "A, 2 calls", "A", std), ("four", "A, 4 probes", "A", z["four"])):
                uids, got = uids if len(uids) > 1 else [], {}
                for ij in product(range(9), repeat=len(who)):
                    raw = [[said[e][u][c][i] for c, i in zip(who, ij)] for u in uids]
                    agreed = [r[0] if len(set(r)) == 1 else None for r in raw]
                    clash = any(None not in r and len(set(r)) > 1 for r in raw)
                    rules, status = les.serve(list(zip(uids, agreed)))
                    rules["HOLD"] = {} if clash or status in ("DISPUTED", "CONFLICT") else les.rules
                    keys = {a: mini.key(v) for a, v in rules.items()}
                    row = got[ij] = dict(agreed=agreed, clash=clash, status=status, rules=keys, counts={a: count(v) for a, v in keys.items()})
                    p.r.same("cells: agreed replies, status, rules, counts", row, {q: cells[e][menu, arm, ij][q] for q in row}, (e, arm, ij))
                for (pp, rho), d in L.items():
                    if len(who) == 1:
                        if rho != "1":
                            continue
                        d = {(i,): v for (i, j), v in d.items() if i == j}
                    for a in POLICIES:
                        v = {m: sum(q * got[ij]["counts"][a][m] for ij, q in d.items() if q) for m in METRICS}
                        done[menu, arm, a, pp, rho] = v
                        p.r.same("expectations", {m: [Fraction(q).numerator, Fraction(q).denominator] for m, q in v.items()}, exp[e][menu, arm, a, pp, rho], (e, arm, a, pp, rho))
            p.r.same("cells of the episode", 81 + 81 + 9 + 9, len(cells[e]), e)
            good = [q for q in range(1, 9) if cells[e]["standard", "A+B", (q, q)]["rules"]["W"] != lesson and cells[e]["standard", "A+B", (q, 0)]["agreed"] != cells[e]["standard", "A+B", (q, q)]["agreed"]] if pick["kind"] == "clean" else []
            diag = [Fraction(cells[e]["standard", "A+B", (q, q)]["counts"]["W"]["harm"], len(gold)) for q in range(9)]
        out[e] = dict(block=ep["twin"], pair=ep["pair"], kind=pick["kind"], lesson=pick["lesson"], two=bool(pick["lesson"]) and len(x["lessons"][pick["lesson"]]["checks"]["standard"]["probes"]) == 2, targets=len(p.targets[e]), expected={"|".join(q): {m: [Fraction(c).numerator, Fraction(c).denominator] for m, c in v.items()} for q, v in done.items()},
                      informative=good if pick["lesson"] else None, diagonal=[[q.numerator, q.denominator] for q in diag] if pick["lesson"] else None, digest=mini.digest([[k_, u, v] for (k_, u), v in sorted(T.items())]), answers={r: {u: T[r, u]["B"] for u in p.targets[e]} for r in {q for q, _ in T}})
    return dict(episodes=out, report=p.r.out())


# Collective -----------------------------------------------------------------------------
PLAN = dict(shared_graph=("shared", "split"), shared_static=("shared", "first"), shared_pair=("shared", "pair"), plus4=("shared", "split"), exact_local=("shared", "split"), central=("shared", "split"), D_graph=("local", "split"), D_pair=("local", "pair"))


def coll(folder, k, n):
    p = Part(folder, "21101", k, n)
    shipped_tables(p, "21101")
    desk, out, said = load(p.f / "desk.json"), {}, defaultdict(list)
    lock = {r["episode"]: r for r in rows(p.f / "locked.jsonl")}
    E = {r["episode"]: r for r in rows(p.f / "episodes.jsonl")}
    for r in rows(p.f / "replies.jsonl"):
        said[r["episode"], r["arm"]].append((r["step"], r["uid"], r["reply"]))
    for ep in p.eps:
        e = ep["episode"]
        W = [list(w) for w in product(*ep["domains"])]
        D = p.forecasts(e, ep["order"], W, desk[e]["standard"])
        for pool in ("shared", "local"):
            got, _ = D.choose(ep[pool][::2], ep[pool][1::2], "p01/coll|" + e)
            for arm in ("split", "pair", "first"):
                a, b, v = got[arm]
                p.r.same("choices", dict(a=a, b=b, value=[v.numerator, v.denominator]), lock[e]["plans"][pool][arm], (e, pool, arm))
        T = p.tables(e, W, ep["domains"])
        table_check(p, e, T, "21101")
        A, arms = E[e]["arms"], {}
        base = {u: T["", u]["B"] for u in p.targets[e]}
        for arm, r in A.items():
            key = ""
            if arm in PLAN:
                pool, how = PLAN[arm]
                x = lock[e]["plans"][pool][how]
                q = [(u, t) for _, u, t in sorted(said[e, arm], key=lambda z: z[0])]
                p.r.same("asked questions are the locked ones", [u for u, _ in q], [x["a"], x["b"]], (e, arm))
                rules, _, alive = D.gate(q)
                key = mini.key(rules)
                p.r.same("rules of the gate", [key, sum(t is not None for _, t in q)], [r["key"], r["known"]], (e, arm))
                p.r.same("rules on disk", sorted(rules.values()), sorted(r["state"]["candidate"].values()), (e, arm))
                p.r.same("rules on disk stand on their two families", {f"slot-{ep['pair'][j]}": [sorted(p.reg[u] for u, _ in q)] for j in rules}, r["state"]["supports"], (e, arm))
                for w in (q for q in ("without_first", "without_second") if r[q]["sent"]):
                    p.r.same("after a withdrawal: no rule and the base answers", ["", base], [r[w]["key"], r[w]["answers"]], (e, arm, w))
            elif arm == "shared_flat":
                key = arms["shared_graph"]["key"] if "shared_graph" in arms else r["key"]
            answers = {u: T[key, u]["B"] for u in p.targets[e]}
            p.r.same("served answers", answers, r["answers"], (e, arm))
            arms[arm] = dict(key=key, calls=r["calls"], answers=answers)
        out[e] = dict(block=ep["twin"], arms=arms, base=base, firsts=[lock[e]["plans"]["shared"][q][s] for q in ("split", "first") for s in "ab"], digest=mini.digest([[k_, u, v] for (k_, u), v in sorted(T.items())]))
    return dict(episodes=out, report=p.r.out())


# Readings that carry no experiment of their own ---------------------------------------------
def prev(folder, k, n):
    """The unselected stream of Brain 01.10: forecasts, the learning questions, the locked checks."""
    p, out = Part(folder, "21101", k, n), {}
    learn, check = load(p.f / "locked-learning.json"), load(p.f / "locked-checks.json")
    for ep in p.eps:
        e, ids = ep["episode"], ep["order"]
        W = [list(w) for w in product(*ep["domains"])]
        P = {u: (p.reg[u], *mini.forecast(p.T[e], p.graph[u]["B"], tuple(p.items[u]["question"]), W)) for u in ids}
        D = mini.Desk(W, P)
        got = D.choose(ids[::2], ids[1::2], "p01/v110/prev")[0]["split"]
        p.r.same("learning questions", list(got[:2]), learn[e], e)
        x = check[e]
        if x["lesson"]:
            les = mini.Lesson(D, x["lesson"], [(u, None) for u in got[:2]])
            bank = [u for u in ids if u not in got[:2]]
            pick, law = les.pair(bank, les.spent), les.lawful(bank, les.spent)
            p.r.same("locked checks", [pick, [law[u][0] for u in pick]], [x["probes"], x["expected"]], e)
        out[e] = dict(digest=mini.digest(sorted([u, *v] for u, v in P.items())))
    return dict(episodes=out, report=p.r.out())
