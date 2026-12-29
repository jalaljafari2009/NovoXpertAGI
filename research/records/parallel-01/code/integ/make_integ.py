"""python -B make_integ.py      The integration panel, by the evaluator: one slot pair, two episodes of 24 donors and 24 targets (18 with an answer, 6 without). Once, after the freeze, last in the panel order, on the coordinator's word."""
from common_integ import *
import gen, heavy
sys.path.append(str(SEED))
import patience                                                            # noqa: F401  the library's wait, repeated after a collision on PAUSE
BEFORE = ("seed/dev", "v110/dev", "coll/dev", "v110/dev2", "seed/main", "seed/oom", "seed/build", "seed/valid", "v110/main", "v110/prev", "coll/main", "coll/comp")


def missing():
    return [p for p in BEFORE if not (P01 / p / "made.json").exists() or not (P01 / p / "made.json").stat().st_size]


if __name__ == "__main__":
    if not (INTEG / "GO").exists():
        raise SystemExit("The coordinator has not released the integration panel (integ/GO)")
    if late := missing():
        raise SystemExit("Panels that come first are missing: " + ", ".join(late))
    import freeze
    bind("p01/integ", INTEG)
    freeze.check("integ", True)
    with heavy.slot("integ: make main"):
        gen.stream_panel(PANEL, SEALED, [tuple(load(LIB / "ALLOCATION.json")["integ"])], "fam-i-", donors=24, siblings=24, each=2, first="i")
    excluded = load(SEALED / "search.json")["panels_with_excluded_wordings"]
    if late := [p for p in BEFORE if p not in excluded and p != "v110/obs"]:
        raise SystemExit("Not excluded: " + ", ".join(late))
