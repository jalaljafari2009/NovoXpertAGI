"""Development only, structure only: which of the 36 nine-world pairs can hold an engineered two-slot lesson at all, and what a larger search would add. python -B yield_v110.py [STORIES]
One extra draw under the development salt. No reading, no answer of a policy, no main salt."""
from lane110 import *
import gen, heavy, make19, pickle
from lessons_v110 import lesson_of
from make19 import SHORT, STRESS, double_fault, earlier_chains, opportunity


def main(count=8000):
    begin("dev")
    pool_file = LANE / "tmp/yield-pool.pickle"
    for k in gen.EXCLUDED:
        a, b = gen.CHAINS[k]
        make19.PAST.update(earlier_chains(gen.B1 / a, gen.B1 / b))
    with heavy.slot("v110: yield study"):
        if pool_file.exists():
            pool, shapes = pickle.loads(pool_file.read_bytes())
        else:
            shapes = make19.draw(rng("domain statistics"), gen.STATISTICS, SHORT, traced=True)[0]
            pool = make19.draw(rng("yield study"), int(count), SHORT, traced=True)[0]
            pool_file.write_bytes(pickle.dumps(([{k: x[k] for k in ("edges", "k", "used", "target")} for x in pool], [{k: x[k] for k in ("edges", "k", "used")} for x in shapes])))
        A, out = load(LIB / "ALLOCATION.json")["lanes"]["v110"], []
        where = {tuple(p): k for k in ("dev", "main", "left") for p in A[k]}
        for pair in sorted(where):
            dom = tuple(make19.domain(s, shapes, STATE["salt"]) for s in pair)
            W, truth, both = tuple(product(*dom)), tuple(RULES[L.slots[s][0]] for s in pair), set(pair)
            true = W.index(truth)
            either = [i for i, x in enumerate(pool) if x["used"] & both]
            strong = [i for i in either if pool[i]["used"] >= both]
            D = {i: L.forecast(f"d{i}", f"d{i}", pool[i]["edges"], (0, pool[i]["k"]), pair, W) for i in strong[:400]}
            able = [i for i in D if D[i].ans[true] is not None and len(D[i].slots[true]) == 2]
            admit = lambda i, j: gate(W, [(D[i], D[i].ans[true]), (D[j], D[j].ans[true])])[0] == dict(enumerate(truth))
            free, clean, full = list(able), 0, 0
            while (hit := next(((i, j) for i, j in combinations(free, 2) if admit(i, j)), None)) and clean < 6:          # disjoint pairs of stories that admit both slots rightly
                clean += 1
                free = [i for i in free if i not in hit]
            free = list(able)
            while (hit := next(((i, j) for i, j in combinations(free, 2) if opportunity(W, true, D[i], D[j])), None)) and full < 6:
                full += 1
                free = [i for i in free if i not in hit]
            some = {i: L.forecast(f"d{i}", f"d{i}", pool[i]["edges"], (0, pool[i]["k"]), pair, W) for i in either[:60]}
            tried = [(i, j) for i, j in combinations(either[:60], 2)][:600]
            one = sum(bool(gate(W, [(some[i], some[i].ans[true]), (some[j], some[j].ans[true])])[0]) for i, j in tried)
            wrong = lambda w: sum(a != b for a, b in zip(W[w], truth))
            fill, sizes = Counter(), Counter()
            for ep in range(6):                                                    # plain episodes: 24 consecutive stories, nothing engineered
                F = {f"d{i}": L.forecast(f"d{i}", f"d{i}", pool[i]["edges"], (0, pool[i]["k"]), pair, W) for i in range(24 * ep, 24 * ep + 24)}
                got = {w: lesson_of(W, w, F, f"{pair}/{ep}")[0] for w in range(len(W))}
                for n, name in enumerate(("clean", "mixed", "double-fault")):
                    hit = [got[w] for w in got if wrong(w) == n and got[w]]
                    fill[name] += bool(hit)
                    sizes.update(len(h) for h in hit[:1])
            r = dict(pair=pair, set=where[pair], either=len(either), both=len(strong), usable_with_both=len(able), disjoint_clean_two_slot=clean, disjoint_opportunities=full, stress=bool(double_fault(W, true, D)), any_slot_admitted_in_pairs=[one, len(tried)], plain_episodes=6, filled_with_up_to_four=dict(fill), receipts=dict(sizes))
            out.append(r)
            print(r, flush=True)
    save(LANE / "yield.json", dict(stories=len(pool), pairs=out))


if __name__ == "__main__":
    main(*sys.argv[1:])
