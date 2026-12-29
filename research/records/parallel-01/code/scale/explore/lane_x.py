"""EXPLORATORY, POST HOC. python -B lane_x.py dev N [BATCHES] | freeze | run | summary     One heavy slot per rung and pass. Finished steps are skipped."""
import json, re, subprocess, sys, time
from collections import Counter
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
LANE, RUNS, PLAN = HERE.parent, HERE.parent / "runs/explore", HERE / "PLAN.json"
CODE = [HERE / f for f in ("deferred.py", "arm_d.py", "hub.py", "lane_x.py", "test_hub.py")] + [LANE / k for k in json.loads((LANE / "PLAN.json").read_text())["code"]]
digests = lambda: {p.relative_to(LANE).as_posix(): sha256(p.read_bytes()).hexdigest() for p in CODE}


def rung(n, seed, name, batches=10):
    sys.path.insert(0, str(LANE.parent / "lib"))
    import heavy
    work, out = RUNS / "work" / name, RUNS / name
    for what, args in (("gen", ["harness/gen.py", str(n), "1", seed, str(work)]), ("build", ["explore/hub.py", "build", str(work)]), *((h, ["explore/hub.py", h, str(work), str(out / h), str(batches)]) for h in ("timed", "checked"))):
        if (work / "ready.json" if what == "gen" else work / "base.sqlite3" if what == "build" else out / what / "done.json").exists():
            continue
        with heavy.slot(f"scale: explore {name} {what}", usage=RUNS / "USAGE.jsonl"):
            t = time.time()
            code = subprocess.run([sys.executable, "-B", *args], cwd=LANE, stdin=subprocess.DEVNULL).returncode
            print(name, what, "exit", code, round(time.time() - t), "s", flush=True)
        if code:
            raise SystemExit("stopped")


def freeze():
    if PLAN.exists():
        raise SystemExit("frozen already")
    if json.loads((HERE / "fault-tests.json").read_text())["no fault"]["exit"] != 0:
        raise SystemExit("fault tests")
    text = "".join((HERE / f).read_text(encoding="utf-8") for f in ("deferred.py", "hub.py"))
    LIMIT, STEP, PARTS, SWEEP = (int(x) for x in (re.search(r"^LIMIT = (\d+)", text, re.M).group(1), *re.search(r"^STEP, PARTS, SWEEP = (\d+), (\d+), (\d+)", text, re.M).groups()))
    PLAN.write_text(json.dumps(dict(label="EXPLORATORY, POST HOC", frozen=time.strftime("%Y-%m-%d %H:%M:%S"), seed="defer-1", order=1, rungs=[1000, 10000, 100000], development=sorted(p.name for p in (RUNS / "work").iterdir()),
        question="Does a hub change that commits with durable marks, and derives the marked answers later, keep exact equality with arm A, and what does it cost in all?",
        gate="Exact equality with arm A at every check. Costs are reported without a target. No second design round. Arm B is not run.",
        limit_of_affected_questions=LIMIT, answers_per_timed_step=STEP, checked_run=dict(share_of_the_marks_per_later_change=f"1/{2 * PARTS}", all_questions_compared_every_nth_change=SWEEP), code=digests()), indent=1))
    print("frozen", sha256(PLAN.read_bytes()).hexdigest())


def run():
    plan = json.loads(PLAN.read_text())
    if plan["code"] != digests():
        raise SystemExit("the code is not the frozen one")
    for n in plan["rungs"]:
        rung(n, plan["seed"], str(n))
    print("all rungs finished", flush=True)


