"""Four sites and a courier on every episode. Finished episodes are kept, KINTYPE the same command resumes. Single-host simulation.
python -B drive_coll.py lock SPLIT       forecasts and all choices, before any reply; opens no sealed file
python -B drive_coll.py recheck SPLIT    forecasts and choices again by the native solver and the kit's chooser
python -B drive_coll.py learn SPLIT      replies, packets, answers, cold start, late withdrawal, rebuild"""
from lane import *
import heavy, packet, procs, shutil
from procs import Proc, key_of, lineage, make_site, publisher, swap
SITES = "ABC"


class Desk:
    """What the evaluator needs to furnish the sites: read links and questions. No label."""

    def __init__(self, split):
        self.s = SPLITS[split]
        self.folder = self.s["folder"]
        self.eps = load(self.folder / "episodes.json")
        self.stories, self.reg = view_of(self.folder, ROUTE), load(self.folder / "registry.json")
        self.siblings = defaultdict(list)
        for x in load(self.folder / "siblings.json"):
            self.siblings[x["episode"]].append(x["id"])
        self.who = {s: publisher(self.s["salt"], s) for s in "ABCD"}
        self.keys = {s: key_of(self.s["salt"], s) for s in "ABCD"}

    def furnish(self, ep, home):
        """The folders A, B, C, D, X (the 24 shared stories as D's own) and E (the union in one process)."""
        shutil.rmtree(home, ignore_errors=True)
        pair, W = tuple(ep["pair"]), list(product(*ep["domains"]))
        sc, body = procs.scope_of([L.slots[s] for s in pair], W, SEMANTICS, __import__("reader").READERS[READER])
        scopes = {sc: dict(body, slots=list(pair))}
        tongue = procs.language(L.words, L.inverse, L.slots, L.partial(pair))
        owner = {u: s for s, us in ep["sites"].items() for u in us} | {u: "D" for u in ep["local"]}
        place = {u: i % DONORS for i, u in enumerate(ep["order"])}
        def donors(ids, as_=None):
            return {u: dict(root=self.reg[u], edges=self.stories(u)[0], query=self.stories(u)[1], position=place[u], scope=sc, publisher=self.who[as_ or owner[u]], lineage=lineage(self.s["salt"], self.reg[u])) for u in ids}
        cases = {u: dict(edges=self.stories(u)[0], query=self.stories(u)[1], root=self.reg[u]) for u in sorted(self.siblings[ep["episode"]])}
        def register(as_=None):
            return dict(publishers={self.who[s]: dict(key=self.keys[s], mechanism="simulated-teacher", ancestry=ANCESTRY) for s in "ABCD"}, scopes=scopes,
                        origins={self.reg[u]: dict(publisher=self.who[as_ or owner[u]], lineage=lineage(self.s["salt"], self.reg[u]), revision=1, scope=sc) for u in ep["order"]})
        for s in SITES:
            reg = register()
            reg["publishers"] = {self.who[s]: reg["publishers"][self.who[s]]}                  # a donor site knows only its own key
            make_site(home / s, dict(site=s, publisher=self.who[s], donors=donors(ep["sites"][s]), cases={}, language=tongue), reg, self.keys[s])
        make_site(home / "D", dict(site="D", publisher=self.who["D"], donors=donors(ep["local"]), cases=cases, language=tongue), register(), self.keys["D"])
        make_site(home / "X", dict(site="X", publisher=self.who["D"], donors=donors(ep["shared"], "D"), cases=cases, language=tongue), register("D"), self.keys["D"])
        make_site(home / "E", dict(site="E", publisher=self.who["D"], donors=donors(ep["shared"]), cases=cases, language=tongue), register(), self.keys["D"])
        return sc


