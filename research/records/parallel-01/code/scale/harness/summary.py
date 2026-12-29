"""Summary of all finished orders: python -B summary.py RUNS_FOLDER OUT.json"""
import json, sys
from collections import defaultdict
from pathlib import Path
root, out = Path(sys.argv[1]), {}
MiB = 1 << 20


def ms(v):
    v = sorted(v)
    at = lambda p: round(v[max(0, -(-p * len(v) // 100) - 1)] / 1e6, 3)
    return dict(n=len(v), p50=at(50), p95=at(95), p99=at(99))


for done in sorted(root.glob("*/done.json")):
    d = json.loads(done.read_text())
    n = str(d["ready"]["n"])
    x = out.setdefault(n, dict(orders=[], facts=d["ready"]["facts"], t=defaultdict(list), cpu=defaultdict(list), rows=defaultdict(list), cls=defaultdict(list), written=defaultdict(int), logical=0, journal=defaultdict(int), memory=defaultdict(int), share=[], load=defaultdict(list), lock=defaultdict(list), stats=defaultdict(int), local_checked=[]))
    rows = [json.loads(l) for l in open(done.parent / "rows.jsonl", encoding="utf-8")]
    x["orders"].append(dict(order=d["ready"]["order"], seconds=d["seconds"], resumed=d["resumed"], build_s={k: round(v / 1e9, 2) for k, v in d["build"].items() if k.endswith("ns")}, bytes_before={k: v for k, v in d["build"].items() if k.startswith("bytes")}, bytes_after=d["final_bytes"], rows_sha256=d["rows_sha256"]))
    x["orders"][-1]["host_load"] = {k: round(v[len(v) // 2], 3) for k, v in ((k, sorted(r["load"] for r in rows if r["kind"] == k)) for k in ("event", "lookup", "fresh")) if v}
    for r in rows:
        if r["kind"] in ("event", "lookup"):
            x["load"][r["kind"]].append(r["load"])
        if r["kind"] == "event" and not r["probe"]:
            group = "hub" if r["cls"].startswith("hub") else "shared rule" if r["cls"] == "shared_rule" else "local"
            x["logical"] += r["logical"]
            if group == "hub":
                x["share"].append(r["changed"] / r["goals"])
            for a in "BC":
                g = r[a]
                x["t"][f"update {group} {a}"].append(g["ns"])
                x["cls"][f"{r['cls']} {a}"].append(g["ns"])
                x["cpu"][f"update {group} {a}"].append(g["cpu"])
                x["rows"][f"update {group} {a}"].append(g["rows"])
                x["lock"][f"{group} {a}"].append(g["lock_ns"])
                x["written"][a] += g["written"]
                x["journal"][a] = max(x["journal"][a], g["journal"])
                if a + "_ask" in r:
                    x["t"][f"first answer {a}"].append(r[a + "_ask"]["ns"])
                    x["cpu"][f"first answer {a}"].append(r[a + "_ask"]["cpu"])
                    x["t"][f"update and first answer {group} {a}"].append(g["ns"] + r[a + "_ask"]["ns"])
            if group == "local":
                x["local_checked"].append(r["C"].get("stats", {}).get("goals_checked", 0) / r["goals"])
        elif r["kind"] in ("lookup", "fresh"):
            for a in ("B", "C", "C_derived"):
                if a in r:
                    x["t"][f"{r['kind']} {a}"].append(r[a]["ns"])
                    x["cpu"][f"{r['kind']} {a}"].append(r[a]["cpu"])
        elif r["kind"] == "cold":
            x["t"][f"cold open and first answer {r['arm']}"].append(r["open_ns"] + r["first_answer_ns"])
            x["cls"][f"cold whole process {r['arm']}"].append(r["wall_ns"])
        elif r["kind"] == "counted":
            for a in ("B", "C", "C_derived"):
                x["rows"][f"question {a}"].append(r[a])
        elif r["kind"] == "rebuild":
            x["cls"]["index rebuilt from the native rows C"].append(r["ns"])
        elif r["kind"] == "state":
            for a in "BC":
                x["memory"][a + " resident"] = max(x["memory"][a + " resident"], r[a]["peak_resident"])
                x["memory"][a + " committed"] = max(x["memory"][a + " committed"], r[a]["peak_committed"])
            if "driver" in r:
                x["memory"]["driver resident"] = max(x["memory"]["driver resident"], r["driver"]["peak_resident"])
                x["memory"]["driver committed"] = max(x["memory"]["driver committed"], r["driver"]["peak_committed"])
                for k, v in r["C"]["stats"].items():
                    x["stats"][k] += v
for x in out.values():
    mem = x["memory"]
    x.update(ms={k: ms(v) for k, v in sorted(x.pop("t").items())}, class_ms={k: ms(v) for k, v in sorted(x.pop("cls").items())}, lock_ms={k: ms(v) for k, v in sorted(x.pop("lock").items())},
             cpu_s_mean={k: round(sum(v) / len(v), 4) for k, v in sorted(x.pop("cpu").items())}, rows_read={k: dict(mean=round(sum(v) / len(v), 1), max=max(v)) for k, v in sorted(x.pop("rows").items())},
             write_amplification={a: round(v / x["logical"], 1) for a, v in x.pop("written").items()}, rollback_journal_max_bytes=dict(x.pop("journal")), wal_bytes=0,
             host_load={k: dict(p50=sorted(v)[len(v) // 2], p95=sorted(v)[len(v) * 95 // 100], max=max(v)) for k, v in x.pop("load").items()},
             memory_mib={k: round(v / MiB, 1) for k, v in mem.items()}, tree_peak_mib_upper_bound=round(sum(v for k, v in mem.items() if "resident" in k) / MiB, 1), tree_committed_mib_upper_bound=round(sum(v for k, v in mem.items() if "committed" in k) / MiB, 1),
             hub_share_of_questions=dict(min=round(min(x["share"]), 4), max=round(max(x.pop("share")), 4)), index_stats=dict(x.pop("stats")), local_questions_rechecked_share_mean=round(sum(x["local_checked"]) / len(x.pop("local_checked")), 6))
    x.pop("memory")
Path(sys.argv[2]).write_text(json.dumps(dict(rungs=out), indent=1))
