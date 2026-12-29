"""Replay of Scale 01: from the raw rows to the reported numbers. Times are measurements of one host; they are recounted, not measured again. Standard library only."""
import json, math
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from episodes import Report, load, rows


def at(v, q):
    return sorted(v)[math.ceil(q * len(v) / 100) - 1]


def ms(v, digits=3, ends=False):
    x = dict(n=len(v), p50=round(at(v, 50) / 1e6, digits), p95=round(at(v, 95) / 1e6, digits))
    return dict(x, max=round(max(v) / 1e6, digits)) if ends else dict(x, p99=round(at(v, 99) / 1e6, digits))


def measured(root, r):
    S = load(root / "summary.json")["rungs"]
    by = defaultdict(list)
    for d in sorted((root / "measured").iterdir()):
        done, raw = load(d / "done.json"), (d / "rows.jsonl").read_bytes()
        r.same("scale: recorded sha256 of the rows", sha256(raw).hexdigest(), done["rows_sha256"], d.name)
        r.same("scale: recorded number of rows", raw.count(b"\n"), done["rows"], d.name)
        by[str(done["ready"]["n"])] += map(json.loads, raw.splitlines())
    r.same("scale: rungs", sorted(by), sorted(S))
    local = {}
    for n, R in by.items():
        t, share, logical, written, journal, bad = defaultdict(list), [], 0, Counter(), Counter(), 0
        for x in R:
            bad += any("diff" in k.lower() for k in x)
            if x["kind"] == "event" and not x["probe"]:
                g = "hub" if x["cls"].startswith("hub") else "shared rule" if x["cls"] == "shared_rule" else "local"
                logical += x["logical"]
                r.same("scale: changed answers of a change equal its list of turns", x["changed"] >= sum(v for k, v in x["turned"].items() if k.split(">")[0] != k.split(">")[1]), True, (n, x["n"]))
                if g == "hub":
                    share.append(x["changed"] / x["goals"])
                for a in "BC":
                    t[f"update {g} {a}"].append(x[a]["ns"])
                    written[a] += x[a]["written"]
                    journal[a] = max(journal[a], x[a]["journal"])
                    if a + "_ask" in x:
                        t[f"first answer {a}"].append(x[a + "_ask"]["ns"])
                        t[f"update and first answer {g} {a}"].append(x[a]["ns"] + x[a + "_ask"]["ns"])
            elif x["kind"] in ("lookup", "fresh"):
                for a in ("B", "C", "C_derived"):
                    if a in x:
                        t[f"{x['kind']} {a}"].append(x[a]["ns"])
            elif x["kind"] == "cold":
                t[f"cold open and first answer {x['arm']}"].append(x["open_ns"] + x["first_answer_ns"])
        s = S[n]
        for k, v in t.items():
            r.same("scale: n, p50, p95, p99", ms(v), s["ms"].get(k), (n, k))
        r.same("scale: all timed groups", sorted(t), sorted(s["ms"]), n)
        r.same("scale: logical bytes", logical, s["logical"], n)
        r.same("scale: write amplification", {a: round(v / logical, 1) for a, v in written.items()}, s["write_amplification"], n)
        r.same("scale: largest rollback journal", dict(journal), s["rollback_journal_max_bytes"], n)
        r.same("scale: share of questions that a hub change turns", dict(min=round(min(share), 4), max=round(max(share), 4)), s["hub_share_of_questions"], n)
        r.same("scale: rows that name a difference", bad, 0, n)
        local[n] = at(t["update local C"], 95) / 1e6
    return dict(local_update_p95_ms={n: round(v, 3) for n, v in local.items()}, ratio_largest_to_smallest=round(local["100000"] / local["1000"], 3))


def reader(root, r):
    S = load(root / "e2e-summary.json")
    for n, s in S.items():
        R = [x for x in rows(root / "e2e" / f"{n}.jsonl")]
        I = [x for x in R if x["kind"] == "item"]
        r.same("scale, reader run: items", len(I), s["items"], n)
        r.same("scale, reader run: equal answers", sum(bool(x["equal"]) for x in I), s["equal"], n)
        r.same("scale, reader run: equal records in both arms", sum(x["B"]["sha"] == x["C"]["sha"] for x in I), len(I), n)
        for a in "BC":
            r.same("scale, reader run: calls, refusals, fallbacks, cuts, errors, links", [sum(x[a]["reader_calls"] for x in I), sum(bool(x[a]["refused"]) for x in I), sum(bool(x[a]["fallback"]) for x in I), sum(bool(x[a]["truncated"]) for x in I), sum(bool(x[a]["error"]) for x in I), sum(x[a]["stored"] for x in I)],
                   [s[a][k] for k in ("reader_calls", "refused", "fallbacks", "truncated", "errors", "links_stored")], (n, a))
            r.same("scale, reader run: answers", dict(Counter(x[a]["answer"] for x in I)), s[a]["answer"], (n, a))


