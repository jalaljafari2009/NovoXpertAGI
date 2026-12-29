"""Evaluator: both panels, from true relations only. No selector score, reading or damage is consulted. python -B make19.py FOLDER SEALED PAIRS SEED [OTHER_FOLDER ...]
Stream picks its slot pairs first, by hash alone, KINTYPE that the feasibility search of the engineered panel cannot shape it. Texts of OTHER folders are excluded too."""
from common19 import *
from collections import Counter

LENGTHS = (3, 3, 3, 4, 4, 4, 5, 5, 6, 7, 8, 8, 9)          # the length law of 01.6
SHORT = tuple(k for k in LENGTHS if k <= 5)
LOAD, FREE, PRIORS, STRESS = 3, 400, 25, 400                 # slot uses per panel; stories, priors and stress stories looked at per episode, always in hash order
STREAM = 48                                                  # consecutive stories per stream episode; story 0 is the prior, odd ones the menu, even ones the bank. The main row uses the first 24, the dose rows 12 and 48


def chain_edges(people, path):
    words = [G.relation(people[a], people[b]) for a, b in zip(path, path[1:])]
    return [(i, i + 1, w) for i, w in enumerate(words)] + [(i + 1, i, K.inverse_word(w, people[path[i]].gender)) for i, w in enumerate(words)]


EVERY = {k: s for s, ks in enumerate(L.slots) for k in ks}


def earlier_chains(run, sealed):
    """Relation words along every simple path of the right length between the two people of the question, for all stories of an earlier panel. Contains the chain of every story."""
    out, gold = set(), load(sealed / "gold.json")["stories"]
    for i in load(run / "items.json"):
        g, near = gold[i["id"]], {}
        for a, b, w in g["edges"]:
            near.setdefault(a, []).append((b, w))
        a, b = (i["people"].index(x) for x in i["question"])
        stack = [((a,), ())]
        while stack:
            path, words = stack.pop()
            if len(words) == g["k"]:
                if path[-1] == b:
                    out.add(words)
                continue
            stack += [(path + (c,), words + (w,)) for c, w in near.get(path[-1], ()) if c not in path]
    return out


PAST = set()


def draw(rng, count, lengths, bare=False, traced=False):
    """`count` stories, one per family. Accepted by the study's own rule only: the full table gives the true relation without a tie, or, for an unsupported one, there is no relation and no path."""
    out, seen, tried = [], set(), Counter()
    while len(out) < count:
        people = G.build_family(rng, generations=rng.choice((4, 5)))
        graph = G.stated_graph(people)
        for _ in range(25):
            tried["paths"] += 1
            k, path = rng.choice(lengths), [rng.randrange(len(people))]
            while len(path) <= k and (free := [o for o, _ in graph[path[-1]] if o not in path]):
                path.append(rng.choice(free))
            if len(path) <= k:
                tried["too short"] += 1
                continue
            target = G.relation(people[path[0]], people[path[-1]])
            if (target is None) != bare:
                tried["other kind"] += 1
                continue
            edges = chain_edges(people, path)
            words = tuple(e[2] for e in edges[:k])
            if words in PAST:
                tried["chain of an earlier panel"] += 1
                continue
            if words in seen and not bare:
                tried["same words"] += 1
                continue
            got = L.solve(edges, (0, k), RULES)
            if got["answer"] != target or got["status"] != ("no_path" if bare else "answered"):
                tried["table disagrees"] += 1
                continue
            seen.add(words)
            x = dict(people=people, path=path, words=words, k=k, edges=edges, target=target)
            if traced:
                x["used"] = from_trace(L.look(edges, (0, k), RULES), lambda a, b: EVERY.get((K.LEXICON[a][0], K.LEXICON[b][0]))).slots
            out.append(x)
            break
    return out, tried


LIVE = tuple(sorted({t for k in RULES for t in k}))                 # types that some rule can take further
DOMAIN = {}


def domain(slot, pool, seed):
    """The true type and the two decoys under which most short chains with this slot still get some answer (rule of 01.6), all in one hash order. The pool is a separate draw."""
    if slot not in DOMAIN:
        first, true = L.slots[slot][0], RULES[L.slots[slot][0]]
        if (K.INVERSE_TYPE[first[1]], K.INVERSE_TYPE[first[0]]) == first:
            values = [t for t in LIVE if K.INVERSE_TYPE[t] == t]
            if true not in values or len(values) != 2:
                raise SystemExit("Unexpected self-inverse slot")
        else:
            mine = [x for x in pool if slot in x["used"]][:60]
            known = lambda t: sum(L.solve(x["edges"], (0, x["k"]), {**RULES, **L.fill(slot, t)})["answer"] is not None for x in mine)
            values = [true, *sorted((t for t in LIVE if t != true), key=lambda t: (-known(t), tie(seed, "decoy", slot, t)))[:2]]
        DOMAIN[slot] = tuple(sorted(values, key=lambda t: tie(seed, "order", slot, t)))
    return DOMAIN[slot]


