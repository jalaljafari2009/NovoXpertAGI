"""The integration events in Scale's own stores at one rung. A process of its own: it loads Scale's source, never P01/src/nx.
python -B scale_step.py JOB.json STORES LOG OUT N       STORES holds B.sqlite3 and C.sqlite3 (read only here; all work on copies), LOG base.jsonl and events.jsonl of the same order.
C = targeted invalidation through the index, B = the native store, R = a clean rebuild of the whole rung from its log and our operations. One timing sample per phase."""
import json, shutil, sys, time
sys.dont_write_bytecode = True
from pathlib import Path
P01 = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(P01 / "scale/harness"))
from adapter import OWNER, Store, World
from authority import AUTHORITY
import core.orchestration.world as _w
if (P01 / "scale/src").resolve() not in Path(_w.__file__).resolve().parents:
    raise SystemExit("Another store was loaded")


def scopes_of(path):
    with World(path) as w:
        return {s: n for s, n in w._db.execute("SELECT scope, COUNT(*) FROM records WHERE owner=? GROUP BY scope", (OWNER,))}


def sound(path, n, scope):
    """An empty, missing or foreign store must stop the step. World() would silently create a new file."""
    path = Path(path)
    if not path.is_file() or not path.stat().st_size:
        raise SystemExit("There is no Scale store: " + path.name)
    have = scopes_of(path)
    if sum(have.values()) < n:
        raise SystemExit(f"The Scale store holds {sum(have.values())} records, at least {n} are needed")
    if scope in have:
        raise SystemExit("The integration scope is in the store already")
    return have


class Arm:
    def __init__(self, path, indexed, authority):
        self.path, self.indexed, self.authority, self.s = Path(path), indexed, authority, None
        self.open()

    def open(self):
        self.s = Store(str(self.path), self.indexed, self.authority)

    def copy(self, path):
        self.s.close()
        shutil.copyfile(self.path, path)
        self.open()
        return Arm(path, self.indexed, self.authority)


def short(r):
    return dict(status=r["status"], relation=r["relation"], facts=len(r["facts"]), rules=len(r["rules"]))


def kind(o):
    """A withdrawal answers with the list of records it reached; an empty list means that it reached nothing."""
    return str(o) if not isinstance(o, (list, tuple)) else "list" if o else "nothing withdrawn"


def phase(arms, job, p, problems, tag, before):
    """Apply the same operations to both arms, ask every goal, compare results and scope digests."""
    row, full = dict(tag=p["tag"], operations=len(p["ops"]), arms={}), {}
    for name, a in arms.items():
        t = time.perf_counter_ns()
        outcome, moved = [], set()
        for op in p["ops"]:
            outcome.append(a.s.apply(op))
            moved |= {tuple(q) for s, q in (a.s.changed or []) if s == job["scope"]}
        done = time.perf_counter_ns()
        full[name] = {g: a.s.query(job["scope"], *q) for g, q in job["goals"].items()}
        end = time.perf_counter_ns()
        row["arms"][name] = dict(apply_ns=done - t, ask_ns=end - done, outcomes={k: sum(kind(o) == k for o in outcome) for k in sorted({kind(o) for o in outcome})}, digest=a.s.digest(job["scope"]))
        if a.indexed:
            row["arms"][name]["native_digest_of_the_same_file"] = a.s.digest(job["scope"], True)
            real = {tuple(q) for g, q in job["goals"].items() if before and before[g] != full[name][g]}
            row["affected"] = sorted(g for g, q in job["goals"].items() if tuple(q) in real)
            if before and not real <= moved:
                problems.append(f"{tag}: the index missed an affected goal")
        want = {"imported"} if not p.get("late") else {"withdrawn", "revoked"}
        kinds = set(row["arms"][name]["outcomes"])
        if p["tag"].endswith("withdrawn"):
            want = {"list"}
        if p["tag"].endswith("withdrawn") and not p["ops"]:
            problems.append(f"{tag}: a withdrawal without an event")
        if p["ops"] and not kinds <= want:
            problems.append(f"{tag}: outcomes {sorted(kinds)} in {name}")
    if full["B"] != full["C"]:
        problems.append(f"{tag}: B and C answer differently")
    if len({row["arms"]["B"]["digest"], row["arms"]["C"]["digest"], row["arms"]["C"]["native_digest_of_the_same_file"]}) != 1:
        problems.append(f"{tag}: digests differ")
    if p.get("late") and before != full["C"]:
        problems.append(f"{tag}: a late copy changed an answer")
    row["answers"] = {g: short(r) for g, r in full["C"].items()}
    said = {g: r["relation"] if r["status"] == "answered" else None for g, r in full["C"].items()}
    row["against_the_native_solver"] = {k: sum(f(said[g], p["native"][g]) for g in said) for k, f in dict(same=lambda x, y: x == y, scale_silent=lambda x, y: x is None and y is not None, solver_silent=lambda x, y: x is not None and y is None, other_answer=lambda x, y: None not in (x, y) and x != y).items()}
    return row, full["C"]


