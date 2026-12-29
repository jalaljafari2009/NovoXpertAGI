"""Loader of a synthetic seed artifact: standard library and the project store only. Also the only code that decides which rules are live.
    python -B load_seed.py ARTIFACT_FOLDER NX_FOLDER        verifies the manifest, opens a copy, prints the live rules as aliases
States: `supported` here means only: named by a live episode record and by no live record with another value. Every rule stays a proposal of one verification origin."""
import hashlib, json, os, shutil, sys, tempfile
sys.dont_write_bytecode = True
OWNER, READER, CANDIDATE = "cli-owner", "verifier:donor-family-record", "candidate-rules"
RECEIPT, RULE = "novoxpert.seed-receipt/1", "novoxpert.seed-rule/1"
SEMANTICS_FIELD = "semantics"


def store(nx):
    if nx not in sys.path:
        sys.path.insert(0, nx)
    from core.orchestration.world import Key, World
    return Key, World


def live(w, scope, semantics):
    """{rid: dict(state, value, first, second, episodes, roots, conflicts)} from live records only. Other scopes or label semantics never join."""
    bound = {k: json.loads(c) for k, c in w._db.execute("SELECT key, clauses FROM bindings")} if w.rooted else {}
    by = {}
    for r in w.project(OWNER, scope)["records"]:
        if r["kind"] == "lesson" and r["origin"] == CANDIDATE and r["payload"][SEMANTICS_FIELD] == semantics and r["state"] == "proposed":
            by.setdefault(r["payload"]["rid"], []).append(dict(r["payload"], roots=sorted(set().union(*bound[r["key"]]))))
    out = {}
    for rid, rs in sorted(by.items()):
        values = sorted({r["value"] for r in rs})
        out[rid] = dict(state="supported" if len(values) == 1 else "held", value=values[0] if len(values) == 1 else None, alternatives=values, first=rs[0]["first"], second=rs[0]["second"], episodes=sorted(r["episode"] for r in rs), roots=sorted({x for r in rs for x in r["roots"]}), live_supports=len(rs), conflicts=len(values) - 1)
    return out


def served(rules):
    """{(first type, second type): value} of the rules that may be used."""
    return {(r["first"], r["second"]): r["value"] for r in rules.values() if r["state"] == "supported"}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def verify(folder):
    m = json.load(open(os.path.join(folder, "MANIFEST.json"), encoding="utf-8"))
    have = sorted(f for f in os.listdir(folder) if f != "MANIFEST.json")
    if have != sorted(m["files"]) or any(sha(os.path.join(folder, f)) != x["sha256"] or os.path.getsize(os.path.join(folder, f)) != x["bytes"] for f, x in m["files"].items()):
        raise SystemExit("The artifact does not match its manifest")
    return m


def main(folder, nx):
    m = verify(folder)
    _, World = store(nx)
    with tempfile.TemporaryDirectory() as t:                                  # the store writes when it opens, KINTYPE the artifact itself is never opened
        p = os.path.join(t, "seed.sqlite3")
        shutil.copyfile(os.path.join(folder, "seed.sqlite3"), p)
        with World(p) as w:
            rules = live(w, m["scope"], m["semantics"])
    print(json.dumps(dict(name=m["name"], classification=m["classification"], rules={k: dict(state=r["state"], episodes=len(r["episodes"]), roots=len(r["roots"])) for k, r in rules.items()})))


if __name__ == "__main__":
    main(*sys.argv[1:])
