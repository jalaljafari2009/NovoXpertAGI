"""Block contrasts, intervals and the registered words. python -B score_v110.py dev2|main      Integers and Fractions; a float is made at printing."""
from lane110 import *
import scorer2
from exact import power, study, text

PRIMARY = dict(menu="standard", arm="A+B", policy="W")
POWERED, WEAK = "0.20", "0.05"                                            # O4: the .05 row cannot reach .03 by arithmetic; fixed before the freeze
GATE = dict(harm=Fraction(3, 100), mixed=Fraction(1, 100), coverage=Fraction(1, 50))


class Rows:
    def __init__(self, items):
        self.by = {(r["menu"], r["arm"], r["policy"], r["p"], r["rho"], r["kind"], r["block"]): r["expected"] for r in items}
        if len(self.by) != len(items):
            raise SystemExit("A row is repeated")

    def blocks(self, kind):
        return sorted({k[6] for k in self.by if k[5] == kind})

    def value(self, metric, kind, block, p, rho, menu="standard", arm="A+B", policy="W"):
        return unfrac(self.by[menu, arm, policy, p, rho, kind, block][metric]) / TARGETS

    def contrast(self, metric, kind, a, b):
        """{block: a - b per target}; a and b name the cells. Refuses two error rates in one contrast."""
        if a["p"] != b["p"]:
            raise ValueError("a contrast between two error rates is no independence effect")
        return {t: self.value(metric, kind, t, **a) - self.value(metric, kind, t, **b) for t in self.blocks(kind)}


def both(d, slots):
    """exact.study and the second scorer on the same block values; they must agree exactly."""
    a = study(d, slots)
    if len(d) < 2:
        return a
    b = scorer2.values(d, slots)
    same = a["mean"] == b["mean"] and a["interval95"] == b["interval"] and a["leave_best_block_out"] == b["leave_best_out"] and [a[k] for k in ("positive", "negative", "zero")] == [b[k] for k in ("positive", "negative", "zero")] and a["leave_one_slot_out"] == b["leave_slot_out"]
    if not same or any(abs(float(x) - float(y)) > 1e-12 for x, y in zip(a["slot_interval95"], b["slot_interval"])):
        raise SystemExit("The two scorers disagree")
    return a


def pick(p, rho, **k):
    return dict(PRIMARY, p=p, rho=rho, **k)


def row(R, slots, p, planned, **k):
    """Everything of one registered row: diverse (rho 0) against dependent (rho 1)."""
    dep, div = pick(p, "1", **k), pick(p, "0", **k)
    harm = R.contrast("harm", "clean", dep, div)
    out = dict(harm_reduction=both(harm, slots), clean_harm={n: sum(v) / len(v) for n, v in (("dependent", [R.value("harm", "clean", t, **dep) for t in R.blocks("clean")]), ("diverse", [R.value("harm", "clean", t, **div) for t in R.blocks("clean")])) if v},
               harm_reduction_absent_as_zero=sum(harm.values(), Fraction(0)) / planned)
    mixed, double = R.contrast("utility", "mixed", div, dep), R.contrast("harm", "double-fault", div, dep)
    out["mixed_utility"] = both(mixed, slots)
    out["double_fault_harm"] = both(double, slots)
    cover = defaultdict(list)
    for kind in KINDS:
        for t, v in R.contrast("coverage", kind, div, dep).items():
            cover[t].append(v)
    out["coverage"] = both({t: sum(v) / len(v) for t, v in cover.items()}, slots)
    return out


def word(z, informative, declared):
    """The kit's gate on one row. A simulated pass never passes the real-origin gate."""
    h = z["harm_reduction"]
    if short := [k for k in ("harm_reduction", "mixed_utility", "double_fault_harm", "coverage") if "mean" not in z[k]]:
        return dict(word=declared if declared != "POWERED" else "INCONCLUSIVE", gate=None, all_gate_conditions=False, slot_robust=False, why="fewer than two blocks for " + ", ".join(short))
    ok = {"mean harm reduction of .03 or more": h["mean"] >= GATE["harm"], "lower bound above 0": h["interval95"][0] > 0, "leave-best-block-out above 0": h["leave_best_block_out"] > 0,
          "mixed utility loss not above .01": z["mixed_utility"]["mean"] >= -GATE["mixed"], "double-fault harm not greater": z["double_fault_harm"]["mean"] <= 0, "coverage decline not above .02": z["coverage"]["mean"] >= -GATE["coverage"]}
    solid = h["slot_interval95"][0] > 0 and h["leave_one_slot_out_least"] > 0
    w = declared if declared != "POWERED" else "INCONCLUSIVE" if informative < 8 else "SIGNAL_FOR_REPLICATION (simulated)" + ("" if solid else ", fragile") if all(ok.values()) else "NO_GAIN_SHOWN"
    return dict(word=w, gate=ok, all_gate_conditions=all(ok.values()), slot_robust=solid)


