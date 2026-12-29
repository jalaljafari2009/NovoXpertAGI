"""python -B make_coll.py dev|main|comp      Panels, by the evaluator. main and comp only after the freeze, in the fixed order of the programme."""
from lane import *
import gen, heavy
BEFORE = dict(dev=("seed/dev", "v110/dev"), main=("seed/dev", "v110/dev", "coll/dev", "v110/dev2", "seed/main", "seed/oom", "seed/build", "seed/valid", "v110/main", "v110/prev"))
BEFORE["comp"] = (*BEFORE["main"], "coll/main")


def ready(split):
    """Every panel that comes first is finished, and no foreign empty file has the name of a panel record."""
    late = [p for p in BEFORE[split] if not (P01 / p / "made.json").exists() or not (P01 / p / "made.json").stat().st_size]
    return late + [p.as_posix() for p in P01.glob("*/*/*/made.json") if not p.stat().st_size]


if __name__ == "__main__":
    split = sys.argv[1]
    s, A = begin(split), load(P01 / "lib/ALLOCATION.json")["lanes"]["coll"]
    told = None
    while late := ready(split):
        if late != told:
            print(time.strftime("%H:%M:%S"), "waiting for", late, flush=True)
            told = late
        time.sleep(15)
    with heavy.slot("coll: make " + split):
        if late := ready(split):
            raise SystemExit(f"The order changed: {late}")
        gen.collective_panel(s["folder"], s["sealed"], dict(dev=A["dev"], main=A["main"], comp=A["left"])[split], s["prefix"], complementary=split == "comp", first=dict(dev="d", main="s", comp="c")[split])
