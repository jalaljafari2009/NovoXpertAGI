"""Durable disputes on the isolated candidate store b3551ea. New adapter, the store itself is unchanged.
Receipts and challenges are observations bound to a canonical family origin that comes from a local register, never from the record.
The live lesson, the shadow candidate and the conservative branches are recomputed from live records on every gate pass; what is served carries the
digest of the live evidence and is not served after that evidence moved. The candidate stays `proposed` under its own origin and is never promoted."""
import json
import sys
from core17 import Obs, digest, view

OWNER, CHECKER, RECEIPT, CHALLENGE, RULE, VIEW = "cli-owner", "verifier:donor-family-record", "novoxpert.brain014-receipt/1", "novoxpert.rule-challenge/1", "novoxpert.typed-rule/1", "novoxpert.dispute-view/1"
BY = {"provider": "local-verifier", "verifier": "donor-family-record", "teacher_ancestry": "one-common-checker"}
EXPLAIN = {"TERM": ["the lesson has a wrong value", "the reader misread a link of this story", "the checker is wrong"]}


def open_world(path, store):
    if store not in sys.path:
        sys.path.insert(0, store)
    from core.orchestration.world import World
    return World(path)


def Key(*a):
    from core.orchestration.world import Key as key
    return key(*a)


def deliver(w, scope, job, question, mode, value, role, alias=None):
    """One checked observation. `question` names a donor or one other endpoint of it; both have the family of the donor as origin.
    A second endpoint of a live family is refused, KINTYPE no order of arrival can turn one family into two votes."""
    root = job["register"].get(question.split(".")[0])
    said = {"question": question, "mode": mode, "value": value}
    if root:
        for r in observed(w, scope, states=("supported", "disputed")):
            if r["root"] == root and r["question"] != question:
                return "refused: this family already answered another question"
    schema = RECEIPT if role == "receipt" else CHALLENGE
    extra = dict(expected=job["expected"].get(question), contradicts=EXPLAIN["TERM"]) if role == "challenge" else {}
    return w.admit_evidence(Key(OWNER, CHECKER, schema, alias or question, 1), "observation", scope, dict(said, role=role, model="NT3 21101", **extra), BY, "supported", **(dict(root=root, content=said) if root else {})).outcome


def observed(w, scope, states=("supported",)):
    """The live observations with their origin, one per origin whatever the number of copies."""
    if not w.rooted:
        return []
    bound = {k: json.loads(c) for k, c in w._db.execute("SELECT key, clauses FROM bindings")}
    live, out = set(w.evidence(OWNER, scope)["active"]), {}
    for r in w.project(OWNER, scope)["records"]:
        if r["kind"] == "observation" and r["state"] in states and "question" in r["payload"] and r["key"] in bound:
            root = bound[r["key"]][0][0]
            if root in live or "disputed" in states:
                old = out.get(root)
                role = "challenge" if "challenge" in (r["payload"]["role"], old and old["role"]) else "receipt"
                out[root] = dict(root=root, **{k: r["payload"][k] for k in ("question", "mode", "value")}, role=role)
    return [out[k] for k in sorted(out)]


def basis(w, scope):
    return digest(w.evidence(OWNER, scope)["active"])


def obs_of(job, rows):
    from core17 import Donor
    return [Obs(Donor(r["question"], r["root"], tuple(job["forecasts"][r["question"]][0]), tuple(map(frozenset, job["forecasts"][r["question"]][1]))), r["mode"], r["value"], r["role"]) for r in rows]


def rules_of(w, scope, origin):
    return {tuple(r["payload"]["slot"]): r for r in w.project(OWNER, scope)["records"] if r["kind"] == "lesson" and r["origin"] == origin and "slot" in r["payload"]}


