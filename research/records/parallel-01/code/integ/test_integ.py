"""python -B test_integ.py [KIND]      Planted faults on copies of the finished fixture run (out/fixture). KIND: record, live, mirrors, scale, or all. Counts go to tests.json.
A fault in a record is locked again with a fresh digest, KINTYPE the recount must find the fault itself, not only a broken digest. Mechanics only; nothing here is a result."""
from common_integ import *
import drive_integ, make_integ, to_scale, verify_integ
FIX, BOX, SEEN = INTEG / "out/fixture", INTEG / "tmp/test", []


def note(name, ok, how=""):
    SEEN.append(dict(test=name, passed=bool(ok), noticed_by=str(how)[:200]))
    print("pass" if ok else "FAIL", name, "|", str(how)[:160], flush=True)


def copy_of(name):
    d = BOX / name
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(FIX, d, ignore=shutil.ignore_patterns("scale", "conflict", "D-base*"))
    return d


def relock(d, file, change):
    body = opened(d / file)
    change(body)
    (d / file).unlink()
    lock(d / file, body)


def rescored(d, change):
    """Change the scored rows and give the score file the new digest: only the comparison with the evidence can find it."""
    r = rows(d / "rows.jsonl")
    r = change(r) or r
    (d / "rows.jsonl").unlink()
    write_rows(d / "rows.jsonl", r)
    relock(d, "7-score.json", lambda b: b.update(rows_sha256=sha(d / "rows.jsonl"), rows=len(r)))


def record(src):
    note("clean run passes the recount", not (p := verify_integ.verify(src, FIX)), p)
    def fault(name, plant, expect):
        d = copy_of(name.replace(" ", "-"))
        plant(d)
        p = verify_integ.verify(src, d)
        note(name, any(expect in x for x in p), p)
    pick = lambda r: next(x for x in r if x["view"] == "candidate" and x["candidate"] is not None)
    fault("wrong answer in the scored file", lambda d: rescored(d, lambda r: pick(r).update(candidate="planted")), "scored rows differ")
    fault("wrong reference in the scored file", lambda d: rescored(d, lambda r: pick(r).update(gold="planted")), "scored rows differ")
    fault("sides swapped in the scored file", lambda d: rescored(d, lambda r: [x.update(control=x["candidate"], candidate=x["control"]) for x in r] and None), "scored rows differ")
    fault("missing row", lambda d: rescored(d, lambda r: r[1:]), "rows are missing")
    fault("repeated row", lambda d: rescored(d, lambda r: r + r[:1]), "rows are missing, repeated")
    fault("scored file changed after scoring", lambda d: write_rows_over(d), "changed after it was scored")
    def flip(b):
        v = next(x for x in b["counts"].values() if x["net"])
        v["net"] = -v["net"]
    fault("sign flip of a net count", lambda d: relock(d, "7-score.json", flip), "counts of view")
    def stale(b):
        s = b["one_support_set"]["steps"]
        s[1].update({k: v for k, v in s[0].items() if k != "tag"})
    fault("stale withdrawal", lambda d: relock(d, "5-alone.json", stale), "stale or wrong state")
    def half(b):
        s = b["one_support_set"]["steps"]
        s[1]["answers"] = s[0]["answers"]
    fault("cached answers after a withdrawal", lambda d: relock(d, "5-alone.json", half), "stale or wrong state")
    fault("missing withdrawal step", lambda d: relock(d, "5-alone.json", lambda b: b["one_support_set"]["steps"].pop(1)), "a step is missing")
    def merged(b):
        u, w = (x for x, _ in b["asked"])
        b["sent"][w]["root"] = b["sent"][u]["root"]
    fault("merged lineage in the record", lambda d: relock(d, "3-verify.json", merged), "lineage")
    def merged_register(d):
        f = d / "sites/D/register.json"
        reg = load(f)
        a, b = sorted(reg["origins"])[:2]
        reg["origins"][b]["lineage"] = reg["origins"][a]["lineage"]
        save(f, reg)
    fault("merged lineage in the register", merged_register, "lineage")
    def reply(b):
        b["asked"][0][1] = "planted"
    fault("changed reply", lambda d: relock(d, "3-verify.json", reply), "not the teacher's")
    def rule(b):
        r = b["D"]["rules"]
        k = next(iter(r))
        r[k] = next(v for v in sorted(set(RULES.values())) if v != r[k])
    fault("another rule than the gate admits", lambda d: relock(d, "4-carry.json", rule), "not what the gate admits")
    def served(b):
        a = b["second_process"]["answers"]
        a[sorted(a)[0]] = "planted"
    fault("wrong served answer in the second process", lambda d: relock(d, "4-carry.json", served), "second solver")
    fault("another target than the first changed one", lambda d: relock(d, "6-risk.json", lambda b: b.update(first_changed=b["changed"][-1])), "chosen target")
    fault("missing Scale rung", lambda d: relock(d, "5-scale.json", lambda b: b["rungs"].pop(RUNGS[-1])), "Scale rung")
    fault("a durable write allowed", lambda d: relock(d, "3-verify.json", lambda b: b["fork"].update(durable_ok=True)), "durable")
    def plain(d):
        x = load(d / "6-risk.json")
        x["body"]["targets"] += 1
        save(d / "6-risk.json", x)
    fault("a locked file edited", plain, "Changed after it was written")
    fault("a step file is gone", lambda d: (d / "6-risk.json").unlink(), "There is no")


