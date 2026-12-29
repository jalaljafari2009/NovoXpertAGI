"""Development feasibility of the lane, before the freeze. python -B feasible_coll.py"""
from lane import *
import exact, make19
from make19 import SHORT
STUDIES = 10000


def width(x, per, planned=24):
    """Half-width of the percentile interval of `planned` blocks drawn from the centred development differences: median over simulated studies, by the normal approximation 1.96 SE; and how often such a study would have its lower bound above the negative margin when the true effect is 0."""
    m = Fraction(sum(x), len(x))
    v = [float((a - m) / per) for a in x]
    rng_, half, passed, both = random.Random(exact.SEED), [], 0, 0
    for _ in range(STUDIES):
        s = rng_.choices(v, k=planned)
        a = sum(s) / planned
        h = 1.96 * (sum((q - a) ** 2 for q in s) / (planned - 1) / planned) ** .5
        half.append(h)
        passed += a - h > -float(MARGIN)
        both += a - h > -float(MARGIN) and a + h < float(MARGIN)
    half.sort()
    return dict(median=half[STUDIES // 2], upper_tenth=half[STUDIES * 9 // 10], not_worse_shown_when_true=passed / STUDIES, equivalent_shown_when_true=both / STUDIES)


def fill():
    """Trial of the engineered stratum on a development draw: can the pairs be filled? No words, no reading, nothing kept."""
    pairs = load(P01 / "lib/ALLOCATION.json")["lanes"]["coll"]["left"]
    shelf, _ = make19.draw(rng("trial of the complementary stratum"), 48 * 12 * 3, SHORT, traced=True)
    free, good = list(range(len(shelf))), Counter()
    for i in range(12):
        a, b = sorted(pairs[i // 2])
        slot = (a, b)[int(tie(STATE["salt"], "side", (a, b)), 16) % 2]
        shared = free[:24]
        have = [j for j in shared if slot in shelf[j]["used"]]
        more = [j for j in free[24:] if slot in shelf[j]["used"]][:max(0, 2 - len(have))]
        drop = [j for j in reversed(shared) if j not in have][:len(more)]
        shared = sorted([j for j in shared if j not in drop] + more)
        local = [j for j in free if j not in shared and slot not in shelf[j]["used"]][:24]
        if len(local) == 24 and sum(slot in shelf[j]["used"] for j in shared) >= 2:
            good[i // 2] += 1
            free = [j for j in free if j not in (*shared, *local)]
    return sum(good[i] == 2 for i in range(6))


def main():
    begin("dev")
    z = load(LANE / "dev/score.json")
    x = list(z["contrasts"]["primary"]["block_sums"].values())
    ident = z["checks"]["differences"]
    w, d = width(x, 96), z["decision"]["blocks_with_another_first_choice"]
    s = list(z["contrasts"]["schedule"]["block_sums"].values())
    p = exact.power(s, .03, 96)
    k, no_spread = fill(), len(set(x)) == 1
    out = dict(identity_holds=not any(ident.values()), primary_block_sums=x, projected=w, primary_label="EQUIVALENCE_TEST" if w["median"] <= float(MARGIN) and not no_spread else "FEASIBILITY_ONLY", schedule_blocks_with_other_questions=d, schedule_projected_of_24=Fraction(24 * d, len(x)), schedule_block_sums=s, schedule_power_at_030=p,
               schedule_label="CONFIRMATORY" if 24 * d >= 8 * len(x) and p is not None and p >= Fraction(4, 5) else "FEASIBILITY_ONLY", complementary_pairs_filled=k, complementary_label="FEASIBILITY_ONLY" if k >= 4 else "NOT_BUILT", dev_blocks=len(x))
    save(LANE / "feasibility.json", exact.text(out))
    print(json.dumps(exact.text(out)))
    if not out["identity_holds"]:
        raise SystemExit("An identity check failed: stop and fix on development")


main()
