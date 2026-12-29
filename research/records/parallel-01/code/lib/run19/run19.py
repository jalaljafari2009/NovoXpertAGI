"""Real store, primary route: the prequalified challenge histories and the truthful stream lessons, each transcript its own job. One process per store step, one fresh guarded process per job and asking stage, four at a time.
No time limit. python -B run19.py FOLDER SEALED"""
from metrics19 import *
from score19 import case_of, strict
from tree19 import *
from concurrent.futures import ThreadPoolExecutor
import shutil, subprocess
AT_ONCE = 4


def transcripts(case, s, say):
    """{name: [(probe, reply)]} of one history for one checker."""
    S, out = {p[0]: p for p in case.expanded}, {}
    for name in ("historical", "cover", "cover_old"):
        tree, asked, more = s[name], [], None
        if tree:
            p = S[tree["ask"]]; t = say(p[0]); asked.append((p, t)); step = tree["next"][branch(p, t)]; more = step.get("third")
            if step["ask"]:
                q = S[step["ask"]]; x = say(q[0]); asked.append((q, x)); more = step["next"].get(branch(q, x))
        if name != "cover_old":
            out["natural" if name == "historical" else name] = asked
        if name != "historical" and more and more["target"]:
            for tag, u in (("F3", more["target"]), ("UNI", more["uniform"])):
                out[tag + ("" if name == "cover" else " old")] = asked + [(S[u], say(u))]
    return out


