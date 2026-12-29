"""Grades after every served answer is locked. Counts of one block: no interval, no population claim. Two scorers must agree.
rows.jsonl: view, block, case, gold, control (empty view), candidate. In views `held` and `refused` a silent answer is silence, never right."""
from common_integ import *
import exact, scorer2
VIEWS = ("candidate", "held", "refused")


def table(views, gold, block, view):
    return [dict(block=block, case=u, gold=gold(u), control=x["empty"], candidate=x[view]) for u, x in sorted(views.items())]


def count(rows_, slots):
    a, b = exact.compare(rows_, slots), scorer2.compare(rows_, slots)
    if a["net"] != b["net"] or a["control"] != b["total"]["control"] or a["candidate"] != b["total"]["candidate"]:
        raise SystemExit("The two scorers disagree")
    return dict(targets=a["targets"], prior=a["control"], view=a["candidate"], net=a["net"], moves={k: n for k, n in a["moves"].items() if len(set(k.split(" -> "))) == 2}, harms=len(a["harms"]))


def main(src, out):
    r, v, c, d, s = (opened(out / f"{f}.json") for f in ("6-risk", "3-verify", "4-carry", "5-alone", "5-scale"))
    gold, block = src.references()[1], src.ep[0]["twin"]                   # opened here for the first time
    slots, truth = {block: tuple(src.ep[0]["pair"])}, [RULES[L.slots[j][0]] for j in src.ep[0]["pair"]]
    all_, out_ = [], {}
    for view in VIEWS:
        t = table(r["views"], gold, block, view)
        all_ += [dict(x, view=view) for x in t]
        out_[view] = count(t, slots)
    for arm, said in r["comparators"].items():
        out_["comparator " + arm] = count([dict(block=block, case=u, gold=gold(u), control=x["empty"], candidate=said[u]) for u, x in sorted(r["views"].items())], slots)
    write_rows(out / "rows.jsonl", all_)
    first, second = r["first_changed"], set(src.siblings[src.ep[1]["episode"]])
    disjoint = next((u for u in r["changed"] if u in second), None)
    right = lambda u, a: gold(u) is not None and gold(u) == a
    say = lambda x: "not tested" if x is None else "yes" if x else "no"
    one, alt, rung = d["one_support_set"], d["alternative"], s["rungs"]
    asked_scale = {k: x["phases"][1] for k, x in rung.items()}
    # Scale's own answer to the chosen target: back to its empty answer after the withdrawal. None when Scale never served the lesson there.
    def fell(x):
        zero, lesson = x["phases"][0]["answers"][first], x["phases"][1]["answers"][first]
        return None if zero == lesson else x["branches"]["one support set"]["phases"][0]["answers"][first] == zero
    scale_fell = {k: fell(x) if first and one else None for k, x in rung.items()}
    withdrawn = None if not one or not first else not d["problems"] and one["steps"][1]["target_answer"] == d["answer"]["empty"] and not s["problems"] and False not in scale_fell.values()
    milestone = {
        "changed and correct unseen answer after a cold restart without a teacher": dict(state=say(right(disjoint, c["second_process"]["answers"][disjoint]) and c["second_process"]["guard_ok"] if disjoint else None), target="first changed target of episode 1 in id order", ordinary_stream_count=len([u for u in r["changed"] if u in second])),
        "correct trace through a different installation": dict(state=say(right(first, d["answer"]["with_rule"]) and len(d["proof_roots"]) >= 2 and all(truth[int(j)] == x for j, x in c["D"]["rules"].items()) if first else None), note="a different process and store on the same machine"),
        "correct response to withdrawal": dict(state=say(withdrawn), scale_target_fell={k: say(x) for k, x in scale_fell.items()}, note="D equals the reference after every delivery; Scale: targeted invalidation, native store and clean rebuild agree"),
        "alternative proof survives the first withdrawal and falls after the second": dict(state=say(None if not alt.get("survive") or not alt["survive"]["alternative_formed"] else alt["survive"]["survives_first"] and alt["survive"]["falls_after_second"])),
        "independence of the origins": dict(state="simulated", note="one generator, one rule table, one reader, one machine"),
        "independently reproduced by another party": dict(state="not tested")}
    wrong = {j: x for j, x in c["D"]["rules"].items() if truth[int(j)] != x}
    return dict(label=src.kind, counts=out_, changed_targets=len(r["changed"]), changed_right=sum(right(u, r["views"][u]["candidate"]) for u in r["changed"]), changed_wrong=sum(not right(u, r["views"][u]["candidate"]) and r["views"][u]["candidate"] is not None for u in r["changed"]), admitted_rules=len(c["D"]["rules"]), admitted_rules_wrong=len(wrong), rows=len(all_), rows_sha256=sha(out / "rows.jsonl"), milestone=milestone, calls=v["calls"],
                scale_targets={k: x["against_the_native_solver"] for k, x in asked_scale.items()}, limits="One block of two episodes and one slot pair. No interval, no comparison of arms, no population advantage, no deployment.")
