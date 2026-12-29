"""Names, folders and arms of Seed Brain 01 r2. Import first."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
CODE = Path(__file__).resolve().parent
LANE, P01 = CODE.parent, CODE.parent.parent
for _p in (str(CODE), str(P01 / "lib")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from base import *
import patience, policy                                                                  # patience: heavy.slot survives a collision on P01/PAUSE
from collections import Counter, defaultdict
from fractions import Fraction
PRIMARY, SECOND = "21101-B", "22307-B"
ROUTES = (PRIMARY, SECOND)
SPLITS = {k: dict(folder=LANE / k, sealed=LANE / ("sealed-dev" if k == "dev" else f"sealed/{k}"), salt=f"p01/seed/{k}", prefix=f"fam-{p}-", scope=s)
          for k, p, s in (("dev", "sd", "kinship_text/p01-seed-dev"), ("main", "sm", "kinship_text/p01-seed"), ("oom", "KINTYPE", "kinship_text/p01-seed-oom"), ("build", "sb", "kinship_text/p01-seed-build"), ("valid", "sv", "kinship_text/p01-seed-build"))}
CHOSEN = ("split", "pair", "first", "informative", "hash_eligible")                        # the kit's selectors, unchanged
CONTROLS = ("forecast_only", "trace_shuffled")                                            # the pair rule on changed traces; the gate always uses the true ones
TREES = ("adaptive2", "own_choice")                                                       # the second question depends on the first reply
TWO_CALLS = (*CHOSEN, *CONTROLS, *TREES)
ARMS = ("no_lesson", *TWO_CALLS, "all24")
TARGETS, DONORS = 48, 24


def begin(split, need_freeze=True):
    """Bind the salt; every step after development first proves that nothing frozen has changed."""
    s = SPLITS[split]
    bind(s["salt"], LANE)
    if split != "dev" and need_freeze:
        import freeze
        freeze.check("seed", True)
    return s


def predictions(standard):
    return {u: policy.Prediction(p[0], p[1], tuple(p[2]), tuple(map(frozenset, p[3]))) for u, p in standard.items()}


def pools(ids):
    return ids[::2], ids[1::2]


def resolve(W, P, asked):
    """The kit's gate on [(uid, reply)], one receipt per family. Nothing here is corroborated: one checker."""
    z = policy.resolve(W, [policy.Receipt(P[u], t, "one checker", frozenset({"gen:nt3-family", "table:nt3-rules"})) for u, t in asked])
    if z["corroborated"]:
        raise SystemExit("One checker cannot corroborate")
    return z


def blocks_of(folder):
    """{block: slot pair}, {episode: block}."""
    eps = load(Path(folder) / "episodes.json")
    return {e["twin"]: tuple(e["pair"]) for e in eps}, {e["episode"]: e["twin"] for e in eps}