def _put(w, scope, origin, state, job, want, support, now):
    """Write only what changed: incremental maintenance of one set of rules."""
    have = rules_of(w, scope, origin)
    for j, slot in enumerate(job["slots"]):
        slot, line = tuple(slot), scope + "/" + origin + "/" + "+".join(slot)
        r = have.get(slot)
        if j not in want:
            if r:
                w.withdraw(OWNER, origin, origin + "/" + line, r["revision"])
        elif r is None or r["payload"]["value"] != want[j] or r["payload"]["basis"] != now:
            w.admit_evidence(Key(OWNER, origin, RULE, line, w.latest(OWNER, origin, origin + "/" + line) + 1), "lesson", scope, dict(slot=list(slot), value=want[j], basis=now, status=state),
                             {"provider": "local-rule", "verifier": "two-source gate"}, state, clauses=[support[j]], quorum=2)


def gate_pass(w, scope, job):
    """Consult every live challenge, then write the live lesson, the shadow candidate and the conservative branches."""
    from core17 import gate
    rows, W = observed(w, scope), tuple(map(tuple, job["worlds"]))
    v, now = view(W, obs_of(job, rows)), basis(w, scope)
    rec, chal = [r for r in rows if r["role"] == "receipt"], [r for r in rows if r["role"] == "challenge"]
    sup = lambda rs: {j: sorted(x) for j, x in gate(W, [(o.donor, o.value) for o in obs_of(job, rs) if o.mode in ("TERM", "YES")])[1].items()}
    live = v["lesson"] if v["status"] in ("UNCHECKED", "COMPATIBLE") else v["kept"]
    cand = v["candidate"] if v["status"] in ("DISPUTED", "NO_LESSON") else {}
    _put(w, scope, "rules", "supported", job, live, sup(rec), now)
    _put(w, scope, "candidate-rules", "proposed", job, cand, sup(chal), now)
    if rows:
        line = scope + "/view"
        old = next((r for r in w.project(OWNER, scope)["records"] if r["origin"] == "views"), None)
        body = dict(status=v["status"], flags=v["flags"], alive=v["alive"], branches=v["branches"], preview=v["preview"], basis=now)
        if old is None or old["payload"] != json.loads(json.dumps(body)):
            w.admit_evidence(Key(OWNER, "views", VIEW, line, w.latest(OWNER, "views", "views/" + line) + 1), "decision", scope, body, {"provider": "local-rule"}, "proposed", clauses=[[r["root"] for r in rows]], quorum=1)
    return state(w, scope, job)


def state(w, scope, job):
    """The derived live view, comparable between files: no revision numbers, no generations."""
    where = {tuple(s): j for j, s in enumerate(job["slots"])}
    pick = lambda o: {where[s]: r["payload"]["value"] for s, r in rules_of(w, scope, o).items() if s in where}
    now = basis(w, scope)
    d = next((r["payload"] for r in w.project(OWNER, scope)["records"] if r["origin"] == "views" and r["payload"]["basis"] == now), None)
    ev = w.evidence(OWNER, scope)
    return dict(live=pick("rules"), candidate=pick("candidate-rules"), view=d and {k: d[k] for k in d if k != "basis"}, active=sorted(ev["active"]), disputed=ev["disputed"], revoked=ev["revoked"], observations=observed(w, scope))


def served(w, scope, job, replace):
    """What a target process may use. A rule or a view whose evidence moved since the last gate pass is refused.
    replace=False is arm V. The candidate is a shadow: it is reported as experimental and never as committed."""
    now, where = basis(w, scope), {tuple(s): j for j, s in enumerate(job["slots"])}
    fresh = lambda o: {where[s]: r["payload"]["value"] for s, r in rules_of(w, scope, o).items() if s in where and r["payload"]["basis"] == now}
    live, cand = fresh("rules"), fresh("candidate-rules") if replace else {}
    out = dict(live)
    for j, v in cand.items():
        if out.setdefault(j, v) != v:
            del out[j]
    d = next((r["payload"] for r in w.project(OWNER, scope)["records"] if r["origin"] == "views" and r["payload"]["basis"] == now), None)
    return dict(experimental=out, committed_branches=[{int(j): v for j, v in b.items()} for b in d["branches"]] if d else [{}], stale=len(rules_of(w, scope, "rules")) + len(rules_of(w, scope, "candidate-rules")) - len(fresh("rules")) - len(fresh("candidate-rules")))
