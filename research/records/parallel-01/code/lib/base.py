"""One private binding for every lane of parallel research 01. No label, no torch.
bind(salt, lane) must run before any hash order is computed; until then `tie` raises.
Everything that belongs to 01.9 comes from lib/run19, an exact copy; nothing outside P01 is written."""
import sys
sys.dont_write_bytecode = True
import atexit
from pathlib import Path

LIB = Path(__file__).resolve().parent
P01 = LIB.parent
KIT = P01 / "kit/NovoXpertAGI-Parallel-01"
NX = str(P01 / "src/nx").replace("\\", "/")
for _p in (str(LIB / "run19"), str(LIB)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import common19                                                       # puts the older kit folders in the path, loads vocabulary and rule table
import core17
for _p in (str(KIT / "tools"),):                                     # last, KINTYPE that no older module is hidden: policy, compare, coupling, seed_audit
    if _p not in sys.path:
        sys.path.append(_p)


class Unbound:
    """Not serialisable on purpose: a hash order without a lane salt must fail, not silently use another one."""


core17.SALT = common19.SEED = Unbound()
from common19 import L, RULES, K, G, POOL, NAMES, forecast, graphs, view_of, tables_of, reciprocal, rows, write_rows, load, save, sha, digest, tie, gate, key, json, random, time
from common19 import Donor, Watch, combinations, product, endpoints, old

STATE = dict(salt=None, lane=None)


def bind(salt, lane):
    """Set the lane's salt and usage log. One salt per process."""
    if STATE["salt"] not in (None, salt):
        raise SystemExit("One process, one salt")
    lane = Path(lane)
    if not lane.is_absolute() or P01 not in lane.parents and lane != P01:
        raise SystemExit("The lane folder must be an absolute folder of this programme")
    core17.SALT = common19.SEED = salt
    common19.BASE = lane
    if STATE["salt"] is None:
        atexit.register(common19.usage)
    STATE.update(salt=salt, lane=lane)
    return salt


def rng(what):
    """The only source of random numbers of a lane."""
    if STATE["salt"] is None:
        raise SystemExit("bind first")
    return random.Random(f"{STATE['salt']}/{what}")


def fingerprint(folder, skip=("__pycache__",)):
    """{relative path: sha256} of a folder."""
    folder = Path(folder)
    return {p.relative_to(folder).as_posix(): sha(p) for p in sorted(folder.rglob("*")) if p.is_file() and not set(p.relative_to(folder).parts) & set(skip)}
