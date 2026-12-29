"""Three store jobs per clean and mixed lesson with two probes: shared false world (k, k), diverse (k, 0), truthful (0, 0). python -B store_v110.py dev2|main [LESSONS]
k is the hash-first false world that changes policy W. Simulated replies. Every step and every asking job is a fresh process; answers are checked against the tables."""
from lane110 import *
import heavy, os, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from channel_v110 import lessons
from coupling import agree
from exact import grade
from tables import read_tables
from tree19 import donor, make_case, serve
ENV = {x: os.environ[x] for x in ("PATH", "SYSTEMROOT", "WINDIR") if x in os.environ} | dict(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", TEMP=str(LANE / "tmp"), TMP=str(LANE / "tmp"))


def process(script, *args, cwd=None):
    p = subprocess.run([sys.executable, "-B", str(CODE / script), *map(str, args)], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV, cwd=cwd)
    if p.returncode:
        raise SystemExit(f"{script} {args[0]} failed\n" + p.stderr[-2500:])
    return json.loads(p.stdout.splitlines()[-1])


def make_jobs(split, most=None):
    s = SPLITS[split]
    reg, C = load(s["folder"] / "registry.json"), defaultdict(dict)
    for r in rows(s["folder"] / f"cells-{ROUTE}.jsonl"):
        if r["menu"] == "standard" and r["arm"] == "A+B":
            C[r["episode"]][tuple(r["index"])] = r
    jobs, absent = {}, []
    for p, x, said in lessons(split):
        uids = x.z["checks"]["standard"]["probes"]
        if p["kind"] == "double-fault":
            continue
        able = [k for k in range(1, 9) if C[p["episode"]][k, k]["rules"]["W"] != x.lesson] if len(uids) == 2 else []
        k = min(able, key=lambda k: tie("store world", p["episode"], k)) if able else None
        for name, ij in (("shared", (k, k)), ("diverse", (k, 0)), ("truthful", (0, 0))):
            if len(uids) < 2 or None in ij:
                absent.append(dict(episode=p["episode"], job=name, reason="fewer than two probes" if len(uids) < 2 else "no false world changes W"))
                continue
            raw = {u: {"A": said[u]["A"][ij[0]], "B": said[u]["B"][ij[1]]} for u in uids}
            used = [u for u, _ in x.z["receipts"]] + uids
            jobs[f"{p['episode']}.{name}"] = dict(scope="kinship_text/p01-v110", episode=p["episode"], block=p["block"], kind=p["kind"], snapshot=p["lesson"], index=list(ij), pair=p["pair"], slots=[list(L.slots[j][0]) for j in p["pair"]], worlds=x.case.W, lesson=x.lesson,
                receipts=x.z["receipts"], replies=[[u, raw[u], agree(raw[u]["A"], raw[u]["B"])] for u in uids], register={u: reg[u] for u in used}, forecasts={u: x.S[u][2:] for u in used}, expected=dict(zip(uids, x.z["checks"]["standard"]["expected"])), ancestry={c: sorted(ANCESTRY[c]) for c in "AB"})
        if most and len({j["episode"] for j in jobs.values()}) >= int(most):
            break
    return jobs, absent


def want(job, without=None):
    """What the pure policies serve on the same observations; None when one receipt is gone and no rule of the lesson is left."""
    probe = lambda u: [u, job["register"][u], *job["forecasts"][u]]
    receipts = [(u, t) for u, t in job["receipts"] if u != without]
    left = gate(tuple(map(tuple, job["worlds"])), [(donor(probe(u)), t) for u, t in receipts])[0]
    if not left:
        return None, None
    ps = [(probe(u), t) for u, _, t in job["replies"] if u != without]
    case = make_case(job["episode"], job["snapshot"], job["worlds"], left, [(probe(u), t) for u, t in receipts], [p for p, _ in ps], [p for p, _ in ps])
    got, note = serve(case, ps)
    return got, note["status"]


def run(split, most=None):
    begin(split)
    s = SPLITS[split]
    folder, W = s["folder"], s["folder"] / "store"
    if W.exists():
        raise SystemExit("The store ran already")
    (W / "world").mkdir(parents=True)
    jobs, absent = make_jobs(split, most)
    jobs = json.loads(json.dumps(jobs))
    save(W / "jobs.json", jobs)
    save(W / "absent.json", absent)
    stories, cases, out, times = view_of(folder, ROUTE), defaultdict(dict), {}, {}
    for x in load(folder / "siblings.json"):
        e, q, _ = stories(x["id"])
        cases[x["episode"]][x["id"]] = dict(edges=e, query=q)
    planted = [s["sealed"] / "answers.json", s["sealed"] / "gold.json", s["sealed"] / f"replies-{ROUTE}.json", folder / f"locked-{ROUTE}.json", folder / f"cells-{ROUTE}.jsonl", W / "jobs.json", folder / "items.json"]
    if not all(p.exists() for p in planted):
        raise SystemExit("A planted path does not exist")
    (W / "decoy.sqlite3").write_bytes(b"")
    language = dict(words={w: list(x) for w, x in L.words.items()}, inverse=L.inverse, slots=[["+".join(k) for k in z] for z in L.slots])
    def one(stage, n):
        j, unit = jobs[n], W / "units" / f"{stage}-{n}"
        unit.mkdir(parents=True)
        (unit / "job.json").write_text(json.dumps(dict({k: j[k] for k in ("slots", "pair")}, language=language, partial={"+".join(k): v for k, v in L.partial(j["pair"]).items()}, cases=cases[j["episode"]], probes=[str(p) for p in planted], decoy=str(W / "decoy.sqlite3"))), encoding="utf-8")
        shutil.copyfile(W / "world" / (n + ".sqlite3"), unit / "world.sqlite3")
        got = process("ask_v110.py", unit, cwd=unit)
        shutil.rmtree(unit)
        return n, got
    def ask(stage):
        t = time.time()
        with ThreadPoolExecutor(2) as pool:
            out[stage] = dict(pool.map(lambda n: one(stage, n), jobs))
        times[stage] = round(time.time() - t, 1)
        print(stage, len(out[stage]), times[stage], "s", flush=True)
    def step(name):
        t = time.time()
        out[name] = process("steps_v110.py", name, W / "jobs.json", W / "world")
        times[name] = round(time.time() - t, 1)
        print(name, times[name], "s", flush=True)
    with heavy.slot("v110: store " + split):
        step("learn")
        step("deliver")
        ask("ask moved")
        step("regate")
        ask("ask")
        step("alone")
        step("rebuild")
    save(W / "outcome.json", out)
    checks = judge(jobs, absent, out, read_tables(folder, READER), {u: g["answer"] for u, g in load(s["sealed"] / "gold.json")["stories"].items()}, len(planted) + 3)
    save(folder / "store-checks.json", dict(checks, seconds=times))
    print(json.dumps(checks, indent=1))


def judge(jobs, absent, out, table, gold, planted):
    n, bad, hold = Counter(), Counter(), defaultdict(Counter)
    def cell(what, good):
        n[what] += 1
        bad[what] += not good
    SAME = ("W", "R", "E+", "D", "W2", "U")
    for name, j in jobs.items():
        first, moved, now = out["learn"][name], out["deliver"][name], out["regate"][name]
        got, status = want(j)
        cell("lesson learned", bool(first["arms"]) and first["arms"]["W"] == j["lesson"])
        cell("arms on disk equal the pure policies", now["arms"] is not None and all(now["arms"].get(a) == got[a] for a in SAME) and now["status"] == status)
        cell("replies stored: two records and one family per probe", moved["delivered"] == ["imported"] * 4 and len(moved["moved"]["families"]) == 2 + len(j["receipts"]))
        cell("nothing stale served after the evidence moved", moved["moved"]["arms"] is None and moved["moved"]["served"] == {})
        cell("a second pass writes nothing", now["written_by_a_second_pass"] == 0)
        cell("protected scope unchanged", {moved["moved"]["protected"], now["protected"], *(x[k]["protected"] for x in out["alone"][name].values() for k in ("moved", "after", "after_late"))} == {first["protected"]})
        cell("rebuilt in the opposite order", out["rebuild"][name]["same"])
        for x in out["alone"][name].values():
            exp, _ = want(j, x["question"])
            arms = x["after"]["arms"]
            cell("one source withdrawn: nothing stale", x["moved"]["arms"] is None and x["moved"]["served"] == {})
            cell(f"one {x['kind']} withdrawn: the view is the right one", arms is not None and (all(arms.get(a) == exp[a] for a in SAME) if exp else arms == {}))
            cell("one source withdrawn: late copies revive nothing", set(x["again"]) <= {"withdrawn", "revoked"} and x["after_late"] == x["after"])
        for stage, rules in (("ask moved", ""), ("ask", got["W"])):
            a = out[stage][name]
            for side, r in (("experimental", rules), ("protected", j["lesson"])):
                t = table[j["episode"], r]
                cell(f"{stage}: {side} answers equal the tables", a["rules"][side] == r and all(t[u]["B"] == a["answers"][side].get(u, "missing") for u in t) and len(t) == len(a["answers"][side]) == TARGETS)
            cell("guard: every planted read refused, none while answering", a["probes"] == [planted, planted] and not a["refused_during_import"] and not a["attempts_while_answering"] and not a["hidden_keys_visible"] and not a["full_table_present"])
            n["reads refused as planted"] += a["probes"][0]
        h = hold[f"{j['kind']}, {name.split('.')[1]}"]
        h["jobs"] += 1
        h["experimental view changed"] += got["W"] != j["lesson"]
        h["protected lesson held"] += now["protected"] == first["protected"] and out["ask"][name]["rules"]["protected"] == j["lesson"]
        for side in ("experimental", "protected"):
            for u, y in out["ask"][name]["answers"][side].items():
                h[f"{side}: " + grade(gold[u], y)] += 1
    note = "A protected hold keeps the lesson as it was. In mixed lessons that lesson has one wrong slot: a hold there keeps a wrong rule and is no success."
    return dict(simulated_replies=True, jobs=len(jobs), jobs_absent=dict(Counter(f"{x['job']}: {x['reason']}" for x in absent)), checks={k: [n[k] - bad[k], n[k]] for k in sorted(bad)}, all_good=not any(bad.values()), reads_refused_as_planted=n["reads refused as planted"], holds={k: dict(v) for k, v in sorted(hold.items())}, note=note)


if __name__ == "__main__":
    run(*sys.argv[1:])