def write_rows_over(d):
    r = rows(d / "rows.jsonl")
    r[0]["candidate"] = "planted"
    (d / "rows.jsonl").unlink()
    write_rows(d / "rows.jsonl", r)


def stops(f, *kinds):
    try:
        f()
    except kinds as e:
        return str(e) or type(e).__name__
    return ""


def live(src):
    snap, unit = BOX / "snap", BOX / "unit"
    def fresh(change):
        for d in (snap, unit):
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(FIX / "snapshot", snap)
        unit.mkdir(parents=True)
        man = load(snap / "MANIFEST.json")
        save(unit / "job.json", dict(scope=man["scope"], semantics=man["semantics"]))
        change()
        return descendant(CODE / "guard_ask.py", snap, unit, NX, fails=True)
    def bump(name, at=-1):
        b = bytearray((snap / name).read_bytes())
        b[at] ^= 1
        (snap / name).write_bytes(bytes(b))
    def hash_off():
        m = load(snap / "MANIFEST.json")
        h = m["files"]["seed.sqlite3"]["sha256"]
        m["files"]["seed.sqlite3"]["sha256"] = h[:-1] + ("0" if h[-1] != "0" else "1")
        save(snap / "MANIFEST.json", m)
    for name, change in (("snapshot store one byte off", lambda: bump("seed.sqlite3")), ("snapshot events one byte off", lambda: bump("events.jsonl", 0)), ("snapshot manifest hash one digit off", hash_off), ("snapshot file missing", lambda: (snap / "events.jsonl").unlink())):
        p = fresh(change)
        note(name, p.returncode and "does not match its manifest" in p.stderr and not (unit / "seed.sqlite3").exists(), p.stderr.strip()[-120:])
    p = fresh(lambda: None)
    note("an untouched snapshot passes the manifest", "does not match its manifest" not in p.stderr and (unit / "seed.sqlite3").exists(), "the next step was reached")
    c = opened(FIX / "2-choose.json")["plans"][CONTROLLER]
    t = drive_integ.Teacher(src, {c["a"], c["b"]})
    other = next(u for u in src.ep[0]["order"] if u not in (c["a"], c["b"]))
    note("a question outside the lock is refused", (h := stops(lambda: t(other, "x"), PermissionError)) and not t.calls, h)
    v = opened(FIX / "3-verify.json")
    u = v["asked"][0][0]
    e = load(FIX / "sites" / v["sent"][u]["site"] / "outbox" / v["sent"][u]["packet"])
    note("a known event maps", to_scale.to_scale(e, SCOPE)["op"] == "admit")
    note("an unknown field blocks with its name", "colour" in stops(lambda: to_scale.to_scale(dict(e, colour=1), SCOPE), to_scale.Unmapped), "colour")
    note("a missing field blocks with its name", "votes" in stops(lambda: to_scale.to_scale({k: x for k, x in e.items() if k != "votes"}, SCOPE), to_scale.Unmapped), "votes")
    note("an unknown kind blocks", stops(lambda: to_scale.to_scale(dict(e, kind="rumour"), SCOPE), to_scale.Unmapped))
    note("a candidate with one origin blocks", stops(lambda: to_scale.candidate(SCOPE, "r", ("a", "b"), "c", [["one"]], 1), to_scale.Unmapped))
    note("a second write of a step is refused", stops(lambda: lock(FIX / "1-explain.json", {}), SystemExit))
    f = BOX / "payload"
    f.write_text("x")
    note("a changed payload is refused", stops(lambda: consumed("test", f, "0" * 64), SystemExit))
    if not (INTEG / "GO").exists():
        p = descendant(CODE / "make_integ.py", fails=True)
        note("no panel without the coordinator's release", p.returncode and "not released" in p.stderr and not PANEL.exists(), p.stderr.strip()[-100:])
        p = descendant(CODE / "drive_integ.py", "explain", "main", fails=True)
        note("no run on the real panel before freeze and release", p.returncode, p.stderr.strip()[-100:])


