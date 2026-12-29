"""Evaluator: panel generators of parallel research 01, from true relations only. No selector score or reading is consulted.
The parts of 01.9 (run19/make19.py) are used unchanged: draw, domain, opportunity, double_fault, write. bind() must have set the lane's salt; every stream is rng(what).
Wordings and families of every earlier panel and of every P01 panel that exists are excluded. Relation-word chains: the fixed set of 01.9 (01.7 and 01.8) is excluded, everything else is measured (CORRECTIONS.md)."""
from base import *
import make19
from collections import Counter
from make19 import FREE, LENGTHS, LIVE, PRIORS, SHORT, STRESS, chain_edges, double_fault, earlier_chains, opportunity
B1 = Path("<local>")
EARLIER = [*(B1 / x for x in ("brain01/run/e-items.json", "brain012/run/items.json", "brain013/run/items.json", "brain014/run/items.json", "brain015/run/items.json", "brain015/run/natural/items.json", "brain016/run/items.json", "brain016/rehearsal/run/items.json",
           "brain017/rehearsal/run/items.json", "brain017/run/items.json", "brain018/rehearsal/run/items.json", "brain018/run/items.json", "brain019/main/run/items.json", "brain019/dev/run/items.json", "brain019/dev2/run/items.json"))]
CHAINS = {"01.7": ("brain017/run", "brain017/sealed"), "01.8": ("brain018/run", "brain018/sealed"), "01.9": ("brain019/main/run", "brain019/main/sealed"), "01.9 dev": ("brain019/dev/run", "brain019/dev/sealed"), "01.9 dev2": ("brain019/dev2/run", "brain019/dev2/sealed")}
EXCLUDED = ("01.7", "01.8")
STATISTICS = 700


def p01_panels():
    """Every finished panel of this programme, by the small record its generator left."""
    return {p.parent.relative_to(P01).as_posix(): load(p) for p in sorted([*P01.glob("*/*/made.json"), *P01.glob("*/*/*/made.json")])}


