"""The chain, one process per step. python -B drive_integ.py STEP MODE [OUT]      STEP: explain choose verify carry alone scale risk score, or all. MODE: main, dev-0..dev-5, fixture.
Every step writes one locked file and refuses to run twice; `all` skips finished steps. No agent and no generated text takes part anywhere.
Single-host simulation: sites are processes, origins are simulated, one generator and one rule table stand behind every reply."""
from common_integ import *
import forecasts, packet, reference
from procs import Proc, key_of, make_site, publisher, swap
STEPS = ("explain", "choose", "verify", "carry", "alone", "scale", "risk", "score")
FILE = dict(explain="1-explain.json", choose="2-choose.json", verify="3-verify.json", carry="4-carry.json", alone="5-alone.json", scale="5-scale.json", risk="6-risk.json", score="7-score.json")
salt_of = lambda ep: "p01/integ|" + ep["episode"]
prediction = lambda p: [p.uid, p.root, list(p.terms), [sorted(t) for t in p.traces]]


def explain(src, out):
    """1. Forecasts of all donors from read links; the first donor whose reading leaves rival answers; which other questions separate the rivals, and through which slots."""
    from pair19 import probes_for
    a, b = src.ep
    desk = {e["episode"]: forecasts.desk(e, src.stories, src.reg, e["order"]) for e in (a, b)}
    D = desk[a["episode"]]
    W, S = [tuple(w) for w in D["worlds"]], D["standard"]
    first = next((u for u in a["order"] if len({t for t in S[u][2] if t is not None}) > 1), None)
    found = None
    if first:
        e, q, _ = src.stories(first)
        proofs, rival = [], {}
        for i, w in enumerate(W):
            tr = L.look(e, q, L.table(tuple(a["pair"]), dict(enumerate(w))))
            proofs.append(dict(world=i, answer=S[first][2][i], links_on_cheapest_derivation=tr.outcome["cost"], status=tr.outcome["status"], slots=S[first][3][i]))
            if tr.outcome["answer"] is not None:
                rival.setdefault(tr.outcome["answer"], i)
        others, separating = [S[u] for u in a["order"] if u != first], []
        for x, y in combinations(sorted(rival), 2):
            i, k = rival[x], rival[y]
            rows_ = probes_for(W, dict(enumerate(W[i])), others, {S[first][1]})
            differ = [j for j in range(len(W[i])) if W[i][j] != W[k][j]]
            separating.append(dict(worlds=[i, k], worlds_differ_in_slots=differ, questions=[dict(uid=u, expected_differs=True, slots_on_its_proofs=sorted(set(S[u][3][i]) | set(S[u][3][k])), slots_it_can_isolate=sorted(j for j, s in r[3].items() if s)) for u, r in sorted(rows_.items(), key=lambda z: a["order"].index(z[0])) if k in r[2]]))
        found = dict(donor=first, position=a["order"].index(first), rival_answers=len(rival), per_world=proofs, separating=separating,
                     reason="A question separates two rivals when both worlds give it a definite answer and the answers differ; that needs a slot in which the worlds differ on one of its cheapest proofs.")
    return dict(episodes=[e["episode"] for e in (a, b)], donors=len(a["order"]) + len(b["order"]), donors_with_rival_answers=sum(len({t for t in S[u][2] if t is not None}) > 1 for u in a["order"]), explanation=found, desk=desk)


def choose(src, out):
    """2. Both observations before any reply: the joint choice, and two comparators. All candidate pairs with their value stay on record."""
    x, a = opened(out / FILE["explain"]), src.ep[0]
    D = x["desk"][a["episode"]]
    W, P = tuple(map(tuple, D["worlds"])), predictions(D)
    one, two = [P[u] for u in a["order"][::2]], [P[u] for u in a["order"][1::2]]
    matrix = {(p.uid, q.uid): policy.pair_value(W, p, q) for p in one for q in two}
    split = {p.uid: sum(n * (sum(c.values()) - n) for n in c.values()) for p in one for c in [Counter(t for t in p.terms if t is not None)]}
    plans = {}
    for arm in ARMS_:
        p, q, v = policy.choose(W, one, two, arm, salt_of(a))
        plans[arm] = dict(a=p.uid, b=q.uid, value=[v.numerator, v.denominator])
    ask = any(matrix.values())                                             # no pair can admit a rule in any world: the controller asks nothing
    return dict(controller=CONTROLLER, static_script="first", asks=ask, abstained=not ask, why=None if ask else "no pair of questions can admit a rule in any world", plans=plans, pairs=len(matrix), pairs_with_value=sum(v > 0 for v in matrix.values()),
                candidates=[dict(a=p, b=q, value=[v.numerator, v.denominator], split_a=split[p]) for (p, q), v in sorted(matrix.items(), key=lambda z: (-z[1], z[0]))])


