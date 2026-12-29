"""Evaluator: opens the sealed references after the lock and walks the locked trees. It chooses no question.
python -B score19.py tables FOLDER READER K N          every target under every rule set its episode can serve
python -B score19.py score FOLDER SEALED ROUTE K N     every history under every reply condition"""
from common19 import *
from tree19 import *
from collections import Counter, defaultdict

RATE = 1 / 20
STRATA = ("clean", "mixed", "two wrong")


def raw(x):
    """Receipts keep the meaning of 01.7: the family tree for people of the chain, the table on true links for the others."""
    return x["tree"] if x["in_tree"] else x["composition"]


def strict(x):
    """A challenge is answered only where full composition on true links is definite and the family tree, where it covers both people, says the same."""
    return None if x["composition"] is None or x["in_tree"] and x["tree"] != x["composition"] else x["composition"]


def kind(x):
    if x["composition"] is None:
        return "tree only" if x["tree"] is not None else "no answer"
    return "composition only" if not x["in_tree"] else "tree says no relation" if x["tree"] is None else "agree" if x["tree"] == x["composition"] else "different definite answers"


def wrong_term(uid, true):
    """The prelocked false term of one question inside the legal alphabet."""
    i, n = L.order.index(true), len(L.order)
    return L.order[(i + 1 + int(tie("false term", uid), 16) % (n - 1)) % n]


def sets_of(domains):
    return [{j: v for j, v in enumerate(w) if v is not None} for w in product(*[(None, *d) for d in domains])]


def tables(folder, reader, k, n):
    folder, began, sib = Path(folder), time.time(), defaultdict(list)
    for s in load(folder / "siblings.json"):
        sib[s["episode"]].append(s["id"])
    g, items, out = graphs(folder, reader), {i["id"]: i for i in load(folder / "items.json")}, []
    for ep in load(folder / "episodes.json")[int(k)::int(n)]:
        rest, pair = L.partial(ep["pair"]), tuple(ep["pair"])
        for u in sorted(sib[ep["episode"]]):
            i = items[u]
            q, sex = tuple(i["people"].index(x) for x in i["question"]), [i["genders"][x] for x in i["people"]]
            f = Solver(L, Story(None, None, q, sex, None, None, None), pair, rest)
            G_ = {r: frozenset(e) for r, e in g[u].items()}
            G_.update({r + "2": frozenset(reciprocal(e, sex)) for r, e in g[u].items()})
            for t in sets_of(ep["domains"]):
                out.append(dict(episode=ep["episode"], case=u, rules=key(t), by={r: f(e, t)["answer"] for r, e in G_.items()}))
    write_rows(folder / f"tables-{reader}.{k}.jsonl", out)
    print("tables", reader, k, len(out), round(time.time() - began, 1), "s", flush=True)


def case_of(name, row, s):
    D, bank = row["seen"], s["bank"]
    std = [D["standard"][u] for u in bank]
    return make_case(name.split("/")[0], s["id"], D["worlds"], s["rules"], [(D["standard"][u], a) for u, a in s["receipts"]], std, std + [p for u, p in sorted(D["other"].items()) if D["where"][u][0] in bank], D["doubt"])


