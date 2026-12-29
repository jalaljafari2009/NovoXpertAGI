"""Names, folders and arms of Collective 01. Import first. Everything is a single-host simulation."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
CODE = Path(__file__).resolve().parent
LANE, P01 = CODE.parent, CODE.parent.parent
for _p in (str(CODE), str(P01 / "lib")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from base import *
import policy
from collections import Counter, defaultdict
from fractions import Fraction
READER, ROUTE = "21101", "21101-B"
SPLITS = {k: dict(folder=LANE / k, sealed=LANE / ("sealed-dev" if k == "dev" else f"sealed/{k}"), salt=f"p01/coll/{k}", prefix=f"fam-{p}-") for k, p in (("dev", "cd"), ("main", "cm"), ("comp", "cc"))}
SHARED = ("shared_graph", "shared_static", "shared_pair", "plus4")                         # sites A, B, C choose, ask and send; D receives
LOCAL = dict(D_graph="D", D_pair="D", exact_local="X", central="E")                        # one process holds the donors itself
STORE_ARMS = (*SHARED, *LOCAL)
ARMS = ("no_lesson", "D_cache", *STORE_ARMS, "shared_flat")
PLAN = dict(shared_graph=("shared", "split"), shared_static=("shared", "first"), shared_pair=("shared", "pair"), plus4=("shared", "split"), exact_local=("shared", "split"), central=("shared", "split"), D_graph=("local", "split"), D_pair=("local", "pair"))
MARGIN, HORIZON, TARGETS, DONORS = Fraction(3, 100), 11, 48, 24
SEMANTICS = "nt3-types/1:" + digest([sorted((w, list(x)) for w, x in K.LEXICON.items()), sorted(K.INVERSE_TYPE.items())])[:16]
ANCESTRY = ["gen:nt3-family", "table:nt3-rules"]


def begin(split):
    """Bind the salt; every step after development first proves that nothing frozen has changed."""
    s = SPLITS[split]
    bind(s["salt"], LANE)
    if split != "dev":
        import freeze
        freeze.check("coll", True)
    return s


def choose_salt(episode):
    return "p01/coll|" + episode


def blocks_of(folder):
    eps = load(Path(folder) / "episodes.json")
    return {e["twin"]: tuple(e["pair"]) for e in eps}, {e["episode"]: e["twin"] for e in eps}
