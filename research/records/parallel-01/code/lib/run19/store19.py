"""Store steps of 01.9, one process per step, on the isolated candidate store. python -B store19.py STEP FOLDER WORLDS
The adapter of 01.7 (disputes.py) is unchanged. New here: every retention arm is recomputed from the live records of the database at each gate pass and written with the digest of
the evidence it was made from; a copy of the last source under another name arrives before the withdrawal; a withdrawn source comes back only as a new version that the local register names."""
import json, sys, shutil
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), "<local>", "<local>", "<local>", "<local>", "<local>"]
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
from disputes import *
STORE = "<local>"
SCOPE, OTHER = "kinship_text/brain019", "kinship_text/brain019-other"
ARMS_SCHEMA = "novoxpert.retention-arms/1"


def arms_from(job, rows):
    """All arms from the live observations of the database, the stored forecasts of those questions and nothing else. Unknown replies are observations too."""
    from tree19 import follow, make_case, serve
    W = [tuple(w) for w in job["worlds"]]
    probe = lambda r: (r["question"], r["root"], job["forecasts"][r["question"]][0], job["forecasts"][r["question"]][1])
    rec, chal = [r for r in rows if r["role"] == "receipt"], [r for r in rows if r["role"] == "challenge"]
    from core17 import gate
    from tree19 import donor
    rules = gate(tuple(W), [(donor(probe(r)), r["value"]) for r in rec])[0] if rec else {}
    if not rules:
        return dict(status="NO_LESSON", arms={}, why="the receipts admit no rule")
    ps = [probe(r) for r in chal]
    case = make_case(job["episode"], job["snapshot"], W, rules, [(probe(r), r["value"]) for r in rec], ps, ps)
    arms, note = serve(case, [(p, r["value"] if r["mode"] == "TERM" else None) for p, r in zip(ps, chal)])
    arms["two fresh families"] = follow(case, [(p, r["value"] if r["mode"] == "TERM" else None) for p, r in zip(ps, chal)]) if chal else ""
    return dict(status=note["status"], arms=arms, flags=note["flags"], fresh_families=note["fresh_families"], branches=note["branches"],
                durable="lesson kept" if arms["D"] else "held: one checker ancestry only, a second verification origin is missing")


def gate19(w, job, scope=SCOPE):
    s = gate_pass(w, scope, job)
    if scope != SCOPE:
        return s
    rows, now = observed(w, scope), basis(w, scope)
    body = json.loads(json.dumps(dict(arms_from(job, rows), basis=now)))
    old = next((r for r in w.project(OWNER, scope)["records"] if r["origin"] == "arms"), None)
    if rows and (old is None or old["payload"] != body):
        line = scope + "/arms"
        w.admit_evidence(Key(OWNER, "arms", ARMS_SCHEMA, line, w.latest(OWNER, "arms", "arms/" + line) + 1), "decision", scope, body, {"provider": "local-rule"}, "proposed", clauses=[[r["root"] for r in rows]], quorum=1)
    return dict(s, arms={k: v for k, v in body.items() if k != "basis"})


def learn(path, job):
    path.unlink(missing_ok=True)
    with open_world(path, STORE) as w:
        for q, a in job["receipts"]:
            deliver(w, SCOPE, job, q, "TERM", a, "receipt")
            deliver(w, OTHER, job, q, "TERM", a, "receipt", alias="other-" + q)
        gate19(w, job, OTHER)
        return gate19(w, job)


def challenge(path, job):
    with open_world(path, STORE) as w:
        got = [deliver(w, SCOPE, job, q, m, v, "challenge") for q, m, v in job["challenges"]]
        if job["challenges"]:                                         # the last source once more under another record name: still one origin
            q, m, v = job["challenges"][-1]
            got.append(deliver(w, SCOPE, job, q, m, v, "challenge", alias="copy-" + q))
        before = served(w, SCOPE, job, True)                          # evidence moved, no gate pass yet: everything must be stale
        return dict(delivered=got, before_gate=before, after=gate19(w, job))


def regate(path, job):
    with open_world(path, STORE) as w:
        n = w.counts()["records"]
        return dict(state=gate19(w, job), other=state(w, OTHER, job), written=w.counts()["records"] - n)


def withdraw(path, job):
    """The last fresh source is withdrawn. Then the old record again, a late copy, and the same family with another question."""
    if not job["challenges"]:
        return None
    q, m, v = job["challenges"][-1]
    with open_world(path, STORE) as w:
        w.withdraw(OWNER, CHECKER, CHECKER + "/" + q, 1)
        first = gate19(w, job)
        late = [deliver(w, SCOPE, job, q, m, v, "challenge"), deliver(w, SCOPE, job, q, m, v, "challenge", alias="copy-" + q), deliver(w, SCOPE, job, q, m, v, "challenge", alias="late-copy-" + q)]
        return dict(first=first, late=late, after=gate19(w, job), other=state(w, OTHER, job))


def restore(path, job):
    """The same source comes back twice: under a new revision without authorization (refused, its origin stays withdrawn), then as version 2 of the origin named by the local register."""
    if not job["challenges"]:
        return None
    q, m, v = job["challenges"][-1]
    root = job["register"][q.split(".")[0]]
    with open_world(path, STORE) as w:
        def put(r):
            said = {"question": q, "mode": m, "value": v}
            return w.admit_evidence(Key(OWNER, CHECKER, CHALLENGE, q, 2 if r == root else 3), "observation", SCOPE, dict(said, role="challenge", model="NT3 21101", expected=job["expected"].get(q), contradicts=EXPLAIN["TERM"]), BY, "supported", root=r, content=said).outcome
        without = put(root)
        unchanged = gate19(w, job)
        return dict(without_authorization=without, still_withdrawn=unchanged, authorized=put(root + "#2"), after=gate19(w, job))


def _again(path, job, tag, challenges):
    """A new file that receives the same live evidence in the opposite order must end in the same state."""
    g = path.with_name(path.name.replace(".sqlite3", tag))
    g.unlink(missing_ok=True)
    with open_world(g, STORE) as c, open_world(path, STORE) as w:
        for q, m, v in reversed(challenges):
            deliver(c, SCOPE, job, q, m, v, "challenge")
        for q, a in reversed(job["receipts"]):
            deliver(c, SCOPE, job, q, "TERM", a, "receipt")
        new, old = gate19(c, job), gate19(w, job)
        keep = lambda s: {k: s[k] for k in s if k != "revoked"}                    # the new file never saw the withdrawn source
        return dict(same=keep(new) == keep(old))


def rebuild(path, job):
    return _again(path, job, ".again", job["challenges"])


def rebuild_withdrawn(path, job):
    return _again(path, job, ".again2", job["challenges"][:-1]) if job["challenges"] else None


def alone(path, job):
    """Every fresh source withdrawn alone, each on its own copy of the finished file: what the arms serve then."""
    out = {}
    for q, _, _ in job["challenges"]:
        g = path.with_name(path.name.replace(".sqlite3", ".alone"))
        shutil.copyfile(path, g)
        with open_world(g, STORE) as w:
            w.withdraw(OWNER, CHECKER, CHECKER + "/" + q, 1)
            out[q] = gate19(w, job)["arms"]
        g.unlink()
    return out


if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    base = folder / sys.argv[3]
    jobs = load(folder / "jobs.json")
    print(json.dumps({n: globals()[step](base / (n + ".sqlite3"), j) for n, j in jobs.items()}))