def mirrors(slots=None):
    """The second process against the native solver for a rule in every slot: slots with a mirrored key in the table, self-mirrored ones, and slots without. Every chain of two types, both sexes of the last person."""
    from fixture_integ import chain
    ask, old = CODE / "ask_integ.py", SEED / "ask_seed.py"
    types = sorted(L.inverse)
    cases = {f"{a}-{b}-{g}": chain([a, b], ["male", "female", g]) for a in types for b in types for g in ("male", "female")}
    for j in slots or range(len(L.slots)):
        pair, first = tuple(sorted((j, (j + 1) % len(L.slots)))), L.slots[j][0]
        back = (L.inverse[first[1]], L.inverse[first[0]])
        sort = "its own mirror" if back == first else "a mirrored key" if back in L.slots[j] else "no mirrored key"
        true = RULES[first]
        menu = [v for v in sorted(L.inverse) if L.inverse[v] == v] if back == first else sorted(set(RULES.values()))      # the generator's menu of a self-mirrored slot holds self-inverse values only (make19.domain)
        for kind, value in (("true", true), ("wrong", next(v for v in menu if v != true))):
            d = BOX / f"mirror-{j}-{kind}"
            shutil.rmtree(d, ignore_errors=True)
            (d / "unit").mkdir(parents=True)
            save(d / "export.json", dict(scope=SCOPE, receipts=[dict(episode="t", event=f"t/{i}", root=f"root-{i}", known=True, reply_digest=digest([i]), compatible=[0], votes=[procs.rid(first)], source_revision=1) for i in (1, 2)], candidates=[dict(episode="t", slot=j, value=value, roots=["root-1", "root-2"])]))
            made = descendant(CODE / "export_seed.py", d / "export.json", d / "snapshot")
            language, partial = drive_integ.unit_language(pair)
            (d / "decoy.sqlite3").write_bytes(b"")
            planted = [str(CODE / "to_scale.py"), str(CODE / "guard_ask.py"), str(d / "export.json")]
            save(d / "unit/job.json", dict(scope=SCOPE, semantics=made["semantics"], words=language["words"], inverse=language["inverse"], partial=partial, removed=[list(k) for s in pair for k in L.slots[s]], cases={u: dict(edges=x[0], query=x[2]) for u, x in cases.items()}, probes=planted, decoy=str(d / "decoy.sqlite3")))
            got = descendant(CODE / "guard_ask.py", d / "snapshot", d / "unit")
            T = L.table(pair, {pair.index(j): value})
            want = {u: L.solve(x[0], x[2], T)["answer"] for u, x in cases.items()}
            before = descendant(old, d / "unit")["answers"]                       # Seed's frozen file on the same unit
            n, m = sum(got["answers"][u] != want[u] for u in want), sum(before[u] != want[u] for u in want)
            clean = got["probes"] == [len(planted) + 3] * 2 and not (got["refused_during_import"] or got["attempts_while_answering"] or got["hidden_keys_visible"])
            note(f"slot {j} ({sort}), {kind} value: second process equals the native solver", n == 0 and clean and len(got["rules"]) == 1, f"{n} of {len(want)} differ; guard {got['probes']}; Seed's file: {m} differ")
            note(f"slot {j} ({sort}), {kind} value: Seed's file differs only without a mirrored key", (m > 0) == (sort == "no mirrored key"), f"{m} of {len(want)}")


