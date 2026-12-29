"""Reporting only, written after the freeze and outside it: every order on its own, host pressure beside it, and the equality receipts.
python -B orders.py RUNS USAGE.jsonl HEAVY-LOG.jsonl OUT.json"""
import json, sys
from hashlib import sha256
from pathlib import Path
runs, usage, heavy, out = map(Path, sys.argv[1:5])
at = lambda v, p: round(sorted(v)[-(-p * len(v) // 100) - 1] / 1e6, 2)
ms = lambda v: dict(n=len(v), p50=at(v, 50), p95=at(v, 95), p99=at(v, 99), max=round(max(v) / 1e6, 2)) if v else dict(n=0)
lines = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
use = {r["what"].split("rung ")[1].replace(" order ", "-"): r for r in lines(usage)}
shared_log, torn = [], 0
for l in open(heavy, encoding="utf-8"):          # Several processes append to this log. A torn line is counted, not repaired.
    try:
        shared_log.append(json.loads(l))
    except ValueError:
        torn += 1
beat = [r for r in shared_log if r.get("event") == "pause set" and r["name"].startswith("scale: rung")]
orders, receipts, slow = {}, {}, {}
for done in sorted(runs.glob("*/done.json"), key=lambda p: [int(x) for x in p.parent.name.split("-")]):
    name, d, rows = done.parent.name, json.loads(done.read_text()), lines(done.parent / "rows.jsonl")
    assert sha256((done.parent / "rows.jsonl").read_bytes()).hexdigest() == d["rows_sha256"]
    ev = [r for r in rows if r["kind"] == "event"]
    main = [r for r in ev if not r["probe"]]
    local = [r for r in main if not r["cls"].startswith("hub") and r["cls"] != "shared_rule"]
    hub, shared = [r for r in main if r["cls"].startswith("hub")], [r for r in main if r["cls"] == "shared_rule"]
    look, load = [r for r in rows if r["kind"] == "lookup"], sorted(r["load"] for r in rows if r["kind"] in ("event", "lookup"))
    t = {f"{k} {a}": ms([r[a]["ns"] for r in rs]) for k, rs in (("update local", local), ("update hub", hub), ("update shared rule", shared)) for a in "BC"}
    t.update({f"warm lookup {a}": ms([r[a]["ns"] for r in look if a in r]) for a in ("B", "C", "C_derived")}, **{f"first answer {a}": ms([r[a + "_ask"]["ns"] for r in main if a + "_ask" in r]) for a in "BC"})
    u = use[name]
    orders[name] = dict(ms=t, least_free_memory_mib=u["least_free_mb"], tree_peak_mib=u["peak_tree_mb"], pressure_alarms=sum(b["name"].endswith(name.replace("-", " order ")) for b in beat), host_load=dict(p50=load[len(load) // 2], p95=load[len(load) * 95 // 100], max=load[-1]), seconds=d["seconds"], resumed=d["resumed"])
    # A slow local write that burned no processor time waited for the disk or for another program.
    slow[name] = [dict(n=r["n"], cls=r["cls"], B_ms=round(r["B"]["ns"] / 1e6), C_ms=round(r["C"]["ns"] / 1e6), C_cpu_ms=round(r["C"]["cpu"] * 1000), load=r["load"]) for r in local if r["C"]["ns"] > 250e6]
    b = [r for r in rows if r["kind"] == "boundary"]
    receipts[name] = dict(finished=True, first_difference_files=len(list(done.parent.glob("first-difference*"))), compared_with="arm A", rows_sha256=d["rows_sha256"], workload_sha256=d["ready"]["files"], delivery_outcomes_each_arm=len(ev), changed_question_sets_C=len(ev), answers_and_proofs_after_changes={a: sum(r["checks_" + a] for r in ev) for a in "BC"},
                          full_state_digests=dict(C=len(b), B=sum(r["native_b"] for r in b)), kept_answers_compared_C=sum(r["goals_c"] for r in b), sampled_answers_compared_B=sum(r["goals_b"] for r in b), fresh_questions=sum(r["kind"] == "fresh" for r in rows), lookups=len(look),
                          index_built_anew_equal=any(r["kind"] == "rebuild" for r in rows), after_restart=sum(r["after_restart"] for r in b), store_bytes=d["final_bytes"])
out.write_text(json.dumps(dict(unreadable_lines_in_the_shared_log=torn, orders=orders, slow_local_writes_of_C=slow, receipts=receipts), indent=1))
for n, o in orders.items():
    print(n, "free", o["least_free_memory_mib"], "alarms", o["pressure_alarms"], "load", o["host_load"], "tree", o["tree_peak_mib"])
    for k, v in o["ms"].items():
        print("   ", k, v)
    print("    slow", slow[n])
