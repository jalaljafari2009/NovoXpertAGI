"""python -B test_coll.py [dev]      Planted faults and equalities. Scratch in coll/tmp/test only. With `dev` also the tests that need the scored development panel."""
from lane import *
import copy, os, shutil
import compare as kit
import exact, packet, procs, reference, scorer2
import drive_mech as M
T, done = LANE / "tmp/test", []


def ok(name, x):
    done.append([name, bool(x)])
    print("ok  " if x else "FAIL", name, flush=True)


def refuses(f, kinds=(SystemExit, ValueError, RuntimeError)):
    try:
        f()
    except kinds:
        return True
    return False


def random_sets(c, count=500):
    """The whole path reply -> packet -> store -> rule against the kit's resolve, on invented forecasts."""
    D, sc, rng_ = c.D, c.scopes[0], random.Random("p01/coll/test/random sets")
    c.D.stop()
    site = T / "R"
    W = [tuple(w) for w in c.reg["scopes"][sc]["worlds"]]
    names = c.reg["scopes"][sc]["coordinates"]
    who = procs.publisher(M.SALT, "D")
    uids = [f"{i:012x}" for i in range(6)]
    roots = {u: f"fam-cx-{u}" for u in uids}
    line = {u: procs.lineage("test", roots[u]) for u in uids}
    reg = dict(c.reg, origins={roots[u]: dict(publisher=who, lineage=line[u], revision=1, scope=sc) for u in uids})
    conf = load(T / "sites" / c.name / "D/config.json")
    donors = {u: dict(root=roots[u], edges=[], query=[0, 1], position=i, scope=sc, publisher=who, lineage=line[u]) for i, u in enumerate(uids)}
    procs.make_site(site, dict(conf, donors=donors, cases={}), reg, procs.key_of(M.SALT, "D"))
    n = procs.Proc("node.py", site)
    n("init"), n("close")
    shutil.copyfile(site / "store.sqlite3", T / "R0.sqlite3")
    shutil.copyfile(site / "state.json", T / "R0.json")
    bad = found = empty = refs = 0
    for _ in range(count):
        procs.swap(T / "R0.sqlite3", site / "store.sqlite3"), procs.swap(T / "R0.json", site / "state.json")
        n("open")
        got = []
        for u in rng_.sample(uids, rng_.randint(2, 5)):
            style, noise = rng_.choice(("first", "second", "both", "any")), rng_.random() * .3
            name = {v: rng_.choice(("p", "q", "r")) for v in ("x", "y", "z")}
            terms = [None if rng_.random() < noise else rng_.choice("pqr") if style == "any" else name[w[0]] if style == "first" else name[w[1]] if style == "second" else "pqr"[("xyz".index(w[0]) + "xyz".index(w[1])) % 3] for w in W]
            traces = [sorted(rng_.sample([0, 1], rng_.randint(0, 2))) if rng_.random() < noise else dict(first=[0], second=[1], both=[0, 1], any=[0, 1])[style] for _ in W]
            true = 4 if rng_.random() < .8 else rng_.randrange(9)
            got.append((policy.Prediction(u, roots[u], tuple(terms), tuple(map(frozenset, traces))), None if rng_.random() < .1 else terms[true]))
        lost = False
        for p, reply in got:
            n("plant_cast", uid=p.uid, terms=p.terms, traces=[sorted(t) for t in p.traces])
            lost |= n("observe", uid=p.uid, reply=reply, valid_until=9, own=True)["status"] == "no world fits the reply"
        z = policy.resolve(tuple(W), [policy.Receipt(p, r, "m", frozenset({"gen:one"})) for p, r in got])
        have = n("view")[sc]["candidate"]
        bad += {names[j]: v for j, v in z["candidate"].items()} != have
        found, empty = found + bool(have), empty + (not z["alive"])
        n("close")
    n.stop()
    ok(f"rules equal policy.resolve on {count} random receipt sets ({found} with a rule, {empty} in conflict)", bad == 0 and found > count // 10 and empty > 0)


def packets(c):
    good = c.packets["r1.1"][2]
    ok("a genuine packet passes", packet.problem(good) is None and packet.genuine(good, procs.key_of(M.SALT, "A")))
    odd = dict(extra=dict(good, note="x"), missing={k: v for k, v in good.items() if k != "root"}, path=dict(good, mechanism="<local>"), code=dict(good, evidence="import os"), text=dict(good, publisher="a person"), oversize=dict(good, ancestry=["gen:" + "a" * 40] * 200), label=dict(good, votes={**good["votes"], "answer": [1]}), boolean=dict(good, revision=True), unsorted=dict(good, compatible=good["compatible"][::-1] + [0]), empty=dict(good, compatible=[], votes={}), schema=dict(good, schema="novoxpert.lesson/2"), copy_of_another=dict(good, lineage=packet.copy_name("fam-cx-000000000000", "1")))
    ok("every malformed packet is refused: " + ", ".join(odd), all(packet.problem(p) for p in odd.values()))
    out, d = c.home / "X/outbox", c.home / "D/inbox"
    for k, p in odd.items():
        (out / f"odd-{k}.json").write_text(json.dumps(p), encoding="utf-8")
    ok("the courier carries none of them", all("refused" in c.courier("carry", source="X", name=f"odd-{k}.json", target="D") for k in odd))
    fresh(c)
    for k, p in odd.items():
        (d / f"odd-{k}.json").write_text(json.dumps(p), encoding="utf-8")
    ok("D refuses them again without the courier", all(c.D("receive", name=f"odd-{k}.json")["status"].startswith("rejected") for k in odd) and not any(s["live"] for s in c.D("view").values()))
    for name, want in (("forged", "rejected: issuer"), ("altered", "rejected: issuer"), ("unknown-publisher", "rejected: issuer"), ("unknown-scope", "rejected: scope"), ("other-scope", "rejected: scope"), ("unknown-origin", "held: unknown origin")):
        s, f, _ = c.packets[name]
        c.courier("carry", source=s, name=f, target="D")
        got = c.D("receive", name=f)["status"]
        ok(f"{name} -> {got}", got == want)


def fresh(c):
    c.D("close")
    procs.swap(c.home / "D-empty.sqlite3", c.home / "D/store.sqlite3"), procs.swap(c.home / "D-empty.json", c.home / "D/state.json")
    c.D("open")


def give(c, *names):
    for n in names:
        s, f, _ = c.packets[n]
        c.courier("carry", source=s, name=f, target="D")
        c.D("receive", name=f)


def store(c):
    fresh(c)
    give(c, "r1.1", "r2.1", "r3.1", "r4.1")
    was = c.D("serve")
    ok("cached answers are shown while their evidence stands", len(c.D("advice")["answers"]) > 0)
    c.D("plant", answers={"t0": "x"})
    a = c.D("advice")
    ok("a planted answer with foreign evidence is refused and counted", a["refused_as_stale"] == 1)
    give(c, "r1 gone")
    a = c.D("advice")
    ok("after a withdrawal no cached answer is used", not a["answers"])
    ok("a version set with two values is never narrowed", (fresh(c), give(c, "a1.1", "a2.1"), not c.D("view")[c.scopes[0]]["candidate"])[-1])
    probe = c.D("probe", paths=[str(c.home / "A/config.json"), "<local>"], bases=[str(c.home / "A/store.sqlite3")])
    ok(f"another site's store, a foreign file, a socket and a program are refused {probe}", probe[0] == probe[1] == probe[2] == 5)
    ok("positive control: the own files open", refuses(lambda: c.D("probe", paths=[str(c.home / "D/config.json")], bases=[])) is False and c.D("probe", paths=[str(c.home / "D/config.json")], bases=[])[0] == 2)


def harness(c):
    """The mechanics test itself must notice faults."""
    script = [("deliver", f"{r}.1") for r in M.EVENTS]
    ok("a clean run passes", not c.run("clean", 0, script)["failures"])
    keep = c.reg
    c.reg = copy.deepcopy(keep)
    del c.reg["origins"][c.x["donors"]["r2"]["root"]]
    ok("a wrong expectation is noticed", any("state" in f for f in c.run("clean", 0, script)["failures"]))
    c.reg = keep
    solved, c.solved = c.solved, {}
    real_ = c.answers
    c.answers = lambda v: {**real_(v), "t3": "planted"}
    ok("one flipped expected answer is noticed", any("answers" in f for f in c.run("clean", 0, script)["failures"]))
    c.answers, c.solved = real_, solved
    out = T / "gate"
    (out / "rows").mkdir(parents=True)
    (out / "case-a.json").write_text(json.dumps(dict(case="a", leaks=[], guard=[1, 1, 1], senders={})), encoding="utf-8")
    row = json.dumps(dict(schedule="s", failures=[], final="f", deliveries=1, bytes=1)) + "\n"
    for i in range(len(M.TYPES)):
        (out / f"rows/a.{i:02d}.jsonl").write_text(row * 100, encoding="utf-8")
    ok("a full gate passes", M.summary(out)["passed"])
    (out / "rows/a.03.jsonl").write_text(row * 99, encoding="utf-8")
    ok("99 orders in one cell fail the gate", not M.summary(out)["passed"])
    (out / "rows/a.03.jsonl").unlink()
    ok("a cell without a run fails the gate", not M.summary(out)["passed"])


def scoring():
    r, slots = random.Random(3), {f"B{i:02d}": tuple(p) for i, p in enumerate(load(LIB / "ALLOCATION.json")["lanes"]["coll"]["main"])}
    table = [dict(block=b, case=f"{b}-{i}", gold=(g := r.choice("xyz") if i < 72 else None), control=r.choice([g, None, "x"]), candidate=r.choice([g, None, "y"])) for b in slots for i in range(96)]
    from score_coll import three
    x = three(table, slots, 96)
    ok("three scorers agree on a random table", True)
    i = next(i for i, t in enumerate(table) if t["gold"] and t["candidate"] == t["gold"])
    flip = [dict(t, candidate="planted") if j == i else t for j, t in enumerate(table)]
    y = three(flip, slots, 96)
    ok("one flipped answer changes the sum by two in every scorer", x["net"] - y["net"] == 2)
    ok("a missing row is refused", refuses(lambda: three(table[1:], slots, 96)))


def dev():
    import drive_coll as R
    d = R.Desk("dev")
    tc = R.Teacher(d)
    asked = {u for e in d.eps for p in R.locked(d, e["episode"])["plans"].values() for x in p.values() for u in (x["a"], x["b"])}
    ok("a question outside the lock gets no reply", refuses(lambda: tc(next(u for u in d.eps[0]["order"] if u not in asked))))
    fake = R.Desk("dev")
    fake.folder = T / "lock"
    (fake.folder / "locked").mkdir(parents=True)
    n = d.eps[0]["episode"]
    x = load(d.folder / "locked" / f"{n}.json")
    x["plans"]["shared"]["split"]["a"] = "0" * 12
    save(fake.folder / "locked" / f"{n}.json", x)
    ok("a changed lock is noticed", refuses(lambda: R.locked(fake, n)))


def main():
    bind("p01/coll/dev", LANE)
    shutil.rmtree(T, ignore_errors=True)
    T.mkdir(parents=True)
    name, x = next(M.invented())
    c = M.Case(T / "sites" / name, name, x)
    try:
        packets(c), store(c), harness(c), scoring()
        random_sets(c)
    finally:
        c.courier.stop()
    if sys.argv[1:] == ["dev"]:
        dev()
    save(LANE / "logs/tests.json", dict(passed=sum(x for _, x in done), of=len(done), tests=done))
    print(sum(x for _, x in done), "of", len(done))


main()