class Maker:
    """One panel in the making."""

    def __init__(self, folder, sealed, prefix):
        self.folder, self.sealed, self.prefix = Path(folder), Path(sealed), prefix
        if (self.folder / "items.json").exists():
            raise SystemExit("Already made")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.sealed.mkdir(parents=True, exist_ok=True)
        self.salt, self.draws, self.seconds, self.clock, self.log = STATE["salt"], {}, {}, time.time(), []
        make19.DOMAIN.clear()
        make19.PAST.clear()
        self.known = {k: earlier_chains(B1 / a, B1 / b) for k, (a, b) in CHAINS.items()}
        for k in EXCLUDED:
            make19.PAST.update(self.known[k])
        self.others = p01_panels()
        for k, m in self.others.items():
            if m.get("chains"):
                self.known[k] = earlier_chains(P01 / k, Path(m["sealed"]))
        self.items, self.gold, self.answers, self.events, self.clash = [], {}, {}, {}, 0
        self.lap("earlier chains")

    def lap(self, what):
        self.seconds[what], self.clock = round(time.time() - self.clock, 1), time.time()
        print(what, self.seconds[what], "s", flush=True)

    def take(self, what, *a, **k):
        x, t = make19.draw(rng(what), *a, **k)
        self.draws[what] = dict(t, stories=len(x), lengths={str(n): c for n, c in sorted(Counter(i["k"] for i in x).items())})
        self.lap(what)
        return x

    def domains(self, pairs, out_of_menu=False):
        """{slot: three values}. out_of_menu: the true value is left out and the third decoy takes its place."""
        shapes = self.take("domain statistics", STATISTICS, SHORT, traced=True)
        out = {}
        for s in sorted({s for p in pairs for s in p}):
            if not out_of_menu:
                out[s] = make19.domain(s, shapes, self.salt)
                continue
            true = RULES[L.slots[s][0]]
            mine = [x for x in shapes if s in x["used"]][:60]
            known = lambda t: sum(L.solve(x["edges"], (0, x["k"]), {**RULES, **L.fill(s, t)})["answer"] is not None for x in mine)
            decoys = sorted((t for t in LIVE if t != true), key=lambda t: (-known(t), tie(self.salt, "decoy", s, t)))[:3]
            if len(decoys) != 3:
                raise SystemExit("Too few decoys")
            out[s] = tuple(sorted(decoys, key=lambda t: tie(self.salt, "order", s, t)))
        self.lap("domains")
        return out

    def side(self, pair):
        """Which slot of a pair comes first, by hash."""
        a, b = sorted(pair)
        return (a, b) if int(tie(self.salt, "side", (a, b)), 16) % 2 else (b, a)

    def words(self):
        """Call once, after all draws."""
        used = old.used_wordings()
        files = [*EARLIER, *(P01 / k / "items.json" for k in self.others if (P01 / k / "items.json").exists())]
        used |= {old.masked(r["text"]) for n in (0, 1) for r in load(B1 / f"brain01/run/dev-part{n}.json")} | {old.masked(r["text"]) for rs in load(B1 / "brain01/run/fg-items.json").values() for r in rs}
        used |= {old.masked(r["text"]) for f in files for r in load(f) if "text" in r}
        self.used, self.houses = used, {frozenset(i.get("people") or i["genders"]) for f in files for i in load(f)}
        self.gen, self.order = Recorder(POOL, NAMES, RULES, rng("words")), rng("person numbers")
        self.lap("earlier wordings")

    def add(self, episode, role, x, tag=None, donor=True):
        """One story in words. Returns its opaque id."""
        text, true, said, c = make19.write(self.gen, self.used, self.houses, x, self.order)
        uid = tie(self.salt, "id", len(self.items))[:12]
        self.clash += c
        self.items.append(dict(id=uid, episode=episode, role=role, **text))
        self.gold[uid] = dict(episode=episode, role=role, tag=tag, k=x["k"], answer=x["target"], edges=true, chain=list(x["words"]))
        if donor:
            self.answers[uid] = said
            names = [n.split(":")[0] for n in self.gen.last["genders"].split(",")]
            self.events[uid] = family(x, {text["people"].index(names[i]): p for i, p in enumerate(x["path"])})
        return uid

    def finish(self, episodes, **more):
        self.lap("words")
        items = sorted(self.items, key=lambda x: x["id"])
        if len({i["id"] for i in items}) != len(items):
            raise SystemExit("Two stories with one id")
        save(self.folder / "episodes.json", episodes)
        save(self.folder / "siblings.json", [dict(id=x["id"], episode=x["episode"]) for x in items if x["role"] == "target"])
        save(self.folder / "registry.json", {x["id"]: self.prefix + tie(self.salt, "family", x["id"])[:12] for x in items})
        save(self.sealed / "answers.json", self.answers)
        save(self.sealed / "events.json", self.events)
        save(self.sealed / "gold.json", dict(stories=self.gold, truth={e["episode"]: [RULES[L.slots[s][0]] for s in e["pair"]] for e in episodes if e.get("pair")}))
        save(self.sealed / "novelty.json", {u: [k for k, c in self.known.items() if tuple(g["chain"]) in c] for u, g in self.gold.items()})
        chains = Counter(tuple(g["chain"]) for g in self.gold.values() if g["answer"] is not None)
        save(self.sealed / "search.json", dict(draws=self.draws, log=self.log, seconds=self.seconds, tree_and_table_disagree=self.clash, chains=len(chains), chains_used_by_more_than_one_story=sum(n > 1 for n in chains.values()), chains_excluded=list(EXCLUDED), panels_with_excluded_wordings=[*map(str, EARLIER), *self.others], **more))
        save(self.folder / "items.json", [{k: x[k] for k in ("id", "text", "people", "genders", "question")} for x in items])
        save(self.folder / "made.json", dict(salt=self.salt, sealed=str(self.sealed).replace("\\", "/"), chains=True, stories=len(items), at=time.strftime("%Y-%m-%dT%H:%M:%S")))
        print(json.dumps(dict(stories=len(items), episodes=len(episodes), log=dict(Counter(x["reason"] for x in self.log)))), flush=True)


class Recorder(G.Generator):
    """The study's generator; remembers the last row, whose first people are the chain in order."""
    last = None

    def story(self, *a, **k):
        self.last = super().story(*a, **k)
        return self.last


