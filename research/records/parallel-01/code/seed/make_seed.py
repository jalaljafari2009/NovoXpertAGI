"""python -B make_seed.py SPLIT      Panels of the lane. Evaluator. main, oom, build and valid only after the freeze."""
from lane import *
import gen, heavy
split = sys.argv[1]
s, A = begin(split), load(P01 / "lib/ALLOCATION.json")["lanes"]["seed"]
with heavy.slot("seed: make " + split):
    if split == "dev":
        gen.stream_panel(s["folder"], s["sealed"], A["dev"], s["prefix"])
    elif split == "main":
        gen.stream_panel(s["folder"], s["sealed"], A["main"], s["prefix"])
    elif split == "oom":                                                # the six pairs that neither dev nor main uses
        gen.stream_panel(s["folder"], s["sealed"], A["left"], s["prefix"], out_of_menu=True, first="o")
    elif split == "build":
        gen.stream_panel(s["folder"], s["sealed"], A["main"], s["prefix"], siblings=0, each=1, first="b")
    elif split == "valid":
        gen.target_panel(s["folder"], s["sealed"], s["prefix"], 144)