def lock(split):
    s, d = begin(split), Desk(split)
    out = d.folder / "locked"
    out.mkdir(exist_ok=True)
    for ep in d.eps:
        name = ep["episode"]
        if (out / f"{name}.json").exists():
            continue
        with heavy.slot(f"coll: lock {split} {name}"):
            home = d.folder / "sites" / name
            sc, S = d.furnish(ep, home), {}
            S = {x: Proc("node.py", home / x) for x in "ABCDX"}
            courier, cost, sent = Proc("courier.py", home), {}, 0
            for x, p in S.items():
                cost[x] = p("forecast", publish=x in SITES)
            for x in SITES:
                sent += (got := courier("carry", kind="summary", source=x, name="summary.json", target="A"))["bytes"]
            files = [f"{x}-summary.json" for x in SITES]
            plans = dict(shared=S["A"]("select", arms=["split", "pair", "first"], scope=sc, salt=choose_salt(name), inputs=files), local=S["D"]("select", arms=["split", "pair", "first"], scope=sc, salt=choose_salt(name)), exact=S["X"]("select", arms=["split"], scope=sc, salt=choose_salt(name)))
            for p in (*S.values(), courier):
                p.stop()
            shutil.copyfile(home / "X/forecast.json", home / "E/forecast.json")
            E = Proc("node.py", home / "E")
            E("recall")
            plans["central"] = E("select", arms=["split"], scope=sc, salt=choose_salt(name))
            E.stop()
            same = plans["exact"]["plans"]["split"] == plans["central"]["plans"]["split"] == plans["shared"]["plans"]["split"]
            body = dict(episode=name, block=ep["twin"], scope=sc, plans={k: v["plans"] for k, v in plans.items()}, same_choice=same)
            tmp = out / f"{name}.part"
            save(tmp, dict(body, digest=digest(body), cost=dict(forecast=cost, choose={k: v["seconds"] for k, v in plans.items()}, summary_bytes=sent)))
            tmp.replace(out / f"{name}.json")
        print(name, "locked, same choice in shared, exact and central:", same, flush=True)
    save(d.folder / "lock-digest.json", digest([load(out / f"{e['episode']}.json")["digest"] for e in d.eps]))


def locked(d, name):
    x = load(d.folder / "locked" / f"{name}.json")
    if digest({k: v for k, v in x.items() if k not in ("digest", "cost")}) != x["digest"]:
        raise SystemExit("The lock changed")
    return x


def recheck(split):
    """The forecasts of the sites used the small solver; here the native solver and the untouched chooser repeat everything."""
    import forecasts
    s, d, bad, out = begin(split), Desk(split), Counter(), {}
    with heavy.slot(f"coll: recheck {split}"):
        for ep in d.eps:
            name, x = ep["episode"], locked(d, ep["episode"])
            D = forecasts.desk(ep, d.stories, d.reg, ep["order"])
            W, P = tuple(map(tuple, D["worlds"])), {u: forecasts.to_policy(p) for u, p in D["standard"].items()}
            for site, ids in (*ep["sites"].items(), ("D", ep["local"]), ("X", ep["shared"])):
                got = load(d.folder / "sites" / name / site / "forecast.json")
                bad["forecasts"] += sum([list(P[u].terms), [sorted(t) for t in P[u].traces]] != got[u] for u in ids) + (set(got) != set(ids))
            for pool, ids in (("shared", ep["shared"]), ("local", ep["local"])):
                for arm in ("split", "pair", "first"):
                    a, b, v = policy.choose(W, [P[u] for u in ids[::2]], [P[u] for u in ids[1::2]], arm, choose_salt(name))
                    bad["choices"] += x["plans"][pool][arm] != dict(a=a.uid, b=b.uid, value=[v.numerator, v.denominator])
            bad["identity"] += not x["same_choice"]
            out[name] = D
    save(d.folder / "desk.json", out)
    save(d.folder / "recheck.json", dict(bad, episodes=len(d.eps)))
    print("recheck", dict(bad))
    if any(bad.values()):
        raise SystemExit("The second computation differs")


class Teacher:
    """Evaluator: opens sealed references only after the whole panel is locked and rechecked."""

    def __init__(self, d):
        import mini_kin, oracle
        if any(load(d.folder / "recheck.json").get(k) for k in ("forecasts", "choices", "identity")) or load(d.folder / "lock-digest.json") != digest([locked(d, e["episode"])["digest"] for e in d.eps]):
            raise SystemExit("No reply without a complete lock")
        self.o, self.gold = oracle.Oracle(d.s["sealed"], d.folder), load(d.s["sealed"] / "gold.json")["stories"]
        self.solver, self.allowed, self.calls = mini_kin.make(L.words, L.word_of), {u for e in d.eps for p in locked(d, e["episode"])["plans"].values() for x in p.values() for u in (x["a"], x["b"])}, 0

    def __call__(self, uid, twice=False):
        if uid not in self.allowed:
            raise SystemExit("This question is not in the lock")
        self.calls += 1 + twice
        a = self.o.raw_reply(uid)
        if twice:                                                                       # the second interpreter with the same table: dependent, no second origin
            a = a if a == self.solver([tuple(e) for e in self.gold[uid]["edges"]], *self.o.place(uid), RULES)["answer"] else None
        return a


