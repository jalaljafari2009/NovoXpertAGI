"""All numbers of the plan from the scored histories. Averages: history, then episode, then pair. python -B metrics19.py FOLDER SEALED [ROUTES]"""
from common19 import *
from collections import Counter, defaultdict
from math import ceil, floor

DRAWS, NEED, SIBLINGS = 10000, 8, 48
CONDITIONS = ("truthful", "independent", "two", "term", "shared", "one false world")
ARMS = ("N", "U", "V natural", "R natural", "E+ natural", "V", "R-matched", "E+-matched", "W", "W1", "W2", "G", "D", "F3", "F3 calm", "UNI", "uniform exact", "uniform by family", "any unused", "R-matched, old recovery", "W, old recovery", "F3, old recovery", "UNI, old recovery", "uniform exact, old recovery")
CONTRASTS = (("F3", "UNI"), ("F3", "uniform exact"), ("F3", "uniform by family"), ("F3", "any unused"), ("F3 calm", "F3"), ("F3", "R-matched"), ("F3", "W"), ("F3", "R natural"), ("F3", "U"), ("F3", "N"), ("W", "R-matched"), ("W", "R natural"), ("W1", "R-matched"), ("E+-matched", "R-matched"),
             ("R-matched", "R natural"), ("R-matched, old recovery", "R-matched"), ("F3, old recovery", "UNI, old recovery"), ("F3, old recovery", "uniform exact, old recovery"), ("F3, old recovery", "R-matched, old recovery"), ("F3, old recovery", "W, old recovery"), ("R-matched", "N"), ("R-matched", "U"), ("D", "U"), ("D", "N"), ("G", "U"))
GRADES = ("right", "wrong", "open", "accepted", "quiet")


def grade(gold, x):
    return ("quiet" if x is None else "accepted") if gold is None else "open" if x is None else "right" if x == gold else "wrong"


class Panel:
    def __init__(self, folder, sealed, route):
        self.folder, self.route = Path(folder), route
        reader, readout = route.split("-")
        g = load(Path(sealed) / "gold.json")
        self.gold, self.truth = {u: s["answer"] for u, s in g["stories"].items()}, g["truth"]
        self.table = defaultdict(dict)
        for p in sorted(self.folder.glob(f"tables-{reader}.*.jsonl")):
            for r in rows(p):
                self.table[r["episode"], r["rules"]][r["case"]] = r["by"]
        self.readout, self.kept = readout, {}
        self.histories = [r for p in sorted(self.folder.glob(f"histories-{route}.*.jsonl")) for r in rows(p)]

    def answers(self, episode, rules):
        t = self.table[episode.split("/")[0], rules]
        if len(t) != SIBLINGS:
            raise SystemExit(f"{len(t)} siblings for {episode} {rules}")
        return {u: by[self.readout] for u, by in t.items()}

    def count(self, episode, rules):
        k = episode.split("/")[0], rules
        if k not in self.kept:
            c = Counter(grade(self.gold[u], x) for u, x in self.answers(episode, rules).items())
            self.kept[k] = {g: c[g] for g in GRADES}
        return self.kept[k]

    def utility(self, episode, rules):
        c = self.count(episode, rules)
        return (c["right"] - c["wrong"] - c["accepted"]) / SIBLINGS

    def expect(self, h, arm, cond="truthful"):
        """Expected utility and counts of one arm in one history."""
        if not h["rules"]:
            return dict(self.count(h["episode"], ""), **{"utility": self.utility(h["episode"], ""), "wrong slots": 0, "right slots": 0})
        out, truth = Counter(), self.truth[h["episode"].split("/")[0]]
        for rules, p in h["conditions"][cond][arm].items():
            for g, n in self.count(h["episode"], rules).items():
                out[g] += p * n
            out["utility"] += p * self.utility(h["episode"], rules)
            for x in filter(None, rules.split(",")):
                j, v = x.split("=")
                out["right slots" if truth[int(j)] == v else "wrong slots"] += p
        return {g: out[g] for g in (*GRADES, "utility", "wrong slots", "right slots")}


def first_per_stratum(histories):
    """One history per episode and stratum: the first in the prehashed order that meets the entry condition (two wrong slots: lowest tier first)."""
    out = {}
    for h in histories:
        if h["panel"] == "challenge" and h.get("stratum"):
            k, r = (h["episode"], h["stratum"]), (min(h["tiers"]) if h["stratum"] == "two wrong" else 0, h["order"])
            if k not in out or r < out[k][0]:
                out[k] = r, h
    return {k: h for k, (_, h) in out.items()}


