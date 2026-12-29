"""python -B feasible_integ.py      feasibility.json from the opened development blocks alone: how often each step of the chain finds a subject. Written before the freeze. It carries no pass line."""
from common_integ import *
REPEATED = {1: "out-corrected", 2: "out-corrected"}      # repeated after the correction of the second process; the first outputs stay in out/dev-1 and out/dev-2


if __name__ == "__main__":
    seen = []
    for k in range(6):
        d = INTEG / REPEATED.get(k, 'out') / f"dev-{k}"
        x, y, v, c, a, s, r, z = (opened(d / f) for f in ("1-explain.json", "2-choose.json", "3-verify.json", "4-carry.json", "5-alone.json", "5-scale.json", "6-risk.json", "7-score.json"))
        alt = a["alternative"]
        seen.append(dict(block=k, donors_with_rival_answers=x["donors_with_rival_answers"], asks=y["asks"], admitted_rules=z["admitted_rules"], admitted_rules_wrong=z["admitted_rules_wrong"], injected=v["injected"]["status"], changed_targets=z["changed_targets"], changed_right=z["changed_right"], changed_wrong=z["changed_wrong"],
                         net={w: n["net"] for w, n in z["counts"].items()}, alternative=alt["status"], survive=alt["survive"], site_problems=len(a["problems"]), scale_problems=len(s["problems"]), scale_against_native=z["scale_targets"], operations=s["operations"], calls=z["calls"], milestone={k_: m["state"] for k_, m in z["milestone"].items()}))
    have = lambda f: sum(bool(f(x)) for x in seen)
    out = dict(run=RUN, source="six opened development blocks of the Seed lane (other slot pairs than the integration block); no threshold, no pass line", blocks=len(seen),
               blocks_with=dict(a_donor_with_rival_answers=have(lambda x: x["donors_with_rival_answers"]), a_question=have(lambda x: x["asks"]), an_admitted_rule=have(lambda x: x["admitted_rules"]), a_changed_target=have(lambda x: x["changed_targets"]), an_injected_conflict=have(lambda x: x["injected"] == "run"), an_alternative_support_that_formed=have(lambda x: x["survive"] and x["survive"]["alternative_formed"])),
               label="MECHANICS: one block; every count can be 0 on the integration panel and is then reported as 0", per_block=seen)
    save(INTEG / "feasibility.json", out)
    print(json.dumps(out["blocks_with"]))