class Teacher:
    """Evaluator. Answers only questions of the lock; every call is counted by purpose."""

    def __init__(self, src, lawful):
        self.say, self.lawful, self.calls = src.references()[0], set(lawful), Counter()

    def __call__(self, uid, why):
        if uid not in self.lawful:
            raise PermissionError("not a locked question")
        self.calls[why] += 1
        return self.say(uid)


def furnish(src, home):
    """Sites A and B own the two pools of episode 0, C the donors of episode 1, D none. D holds the read links of all targets."""
    shutil.rmtree(home, ignore_errors=True)
    salt, (a, b) = STATE["salt"], src.ep
    pair, W = tuple(a["pair"]), list(product(*a["domains"]))
    sc, body = procs.scope_of([L.slots[s] for s in pair], W, SEMANTICS, __import__("reader").READERS[READER])
    scopes, tongue = {sc: dict(body, slots=list(pair))}, procs.language(L.words, L.inverse, L.slots, L.partial(pair))
    owner = {u: SITE_OF_POOL[i % 2] for i, u in enumerate(a["order"])} | {u: "C" for u in b["order"]}
    who, keys_ = {s: publisher(salt, s) for s in "ABCD"}, {s: key_of(salt, s) for s in "ABCD"}
    line = {u: procs.lineage(salt, src.reg[u]) for u in owner}
    place = {u: i for e in (a, b) for i, u in enumerate(e["order"])}
    full = dict(publishers={who[s]: dict(key=keys_[s], mechanism="simulated-teacher", ancestry=ANCESTRY) for s in "ABCD"}, scopes=scopes, origins={src.reg[u]: dict(publisher=who[owner[u]], lineage=line[u], revision=1, scope=sc) for u in owner})
    for s in "ABC":
        mine = {u: dict(root=src.reg[u], edges=src.stories(u)[0], query=src.stories(u)[1], position=place[u], scope=sc, publisher=who[s], lineage=line[u]) for u in owner if owner[u] == s}
        # C also receives one packet of A to republish it, KINTYPE it must know A's key; the keys are fixtures
        make_site(home / s, dict(site=s, publisher=who[s], donors=mine, cases={}, language=tongue), dict(full, publishers={who[z]: full["publishers"][who[z]] for z in ("AC" if s == "C" else s)}), keys_[s])
    cases = {u: dict(edges=src.stories(u)[0], query=src.stories(u)[1], root=src.reg[u]) for e in src.ep for u in src.siblings[e["episode"]]}
    make_site(home / "D", dict(site="D", publisher=who["D"], donors={}, cases=cases, language=tongue), full, keys_["D"])
    return sc, owner, who, line


def alternatives(W, P, order, z):
    """For every admitted slot: the first donor of episode 1, in draw order, that would support it with one and the same answer in every world that is still possible. Forecasts only, asked once."""
    near, out = policy.neighbours(W), {}
    for j in sorted(z["candidate"]):
        for u in order:
            p, said = P[u], {P[u].terms[i] for i in z["alive"]}
            if len(said) == 1 and None not in said and all(j in p.traces[i] and any(p.terms[k] not in (None, p.terms[i]) for k in near[i, j]) for i in z["alive"]):
                out[j] = u
                break
    return out


def conflict_job(src, D, asked, z, order):
    """The labelled injected receipt: a lawful check of the lesson on an unspent story of episode 0, answered as in the hash-first false world that contradicts the lesson's expectation."""
    from pair19 import first, probes_for
    from durable import durable_ok  # noqa: F401  (01.10's module is present before the job is built)
    a = src.ep[0]
    W, S, lesson = [tuple(w) for w in D["worlds"]], D["standard"], {int(j): v for j, v in z["candidate"].items()}
    spent = {src.reg[u] for u, _ in asked}
    menu = [S[u] for u in order]
    probe = first(W, lesson, menu, spent)
    if probe is None:
        return None, "no unspent story can contradict the lesson"
    _, expected, separates, _ = probes_for(W, lesson, menu, spent)[probe]
    truth = tuple(RULES[L.slots[s][0]] for s in a["pair"])
    world = min((i for i in separates if W[i] != truth), key=lambda i: tie("injected world", a["episode"], i), default=None)
    if world is None:
        return None, "no false world contradicts the lesson"
    said, used = S[probe][2][world], [u for u, _ in asked] + [probe]
    from lane110 import ANCESTRY as WHO
    return dict(scope="kinship_text/p01-v110", episode=a["episode"], block=a["twin"], kind="integration", snapshot="integ", index=[world, world], pair=a["pair"], slots=[list(L.slots[j][0]) for j in a["pair"]], worlds=W, lesson=core17.key(lesson),
                receipts=[[u, t] for u, t in asked if t is not None], replies=[[probe, {"A": said, "B": said}, said]], register={u: src.reg[u] for u in used}, forecasts={u: S[u][2:] for u in used}, expected={probe: expected}, ancestry={c: sorted(WHO[c]) for c in "AB"}), None


