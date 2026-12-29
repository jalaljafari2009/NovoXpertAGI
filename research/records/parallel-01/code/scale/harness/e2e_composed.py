"""SUPPLEMENTARY (step 1b), designed after step 1 was seen. As e2e_reader.py, and the answers are really composed.
EXPECTED BEFORE THE RUN: 16 of the 24 items answerable, 13 after the withdrawal (from arm A, e2e_rules.py). Fewer than 8 answered: "not exercised".
python -B e2e_composed.py run PANEL STORE_FOLDER RULES.json OUT.jsonl      python -B e2e_composed.py summary OUT.json GOLD.json RULES.json RUNG=OUT.jsonl ...
On a copy of each store, only through the command line routes:
  teach     the rules that the stories need, with a declared synthetic origin
  per item  read; confirm the links that the proposal cites (a proposal alone never supports an answer); ask within the story
  withdraw  1. journal level: the check behind one rule. The affected items are asked. 2. route ``withdraw``: the rule. All items are asked.
The hidden answers are opened by ``summary`` only."""
import hashlib, json, os, shutil, sys
from pathlib import Path
from adapter import Store, World
from e2e_reader import ENV, LANE, SCOPE, allowed, choose, now, one, sha, v3
EXPECTED, EXPECTED_AFTER, ENOUGH = 16, 13, 8
BY, ORIGIN = "synthetic-teacher", "synthetic origin: public rule table of the story generator"


def call(world, **request):
    t = now()
    r = v3.handle(dict(v=1, world=world, scope=SCOPE, **request))
    return r, now() - t


def record_name(source, h, w, t):
    return v3.digest([source, SCOPE, h, w, t])[:32]


def counts(world):
    with World(world) as w:
        return w.counts()["records"]


