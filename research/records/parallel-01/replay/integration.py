"""The integrated run: choice, gate, served answers, withdrawals, proofs and counts from the read links, the replies and the withdrawal order. Standard library only.
Not recomputed: site processes, guards, stores, Scale's own answers (only compared with the solver here), rivals beyond the least cost, times."""
import json
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import mini
from episodes import Report, load, rows
from study import VALUE, compare, grade
ARMS, VIEWS = ("pair", "split", "first"), ("candidate", "held", "refused")


def proof(T, x, rules):
    t = T.table(rules)
    ans, cost, _ = mini.close(T, x["edges"], x["question"], t)
    top = [w for (a, b, w), c in cost.items() if [a, b] == x["question"] and c == min(d for (i, j, _), d in cost.items() if [i, j] == x["question"])]
    keys, links = set(), set()
    for w in top:
        k, l = mini.used(T, cost, w, x["question"], t)
        keys |= k
        links |= l
    m = {tuple(e): v for e, v in zip(x["edges"], x["margins"])}
    return dict(answer=ans, cost=cost[(*x["question"], top[0])] if top else None, hidden_slots=sorted({T.hidden[k] for k in keys if k in T.hidden}), least_cost_labels=sorted(top), links=sorted(map(list, links)), weakest_margin=min((m[e] for e in links), default=None))