def unit_language(pair):
    return dict(words={w: list(x) for w, x in L.words.items()}, inverse=L.inverse, slots=[["+".join(k) for k in s] for s in L.slots]), {"+".join(k): v for k, v in L.partial(pair).items()}


def verify(src, out):
    """3. Sites A and B reply about the two locked stories. The version set, the two-origin gate on a research fork, an injected conflict through the arms of 01.10. C prepares an alternative support."""
    if str(V110) not in sys.path:
        sys.path.append(str(V110))
    from durable import durable_ok, provisional_ok
    x, y, (a, b) = opened(out / FILE["explain"]), opened(out / FILE["choose"]), src.ep
    D, E = x["desk"][a["episode"]], x["desk"][b["episode"]]
    W, P, Q = tuple(map(tuple, D["worlds"])), predictions(D), predictions(E)
    home = out / "sites"
    sc, owner, who, line = furnish(src, home)
    teach = Teacher(src, {u for p in y["plans"].values() for u in (p["a"], p["b"])})
    S, courier = {s: Proc("node.py", home / s) for s in "ABC"}, Proc("courier.py", home)
    guards, sent, cross = {}, {}, Counter()
    for s, n in S.items():
        n("init")
        other = "B" if s == "A" else "A"
        guards[s] = [n.refused_at_start, *n("probe", paths=[*src.outside, str(home / other / "config.json")], bases=[str(home / other / "store.sqlite3")])]
        n("forecast", publish=s != "C")
        got = load(home / s / "forecast.json")
        cross["forecasts that differ from the native solver"] += sum(got[u] != [list(R[u].terms), [sorted(t) for t in R[u].traces]] for R in ((Q,) if s == "C" else (P,)) for u in got)
    guards["courier"] = [courier.refused_at_start, *courier("probe", paths=[*src.outside, str(home / "D/config.json")], bases=[str(home / "D/store.sqlite3")])]
    for s in SITE_OF_POOL:
        courier("carry", kind="summary", source=s, name="summary.json", target="A")
    again = S["A"]("select", arms=list(ARMS_), scope=sc, salt=salt_of(a), inputs=[f"{s}-summary.json" for s in SITE_OF_POOL])["plans"]
    cross["choices that differ from step 2"] += sum(again[k] != y["plans"][k] for k in ARMS_)
    if any(cross.values()):
        raise SystemExit("The sites compute something else: " + json.dumps(cross))
    asked, chain = [], y["plans"][CONTROLLER]
    def observe(s, u, reply):
        got = S[s]("observe", uid=u, reply=reply, valid_until=HORIZON)
        sent[u] = dict(site=s, status=got["status"], packet=got["packet"], root=src.reg[u])
        if got["packet"]:                                                  # the notice waits in the outbox and is carried late, when the site is gone
            sent[u]["notice"] = S[s]("take_back", publisher=who[s], lineage=line[u], revision=1, scope=sc, uid=u)["packet"]
    if y["asks"]:
        for u in (chain["a"], chain["b"]):
            asked.append((u, teach(u, "controller")))
            observe(owner[u], *asked[-1])
    z = resolve(W, P, asked) if asked else dict(alive=list(range(len(W))), candidate={}, corroborated={}, positive_roots={})
    more = {}
    extra = alternatives(W, Q, b["order"], z)
    teach.lawful |= set(extra.values())                                    # fixed by the rule above before any of their replies
    for j, u in extra.items():
        if u not in sent:
            observe("C", u, teach(u, "alternative support"))
        more[str(j)] = u
    copy_ = None
    if asked and sent[chain["a"]]["packet"]:                               # C sends a copy of the first event under its own name: the same origin
        name = sent[chain["a"]]["packet"]
        courier("carry", source=owner[chain["a"]], name=name, target="C")
        copy_ = S["C"]("republish", name=name, copy="late")["packet"]
    for n in (*S.values(), courier):
        n.stop()
    receipts = [policy.Receipt(P[u], t, "simulated-teacher", frozenset(ANCESTRY)) for u, t in asked]
    arms = {}
    for arm in ARMS_:
        p = y["plans"][arm]
        said = asked if arm == CONTROLLER else [(u, teach(u, "comparator " + arm)) for u in (p["a"], p["b"])]
        r = resolve(W, P, said) if said else z
        arms[arm] = dict(asked=[[u, t is not None] for u, t in said], alive=r["alive"], candidate={str(j): v for j, v in r["candidate"].items()}, positive_roots={str(j): v for j, v in r["positive_roots"].items()})
    injected = dict(status="not applicable", why="there is no candidate")
    if z["candidate"]:
        job, why = conflict_job(src, D, asked, z, a["order"])
        injected = conflict(src, out, job) if job else dict(status="not applicable", why=why)
    return dict(scope=sc, home="sites", owner={u: owner[u] for u in sent}, lineage={u: line[u] for u in sent}, publishers=who, sent=sent, copy=copy_, alternatives=more, asked=[[u, t] for u, t in asked], arms=arms, calls=dict(teach.calls), guards=guards, cross_checks=dict(cross),
                fork=dict(state="research fork, never durable", verification_origins=1, corroborated=False, provisional=provisional_ok(receipts), durable_ok=durable_ok(receipts, conflict=not z["alive"], replayed=False)), injected=injected)