def opportunity(W, true, p, m):
    """Can this prior and this menu story admit both slots, rightly, and also with exactly one of them wrong? The real gate on true links."""
    def both(i):
        a, b = p.ans[i], m.ans[i]
        return a is not None and b is not None and gate(W, [(p, a), (m, b)])[0] == dict(enumerate(W[i]))
    return both(true) and any(both(i) for i, w in enumerate(W) if sum(x != y for x, y in zip(w, W[true])) == 1)


def double_fault(W, true, F):
    """The first two stories in the given order for which some world with every slot wrong passes both wrong values through the real gate, on true links."""
    bad = [i for i, w in enumerate(W) if all(x != y for x, y in zip(w, W[true]))]
    able = {u: {i for i in bad if f.ans[i] is not None and len(f.slots[i]) == len(W[i])} for u, f in F.items()}          # each value needs both stories, KINTYPE both must use both slots
    for a, b in combinations(F, 2):
        if any(gate(W, [(F[a], F[a].ans[i]), (F[b], F[b].ans[i])])[0] == dict(enumerate(W[i])) for i in able[a] & able[b]):
            return a, b


def write(gen, used, houses, x, rng):
    """The study's words for one chosen chain with two or more extra sentences, unused wording and family, people renumbered by a sealed permutation."""
    gen.chain = lambda length, tries=None: (x["people"], x["path"], list(x["words"]), x["target"] or "KINWORD")
    for _ in range(300):
        row = gen.story(x["k"], "x", 0, "distractors")
        if not row or (w := old.masked(row["story"])) in used:
            continue
        sexes, edges, ask = old.gold(row, K)
        names = list(sexes)
        if frozenset(names) in houses:
            continue
        order = names[:]
        rng.shuffle(order)
        at = {n: i for i, n in enumerate(order)}
        true, q = [(at[a], at[b], w_) for a, w_, b in edges], (at[ask[0]], at[ask[1]])
        if L.solve(true, q, RULES)["answer"] != x["target"]:
            continue                                                    # an extra sentence would change the reference answer
        used.add(w)
        houses.add(frozenset(names))
        # Three separate records per ordered question: a direct link in the text, the family tree (people of the chain only), full composition on true links.
        said, clash, direct = {}, 0, {(a, b): w_ for a, b, w_ in true}
        for a in names:
            for b in names:
                if a != b:
                    s = L.solve(true, (at[a], at[b]), RULES)["answer"]
                    i, j = names.index(a), names.index(b)
                    chain = i <= x["k"] and j <= x["k"]
                    t = G.relation(x["people"][x["path"][i]], x["people"][x["path"][j]]) if chain else None
                    clash += chain and s is not None and s != t
                    said[f"{at[a]},{at[b]}"] = dict(composition=s, tree=t, in_tree=chain, text=direct.get((at[a], at[b])))
        return dict(text=row["story"], people=order, genders={n: sexes[n] for n in order}, question=ask), true, said, clash
    raise SystemExit("No unused wording")


B0 = Path("<local>")