def family(x, where):
    """The recorded family events behind one chain: parents, partner and sex, and which story position is which person."""
    return dict(people=[dict(id=p.id, sex=p.gender, parents=[q.id for q in p.parents], partners=[p.spouse.id] if p.spouse else []) for p in x["people"]], where={str(a): b for a, b in sorted(where.items())})


def siblings_of(m, episodes, each):
    """Consecutive blocks of one draw: three quarters with an answer, one quarter without. Nobody looks at slots."""
    if not each:
        return []
    yes, no = each * 3 // 4, each - each * 3 // 4
    a, b = m.take("siblings", yes * episodes, LENGTHS), m.take("siblings without an answer", no * episodes, LENGTHS, bare=True)
    return [a[i * yes:(i + 1) * yes] + b[i * no:(i + 1) * no] for i in range(episodes)]


def stream_panel(folder, sealed, pairs, prefix, donors=24, siblings=48, each=2, out_of_menu=False, first="s"):
    """`each` episodes per slot pair, `donors` consecutive unscreened stories per episode in the order of the draw, `siblings` unseen targets."""
    m = Maker(folder, sealed, prefix)
    n, pairs = each * len(pairs), [m.side(p) for p in pairs]
    domains = m.domains(pairs, out_of_menu)
    shelf, targets = m.take("stream donors", donors * n, SHORT, traced=True), siblings_of(m, n, siblings)
    m.words()
    plan = []
    for i in range(n):
        pair, name = pairs[i // each], f"{first}{i:02d}"
        use = lambda x: "slots " + ",".join(map(str, sorted(x["used"] & set(pair))))
        plan.append(dict(panel="stream", episode=name, twin=f"{first.upper()}{i // each:02d}", pair=pair, domains=[domains[s] for s in pair], order=[m.add(name, "donor", x, use(x)) for x in shelf[i * donors:(i + 1) * donors]]))
    for e, xs in zip(plan, targets):
        for x in xs:
            m.add(e["episode"], "target", x, donor=False)
    m.finish(plan, out_of_menu=out_of_menu)


def target_panel(folder, sealed, prefix, count, name="v"):
    """Targets only, one family each, under one episode name without a pair."""
    m = Maker(folder, sealed, prefix)
    xs, = siblings_of(m, 1, count)
    m.words()
    for x in xs:
        m.add(name, "target", x, donor=False)
    m.finish([dict(panel="targets", episode=name, twin=name.upper(), pair=None, domains=None, order=[])])


def challenge_panel(folder, sealed, pairs, prefix, kinds=("clean", "mixed", "double-fault"), siblings=48, first="c"):
    """One engineered episode of each kind per slot pair, from disjoint stories: a prior and an earner by `opportunity`, three more menu stories, three late ones; the double-fault episode also gets a stress pair by `double_fault`.
    What cannot be filled is logged and stays absent."""
    m = Maker(folder, sealed, prefix)
    pairs = [m.side(p) for p in pairs]
    domains = m.domains(pairs)
    n = len(kinds) * len(pairs)
    pool, late_ = m.take("challenge donors", 110 * n + 400, SHORT, traced=True), m.take("challenge late donors", 30 * n, SHORT, traced=True)
    taken, plan = set(), []
    for t, pair in enumerate(pairs):
        dom, both = tuple(domains[s] for s in pair), set(pair)
        W, truth = tuple(product(*dom)), tuple(RULES[L.slots[s][0]] for s in pair)
        true, D = W.index(truth), {}
        def cast(i):
            if i not in D:
                D[i] = L.forecast(f"d{i}", f"d{i}", pool[i]["edges"], (0, pool[i]["k"]), pair, W)
            return D[i]
        for j_, kind in enumerate(kinds):
            i_ = len(kinds) * t + j_
            name, free = f"{first}{i_:02d}", sorted((i for i, x in enumerate(pool) if x["used"] & both and i not in taken), key=lambda i: tie(m.salt, "pick", i_, i))[:FREE]
            strong, hit = [i for i in free if pool[i]["used"] >= both], None
            for i in [i for i in strong if any(a not in (None, pool[i]["target"]) for a in cast(i).ans)][:PRIORS]:
                j = next((j for j in strong if j != i and opportunity(W, true, cast(i), cast(j))), None)
                if j is not None:
                    hit = i, j
                    break
            rest = [j for j in free if j not in (hit or ())][:3]
            late = sorted((i for i, x in enumerate(late_) if x["used"] & both and ("s", i) not in taken), key=lambda i: tie(m.salt, "late", i_, i))[:3]
            why = "no prior with a menu story that can admit both slots" if not hit else "too few stories" if len(rest) < 3 or len(late) < 3 else "taken"
            m.log.append(dict(pair=pair, episode=name, kind=kind, reason=why, stories=len(free), with_both_slots=len(strong)))
            if why == "taken":
                taken |= {*hit, *rest, *(("s", i) for i in late)}
                plan.append(dict(panel="challenge", kind=kind, episode=name, twin=f"{first.upper()}{t:02d}", pair=pair, domains=dom, prior=hit[0], earner=hit[1], menu=[hit[1], *rest], unscreened=late, stress=[]))
    m.lap("challenge")
    if "double-fault" in kinds:
        spare, gone = m.take("stress donors", 1500, SHORT, traced=True) + [x for i, x in enumerate(pool) if i not in taken], set()
        for e in [e for e in plan if e["kind"] == "double-fault"]:
            W, both, name = tuple(product(*e["domains"])), set(e["pair"]), e["episode"]
            true = W.index(tuple(RULES[L.slots[s][0]] for s in e["pair"]))
            mine = sorted((i for i, x in enumerate(spare) if x["used"] >= both and i not in gone), key=lambda i: tie(m.salt, "stress", name, i))
            F = {i: L.forecast(f"d{i}", f"d{i}", spare[i]["edges"], (0, spare[i]["k"]), e["pair"], W) for i in mine[:STRESS]}
            e["stress"] = list(double_fault(W, true, F) or ())
            gone |= set(e["stress"])
            m.log.append(dict(episode=name, kind="stress", reason="stress pair taken" if e["stress"] else "no stress pair", stories=len(mine), looked_at=len(F)))
        m.lap("stress")
    targets = siblings_of(m, len(plan), siblings)
    m.words()
    for e in plan:
        note = lambda x: "slots " + ",".join(map(str, sorted(x["used"] & set(e["pair"]))))
        earner, put = e.pop("earner"), lambda role, x, tag="": m.add(e["episode"], role, x, note(x) + tag)
        e["prior"] = put("prior", pool[e["prior"]])
        e["menu"] = sorted(put("menu", pool[i], ", earner" if i == earner else "") for i in e["menu"])
        e["unscreened"] = sorted(put("bank", late_[i]) for i in e["unscreened"])
        e["stress"] = [put("stress", spare[i], ", screened for two wrong slots") for i in e["stress"]]
    for e, xs in zip(plan, targets):
        for x in xs:
            m.add(e["episode"], "target", x, donor=False)
    m.finish(plan)


SITES = "ABC"


def collective_panel(folder, sealed, pairs, prefix, each=2, siblings=48, complementary=False, first="s"):
    """48 donors per episode in draw order: 0-23 shared (dealt in turn to A, B, C), 24-47 local at D. complementary (engineered, labelled): on true links no local donor uses the second slot of the pair and at least two shared donors do."""
    m = Maker(folder, sealed, prefix)
    n, pairs = each * len(pairs), [m.side(p) for p in pairs]
    domains = m.domains(pairs)
    shelf, targets, plan, free = m.take("stream donors", 48 * n * (3 if complementary else 1), SHORT, traced=True), siblings_of(m, n, siblings), [], None
    free = list(range(len(shelf)))
    picks = []
    for i in range(n):
        slot = pairs[i // each][1]
        if not complementary:
            mine, free = free[:48], free[48:]
        else:
            shared = free[:24]
            have = [j for j in shared if slot in shelf[j]["used"]]
            more = [j for j in free[24:] if slot in shelf[j]["used"]][:max(0, 2 - len(have))]
            drop = [j for j in reversed(shared) if j not in have][:len(more)]
            shared = sorted([j for j in shared if j not in drop] + more)
            local = [j for j in free if j not in shared and slot not in shelf[j]["used"]][:24]
            good = len(local) == 24 and sum(slot in shelf[j]["used"] for j in shared) >= 2
            m.log.append(dict(episode=f"{first}{i:02d}", pair=pairs[i // each], reason="taken" if good else "cannot be filled"))
            if not good:
                picks.append(None)
                continue
            mine = shared + local
            free = [j for j in free if j not in mine]
        picks.append(mine)
    m.words()
    for i, mine in enumerate(picks):
        if mine is None:
            continue
        pair, name = pairs[i // each], f"{first}{i:02d}"
        ids = [m.add(name, "donor", shelf[j], "slots " + ",".join(map(str, sorted(shelf[j]["used"] & set(pair))))) for j in mine]
        plan.append(dict(panel="complementary" if complementary else "stream", episode=name, twin=f"{first.upper()}{i // each:02d}", pair=pair, domains=[domains[s] for s in pair], order=ids, shared=ids[:24], local=ids[24:], sites={s: ids[k:24:3] for k, s in enumerate(SITES)}))
        for x in targets[i]:
            m.add(name, "target", x, donor=False)
    m.finish(plan, complementary=complementary)


def draw_unfiltered(rng_, count, lengths):
    """make19.draw without its acceptance rules: any relation or none, table and tree may differ, chains may repeat. One family per story."""
    out = []
    while len(out) < count:
        people = G.build_family(rng_, generations=rng_.choice((4, 5)))
        graph = G.stated_graph(people)
        for _ in range(25):
            k, path = rng_.choice(lengths), [rng_.randrange(len(people))]
            while len(path) <= k and (free := [o for o, _ in graph[path[-1]] if o not in path]):
                path.append(rng_.choice(free))
            if len(path) <= k:
                continue
            edges = chain_edges(people, path)
            out.append(dict(people=people, path=path, words=tuple(e[2] for e in edges[:k]), k=k, edges=edges, target=G.relation(people[path[0]], people[path[-1]])))
            break
    return out


def observed_panel(folder, sealed, prefix, count=1200, block=50, most=24):
    """No reader, no filter: stories with their true links, the family events, and for the standard question and up to `most` other endpoints the answer of the table on true links and of the family tree. Texts are not kept."""
    m = Maker(folder, sealed, prefix)
    xs = draw_unfiltered(rng("observed"), count, LENGTHS)
    m.lap("observed")
    gen, order, out = Recorder(POOL, NAMES, RULES, rng("words")), rng("person numbers"), []
    for n, x in enumerate(xs):
        gen.chain = lambda length, tries=None: (x["people"], x["path"], list(x["words"]), x["target"] or "KINWORD")
        row = next((r for _ in range(300) if (r := gen.story(x["k"], "x", 0, "distractors"))), None)
        if row is None:
            m.log.append(dict(story=n, reason="no words for this chain"))
            continue
        sexes, edges, ask = old.gold(row, K)
        names = list(sexes)
        mixed = names[:]
        order.shuffle(mixed)
        at = {p: i for i, p in enumerate(mixed)}
        true, sex = sorted((at[a], at[b], w) for a, w, b in edges), [sexes[p] for p in mixed]
        uid, q = tie(m.salt, "id", n)[:12], (at[ask[0]], at[ask[1]])
        place = {at[names[i]]: p for i, p in enumerate(x["path"])}
        ends, tried, twins = endpoints(uid, true, sex, q, most)
        def said(ab):
            both = ab[0] in place and ab[1] in place
            return dict(question=list(ab), composition=L.solve(true, ab, RULES)["answer"], tree=G.relation(x["people"][place[ab[0]]], x["people"][place[ab[1]]]) if both else None, in_tree=both)
        out.append(dict(id=uid, block=n // block, k=x["k"], edges=true, sex=sex, standard=said(q), other=[said(ab) for _, ab in ends], possible_endpoints=tried, events=family(x, place)))
    m.lap("stories")
    m.folder.mkdir(parents=True, exist_ok=True)
    write_rows(m.sealed / "observed.jsonl", out)
    save(m.sealed / "search.json", dict(log=m.log, seconds=m.seconds))
    save(m.folder / "registry.json", {r["id"]: prefix + tie(m.salt, "family", r["id"])[:12] for r in out})
    save(m.folder / "made.json", dict(salt=m.salt, sealed=str(m.sealed).replace("\\", "/"), chains=False, stories=len(out), at=time.strftime("%Y-%m-%dT%H:%M:%S")))
    print("observed", len(out), "without words", len(m.log), m.seconds, flush=True)