def position_key(state, scope, coordinates):
    c = state[scope]["candidate"]
    return key({j: c[r] for j, r in enumerate(coordinates) if r in c})


def episode(d, ep, teach):
    name, x, home = ep["episode"], locked(d, ep["episode"]), d.folder / "sites" / ep["episode"]
    sc, D_ = x["scope"], load(home / "D/register.json")
    coordinates, stores = D_["scopes"][sc]["coordinates"], home / "arms"
    stores.mkdir(exist_ok=True)
    line = lambda u: lineage(d.s["salt"], d.reg[u])
    owner = {u: s for s, us in ep["sites"].items() for u in us}
    plan = {a: x["plans"][p][c] for a, (p, c) in PLAN.items()}
    P, courier = {s: Proc("node.py", home / s) for s in "ABCDXE"}, Proc("courier.py", home)
    rows_, guards = {}, {}
    outside = [str(d.s["sealed"] / "gold.json"), str(d.folder / "items.json"), str(d.folder / "locked" / f"{name}.json")]
    if not all(Path(p).exists() for p in outside):
        raise SystemExit("A planted path does not exist")
    for s, p in P.items():
        p("recall")
        p("init")
        other = "A" if s != "A" else "D"
        guards[s] = [p.refused_at_start, *p("probe", paths=[*outside, str(home / other / "config.json")], bases=[str(home / other / "store.sqlite3")])]
        p("close")
        shutil.copyfile(home / s / "store.sqlite3", stores / f"{s}-0.sqlite3")
        shutil.copyfile(home / s / "state.json", stores / f"{s}-0.json")
        p("open")
    guards["courier"] = [0, *courier("probe", paths=[*outside, str(home / "D/config.json"), str(home / "D/key.stub")], bases=[str(home / "D/store.sqlite3")])]
    def fresh(s, base=None):
        P[s]("close")
        swap(base or stores / f"{s}-0.sqlite3", home / s / "store.sqlite3")
        swap(stores / f"{s}-0.json", home / s / "state.json")
        P[s]("open")
    base = P["D"]("lookup", seen=[])
    rows_["no_lesson"] = dict(answers=base["answers"], calls=0, key="")
    for arm in STORE_ARMS:
        a, b = plan[arm]["a"], plan[arm]["b"]
        at, row = LOCAL.get(arm, "D"), dict(selected=[a, b], calls=4 if arm == "plus4" else 2, packets=0, bytes=0, relay_steps=0, known=0, outcomes=[])
        for s in {*(SITES if arm in SHARED else ()), at}:
            fresh(s)
        t = time.perf_counter()
        for u in (a, b):
            reply = teach(u, arm == "plus4")
            row["known"] += reply is not None
            if arm in SHARED:
                s = owner[u]
                got = P[s]("observe", uid=u, reply=reply, valid_until=HORIZON)
                if got["packet"]:
                    c = courier("carry", source=s, name=got["packet"], target="D")
                    row["packets"] += 1
                    row["relay_steps"] += 1
                    row["bytes"] += c["bytes"]
                    row["outcomes"].append(P["D"]("receive", name=c["name"])["status"])
                    P[s]("take_back", publisher=d.who[s], lineage=line(u), revision=1, scope=sc, uid=u)      # the notice waits in the outbox and is carried late
                    (home / s / "outbox" / f"{line(u)}.1.gone.json").replace(home / s / "outbox" / f"{arm}.{line(u)}.gone.json")
            else:
                got = P[at]("observe", uid=u, reply=reply, valid_until=HORIZON, own=True)
                row["outcomes"].append(got["status"])
        z = P[at]("serve")
        row.update(seconds=round(time.perf_counter() - t, 4), answers=z["answers"], proofs=z["proofs"], state=z["state"][sc], key=position_key(z["state"], sc, coordinates), donors=sorted({owner.get(u, "D") for u in (a, b)}))
        if arm == "shared_graph":
            P["D"]("flat_keep")
            f = P["D"]("flat_serve")
            rows_["shared_flat"] = dict(selected=[a, b], calls=2, answers=f["answers"], key=key({coordinates.index(r): v for r, v in f["rules"].items()}))
        P[at]("close")
        shutil.copyfile(home / at / "store.sqlite3", stores / f"{arm}.sqlite3")
        P[at]("open")
        rows_[arm] = row
    a, b = plan["D_graph"]["a"], plan["D_graph"]["b"]
    hit = P["D"]("lookup", seen=[[d.reg[u], list(d.stories(u)[1]), teach.o.raw_reply(u)] for u in (a, b)])
    rows_["D_cache"] = dict(selected=[a, b], calls=2, answers=hit["answers"], hits=hit["hits"], key="")
    refused = {s: p("refused") for s, p in P.items()}
    for p in (*P.values(), courier):                                                     # donors, teacher and courier are gone from here on
        p.stop()
    for s in "DXE":
        c = load(home / s / "config.json")
        save(home / s / "config.json", dict(c, donors={}))
        (home / s / "forecast.json").unlink(missing_ok=True)
        for f in (home / s / "inbox").iterdir():
            f.unlink()
    for arm in STORE_ARMS:
        at, row = LOCAL.get(arm, "D"), rows_[arm]
        swap(stores / f"{arm}.sqlite3", home / at / "store.sqlite3")
        swap(stores / f"{at}-0.json", home / at / "state.json")
        n = Proc("node.py", home / at)
        n("open")
        n("clock", now=3)
        cold = n("serve")
        row["restart_equal"] = cold["answers"] == row["answers"] and cold["state"][sc] == row["state"] and cold["proofs"] == row["proofs"]
        if arm == "shared_graph":
            rows_["shared_flat"]["restart_equal"] = n("flat_serve")["answers"] == rows_["shared_flat"]["answers"]
        for step, u in enumerate(row["selected"]):
            if step:
                n("close")
                swap(stores / f"{arm}.sqlite3", home / at / "store.sqlite3")
                n("open")
            n("clock", now=4)
            sent = True
            if arm in SHARED:
                file = f"{arm}.{line(u)}.gone.json"
                sent = (home / owner[u] / "outbox" / file).exists()
                if sent:
                    late = Proc("courier.py", home)
                    row["bytes_withdrawal"] = late("carry", source=owner[u], name=file, target="D")["bytes"]
                    late.stop()
                    n("receive", name=file)
            else:
                n("take_back", publisher=d.who["D"] if at != "E" else d.who[owner[u]], lineage=line(u), revision=1, scope=sc, own=True)
            left = n("descendants")[sc]
            advice = n("advice")
            z = n("serve")
            tag = ("first", "second")[step]
            row[f"without_{tag}"] = dict(sent=sent, key=position_key(z["state"], sc, coordinates), answers=z["answers"], dependent_rules_before_pass=len(left["rules"]), dependent_answers_before_pass=bool(left["answers"]), cached=len(advice["answers"]), rebuild_equal=n("rebuild", turn=step + 1)["same"])
            if arm == "shared_graph" and not step:
                f = n("flat_serve")
                rows_["shared_flat"]["without_first"] = dict(key=rows_["shared_flat"]["key"], answers=f["answers"])
        refused[arm] = n("refused")
        n.stop()
    good = all(r["restart_equal"] and r["without_first"]["rebuild_equal"] and r["without_second"]["rebuild_equal"] for a, r in rows_.items() if a in STORE_ARMS)
    return dict(episode=name, block=ep["twin"], scope=sc, guards=guards, refused=refused, arms=rows_), good