def main(job, stores, log, out, n):
    job, stores, log, out, n = json.loads(Path(job).read_text(encoding="utf-8")), Path(stores), Path(log), Path(out), int(n)
    scope, authority, problems = job["scope"], {**AUTHORITY, **job["authority"]}, []
    if not job["goals"]:
        raise SystemExit("There is no goal")
    for a in "BC":                                                         # the measured stores are only copied, never opened
        if not (stores / f"{a}.sqlite3").is_file():
            raise SystemExit(f"There is no Scale store: {a}.sqlite3")
        shutil.copyfile(stores / f"{a}.sqlite3", out / f"{a}.sqlite3")
    have = sound(out / "B.sqlite3", n, scope)
    if sound(out / "C.sqlite3", n, scope) != have:
        raise SystemExit("The two stores do not hold the same records")
    arms = dict(B=Arm(out / "B.sqlite3", False, authority), C=Arm(out / "C.sqlite3", True, authority))
    others = {s: arms["C"].s.digest(s) for s in have}
    arms["C"].s.watch(scope, list(job["goals"].values()))
    rows, before, ops = [], None, []
    for p in job["phases"]:
        row, before = phase(arms, job, p, problems, p["tag"], before)
        rows.append(row)
        ops += p["ops"]
    base = [json.loads(l) for l in open(log / "base.jsonl", encoding="utf-8")]
    for l in open(log / "events.jsonl", encoding="utf-8"):
        base += json.loads(l).get("ops", [])
    branches = {}
    for i, (name, ps) in enumerate(job["branches"].items()):
        mine, now, all_, got = {a: x.copy(out / f"{a}{i}.sqlite3") for a, x in arms.items()}, before, list(ops), []
        for p in ps:
            row, now = phase(mine, job, p, problems, f"{name}, {p['tag']}", now)
            got.append(row)
            all_ += p["ops"]
        t = time.perf_counter_ns()
        clean = Store.rebuild(str(out / f"R{i}.sqlite3"), base + all_, authority)
        built = time.perf_counter_ns() - t
        t = time.perf_counter_ns()
        again = {g: clean.query(scope, *q) for g, q in job["goals"].items()}
        asked = time.perf_counter_ns() - t
        same = dict(answers=again == now, scope_digest=clean.digest(scope) == got[-1]["arms"]["C"]["digest"], other_scopes_equal_the_store={s: clean.digest(s) == d for s, d in others.items()}, other_scopes_untouched=all(mine["C"].s.digest(s) == d for s, d in others.items()))
        for k in ("answers", "scope_digest", "other_scopes_untouched"):
            if not same[k]:
                problems.append(f"{name}: clean rebuild: {k}")
        if not all(same["other_scopes_equal_the_store"].values()):
            problems.append(f"{name}: the rebuilt rung differs in {sum(not x for x in same['other_scopes_equal_the_store'].values())} other scopes")
        branches[name] = dict(phases=got, rebuild=dict(operations=len(base) + len(all_), build_ns=built, ask_ns=asked, answers_equal=same["answers"], digest_equal=same["scope_digest"], other_scopes_equal=sum(same["other_scopes_equal_the_store"].values()), other_scopes=len(others), other_scopes_untouched=same["other_scopes_untouched"]))
        clean.close()
        for x in mine.values():
            x.s.close()
    for x in arms.values():
        x.s.close()
    (out / "outcome.json").write_text(json.dumps(dict(records=sum(have.values()), scopes=len(have), phases=rows, branches=branches, problems=problems), indent=1), encoding="utf-8")
    print(json.dumps(dict(problems=problems)))


if __name__ == "__main__":
    main(*sys.argv[1:])
