"""Store steps on the project store P01/src/nx, for candidates of two receipts. One process per step. No label, no reader, no rule table.
python -B storeio.py STEP JOBS.json WORLD_FOLDER [ARG]       prints one JSON line {job: result}
A receipt is an observation bound to its family; a candidate stays `proposed` under the origin `candidate-rules`, one clause of its two families, quorum 2. The adapter is run19/disputes.py unchanged.
job: scope, slots, worlds, receipts [[question, term or null]], register {question: family}, forecasts {question: [terms, traces]}, expected {}"""
import json, shutil, sys
sys.dont_write_bytecode = True
from pathlib import Path
LIB = Path(__file__).resolve().parent
NX = str(LIB.parent / "src/nx").replace("\\", "/")
for _p in ("<local>", "<local>", "<local>", "<local>", "<local>", str(LIB), str(LIB / "run19")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import disputes as D
from disputes import CHECKER, OWNER, Key, basis, deliver, observed, rules_of, served, state
CANDIDATE = "candidate-rules"


def world(path, first=False):
    """A wrong or relative path must fail, not create an empty store."""
    path = Path(path)
    if not path.is_absolute():
        raise SystemExit("The store path must be absolute")
    if path.exists() == bool(first):
        raise SystemExit(("The store exists already: " if first else "There is no store: ") + path.name)
    w = D.open_world(path, NX)
    import core.orchestration.world as m
    if Path(m.__file__).resolve() != (Path(NX) / "core/orchestration/world.py").resolve():
        raise SystemExit("Another store was loaded")
    return w


def candidate_pass(w, job):
    """Recompute the candidate from the live receipts and write only what changed."""
    from core17 import gate
    scope, W = job["scope"], tuple(map(tuple, job["worlds"]))
    obs = [(o.donor, o.value) for o in D.obs_of(job, observed(w, scope)) if o.mode in ("TERM", "YES")]
    rules, support, _ = gate(W, obs)
    D._put(w, scope, CANDIDATE, "proposed", job, rules, {j: sorted(s) for j, s in support.items()}, basis(w, scope))
    return view(w, job)


def view(w, job):
    s = state(w, job["scope"], job)
    return dict(candidate={str(j): v for j, v in sorted(s["candidate"].items())}, active=s["active"], revoked=s["revoked"], observations=s["observations"], served={str(j): v for j, v in sorted(served(w, job["scope"], job, True)["experimental"].items())})


def _receipts(w, job, rows):
    return [deliver(w, job["scope"], job, q, "TERM" if t else "UNKNOWN", t, "receipt") for q, t in rows]


def learn(path, job):
    with world(path, True) as w:
        got = _receipts(w, job, job["receipts"])
        before = served(w, job["scope"], job, True)["experimental"]                     # no gate pass yet
        return dict(delivered=got, served_before_gate=before, after=candidate_pass(w, job))


def withdraw(path, job, which="0"):
    """Withdraw one receipt; first without a new pass (nothing of it may be served), then with one."""
    q = job["receipts"][int(which)][0]
    with world(path) as w:
        w.withdraw(OWNER, CHECKER, CHECKER + "/" + q, 1)
        return dict(before_pass=served(w, job["scope"], job, True)["experimental"], after=candidate_pass(w, job))


def late(path, job, which="0"):
    """The withdrawn receipt again: under its own name, and as a copy under another name."""
    q, t = job["receipts"][int(which)]
    with world(path) as w:
        got = [deliver(w, job["scope"], job, q, "TERM" if t else "UNKNOWN", t, "receipt", alias=a) for a in (None, "copy-" + q)]
        return dict(delivered=got, after=candidate_pass(w, job))


def copy(path, job):
    """A second record name for the first receipt, before any withdrawal: still one family."""
    q, t = job["receipts"][0]
    with world(path) as w:
        return dict(delivered=[deliver(w, job["scope"], job, q, "TERM" if t else "UNKNOWN", t, "receipt", alias="copy-" + q)], after=candidate_pass(w, job))


def rebuild(path, job, gone="", into=None):
    """A new file from the surviving receipts in the opposite order must give the same state. into: a folder that keeps the new file."""
    new = Path(into) / path.name if into else path.with_name(path.name + ".again")
    keep = [r for i, r in enumerate(job["receipts"]) if str(i) not in gone.split(",")]
    with world(new, True) as c, world(path) as w:
        _receipts(c, job, keep[::-1])
        a, b = candidate_pass(c, job), candidate_pass(w, job)
    if not into:
        new.unlink()
    a.pop("revoked"), b.pop("revoked")                                              # the new file never saw the withdrawn source
    return dict(same=a == b)


STEPS = dict(learn=learn, withdraw=withdraw, late=late, copy=copy, rebuild=rebuild)


def main(step, jobs, folder, *more):
    out = {}
    folder = Path(folder)
    for n, j in json.loads(Path(jobs).read_text(encoding="utf-8")).items():
        out[n] = STEPS[step](folder / (n + ".sqlite3"), j, *more)
    print(json.dumps(out))


if __name__ == "__main__":
    main(*sys.argv[1:])
