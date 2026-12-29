"""lib/exact.py against lib/scorer2.py on every paired file of a panel: integers, exact means and intervals must be equal. python -B cross_seed.py SPLIT ROUTE
The code of the two scorers is independent; the bootstrap conventions were given to the author of scorer2 and are shared."""
from lane import *
import exact, scorer2


def facts(rows_, slots):
    a, b = exact.compare(rows_, slots), scorer2.compare(rows_, slots)
    s, t = a["study"], b["study"]
    grades = lambda m, cut: {tuple(k.split(cut)): v for k, v in m.items() if len(set(k.split(cut))) == 2}
    one = dict(net=a["net"], n=a["targets"], blocks=a["block_sums"], control=a["control"], candidate=a["candidate"], moves=grades(a["moves"], " -> "), coverage=[a["coverage_control"], a["coverage_candidate"]], signs=[s["positive"], s["negative"], s["zero"]], mean=s["mean"], interval=s["interval95"], leave_best=s["leave_best_block_out"], slot_interval=s["slot_interval95"], leave_slot=s["leave_one_slot_out"], redrawn=s["slot_draws_repeated"])
    two = dict(net=b["net"], n=b["n"], blocks={k: v["net"] for k, v in b["per_block"].items()}, control=b["total"]["control"], candidate=b["total"]["candidate"], moves=grades(b["moves"], ">"), coverage=[b["coverage"]["control"], b["coverage"]["candidate"]], signs=[t["positive"], t["negative"], t["zero"]], mean=t["mean"], interval=t["interval"], leave_best=t["leave_best_out"], slot_interval=t["slot_interval"], leave_slot=t["leave_slot_out"], redrawn=t["slot_redrawn"])
    return [k for k in one if one[k] != two[k]]


if __name__ == "__main__":
    split, route = sys.argv[1:]
    f = begin(split)["folder"]
    slots, _ = blocks_of(f)
    out = {p.name: facts(rows(p), slots) for p in sorted(f.glob(f"paired-{route}-*.jsonl"))}
    bad = {k: v for k, v in out.items() if v}
    save(f / f"cross-{route}.json", dict(files=len(out), different=bad, note="independent code, shared bootstrap conventions"))
    print(split, route, "paired files", len(out), "different", bad)
    raise SystemExit(1 if bad or not out else 0)
