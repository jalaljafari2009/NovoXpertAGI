"""Tables of REPORT.md from summary.json, orders.json and PLAN.json. Reporting only, outside the freeze. python -B report_tables.py LANE_FOLDER"""
import json, sys
from pathlib import Path
lane = Path(sys.argv[1])
s, o, plan = (json.loads((lane / f).read_text()) for f in ("summary.json", "orders.json", "PLAN.json"))
R, T = s["rungs"], plan["targets"]
f = lambda v: "-" if v is None else f"{v:,.2f}" if v < 10 else f"{v:,.0f}"
trio = lambda m: f"{f(m['p50'])} / {f(m['p95'])} / {f(m['p99'])} ({m['n']})" if m and m["n"] else "-"
def table(head, rows):
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for r in rows: print("| " + " | ".join(map(str, r)) + " |")
    print()
big = R["100000"]["ms"]; one = R["1000"]["ms"]
ratio = big["update local C"]["p95"] / one["update local C"]["p95"]
tree = max(v["tree_peak_mib"] for k, v in o["orders"].items())
gate = lambda ok: "pass" if ok else "MISS"
print("### Frozen targets\n")
table(("Target at 100,000", "Limit", "Pooled", "Each order", "Verdict"), [
    ("local update of C, p95 ms", T["update_local_C_p95_ms"], f(big["update local C"]["p95"]), ", ".join(f(o["orders"][f"100000-{i}"]["ms"]["update local C"]["p95"]) for i in (1, 2, 3)), gate(big["update local C"]["p95"] < T["update_local_C_p95_ms"])),
    ("warm lookup of C, p95 ms", T["warm_lookup_C_p95_ms"], f(big["lookup C"]["p95"]), ", ".join(f(o["orders"][f"100000-{i}"]["ms"]["warm lookup C"]["p95"]) for i in (1, 2, 3)), gate(big["lookup C"]["p95"] < T["warm_lookup_C_p95_ms"])),
    ("process tree, MiB", T["process_tree_MiB"], f(tree), ", ".join(f(o["orders"][f"100000-{i}"]["tree_peak_mib"]) for i in (1, 2, 3)), gate(tree < T["process_tree_MiB"])),
    ("local update p95 of C, 100,000 against 1,000", str(T["update_local_C_p95_ratio_to_1k"]) + "x", f"{ratio:.2f}x", "", gate(ratio < T["update_local_C_p95_ratio_to_1k"])),
    ("hub changes at least 10 % of the questions, all rungs", "10 %", ", ".join(f"{100 * x['hub_share_of_questions']['min']:.1f} %" for x in R.values()) + " (least)", "", gate(min(x["hub_share_of_questions"]["min"] for x in R.values()) >= .1))])
print("### Latency, all orders together: p50 / p95 / p99 in ms (samples)\n")
keys = ["update local", "update hub", "update shared rule", "first answer", "lookup", "fresh", "cold open and first answer"]
table(("Operation", "Arm", "1,000", "10,000", "100,000"), [(k, a, *(trio(x["ms"].get(f"{k} {a}")) for x in R.values())) for k in keys for a in "BC"] + [("lookup, answer derived again", "C", *(trio(x["ms"].get("lookup C_derived")) for x in R.values()))])
print("### Each order on its own: p50 / p95 / p99 in ms\n")
bare = lambda m: " / ".join(f(m[k]) for k in ("p50", "p95", "p99"))
table(("Order", "Least free memory MB", "Pressure alarms", "Host load p50 / p95", "C local update", "C lookup", "C hub", "B local update", "B lookup"),
      [(k, f(v["least_free_memory_mib"]), v["pressure_alarms"], f"{v['host_load']['p50']:.2f} / {v['host_load']['p95']:.2f}", *(bare(v["ms"][m]) for m in ("update local C", "warm lookup C", "update hub C", "update local B", "warm lookup B"))) for k, v in o["orders"].items()])