mean = lambda x: sum(x) / len(x) if x else None


def nest(items, value):
    """{pair: value} from histories: mean inside the episode, then inside the pair."""
    by = defaultdict(lambda: defaultdict(list))
    for h in items:
        by[h["twin"]][h["episode"]].append(value(h))
    return {t: mean([mean(v) for v in e.values()]) for t, e in sorted(by.items())}


def interval(values):
    s = sorted(values)
    return [s[floor(.025 * len(s))], s[ceil(.975 * len(s)) - 1]]


KEPT = {}


def draws(n):
    """The same frozen draws of n pairs for every contrast."""
    if n not in KEPT:
        rng = random.Random(f"{SEED}/bootstrap/{n}")
        KEPT[n] = [rng.choices(range(n), k=n) for _ in range(DRAWS)]
    return KEPT[n]


def slot_weights(pairs):
    """Draws of slots; a pair counts as often as the product of its two slots was drawn. A draw that leaves no pair is drawn again."""
    if pairs not in KEPT:
        rng, all_, out = random.Random(f"{SEED}/bootstrap/slots"), sorted({s for p in pairs for s in p}), []
        while len(out) < DRAWS:
            m = Counter(rng.choices(all_, k=len(all_)))
            w = [m[a] * m[b] for a, b in pairs]
            if sum(w):
                out.append((w, sum(w)))
        KEPT[pairs] = out
    return KEPT[pairs]


def study(deltas, slots, label=None):
    """Mean over pairs with a paired bootstrap, a bootstrap over slots, and what single pairs or slots carry."""
    names = sorted(deltas)
    x = [round(deltas[t], 12) for t in names]
    if not x:
        return dict(pairs=0)
    n = len(x)
    boot = lambda v: interval([sum(v[i] for i in d) / len(v) for d in draws(len(v))]) if any(v) else [0.0, 0.0]
    pairs = tuple(slots[t] for t in names)
    top = max(x)
    left = [mean(x[:i] + x[i + 1:]) for i in range(n) if x[i] == top] if n > 1 else []
    i = x.index(top)
    rest = x[:i] + x[i + 1:]
    return dict(mean=mean(x), interval=boot(x), pairs=n, up=sum(v > 0 for v in x), down=sum(v < 0 for v in x), zero=sum(v == 0 for v in x), by_pair={t: v for t, v in zip(names, x)}, without_best_pair=min(left) if left else None,
                interval_without_best_pair=boot(rest) if rest else None, interval_over_slots=interval([sum(a * b for a, b in zip(w, x) if a) / t for w, t in slot_weights(pairs)]) if any(x) else [0.0, 0.0],
                without_one_slot={s: mean([v for t, v in zip(names, x) if s not in slots[t]]) for s in sorted({s for p in pairs for s in p})})


def moves(P, items, a, b):
    """Every changed grade from arm b to arm a on the truthful transcript: records and distinct stories. Only arms that serve one rule set."""
    rec, sto = Counter(), defaultdict(set)
    for h in items:
        if not h["rules"]:
            continue
        x, y = (next(iter(h["conditions"]["truthful"][k])) for k in (b, a))
        if x != y:
            old_, new = P.answers(h["episode"], x), P.answers(h["episode"], y)
            for u in old_:
                k = grade(P.gold[u], old_[u]), grade(P.gold[u], new[u])
                if k[0] != k[1]:
                    rec[" to ".join(k)] += 1
                    sto[" to ".join(k)].add(u)
    return {k: dict(records=n, stories=len(sto[k])) for k, n in sorted(rec.items())}


