"""Planted faults of the lane on copies of the development panel (or of the panel named). python -B test_seed.py [SPLIT]      Scratch in seed/tmp/test."""
import copy, shutil, subprocess
from lane import *
import exact
from compare import compare as kit_compare
T, done = LANE / "tmp/test", []


def ok(name, x):
    done.append((name, bool(x)))
    print("ok  " if x else "FAIL", name, flush=True)


def refuses(f, kinds=(SystemExit, ValueError, PermissionError)):
    try:
        f()
    except kinds:
        return True
    return False


def main(split="dev"):
    s = begin(split)
    folder, sealed, route = s["folder"], s["sealed"], PRIMARY
    shutil.rmtree(T, ignore_errors=True)
    T.mkdir(parents=True)
    from gate_seed import candidates
    from lock_seed import plans
    from oracle import Oracle
    from recheck_seed import again
    from reply_seed import Desk
    from score_seed import Scored, served
    from tables import read_tables
    lock, O = load(folder / f"locked-{route}.json"), Oracle(sealed, folder)
    D = Desk(lock, O)
    name = sorted(lock["episodes"])[0]
    x = lock["episodes"][name]
    out = next(u for u in x["order"] if u not in (x["plans"]["pair"]["a"], x["plans"]["pair"]["b"]))
    ok("1 an unlocked question is refused, a locked one answered", refuses(lambda: D.ask(name, "pair", out)) and D.run(name, "pair"))
    bad = copy.deepcopy(lock)
    p = bad["episodes"][name]["standard"][x["order"][0]]
    p[2][0] = "changed" if p[2][0] != "changed" else None
    ok("2 a changed forecast is found by the digest", refuses(lambda: Desk(bad, O)))
    n = 0
    for e, y in lock["episodes"].items():
        got, _ = again(e, y, swap=True)
        n += any(got[a] != (y["plans"][a]["a"], y["plans"][a]["b"]) for a in CHOSEN)
    same = all(again(e, y)[0][a] == (y["plans"][a]["a"], y["plans"][a]["b"]) for e, y in lock["episodes"].items() for a in (*CHOSEN, *CONTROLS))
    ok("3 swapped pools are reported, the right ones agree", n == len(lock["episodes"]) and same)
    P, W, (one, two) = predictions(x["standard"]), tuple(map(tuple, x["worlds"])), pools(x["order"])
    twin = policy.Prediction(P[two[0]].uid, P[one[0]].root, P[two[0]].terms, P[two[0]].traces)
    ok("4 one family in both pools is refused", refuses(lambda: policy.choose(W, [P[u] for u in one], [twin] + [P[u] for u in two[1:]], "pair", "x")))

    # 5: the guard counter
    from store_seed import ENV, LIB
    job = load(folder / "store/jobs.json")
    j_name = next(k for k in sorted(job) if k.endswith(".pair"))
    j, stories = job[j_name], view_of(folder, route)
    cases = {i["id"]: dict(zip(("edges", "query"), stories(i["id"])[:2])) for i in load(folder / "siblings.json") if i["episode"] == j["episode"]}
    (T / "decoy.sqlite3").write_bytes(b"")
    def ask(probes, tag):
        u = T / tag
        u.mkdir()
        body = dict(scope=j["scope"], slots=j["slots"], pair=j["pair"], language=dict(words={w: list(v) for w, v in L.words.items()}, inverse=L.inverse, slots=[["+".join(k) for k in z] for z in L.slots]), partial={"+".join(k): v for k, v in L.partial(j["pair"]).items()}, cases=cases, probes=[str(p) for p in probes], decoy=str(T / "decoy.sqlite3"))
        (u / "job.json").write_text(json.dumps(body), encoding="utf-8")
        shutil.copyfile(folder / "store/world" / (j_name + ".sqlite3"), u / "world.sqlite3")
        r = subprocess.run([sys.executable, "-B", str(LIB / "ask.py"), str(u)], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV, cwd=u)
        return json.loads(r.stdout.splitlines()[-1])
    a, b = ask([folder / "items.json"], "a"), ask([folder / "items.json", sealed / "gold.json"], "b")
    ok("5 one more planted path raises the refused count by one, answers equal", b["probes"][0] == a["probes"][0] + 1 == b["probes"][1] and a["answers"] == b["answers"])

    # 6 to 8: scoring
    S = Scored(folder, sealed, route, served(folder, route))
    R = S.paired("split", "pair")
    nb = len(S.slots)
    base = exact.compare(R, S.slots, 96, nb)
    changed = copy.deepcopy(R)
    i = next(i for i, r in enumerate(changed) if exact.grade(r["gold"], r["candidate"]) == "right")
    changed[i]["candidate"] = None
    c2, k2 = exact.compare(changed, S.slots, 96, nb), kit_compare(changed, nb, 96)
    try:
        import scorer2
        second = getattr(scorer2, "compare", None)
    except ImportError:
        second = None
    table = S.answers(changed[i]["case"] and S.stories[changed[i]["case"]]["episode"], S.serve[S.stories[changed[i]["case"]]["episode"], "pair"])
    ok("6 one flipped answer: found against the table, both scorers move by one point", table[changed[i]["case"]] != changed[i]["candidate"] and c2["net"] == base["net"] - 1 and round(k2["delta"] * 96 * nb) == c2["net"])
    ok("7 a missing row is refused by the kit and by exact", refuses(lambda: kit_compare(R[1:], nb, 96)) and refuses(lambda: exact.compare(R[1:], S.slots, 96, nb)))
    mixed = R[:]
    random.Random(3).shuffle(mixed)
    ok("8 other orders give identical integers and intervals", all(exact.compare(z, S.slots, 96, nb)["study"] == base["study"] for z in (R[::-1], mixed)))

    # 9: other numbers of parts, from regenerated intermediate files
    import tables as tab
    got = []
    for n in (4, 5):
        g = T / f"parts{n}"
        g.mkdir()
        for f in ("items.json", "episodes.json", "siblings.json", "registry.json", "panel-21101.jsonl"):
            shutil.copyfile(folder / f, g / f)
        for k in range(n):
            tab.tables(g, "21101", k, n)
        eps, body = load(g / "episodes.json"), {}
        import forecasts
        st, reg = view_of(g, route), load(g / "registry.json")
        for k in range(n):
            for ep in eps[k::n]:
                F = forecasts.desk(ep, st, reg, ep["order"])
                pl, dig = plans(ep["episode"], tuple(map(tuple, F["worlds"])), predictions(F["standard"]), ep["order"], F, ep)
                body[ep["episode"]] = dict(pair=ep["pair"], twin=ep["twin"], order=ep["order"], worlds=F["worlds"], standard=F["standard"], plans=pl, matrix_digest=dig)
        l2 = dict(episodes=json.loads(json.dumps(body)))
        l2["digest"] = digest(l2["episodes"])
        rec = [dict(episode=e, arm=arm, step=q, uid=u, reply=t) for d in [Desk(l2, O)] for e in sorted(d.lock) for arm in ARMS[1:] for q, (u, t) in enumerate(d.run(e, arm))]
        write_rows(g / f"candidates-{route}.jsonl", candidates(l2, rec))
        S2 = Scored(g, sealed, route, served(g, route))
        got.append((l2["digest"], digest(sorted(map(json.dumps, [[*k, v] for k, v in read_tables(g, "21101").items()]))), exact.text(exact.compare(S2.paired("split", "pair"), S2.slots, 96, nb))))
    ok("9 replay with 4 and with 5 parts is identical and equals the run", got[0] == got[1] and got[0][0] == lock["digest"] and got[0][2] == exact.text(base))

    # 10, 11: store
    o = load(folder / "store/outcome.json")
    alone = resolve(W, P, D.run(name, "pair")[:1])
    ok("10 a receipt under a second name stays one family; one family gives no candidate", all(len(z["after"]["active"]) == len(o["learn"][q]["after"]["active"]) for q, z in o["copy"].items()) and alone["candidate"] == {})
    ok("11 after a withdrawal and before the next pass nothing stale is served", all(z["before_pass"] == {} for k in ("withdraw0", "withdraw1") for z in o[k].values()) and any(o["learn"][q]["after"]["candidate"] for q in o["learn"]))
    here = tie("x")
    core17.SALT = "brain-019"
    there = tie("x")
    core17.SALT = STATE["salt"]
    ok("12 the lane salt changes the hash order", here != there)
    shutil.rmtree(T, ignore_errors=True)
    failed = [n for n, x in done if not x]
    save(LANE / f"TESTS-{split}.json", dict(tests=len(done), failed=failed, names=[n for n, _ in done]))
    print(len(done), "tests, failed", failed)
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    import heavy
    with heavy.slot("seed: tests"):
        main(*sys.argv[1:])