print("### Work, memory and disk\n")
b0 = lambda x, k: f"{x['orders'][0]['bytes_before'][k] / 1e6:,.1f}"
mean = lambda k, *q: " / ".join(f(sum(r["build_s"][k] for r in x["orders"]) / len(x["orders"])) for x in q)
row = lambda name, g: (name, *(g(x) for x in R.values()))
table(("Measure", "1,000", "10,000", "100,000"), [
    row("processor s per lookup, B / C", lambda x: f"{x['cpu_s_mean']['lookup B']} / {x['cpu_s_mean']['lookup C']}"),
    row("processor s per local update, B / C", lambda x: f"{x['cpu_s_mean']['update local B']} / {x['cpu_s_mean']['update local C']}"),
    row("processor s per hub update, B / C", lambda x: f"{x['cpu_s_mean']['update hub B']} / {x['cpu_s_mean']['update hub C']}"),
    row("rows read per question, B / C kept / C derived", lambda x: " / ".join(f(x["rows_read"]["question " + a]["mean"]) for a in ("B", "C", "C_derived"))),
    row("rows read per local update, B / C", lambda x: " / ".join(f(x["rows_read"]["update local " + a]["mean"]) for a in "BC")),
    row("rows read per hub update, C", lambda x: f(x["rows_read"]["update hub C"]["mean"])),
    row("questions rechecked per local update, share", lambda x: f"{100 * x['local_questions_rechecked_share_mean']:.3f} %"),
    row("bytes written per byte delivered, B / C, hubs included", lambda x: f"{x['write_amplification']['B']:,} / {x['write_amplification']['C']:,}"),
    row("largest rollback journal MB, B / C", lambda x: " / ".join(f(x["rollback_journal_max_bytes"][a] / 1e6) for a in "BC")),
    row("write-ahead log bytes", lambda x: x["wal_bytes"]),
    row("file at start MB, B / C", lambda x: b0(x, "bytes_native") + " / " + b0(x, "bytes_indexed")),
    row("peak resident MiB, B / C / driver with A", lambda x: " / ".join(f(x["memory_mib"][k + " resident"]) for k in ("B", "C", "driver"))),
    row("first build s: native load / index / questions", lambda x: " / ".join(mean(k, x) for k in ("native_load_ns", "index_build_ns", "watch_ns"))),
    row("index built anew s, median", lambda x: f(x["class_ms"]["index rebuilt from the native rows C"]["p50"] / 1000)),
    row("whole cold process ms p50, B / C", lambda x: " / ".join(f(x["class_ms"]["cold whole process " + a]["p50"]) for a in "BC"))])
print("### What the rungs hold (order 1)\n")
facts = list(R["1000"]["facts"])
table(("Count", "1,000", "10,000", "100,000"), [(k.replace("_", " "), *(json.dumps(x["facts"][k]).replace('"', "") for x in R.values())) for k in facts])
print("### Equality receipts\n")
table(("Order", "Deliveries", "Answers after changes B / C", "Full states B / C", "Kept answers of C", "Fresh", "Lookups", "Difference files", "Rows sha256"), [(k, r["delivery_outcomes_each_arm"], " / ".join(f"{r['answers_and_proofs_after_changes'][a]:,}" for a in "BC"), f"{r['full_state_digests']['B']} / {r['full_state_digests']['C']}", f"{r['kept_answers_compared_C']:,}", r["fresh_questions"], r["lookups"], r["first_difference_files"], r["rows_sha256"][:16]) for k, r in o["receipts"].items()])
n = sum(len(v) for v in o["slow_local_writes_of_C"].values())
idle = sum(r["C_cpu_ms"] < r["C_ms"] / 3 for v in o["slow_local_writes_of_C"].values() for r in v)
print(f"Local writes of C above 250 ms: {n}. In {idle} of them the processor worked less than a third of the time, KINTYPE they waited.")
