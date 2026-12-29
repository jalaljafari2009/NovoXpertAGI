"""Panels. python -B make_v110.py dev2|main|prev|obs      Evaluator only."""
from lane110 import *
import gen, heavy


def panels():
    """gen.p01_panels without one known kind of step marker: a 0-byte made.json inside a folder named `done`. Any other record that cannot be read stops the generation, KINTYPE no earlier panel can drop out silently."""
    found = sorted([*P01.glob("*/*/made.json"), *P01.glob("*/*/*/made.json")])
    return {p.parent.relative_to(P01).as_posix(): load(p) for p in found if not (p.parent.name == "done" and p.stat().st_size == 0)}


gen.p01_panels = panels

def main(split):
    s = begin(split)
    if split == "dev":
        raise SystemExit("The first development panel is closed")
    if (s["folder"] / "made.json").exists():
        print(split, "made already")
        return
    with heavy.slot("v110: make " + split):
        if split in ("dev2", "main"):
            gen.stream_panel(s["folder"], s["sealed"], pairs_of(split), s["prefix"], donors=DONORS, siblings=TARGETS, each=len(KINDS))
        elif split == "prev":
            gen.stream_panel(s["folder"], s["sealed"], pairs_of(split), s["prefix"], donors=24, siblings=0, each=2)
        else:
            gen.observed_panel(s["folder"], s["sealed"], s["prefix"])


if __name__ == "__main__":
    main(sys.argv[1])
