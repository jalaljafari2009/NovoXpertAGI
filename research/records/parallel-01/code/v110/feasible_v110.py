"""Development feasibility and power, before the freeze: feasibility.json. python -B feasible_v110.py"""
from lane110 import *
from exact import power, text
import score_v110 as S


def main():
    begin("dev2")
    s = SPLITS["dev2"]
    C, R = rows(s["folder"] / f"cells-{ROUTE}.jsonl"), S.Rows(rows(s["folder"] / f"expected-{ROUTE}.jsonl"))
    picks = opened(s["sealed"] / f"replies-{ROUTE}.json")["picks"]
    good, b = S.informative(C), S.bound(C)
    n, k = len(pairs_of("dev2")), sum(bool(v) for v in good.values())
    out = dict(dev_blocks=n, strata={x: [p["episode"] for p in picks.values() if p["kind"] == x and p["lesson"]] for x in KINDS}, reasons={p["episode"]: p["how"] for p in picks.values() if not p["lesson"]},
               two_probes=len({r["episode"] for r in C if r["menu"] == "standard" and r["arm"] == "A+B" and r["probes"] == 2}), informative=good, projected_informative_of_24=Fraction(24 * k, n), bound=b, receipts=dict(Counter(p["receipts"] for p in picks.values() if p["lesson"])), first_design=dict(blocks_filled=1, of=6, episodes_filled=3, of_episodes=18, why="two stories that both use both slots exist for few pairs", record="yield.json"))
    for p in (S.WEAK, S.POWERED):
        d = R.contrast("harm", "clean", S.pick(p, "1"), S.pick(p, "0"))
        zero = {t: d.get(t, Fraction(0)) for t in sorted({q["block"] for q in picks.values()})}
        m = sum(d.values()) / len(d)
        out["p=" + p] = dict(D=d, mean=m, variance=sum((v - m) ** 2 for v in d.values()) / max(1, len(d) - 1), zero_blocks=sum(v == 0 for v in d.values()), power_at_03=power(list(d.values()), .03), power_at_015=power(list(d.values()), .015),
                             power_at_03_with_absent_as_zero=power(list(zero.values()), .03), power_with_the_blocks_that_exist=power(list(d.values()), .03, planned=max(2, round(24 * len(d) / n))))
    z = out["p=" + S.POWERED]
    ok = {"projected informative blocks 8 or more": out["projected_informative_of_24"] >= 8, "at least 3 informative development blocks": k >= 3, "power .80 at .03": (z["power_with_the_blocks_that_exist"] or 0) >= Fraction(4, 5), "bound at .20 reaches .03": b["bound at p=" + S.POWERED] >= Fraction(3, 100)}
    out.update(requirements=ok, declared={S.WEAK: "FEASIBILITY_ONLY", S.POWERED: "POWERED" if all(ok.values()) else "FEASIBILITY_ONLY"})
    save(LANE / "feasibility.json", text(out))
    print(json.dumps({k: v for k, v in text(out).items()}, indent=1))


if __name__ == "__main__":
    main()
