"""Part C: real teacher data, audit only. Prints counts, never a row, id, name or code. Earlier folders are only read. No dataset code is executed, nothing is trained.
python -B intake.py plan        up to 12 new disjoint development groups
python -B intake.py infer       the frozen code reader on them (static text in, typed proposals out)
python -B intake.py report      statuses, thresholds, first missing transition, training manifest (not run)"""
import sys
sys.dont_write_bytecode = True
import ast, csv, hashlib, io, json, keyword, pickle, re, time, tokenize
from collections import Counter
from dataclasses import asdict
from pathlib import Path
LANE = Path(__file__).resolve().parent.parent
P01, OUT = LANE.parent, LANE / "intake"
ONE, TWO, THREE = Path("<local>"), Path("<local>"), Path("<local>")
AUDIT = Path("<local>")
H = lambda s: hashlib.sha256(s.encode()).hexdigest()
read = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))


def put(name, x):
    OUT.mkdir(exist_ok=True)
    (OUT / name).write_text(json.dumps(x, indent=1, sort_keys=True), encoding="utf-8", newline="\n")


def tools():
    """norm, sh, jac of seedbrain01/sample.py, taken from its text: the script itself would run and write."""
    s, g = (ONE / "sample.py").read_text(encoding="utf-8"), dict(tokenize=tokenize, io=io, keyword=keyword, re=re)
    exec(s[s.index("def norm"):s.index("prot=[")], g)
    return g["norm"], g["sh"], g["jac"]


def population():
    return pickle.load(open(ONE / "private/eligible.pkl", "rb"))


def plan_():
    sys.path.append(str(P01 / "kit/NovoXpertAGI-Parallel-01/tools"))
    from seed_audit import Item, plan
    norm, sh, jac = tools()
    pool, groups = population(), read(TWO / "private/groups.json")
    exposed = set(read(ONE / "private/sample.json")["selected"])
    cal = read(THREE / "private/calibration-v02.json")
    calibration = {x["row"] if isinstance(x, dict) else x[0] for part in cal.values() for x in part} | {i for i, _ in read(TWO / "private/calibration.json")}
    reserved = [json.loads(l) for l in open(AUDIT / "private_candidates.jsonl", encoding="utf-8")]
    keys = {x["code_sha256"] for x in reserved}
    lid = lambda x: f"r{x['row']:06d}"
    rowsets = dict(protected=[x for x in pool if x["protected"] or x["sha"] in keys or x["row"] in {r["source_row"] for r in reserved}])
    closed = {lid(x) for x in rowsets["protected"]}
    rowsets["blocked"] = [x for x in pool if lid(x) in exposed | calibration and lid(x) not in closed]
    closed |= {lid(x) for x in rowsets["blocked"]}
    rowsets["pool"] = [x for x in pool if lid(x) in groups and lid(x) not in closed]
    fixed = [(lid(x), sh(x["q"])) for k in ("protected", "blocked") for x in rowsets[k]]
    items, words, bad = [], {}, 0
    for purpose, xs in rowsets.items():
        for x in xs:
            try:
                f = ast.parse(x["code"]).body[0]                               # static parsing only
                task = f"task:{f.name.lower()}/{len(f.args.args)}"
            except (SyntaxError, AttributeError, IndexError):
                bad += 1
                task = "task:unparsed/" + x["sha"]
            i = lid(x)
            words[i] = sh(x["q"])
            g = ["exact:" + x["sha"], "prompt:" + H(" ".join(x["q"].lower().split())), "norm:" + H(norm(x["code"])), task, *(["group:" + groups[i]] if i in groups else [])]
            g += [f"near:{i}"] if purpose != "pool" else [f"near:{j}" for j, s in fixed if jac(words[i], s) >= .5]
            items.append(Item(i, tuple(g), purpose))
    missing = [r for r in reserved if r["code_sha256"] not in {x["sha"] for x in rowsets["protected"]}]
    items += [Item("oci:" + r["local_id"], ("exact:" + r["code_sha256"],), "protected") for r in missing]
    p = plan(items, limit=12)
    sel = p.selected
    info = dict(p.counts, unparsed=bad, reserved_examples=len(reserved), reserved_found_in_pool=len(reserved) - len(missing), exposed_rows=len(exposed), calibration_rows=len(calibration), selected_overlap_with_closed=len(set(sel) & closed), selected_groups=len({groups[i] for i in sel}),
                most_prompt_similarity_to_closed=round(max((jac(words[i], s) for i in sel for _, s in fixed), default=0), 3), most_prompt_similarity_inside=round(max((jac(words[a], words[b]) for n, a in enumerate(sel) for b in sel[:n]), default=0), 3))
    with open(AUDIT / "audit.csv", encoding="utf-8-sig", newline="") as h:
        rows = list(csv.DictReader(h))
    info["audit_ledger"] = dict(rows=len(rows), kinds=dict(Counter(r["source_kind"] for r in rows)), status=dict(Counter(r["status"] for r in rows)), human_reviews=sum(bool(r["reviewer_a"].strip() or r["reviewer_b"].strip()) for r in rows))
    put("selected.local.json", dict(selected=sel))
    put("intake-plan.json", dict(source=dict(name="nvidia/OpenCodeInstruct", revision="8f3ba5ba", permissions=dict(static_analysis="yes", frozen_inference="yes", training="no, recorded exclusion", executing_dataset_code="prohibited", redistribution="not reviewed"), licence_on_card="CC BY 4.0"), counts=info))
    print(json.dumps(info))