def main(folder, sealed, twins=12, seed=SEED, *others):
    twins, folder, sealed, siblings = int(twins), Path(folder), Path(sealed), 48
    folder.mkdir(exist_ok=True, parents=True); sealed.mkdir(exist_ok=True, parents=True)
    if (folder / "items.json").exists():
        raise SystemExit("Already made")
    clock, times = time.time(), {}
    def lap(n):
        nonlocal clock
        times[n], clock = round(time.time() - clock, 1), time.time()
        print(n, times[n], flush=True)
    R = lambda what: random.Random(f"{seed}/{what}")
    n_slots, draws = len(L.slots), {}
    for f in (B0 / "brain017", B0 / "brain018"):
        PAST.update(earlier_chains(f / "run", f / "sealed"))
    past = len(PAST)
    lap("earlier chains")
    def take(what, *a, **k):
        x, t = draw(R(what), *a, **k)
        draws[what] = dict(t, stories=len(x))
        return x
    shapes = take("domain statistics", 700, SHORT, traced=True)
    all_pairs = sorted(((a, b) for a, b in combinations(range(n_slots), 2)), key=lambda p: tie(seed, "pair", p))
    all_pairs = [p if int(tie(seed, "side", p), 16) % 2 else p[::-1] for p in all_pairs]
    lap("domain statistics")
    plan, log = [], []

    # Stream: slot pairs by hash and load only; donors are consecutive stories of one draw. Nobody asks whether a hidden slot is used.
    load_, gone = Counter(), []
    for pair in all_pairs:
        if len(gone) < twins and max(load_[pair[0]], load_[pair[1]]) < LOAD:
            gone.append(pair)
            load_.update(pair)
    each = STREAM
    shelf = take("stream donors", each * 2 * twins, SHORT, traced=True)
    for t, pair in enumerate(gone):
        for side in (0, 1):
            m = 2 * t + side
            mine = list(range(m * each, (m + 1) * each))
            plan.append(dict(panel="stream", episode=f"s{m:02d}", twin=f"S{t:02d}", pair=pair, domains=tuple(domain(s, shapes, seed) for s in pair), prior=mine[0], menu=mine[1::2], unscreened=mine[2::2], stress=[], order=mine))
    lap("stream")

    # Challenge: engineered opportunities on true links, as in 01.7 and 01.8.
    pool = take("challenge donors", 220 * twins + 400, SHORT, traced=True)
    late_ = take("challenge late donors", 60 * twins, SHORT, traced=True)
    lap("challenge donors")
    taken, load_, t = set(), Counter(), 0
    for pair in all_pairs:
        if t == twins or pair in gone or max(load_[pair[0]], load_[pair[1]]) >= LOAD:
            continue
        dom, both = tuple(domain(s, shapes, seed) for s in pair), set(pair)
        W, truth = tuple(product(*dom)), tuple(RULES[L.slots[s][0]] for s in pair)
        true, D, found, mine = W.index(truth), {}, [], set()
        def cast(i):
            if i not in D:
                D[i] = L.forecast(f"d{i}", f"d{i}", pool[i]["edges"], (0, pool[i]["k"]), pair, W)
            return D[i]
        for side in (0, 1):
            n = 2 * t + side
            free = sorted((i for i, x in enumerate(pool) if x["used"] & both and i not in taken | mine), key=lambda i: tie(seed, "pick", n, i))[:FREE]
            strong = [i for i in free if pool[i]["used"] >= both]                      # on true links the gate needs both slots in both stories
            hit = None
            for i in [i for i in strong if any(a not in (None, pool[i]["target"]) for a in cast(i).ans)][:PRIORS]:
                m = next((j for j in strong if j != i and opportunity(W, true, cast(i), cast(j))), None)
                if m is not None:
                    hit = i, m
                    break
            if not hit:
                log.append(dict(pair=pair, side=side, reason="no prior with a menu story that can admit both slots", stories=len(free), with_both_slots=len(strong)))
                break
            rest = [j for j in free if j not in hit][:3]
            late = sorted((i for i, x in enumerate(late_) if x["used"] & both and ("s", i) not in taken | mine), key=lambda i: tie(seed, "late", n, i))[:3]
            if len(rest) < 3 or len(late) < 3:
                log.append(dict(pair=pair, side=side, reason=f"too few stories: menu {len(rest)}, late {len(late)}"))
                break
            mine |= {*hit, *rest, *(("s", i) for i in late)}
            found.append(dict(prior=hit[0], earner=hit[1], menu=[hit[1], *rest], unscreened=late))
        if len(found) != 2:
            continue
        log.append(dict(pair=pair, reason="taken"))
        taken |= mine
        load_.update(pair)
        plan += [dict(panel="challenge", episode=f"c{2 * t + s:02d}", twin=f"C{t:02d}", pair=pair, domains=dom, **f) for s, f in enumerate(found)]
        t += 1
    lap("challenge")
    # Stress donors, screened on purpose: the first pair in hash order that lets two wrong values through the real gate. Never in a menu or bank.
    spare = take("stress donors", 1500, SHORT, traced=True) + [x for i, x in enumerate(pool) if i not in taken]
    used_up, stress_log = set(), []
    for e in [e for e in plan if e["panel"] == "challenge"]:
        W, both, n = tuple(product(*e["domains"])), set(e["pair"]), e["episode"]
        true = W.index(tuple(RULES[L.slots[s][0]] for s in e["pair"]))
        mine = sorted((i for i, x in enumerate(spare) if x["used"] >= both and i not in used_up), key=lambda i: tie(seed, "stress", n, i))
        F = {i: L.forecast(f"d{i}", f"d{i}", spare[i]["edges"], (0, spare[i]["k"]), e["pair"], W) for i in mine[:STRESS]}
        hit = double_fault(W, true, F)
        stress_log.append(dict(episode=n, stories=len(mine), looked_at=len(F), taken=bool(hit)))
        e["stress"] = list(hit or ())
        used_up |= set(e["stress"])
    lap("stress donors")

    # Siblings: consecutive blocks of one seeded draw. Nobody looks at slots, old answers or gains.
    yes, no = siblings * 3 // 4, siblings - siblings * 3 // 4
    supported, bare = take("siblings", yes * len(plan), LENGTHS), take("siblings without an answer", no * len(plan), LENGTHS, bare=True)
    lap("siblings")
    used, B1 = old.used_wordings(), Path("<local>")
    earlier = [f for f in [*(B1 / x for x in ("brain01/run/e-items.json", "brain012/run/items.json", "brain013/run/items.json", "brain014/run/items.json", "brain015/run/items.json", "brain015/run/natural/items.json", "brain016/run/items.json", "brain016/rehearsal/run/items.json",
               "brain017/rehearsal/run/items.json", "brain017/run/items.json", "brain018/rehearsal/run/items.json", "brain018/run/items.json")), *(Path(o) / "items.json" for o in others)]]
    used |= {old.masked(r["text"]) for n in (0, 1) for r in load(B1 / f"brain01/run/dev-part{n}.json")} | {old.masked(r["text"]) for rs in load(B1 / "brain01/run/fg-items.json").values() for r in rs}
    used |= {old.masked(r["text"]) for f in earlier for r in load(f)}
    houses = {frozenset(i.get("people") or i["genders"]) for f in earlier for i in load(f)}
    lap("earlier wordings")
    gen, order = G.Generator(POOL, NAMES, RULES, R("words")), R("person numbers")
    items, gold, answers, clash = [], {}, {}, 0
    def add(e, role, x, tag=None):
        nonlocal clash
        text, true, said, c = write(gen, used, houses, x, order)
        uid = tie(seed, "id", len(items))[:12]
        clash += c
        items.append(dict(id=uid, episode=e["episode"], role=role, **text))
        gold[uid] = dict(panel=e["panel"], episode=e["episode"], role=role, tag=tag, k=x["k"], answer=x["target"], edges=true, chain=list(x["words"]))
        if role != "target":
            answers[uid] = said
        return uid
    for e in plan:
        near, far = (shelf, shelf) if e["panel"] == "stream" else (pool, late_)
        note = lambda x: "slots " + ",".join(map(str, sorted(x["used"] & set(e["pair"]))))
        earner = e.pop("earner", None)
        name = {("n", e["prior"]): add(e, "prior", near[e["prior"]], note(near[e["prior"]]))}
        name.update({("n", i): add(e, "menu", near[i], note(near[i]) + (", earner" if i == earner else "")) for i in e["menu"]})
        name.update({("f", i): add(e, "bank", far[i], note(far[i])) for i in e["unscreened"]})
        if e["panel"] == "stream":                                              # the order of the draw, needed for the nested dose rows
            e["order"] = [name.get(("n", i)) or name["f", i] for i in e["order"]]
        e["prior"], e["menu"], e["unscreened"] = name["n", e["prior"]], sorted(name["n", i] for i in e["menu"]), sorted(name["f", i] for i in e["unscreened"])
        e["stress"] = [add(e, "stress", spare[i], "screened for two wrong slots") for i in e["stress"]]
    for m, e in enumerate(plan):
        for x in supported[m * yes:(m + 1) * yes] + bare[m * no:(m + 1) * no]:
            add(e, "target", x)
    lap("words")
    old_pairs = {tuple(sorted(e["pair"])) for f in ("brain017", "brain018") for e in load(B0 / f / "run/episodes.json")}
    shared = Counter(tuple(g["chain"]) for g in gold.values() if g["answer"] is not None)
    items.sort(key=lambda x: x["id"])
    save(folder / "items.json", [{k: x[k] for k in ("id", "text", "people", "genders", "question")} for x in items])
    save(folder / "episodes.json", plan)
    save(folder / "siblings.json", [dict(id=x["id"], episode=x["episode"]) for x in items if x["role"] == "target"])
    save(folder / "registry.json", {x["id"]: "family-" + tie(seed, "family", x["id"])[:12] for x in items})
    save(sealed / "answers.json", answers)
    save(sealed / "gold.json", dict(stories=gold, truth={e["episode"]: [RULES[L.slots[s][0]] for s in e["pair"]] for e in plan}))
    save(sealed / "search.json", dict(log=log, draws=draws, stress=stress_log, tree_and_table_disagree=clash, seconds=times, chains_excluded=past, chains_used_by_more_than_one_story=sum(n > 1 for n in shared.values()), chains=len(shared), slot_pairs_seen_in_017_or_018=[e["episode"] for e in plan if tuple(sorted(e["pair"])) in old_pairs]))
    print("stories", len(items), "episodes", Counter(e["panel"] for e in plan), "stress", sum(x["taken"] for x in stress_log), "log", Counter(x["reason"][:40] for x in log), "clash", clash, times)


if __name__ == "__main__":
    main(*sys.argv[1:])