def conflict(src, out, job):
    """The arms of 01.10 on their own store steps: learn, deliver, regate, then a guarded process that answers from both views."""
    from durable import durable_ok
    W = out / "conflict"
    shutil.rmtree(W, ignore_errors=True)
    (W / "world").mkdir(parents=True)
    job = json.loads(json.dumps(job))
    save(W / "jobs.json", {"injected": job})
    got = {s: descendant(V110 / "steps_v110.py", s, W / "jobs.json", W / "world")["injected"] for s in ("learn", "deliver", "regate", "rebuild")}
    unit, (language, partial), ids = W / "unit", unit_language(job["pair"]), src.siblings[src.ep[1]["episode"]]
    unit.mkdir()
    (W / "decoy.sqlite3").write_bytes(b"")
    save(unit / "job.json", dict(slots=job["slots"], pair=job["pair"], language=language, partial=partial, cases={u: dict(edges=src.stories(u)[0], query=src.stories(u)[1]) for u in ids}, probes=[*src.outside, str(W / "jobs.json")], decoy=str(W / "decoy.sqlite3")))
    shutil.copyfile(W / "world/injected.sqlite3", unit / "world.sqlite3")
    ask = descendant(V110 / "ask_v110.py", unit, cwd=unit)
    f = lambda u, t, m: policy.Receipt(policy.Prediction(u, job["register"][u], tuple(job["forecasts"][u][0]), tuple(map(frozenset, job["forecasts"][u][1]))), t, m, frozenset(job["ancestry"][m]))
    (probe, raw, agreed), = job["replies"]
    receipts = [f(u, t, "A") for u, t in job["receipts"]] + [f(probe, raw["B"], "B")]
    n = len(src.outside) + 4
    return dict(status="run", label="INJECTED by the evaluator: both checkers live in one false world for this probe; not an observation", probe=probe, world=job["index"][0], arms=got["regate"]["arms"], view_status=got["regate"]["status"], lesson=job["lesson"],
                experimental_changed=got["regate"]["arms"]["W"] != job["lesson"], nothing_stale_served=got["deliver"]["moved"]["arms"] is None and got["deliver"]["moved"]["served"] == {}, protected_held=got["learn"]["protected"] == got["deliver"]["moved"]["protected"] == got["regate"]["protected"] and ask["rules"]["protected"] == job["lesson"],
                rebuild_same=got["rebuild"]["same"], durable_ok=durable_ok(receipts, conflict=True), durable_ok_without_the_conflict_flag=durable_ok(receipts, conflict=False, replayed=True), guard=dict(probes=ask["probes"], expected=[n, n], while_answering=ask["attempts_while_answering"], hidden_visible=len(ask["hidden_keys_visible"]), full_table=ask["full_table_present"]),
                answers_that_differ_between_views=sum(ask["answers"]["experimental"][u] != ask["answers"]["protected"][u] for u in ids), targets=len(ids), answers=ask["answers"])


def rules_of(state, sc, home):
    names = load(home / "D/register.json")["scopes"][sc]["coordinates"]
    return {names.index(r): v for r, v in state[sc]["candidate"].items()}