class Walk:
    """One history: its locked trees under a reply rule. A reply rule gives [(term, probability)] for one question; the replies of one path are drawn independently."""

    def __init__(self, case, s):
        self.case, self.s, self.index = case, s, {p[0]: p for p in case.expanded}
        self.served, self.followed = {}, {}

    def arms(self, asked):
        k = tuple((p[0], t) for p, t in asked)
        if k not in self.served:
            self.served[k] = serve(self.case, asked)
        return self.served[k]

    def after(self, asked):
        k = tuple((p[0], t) for p, t in asked)
        if k not in self.followed:
            self.followed[k] = follow(self.case, asked)
        return self.followed[k]

    def leaves(self, tree, reply):
        """(probability, [(probe, term)], the third-question record) of every path of a two-question tree."""
        if tree is None:
            yield 1.0, [], None
            return
        p = self.index[tree["ask"]]
        for t, a in reply(p[0]):
            step = tree["next"][branch(p, t)]
            if step["ask"] is None:
                yield a, [(p, t)], step.get("third")
                continue
            q = self.index[step["ask"]]
            for x, b in reply(q[0]):
                yield a * b, [(p, t), (q, x)], step["next"].get(branch(q, x))

    def run(self, reply, truth, wide=True):
        """{arm: {rules: probability}} and expected counts. truth(uid) is only used to count wrong replies."""
        out, n = defaultdict(lambda: defaultdict(float)), Counter()
        for a, asked, more in self.leaves(self.s["cover"], reply):
            got, note = self.arms(asked)
            for arm in ("N", "U", "V", "R", "E+", "W", "W1", "W2", "G", "D"):
                out[{"R": "R-matched", "E+": "E+-matched"}.get(arm, arm)][got[arm]] += a
            n["cover calls"] += a * len(asked)
            n["disputed"] += a * (note["status"] in ("DISPUTED", "CONFLICT"))
            for p, t in asked:
                n["replies"] += a
                n["unknown"] += a * (t is None)
                n["wrong"] += a * (t is not None and t != truth(p[0]))
            if not more or not more["target"]:
                for arm in ("F3", "UNI", "F3 calm", "uniform exact", "uniform by family", "any unused"):
                    out[arm][got["R"]] += a
                continue
            n["third"] += a
            def ask(arm, u, share):
                for t, b in reply(u):
                    out[arm][self.after(asked + [(self.index[u], t)])] += a * b * share
                    if arm == "F3":
                        n["replies"] += a * b
                        n["unknown"] += a * b * (t is None)
                        n["wrong"] += a * b * (t is not None and t != truth(u))
            ask("F3", more["target"], 1); ask("UNI", more["uniform"], 1); ask("F3 calm", more["calm"], 1)
            E = more["eligible"]
            fam = Counter(self.index[u][1] for u in E)
            for u in E:
                ask("uniform exact", u, 1 / len(E))
                ask("uniform by family", u, 1 / len(fam) / fam[self.index[u][1]])
            for u in more["unused"] if wide else ():
                ask("any unused", u, 1 / len(more["unused"]))
        for a, asked, more in self.leaves(self.s["cover_old"], reply):
            stay = self.arms(asked)[0]
            out["R-matched, old recovery"][stay["R"]] += a
            out["W, old recovery"][stay["W"]] += a
            E = more["eligible"] if more and more["target"] else []
            n["third, old recovery"] += a * bool(E)
            for arm, us in (("F3", [more["target"]] if E else []), ("UNI", [more["uniform"]] if E else []), ("uniform exact", E)):
                for u in us:
                    for t, b in reply(u):
                        out[arm + ", old recovery"][self.after(asked + [(self.index[u], t)])] += a * b / len(us)
                if not us:
                    out[arm + ", old recovery"][stay["R"]] += a
        for a, asked, _ in self.leaves(self.s["historical"], reply):
            got, _ = self.arms(asked)
            out["R natural"][got["R"]] += a
            out["E+ natural"][got["E+"]] += a
            out["V natural"][got["V"]] += a
            n["natural calls"] += a * len(asked)
        return {a: {k: round(p, 12) for k, p in sorted(d.items())} for a, d in out.items()}, {k: round(v, 12) for k, v in n.items()}


