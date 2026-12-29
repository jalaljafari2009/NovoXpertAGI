"""Store jobs of part A on the project store, one fresh process per step and per answering job. python -B store_seed.py SPLIT [EPISODES]
Arms no_lesson, split and pair on the primary route: learn, ask; on copies each root withdrawn, ask; late copies, ask; rebuilt from what survives, ask."""
from lane import *
import heavy, os, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from tables import read_tables
AT_ONCE, STORE_ARMS = 2, ("no_lesson", "split", "pair")
LIB = P01 / "lib"
ENV = {x: os.environ[x] for x in ("PATH", "SYSTEMROOT", "WINDIR") if x in os.environ} | dict(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")


def run(split, most=None):
    s = begin(split)
    folder, route, W = s["folder"], PRIMARY, s["folder"] / "store"
    if W.exists():
        raise SystemExit("The store ran already")
    W.mkdir()
    lock, reg, stories = load(folder / f"locked-{route}.json")["episodes"], load(folder / "registry.json"), view_of(folder, route)
    receipts, serve = defaultdict(list), {(r["episode"], r["arm"]): r["key"] for r in rows(folder / f"candidates-{route}.jsonl")}
    for r in sorted(rows(folder / f"receipts-{route}.jsonl"), key=lambda r: r["step"]):
        receipts[r["episode"], r["arm"]].append([r["uid"], r["reply"]])
    names, cases = sorted(lock)[:int(most) if most else None], defaultdict(dict)
    for x in load(folder / "siblings.json"):
        if x["episode"] in names:
            e, q, _ = stories(x["id"])
            cases[x["episode"]][x["id"]] = dict(edges=e, query=q)
    jobs = {}
    for e in names:
        x = lock[e]
        for arm in STORE_ARMS:
            got = receipts[e, arm]
            jobs[f"{e}.{arm}"] = dict(scope=s["scope"], episode=e, arm=arm, pair=x["pair"], slots=[list(L.slots[j][0]) for j in x["pair"]], worlds=x["worlds"], receipts=got, register={u: reg[u] for u, _ in got}, forecasts={u: x["standard"][u][2:] for u, _ in got}, expected={})
    active = {n: j for n, j in jobs.items() if j["receipts"]}
    save(W / "jobs.json", jobs)
    save(W / "active.json", active)
    times, out = {}, {}
    def step(name, where, *more, which="active"):
        t = time.time()
        p = subprocess.run([sys.executable, "-B", str(LIB / "storeio.py"), name, str(W / f"{which}.json"), str(W / where), *map(str, more)], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV)
        if p.returncode:
            raise SystemExit(f"{name} {where} failed\n" + p.stderr[-2500:])
        times[" ".join([name, where, *map(lambda m: Path(str(m)).name, more)])] = round(time.time() - t, 1)
        return json.loads(p.stdout.splitlines()[-1])
    language = dict(words={w: list(x) for w, x in L.words.items()}, inverse=L.inverse, slots=[["+".join(k) for k in z] for z in L.slots])
    planted = [s["sealed"] / "answers.json", s["sealed"] / "gold.json", folder / f"locked-{route}.json", folder / "tables-21101.0.jsonl", folder / f"receipts-{route}.jsonl", W / "jobs.json", folder / "items.json"]
    if missing := [p.name for p in planted if not p.exists()]:
        raise SystemExit(f"A planted path does not exist: {missing}")
    (W / "decoy.sqlite3").write_bytes(b"")
    def ask_one(stage, where, n):
        unit, j = W / "units" / f"{stage}-{n}", jobs[n]
        unit.mkdir(parents=True)
        body = dict(scope=j["scope"], slots=j["slots"], pair=j["pair"], language=language, partial={"+".join(k): v for k, v in L.partial(j["pair"]).items()}, cases=cases[j["episode"]], probes=[str(p) for p in planted], decoy=str(W / "decoy.sqlite3"))
        (unit / "job.json").write_text(json.dumps(body), encoding="utf-8")
        shutil.copyfile(W / where / (n + ".sqlite3"), unit / "world.sqlite3")
        p = subprocess.run([sys.executable, "-B", str(LIB / "ask.py"), str(unit)], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV, cwd=unit)
        if p.returncode:
            raise SystemExit(f"asking failed: {stage} {n}\n" + p.stderr[-2000:])
        shutil.rmtree(unit)
        return n, json.loads(p.stdout.splitlines()[-1])
    def ask(stage, where, who):
        t = time.time()
        with ThreadPoolExecutor(AT_ONCE) as pool:
            out[stage] = dict(pool.map(lambda n: ask_one(stage, where, n), who))
        times[stage] = round(time.time() - t, 1)
        print(stage, len(out[stage]), times[stage], "s", flush=True)
    def clone(a, b):
        shutil.copytree(W / a, W / b)
    (W / "world").mkdir()
    out["learn"] = step("learn", "world", which="jobs")
    ask("ask", "world", jobs)
    out["again"] = step("rebuild", "world")
    for i in (0, 1):
        clone("world", f"without{i}")
        out[f"withdraw{i}"] = step("withdraw", f"without{i}", i)
        ask(f"ask_without{i}", f"without{i}", active)
        out[f"rebuild{i}"] = step("rebuild", f"without{i}", i)
    (W / "rebuilt").mkdir()
    step("rebuild", "without0", 0, W / "rebuilt")
    ask("ask_rebuilt", "rebuilt", active)
    clone("world", "copied")
    out["copy"] = step("copy", "copied")
    out["late"] = step("late", "without0", 0)
    ask("ask_late", "without0", active)
    save(W / "outcome.json", out)
    save(W / "seconds.json", times)
    checks = judge(jobs, active, out, serve, read_tables(folder, "21101"), len(planted) + 3)
    save(folder / "store-checks.json", dict(checks, seconds=times))
    for f in ("world", "without0", "without1", "rebuilt", "copied"):                    # every state is in outcome.json; the files are large in number
        if f != "world":
            shutil.rmtree(W / f)
    print(json.dumps(checks))


def judge(jobs, active, out, serve, table, probes):
    """Disk against memory. want: the rule set the gate served in memory, or none after a withdrawal."""
    cells, bad, guard = Counter(), Counter(), Counter()
    for stage in [k for k in out if k.startswith("ask")]:
        for n, x in out[stage].items():
            j = jobs[n]
            want = serve[j["episode"], j["arm"]] if stage == "ask" else ""
            cells[stage + " rules"] += 1
            bad[stage + " rules"] += x["rules"] != want
            t = table[j["episode"], want]
            cells[stage + " answers"] += len(t)
            bad[stage + " answers"] += sum(t[u]["B"] != x["answers"].get(u, "missing") for u in t)
            guard["workers"] += 1
            guard["refused"] += x["probes"][0]
            guard["planted"] += x["probes"][1]
            guard["not refused as planted"] += x["probes"] != [probes, probes]
            for k in ("refused_during_import", "attempts_while_answering", "full_table_present"):
                guard[k] += x[k]
            guard["hidden keys visible"] += len(x["hidden_keys_visible"])
    state = Counter(jobs=len(jobs), active=len(active))
    for n in active:
        state["served before the first gate pass"] += bool(out["learn"][n]["served_before_gate"])
        state["rebuild same"] += out["again"][n]["same"]
        state["copy keeps families and rules"] += out["copy"][n]["after"]["active"] == out["learn"][n]["after"]["active"] and out["copy"][n]["after"]["candidate"] == out["learn"][n]["after"]["candidate"]
        for i in (0, 1):
            state["rebuild after a withdrawal same"] += out[f"rebuild{i}"][n]["same"]
            state["stale rule served after a withdrawal"] += bool(out[f"withdraw{i}"][n]["before_pass"])
        state["late copies refused"] += set(out["late"][n]["delivered"]) <= {"withdrawn", "revoked"} and not out["late"][n]["after"]["candidate"]
        state["with a candidate"] += bool(out["learn"][n]["after"]["candidate"])
    a = len(active)
    fine = not any(bad.values()) and state["rebuild same"] == state["copy keeps families and rules"] == state["late copies refused"] == a and state["rebuild after a withdrawal same"] == 2 * a and not state["stale rule served after a withdrawal"] and not state["served before the first gate pass"]
    quiet = guard["refused"] == guard["planted"] and not any(guard[k] for k in ("not refused as planted", "refused_during_import", "attempts_while_answering", "full_table_present", "hidden keys visible"))
    return dict(cells=dict(cells), different=dict(bad), state=dict(state), guard=dict(guard), store_ok=fine, guard_ok=quiet)


if __name__ == "__main__":
    with heavy.slot("seed: store " + sys.argv[1]):
        run(*sys.argv[1:])
