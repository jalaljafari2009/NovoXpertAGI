"""Names, folders and helpers of Brain 01.10. Import first."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
CODE = Path(__file__).resolve().parent
LANE, P01 = CODE.parent, CODE.parent.parent
for _p in (str(CODE), str(P01 / "lib")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from base import *
from collections import Counter, defaultdict
from fractions import Fraction
import heavy
READER, ROUTE = "21101", "21101-B"
KINDS = ("clean", "mixed", "double-fault")
TARGETS = 48
DONORS, SETS = 24, 6                                                       # stories per episode; alternative receipt sets locked per world
DEV = ("dev", "dev2")                                                    # dev: the first design, closed unread; dev2: the design that is frozen
SPLITS = {"dev": dict(folder=LANE / "dev", sealed=LANE / "sealed-dev", salt="p01/v110/dev", prefix="fam-vd-"),
          "dev2": dict(folder=LANE / "dev2", sealed=LANE / "sealed-dev2", salt="p01/v110/dev2", prefix="fam-ve-"),
          "main": dict(folder=LANE / "main", sealed=LANE / "sealed/main", salt="p01/v110/main", prefix="fam-vm-"),
          "prev": dict(folder=LANE / "prev", sealed=LANE / "sealed/prev", salt="p01/v110/prev", prefix="fam-vp-"),
          "obs": dict(folder=LANE / "obs", sealed=LANE / "sealed/obs", salt="p01/v110/obs", prefix="fam-vo-")}
# Every checker of this programme, with everything it shares with another one.
ANCESTRY = {"A": frozenset({"gen:nt3-family", "table:nt3-rules", "impl:native-solver"}), "A2": frozenset({"gen:nt3-family", "table:nt3-rules", "impl:mini-kin"}), "B": frozenset({"gen:nt3-family", "impl:tree-b"})}
P_GRID, RHO_GRID = ("0", "0.05", "0.20"), ("0", "0.5", "1")
POLICIES = ("U", "W", "R", "E+", "D", "W2", "HOLD")


def _patient(wait=heavy.wait_for_room):
    """The admission rules of lib/heavy.py unchanged. Two waiters that remove a finished PAUSE file at the same moment make one of them fail; that one simply waits again."""
    def again(name):
        while True:
            try:
                return wait(name)
            except PermissionError as e:
                if Path(str(e.filename)).name != "PAUSE":
                    raise
                time.sleep(3)
    return again


heavy.wait_for_room = _patient()


def begin(split):
    """Bind the salt; every step after development first proves that nothing frozen has changed."""
    s = SPLITS[split]
    bind(s["salt"], LANE)
    if split not in DEV:
        import freeze
        freeze.check("v110", True)
    return s


def pairs_of(split):
    a = load(LIB / "ALLOCATION.json")["lanes"]["v110"]
    return [tuple(p) for p in (a["dev"] if split in DEV else a["main"][:6] if split == "prev" else a["main"])]


def kind_of(episode):
    """Three episodes per slot pair, one for each stratum, by their place alone."""
    return KINDS[int(episode[1:]) % 3]


def seal(path, body):
    """A lock: the body and its digest, never overwritten."""
    if Path(path).exists():
        raise SystemExit("Already locked: " + Path(path).name)
    body = json.loads(json.dumps(body))
    save(path, dict(body=body, digest=digest(body)))
    return digest(body)


def opened(path):
    if not Path(path).exists():
        raise SystemExit("There is no lock: " + Path(path).name)
    x = load(path)
    if digest(x["body"]) != x["digest"]:
        raise SystemExit("The lock changed: " + Path(path).name)
    return x["body"]


frac = lambda x: [Fraction(x).numerator, Fraction(x).denominator]
unfrac = lambda x: Fraction(*x)