def carry(src, out):
    """4. The candidate goes two ways: a snapshot in Seed's format to a second process without a teacher, and abstract events by the courier to D, which forms the rule itself or declines."""
    v, (a, b) = opened(out / FILE["verify"]), src.ep
    D = opened(out / FILE["explain"])["desk"][a["episode"]]
    W, P, sc, home = tuple(map(tuple, D["worlds"])), predictions(D), v["scope"], out / v["home"]
    main, pair = v["arms"][CONTROLLER], tuple(a["pair"])
    rid = lambda j: procs.rid(L.slots[pair[int(j)]][0])
    receipts = []
    for i, (u, t) in enumerate(v["asked"]):
        receipts.append(dict(episode=a["episode"], event=f"{a['episode']}/{i}", root=src.reg[u], known=t is not None, reply_digest=digest([RUN, u, t]), compatible=resolve(W, P, [(u, t)])["alive"], votes=[rid(j) for j, roots in main["positive_roots"].items() if src.reg[u] in roots], source_revision=1))
    save(out / "export-job.json", dict(scope=SCOPE, receipts=receipts, candidates=[dict(episode=a["episode"], slot=pair[int(j)], value=val, roots=main["positive_roots"][j]) for j, val in sorted(main["candidate"].items())]))
    shutil.rmtree(out / "snapshot", ignore_errors=True)
    made = descendant(CODE / "export_seed.py", out / "export-job.json", out / "snapshot")
    ids, unit = src.siblings[b["episode"]], out / "unit"
    if {src.reg[u] for u in ids} & {r["root"] for r in receipts}:
        raise SystemExit("A target shares a family with the lesson")
    shutil.rmtree(unit, ignore_errors=True)
    unit.mkdir()
    (out / "decoy.sqlite3").write_bytes(b"")
    language, partial = unit_language(pair)
    planted = [*src.outside, str(out / "export-job.json"), str(out / FILE["verify"]), str(CODE / "to_scale.py")]      # the last one: this lane's own code is outside the guard too
    save(unit / "job.json", dict(scope=SCOPE, semantics=made["semantics"], words=language["words"], inverse=language["inverse"], partial=partial, removed=[list(k) for s in pair for k in L.slots[s]], cases={u: dict(edges=src.stories(u)[0], query=src.stories(u)[1]) for u in ids}, probes=planted, decoy=str(out / "decoy.sqlite3")))
    cold = descendant(CODE / "guard_ask.py", out / "snapshot", unit)
    shutil.rmtree(unit)
    guard_ok = cold["probes"] == [len(planted) + 3] * 2 and not (cold["refused_during_import"] or cold["attempts_while_answering"] or cold["hidden_keys_visible"])
    courier, n, carried = Proc("courier.py", home), Proc("node.py", home / "D"), []
    guards = dict(D=[n.refused_at_start, *n("probe", paths=[*src.outside, str(home / "A/config.json")], bases=[str(home / "A/store.sqlite3")])])
    n("init")
    empty = n("serve")["answers"]
    for u, _ in v["asked"]:
        if v["sent"][u]["packet"]:
            c = courier("carry", source=v["sent"][u]["site"], name=v["sent"][u]["packet"], target="D")
            carried.append(dict(uid=u, name=c["name"], bytes=c["bytes"], outcome=n("receive", name=c["name"])))
    z = n("serve")
    refused = n("refused")
    n.stop(), courier.stop()
    rules, want = rules_of(z["state"], sc, home), {int(j): val for j, val in main["candidate"].items()}
    every = [u for e in src.ep for u in src.siblings[e["episode"]]]
    native = {k: answers_of(src, every, r, pair) for k, r in (("empty", {}), ("candidate", want))}
    return dict(snapshot=dict(files=sorted(p.name for p in (out / "snapshot").iterdir()), manifest_sha256=sha(out / "snapshot/MANIFEST.json"), rules=made["rules"], outcomes=made["outcomes"]), second_process=dict(targets=len(ids), answers=cold["answers"], rules=cold["rules"], guard=cold["probes"], guard_ok=guard_ok, teacher_calls=0),
                D=dict(carried=carried, declined=not rules, why=None if rules else "the events leave no slot with two origins", rules={str(j): r for j, r in rules.items()}, state=z["state"], answers=z["answers"], proofs=z["proofs"], empty=empty, guards=guards, refused_while_working=refused),
                checks=dict(rules_equal_the_gate=rules == want, D_empty_equals_native=empty == native["empty"], D_answers_equal_native=z["answers"] == native["candidate"], second_process_equals_native=all(cold["answers"][u] == native["candidate"][u] for u in ids), bytes=sum(c["bytes"] for c in carried)))


