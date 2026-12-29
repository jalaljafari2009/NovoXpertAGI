"""Store steps of 01.10, one process per step. python -B steps_v110.py STEP JOBS.json WORLD_FOLDER      Prints {job: result}. No label, no reader, no rule table.
Two scopes in one file: the experiment, and the protected lesson that nothing writes after `learn`. A probe gives two records, one per checker, with one family origin: one vote. A record carries the agreed reply (or UNKNOWN) and, beside it, what its own checker said.
Reused unchanged: lib/storeio.py (the store P01/src/nx), run19/disputes.py, and the retention arms of run19/store19.py."""
import json, shutil, sys
sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "lib"))
import storeio as S
import disputes as D
import store19
SCOPE, KEPT = "kinship_text/p01-v110", "kinship_text/p01-v110-protected"
store19.SCOPE = SCOPE                                                      # its gate writes the arms only for this scope; its own store path is never used


def gate(w, job, scope=SCOPE):
    return store19.gate19(w, job, scope)


def record(probe, checker):
    return probe + "/" + checker


def reply(w, job, probe, checker, raw, agreed, alias=None):
    """One checker's record. The family and the refusal of a second question of a live family are those of disputes.deliver."""
    root = job["register"][probe.split(".")[0]]
    if any(r["root"] == root and r["question"] != probe for r in D.observed(w, SCOPE, states=("supported", "disputed"))):
        return "refused: this family already answered another question"
    said = dict(question=probe, mode="TERM" if agreed else "UNKNOWN", value=agreed)
    return w.admit_evidence(D.Key(D.OWNER, D.CHECKER, D.CHALLENGE, alias or record(probe, checker), 1), "observation", SCOPE, dict(said, role="challenge", model="NT3 21101", checker=checker, checker_said=raw, dependencies=job["ancestry"][checker], expected=job["expected"].get(probe)), D.BY, "supported", root=root, content=said).outcome


def replies(w, job, rows):
    return [reply(w, job, p, c, raw[c], agreed) for p, raw, agreed in rows for c in sorted(raw)]


def fresh_arms(w):
    """The arms record, or None when the evidence moved after it was written."""
    r = next((r for r in w.project(D.OWNER, SCOPE)["records"] if r["origin"] == "arms"), None)
    return r["payload"]["arms"] if r and r["payload"]["basis"] == D.basis(w, SCOPE) else None


def kept(w):
    return w.state_digest(D.OWNER, KEPT)


def view(w, job):
    return dict(arms=fresh_arms(w), served={str(j): v for j, v in sorted(D.served(w, SCOPE, job, True)["experimental"].items())}, status=(D.state(w, SCOPE, job)["view"] or {}).get("status"), families=sorted(w.evidence(D.OWNER, SCOPE)["active"]), protected=kept(w))


def lesson(w, job, order=1):
    for q, t in job["receipts"][::order]:
        D.deliver(w, SCOPE, job, q, "TERM", t, "receipt")
        D.deliver(w, KEPT, job, q, "TERM", t, "receipt", alias="protected-" + q)


def learn(path, job):
    with S.world(path, True) as w:
        lesson(w, job)
        gate(w, job, KEPT)
        gate(w, job)
        return view(w, job)


def deliver(path, job):
    """The four replies arrive; nothing recomputed yet."""
    with S.world(path) as w:
        return dict(delivered=replies(w, job, job["replies"]), moved=view(w, job))


def regate(path, job):
    with S.world(path) as w:
        gate(w, job)
        out, n = view(w, job), w.counts()["records"]
        gate(w, job)
        return dict(out, written_by_a_second_pass=w.counts()["records"] - n)


def alone(path, job):
    """Every source withdrawn alone on its own copy; then the same record again and a late copy under another name."""
    out = {}
    sources = [("reply", p, c, raw[c], agreed) for p, raw, agreed in job["replies"] for c in sorted(raw)] + [("receipt", q, None, t, t) for q, t in job["receipts"]]
    for kind, q, c, raw, agreed in sources:
        g = path.with_name(path.stem + ".alone")
        shutil.copyfile(path, g)
        with S.world(g) as w:
            name = record(q, c) if c else q
            w.withdraw(D.OWNER, D.CHECKER, D.CHECKER + "/" + name, 1)
            moved = view(w, job)
            gate(w, job)
            after = view(w, job)
            again = [reply(w, job, q, c, raw, agreed), reply(w, job, q, c, raw, agreed, alias="late-" + name)] if c else [D.deliver(w, SCOPE, job, q, "TERM", raw, "receipt"), D.deliver(w, SCOPE, job, q, "TERM", raw, "receipt", alias="late-" + q)]
            gate(w, job)
            out[f"{kind} {name}"] = dict(kind=kind, question=q, moved=moved, after=after, again=again, after_late=view(w, job))
        g.unlink()
    return out


def rebuild(path, job):
    """A new file from the same evidence in the opposite order."""
    g = path.with_name(path.stem + ".again")
    with S.world(g, True) as c, S.world(path) as w:
        for p, raw, agreed in job["replies"][::-1]:
            for k in sorted(raw, reverse=True):
                reply(c, job, p, k, raw[k], agreed)
        lesson(c, job, -1)
        gate(c, job, KEPT)
        gate(c, job)
        a, b = view(c, job), view(w, job)
        out = dict(same=a == b)
        if not out["same"]:
            out["differs"] = [k for k in a if a[k] != b[k]]
    g.unlink()
    return out


if __name__ == "__main__":
    step, jobs, folder = sys.argv[1:]
    print(json.dumps({n: globals()[step](Path(folder) / (n + ".sqlite3"), j) for n, j in json.loads(Path(jobs).read_text(encoding="utf-8")).items()}))