def composed(root, r):
    """Step 1b, SUPPLEMENTARY. The answers after the check was withdrawn are a defect of the product, recorded by the run: a known failure."""
    if not (root / "e2e1b-summary.json").exists():
        return
    for n, s in load(root / "e2e1b-summary.json").items():
        R = list(rows(root / "e2e1b" / f"{n}.jsonl"))
        of = lambda kind: [x for x in R if x["kind"] == kind]
        got, then, gone, end = {x["k"]: x for x in of("ask")}, {x["k"]: x for x in of("ask after the rule was withdrawn")}, of("ask after the check was withdrawn"), R[-1]
        say = lambda x: [x["status"], x["relation"]]
        ok, rest = [k for k, x in got.items() if x["status"] == "answered"], end["resting"]
        q = lambda what, a, b: r.same("scale, step 1b (SUPPLEMENTARY): " + what, a, b, n)
        q("every row says as expected exactly when it is", [say(x) == x["expected"] for x in (*got.values(), *then.values(), *gone)], [x["as_expected"] for x in (*got.values(), *then.values(), *gone)])
        q("counts", dict(rules_taught=sum(x["ok"] for x in of("teach")), links_confirmed=sum(x["ok"] for x in of("confirm")), requests=len(R) - 2, unequal=sum(not x["equal"] for x in R[1:-1] if "equal" in x), proposals_answered=sum(x["B"]["proposal"] == "answered" for x in of("read")), answered=len(ok), as_expected=sum(x["as_expected"] for x in got.values()),
                         answered_with_a_rule=sum(got[k]["rules"] > 0 for k in ok), links_per_answer=sorted(got[k]["hops"] for k in ok), as_expected_afterwards=sum(x["as_expected"] for x in then.values())), {k: sorted(s[k]) if k == "links_per_answer" else s[k] for k in ("rules_taught", "links_confirmed", "requests", "unequal", "proposals_answered", "answered", "as_expected", "answered_with_a_rule", "links_per_answer", "as_expected_afterwards")})
        q("withdrawals", dict(resting_on_the_withdrawn_rule=len(rest), still_answered_after_the_check_was_withdrawn=sum(x["status"] == "answered" for x in gone), dropped_after_the_rule_was_withdrawn=sum(then[k]["status"] != "answered" for k in rest), kept=sum(k not in rest and say(then[k]) == say(got[k]) for k in ok)),
          {k: s[k] for k in ("resting_on_the_withdrawn_rule", "still_answered_after_the_check_was_withdrawn", "dropped_after_the_rule_was_withdrawn", "kept")})
        bad = [dict(item=x["k"], status=x["status"], expected=x["expected"][0]) for x in gone if say(x) != x["expected"]]
        q("rows that are not as expected stand in one kind only", sum(x.get("as_expected") is False for x in R), len(bad))
        if bad:
            r.known[f"step 1b, {n} records: answers that rest on a withdrawn check stay (`teach` stores no evidence root)"] = bad


def explore(root, r):
    S = load(root / "explore/summary.json")
    for n, s in S.items():
        f = root / "explore" / n / "timed/rows.jsonl"
        if not isinstance(s, dict) or not f.exists():
            continue
        E = [x for x in rows(f) if x["kind"] == "event" and not x["probe"]]
        hub, rest = [x for x in E if "catch_up" in x], [x for x in E if "catch_up" not in x]
        want = s["deferred_changes_ms"]
        for name, v in (("C commit", [x["C"]["ns"] for x in hub]), ("C lock", [x["C"]["lock_ns"] for x in hub]), ("D commit", [x["D"]["ns"] for x in hub]), ("D lock at the change", [x["D"]["lock_ns"] for x in hub])):
            r.same("scale, deferred arm (EXPLORATORY, POST HOC): n, p50, p95, max", ms(v, 2, True), {k: want[name][k] for k in ("n", "p50", "p95", "max")}, (n, name))
        r.same("scale, deferred arm: hub changes", [sum(x["hub"] for x in E), sum(x["hub"] for x in rest)], [s["hub_changes"], s["not_deferred_hub_changes"]], n)
        r.same("scale, deferred arm: commit and catch-up", ms([x["D"]["ns"] + x["catch_up"]["ns"] for x in hub], 2, True), {k: want["D commit and catch-up"][k] for k in ("n", "p50", "p95", "max")}, n)
        for a in "CD":
            r.same("scale, deferred arm: other changes", ms([x[a]["ns"] for x in rest], 2, True), {k: s["other_changes_ms"][a][k] for k in ("n", "p50", "p95", "max")}, (n, a))


def run(root):
    r = Report()
    note = measured(Path(root), r)
    reader(Path(root), r)
    composed(Path(root), r)
    explore(Path(root), r)
    return dict(report=r.out(), note=note)