def scale():
    """scale_step.py on copies of the smallest rung."""
    job, stores, log = load(FIX / "scale-job.json"), SCALE / "runs/measured/1000-1", SCALE / "runs/work/1000-1"
    def go(name, job=job, stores=stores):
        d = BOX / ("scale-" + name)
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        save(d / "job.json", job)
        p = descendant(CODE / "scale_step.py", d / "job.json", stores, log, d, 1000, fails=True)
        return p, load(d / "outcome.json")["problems"] if (d / "outcome.json").exists() else None
    def base(name, how):
        d = BOX / ("store-" + name)
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        for a in "BC":
            how(d / f"{a}.sqlite3")
        return d
    make = "import sys; sys.path.insert(0, sys.argv[1]); from adapter import World; World(sys.argv[2]).close()"
    def bare(p):
        subprocess.run([sys.executable, "-B", "-c", make, str(SCALE / "harness"), str(p)], stdin=subprocess.DEVNULL, check=True, env=ENV)
    for name, how, say in (("no-file", lambda p: None, "no Scale store"), ("zero-bytes", lambda p: p.write_bytes(b""), "no Scale store"), ("empty-schema", bare, "holds 0 records")):
        p, got = go(name, stores=base(name, how))
        note("Scale store replaced: " + name, p.returncode and got is None and say in p.stderr, p.stderr.strip()[-120:])
    p, got = go("no-goal", dict(job, goals={}))
    note("Scale without a goal", p.returncode and got is None, p.stderr.strip()[-120:])
    p, got = go("clean")
    note("Scale clean job has no problem", p.returncode == 0 and got == [], got if got is not None else p.stderr[-150:])
    def planted(name, change, expect):
        j = json.loads(json.dumps(job))
        j["branches"] = {"one support set": j["branches"]["one support set"]}
        change(j["branches"]["one support set"])
        p, got = go(name, j)
        note("Scale: " + name, any(expect in x for x in got or []), got if got is not None else p.stderr[-150:])
    planted("lost-withdrawal", lambda b: b[0].update(ops=[]), "a withdrawal without an event")
    planted("unauthorized-withdrawal", lambda b: b[0]["ops"][0].update(by="somebody-else"), "outcomes ['refused']")
    planted("withdrawal-of-another-lineage", lambda b: b[0]["ops"][0].update(lineage=b[0]["ops"][0]["lineage"] + "x"), "outcomes ['nothing withdrawn']")
    # A late copy with a higher revision but the withdrawn origin: the store itself must refuse it, and nothing may differ from the clean run.
    clean = load(BOX / "scale-clean/outcome.json")["branches"]["one support set"]["phases"]
    j = json.loads(json.dumps(job))
    j["branches"] = {"one support set": j["branches"]["one support set"]}
    j["branches"]["one support set"][1]["ops"][0]["key"][3] = 9
    p, got = go("late-copy-as-new-revision", j)
    now = load(BOX / "scale-late-copy-as-new-revision/outcome.json")["branches"]["one support set"]["phases"]
    late = [set(a["outcomes"]) for a in now[1]["arms"].values()]
    note("Scale: late-copy-as-new-revision is refused by the store (revoked)", len(late) == 2 and all(x == {"revoked"} for x in late), late)
    digests = lambda ps: [[p["tag"], {n: (a["digest"], a.get("native_digest_of_the_same_file")) for n, a in p["arms"].items()}] for p in ps]
    note("Scale: late-copy-as-new-revision leaves every digest as in the clean run", digests(now) == digests(clean), f"{len(now)} phases")
    note("Scale: late-copy-as-new-revision leaves every answer as in the clean run", [p["answers"] for p in now] == [p["answers"] for p in clean] and got == [], got)
    # The same content under a new origin: the store cannot know that it is a copy; this lane's check must flag it.
    def relabel(b):
        op = b[1]["ops"][0]
        op["key"][2], op["root"] = op["key"][2] + "-relabelled", "fam-relabelled"
    planted("late-copy-under-a-new-origin", relabel, "late copies after withdrawal 1: outcomes")
    x = load(BOX / "scale-late-copy-under-a-new-origin/outcome.json")["branches"]["one support set"]["phases"][1]
    print("the stores answered", {n: a["outcomes"] for n, a in x["arms"].items()}, "| answers as in the clean run:", x["answers"] == clean[1]["answers"], flush=True)


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "all"
    src = begin_("fixture")
    BOX.mkdir(parents=True, exist_ok=True)
    for k, f in dict(record=lambda: record(src), live=lambda: live(src), mirrors=lambda: mirrors([int(x) for x in sys.argv[2:]]), scale=scale).items():
        if kind in (k, "all"):
            f()
    old = {x["test"]: x for x in load(INTEG / "tests.json")["tests"]} if (INTEG / "tests.json").exists() and kind != "all" else {}
    old.pop("Scale: late-copy-as-new-revision", None)                      # replaced by three checks (CORRECTIONS 11)
    old |= {x["test"]: x for x in SEEN}
    save(INTEG / "tests.json", dict(label="mechanics on the hand-built fixture, not a result", passed=sum(x["passed"] for x in old.values()), total=len(old), code=digest({p.name: sha(p) for p in sorted(CODE.glob("*.py"))}), tests=list(old.values())))
    print(sum(x["passed"] for x in SEEN), "of", len(SEEN), "passed")
    sys.exit(not all(x["passed"] for x in SEEN))
