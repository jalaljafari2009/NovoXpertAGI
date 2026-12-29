"""python -B test_lib.py [fast]      Checks of the shared library, with planted faults. Scratch only in lib/tmp/test. `fast` leaves out the model and the generators."""
import subprocess
from base import *
T = LIB / "tmp/test"
DEV = Path("<local>")
SEALED = Path("<local>")
done = []


def refuses(f, kinds=(SystemExit, ValueError, TypeError)):
    try:
        f()
    except kinds:
        return True
    return False


def ok(name, x):
    done.append((name, bool(x)))
    print("ok  " if x else "FAIL", name, flush=True)


def descendant(*a, **k):
    return subprocess.run([sys.executable, "-B", *map(str, a)], stdin=subprocess.DEVNULL, capture_output=True, text=True, **k)


def main(fast):
    import shutil
    ok("no hash order before bind", refuses(lambda: tie("x")))
    core17.SALT = "brain-019"
    was = tie("x")
    bind("p01/lib-test", LIB / "tmp")
    ok("the lane salt changes hash orders", tie("x") != was and core17.SALT == "p01/lib-test")
    ok("a second salt is refused", refuses(lambda: bind("p01/other", LIB / "tmp")))
    ok("a folder outside is refused", refuses(lambda: bind("p01/lib-test", "<local>")))
    ok("run copy equals the original", all(sha(p) == sha(LIB / "run19" / p.name) for p in Path("<local>").glob("*.py")))
    shutil.rmtree(T, ignore_errors=True)
    T.mkdir(parents=True)

    from allocate import allocate
    A = load(LIB / "ALLOCATION.json")
    ok("allocation", A == allocate() and all(len(v["main"]) == 24 and len(v["dev"]) == 6 and not {tuple(p) for p in v["main"]} & {tuple(p) for p in v["dev"]} and max(v["uses"].values()) <= 6 for v in A["lanes"].values()))

    # scoring
    import compare as kit
    import exact
    from fractions import Fraction
    r, table = random.Random(1), []
    slots = {f"B{i:02d}": tuple(p) for i, p in enumerate(A["lanes"]["seed"]["main"])}
    for b in slots:
        for i in range(96):
            g = r.choice(["x", "y", "z"]) if i < 72 else None
            table.append(dict(block=b, case=f"{b}-{i}", gold=g, control=r.choice([g, None, None, "x"]), candidate=r.choice([g, g, None, "y"])))
    k, e = kit.compare(table, 24, 96), exact.compare(table, slots, 96, 24)
    s = e["study"]
    ok("exact equals the kit", abs(k["delta"] - s["mean"]) < 1e-12 and all(abs(a - b) < 1e-12 for a, b in zip(k["cluster_interval95"], s["interval95"])) and abs(k["leave_best_out"] - s["leave_best_block_out"]) < 1e-12 and [k["positive_blocks"], k["negative_blocks"]] == [s["positive"], s["negative"]] and dict(k["moves"]) == e["moves"] and all(k["control"][g] == e["control"][g] for g in exact.GRADES))
    r.shuffle(table)
    ok("order of rows does not matter", exact.compare(table, slots, 96, 24)["study"] == s)
    ok("a missing row is refused", refuses(lambda: exact.compare(table[1:], slots, 96, 24)))
    ok("a repeated row is refused", refuses(lambda: exact.compare(table + table[:1], slots, 96, 24)))
    ok("one constant effect", (c := exact.study({b: Fraction(1, 32) for b in slots}, slots))["mean"] == Fraction(1, 32) == c["slot_interval95"][0] == c["slot_interval95"][1] == c["leave_one_slot_out_least"])
    ok("no variance gives no power", exact.power([3] * 6, .03, 96) is None and 0 < exact.power([0, 3, -3, 6, 0, 9], .03, 96) <= 1)

    # forecasts, gates
    import coupling, forecasts, policy
    locked, eps, reg, stories = load(DEV / "locked-21101-B.json")["episodes"], {x["episode"]: x for x in load(DEV / "episodes.json")}, load(DEV / "registry.json"), view_of(DEV)
    same, gates, rng_ = [], [], random.Random(2)
    for n, x in locked.items():
        if "/" in n:
            continue
        ids = sorted(x["seen"]["standard"])
        d = forecasts.desk(eps[n], stories, reg, ids)
        same.append(d["standard"] == x["seen"]["standard"] and d["worlds"] == x["seen"]["worlds"])
        W, P = tuple(map(tuple, d["worlds"])), {u: forecasts.to_policy(p) for u, p in d["standard"].items()}
        for _ in range(60):
            a, b = rng_.sample(ids, 2)
            got = [(u, rng_.choice([t for t in P[u].terms if t] or [None])) for u in (a, b)]
            z = policy.resolve(W, [policy.Receipt(P[u], t, "m", frozenset({"one"})) for u, t in got])
            g = gate(W, [(Donor(u, reg[u], P[u].terms, P[u].traces), t) for u, t in got if t])
            gates.append(z["candidate"] == g[0] and set(z["alive"]) == set(g[2]) and not z["corroborated"])
    ok(f"forecasts equal the 01.9 lock ({len(same)} episodes)", all(same) and same)
    ok(f"kit gate equals the project gate ({len(gates)} pairs)", all(gates))

    # oracle
    import oracle
    o = oracle.Oracle(SEALED, DEV)
    gold = load(SEALED / "gold.json")["stories"]
    ok("raw replies to standard questions are the reference answers", all(o.raw_reply(u) == gold[u]["answer"] for u in o.answers))

    # store and guarded asking
    import storeio
    jobs = load(DEV / "jobs.json")
    items = {i["id"]: i for i in load(DEV / "items.json")}
    n, j = next((n, j) for n, j in jobs.items() if len(storeio.D.view(tuple(map(tuple, j["worlds"])), storeio.D.obs_of(j, [dict(question=q, root=j["register"][q], mode="TERM", value=t, role="receipt") for q, t in j["receipts"]]))["lesson"]) == 2)
    job = dict(scope="kinship_text/p01-lib-test", slots=j["slots"], worlds=j["worlds"], receipts=j["receipts"], register=j["register"], forecasts=j["forecasts"], expected={})
    (T / "world").mkdir()
    save(T / "jobs.json", {"one": job})
    def step(*a):
        p = descendant(LIB / "storeio.py", a[0], T / "jobs.json", T / "world", *a[1:])
        return json.loads(p.stdout.splitlines()[-1])["one"] if p.returncode == 0 else p.stderr
    one = step("learn")
    ok("learn: nothing served before the gate, two values after", one["served_before_gate"] == {} and len(one["after"]["served"]) == 2)
    ok("a second learn on the same file is refused", "exists already" in step("learn"))
    ok("a copy under another name is one family", len(step("copy")["after"]["active"]) == 2)
    ok("rebuild", step("rebuild")["same"])
    shutil.copyfile(T / "world/one.sqlite3", T / "keep.sqlite3")
    unit = T / "unit"
    unit.mkdir()
    pair, ep = j["pair"], j["episode"].split("/")[0]
    cases = {s["id"]: dict(zip(("edges", "query"), stories(s["id"])[:2])) for s in load(DEV / "siblings.json") if s["episode"] == ep}
    body = dict(scope=job["scope"], slots=job["slots"], pair=pair, language=dict(words={w: list(x) for w, x in L.words.items()}, inverse=L.inverse, slots=[["+".join(k) for k in s] for s in L.slots]), partial={"+".join(k): v for k, v in L.partial(pair).items()}, cases=cases, probes=[str(SEALED / "gold.json"), str(DEV / "jobs.json")], decoy=str(T / "keep.sqlite3"))
    def ask(b):
        (unit / "job.json").write_text(json.dumps(b), encoding="utf-8")
        shutil.copyfile(T / "world/one.sqlite3", unit / "world.sqlite3")
        p = descendant(LIB / "ask.py", unit, cwd=unit)
        return json.loads(p.stdout.splitlines()[-1]) if p.returncode == 0 else dict(error=p.stderr[-600:])
    from tables import read_tables
    table = read_tables(DEV, "21101")
    a = ask(body)
    ok("asking equals the table", a.get("rules") == key({int(k): v for k, v in one["after"]["served"].items()}) and a["answers"] == {u: x["B"] for u, x in table[ep, a["rules"]].items()} or print(a))
    ok("all planted reads refused, none while answering", a["probes"] == [5, 5] and not a["attempts_while_answering"] and not a["refused_during_import"] and not a["hidden_keys_visible"] and not a["full_table_present"])
    more = ask(dict(body, probes=body["probes"] + [str(SEALED / "answers.json")]))
    ok("one more planted path raises the counter by one", more["probes"] == [6, 6] and more["answers"] == a["answers"])
    leak = ask(dict(body, probes=[str(unit / "job.json")]))
    ok("positive control: a permitted read is not counted as refused", leak["probes"] == [3, 4])
    w = step("withdraw", "0")
    ok("withdrawal: stale view is not served, candidate falls", w["before_pass"] == {} and w["after"]["served"] == {} and len(w["after"]["active"]) == 1)
    z = step("late", "0")
    ok("late copies do not revive", z["delivered"] == ["withdrawn", "revoked"] and z["after"]["served"] == {})
    ok("rebuild after withdrawal", step("rebuild", "0")["same"])
    ok("asking after withdrawal equals no lesson", (b := ask(body))["rules"] == "" and b["answers"] == {u: x["B"] for u, x in table[ep, ""].items()})
    ok("a relative or missing store path fails", refuses(lambda: storeio.world("x.sqlite3")) and refuses(lambda: storeio.world(T / "none.sqlite3")) and not (T / "none.sqlite3").exists())

    # ready records
    import ready
    ready.P01, keep = T, ready.P01
    rec = ready.publish("integ", "r1", "seed", "x", T / "jobs.json", [T / "jobs.json"])
    path = T / "incoming/integ" / (rec["file"] + ".ready.json")
    good = ready.verify(path, "r1") == T / "incoming/integ" / rec["file"]
    (T / "incoming/integ" / rec["file"]).write_bytes(b"changed")
    ok("ready record: verified, wrong run and changed payload refused", good and refuses(lambda: ready.verify(path, "r2")) and refuses(lambda: ready.verify(path, "r1")))
    ready.P01 = keep

    # admission, on a lock of its own
    import heavy
    code = "import sys,time,json; sys.path.insert(0,sys.argv[1]); import heavy; from pathlib import Path; T=Path(sys.argv[2]); heavy.LOCK,heavy.PAUSE,heavy.LOG=T/'L',T/'P',T/'log'\nwith heavy.slot(sys.argv[3]):\n    a=time.time()\n    time.sleep(float(sys.argv[4]))\n    print(json.dumps([a,time.time()]))\n    if len(sys.argv)>5: __import__('os')._exit(3)"
    (T / "h.py").write_text(code)
    ps = [subprocess.Popen([sys.executable, "-B", str(T / "h.py"), str(LIB), str(T), n, "2"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True) for n in "abc"]
    spans = sorted(json.loads(p.communicate()[0]) for p in ps)
    ok("three processes never overlap", all(x[1] <= y[0] for x, y in zip(spans, spans[1:])) and not (T / "L").exists())
    descendant(T / "h.py", LIB, T, "dies", "0", "die")
    held = (T / "L").exists()
    after = descendant(T / "h.py", LIB, T, "next", "0")
    ok("a lock of a dead process is taken over and logged", held and after.returncode == 0 and "dead process taken over" in (T / "log").read_text())
    ok("a live owner is not robbed", not heavy._abandoned(dict(pid=__import__("os").getpid(), started=heavy.start_time(__import__("os").getpid()))) and heavy._abandoned(dict(pid=__import__("os").getpid(), started=5)))

    if not fast:
        with heavy.slot("lib tests"):
            slow()
    bad = [n for n, x in done if not x]
    save(LIB / "TESTS.json", dict(tests=len(done), failed=bad, mode="fast" if fast else "full", names=[n for n, _ in done]))
    print(len(done), "tests, failed", bad)
    raise SystemExit(1 if bad else 0)


def slow():
    import gen, reader
    pairs = load(LIB / "ALLOCATION.json")["lanes"]["seed"]["dev"]
    out = lambda n: (T / "gen/a" / n, T / "gen/a" / (n + "-sealed"))
    def look(n, want):
        f, s = out(n)
        items, gold, ev, eps = {i["id"]: i for i in load(f / "items.json")}, load(s / "gold.json"), load(s / "events.json"), load(f / "episodes.json")
        good = len(items) == want and set(items) == set(gold["stories"]) and all(len(e["order"]) == len(set(e["order"])) for e in eps if "order" in e)
        for u, x in ev.items():
            i, people = items[u], {p["id"]: p for p in x["people"]}
            good &= all(people[b]["sex"] == i["genders"][i["people"][int(a)]] for a, b in x["where"].items()) and len(x["where"]) == gold["stories"][u]["k"] + 1
            for a, b, w in gold["stories"][u]["edges"]:
                if str(a) in x["where"] and str(b) in x["where"] and K.LEXICON[w][0] in ("KINTYPE", "descendant", "KINTYPE"):
                    p, q = people[x["where"][str(a)]], people[x["where"][str(b)]]
                    good &= {"KINTYPE": q["id"] in p["parents"], "descendant": p["id"] in q["parents"], "KINTYPE": q["id"] in p["partners"]}[K.LEXICON[w][0]]
        good &= all(gold["truth"][e["episode"]] == [RULES[L.slots[z][0]] for z in e["pair"]] for e in eps if e.get("pair"))
        return good, eps, gold
    gen.stream_panel(*out("stream"), pairs[:2], "fam-t-", donors=6, siblings=8, each=2)
    good, eps, gold = look("stream", 4 * 14)
    ok("stream panel: sizes, events, truth in every menu", good and all(t in d for e in eps for t, d in zip(gold["truth"][e["episode"]], e["domains"])) and [e["twin"] for e in eps] == ["S00", "S00", "S01", "S01"])
    ok("unsupported share", sum(g["answer"] is None for g in gold["stories"].values()) == 4 * 2)
    gen.stream_panel(*out("oom"), pairs[:1], "fam-t-", donors=4, siblings=4, each=1, out_of_menu=True)
    good, eps, gold = look("oom", 8)
    ok("out of menu: three wrong values per slot", good and all(t not in d and len(set(d)) == 3 for e in eps for t, d in zip(gold["truth"][e["episode"]], e["domains"])))
    gen.target_panel(*out("targets"), "fam-t-", 12)
    ok("targets only", look("targets", 12)[0])
    gen.collective_panel(*out("coll"), pairs[:1], "fam-t-", each=1, siblings=4)
    good, eps, _ = look("coll", 52)
    ok("collective panel deals 8 donors to each site", good and all(len(v) == 8 for v in eps[0]["sites"].values()) and sorted(sum(eps[0]["sites"].values(), [])) == sorted(eps[0]["shared"]) and len(eps[0]["local"]) == 24)
    gen.collective_panel(*out("comp"), pairs[:1], "fam-t-", each=1, siblings=4, complementary=True)
    _, eps, gold = look("comp", 52)
    tag = lambda u, e: str(e["pair"][1]) in gold["stories"][u]["tag"][6:].split(",")
    ok("complementary: no local donor uses the second slot, two shared ones do", eps and all(not any(tag(u, e) for u in e["local"]) and sum(tag(u, e) for u in e["shared"]) >= 2 for e in eps))
    gen.challenge_panel(*out("chal"), pairs[:1], "fam-t-", siblings=4)
    f, s = out("chal")
    eps = load(f / "episodes.json")
    ok("challenge panel: disjoint stories, one episode per kind or a logged reason", len({u for e in eps for u in (e["prior"], *e["menu"], *e["unscreened"], *e["stress"])}) == sum(1 + len(e["menu"]) + len(e["unscreened"]) + len(e["stress"]) for e in eps) and sum(x["kind"] != "stress" for x in load(s / "search.json")["log"]) == 3)
    print("   ", [(e["kind"], len(e["stress"])) for e in eps], load(s / "search.json")["log"])
    gen.observed_panel(*out("obs"), "fam-t-", count=20, block=10)
    R = rows(out("obs")[1] / "observed.jsonl")
    ok("observed stream keeps disagreements and stories without a relation", len(R) == 20 and any(x["standard"]["tree"] is None for x in R))
    a, b = (Path(x) for x in (T / "read-a", T / "read-b"))
    first = load(DEV / "items.json")[:7]
    for p in (a, b):
        save(p / "items.json", first)
    reader.read(a, "21101", 3)
    was = rows(DEV / "panel-21101.jsonl")[:7]
    strip = lambda rs: [{k: v for k, v in r.items() if k != "seconds"} for r in rs]
    ok("reading in shards equals the 01.9 reading", strip(rows(a / "panel-21101.jsonl")) == strip(was))
    R = (a / "panel-21101.jsonl").read_text(encoding="utf-8")
    (b / "panel-21101.jsonl").write_text(R[:len(R) // 2], encoding="utf-8", newline="\n")
    reader.read(b, "21101", 3)
    ok("reading resumes after a cut line", strip(rows(b / "panel-21101.jsonl")) == strip(was))


if __name__ == "__main__":
    main(sys.argv[1:] == ["fast"])