def reader_side():
    sys.path[:0] = [str(ONE / "product")]
    from core.orchestration.profile import PROFILE
    from core.orchestration.reader import ErgtReader, Region
    return PROFILE, ErgtReader, Region


def infer():
    """The steps of seedbrain01/infer2.py with the output in this lane."""
    PROFILE, ErgtReader, Region = reader_side()
    R = ErgtReader(home=str(ONE / "worker/home-22201-J"), python=sys.executable, timeout=600)
    pool, path = {f"r{x['row']:06d}": x for x in population()}, OUT / "readings.local.jsonl"
    done = {json.loads(l)["id"] for l in open(path, encoding="utf-8")} if path.exists() else set()
    with open(path, "a", encoding="utf-8", newline="\n") as h:
        for i in read(OUT / "selected.local.json")["selected"]:
            if i not in done:
                t = time.time()
                r = asdict(R.read(Region(i, pool[i]["code"], PROFILE)))
                h.write(json.dumps(dict(id=i, seconds=round(time.time() - t, 2), result=r)) + "\n")
                h.flush()
                print(len(done) + 1, r["status"], r["reason"], round(time.time() - t, 1), "s", flush=True)
                done.add(i)


def report():
    import os
    sys.path[:0] = [str(ONE)]
    os.chdir(LANE)
    import graph                                                             # definitions only; reads its private folder, writes nothing on import
    out, relations = [], Counter()
    for l in open(OUT / "readings.local.jsonl", encoding="utf-8"):
        d = json.loads(l)
        r, bs = d["result"], (d["result"]["reading"] or {}).get("bindings", [])
        parsed = graph.syntax_checker(graph.pool[d["id"]]["code"]) is not None
        if r["status"] != "proposed":
            status, ev, adm = "unsupported profile" if r["status"] == "unsupported_task" or "unsupported" in r["reason"] else "reader abstained" if r["reason"] == "reader_abstained" else "reader failure", [], None
        elif not parsed:
            status, ev, adm = "parse failure", [], None
        else:
            a = graph.assess(d["id"], r)
            ev, adm = a["events"], a["admission"]
            v = {e["verification"] for e in ev}
            status = "no event" if not ev else "conflict" if "contradicted" in v else "independently checked (syntax only)" if v == {"confirmed"} else "unverified"
        relations.update((e["relation"], e["verification"]) for e in ev)
        out.append(dict(row=len(out), status=status, reason=r["reason"], typed_spans=sum(b["relation"] == "type" for b in bs), typed_relations=len(ev), admitted=bool(adm and adm[0] == "admitted"), seconds=d["seconds"]))
    c = Counter(x["status"] for x in out)
    usable, checked = sum(x["typed_relations"] > 0 for x in out), c["independently checked (syntax only)"]
    enough = usable >= 8 and checked >= 6
    counts = read(OUT / "intake-plan.json")["counts"]
    put("intake-report.json", dict(selected=len(out), statuses=dict(c), rows=out, relations={f"{a}: {b}": n for (a, b), n in sorted(relations.items())}, usable_traces=usable, needed_usable=8, independently_checked=checked, needed_checked=6, admitted=sum(x["admitted"] for x in out), expand_to_64=enough,
        checker="adapters/readers/keyed_filter.py: syntax_checker, a parser-level check. It is no reader and no independent origin.", first_missing_transition="guards_update(test -> update) with polarity and update kind, see <local>", durable_writes=0, real_data_numerator=0))
    free = counts["eligible_groups"] - counts["selected"]
    need = dict(train=64, dev=16, sealed=32)
    put("training-manifest.json", dict(status="PREPARED, NOT RUN", needed_families=need, needed_total=sum(need.values()), eligible_unlabelled_groups_beyond_intake=free, families_with_reviewed_labels=0, missing_reviewed_families=sum(need.values()), seeds=[22201, 22202], updates=128, checkpoints=[32, 64, 128], select_by="dev only",
        arms=["frozen baseline", "retrained readout on frozen states", "smallest native update for the failed transition"], blockers=["training on this corpus is excluded by a recorded decision (<finding>) and the data plan", "no approved label schema", "no reviewed labels", "20 control slots are placeholders", "no approved harness that may execute corpus code"],
        command="python -B <approved trainer> --manifest training-manifest.json --seed 22201 --updates 128 --checkpoints 32,64,128 --select dev      (no such trainer is approved; the command names the interface only)"))
    print(json.dumps({k: v for k, v in read(OUT / "intake-report.json").items() if k != "rows"}))


if __name__ == "__main__":
    if sys.argv[1] == "infer":
        sys.path.insert(0, str(P01 / "lib"))
        import heavy
        with heavy.slot("seed: intake inference", LANE / "USAGE.jsonl"):
            infer()
    else:
        dict(plan=plan_, report=report)[sys.argv[1]]()
