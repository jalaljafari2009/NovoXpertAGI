"""Part B: a persistent synthetic seed from 24 episodes in three batches, and its validation. The arm `split` was fixed in advance.
python -B build_seed.py serve      store, snapshots of the four views at 0, 8, 16 and 24 episodes, answers, cold start, withdrawals. Opens nothing sealed of the validation set.
python -B build_seed.py score      only then the validation references, once
python -B build_seed.py artifact   the artifact folder and its ready record"""
from lane import *
import exact, heavy, load_seed, os, shutil, subprocess
from hashlib import sha256
ROUTE, STOPS, NAME = PRIMARY, (0, 8, 16, 24), "seed-v1"
B, V = SPLITS["build"], SPLITS["valid"]
OUT = LANE / "build-out"
SCOPE = B["scope"]
SEMANTICS = "nt3-types/1:" + digest([sorted((w, list(x)) for w, x in K.LEXICON.items()), sorted(K.INVERSE_TYPE.items())])[:16]
NX_ = load_seed.store(NX)
ENV = {x: os.environ[x] for x in ("PATH", "SYSTEMROOT", "WINDIR") if x in os.environ} | dict(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")


def rid(slot):
    a, b = L.slots[slot][0]
    return "rule-" + sha256(f"p01/rule/1|{a}|{b}".encode()).hexdigest()[:16]


def events():
    """One line per receipt and per episode candidate, in arrival order. No question text, no reply term: a digest of the reply, what it leaves possible and which rules it votes for."""
    f = B["folder"]
    lock, reg = load(f / f"locked-{ROUTE}.json")["episodes"], load(f / "registry.json")
    cand = {r["episode"]: r for r in rows(f / f"candidates-{ROUTE}.jsonl") if r["arm"] == "split"}
    out = []
    for e in sorted(lock):
        x, c = lock[e], cand[e]
        W, P = tuple(map(tuple, x["worlds"])), predictions(x["standard"])
        for r in sorted((r for r in rows(f / f"receipts-{ROUTE}.jsonl") if (r["episode"], r["arm"]) == (e, "split")), key=lambda r: r["step"]):
            one = resolve(W, P, [(r["uid"], r["reply"])])
            out.append(dict(kind="receipt", episode=e, event=f"{e}/{r['step']}", root=reg[r["uid"]], known=r["reply"] is not None, reply_digest=digest(["p01/seed/build", r["uid"], r["reply"]]), compatible=one["alive"], votes=[rid(x["pair"][int(j)]) for j, roots in c["positive_roots"].items() if reg[r["uid"]] in roots], source_revision=1))
        for j, v in sorted(c["candidate"].items()):
            s = x["pair"][int(j)]
            a, b = L.slots[s][0]
            out.append(dict(kind="candidate", episode=e, event=f"{e}/{rid(s)}", rid=rid(s), first=a, second=b, value=v, roots=sorted(c["positive_roots"][j]), source_revision=1))
    return out, {e: [(rid(lock[e]["pair"][int(j)]), v) for j, v in sorted(cand[e]["fixed"].items())] for e in lock}


def put(w, x):
    Key, _ = NX_
    by = dict(provider="local-verifier", verifier="donor-family-record", teacher_ancestry="one-common-checker")
    if x["kind"] == "receipt":
        said = {k: x[k] for k in ("event", "reply_digest", "compatible", "known")}
        return w.admit_evidence(Key(load_seed.OWNER, load_seed.READER, load_seed.RECEIPT, x["event"], x["source_revision"]), "observation", SCOPE, said, by, "supported", root=x["root"], content=said).outcome
    return w.admit_evidence(Key(load_seed.OWNER, load_seed.CANDIDATE, load_seed.RULE, x["rid"] + "@" + x["episode"], x["source_revision"]), "lesson", SCOPE, dict(rid=x["rid"], first=x["first"], second=x["second"], value=x["value"], episode=x["episode"], semantics=SEMANTICS), dict(provider="local-rule", verifier="two-source gate"), "proposed", clauses=[x["roots"]], quorum=2).outcome


def fill(path, xs):
    with NX_[1](path) as w:
        return Counter(put(w, x) for x in xs)


def live(path):
    with NX_[1](path) as w:
        return load_seed.live(w, SCOPE, SEMANTICS)


def expected(xs, gone):
    """Which rules must be live, from the event list with sets only."""
    by = defaultdict(dict)
    for x in xs:
        if x["kind"] == "candidate" and not set(x["roots"]) & set(gone):
            by[x["rid"]][x["episode"]] = x["value"]
    return {r: (sorted(e), sorted(set(e.values()))) for r, e in by.items()}


def look(rules):
    return {r: (x["episodes"], x["alternatives"]) for r, x in rules.items()}


REMOVED = tuple(sorted({s for p in load(P01 / "lib/ALLOCATION.json")["lanes"]["seed"]["main"] for s in p}))
BY_RID = {rid(s): i for i, s in enumerate(REMOVED)}


def answers(values, stories, ids):
    T = L.table(REMOVED, {BY_RID[r]: v for r, v in values.items()})
    return {u: L.solve(stories(u)[0], stories(u)[1], T)["answer"] for u in ids}


def uses(values, stories, ids):
    """Targets with a value from the seed on a cheapest proof."""
    from diagnose_seed import proof
    T, keys = L.table(REMOVED, {BY_RID[r]: v for r, v in values.items()}), {k for r in values for k in L.slots[REMOVED[BY_RID[r]]]}
    return sorted(u for u in ids if (p := proof(stories(u)[0], stories(u)[1], T))[0] is not None and p[3] & keys)


def cold(path, stories, ids, n):
    unit = OUT / f"unit-{n}"
    unit.mkdir()
    planted = [V["sealed"] / "gold.json", V["folder"] / "items.json", B["folder"] / f"locked-{ROUTE}.json", B["folder"] / f"receipts-{ROUTE}.jsonl", B["sealed"] / "answers.json", OUT / "events.jsonl"]
    if not all(p.exists() for p in planted):
        raise SystemExit("A planted path does not exist")
    body = dict(scope=SCOPE, semantics=SEMANTICS, words={w: list(x) for w, x in L.words.items()}, inverse=L.inverse, partial={"+".join(k): v for k, v in L.partial(REMOVED).items()}, removed=[list(k) for s in REMOVED for k in L.slots[s]], cases={u: dict(edges=stories(u)[0], query=stories(u)[1]) for u in ids}, probes=[str(p) for p in planted], decoy=str(OUT / "seed.sqlite3"))
    (unit / "job.json").write_text(json.dumps(body), encoding="utf-8")
    shutil.copyfile(path, unit / "seed.sqlite3")
    p = subprocess.run([sys.executable, "-B", str(CODE / "ask_seed.py"), str(unit)], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV, cwd=unit)
    if p.returncode:
        raise SystemExit("cold start failed\n" + p.stderr[-2000:])
    shutil.rmtree(unit)
    x = json.loads(p.stdout.splitlines()[-1])
    x["guard_ok"] = x["probes"] == [len(planted) + 3] * 2 and not (x["refused_during_import"] or x["attempts_while_answering"] or x["hidden_keys_visible"])
    return x


def serve():
    begin("build")
    if OUT.exists():
        raise SystemExit("Built already")
    if B["scope"] != V["scope"]:
        raise SystemExit("scope")
    OUT.mkdir()
    xs, fixed = events()
    write_rows(OUT / "events.jsonl", xs)
    names, stories, ids = sorted(fixed), view_of(V["folder"], ROUTE), sorted(x["id"] for x in load(V["folder"] / "siblings.json"))
    reg_b, reg_v = load(B["folder"] / "registry.json"), load(V["folder"] / "registry.json")
    if set(reg_b.values()) & set(reg_v.values()):
        raise SystemExit("A family is in both panels")
    path, snaps, blind = OUT / "seed.sqlite3", [], {}
    for k, stop in enumerate(STOPS):
        new = names[STOPS[k - 1]:stop] if k else []
        done = fill(path, [x for x in xs if x["episode"] in new])
        for e in new:
            for r, v in fixed[e]:
                blind.setdefault(r, v)                                        # conflicts by first arrival
        rules = live(path)
        views = dict(empty={}, exact_cache={}, blind=dict(blind), admitted={r: x["value"] for r, x in rules.items() if x["state"] == "supported"})
        snaps.append(dict(episodes=stop, admitted_outcomes=dict(done), rules=rules, views={n: dict(rules=v, answers=answers(v, stories, ids), uses=uses(v, stories, ids)) for n, v in views.items()}, expected_equal=look(rules) == expected([x for x in xs if x["episode"] in names[:stop]], ())))
    full = snaps[-1]["rules"]
    start = cold(path, stories, ids, "cold")
    checks = dict(cold_answers_differ=sum(start["answers"][u] != a for u, a in snaps[-1]["views"]["admitted"]["answers"].items()), cold_guard_ok=start["guard_ok"], states_equal_reference=all(s["expected_equal"] for s in snaps))
    def without(roots, tag):
        """Withdraw receipts by their own record on a clone, compare with a rebuild from the survivors in the opposite order and with the reference."""
        g, h = OUT / f"clone-{tag}.sqlite3", OUT / f"again-{tag}.sqlite3"
        shutil.copyfile(path, g)
        with NX_[1](g) as w:
            for x in xs:
                if x["kind"] == "receipt" and x["root"] in roots:
                    w.withdraw(load_seed.OWNER, load_seed.READER, load_seed.READER + "/" + x["event"], x["source_revision"])
        left = [x for x in xs if not (x["kind"] == "receipt" and x["root"] in roots) and not set(x.get("roots", ())) & set(roots)]
        fill(h, left[::-1])                                                   # candidates arrive before their receipts and wait
        a, b = live(g), live(h)
        c = cold(g, stories, ids, tag)
        vals = {r: x["value"] for r, x in a.items() if x["state"] == "supported"}
        out = dict(rebuild_same=a == b, reference_same=look(a) == expected(xs, roots), live=len(a), supported=len(vals), cold_differs=sum(c["answers"][u] != t for u, t in answers(vals, stories, ids).items()), guard_ok=c["guard_ok"], changed_answers=sum(c["answers"][u] != start["answers"][u] for u in ids))
        g.unlink(), h.unlink()
        return out, a
    first = next(x["root"] for x in xs if x["kind"] == "receipt")
    tests = {"earliest receipt": without([first], "first")[0]}
    cand = defaultdict(list)
    for x in xs:
        if x["kind"] == "candidate":
            cand[x["rid"]].append(x)
    two = sorted(r for r, x in full.items() if x["state"] == "supported" and len(x["episodes"]) == 2) or sorted(r for r, x in full.items() if x["state"] == "supported" and len(x["episodes"]) > 2)
    if two:
        r, gone = two[0], []
        for i, x in enumerate(sorted(cand[r], key=lambda x: x["episode"], reverse=True)):
            gone.append(x["roots"][0])
            t, a = without(gone, f"support{i}")
            tests[f"rule with {len(cand[r])} episode supports, {i + 1} withdrawn"] = dict(t, rule_still_live=r in a, must_live=i + 1 < len(cand[r]))
    else:
        tests["rule with two episode supports"] = "none in this seed: not tested"
    save(OUT / "snapshots.json", dict(snapshots=snaps, digest=digest(json.loads(json.dumps(snaps)))))
    save(OUT / "serve-checks.json", dict(checks, withdrawals=tests, events=dict(Counter(x["kind"] for x in xs)), unknown_receipts=sum(x["kind"] == "receipt" and not x["known"] for x in xs), files_equal=sha(path)))
    print(json.dumps(load(OUT / "serve-checks.json")))


def score():
    begin("build")
    S = load(OUT / "snapshots.json")
    if digest(S["snapshots"]) != S["digest"]:
        raise SystemExit("The snapshots changed")
    if (OUT / "score.json").exists():
        raise SystemExit("Scored already; this happens once")
    gold = {u: g["answer"] for u, g in load(V["sealed"] / "gold.json")["stories"].items()}
    out, last = [], {}
    for s in S["snapshots"]:
        row = dict(episodes=s["episodes"], calls=2 * s["episodes"], views={}, held=sum(r["state"] == "held" for r in s["rules"].values()), supports=[r["live_supports"] for r in s["rules"].values()])
        for n, v in s["views"].items():
            g = {u: exact.grade(gold[u], a) for u, a in v["answers"].items()}
            c, before = Counter(g.values()), last.get(n)
            wrong = sum(RULES[L.slots[REMOVED[BY_RID[r]]][0]] != x for r, x in v["rules"].items())
            row["views"][n] = dict(rules=len(v["rules"]), wrong_values=wrong, **{k: c[k] for k in exact.GRADES}, points=exact.utility(c), utility=Fraction(exact.utility(c), len(g)), coverage=Fraction(sum(a is not None for a in v["answers"].values()), len(g)), reuse=len(v["uses"]), reuse_right=sum(g[u] == "right" for u in v["uses"]),
                                   forgotten=sum(before["g"][u] == "right" != g[u] for u in g) if before else 0, new_points=exact.utility(c) - before["p"] if before else 0, new_points_per_call=Fraction(exact.utility(c) - before["p"], 2 * (s["episodes"] - before["e"])) if before else None)
            last[n] = dict(g=g, p=exact.utility(c), e=s["episodes"])
        out.append(row)
    full = answers({rid(s): RULES[L.slots[s][0]] for s in REMOVED}, view_of(V["folder"], ROUTE), sorted(gold))
    c = Counter(exact.grade(gold[u], a) for u, a in full.items())
    save(OUT / "score.json", exact.text(dict(checkpoints=out, targets=len(gold), ceiling_with_all_true_rules_on_read_links={k: c[k] for k in exact.GRADES}, exact_cache_hits=0, snapshot_digest=S["digest"])))
    print(json.dumps(load(OUT / "score.json")))


NOTES = {
    "EXPORT-DENY.txt": "Never leaves this machine with the artifact:\nstory texts, names, items.json\nsealed references, family records\nthe full rule table\ndonor replies or a question-to-answer lookup\nreader weights or training data\n",
    "OFFLINE-EXAMPLE.md": "# Offline example\n\nNeeds Python and the project source folder. No network, no reader, no teacher.\n\n    python -B load_seed.py <this folder> <project source folder>\n\nThe loader checks MANIFEST.json, opens a temporary copy of `seed.sqlite3` and lists the live rules. To answer a question, pass typed links from an authorised reader and a table without these rules to any solver of the typed rules; `load_seed.served(load_seed.live(...))` gives the values that may be used.\n",
    "ROLLBACK.md": "# Rollback\n\n1. The seed never writes into a user's store. To stop using it, remove this folder and start again without it.\n2. To take back one source, withdraw its receipt record in a copy of `seed.sqlite3` (`World.withdraw`). Every rule without two live families disappears; a rule with another episode support stays.\n3. A withdrawn source cannot return under a new name. It needs a new, authorised origin name.\n4. To go back to an earlier state, rebuild from `events.jsonl` without the unwanted events.\n"}


def artifact():
    begin("build")
    import reader, ready
    folder = LANE / "artifact" / NAME
    folder.mkdir(parents=True)
    xs, rules = list(rows(OUT / "events.jsonl")), load(OUT / "snapshots.json")["snapshots"][-1]["rules"]
    shutil.copyfile(OUT / "seed.sqlite3", folder / "seed.sqlite3")
    shutil.copyfile(CODE / "load_seed.py", folder / "load_seed.py")
    alias = lambda v: "t" + tie("type alias", v)[:8]
    write_rows(folder / "rules.jsonl", [dict(rid=r, value=x["value"] and alias(x["value"]), state="candidate" if x["state"] == "supported" else "held", local_state=x["state"], episode_supports=x["episodes"], roots=x["roots"], uncertainty=dict(live_supports=x["live_supports"], conflicts=x["conflicts"], verification_origins=1)) for r, x in sorted(rules.items())])
    write_rows(folder / "events.jsonl", [{k: v for k, v in x.items() if k not in ("first", "second", "value")} | (dict(value=alias(x["value"])) if "value" in x else {}) for x in xs])
    save(folder / "schema.json", dict(receipt=dict(schema=load_seed.RECEIPT, fields=["event", "reply_digest", "compatible", "known"], bound_to="one data family"), rule=dict(schema=load_seed.RULE, fields=["rid", "first", "second", "value", "episode", "semantics"], quorum=2, state="proposed"), rid='"rule-" + sha256("p01/rule/1|first|second")[:16]', mirrored_key="derived, never stored", partitions=["candidate", "held"], note="`supported` in the store view has only a local meaning; nothing here is independently verified"))
    save(folder / "reader.json", dict(reader="ERGT NT3", seed=ROUTE, readout="B", checkpoint_sha256=reader.READERS["21101"], tokenizer="inside the ERGT NT3 package of the same engine", engine_commit=load(P01 / "lib/FROZEN.json")["engine"]["commit"], weights="not included"))
    for n, t in NOTES.items():
        (folder / n).write_text(t, encoding="utf-8", newline="\n")
    files = {p.name: dict(sha256=sha(p), bytes=p.stat().st_size) for p in sorted(folder.iterdir())}
    save(folder / "MANIFEST.json", dict(name=NAME, title="Synthetic seed over a kinship text domain, one verification origin", classification="synthetic-quarantine", scope=SCOPE, semantics=SEMANTICS, episodes=24, eligible_for_durable_writes=False, files=files))
    p = subprocess.run([sys.executable, "-B", str(folder / "load_seed.py"), str(folder), NX], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV)
    if p.returncode:
        raise SystemExit(p.stderr[-1500:])
    from zipfile import ZipFile
    z = LANE / "artifact" / (NAME + ".zip")
    with ZipFile(z, "w") as h:
        for f in sorted(folder.iterdir()):
            h.write(f, NAME + "/" + f.name)
    r = ready.publish("integ", "seed-brain-01-r2", "seed", NAME, z, [OUT / "events.jsonl", OUT / "snapshots.json"], validated=True)
    print(p.stdout.strip(), json.dumps(r))


if __name__ == "__main__":
    with heavy.slot("seed: build " + sys.argv[1]):
        dict(serve=serve, score=score, artifact=artifact)[sys.argv[1]]()
