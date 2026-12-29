"""Second computation over a finished run. python -B verify_integ.py MODE [OUT]      Prints the list of problems; exit code 1 if there is one.
Shares no arithmetic with the driver where another implementation exists: answers by the small solver (mini_kin) instead of the native one, states by Collective's set reference instead of the site, counts by scorer2 instead of exact.py.
It is a recount by the same author on the same evidence, never a second verification origin."""
from common_integ import *
import mini_kin, packet, reference, scorer2
FILES = ("1-explain", "2-choose", "3-verify", "4-carry", "5-alone", "5-scale", "6-risk", "7-score")
VIEWS = ("candidate", "held", "refused")


def verify(src, out):
    out, bad = Path(out), []
    B = {}
    for f in FILES:
        try:
            B[f[2:]] = opened(out / f"{f}.json")
        except SystemExit as e:
            return [str(e)]
    v, c, d, s, r, z = (B[k] for k in ("verify", "carry", "alone", "scale", "risk", "score"))
    pair, small = tuple(src.ep[0]["pair"]), mini_kin.make(L.words, L.word_of)
    ids = sorted(u for e in src.ep for u in src.siblings[e["episode"]])
    kept = {}
    def answers(rules):
        k = core17.key(rules)
        if k not in kept:
            T = L.table(pair, {int(j): x for j, x in rules.items()})
            kept[k] = {u: small(src.stories(u)[0], *src.stories(u)[1], T)["answer"] for u in ids}
        return kept[k]
    say, gold = src.references()
    # replies, lineage, gate
    D = B["explain"]["desk"][src.ep[0]["episode"]]
    W, P = tuple(map(tuple, D["worlds"])), predictions(D)
    chain = B["choose"]["plans"][CONTROLLER]
    if [u for u, _ in v["asked"]] != ([chain["a"], chain["b"]] if B["choose"]["asks"] else []):
        bad.append("the questions asked are not the locked ones")
    if any(say(u) != t for u, t in v["asked"]):
        bad.append("a reply is not the teacher's")
    for u, x in v["sent"].items():
        if x["root"] != src.reg[u]:
            bad.append("lineage: an event does not carry the family of its story")
    reg = load(out / v["home"] / "D/register.json")
    if len({x["lineage"] for x in reg["origins"].values()}) != len(reg["origins"]) or set(reg["origins"]) != {src.reg[u] for e in src.ep for u in e["order"]}:
        bad.append("lineage: the register does not hold one origin per family")
    body = lambda site, name: load(out / v["home"] / site / "outbox" / name)
    first = [body(v["sent"][u]["site"], v["sent"][u]["packet"]) for u, _ in v["asked"] if v["sent"][u]["packet"]]
    if len({p["root"] for p in first}) != len(first) or any(p["root"] != src.reg[u] for p, u in zip(first, [u for u, _ in v["asked"] if v["sent"][u]["packet"]])):
        bad.append("lineage: two events share one origin")
    z0 = resolve(W, P, [tuple(x) for x in v["asked"]]) if v["asked"] else dict(candidate={})
    want = {str(j): x for j, x in z0["candidate"].items()}
    if not want == v["arms"][CONTROLLER]["candidate"] == c["D"]["rules"]:
        bad.append("the candidate is not what the gate admits")
    if v["fork"]["durable_ok"] or v["fork"]["corroborated"] or v["injected"].get("durable_ok"):
        bad.append("a durable write was allowed")
    if v["injected"]["status"] == "run" and not (v["injected"]["protected_held"] and v["injected"]["nothing_stale_served"] and v["injected"]["rebuild_same"]):
        bad.append("the protected view did not hold")
    if c["D"]["empty"] != answers({}) or c["D"]["answers"] != answers(want) or any(c["second_process"]["answers"][u] != answers(want)[u] for u in src.siblings[src.ep[1]["episode"]]):
        bad.append("served answers differ from the second solver")
    if not c["second_process"]["guard_ok"] or any(g[1] != g[2] for g in [*v["guards"].values(), *c["D"]["guards"].values()]):
        bad.append("a guard let a planted read through")
    # withdrawal, from the set of packets delivered up to each step
    names = reg["scopes"][v["scope"]]["coordinates"]
    order = [u for u, _ in v["asked"] if v["sent"][u]["packet"]]
    for name in ("one_support_set", "alternative"):
        br = d[name]
        if not br or not br.get("steps"):
            continue
        seen = first + ([body("C", v["sent"][d["alternative"]["uid"]]["packet"])] if name == "alternative" else [])
        tags = [x["tag"] for x in br["steps"]]
        if tags != ["before"] + [t for k in range(len(order)) for t in (f"support {k + 1} withdrawn", f"late copies after withdrawal {k + 1}")]:
            bad.append(f"{name}: a step is missing")
        for x in br["steps"]:
            if x["tag"].startswith("support"):
                u = order[int(x["tag"].split()[1]) - 1]
                seen = seen + [body(v["sent"][u]["site"], v["sent"][u]["notice"])]
            state = reference.state(seen, reg, CLOCK["withdrawal"])[v["scope"]]
            rules = {str(names.index(k)): y for k, y in state["candidate"].items()}
            if x["rules"] != rules or x["live"] != state["live"] or x["revoked"] != state["revoked"] or x["answers"] != answers(rules):
                bad.append(f"{name}, {x['tag']}: stale or wrong state")
        if not br["rebuild_same"]:
            bad.append(f"{name}: rebuild differs")
    bad += [f"site D: {p}" for p in d["problems"]] + [f"Scale {p}" for p in s["problems"]]
    if set(s["rungs"]) != set(RUNGS) or any(not x["phases"] or d["one_support_set"] and "one support set" not in x["branches"] for x in s["rungs"].values()):
        bad.append("a Scale rung or branch is missing")
    # views and the scored file
    changed = [u for u in ids if answers({})[u] != answers(want)[u]]
    if changed != r["changed"] or r["first_changed"] != (changed[0] if changed else None) or d["target"] != r["first_changed"]:
        bad.append("the chosen target is not the first changed one")
    truth = {(w, u): dict(empty=answers({})[u], view=dict(candidate=answers(want)[u], held=None if u in changed else answers({})[u], refused=answers({})[u])[w], gold=gold(u)) for w in VIEWS for u in ids}
    rows_ = rows(out / "rows.jsonl")
    if sorted((x["view"], x["case"]) for x in rows_) != sorted(truth):
        bad.append("rows are missing, repeated or foreign")
    wrong = [x for x in rows_ if (x["view"], x["case"]) in truth and (x["control"], x["candidate"], x["gold"]) != tuple(truth[x["view"], x["case"]][k] for k in ("empty", "view", "gold"))]
    if wrong:
        bad.append(f"{len(wrong)} scored rows differ from the evidence")
    if sha(out / "rows.jsonl") != z["rows_sha256"]:
        bad.append("the scored file changed after it was scored")
    for w in VIEWS:
        t = scorer2.compare([dict(block="I", case=u, gold=x["gold"], control=x["empty"], candidate=x["view"]) for (a, u), x in truth.items() if a == w])
        if (t["net"], t["total"]["control"], t["total"]["candidate"]) != (z["counts"][w]["net"], z["counts"][w]["prior"], z["counts"][w]["view"]):
            bad.append(f"counts of view {w} differ")
    return bad


if __name__ == "__main__":
    mode, *base = sys.argv[1:]
    src = begin_(mode)
    bad = verify(src, out_of(mode, *base))
    print(json.dumps(dict(mode=mode, problems=bad)))
    sys.exit(bool(bad))