def learn(split):
    s, d = begin(split), Desk(split)
    teach, out = Teacher(d), d.folder / "episodes"
    out.mkdir(exist_ok=True)
    for ep in d.eps:
        name = ep["episode"]
        if (out / f"{name}.json").exists():
            continue
        with heavy.slot(f"coll: learn {split} {name}"):
            home, began = d.folder / "sites" / name, time.time()
            if (home / "arms").exists():                                                 # an interrupted try: furnish again and compute the same forecasts
                keep = {s: (home / s / "forecast.json").read_bytes() for s in "ABCDXE" if (home / s / "forecast.json").exists()}
                d.furnish(ep, home)
                for s in "ABCDXE":
                    if s in keep:
                        (home / s / "forecast.json").write_bytes(keep[s])
                    else:
                        p = Proc("node.py", home / s)
                        p("forecast")
                        p.stop()
            x, good = episode(d, ep, teach)
            x["seconds"] = round(time.time() - began, 1)
            save(out / f"{name}.part", x)
            (out / f"{name}.part").replace(out / f"{name}.json")
            if good:
                shutil.rmtree(home / "arms")
        print(name, {a: r["key"].count("=") for a, r in x["arms"].items()}, "restart and rebuild equal:", good, x["seconds"], "s", flush=True)


if __name__ == "__main__":
    dict(lock=lock, recheck=recheck, learn=learn)[sys.argv[1]](sys.argv[2])