def block(P, items, slots, label, conditions=CONDITIONS, detail=True):
    """One set of histories: arm levels, contrasts, costs."""
    out = dict(histories=len(items), episodes=len({h["episode"] for h in items}), pairs=len({h["twin"] for h in items}))
    out["arms"] = {c: {a: dict({g: round(sum(P.expect(h, a, c)[g] for h in items), 6) for g in (*GRADES, "wrong slots", "right slots")}, utility=mean(list(nest(items, lambda h: P.expect(h, a, c)["utility"]).values()))) for a in ARMS if a != "any unused" or c == "truthful"} for c in conditions}
    out["contrasts"] = {c: {f"{a} - {b}": study(nest(items, lambda h: P.expect(h, a, c)["utility"] - P.expect(h, b, c)["utility"]), slots, f"{label}/{c}/{a}/{b}") for a, b in CONTRASTS if "any unused" not in (a, b) or c == "truthful"} for c in conditions}
    withs = [h for h in items if h["rules"]]
    out["counts"] = {c: {k: round(sum(h["counts"][c].get(k, 0) for h in withs), 6) for k in ("cover calls", "natural calls", "third", "third, old recovery", "disputed", "replies", "wrong", "unknown")} for c in conditions}
    if detail:
        out["moves"] = {f"{a} from {b}": moves(P, items, a, b) for a, b in (("F3", "UNI"), ("F3", "R-matched"), ("F3", "W"), ("W", "R-matched"), ("F3", "U"), ("R natural", "U"), ("R-matched", "U"), ("W", "U"), ("D", "U"), ("F3 calm", "F3"))}
        th = [h["transcript"].get("third") for h in withs]
        asked = [(h, t) for h, t in zip(withs, th) if t and "eligible" in t]
        look = lambda t, u: next(e for e in t["eligible"] if e["question"] == u)
        head = []
        for h, t in asked:
            v = [P.utility(h["episode"], e["serve"]) for e in t["eligible"]]
            f = P.utility(h["episode"], look(t, t["target"])["serve"])
            head.append(dict(episode=h["episode"], snapshot=h["snapshot"], eligible=len(v), families=len({e["family"] for e in t["eligible"]}), best=max(v), worst=min(v), mean=mean(v), target=f, uniform=P.utility(h["episode"], look(t, t["uniform"])["serve"]), share_below=sum(x < f for x in v) / len(v), share_equal=sum(x == f for x in v) / len(v)))
        out["third"] = dict(asked=len(asked), not_asked=dict(Counter(t["why"] if t else "no second step" for t in th if not t or "eligible" not in t)), more_than_one_eligible=sum(x["eligible"] > 1 for x in head), another_question=sum(t["target"] != t["uniform"] for _, t in asked), another_result=sum(look(t, t["target"])["serve"] != look(t, t["uniform"])["serve"] for _, t in asked),
                            distinct_questions=len({t["target"] for _, t in asked}), distinct_families=len({look(t, t["target"])["family"] for _, t in asked}), headroom=head)
        seen = {(h["episode"], q["question"]): q["family"] for h in withs for q in h["transcript"]["asked"]}
        out["cover questions"] = dict(charges=sum(len(h["transcript"]["asked"]) for h in withs), distinct=len(seen), families=len(set(seen.values())), kinds=dict(Counter(q["kind"] for h in withs for q in h["transcript"]["asked"])))
        out["first question"] = {k: dict(results=dict(Counter(h["transcript"]["first"][k]["result"] for h in withs)), why=dict(Counter(h["transcript"]["first"][k].get("why", "-") for h in withs)), tied=sum(h["transcript"]["first"][k].get("tied", False) for h in withs), misread=sum(h["transcript"]["first"][k].get("read_right") is False for h in withs)) for k in ("standard, count", "standard, slots", "expanded, count", "expanded, slots")}
        kept = Counter()
        for h in withs:
            n = h["transcript"]["note"]
            if n["status"] == "DISPUTED":
                for j in n["forced"]:
                    kept[f"{min(n['fresh_families'][str(j)] if str(j) in n['fresh_families'] else n['fresh_families'][j], 2)} fresh families, {'wrong' if int(j) in h['wrong'] else 'right'}"] += 1
        out["values W keeps"] = dict(kept)
    return out