def one(root, r, name):
    made = []

    def q(what, a, b, where=""):
        made.append([what, a])
        r.same("integ: " + what, a, b, (name, where))
    ep = load(root / "episodes.json")
    T = mini.Tongue(root / "visible" / f"{ep[0]['twin']}.json")
    X = {x["id"]: dict(x, edges=[tuple(e) for e in x["edges"]]) for x in rows(root / "stories.jsonl")}
    B = {p.stem[2:]: load(p) for p in root.glob("[1-7]-*.json")}
    said, W = load(root / "replies.json"), [list(w) for w in product(*ep[0]["domains"])]
    v, y, c, d, z, risk, s = (B[k] for k in ("verify", "choose", "carry", "alone", "scale", "risk", "score"))
    for p in rows(root / "panel-21101.jsonl"):
        q("links from the scores of the reading", mini.anchor(sorted_by(T, p), p["evidence"]) if sorted(mini.by_scores(T, p)) == sorted(map(tuple, p["edges"])) else None, sorted(X[p["id"]]["edges"]), p["id"])
    P = {}
    for e in ep:
        for u in e["order"]:
            terms, traces = mini.forecast(T, X[u]["edges"], X[u]["question"], W)
            P[u] = X[u]["family"], terms, traces
            q("forecasts", [u, X[u]["family"], terms, traces], B["explain"]["desk"][e["episode"]]["standard"][u], u)
    D, order = mini.Desk(W, P), ep[0]["order"]
    q("donors with rival answers", sum(len(set(P[u][1]) - {None}) > 1 for u in order), B["explain"]["donors_with_rival_answers"])
    got, M = D.choose(order[::2], order[1::2], "p01/integ|" + ep[0]["episode"])
    q("choices", {k: dict(a=got[k][0], b=got[k][1], value=[got[k][2].numerator, got[k][2].denominator]) for k in ARMS}, y["plans"])
    q("value of every pair of questions", {f"{a}|{b}": [x.numerator, x.denominator] for (a, b), x in M.items()}, {f"{x['a']}|{x['b']}": x["value"] for x in y["candidates"]})
    q("whether it asks", any(M.values()), y["asks"])
    chain = got["pair"][:2] if y["asks"] else ()
    q("asked questions are the locked ones", [[u, said[u]] for u in chain], v["asked"])
    ids, kept = sorted(u for e in ep for u in e["targets"]), {}

    def answers(rules):
        k = mini.key(rules)
        if k not in kept:
            t = T.table(rules)
            kept[k] = {u: mini.solve(T, X[u]["edges"], X[u]["question"], t) for u in ids}
        return kept[k]
    text = lambda rules: {str(j): x for j, x in rules.items()}
    R = {}
    for arm in ARMS:
        asked = [(u, said[u]) for u in got[arm][:2]] if y["asks"] or arm != "pair" else []           # comparators ask also when the controller abstains
        rules, who, alive = D.gate(asked)
        R[arm] = rules
        q("gate of every arm", [text(rules), D.w.bits(alive), {str(j): f for j, f in who.items() if f}], [v["arms"][arm][k] for k in ("candidate", "alive", "positive_roots")], arm)
    want, base = R["pair"], answers({})
    q("answers of D", [text(want), base, answers(want)], [c["D"][k] for k in ("rules", "empty", "answers")])
    served = c["second_process"]["answers"]
    q("targets of the second process", sorted(ep[1]["targets"]), sorted(served))
    off = {u: dict(second_process=a, solver=answers(want)[u]) for u, a in sorted(served.items()) if a != answers(want)[u]}
    q("the second process agrees with the solver exactly where the run recorded it", not off, c["checks"]["second_process_equals_native"])
    if off:
        r.known[f"{name}: the second process answers differently from the solver"] = off
    changed = [u for u in ids if base[u] != answers(want)[u]]
    target = changed[0] if changed else None
    q("changed targets", [changed, target], [risk["changed"], d["target"]])
    i = v["injected"]
    if i["status"] == "run":
        arms, status = mini.Lesson(D, want, [(u, said[u]) for u in chain if said[u]]).serve([(i["probe"], P[i["probe"]][1][i["world"]])])
        q("injected conflict (an evaluator's plant)", dict({k: mini.key(x) for k, x in arms.items()}, status=status), dict({k: i["arms"][k] for k in arms}, status=i["view_status"]))
        q("answers under the injected conflict", [{u: answers(want)[u] for u in ep[1]["targets"]}, sum(a != i["answers"]["experimental"][u] for u, a in i["answers"]["protected"].items())], [i["answers"]["protected"], i["answers_that_differ_between_views"]])
    # Withdrawals: the state follows from the set of living events alone
    came = [u for u in chain if said[u] is not None]

    def state(live):
        rules, _, _ = D.gate([(u, said[u]) for u in live])
        supports = {}
        for j, x in rules.items():
            found = []
            for n in range(2, len(live) + 1):
                for k in combinations(sorted(live, key=lambda u: P[u][0]), n):
                    f = [P[u][0] for u in k]
                    if not any(set(g) <= set(f) for g in found) and D.gate([(u, said[u]) for u in k])[0].get(j) == x:
                        found.append(f)
            supports[str(j)] = sorted(found)
        return dict(rules=text(rules), supports=supports, live=sorted(P[u][0] for u in live), answers=answers(rules)), rules
    look = lambda x: {k: x[k] for k in ("rules", "supports", "live", "answers")}
    q("state after the cold restart", state(came)[0], look(d["start"]))
    after = {}
    other = d["alternative"].get("uid") if d["alternative"]["status"] == "run" else None
    for tag, br, extra in (("one support set", d["one_support_set"], []), ("alternative proof", d["alternative"] if other else None, [other])):
        if br:
            live, seq = came + extra, []
            after[tag, "before"] = state(live)
            seq.append(("before", after[tag, "before"][0]))
            for k, u in enumerate(came, 1):
                live = [w for w in live if w != u]
                for t in (f"support {k} withdrawn", f"late copies after withdrawal {k}"):
                    after[tag, t] = state(live)
                    seq.append((t, after[tag, t][0]))
            q("steps of the withdrawals", [t for t, _ in seq], [x["tag"] for x in br["steps"]], tag)
            for (t, a), b in zip(seq, br["steps"]):
                q("state after every delivery", a, look(b), (tag, t))
    # Scale: its shipped answers against this solver, and the two stores against each other
    fell = {}
    for rung, x in z["rungs"].items():
        ph = [("phases", "empty", base), ("phases", "candidate", answers(want))]
        ph = list(zip(x["phases"], [base, answers(want)])) + [(p, answers(after[tag, "before" if p["tag"] == "alternative arrives" else p["tag"]][1])) for tag, br in x["branches"].items() for p in br["phases"]]
        for p, native in ph:
            n = Counter()
            for u, a in p["answers"].items():
                n["same" if a["relation"] == native[u] else "scale_silent" if a["relation"] is None else "solver_silent" if native[u] is None else "other_answer"] += 1
            q("Scale's answers against this solver", {k: n[k] for k in ("same", "scale_silent", "solver_silent", "other_answer")}, p["against_the_native_solver"], (rung, p["tag"]))
            q("Scale's two stores have one state", 1, len({p["arms"]["B"]["digest"], p["arms"]["C"]["digest"], p["arms"]["C"]["native_digest_of_the_same_file"]}), (rung, p["tag"]))
        if target and "one support set" in x["branches"]:
            a, b, e = (p["answers"][target] for p in (*x["phases"][:2], x["branches"]["one support set"]["phases"][0]))
            fell[rung] = None if a == b else e == a
    # Risk, then the counts
    for x in risk["diagnosis"]:
        for side, rules in (("prior", {}), ("candidate", want)):
            a, b = proof(T, X[x["target"]], rules), x[side]
            q("proofs of the changed answers", a, dict({k: b[k] for k in a}, least_cost_labels=sorted(b["least_cost_labels"]), links=sorted(b["links"])), (x["target"], side))
    q("views", {u: dict(empty=base[u], candidate=answers(want)[u], held=None if u in changed else base[u], refused=base[u]) for u in ids}, risk["views"])
    q("answers of the comparators", {k: answers(R[k]) for k in ("split", "first")}, risk["comparators"])
    F = list(rows(root / "rows.jsonl"))
    q("scored rows", sorted([w, u, base[u], answers(want)[u] if w == "candidate" else base[u] if w == "refused" or u not in changed else None] for w in VIEWS for u in ids), sorted([x["view"], x["case"], x["control"], x["candidate"]] for x in F))
    gold = {x["case"]: x["gold"] for x in F}
    q("one reference per target", len(ids), len({(x["case"], x["gold"]) for x in F}))
    sets = {w: [x for x in F if x["view"] == w] for w in VIEWS}
    sets.update({f"comparator {k}": [dict(block="b", case=u, gold=gold[u], control=base[u], candidate=answers(R[k])[u]) for u in ids] for k in ("split", "first")})
    for w, t in sets.items():
        a = compare(t)
        q("counts of every view", dict(targets=a["targets"], prior=a["control"], view=a["candidate"], net=a["net"], moves={k: n for k, n in a["moves"].items() if len(set(k.split(" -> "))) == 2}, harms=len(a["harms"])), s["counts"][w], w)
    right = lambda u, a: gold[u] is not None and gold[u] == a
    q("changed targets by grade", [len(changed), sum(right(u, answers(want)[u]) for u in changed), sum(answers(want)[u] is not None and not right(u, answers(want)[u]) for u in changed)], [s["changed_targets"], s["changed_right"], s["changed_wrong"]])
    say, S = lambda x: "not tested" if x is None else "yes" if x else "no", s["milestone"]
    u = next((u for u in changed if u in ep[1]["targets"]), None)
    q("milestone: unseen answer after a cold restart", say(None if u is None else right(u, served[u]) and c["second_process"]["guard_ok"]), S["changed and correct unseen answer after a cold restart without a teacher"]["state"])
    one_ = ("one support set", "support 1 withdrawn")
    q("milestone: withdrawal", say(None if not target or one_ not in after else answers(after[one_][1])[target] == base[target] and False not in fell.values() and not z["problems"] and not d["problems"]), S["correct response to withdrawal"]["state"])
    alt = ("alternative proof", "before")
    formed = alt in after and target and any(len(x) > 1 for x in after[alt][0]["supports"].values())
    if formed:
        a, b, e = (answers(after["alternative proof", t][1])[target] if ("alternative proof", t) in after else None for t in ("before", "support 1 withdrawn", "support 2 withdrawn"))
        q("milestone: alternative proof", say(a == b and len(came) > 1 and e == base[target]), S["alternative proof survives the first withdrawal and falls after the second"]["state"])
    else:
        q("milestone: alternative proof", "not tested", S["alternative proof survives the first withdrawal and falls after the second"]["state"])
    k = sets["candidate"]
    grades = lambda side: dict(Counter(grade(x["gold"], x[side]) for x in k))
    return dict(digest=mini.digest(made), second_process_differs=off, targets=len(k), prior=grades("control"), candidate=grades("candidate"), split_asks_the_same_as_pair=got["split"][:2] == got["pair"][:2])


def sorted_by(T, p):
    return [tuple(e) for e in p["edges"]]


def run(root):
    r, done = Report(), {}
    for p in sorted(Path(root).iterdir()) if Path(root).exists() else ():
        if (p / "7-score.json").exists():
            done[p.name] = one(p, r, p.name)
    return dict(report=r.out(), note=dict(runs=done, kind="one block per run, simulated origins on one machine; `fixture` is invented links and never a result"))