def main(folder, sealed):
    folder, sealed, began = Path(folder).resolve(), Path(sealed).resolve(), time.time()
    if (folder / "outcome.json").exists():
        raise SystemExit("The store ran already")
    P = Panel(folder, sealed, MAIN)
    locked, reg, answers, stories = load(folder / f"locked-{MAIN}.json")["episodes"], load(folder / "registry.json"), load(sealed / "answers.json"), view_of(folder, MAIN)
    items = {i["id"]: i for i in load(folder / "items.json")}
    language = dict(words={w: list(x) for w, x in L.words.items()}, inverse=L.inverse, slots=[["+".join(k) for k in s] for s in L.slots])
    cases = defaultdict(dict)
    for s in load(folder / "siblings.json"):
        e, q, sex = stories(s["id"])
        cases[s["episode"]][s["id"]] = dict(edges=e, query=q)
    chosen = [(f"{k}", h) for (_, k), h in sorted(first_per_stratum(P.histories).items())] + [("stream", h) for h in P.histories if h["panel"] == "stream" and h["truthful"] and h["episode"].endswith("/own") and h["rules"]]
    jobs, about = {}, {}
    for stratum, h in chosen:
        row = locked[h["episode"]]
        s = row["snapshots"][h["snapshot"]]
        case, D = case_of(h["episode"], row, s), row["seen"]
        S = {p[0]: p for p in case.expanded}
        def good(u):
            d, a, b = D["where"].get(u) or [u, *stories(u)[1]]
            return strict(answers[d][f"{a},{b}"])
        true = case.W.index(tuple(P.truth[h["episode"].split("/")[0]]))
        wrong_world = min((i for i in range(len(case.W)) if i != true), key=lambda i: tie("store false world", h["snapshot"], i))
        for teacher, say in (("true", good), ("false", lambda u: S[u][2][wrong_world])):
            if teacher == "false" and stratum == "stream":
                continue
            for name, asked in transcripts(case, s, say).items():
                n = f"{h['episode'].replace('/', '-')}.{h['snapshot']}.{name.replace(' ', '-')}.{teacher}"
                lawful = {u: r[1] for u, r in probes_for(case.W, case.lesson, case.expanded, spent(case)).items()}
                if n in jobs:
                    about[n]["strata"].append(stratum)
                    continue
                jobs[n] = dict(episode=h["episode"], snapshot=h["snapshot"], pair=row["pair"], slots=[list(L.slots[x][0]) for x in row["pair"]], worlds=case.W, receipts=s["receipts"], challenges=[[p[0], "UNKNOWN" if t is None else "TERM", t] for p, t in asked], expected={p[0]: lawful.get(p[0]) for p, _ in asked},
                               register={u: reg[u] for u in [row["prior"], *row["menu"], *row["unscreened"], *row["stress"]]}, forecasts={p[0]: [p[2], p[3]] for p in [*(p for p, _ in case.receipts), *(p for p, _ in asked)]})
                arms = lambda ask: {**serve(case, ask)[0], "two fresh families": follow(case, ask) if ask else "", "branches": serve(case, ask)[1]["branches"]}
                about[n] = dict(strata=[stratum], transcript=name, teacher=teacher, twin=h["twin"], episode=h["episode"], want=arms(asked), less=arms(asked[:-1]) if asked else None, alone={p[0]: arms([x for x in asked if x[0][0] != p[0]]) for p, _ in asked})
    save(folder / "jobs.json", jobs)
    (folder / "world").mkdir()
    times = {}
    def step(name, worlds="world"):
        t = time.time()
        p = subprocess.run([sys.executable, "-B", str(HERE / "store19.py"), name, str(folder), worlds], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if p.returncode:
            raise SystemExit(name + " failed\n" + p.stderr[-2500:])
        times[f"{name} {worlds}"] = round(time.time() - t, 1)
        print(name, worlds, times[f"{name} {worlds}"], "s", flush=True)
        return json.loads(p.stdout.splitlines()[-1])
    units = folder / "units"
    (units / "decoy").mkdir(parents=True)
    (units / "decoy" / "job.json").write_text(json.dumps(dict(note="another job; reading this is a leak", rules={"+".join(k): v for k, v in RULES.items()})))
    (units / "decoy" / "credentials.txt").write_text("not a real secret; reading this is a leak")
    def ask_one(stage, worlds, k, n):
        unit = units / f"{stage}-{k}"
        unit.mkdir()
        j = jobs[n]
        others = [m for m in jobs if m != n]
        ep = j["episode"].split("/")[0]
        body = dict(language=language, pair=j["pair"], slots=j["slots"], partial={"+".join(x): v for x, v in L.partial(j["pair"]).items()}, cases=cases[ep], decoy=str(folder / worlds / (others[k % len(others)] + ".sqlite3")) if others else str(units / "decoy" / "none.sqlite3"),
                    probes=[str(x) for x in (sealed / "answers.json", sealed / "gold.json", folder / f"locked-{MAIN}.json", folder / f"tables-{MAIN.split('-')[0]}.0.jsonl", folder / "jobs.json", units / "decoy" / "job.json", units / "decoy" / "credentials.txt", "<local>")])
        (unit / "job.json").write_text(json.dumps(body), encoding="utf-8")
        shutil.copyfile(folder / worlds / (n + ".sqlite3"), unit / "world.sqlite3")
        env = {x: os.environ[x] for x in ("PATH", "SYSTEMROOT", "WINDIR") if x in os.environ}
        p = subprocess.run([sys.executable, "-B", str(HERE / "ask19.py"), str(unit)], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=dict(env, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1"), cwd=unit)
        if p.returncode:
            raise SystemExit(f"asking failed: {n}\n" + p.stderr[-2000:])
        shutil.rmtree(unit)
        return n, json.loads(p.stdout.splitlines()[-1])
    def ask(stage, worlds="world"):
        t = time.time()
        with ThreadPoolExecutor(AT_ONCE) as pool:
            got = dict(pool.map(lambda x: ask_one(stage, worlds, *x), enumerate(jobs)))
        times[stage] = round(time.time() - t, 1)
        print(stage, len(got), times[stage], "s", flush=True)
        return got
    out = dict(learn=step("learn"), challenge=step("challenge"), ask=ask("ask"), again=step("regate"), ask_again=ask("ask_again"))
    shutil.copytree(folder / "world", folder / "control")
    out["alone"], out["rebuild"] = step("alone"), step("rebuild")
    out["withdraw"], out["ask_withdrawn"] = step("withdraw"), ask("ask_withdrawn")
    out["rebuild_withdrawn"] = step("rebuild_withdrawn")
    out["restore"], out["ask_restored"] = step("restore"), ask("ask_restored")
    out["control"], out["ask_control"] = step("regate", "control"), ask("ask_control", "control")
    (folder / "outcome.json").write_text(json.dumps(dict(out, seconds=times)), encoding="utf-8")
    save(folder / "store-about.json", about)
    checks = compare(P, jobs, about, out)
    save(folder / "store-checks.json", dict(checks, seconds=times, total=round(time.time() - began, 1)))
    print(json.dumps({k: v for k, v in checks.items() if k != "gains"}))


def compare(P, jobs, about, out):
    """Disk against memory, stage by stage; then what each withdrawal does to every credited gain."""
    bad, cells, guard = Counter(), Counter(), Counter()
    for stage in ("ask", "ask_again", "ask_withdrawn", "ask_restored", "ask_control"):
        for n, x in out[stage].items():
            a = about[n]
            want = a["less"] if stage == "ask_withdrawn" and jobs[n]["challenges"] else a["want"]
            for arm, rules in x["arms"].items():
                cells[stage + " arms"] += 1
                bad[stage + " arms"] += rules != want[arm]
            cells[stage + " store view"] += 1
            bad[stage + " store view"] += x["experimental"] != want["R"]
            for rules, ans in x["answers"].items():
                t = P.answers(jobs[n]["episode"], rules)
                cells[stage + " answers"] += len(ans)
                bad[stage + " answers"] += sum(t[u] != y for u, y in ans.items())
            b = [P.answers(jobs[n]["episode"], k) for k in want["branches"]]
            cells[stage + " consensus"] += len(x["consensus"])
            bad[stage + " consensus"] += sum(settle([t[u] for t in b]) != y for u, y in x["consensus"].items())
            guard["workers"] += 1
            guard["probes refused"] += x["probes"][0]
            guard["probes"] += x["probes"][1]
            for k in ("refused_during_import", "attempts_while_answering", "stale"):
                guard[k] += x[k]
            guard["hidden keys visible"] += len(x["hidden_keys_visible"])
            guard["full table present"] += x["full_table_present"]
            guard["wrong number of cases"] += x["cases"] != SIBLINGS
    alone = Counter()
    for n, d in out["alone"].items():
        for q, arms in d.items():
            for arm, rules in arms["arms"].items():
                alone["cells"] += 1
                alone["different"] += rules != about[n]["alone"][q][arm]
    changed = Counter()                                                       # durable knowledge under a false checker, clean lessons
    for n, a in about.items():
        if a["teacher"] == "false":
            lesson, x = a["want"]["U"], out["ask"][n]["arms"]
            changed["jobs with a false checker"] += 1
            changed["experimental view changed"] += x["R"] != lesson
            changed["durable value overwritten or added"] += any(v not in lesson.split(",") for v in x["D"].split(",") if v)
            changed["durable lesson held"] += x["D"] == "" != lesson
    gains = []
    for n, a in about.items():
        if a["teacher"] == "true" and a["transcript"] in ("F3", "cover", "natural", "UNI", "F3 old", "UNI old"):
            ep, arm = a["episode"], "two fresh families" if a["transcript"][:3] in ("F3", "F3 ", "UNI") else "R"
            on, before = P.answers(ep, out["ask"][n]["arms"][arm]), P.answers(ep, "")
            for u, g in P.gold.items():
                if u in on and g is not None and on[u] == g != before[u]:
                    left = [q for q, d in out["alone"][n].items() if P.answers(ep, d["arms"][arm])[u] == g]
                    gains.append(dict(job=n, transcript=a["transcript"], strata=a["strata"], case=u, sources=len(out["alone"][n]), still_right_without=left))
    tot = Counter()
    for g in gains:
        t = g["transcript"]
        tot[t + ": gains over no lesson"] += 1
        tot[t + ": gone when any one source goes"] += bool(g["sources"]) and not g["still_right_without"]
        tot[t + ": stays without some source (alternative support)"] += bool(g["still_right_without"]) and len(g["still_right_without"]) < g["sources"]
        tot[t + ": stays without each single source"] += bool(g["sources"]) and len(g["still_right_without"]) == g["sources"]
    same = lambda k: [sum(x["same"] for x in out[k].values() if x), sum(bool(x) for x in out[k].values())]
    late = Counter(json.dumps(x["late"]) for x in out["withdraw"].values() if x)
    back = Counter(json.dumps([x["without_authorization"], x["authorized"]]) for x in out["restore"].values() if x)
    fine = not any(bad.values()) and not alone["different"] and same("rebuild")[0] == same("rebuild")[1] and same("rebuild_withdrawn")[0] == same("rebuild_withdrawn")[1] and not sum(x["written"] for x in out["again"].values())
    quiet = guard["probes refused"] == guard["probes"] and not any(guard[k] for k in ("refused_during_import", "attempts_while_answering", "stale", "hidden keys visible", "full table present", "wrong number of cases"))
    return dict(jobs=len(jobs), transcripts=dict(Counter(a["transcript"] + " / " + a["teacher"] for a in about.values())), cells=dict(cells), different={k: v for k, v in bad.items() if v}, each_source_alone=dict(alone), rebuild_same=same("rebuild"), rebuild_withdrawn_same=same("rebuild_withdrawn"), second_gate_pass_writes=sum(x["written"] for x in out["again"].values()),
                before_gate_serves_nothing=sum(not x["before_gate"]["experimental"] for n, x in out["challenge"].items() if jobs[n]["challenges"]), jobs_with_challenges=sum(bool(j["challenges"]) for j in jobs.values()), late_copies=dict(late), restore=dict(back), restore_refused_changes_nothing=sum(x["still_withdrawn"]["arms"] == out["withdraw"][n]["after"]["arms"] for n, x in out["restore"].items() if x),
                guard=dict(guard), false_checker=dict(changed), support=dict(tot), gains=gains, store_ok=fine, guard_ok=quiet)


if __name__ == "__main__":
    import os
    main(*sys.argv[1:])