def summary():
    at = lambda v, p: sorted(v)[-(-p * len(v) // 100) - 1]
    ms = lambda v: dict(n=len(v), p50=round(at(v, 50) / 1e6, 2), p95=round(at(v, 95) / 1e6, 2), max=round(max(v) / 1e6, 2), sum_s=round(sum(v) / 1e9, 2)) if v else dict(n=0)
    result = {}
    for folder in sorted((p for p in RUNS.iterdir() if p.name.isdigit()), key=lambda p: int(p.name)):
        T, K = ([json.loads(l) for l in open(folder / h / "rows.jsonl", encoding="utf-8")] for h in ("timed", "checked"))
        for h in ("timed", "checked"):
            assert sha256((folder / h / "rows.jsonl").read_bytes()).hexdigest() == json.loads((folder / h / "done.json").read_text())["rows_sha256"]
        ev = [r for r in T if r["kind"] == "event" and not r["probe"]]
        late, near = [r for r in ev if "catch_up" in r], [r for r in ev if "catch_up" not in r]
        side = lambda rs, a, k: [r[a][k] for r in rs]
        x = result[folder.name] = dict(hub_changes=sum(r["hub"] for r in ev), deferred=dict(Counter(r["cls"] for r in late)), not_deferred_hub_changes=sum(r["hub"] for r in near))
        x["deferred_changes_ms"] = {"C commit": ms(side(late, "C", "ns")), "C lock": ms(side(late, "C", "lock_ns")), "D commit": ms(side(late, "D", "ns")), "D lock at the change": ms(side(late, "D", "lock_ns")),
            "D finding the dependents": ms([r["D"]["stats"]["find_ns"] for r in late]), "D writing the marks": ms([r["D"]["stats"]["mark_ns"] for r in late]), "C first question after": ms([r["C_ask"]["ns"] for r in late if "C_ask" in r]), "D first question after": ms([r["D_ask"]["ns"] for r in late if "D_ask" in r]),
            "D catch-up in all": ms(side(late, "catch_up", "ns")), "D catch-up lock in all": ms(side(late, "catch_up", "lock_ns")), "D longest lock of one step": ms(side(late, "catch_up", "lock_max_ns")), "D commit and catch-up": ms([r["D"]["ns"] + r["catch_up"]["ns"] for r in late])}
        x["deferred_changes_work"] = {k: {"C": sum(side(late, "C", k)), "D commit": sum(side(late, "D", k)), "D catch-up": sum(side(late, "catch_up", k))} for k in ("cpu", "rows", "written")}
        x["marks_per_deferred_change"] = dict(min=min(r["D"]["stats"]["marked"] for r in late), max=max(r["D"]["stats"]["marked"] for r in late)) if late else None
        x["steps"] = sum(r["catch_up"]["steps"] for r in late)
        x["other_changes_ms"] = {a: ms(side(near, a, "ns")) for a in "CD"}
        load = sorted(r["load"] for r in T)
        x["timed_host_load"] = dict(p50=load[len(load) // 2], p95=load[len(load) * 95 // 100], max=load[-1])
        x["timed_memory_mib"] = {a: round(max(r["state"][a]["peak_resident"] for r in T if r["kind"] == "boundary") / 2 ** 20, 1) for a in "CD"}
        x["checked"] = dict(changes=sum(r["kind"] == "event" for r in K), differences_files=len(list(folder.glob("*/first-difference.json"))), answers_compared={k: sum(r["questions"] for r in K if r["kind"] == "sweep" and r["when"].split(",")[0] == k) for k in sorted({r["when"].split(",")[0] for r in K if r["kind"] == "sweep"})},
            answers_compared_while_marks_were_open=sum(r["questions"] for r in K if r["kind"] == "sweep" and r["marks"]), hub_modes=dict(Counter(r["mode"] for r in K if r["kind"] == "event" and r["hub"])), arriving_during_catch_up=dict(Counter(r["cls"] for r in K if r["kind"] == "event" and r["during_catch_up"])))
    (HERE / "summary.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "dev":
        rung(int(sys.argv[2]), "defer-dev-1", "dev-" + sys.argv[2], int((sys.argv + [10])[3]))
    else:
        {"freeze": freeze, "run": run, "summary": summary}[sys.argv[1]]()
