"""Evaluator only: strata from the locked lessons, then the replies of every checker to the locked probes. python -B reply_v110.py dev2|main     Refuses without the lock.
One row per probe: the ordinary replies of A, A2 and B (index 0) and the eight answers that the probe has on true links in the false complete worlds (index 1..8). Selection never looks at probes, their replies, targets or scores.
clean: the first locked lesson of the true world whose receipts are all the truthful replies. mixed / double-fault: the first lesson of the worlds with exactly one / two wrong slots, worlds in hash order; its receipts are what a source living in that world would have said."""
from lane110 import *
import mini_kin
import tree_b
from score19 import raw


def strata(ep, truth, say):
    """(lesson id or None, how) of one episode for its own stratum."""
    W = [tuple(w) for w in ep["seen"]["worlds"]]
    if ep["kind"] == "clean":
        locked = ep["by_world"][str(W.index(tuple(truth)))]
        for n, i in enumerate(locked):
            if all(say[u] == t for u, t in ep["lessons"][i]["receipts"]):
                return i, f"set {n}"
        return None, "no locked lesson of the true world" if not locked else "a receipt story is misread in every locked set"
    n = 1 if ep["kind"] == "mixed" else 2
    worlds = sorted((w for w in range(len(W)) if sum(a != b for a, b in zip(W[w], truth)) == n), key=lambda w: tie("stratum", ep["episode"], w))
    for w in worlds:
        if ep["by_world"][str(w)]:
            return ep["by_world"][str(w)][0], "hash order"
    return None, f"no locked lesson with {n} wrong"


def main(split):
    s = begin(split)
    folder, sealed = s["folder"], s["sealed"]
    lock = opened(folder / f"locked-{ROUTE}.json")
    gold, answers, events = load(sealed / "gold.json"), load(sealed / "answers.json"), load(sealed / "events.json")
    stories, picks, out = view_of(folder, ROUTE), {}, []
    small = mini_kin.make(L.words, L.word_of)
    for name, ep in sorted(lock.items()):
        truth, W, pair = gold["truth"][name], [tuple(w) for w in ep["seen"]["worlds"]], tuple(ep["pair"])
        at = lambda u: tuple(stories(u)[1])
        said = lambda u: answers[u]["{},{}".format(*at(u))]
        lesson, how = strata(ep, truth, {u: raw(said(u)) for u in ep["order"]})
        false = [i for i, w in enumerate(W) if w != tuple(truth)]
        picks[name] = dict(episode=name, block=ep["twin"], pair=pair, kind=ep["kind"], lesson=lesson, how=how, receipts=lesson and len(ep["lessons"][lesson]["receipts"]), false_worlds=false)
        if lesson is None:
            continue
        z, table = ep["lessons"][lesson], [L.table(pair, dict(enumerate(W[i]))) for i in false]
        for u in sorted({*z["checks"]["standard"]["probes"], *z["four"]}):
            a, b = at(u)
            true = sorted(map(tuple, gold["stories"][u]["edges"]))
            wrong = [L.solve(true, (a, b), t)["answer"] for t in table]
            if L.solve(true, (a, b), RULES)["answer"] != said(u)["composition"]:
                raise SystemExit("The recorded composition is not the one of the table")
            out.append(dict(episode=name, lesson=lesson, probe=u, A=[said(u)["composition"], *wrong], A2=[small(true, a, b, RULES)["answer"], *wrong], B=[tree_b.reply(events[u], a, b), *wrong], C=said(u)["tree"]))
    seal(sealed / f"replies-{ROUTE}.json", dict(picks=picks, replies=out, lock=load(folder / f"locked-{ROUTE}.json")["digest"]))
    print(json.dumps(dict(strata={k: dict(Counter(p["how"] for p in picks.values() if p["kind"] == k)) for k in KINDS}, receipts=dict(Counter(p["receipts"] for p in picks.values() if p["lesson"])), probes=len(out), a_a2_differ=sum(r["A"][0] != r["A2"][0] for r in out), a_b_differ=sum(r["A"][0] != r["B"][0] for r in out))))


if __name__ == "__main__":
    main(sys.argv[1])
