"""POST HOC, after `build_seed.py serve`. The registered cold starts again on copies in supp/out, each with the frozen ask_seed.py (gives the target ids that serve only counts; its counts must equal serve-checks.json)
and with the corrected copy. Nothing sealed is opened and nothing of the registered output is changed. python -B cold_mirror.py"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "code"))
import build_seed as S
from build_seed import *
from types import SimpleNamespace
REAL, HOME, SUP = subprocess.run, S.OUT, LANE / "build-supplement"
SCRIPTS = {"frozen": CODE / "ask_seed.py", "corrected": HERE / "ask_seed_mirror.py"}


def main():
    begin("build")
    if sha(HERE / "load_seed.py") != sha(CODE / "load_seed.py"):
        raise SystemExit("load_seed differs")
    was, xs, full = load(HOME / "serve-checks.json"), list(rows(HOME / "events.jsonl")), load(HOME / "snapshots.json")["snapshots"][-1]
    before = {p.name: sha(p) for p in HOME.iterdir() if p.is_file()}
    if SUP.exists():
        raise SystemExit("Done already")
    out = HERE / "out"
    out.mkdir()
    kept = {}
    for n in ("events.jsonl", "seed.sqlite3"):
        shutil.copyfile(HOME / n, out / n)
    S.OUT = out
    stories, ids = view_of(V["folder"], ROUTE), sorted(x["id"] for x in load(V["folder"] / "siblings.json"))
    # the same withdrawals as serve
    jobs, cand = {"cold start": []}, defaultdict(list)
    jobs["earliest receipt"] = [next(x["root"] for x in xs if x["kind"] == "receipt")]
    for x in xs:
        if x["kind"] == "candidate":
            cand[x["rid"]].append(x)
    good = [r for r in sorted(full["rules"]) if full["rules"][r]["state"] == "supported"]
    two = [r for r in good if len(full["rules"][r]["episodes"]) == 2] or [r for r in good if len(full["rules"][r]["episodes"]) > 2]
    gone = []
    for i, x in enumerate(sorted(cand[two[0]], key=lambda x: x["episode"], reverse=True) if two else ()):
        gone.append(x["roots"][0])
        jobs[f"rule with {len(cand[two[0]])} episode supports, {i + 1} withdrawn"] = list(gone)
    res = {}
    for i, (name, roots) in enumerate(jobs.items()):
        g = out / f"job{i}.sqlite3"
        shutil.copyfile(out / "seed.sqlite3", g)
        if roots:
            with NX_[1](g) as w:
                for x in xs:
                    if x["kind"] == "receipt" and x["root"] in roots:
                        w.withdraw(load_seed.OWNER, load_seed.READER, load_seed.READER + "/" + x["event"], x["source_revision"])
        native = answers({r: x["value"] for r, x in live(g).items() if x["state"] == "supported"}, stories, ids)
        row = dict(registered=was["cold_answers_differ"] if not roots else was["withdrawals"][name]["cold_differs"])
        for which, script in SCRIPTS.items():
            S.subprocess = SimpleNamespace(DEVNULL=subprocess.DEVNULL, run=lambda a, script=script, **k: REAL([a[0], a[1], str(script), a[3]], **k))
            c = kept[name, which] = cold(g, stories, ids, f"{i}-{which}")
            diff = {u: "silent -> answer" if native[u] is None else "answer -> silent" if c["answers"][u] is None else "other answer" for u in ids if c["answers"][u] != native[u]}
            row[which] = dict(different=len(diff), targets=diff, guard_ok=c["guard_ok"], cases=c["cases"])
        row["registered_count_reproduced"] = row["registered"] == row["frozen"]["different"]
        res[name] = row
    if not roots_ok(jobs, was):
        raise SystemExit("Not the same withdrawals as serve")
    if before != {p.name: sha(p) for p in HOME.iterdir() if p.is_file()}:
        raise SystemExit("The registered output changed")
    SUP.mkdir()
    fixed = json.loads(json.dumps(was))
    fixed.update(cold_answers_differ=res["cold start"]["corrected"]["different"], cold_guard_ok=res["cold start"]["corrected"]["guard_ok"])
    first = kept["cold start", "corrected"]["answers"]
    for i, name in enumerate(jobs):
        for which, file in (("corrected", "cold-answers"), ("frozen", "registered-cold-answers")):
            save(SUP / (file + (f"-after-withdrawal-{i}" if i else "") + ".json"), kept[name, which]["answers"])
        if i:
            c = kept[name, "corrected"]
            fixed["withdrawals"][name].update(cold_differs=res[name]["corrected"]["different"], guard_ok=c["guard_ok"], changed_answers=sum(c["answers"][u] != first[u] for u in ids))
    save(SUP / "serve-checks.json", fixed)
    shutil.copyfile(SCRIPTS["corrected"], SUP / "ask_seed_mirror.py")
    save(SUP / "differences.json", dict(label="post hoc, not part of the frozen run", withdrawal_files={i: n for i, n in enumerate(jobs) if i}, jobs=res, scripts={k: sha(p) for k, p in SCRIPTS.items()},
                                        computed_again_in_serve_checks=["cold_answers_differ", "cold_guard_ok", "withdrawals: cold_differs, guard_ok, changed_answers"], copied_from_the_registered_file="every other field of serve-checks.json"))
    print(json.dumps(res))


def roots_ok(jobs, was):
    return set(jobs) - {"cold start"} == {k for k, x in was["withdrawals"].items() if isinstance(x, dict)}


if __name__ == "__main__":
    with heavy.slot("seed: supplementary cold start"):
        main()
