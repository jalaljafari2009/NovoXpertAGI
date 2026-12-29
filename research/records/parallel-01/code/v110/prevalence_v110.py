"""Unselected stream, no injection: how often does a truthful two-probe check contradict a lesson learned by the `split` rule, or say nothing? python -B prevalence_v110.py
Order in one run: lock the two learning questions, open their replies, lock the two probes of the lesson, open their replies. Digest of each lock is written before the next sealed read."""
from lane110 import *
import forecasts, heavy, policy, tree_b
from coupling import agree
from lock_v110 import probe
from pair19 import choose_pair, probes_for
from score19 import raw
from tree19 import make_case, serve


def main():
    s = begin("prev")
    folder, sealed = s["folder"], s["sealed"]
    stories, reg, P, one = view_of(folder, ROUTE), load(folder / "registry.json"), {}, {}
    with heavy.slot("v110: prevalence"):
        for ep in load(folder / "episodes.json"):
            D = forecasts.desk(ep, stories, reg, ep["order"])
            W, Q = tuple(map(tuple, D["worlds"])), {u: forecasts.to_policy(p) for u, p in D["standard"].items()}
            a, b, v = policy.choose(W, [Q[u] for u in ep["order"][::2]], [Q[u] for u in ep["order"][1::2]], "split", s["salt"])
            P[ep["episode"]] = ep, D, W, Q
            one[ep["episode"]] = [a.uid, b.uid]
    seal(folder / "locked-learning.json", one)
    answers, events, gold = load(sealed / "answers.json"), load(sealed / "events.json"), load(sealed / "gold.json")
    at = lambda u: tuple(stories(u)[1])
    said = lambda u: answers[u]["{},{}".format(*at(u))]
    lesson, two = {}, {}
    for e, (ep, D, W, Q) in P.items():
        z = policy.resolve(W, [policy.Receipt(Q[u], raw(said(u)), "A", ANCESTRY["A"]) for u in one[e]])
        if z["corroborated"]:
            raise SystemExit("One checker cannot corroborate")
        lesson[e] = {str(j): v for j, v in z["candidate"].items()}
        menu, spent = [probe(D["standard"][u]) for u in ep["order"] if u not in one[e]], {reg[u] for u in one[e]}
        rules = z["candidate"]
        pick = list(choose_pair(W, rules, menu, spent)) if rules else []
        two[e] = dict(lesson=lesson[e], probes=pick, expected=[probes_for(W, rules, menu, spent)[u][1] for u in pick] if pick else [])
    seal(folder / "locked-checks.json", two)
    out = []
    for e, x in two.items():
        ep, D, W, Q = P[e]
        truth = gold["truth"][e]
        wrong = sorted(int(j) for j, v in x["lesson"].items() if truth[int(j)] != v)
        r = dict(episode=e, block=ep["twin"], pair=ep["pair"], slots_learned=len(x["lesson"]), wrong_slots=len(wrong), probes=len(x["probes"]))
        if len(x["probes"]) == 2:
            got = [agree(said(u)["composition"], tree_b.reply(events[u], *at(u))) for u in x["probes"]]
            rules = {int(j): v for j, v in x["lesson"].items()}
            std = [D["standard"][u] for u in ep["order"] if u not in one[e]]
            arms, note = serve(make_case(e, "prevalence", W, rules, [(D["standard"][u], raw(said(u))) for u in one[e]], std, std), [(D["standard"][u], t) for u, t in zip(x["probes"], got)])
            r.update(contradicted=[t is not None and t != y for t, y in zip(got, x["expected"])], unknown=[t is None for t in got], misread=[set(map(tuple, stories(u)[0])) != set(map(tuple, gold["stories"][u]["edges"])) for u in x["probes"]], status=note["status"], w_changes=arms["W"] != key(rules))
        out.append(r)
    full = [r for r in out if r["probes"] == 2]
    n = dict(episodes=len(out), blocks=len({r["block"] for r in out}), with_a_lesson=sum(r["slots_learned"] > 0 for r in out), lessons_with_a_wrong_slot=sum(r["wrong_slots"] > 0 for r in out), checked_with_two_probes=len(full), contradicted=sum(any(r["contradicted"]) for r in full), contradicted_though_right=sum(any(r["contradicted"]) and not r["wrong_slots"] for r in full), some_reply_unknown=sum(any(r["unknown"]) for r in full), w_would_change=sum(r["w_changes"] for r in full))
    save(folder / "prevalence.json", dict(summary=n, episodes=out, note="Unselected, truthful replies, one generator. Twelve episodes describe, they do not estimate a rate well."))
    print(json.dumps(n))


if __name__ == "__main__":
    main()