def main(folder, sealed, routes=",".join(ROUTES)):
    folder, out = Path(folder), {}
    eps = load(folder / "episodes.json")
    slots = {e["twin"]: tuple(e["pair"]) for e in eps}
    chosen = None
    for route in routes.split(","):
        P = Panel(folder, sealed, route)
        H, pick = P.histories, first_per_stratum(P.histories)
        if route == MAIN:
            chosen = {k: h["snapshot"] for k, h in pick.items()}
            save(folder / "strata.json", [dict(episode=e, stratum=s, snapshot=h["snapshot"], tiers=h["tiers"], cause=h.get("cause"), kinds=h["kinds"]) for (e, s), h in sorted(pick.items())])
        r = dict(challenge={}, stream={})
        C = [h for h in H if h["panel"] == "challenge"]
        for s in ("clean", "mixed", "two wrong"):
            r["challenge"][s] = block(P, [h for (_, k), h in sorted(pick.items()) if k == s], slots, f"{route}/{s}")
            r["challenge"][s + ", every history"] = block(P, [h for h in C if h.get("stratum") == s], slots, f"{route}/{s}/all", ("truthful",), False)
            if route != MAIN and chosen:
                same = [h for h in C if chosen.get((h["episode"], s)) == h["snapshot"] and h["rules"]]
                r["challenge"][s + ", receipts of the primary route"] = dict(block(P, same, slots, f"{route}/{s}/matched", ("truthful",), False), still_the_same_grade=sum(h.get("stratum") == s for h in same))
        r["challenge"]["census"] = dict(episodes=len({h["episode"] for h in C}), histories=len(C), grades=dict(Counter(h["grade"] for h in C)), strata={s: sorted(e for e, k in pick if k == s) for s in ("clean", "mixed", "two wrong")}, cause_of_mixed=dict(Counter(h["cause"] for (_, k), h in pick.items() if k == "mixed")),
                                        truthful_but_not_right=sum(h["truthful"] and bool(h["wrong"]) for h in C), tiers_of_two_wrong=dict(Counter(min(h["tiers"]) for (_, k), h in pick.items() if k == "two wrong")))
        for tag in ("", "/12", "/48", "/own", "/own12", "/own48") if route == MAIN else ("", "/own"):
            S = [h for h in H if h["panel"] == "stream" and h["episode"][len(h["episode"].split("/")[0]):] == tag]
            names = [e["episode"] + tag for e in eps if e["panel"] == "stream"]
            twin = {e["episode"] + tag: e["twin"] for e in eps}
            truthful = {h["episode"]: h for h in S if h["truthful"]}
            empty = lambda n: dict(episode=n, twin=twin[n], rules="", grade="no lesson")
            row = [truthful.get(n) or empty(n) for n in names]
            q = r["stream"]["truthful receipts" + tag] = block(P, row, slots, f"{route}/stream{tag}", CONDITIONS if tag in ("", "/own") else ("truthful",))
            q["lessons"] = dict(Counter(h["grade"] + (f", {h['slots']} slots" if h["rules"] else "") for h in row))
            q["no question at all"] = sum(bool(h["rules"]) and not h["transcript"]["asked"] for h in row)
            # Receipts wrong with 5 % each: the exact expectation over all histories, the rest of the weight has no lesson.
            by = defaultdict(list)
            for h in S:
                if h["rules"]:
                    by[h["episode"]].append(h)
            def expected(n, a, c="truthful"):
                none, w = P.expect(empty(n), "N"), 1 - sum(h["weight"] for h in by[n])
                got = {g: w * v for g, v in none.items()}
                for h in by[n]:
                    for g, v in P.expect(h, a, c).items():
                        got[g] += h["weight"] * v
                return got
            value = {a: {n: expected(n, a) for n in names} for a in ARMS}
            r["stream"]["receipts wrong with 5 %" + tag] = dict(lesson_weight=sum(h["weight"] for n in names for h in by[n]) / len(names), wrong_lesson_weight=sum(h["weight"] * bool(h["wrong"]) for n in names for h in by[n]) / len(names),
                arms={a: {g: round(sum(v[g] for v in value[a].values()) / (len(names) if g == "utility" else 1), 9) for g in (*GRADES, "utility", "wrong slots", "right slots")} for a in ARMS},
                contrasts={f"{a} - {b}": study(nest([empty(n) for n in names], lambda h: value[a][h["episode"]]["utility"] - value[b][h["episode"]]["utility"]), slots, f"{route}/stream{tag}/weighted/{a}/{b}") for a, b in CONTRASTS})
        out[route] = r
        print(route, "histories", len(H), "strata", {s: len(v) for s, v in r["challenge"]["census"]["strata"].items()}, flush=True)
    save(folder / "metrics.json", out)
    if MAIN in out:
        m = out[MAIN]["challenge"]["mixed"]
        d = m["contrasts"]["truthful"]["F3 - UNI"]
        enough = d["pairs"] >= NEED
        good = enough and d["mean"] > 0 and d["interval"][0] > 0 and d["without_best_pair"] > 0
        save(folder / "decision.json", dict(primary="F3 - UNI, challenge, first mixed history per episode, truthful replies, B on donors and siblings", **{k: d.get(k) for k in ("mean", "interval", "pairs", "up", "down", "zero", "without_best_pair", "interval_without_best_pair", "interval_over_slots", "by_pair")}, pairs_needed=NEED,
             reading="inconclusive: too few pairs with a mixed history" if not enough else "provisional gain" if good else "no gain shown", fragile=bool(good and d["interval_without_best_pair"][0] <= 0), third_questions=m["third"]["asked"], silent_policy_note="A policy that serves nothing gets no credit: see N."))
        print(json.dumps(load(folder / "decision.json")))


if __name__ == "__main__":
    main(*sys.argv[1:])