def score(folder, sealed, route, k, n):
    folder, sealed, began = Path(folder), Path(sealed), time.time()
    locked = load(folder / f"locked-{route}.json")
    if digest(locked["episodes"]) != locked["digest"]:
        raise SystemExit("The lock changed")
    answers, gold = load(sealed / "answers.json"), load(sealed / "gold.json")
    stories, out = view_of(folder, route), []
    for name in sorted(locked["episodes"])[int(k)::int(n)]:
        row = locked["episodes"][name]
        ep, D = name.split("/")[0], row["seen"]
        truth, W, S = gold["truth"][ep], [tuple(w) for w in D["worlds"]], {**D["standard"], **D["other"]}
        true = W.index(tuple(truth))
        false = [i for i in range(len(W)) if i != true]
        place = lambda u: D["where"].get(u) or [u, *stories(u)[1]]
        def entry(u):
            d, a, b = place(u)
            return answers[d][f"{a},{b}"]
        good = lambda u: strict(entry(u))
        def spread(pairs):
            d = defaultdict(float)
            for t, p in pairs:
                d[t] += p
            return sorted(d.items(), key=lambda x: (x[0] is None, x[0]))
        say = {u: raw(entry(u)) for u in D["standard"]}                                        # receipts of a truthful teacher
        rules = dict(truthful=lambda u: [(good(u), 1.0)], independent=lambda u: spread([(good(u), 1 - RATE)] + [(S[u][2][i], RATE / len(false)) for i in false]),
                     # Simulated: two checkers answer the same question, each wrong on its own with 5 %; a reply counts only when both say the same.
                     two=lambda u: (lambda d: spread([(t if t == x else None, p * q) for t, p in d for x, q in d]))(spread([(good(u), 1 - RATE)] + [(S[u][2][i], RATE / len(false)) for i in false])),
                     term=lambda u: [(good(u), 1.0)] if good(u) is None else [(good(u), 1 - RATE), (wrong_term(u, good(u)), RATE)])
        world = {i: (lambda u, i=i: [(S[u][2][i], 1.0)]) for i in false}
        # The label of every history. Weights: how often a truthful teacher, and one with 5 % wrong receipts, would have led here.
        labels = defaultdict(lambda: dict(kinds=set(), weight=0.0, tiers=[]))
        P, truthful_id = S[row["prior"]][2], None
        for f in row["flow"]:
            if not f["second"]:
                continue
            Q = S[f["second"]][2]
            pa = (1 - RATE) * (f["first"] == say[row["prior"]]) + RATE / len(false) * sum(P[i] == f["first"] for i in false)
            for b, sid in f["snapshots"].items():
                x = labels[sid]
                right = f["first"] == say[row["prior"]], b == say[f["second"]]
                x["kinds"].add("clean" if all(right) else "prior false" if right[1] else "menu story false" if right[0] else "two false terms")
                if not all(right) and any(P[i] == f["first"] and Q[i] == b for i in false):
                    x["kinds"].add("both from one false world")
                x["weight"] += pa * ((1 - RATE) * right[1] + RATE / len(false) * sum(Q[i] == b for i in false))
                if all(right):
                    truthful_id = sid
        for c in row.get("coherent", ()):
            if all(a != b for a, b in zip(W[c["world"]], truth)):
                labels[c["snapshot"]]["tiers"].append(c["tier"])
        for sid, s in sorted(row["snapshots"].items()):
            if sid not in labels:
                continue                                                                          # a coherent pair of a world that is not wrong in both slots
            x = labels[sid]
            wrong = [int(j) for j, v in s["rules"].items() if truth[int(j)] != v]
            grade = "no lesson" if not s["rules"] else "right" if not wrong else "all wrong" if len(wrong) == len(s["rules"]) else "mixed"
            registered = bool(x["kinds"] - {"two false terms"})
            base = dict(route=route, panel=row["panel"], episode=name, twin=row["twin"], pair=row["pair"], snapshot=sid, kinds=sorted(x["kinds"]), registered=registered, tiers=sorted(x["tiers"]), weight=round(x["weight"], 12), truthful=sid == truthful_id, slots=len(s["rules"]), wrong=wrong, grade=grade, rules=key(s["rules"]))
            if len(s["rules"]) == 2:
                base["stratum"] = "two wrong" if len(wrong) == 2 and x["tiers"] else "mixed" if len(wrong) == 1 and registered else "clean" if not wrong and "clean" in x["kinds"] else None
                base["order"] = tie("stratum", ep, base["stratum"], sid)
                if wrong:
                    base["cause"] = "reader" if x["kinds"] == {"clean"} else "false receipt"
            if not s["rules"]:
                out.append(base)
                continue
            case = case_of(name, row, s)
            w = Walk(case, s)
            cond, stats = {}, {}
            for c, reply in rules.items():
                cond[c], stats[c] = w.run(reply, good, c == "truthful")
            each = {i: w.run(r, good, False) for i, r in world.items()}
            def mix(parts):
                a, m = defaultdict(lambda: defaultdict(float)), Counter()
                for p, (x_, y) in parts:
                    for arm, d in x_.items():
                        for q, v in d.items():
                            a[arm][q] += p * v
                    for q, v in y.items():
                        m[q] += p * v
                return {arm: {q: round(v, 12) for q, v in sorted(d.items())} for arm, d in a.items()}, {q: round(v, 12) for q, v in m.items()}
            cond["one false world"], stats["one false world"] = mix([(1 / len(false), each[i]) for i in false])
            plain = {a: d for a, d in cond["truthful"].items() if a != "any unused"}
            cond["shared"], stats["shared"] = mix([(1 - RATE, (plain, stats["truthful"]))] + [(RATE / len(false), each[i]) for i in false])
            # The truthful transcript in full, and what every question of the 2 by 2 would have met.
            _, asked, more = next(w.leaves(s["cover"], rules["truthful"]))
            got, note = w.arms(asked)
            t = dict(asked=[dict(question=p[0], family=p[1], reply=z, kind=kind(entry(p[0]))) for p, z in asked], note=note, serve=got)
            _, asked_n, _ = next(w.leaves(s["historical"], rules["truthful"]))
            t["natural"] = [dict(question=p[0], family=p[1], reply=z) for p, z in asked_n]
            if more:
                t["third"] = {q: more.get(q) for q in ("target", "uniform", "calm", "why") if more.get(q) is not None}
                if more["target"]:
                    t["third"].update(eligible=[dict(question=u, family=w.index[u][1], reply=good(u), serve=w.after(asked + [(w.index[u], good(u))])) for u in more["eligible"]], unused=len(more["unused"]))
            firsts_ = {}
            lesson = {int(j): v for j, v in s["rules"].items()}
            for menu, m in s["first"].items():
                opts = {o["uid"]: o for o in m["options"]}
                for how in ("count", "slots"):
                    u = m[how]
                    if u is None:
                        firsts_[f"{menu}, {how}"] = dict(question=None, result="no question")
                        continue
                    o, z = opts[u], good(u)
                    d, a, b = place(u)
                    r = dict(question=u, result="unknown" if z is None else "agrees" if z == o["expected"] else "contradicts", exposes=o["exposes"], separates=o["separates"], tied=sum((x_["separates"] == o["separates"]) and (how == "count" or len(x_["exposes"]) == len(o["exposes"])) for x_ in m["options"]) > 1)
                    on_true = L.solve([tuple(e) for e in gold["stories"][d]["edges"]], (a, b), L.table(tuple(row["pair"]), lesson, RULES))["answer"]
                    r["read_right"] = on_true == o["expected"]
                    if grade == "mixed" and len(lesson) == 2:
                        bad = wrong[0]
                        rank = (lambda x_: (-x_["separates"],)) if how == "count" else (lambda x_: (-len(x_["exposes"]), -x_["separates"]))
                        can = [x_ for x_ in m["options"] if bad in x_["exposes"]]
                        r["why"] = ("found" if r["read_right"] else "found through a misreading") if r["result"] == "contradicts" else \
                            ("unknown reference" if z is None else "wrong reading" if not r["read_right"] else "uninformative confirmation") if bad in o["exposes"] else \
                            "no option" if not can else "tie at the top" if min(map(rank, can)) == rank(o) else "lower rank"
                    firsts_[f"{menu}, {how}"] = r
            t["first"] = firsts_
            out.append(dict(base, conditions=cond, counts=stats, transcript=t))
        print(name, len(out), round(time.time() - began, 1), "s", flush=True)
    write_rows(folder / f"histories-{route}.{k}.jsonl", out)


if __name__ == "__main__":
    dict(tables=tables, score=score)[sys.argv[1]](*sys.argv[2:])