def alone(src, out):
    """5. A, B, C, the teacher and the courier are gone. D answers with its proof. Then the late withdrawals, late copies, and the same with an alternative proof. Expected states come from the set of delivered packets (reference.py)."""
    v, c = opened(out / FILE["verify"]), opened(out / FILE["carry"])
    sc, home, pair, reg = v["scope"], out / v["home"], tuple(src.ep[0]["pair"]), load(out / v["home"] / "D/register.json")
    base, ids = out / "D-base.sqlite3", sorted(u for e in src.ep for u in src.siblings[e["episode"]])
    shutil.copyfile(home / "D/store.sqlite3", base), shutil.copyfile(home / "D/state.json", out / "D-base.json")
    body = lambda site, name: load(home / site / "outbox" / name)
    delivered0 = [body(v["sent"][x["uid"]]["site"], x["name"]) for x in c["D"]["carried"]]
    changed = [u for u in ids if c["D"]["answers"][u] != c["D"]["empty"][u]]                  # structural: no label
    target = changed[0] if changed else None
    names, log, bad = reg["scopes"][sc]["coordinates"], [], []
    n = Proc("node.py", home / "D")
    n("open"), n("clock", now=CLOCK["cold"])
    cold = n("serve")
    checks = Counter()
    def look(tag, delivered, clock):
        z, want = n("serve"), reference.state(delivered, reg, clock)
        rules = {names.index(r): x for r, x in want[sc]["candidate"].items()}
        fine = dict(state_equals_reference=z["state"] == want, answers_equal_native=z["answers"] == answers_of(src, ids, rules, pair))
        for k, good in fine.items():
            checks[k] += 1
            if not good:
                bad.append(f"{tag}: {k}")
        return dict(tag=tag, rules={str(j): x for j, x in sorted(rules.items())}, supports={str(names.index(r)): s for r, s in z["state"][sc]["supports"].items()}, live=z["state"][sc]["live"], revoked=z["state"][sc]["revoked"], target_answer=z["answers"].get(target), target_proof=z["proofs"].get(target), answers=z["answers"], changed_against_empty=sum(z["answers"][u] != c["D"]["empty"][u] for u in ids))
    if not (cold["answers"] == c["D"]["answers"] and cold["state"] == c["D"]["state"] and cold["proofs"] == c["D"]["proofs"]):
        bad.append("cold restart differs")
    start = look("D alone after a cold restart", delivered0, CLOCK["cold"])
    order = [x["uid"] for x in c["D"]["carried"]]
    used = [names.index(p["rule"]) for p in c["D"]["proofs"].get(target, [])]
    def bring(site, name, seen):
        late = Proc("courier.py", home)                                    # the notice or the copy arrives from the outbox of a site that no longer runs
        got = late("carry", source=site, name=name, target="D")
        late.stop()
        seen.append(body(site, name))
        return n("receive", name=got["name"])
    def branch(tag, extra):
        """Withdraw the first support, then the second; after each the late copies. extra: events of episode 1 that arrive before."""
        n("close")
        swap(base, home / "D/store.sqlite3"), swap(out / "D-base.json", home / "D/state.json")
        n("open"), n("clock", now=CLOCK["withdrawal"])
        seen, steps = list(delivered0), []
        for u in extra:
            bring("C", v["sent"][u]["packet"], seen)
        steps.append(look("before", seen, CLOCK["withdrawal"]))
        for k, u in enumerate(order):
            got = bring(v["sent"][u]["site"], v["sent"][u]["notice"], seen)
            shown, advice = n("descendants")[sc], n("advice")
            steps.append(dict(look(f"support {k + 1} withdrawn", seen, CLOCK["withdrawal"]), withdrawn=src.reg[u], outcome=got, dependent_rules_before_any_pass=len(shown["rules"]), cached_answers_used=len(advice["answers"])))
            now = steps[-1]
            if any(now["answers"][w] != x for w, x in advice["answers"].items()):
                bad.append(f"{tag}: a cached answer outlives its support")
            late = [bring(v["sent"][u]["site"], v["sent"][u]["packet"], seen)] + ([bring("C", v["copy"], seen)] if k == 0 and v["copy"] else [])
            after = look(f"late copies after withdrawal {k + 1}", seen, CLOCK["withdrawal"])
            if any(after[x] != now[x] for x in ("rules", "answers", "live")):
                bad.append(f"{tag}: a late copy revived something")
            steps.append(dict(after, late=late))
        same = n("rebuild", turn=7)["same"]
        if not same:
            bad.append(f"{tag}: rebuild differs")
        return dict(extra=[src.reg[u] for u in extra], steps=steps, rebuild_same=same)
    one = branch("one support set", []) if order else None
    other = v["alternatives"].get(str(min(used))) if used else next(iter(v["alternatives"].values()), None)
    has = bool(other and v["sent"][other]["packet"])
    two = branch("alternative proof", [other]) if order and has else None
    n("close")
    refused = n("refused")
    n.stop()
    at = lambda br, tag: next(s for s in br["steps"] if s["tag"] == tag)
    survive = None
    if two and target:
        s0, s1 = at(two, "before"), at(two, "support 1 withdrawn")
        s2 = at(two, "support 2 withdrawn") if len(order) > 1 else None
        voted = any(len(s) > 1 for s in s0["supports"].values())
        survive = dict(alternative_formed=voted, survives_first=s1["target_answer"] == s0["target_answer"], falls_after_second=bool(s2) and s2["target_answer"] == c["D"]["empty"][target])
    return dict(targets=len(ids), changed_targets=len(changed), target=target, no_target=None if target else "no target of the ordinary stream changes its answer: count 0", answer=dict(with_rule=c["D"]["answers"][target], empty=c["D"]["empty"][target]) if target else None, proof=c["D"]["proofs"].get(target) if target else None, abstention=None if target else dict(rules=len(c["D"]["rules"]), reason=c["D"]["why"] or "the admitted rule changes no answer"),
                proof_roots=sorted({r for p in c["D"]["proofs"].get(target, []) for s in p["supports"] for r in s}), changed=changed, start=start, one_support_set=one, alternative=dict(origin=src.reg[other] if other else None, uid=other, status="run" if two else "not available: no event of episode 1 supports an admitted slot", survive=survive, **(two or {})), teacher_calls=0, checks=dict(checks), problems=bad, refused=refused)