def run(chosen, plan, folder, out):
    out = Path(out).resolve()
    if out.exists():
        if json.loads(out.read_text().splitlines()[-1]).get("kind") == "end":
            return print("already finished")
        n = 1
        while (gone := out.with_name(out.name + f".part-{n}")).exists():
            n += 1
        out.rename(gone)
    out.parent.mkdir(parents=True, exist_ok=True)
    copies = {a: str(out.with_suffix(f".{a}.sqlite3")) for a in "BC"}
    with open(out, "w", encoding="utf-8", newline="\n") as h:
        def note(**row):
            h.write(json.dumps(row) + "\n")
            h.flush()

        def both(kind, turn, **request):
            """The same request to both arms, in alternating order. (results, row fields)"""
            got = {a: call(copies[a], **request) for a in ("BC" if turn % 2 else "CB")}
            return got["B"][0], dict(kind=kind, B_ns=got["B"][1], C_ns=got["C"][1], ok=got["B"][0]["ok"], status=got["B"][0]["status"], equal=got["B"][0] == got["C"][0], sha=sha(got["B"][0]))
        for a, p in copies.items():
            shutil.copyfile(Path(folder) / f"{a}.sqlite3", p)
        start = {a: counts(p) for a, p in copies.items()}
        note(kind="start", items_sha256=sha([[i[k] for k in ("id", "text", "genders", "question")] for i in chosen]), rules=len(plan["rules"]), rules_sha256=sha(plan["rules"]), expected=EXPECTED, script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
        try:
            for k, rule in enumerate(plan["rules"]):
                note(**both("teach", k, op="teach", rule=rule, by=BY, reference=ORIGIN)[1], k=k)
            taught = {a: counts(p) - start[a] for a, p in copies.items()}
            sources, rests, gone = [], [], plan["withdrawn"]

            def ask(kind, k, item, want):
                r, row = both(kind, k, op="ask", question=item["question"], source=sources[k])
                note(**row, k=k, relation=r.get("relation"), expected=want, as_expected=[r["status"], r.get("relation")] == want, hops=len(r.get("facts", ())), rules=len(r.get("rules", ())))
                return r
            for k, item in enumerate(chosen):
                row, seen = {}, {}
                for a in ("BC" if k % 2 else "CB"):
                    row[a], *seen[a] = one(item, copies[a])
                r = seen["B"][0]
                note(kind="read", k=k, item=sha(str(item["id"]))[:12], **row, equal=seen["B"][0] == seen["C"][0], same_reading=seen["B"][1] == seen["C"][1])
                sources.append(r.get("source"))
                names = {record_name(r["source"], b["head"], b["relation"], b["tail"]): [b["head"], b["relation"], b["tail"]] for b in r["reading"]["bindings"]} if r.get("reading") else {}
                cited = [n for n in (json.loads(u)[3] for u in r["proposal"]["used"]) if n in names] if (r.get("proposal") or {}).get("status") == "answered" else []
                for n in cited:
                    note(**both("confirm", k, op="confirm", relation=names[n], source=r["source"], record=n, by=BY, note=ORIGIN)[1], k=k)
                got = ask("ask", k, item, plan["expected"][k]) if sources[k] else {}
                rests.append(any(x["rule"][:2] == gone for x in got.get("rules", ())))
            line = f"verifier:{BY}/{SCOPE}/{gone[0]}/{gone[1]}"
            hit = {}
            for a, p in copies.items():
                s = Store(p, a == "C", {f"verifier:{BY}": BY})
                hit[a] = len(s.withdraw(f"verifier:{BY}", line, 1, BY))
                s.close()
            note(kind="check withdrawn", records=hit["B"], equal=hit["B"] == hit["C"], items_resting_on_the_rule=sum(rests))
            for k, item in enumerate(chosen):
                if rests[k]:
                    ask("ask after the check was withdrawn", k, item, plan["expected_after"][k])
            note(**both("rule withdrawn", 0, op="withdraw", rule=gone, by=BY, note=ORIGIN)[1])
            for k, item in enumerate(chosen):
                if sources[k]:
                    ask("ask after the rule was withdrawn", k, item, plan["expected_after"][k])
            digest = {}
            for a, p in copies.items():
                s = Store(p, a == "C", {})
                digest[a] = s.digest(SCOPE, native=True)
                if a == "C":
                    digest["C_index"] = s.digest(SCOPE)
                s.close()
            note(kind="end", stores_equal=len(set(digest.values())) == 1, records_added_by_teaching=taught, records_added_in_all={a: counts(p) - start[a] for a, p in copies.items()}, resting=[k for k, x in enumerate(rests) if x])
        finally:
            for p in copies.values():
                Path(p).unlink(missing_ok=True)


def summary(out, gold, rules, *named):
    at = lambda v, p: round(sorted(v)[-(-p * len(v) // 100) - 1] / 1e9, 3)
    plan, gold = json.loads(Path(rules).read_text()), json.loads(Path(gold).read_text(encoding="utf-8"))["stories"]
    chosen = choose(json.loads(allowed(LANE.parent / "seed/dev").read_text(encoding="utf-8")), 24)
    right, result = [gold[i["id"]]["answer"] for i in chosen], {}
    for name, path in (n.split("=", 1) for n in named):
        R = [json.loads(l) for l in open(path, encoding="utf-8")]
        of = lambda kind: [r for r in R if r["kind"] == kind]
        first, last, asks, later = R[0], R[-1], of("ask"), of("ask after the rule was withdrawn")
        assert first["items_sha256"] == plan["items_sha256"] and first["rules_sha256"] == sha(plan["rules"]) and last["kind"] == "end"
        got, then = {r["k"]: r for r in asks}, {r["k"]: r for r in later}
        ok = [k for k, r in got.items() if r["status"] == "answered"]
        x = result[name] = dict(rows_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(), script_sha256=first["script_sha256"], rules_taught=sum(r["ok"] for r in of("teach")), links_confirmed=sum(r["ok"] for r in of("confirm")), records_added_by_teaching=last["records_added_by_teaching"], records_added_in_all=last["records_added_in_all"],
            requests=len(R) - 2, unequal=sum(not r["equal"] for r in R[1:-1]), stores_equal=last["stores_equal"], proposals_answered=sum(r["B"]["proposal"] == "answered" for r in of("read")), answered=len(ok), exercised=len(ok) >= ENOUGH, as_expected=sum(r["as_expected"] for r in asks), answered_with_a_rule=sum(got[k]["rules"] > 0 for k in ok), links_per_answer=sorted(got[k]["hops"] for k in ok),
            answered_and_right=sum(got[k]["relation"] == right[k] for k in ok), items_with_an_answer=sum(a is not None for a in right), answered_without_a_right_one=sum(right[k] is None for k in ok),
            resting_on_the_withdrawn_rule=len(last["resting"]), still_answered_after_the_check_was_withdrawn=sum(r["status"] == "answered" for r in of("ask after the check was withdrawn")),
            dropped_after_the_rule_was_withdrawn=sum(then[k]["status"] != "answered" for k in last["resting"]), kept=sum(k not in last["resting"] and [then[k]["status"], then[k]["relation"]] == [got[k]["status"], got[k]["relation"]] for k in ok), as_expected_afterwards=sum(r["as_expected"] for r in later),
            refused=sum(r[a]["refused"] for r in of("read") for a in "BC"), fallbacks=sum(r[a]["fallback"] is True for r in of("read") for a in "BC"), profiles=sorted({str(r[a]["profile_used"]) for r in of("read") for a in "BC"}), truncated=sum(r[a]["truncated"] for r in of("read") for a in "BC"), reader_calls=sum(r[a]["reader_calls"] for r in of("read") for a in "BC"))
        for a in "BC":
            t = {k: [r[a + "_ns"] for r in of(k)] for k in ("teach", "confirm", "ask")}
            t.update(reader=[r[a]["reader_ns"] for r in of("read")], store_part_of_read=[r[a]["store_ns"] for r in of("read")])
            x[a] = {k: dict(n=len(v), p50=at(v, 50), p95=at(v, 95), sum=round(sum(v) / 1e9, 1)) for k, v in t.items() if v}
    Path(out).write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "summary":
        summary(*sys.argv[2:])
    else:
        panel, folder, rules, out = sys.argv[2:]
        if not os.environ.get(ENV):
            raise SystemExit("no reader is configured")
        chosen, plan = choose(json.loads(allowed(panel).read_text(encoding="utf-8")), 24), json.loads(Path(rules).read_text())
        if [plan["expected_answered"], plan["expected_kept"]] != [EXPECTED, EXPECTED_AFTER]:
            raise SystemExit("another expectation than the declared one")
        sys.path.insert(0, str(LANE.parent / "lib"))
        import heavy
        with heavy.slot("scale: composed " + Path(out).stem, usage=LANE / "runs/USAGE.jsonl"):
            run(chosen, plan, folder, out)