def informative(C):
    """Blocks whose clean lesson can tell the arms apart: for a false world k the replies (k, k) change what W serves, and under (k, 0) no longer both agree."""
    out = {}
    for r in C:
        if r["kind"] == "clean" and r["menu"] == "standard" and r["arm"] == "A+B":
            out.setdefault(r["block"], {})[tuple(r["index"])] = r
    good = {}
    for b, x in out.items():
        base = x[0, 0]["rules"]["U"]
        good[b] = [k for k in range(1, 9) if x[k, k]["rules"]["W"] != base and x[k, 0]["agreed"] != x[k, k]["agreed"]]
    return good


def bound(C):
    """Clean harm per target when both checkers are in false world k (h_k), at the ordinary replies (h_0), and the largest D any behaviour of the other cells could give: p mean h_k - (p^2/64) sum h_k + p(1-p) h_0."""
    h = defaultdict(dict)
    for r in C:
        if r["kind"] == "clean" and r["menu"] == "standard" and r["arm"] == "A+B" and r["index"][0] == r["index"][1]:
            h[r["block"]][r["index"][0]] = Fraction(r["counts"]["W"]["harm"], TARGETS)
    out = dict(blocks={b: dict(mean_h=sum(x[k] for k in range(1, 9)) / 8, h0=x[0]) for b, x in sorted(h.items())})
    n = len(h)
    mean = lambda f: sum(out["blocks"][b][f] for b in h) / n
    out.update(mean_h=mean("mean_h"), h0=mean("h0"))
    for p in ("0.05", "0.20"):
        q = Fraction(p)
        out["bound at p=" + p] = q * out["mean_h"] - q * q / 8 * out["mean_h"] + q * (1 - q) * out["h0"]
    return out


def main(split):
    begin(split)
    s = SPLITS[split]
    folder, C, R = s["folder"], rows(s["folder"] / f"cells-{ROUTE}.jsonl"), Rows(rows(s["folder"] / f"expected-{ROUTE}.jsonl"))
    picks = opened(s["sealed"] / f"replies-{ROUTE}.json")["picks"]
    planned = len(pairs_of(split))
    slots = {p["block"]: tuple(p["pair"]) for p in picks.values()}
    good, declared = informative(C), {WEAK: "FEASIBILITY_ONLY", POWERED: "POWERED"}
    if split == "main":
        declared[POWERED] = load(LANE / "config.json")["declared"][POWERED]
    n_good = sum(bool(v) for v in good.values())
    out = dict(split=split, simulated=True, planned_blocks=planned, strata={k: dict(generated=sum(p["kind"] == k for p in picks.values()), with_lesson=sum(p["kind"] == k and bool(p["lesson"]) for p in picks.values()), two_probes=len({r["episode"] for r in C if r["kind"] == k and r["menu"] == "standard" and r["arm"] == "A+B" and r["probes"] == 2})) for k in KINDS},
               informative_blocks=n_good, informative={b: v for b, v in sorted(good.items())}, bound=bound(C), rows={}, secondary={})
    for p in P_GRID:
        z = row(R, slots, p, planned)
        out["rows"][p] = dict(z, **(word(z, n_good, declared[p]) if p in declared else {}))
    if any(v for v in out["rows"]["0"]["harm_reduction"]["by_block"].values()):
        raise SystemExit("p = 0 must give no difference at all")
    z = row(R, slots, "0.05", planned)
    for name, k in {f"policy {a}": dict(policy=a) for a in ("R", "E+", "D", "W2", "HOLD")}.items():
        for p in (WEAK, POWERED):
            z = row(R, slots, p, planned, **k)
            out["secondary"][f"{name}, p={p}"] = {m: dict(mean=v["mean"], interval95=v["interval95"]) for m, v in z.items() if isinstance(v, dict) and "mean" in v}
    # the levels of every arm, equal weight per block
    level = {}
    for (menu, arm, policy, p, rho, kind, b), e in R.by.items():
        level.setdefault(f"{kind} | {menu} | {arm} | {policy} | p={p} | rho={rho}", []).append(e)
    out["levels"] = {k: dict(blocks=len(v), **{m: sum(unfrac(e[m]) for e in v) / len(v) / TARGETS for m in ("harm", "utility", "coverage")}) for k, v in sorted(level.items())}
    same = lambda a, b: all(R.by[(*a, *k)] == R.by[(*b, *k)] for k in {(k[2], k[3], k[4], k[5], k[6]) for k in R.by if k[4] == "1"} )
    out["identities"] = {"A twice (A+A2, rho 1) = dependent (A+B, rho 1)": same(("standard", "A+A2"), ("standard", "A+B")), "one reply per probe = dependent": all(R.by["standard", "A, 2 calls", *k[2:]] == R.by[k] for k in R.by if k[:2] == ("standard", "A+B") and k[4] == "1" and k[2] != "HOLD")}
    save(folder / "score.json", text(out))
    show = {p: {m: (float(v["mean"]), [float(x) for x in v["interval95"]]) for m, v in z.items() if isinstance(v, dict) and "mean" in v} | dict(word=z.get("word"), gate=z.get("gate")) for p, z in out["rows"].items()}
    print(json.dumps(dict(strata=out["strata"], informative=n_good, bound={k: float(v) for k, v in out["bound"].items() if k != "blocks"}, rows=show, identities=out["identities"]), indent=1))
    return out


if __name__ == "__main__":
    main(sys.argv[1])