def scale_job(src, out):
    """What the Scale process gets: operations by phase, goals, expected native answers. Relation words stay in this lane."""
    import to_scale as T
    v, c, d = opened(out / FILE["verify"]), opened(out / FILE["carry"]), opened(out / FILE["alone"])
    sc, home, pair = v["scope"], out / v["home"], tuple(src.ep[0]["pair"])
    names = load(home / "D/register.json")["scopes"][sc]["coordinates"]
    ids = sorted(u for e in src.ep for u in src.siblings[e["episode"]])
    goals = d["changed"][:4] + [u for u in ids if u not in d["changed"]][:2]                  # by position: the chosen target first, then the next changed ones and two unchanged controls
    ops = []
    for u in goals:
        m = src.margin(u)
        ops += [T.link(SCOPE, u, e, m[tuple(e)]) for e in src.stories(u)[0]]
    for k, val in sorted(L.partial(pair).items()):
        ops += [T.known_rule(SCOPE, p, r) for p, r in T.words_of((k, val), L.words, L.word_of).items()]
    packet_ = lambda u, name="packet": T.to_scale(load(home / v["sent"][u]["site"] / "outbox" / v["sent"][u][name]), SCOPE)
    def lessons(step, revision):
        return [T.candidate(SCOPE, names[int(j)], p, r, step["supports"][j], revision) for j, val in sorted(step["rules"].items()) for k, x in sorted(L.fill(pair[int(j)], val).items()) for p, r in T.words_of((k, x), L.words, L.word_of).items()]
    order, copy_ = [x["uid"] for x in c["D"]["carried"]], T.to_scale(load(home / "C/outbox" / v["copy"]), SCOPE) if v["copy"] else None
    table = lambda rules: {u: answers_of(src, [u], rules, pair)[u] for u in goals}
    phases = [dict(tag="empty", ops=ops, native=table({})), dict(tag="candidate", ops=[packet_(u) for u in order] + lessons(d["start"], 1), native=table({int(j): x for j, x in d["start"]["rules"].items()}))]
    branches = {}
    for name, br in (("one support set", d["one_support_set"]), ("alternative proof", d["alternative"] if d["alternative"]["status"] == "run" else None)):
        if not br:
            continue
        rows_ = []
        if name == "alternative proof":
            rows_.append(dict(tag="alternative arrives", ops=[packet_(d["alternative"]["uid"])] + lessons(br["steps"][0], 2), native=table({int(j): x for j, x in br["steps"][0]["rules"].items()})))
        for s in br["steps"][1:]:
            k = int(s["tag"].split()[-1] if s["tag"].startswith("late") else s["tag"].split()[1]) - 1
            late = s["tag"].startswith("late")
            rows_.append(dict(tag=s["tag"], late=late, ops=[packet_(order[k])] + ([copy_] if copy_ and k == 0 else []) if late else [packet_(order[k], "notice")], native=table({int(j): x for j, x in s["rules"].items()})))
        branches[name] = rows_
    return dict(scope=SCOPE, authority=T.authority(v["publishers"].values()), goals={u: [f"{u}.{src.stories(u)[1][0]}", f"{u}.{src.stories(u)[1][1]}"] for u in goals}, target=d["target"], phases=phases, branches=branches, mapping=T.MAPPING, cannot=T.CANNOT)


def scale(src, out):
    """5, second half. The same events in Scale's stores at two rungs: targeted invalidation against the native store and a clean rebuild."""
    job = scale_job(src, out)
    save(out / "scale-job.json", job)
    got = {}
    for rung in RUNGS:
        done = load(SCALE / "runs/measured" / rung / "done.json")
        if load(SCALE / "recount.json").get("problems"):
            raise SystemExit("Scale's own recount has problems")
        files = {f"{a}.sqlite3": consumed("Scale store " + rung, SCALE / f"runs/measured/{rung}/{a}.sqlite3") for a in "BC"}
        inputs = {f: consumed("Scale log " + rung, SCALE / f"runs/work/{rung}/{f}", done["ready"]["files"][f]) for f in ("base.jsonl", "events.jsonl")}
        W = out / "scale" / rung
        shutil.rmtree(W, ignore_errors=True)
        W.mkdir(parents=True)
        descendant(CODE / "scale_step.py", out / "scale-job.json", SCALE / "runs/measured" / rung, SCALE / "runs/work" / rung, W, done["ready"]["n"])
        got[rung] = dict(load(W / "outcome.json"), consumed=dict(files, **inputs))
        for p in W.glob("*.sqlite3"):
            p.unlink()
    for p in ("harness/adapter.py", "scale-01.patch", "src/core/orchestration/index.py", "src/core/orchestration/world.py", "src/applications/cli/v3.py"):
        consumed("Scale code", SCALE / p)
    return dict(rungs=got, operations=sum(len(p["ops"]) for p in job["phases"]), goals=len(job["goals"]), problems=[f"{r}: {p}" for r, x in got.items() for p in x["problems"]], mapping=job["mapping"], cannot=job["cannot"], note="Timings were taken with a second light step on the host; one sample per phase, not a latency estimate.")


def risk(src, out):
    """6. Every changed decision: prior against candidate proof, the slots it uses, its weakest read link, the other least-cost labels. Three ways to serve. No label is open yet."""
    v, c, pair = opened(out / FILE["verify"]), opened(out / FILE["carry"]), tuple(src.ep[0]["pair"])
    ids = sorted(u for e in src.ep for u in src.siblings[e["episode"]])
    rules = {arm: {int(j): x for j, x in v["arms"][arm]["candidate"].items()} for arm in ARMS_}
    empty, served = answers_of(src, ids, {}, pair), {arm: answers_of(src, ids, r, pair) for arm, r in rules.items()}
    if empty != c["D"]["empty"] or served[CONTROLLER] != c["D"]["answers"]:
        raise SystemExit("D and the native solver disagree")
    changed = [u for u in ids if empty[u] != served[CONTROLLER][u]]
    look = []
    for u in changed:
        old, new = proof(src, u, {}, pair), proof(src, u, rules[CONTROLLER], pair)
        look.append(dict(target=u, prior=old, candidate=new, admitted_slots_used=[j for j in new["hidden_slots"] if j in rules[CONTROLLER]], single_least_cost_answer=len(new["least_cost_labels"]) == 1, rival_labels=len(new["rivals"])))
    views = {u: dict(empty=empty[u], candidate=served[CONTROLLER][u], held=None if u in changed else empty[u], refused=empty[u]) for u in ids}
    return dict(targets=len(ids), changed=changed, first_changed=changed[0] if changed else None, diagnosis=look, views=views, comparators={a: served[a] for a in ARMS_ if a != CONTROLLER}, held=dict(targets=len(changed), kept_on_record={u: empty[u] for u in changed}, meaning="a held decision is served as silence and waits for new evidence; it is never counted as right"),
                meaning=dict(candidate="the candidate answers", held="unchanged answers are served, changed decisions are silent", refused="every change is refused; the prior answer stays"))


def score(src, out):
    import score_integ
    return score_integ.main(src, out)


def run(step, mode, base=None):
    src, out = begin_(mode), out_of(mode, base)
    if (out / FILE[step]).exists():
        return print(step, "finished already")
    began = time.time()
    if mode == "main" and not (INTEG / "GO").exists():
        raise SystemExit("The coordinator has not released the run on the real panel (integ/GO)")
    body = globals()[step](src, out)
    lock(out / FILE[step], dict(body, run=RUN, mode=mode, kind=src.kind, step=step, seconds=round(time.time() - began, 1)))
    print(mode, step, "done", round(time.time() - began, 1), "s", flush=True)


if __name__ == "__main__":
    step, mode, *base = sys.argv[1:]
    if step != "all":
        run(step, mode, *base)
    else:
        for s in STEPS:
            p = subprocess.run([sys.executable, "-B", str(CODE / "drive_integ.py"), s, mode, *base], stdin=subprocess.DEVNULL)
            if p.returncode:
                raise SystemExit(f"stopped at {s}")
