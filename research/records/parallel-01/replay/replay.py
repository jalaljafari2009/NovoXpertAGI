"""One command recomputes the results of NovoXpertAGI-Parallel-01 from the stored readings and rows of this package:
    python -I replay.py                 four processes side by side
    python -I replay.py --parts 5       another division of the work; the digest at the end must be the same
    python -I replay.py --only seed,scale    some lanes
Python 3.10 or newer, standard library only, no network, nothing outside this folder is read, nothing is written.
What it is: a TABLE REPLAY. It starts from the scores that the reader stored for every story and recomputes read links, forecasts, choices, gate decisions, answers, grades, contrasts and intervals with its own small solver.
What it is not: model inference. The reader is not run, no story text is in the package, no store or site process is started; what those wrote is held against the recomputed answers.
Integers, rationals and words must be equal; floats may differ by 1e-9. Exit codes: 0 everything here and equal; 1 a difference, a changed or a missing file; 3 equal, but a run recorded a failure of its own; 4 equal, but the zip of a lane is not extracted."""
import json, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import episodes, mechanics, mini, scale, study, integration
from episodes import load, rows
from study import GRADES, VALUE, grade, plain
ROWS = HERE.parent / "rows"


class Total:
    def __init__(self):
        self.n, self.bad, self.first, self.digest, self.note, self.known = Counter(), Counter(), {}, {}, {}, {}

    def add(self, lane, r):
        for k, v in r["n"].items():
            self.n[lane, k] += v
        for k, v in r["bad"].items():
            self.bad[lane, k] += v
            self.first.setdefault((lane, k), r["first"][k])
        for k, v in r.get("known", {}).items():
            self.known[lane, k] = v

    def same(self, lane, what, a, b, only=False):
        """A recomputed structure against a shipped one, leaf by leaf."""
        d = study.differ(plain(a), b, "", only)
        self.n[lane, what] += 1
        if d:
            self.bad[lane, what] += 1
            self.first.setdefault((lane, what), str(d[:3]))


def together(pool, f, args, parts):
    """The same work on `parts` disjoint sets of episodes; the episodes of all parts in one dictionary, in a fixed order."""
    out, reports = {}, []
    for x in [q.result() for q in [pool.submit(f, *args[:-1], k, parts, *args[-1]) for k in range(parts)]]:
        out.update(x["episodes"])
        reports.append(x["report"])
    return dict(sorted(out.items())), reports


SEED_CONTRASTS = [("split", "pair"), *[("no_lesson", a) for a in ("split", "pair", "first", "informative", "hash_eligible", "forecast_only", "trace_shuffled", "adaptive2", "own_choice", "all24")], ("forecast_only", "pair"), ("trace_shuffled", "pair"), ("first", "split"), ("informative", "split"), ("hash_eligible", "split"), ("split", "adaptive2"), ("split", "own_choice")]
COLL_CONTRASTS = dict(primary=("D_graph", "shared_graph"), schedule=("shared_static", "shared_graph"), pair_shared=("shared_graph", "shared_pair"), pair_local=("D_graph", "D_pair"), four_calls=("shared_graph", "plus4"), flat=("shared_flat", "shared_graph"), cache=("D_cache", "shared_graph"),
                      lesson_shared=("no_lesson", "shared_graph"), lesson_local=("no_lesson", "D_graph"), lesson_static=("no_lesson", "shared_static"), lesson_pair=("no_lesson", "shared_pair"))


def paired(E, gold, a, b):
    return [dict(block=x["block"], case=u, gold=gold[u], control=x["arms"][a]["answers"][u], candidate=x["arms"][b]["answers"][u]) for e, x in E.items() for u in sorted(x["arms"][a]["answers"])]


def sums(E, gold, arm, judged, pair):
    """The table row of one arm, as far as it follows without the true values of the slots."""
    c, good, n = Counter(), set(), Counter()
    for e, x in E.items():
        c.update(grade(gold[u], v) for u, v in x["arms"][arm]["answers"].items())
        for j, ok in judged[e, arm].items():
            n[ok] += 1
            if ok:
                good.add(pair[e][int(j)])                              # a right value of a slot is the one true value of that slot
    t, pts = sum(c.values()), study.points(c)
    calls = sum(x["arms"][arm]["calls"] for x in E.values())
    return dict(targets=t, **{g: c[g] for g in GRADES}, points=pts, utility=Fraction(pts, t), coverage=Fraction(c["right"] + c["wrong"] + c["unsupported"], t), false_accept=Fraction(c["unsupported"], c["unsupported"] + c["quiet"]) if c["unsupported"] + c["quiet"] else None, calls=calls, lesson_episodes=sum(bool(x["arms"][arm]["key"]) for x in E.values())), n, len(good)


def chains(T, names):
    return {u: names[t["chain"]] for u, t in T.items()}


def seed(pool, total, parts, split):
    root = ROWS / "seed" / split
    T = {t["case"]: t for t in rows(root / "targets.jsonl")}
    gold, pair = {u: t["gold"] for u, t in T.items()}, {e["episode"]: e["pair"] for e in load(root / "episodes.json")}
    slots = {e["twin"]: e["pair"] for e in load(root / "episodes.json")}
    lane = f"seed/{split}"
    for route in ("21101-B", "22307-B"):
        E, reports = together(pool, episodes.seed, (root, route, ()), parts)
        for r in reports:
            total.add(lane, r)
        total.digest[f"{lane} {route}"] = mini.digest(E)
        S = load(root / f"metrics-{route}.json")
        judged = {(r["episode"], r["arm"]): r["right"] for r in rows(root / f"judged-{route}.jsonl")}
        base = None
        for arm in episodes.ARMS:
            m, n, good = sums(E, gold, arm, judged, pair)
            base = m["points"] if arm == "no_lesson" else base
            gain = m["points"] - base
            m.update(unknown_replies=sum(x["arms"][arm]["unknown"] for x in E.values()), conflicts=sum(x["arms"][arm]["conflict"] for x in E.values()), slot_values_right=n[True], slot_values_wrong=n[False], distinct_right=good, gain_points=gain, gain_per_call=Fraction(gain, m["calls"]) if m["calls"] else None, calls_per_distinct_right_value=Fraction(m["calls"], good) if good else None)
            total.same(lane, "table of the arms", m, S["arms"][arm], True)
        names = {"own donors": "own 24 donors", "another donor pool of this panel": "another donor pool of this panel", "an earlier panel only": "an earlier panel only", "chain-disjoint": "chain-disjoint"}
        for a, b in SEED_CONTRASTS:
            P = paired(E, gold, a, b)
            total.same(lane, "paired rows of a contrast", P, list(rows(root / f"paired-{route}-{b}-minus-{a}.jsonl")))
            c = study.compare(P, slots)
            total.same(lane, "contrasts with block and slot intervals", c, S["contrasts"][f"{b} - {a}"])
            if f"{b} - {a}" in S["slices"]:
                k = chains(T, names)
                for s in set(k.values()):
                    z = study.compare([r for r in P if k[r["case"]] == s])
                    total.same(lane, "contrasts by where the chain was seen", {q: z[q] for q in ("targets", "control", "candidate", "moves", "net")}, S["slices"][f"{b} - {a}"][s])
            if (a, b) == ("split", "pair"):
                different = len({x["block"] for x in E.values() if x["different"]})
                served = len({x["block"] for x in E.values() if x["arms"]["pair"]["key"] != x["arms"]["split"]["key"]})
                s = c["study"]
                lift = s["mean"] >= Fraction(3, 100) and s["interval95"][0] > 0 and s["leave_best_block_out"] > 0 and c["coverage_candidate"] >= c["coverage_control"]
                word = "REGRESSION" if s["interval95"][1] < 0 else "INCONCLUSIVE" if different < 8 else "SIGNAL_FOR_REPLICATION" if lift and S["decision"]["feasible"] else "NO_GAIN_SHOWN"
                if word.startswith("SIGNAL") and not (s["slot_interval95"][0] > 0 and s["leave_one_slot_out_least"] > 0):
                    word += ", fragile"
                total.same(lane, "registered word", dict(word=word, quality_rule_met=lift, harmful_moves=len(c["harms"]), blocks_with_different_questions=different, blocks_with_different_served_rules=served), dict(S["decision"], **{k: v for k, v in S.items() if k.startswith("blocks")}), True)
        if route == "21101-B":
            O = load(root / "store-outcome.json")
            for stage, X in O.items():
                if stage.startswith("ask"):
                    for name, x in X.items():
                        e, arm = name.split(".")
                        z = E[e]["arms"][arm]
                        total.same(lane, "answers that the store gave (not run again)", dict(rules=z["key"] if stage == "ask" else "", answers=z["answers"] if stage == "ask" else E[e]["base"]), {k: x[k] for k in ("rules", "answers")})


def built(pool, total, parts):
    """The persistent seed: choices and gate of every episode, which rules must live after 8, 16 and 24 episodes, and the numbers of its validation."""
    root, lane = ROWS / "seed/build", "seed/build"
    if not (root / "score.json").exists():
        return
    for route in ("21101-B", "22307-B"):
        if (root / f"locked-{route}.json").exists():
            E, reports = together(pool, episodes.seed, (root, route, ()), parts)
            for r in reports:
                total.add(lane, r)
            total.digest[f"{lane} {route}"] = mini.digest(E)
            if route == "21101-B":
                first = E
    eps, S, score = {e["episode"]: e for e in load(root / "episodes.json")}, load(root / "snapshots.json"), load(root / "score.json")
    gold = {r["case"]: r["gold"] for r in rows(ROWS / "seed/valid/reference.jsonl")}
    last = {}
    for s, want in zip(S, score["checkpoints"]):
        live = defaultdict(list)
        for e in sorted(eps)[:s["episodes"]]:
            for j in mini.unkey(first[e]["arms"]["split"]["key"]):
                live[f"slot-{eps[e]['pair'][j]}"].append(e)
        total.same(lane, "rules that live in the store and their episodes", live, {k: x["episodes"] for k, x in s["rules"].items()})
        views = {}
        for n, v in s["views"].items():
            g = {u: grade(gold[u], a) for u, a in v["answers"].items()}
            c = Counter(g.values())
            pts, before = study.points(c), last.get(n)
            views[n] = dict(rules=len(v["rules"]), wrong_values=sum(not x for x in v["rules"].values()), **{q: c[q] for q in GRADES}, points=pts, utility=Fraction(pts, len(g)), coverage=Fraction(sum(a is not None for a in v["answers"].values()), len(g)), reuse=len(v["uses"]), reuse_right=sum(g[u] == "right" for u in v["uses"]),
                            forgotten=sum(before[0][u] == "right" != g[u] for u in g) if before else 0, new_points=pts - before[1] if before else 0, new_points_per_call=Fraction(pts - before[1], 2 * (s["episodes"] - before[2])) if before else None)
            last[n] = g, pts, s["episodes"]
        final = s["views"]["admitted"]["answers"]
        total.same(lane, "validation at a checkpoint", dict(episodes=s["episodes"], calls=2 * s["episodes"], views=views, held=sum(x["state"] == "held" for x in s["rules"].values())), want, True)
    cold_starts(total, root, final)


def cold_starts(total, root, last):
    """The registered cold start of the seed, then the supplement. A recorded difference is a known failure of the run, never a pass; the replay adds no rule to make it equal."""
    for name, where in (("registered", root), ("supplement, post hoc", root / "supplement")):
        if not (where / "serve-checks.json").exists():
            continue
        C, lane = load(where / "serve-checks.json"), "seed/build"
        d = {"cold start": C["cold_answers_differ"], **{k: x["cold_differs"] for k, x in C["withdrawals"].items() if isinstance(x, dict)}}
        off, f = None, where / "cold-answers.json"
        if f.exists():
            got = load(f)
            off = {u: dict(cold_start=a, solver=last[u]) for u, a in sorted(got.items()) if a != last[u]}
            total.same(lane, f"answers of the cold start: recorded number of differences, {name}", [sorted(got), len(off)], [sorted(last), C["cold_answers_differ"]])
        if any(d.values()):
            total.known[lane, f"{name}: cold starts answer differently from the solver"] = dict(targets_that_differ=d, by_target=off)
        else:
            total.n[lane, f"cold starts of the seed without a difference, {name}"] += len(d)


def two(x):
    return Fraction(*x)


def v110(pool, total, parts, split):
    root, route, lane = ROWS / "v110" / split, "21101-B", f"v110/{split}"
    E, reports = together(pool, episodes.v110, (root, route, (f"p01/v110/{split}",)), parts)
    for r in reports:
        total.add(lane, r)
    total.digest[lane] = mini.digest({e: {k: v for k, v in x.items() if k != "answers"} for e, x in E.items()})
    S, slots = load(root / "score.json"), {x["block"]: x["pair"] for x in E.values()}
    D = [x for x in E.values() if x["lesson"]]
    def by(kind, metric, policy, p, rho):
        return {x["block"]: two(x["expected"][f"standard|A+B|{policy}|{p}|{rho}"][metric]) / x["targets"] for x in D if x["kind"] == kind}
    def less(kind, metric, policy, p, a, b):
        x, y = by(kind, metric, policy, p, a), by(kind, metric, policy, p, b)
        return {t: x[t] - y[t] for t in x}
    def row(policy, p):
        harm, cover = less("clean", "harm", policy, p, "1", "0"), defaultdict(list)
        for kind in ("clean", "mixed", "double-fault"):
            for t, v in less(kind, "coverage", policy, p, "0", "1").items():
                cover[t].append(v)
        mean = lambda d: sum(d.values()) / len(d)
        return dict(harm_reduction=study.study(harm, slots), clean_harm=dict(dependent=mean(by("clean", "harm", policy, p, "1")), diverse=mean(by("clean", "harm", policy, p, "0"))) if harm else {}, harm_reduction_absent_as_zero=sum(harm.values(), Fraction(0)) / S["planned_blocks"],
                    mixed_utility=study.study(less("mixed", "utility", policy, p, "0", "1"), slots), double_fault_harm=study.study(less("double-fault", "harm", policy, p, "0", "1"), slots), coverage=study.study({t: sum(v) / len(v) for t, v in cover.items()}, slots))
    for p in ("0", "0.05", "0.20"):
        total.same(lane, "registered rows (FEASIBILITY_ONLY; B equals the relation by construction)", row("W", p), S["rows"][p], True)
    harm = defaultdict(dict)                                                # the primary value D once more, straight from the shipped cells
    for r in rows(root / f"cells-{route}.jsonl"):
        if (r["menu"], r["arm"]) == ("standard", "A+B") and E[r["episode"]]["kind"] == "clean":
            harm[r["episode"]][tuple(r["index"])] = r["counts"]["W"]["harm"]
    for p in ("0.05", "0.20"):
        L = episodes.laws()
        d = {E[e]["block"]: sum((L[p, "1"][ij] - L[p, "0"][ij]) * h for ij, h in c.items()) / E[e]["targets"] for e, c in harm.items()}
        if d:
            m = sum(d.values()) / len(d)
            if len(d) > 1:                                                  # the lane gives no mean for a single block (dev2)
                total.same(lane, "D from the cells (FEASIBILITY_ONLY; simulated replies)", dict(mean=m, blocks=len(d), positive=sum(v > 0 for v in d.values()), negative=sum(v < 0 for v in d.values()), zero=sum(v == 0 for v in d.values())), S["rows"][p]["harm_reduction"], True)
            total.note.setdefault(lane, {})[f"D at p={p}"] = f"{m.numerator}/{m.denominator} = {float(m):.6f}, blocks +/-/0: {sum(v > 0 for v in d.values())}/{sum(v < 0 for v in d.values())}/{sum(v == 0 for v in d.values())}, {float(m / two(S['bound'][f'bound at p={p}']['exact'])):.1%} of the largest value that the model allows; simulated"
    for name, want in S["secondary"].items():
        policy, p = name.removeprefix("policy ").split(", p=")
        z = row(policy, p)
        total.same(lane, "rows of the other policies", {m: {q: z[m][q] for q in ("mean", "interval95")} for m in want}, want)
    level = defaultdict(list)
    for x in D:
        for k, v in x["expected"].items():
            menu, arm, policy, p, rho = k.split("|")
            level[f"{x['kind']} | {menu} | {arm} | {policy} | p={p} | rho={rho}"].append((x["targets"], v))
    total.same(lane, "levels of every arm", {k: dict(blocks=len(v), **{m: sum(two(q[m]) / t for t, q in v) / len(v) for m in ("harm", "utility", "coverage")}) for k, v in level.items()}, S["levels"])
    kinds = ("clean", "mixed", "double-fault")
    total.same(lane, "strata", {k: dict(generated=sum(x["kind"] == k for x in E.values()), with_lesson=sum(x["kind"] == k for x in D), two_probes=sum(x["kind"] == k and x["two"] for x in D)) for k in kinds}, S["strata"])
    good = {x["block"]: x["informative"] for x in D if x["kind"] == "clean"}
    total.same(lane, "blocks that can tell the arms apart", dict(informative=good, informative_blocks=sum(map(bool, good.values()))), S, True)
    h = {x["block"]: [two(q) for q in x["diagonal"]] for x in D if x["kind"] == "clean"}
    b = dict(blocks={t: dict(mean_h=sum(q[1:]) / 8, h0=q[0]) for t, q in h.items()})
    if h:
        b.update(mean_h=sum(q["mean_h"] for q in b["blocks"].values()) / len(h), h0=sum(q["h0"] for q in b["blocks"].values()) / len(h))
        for p in ("0.05", "0.20"):
            q = Fraction(p)
            b["bound at p=" + p] = q * b["mean_h"] - q * q / 8 * b["mean_h"] + q * (1 - q) * b["h0"]
        total.same(lane, "largest possible effect", b, S["bound"])
    J, O = load(root / "store-jobs.json"), load(root / "store-outcome.json")
    for stage in ("ask moved", "ask"):
        for name, x in O[stage].items():
            j = J[name]
            A = E[j["episode"]]["answers"]
            total.same(lane, "answers that the store gave (not run again)", {side: A[x["rules"][side]] for side in ("experimental", "protected")}, x["answers"])
            total.same(lane, "rules that the store served", x["rules"]["protected"], j["lesson"])


def observed(total):
    """Error overlap of the checkers on the unfiltered stream. B reads the family record from which the reference C is made: its errors do not test independence."""
    root, lane = ROWS / "v110/obs", "v110/obs"
    if not (root / "observed.jsonl").exists():
        return
    R, S = list(rows(root / "observed.jsonl")), load(root / "observed-score.json")
    for kind in ("standard", "other"):
        z = [r for r in R if r["question_kind"] == kind]
        inside = [r for r in z if r["c_covers"]]
        head = dict(questions=len(z), families=len({r["family"] for r in z}), blocks=len({r["block"] for r in z}), covered_by_c=len(inside), supported=sum(r["c"] is not None for r in inside), definite={x: sum(r[x] is not None for r in z) for x in ("a", "a2", "b")}, a_definite_outside_c=sum(r["a"] is not None for r in z if not r["c_covers"]))
        total.same(lane, "counts of the stream", head, S[kind], True)
        for name, x, y in (("A against B", "a", "b"), ("A against A2", "a", "a2")):
            def tell(z):
                d = [(r[x], r[y], r["c"]) for r in z if None not in (r[x], r[y], r["c"])]
                return dict(both_definite_supported=len(d), error_a=sum(a != g for a, b, g in d), error_b=sum(b != g for a, b, g in d), both_wrong=sum(a != g and b != g for a, b, g in d), same_wrong=sum(a == b != g for a, b, g in d), unsupported_agreements=sum(r[x] is not None and r[x] == r[y] and r["c"] is None for r in z), unsupported=sum(r["c"] is None for r in z), total=len(z))
            t = tell(inside)
            total.same(lane, "errors of two checkers", t, S[kind][name]["counts"], True)
            per = defaultdict(list)
            for r in inside:
                per[r["block"]].append(r)
            B = [tell(per[b]) for b in sorted(per)]
            import random
            for rate, top, low in (("error of the first, per definite reply on supported", "error_a", "both_definite_supported"), ("second wrong given first wrong", "both_wrong", "error_a"), ("both wrong with one value, per both definite", "same_wrong", "both_definite_supported")):
                r, got = random.Random(104729), []
                q = [(b[top], b[low]) for b in B]
                for _ in range(10000):
                    c = r.choices(q, k=len(q))
                    n = sum(v for _, v in c)
                    if n:
                        got.append(sum(v for v, _ in c) / n)
                want = S[kind][name]["rates"][rate]
                total.same(lane, "rates with block intervals", dict(count=[t[top], t[low]], interval95=study.ends(got) if got else None, draws_without_a_case=10000 - len(got)), want, True)


def prevalence(pool, total, parts):
    root = ROWS / "v110/prev"
    if not (root / "prevalence.json").exists():
        return
    E, reports = together(pool, episodes.prev, (root, ()), parts)
    for r in reports:
        total.add("v110/prev", r)
    total.digest["v110/prev"] = mini.digest(E)
    S = load(root / "prevalence.json")
    out, full = S["episodes"], [r for r in S["episodes"] if r["probes"] == 2]
    total.same("v110/prev", "summary from its episodes", dict(episodes=len(out), blocks=len({r["block"] for r in out}), with_a_lesson=sum(r["slots_learned"] > 0 for r in out), lessons_with_a_wrong_slot=sum(r["wrong_slots"] > 0 for r in out), checked_with_two_probes=len(full), contradicted=sum(any(r["contradicted"]) for r in full), contradicted_though_right=sum(any(r["contradicted"]) and not r["wrong_slots"] for r in full), some_reply_unknown=sum(any(r["unknown"]) for r in full), w_would_change=sum(r["w_changes"] for r in full)), S["summary"])


def coll(pool, total, parts, split):
    root, lane = ROWS / "coll" / split, f"coll/{split}"
    E, reports = together(pool, episodes.coll, (root, ()), parts)
    for r in reports:
        total.add(lane, r)
    total.digest[lane] = mini.digest(E)
    T, S, eps = {t["case"]: t for t in rows(root / "targets.jsonl")}, load(root / "score.json"), load(root / "episodes.json")
    gold, pair, slots = {u: t["gold"] for u, t in T.items()}, {e["episode"]: e["pair"] for e in eps}, {e["twin"]: e["pair"] for e in eps}
    judged = {(r["episode"], r["arm"]): r["right"] for r in rows(root / "judged.jsonl")}
    shipped = {r["episode"]: r["arms"] for r in rows(root / "episodes.jsonl")}
    for arm in S["arms"]:
        m, n, good = sums(E, gold, arm, judged, pair)
        total.same(lane, "table of the arms", dict(m, values_right=n[True], values_wrong=n[False], distinct_right=good, bytes=sum(A[arm].get("bytes", 0) for A in shipped.values()), packets=sum(A[arm].get("packets", 0) for A in shipped.values()), replies_known=sum(A[arm].get("known", 0) for A in shipped.values())), S["arms"][arm], True)
    C = {}
    for name, (a, b) in COLL_CONTRASTS.items():
        P = paired(E, gold, a, b)
        total.same(lane, "paired rows of a contrast", P, list(rows(root / f"paired-{name}.jsonl")))
        C[name] = study.compare(P, slots)
        total.same(lane, "contrasts with block and slot intervals", dict(C[name], control_arm=a, candidate_arm=b), S["contrasts"][name])
    s, M = C["primary"]["study"], Fraction(3, 100)
    (lo, hi), (sl, sh) = s["interval95"], s["slot_interval95"]
    def lift(c):
        z = c["study"]
        return z["mean"] >= M and z["interval95"][0] > 0 and z["leave_best_block_out"] > 0 and c["coverage_candidate"] >= c["coverage_control"]
    z, P = C["schedule"], paired(E, gold, *COLL_CONTRASTS["schedule"])
    total.same(lane, "registered decision", dict(equivalence=dict(margin=M, not_worse=lo > -M, equivalent=lo > -M and hi < M, half_width=(hi - lo) / 2, by_slots=dict(not_worse=sl > -M, equivalent=sl > -M and sh < M)), kit_quality_rule_primary=lift(C["primary"]), schedule_rule=lift(z), schedule_firm=lift(z) and z["study"]["slot_interval95"][0] > 0 and z["study"]["leave_one_slot_out_least"] > 0,
                                                    blocks_with_another_first_choice=len({x["block"] for x in E.values() if x["firsts"][:2] != x["firsts"][2:]}), blocks_with_another_answer=len({r["block"] for r in P if r["control"] != r["candidate"]})), S["decision"], True)
    total.same(lane, "harmful moves", {k: dict(Counter(h["move"] for h in C[k]["harms"])) for k in ("lesson_shared", "primary")}, S["safety"])
    for arm in ("shared_flat", "shared_graph"):
        b, g = Counter(), Counter()
        for e, x in E.items():
            for u, v in shipped[e][arm]["without_first"]["answers"].items():
                if v != x["base"][u] and shipped[e]["shared_graph"]["without_first"]["sent"]:
                    b[x["block"]] += 1
                    g[grade(gold[u], v)] += 1
        total.same(lane, "answers that outlive their support", dict(stale_answers=sum(b.values()), blocks=len(b), by_block=dict(b), as_graded=dict(g)), S["stale"][arm])
    changed = [(e, u, v) for e, x in E.items() for u, v in sorted(x["arms"]["shared_graph"]["answers"].items()) if v != x["base"][u]]
    tr = list(rows(root / "traces.jsonl"))
    total.same(lane, "answers that differ from no lesson", [[e, u, grade(gold[u], v)] for e, u, v in changed], sorted([r["episode"], r["case"], r["grade"]] for r in tr))
    total.same(lane, "each stands on a rule with two families and falls with either", [sum(bool(r["rules"]) and all(len(c) == 2 for q in r["supports"] for c in q) for r in tr), sum(all(r["falls_with"]) for r in tr), len(changed)], [S["traces"].get("with a rule and two transferred origins on a cheapest proof", 0), S["traces"].get("falls with either origin", 0), S["traces"].get("changed", 0)])
    names = {"own donors": "chain in a donor pool of this panel", "another donor pool of this panel": "chain in a donor pool of this panel", "an earlier panel only": "chain only in an earlier panel", "chain-disjoint": "chain-disjoint"}
    k, P = chains(T, names), paired(E, gold, *COLL_CONTRASTS["primary"])
    for name in set(k.values()):
        z = study.compare([r for r in P if k[r["case"]] == name])
        total.same(lane, "contrasts by where the chain was seen", {q: z[q] for q in ("targets", "control", "candidate", "net")}, S["slices"][name])


LANES = ("seed", "scale", "v110", "coll", "integ")
FILES = "files with the recorded size and sha256"


def presence(total):
    """{lane: state}. Every file here is held against MANIFEST.json; a lane none of whose files is here is NOT PRESENT; one missing file in a present lane is an error."""
    top = HERE.parent
    if not (top / "MANIFEST.json").exists():                                # a copy made by tamper.py
        return {x: "present" if (ROWS / x).is_dir() else "NOT PRESENT" for x in LANES}
    from hashlib import sha256
    def same(p, x):
        h = sha256()
        with open(p, "rb") as f:
            while b := f.read(1 << 20):
                h.update(b)
        return p.stat().st_size == x["bytes"] and h.hexdigest() == x["sha256"]
    M, state = load(top / "MANIFEST.json"), {x: "not in this return" for x in LANES}
    here = {p.relative_to(top).as_posix() for p in top.rglob("*") if p.is_file() and "__pycache__" not in p.parts and not (p.parent == top and p.suffix == ".zip")}
    def hold(lane, names, what=FILES):
        gone, bad = [n for n in names if n not in here], [n for n in names if n in here and not same(top / n, M["files"][n])]
        total.n[lane, what] += len(names)
        if gone or bad:
            total.bad[lane, what] += len(gone) + len(bad)
            total.first[lane, what] = str([f"missing {n}" for n in gone[:3]] + [f"changed {n}" for n in bad[:3]])
        return gone
    hold("core", M["core"]["files"])
    for lane in LANES:
        parts = {z: x for z, x in M["zips"].items() if x["lane"] == lane}
        names = [n for x in parts.values() for n in x["files"]]
        if not parts:
            continue
        if not here & set(names):
            state[lane] = "NOT PRESENT"
            continue
        state[lane] = "present"
        absent = [z for z, x in parts.items() if not here & set(x["files"])]
        if hold(lane, names):
            state[lane] = "INCOMPLETE" + (", zip not extracted: " + ", ".join(absent) if absent else "")
    extra = here - set(M["files"]) - {"MANIFEST.json"}
    total.n["core", "no file beside the recorded ones"] += 1
    if extra:
        total.bad["core", "no file beside the recorded ones"] += len(extra)
        total.first["core", "no file beside the recorded ones"] = str(sorted(extra)[:3])
    for z, x in M["zips"].items():                                          # the zips themselves, where they lie beside the folder or in it
        for p in (top / z, top.parent / z):
            if p.exists():
                total.n["core", "lane zips beside the folder"] += 1
                if not same(p, x):
                    total.bad["core", "lane zips beside the folder"] += 1
                    total.first.setdefault(("core", "lane zips beside the folder"), z)
    return state


def one(lane, pool, total, parts, began):
    def add(name, x):
        total.add(name, x["report"])
        total.note[name] = x["note"]
    if lane == "scale":
        add("scale", pool.submit(scale.run, ROWS / "scale").result())
        return
    if lane == "integ":
        x = pool.submit(integration.run, ROWS / "integ").result()
        add("integ", x)
        total.digest["integ"] = x["note"]["runs"]
        return
    side = pool.submit(mechanics.run, ROWS / "coll/mech") if lane == "coll" else None
    for p in sorted((ROWS / lane).iterdir()):
        if (p / "targets.jsonl").exists():
            dict(seed=seed, v110=v110, coll=coll)[lane](pool, total, parts, p.name)
            print(f"  {lane}/{p.name}", f"{time.time() - began:.0f} s", flush=True)
    if lane == "seed":
        built(pool, total, parts)
    if lane == "v110":
        observed(total)
        prevalence(pool, total, parts)
    if side:
        add("coll/mech", side.result())


def main(argv):
    parts = int(argv[argv.index("--parts") + 1]) if "--parts" in argv else 4
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else list(LANES)
    if set(only) - set(LANES):
        raise SystemExit("Lanes: " + ", ".join(LANES))
    began, total = time.time(), Total()
    print("TABLE REPLAY, not model inference:", parts, "parts", flush=True)
    state = presence(total)
    with ProcessPoolExecutor(parts) as pool:
        for lane in LANES:
            if lane in only and state[lane] == "present":
                total.n[lane, "replay ran to its end"] += 1
                try:
                    one(lane, pool, total, parts, began)
                except (Exception, SystemExit) as e:                        # a changed file may stop the work: an error of this lane, never a pass
                    total.bad[lane, "replay ran to its end"] += 1
                    total.first[lane, "replay ran to its end"] = f"{type(e).__name__}: {e}"[:300]
    for lane, what in total.n:
        b = total.bad[lane, what]
        print(f"{'DIFFERENT' if b else 'equal':9} {lane:13} {what}: {total.n[lane, what]}" + (f", {b} differ, first {total.first[lane, what]}" if b else ""))
    for (lane, what), v in sorted(total.known.items()):
        print(f"KNOWN FAILURE {lane} {what}: {json.dumps(v)}")
    print(json.dumps(total.note))
    print("digest of everything recomputed:", mini.digest([total.digest, sorted([a, b, n] for (a, b), n in total.n.items() if a != "core")]))
    print("seconds:", round(time.time() - began))
    waits = load(HERE.parent / "WAITS.json") if (HERE.parent / "WAITS.json").exists() else {}
    for lane, x in waits.items():
        print(f"DRAFT, NOT YET IN THIS PACKAGE {lane}: {', '.join(x)}")
    for lane in LANES:
        if lane not in only:
            print("NOT ASKED FOR", lane)
        elif state[lane] != "present":
            print(state[lane] if state[lane].isupper() else "NOT REPLAYED", lane, "" if state[lane].isupper() else "(" + state[lane] + ")")
    absent = [x for x in only if state[x] == "NOT PRESENT"]
    if any(total.bad.values()):
        print("DIFFERENCES FOUND")
        return 1
    known = f"{len(total.known)} known failures of the runs, listed above; " if total.known else ""
    if absent:
        print(f"NOT A FULL PASS: {known}lanes NOT PRESENT and not checked: {', '.join(absent)}; everything else equal")
        return 4
    if known:
        print(f"NOT A FULL PASS: {known}everything else equal")
        return 3
    print("ALL EQUAL" + ("" if len(only) == len(LANES) else " in the lanes asked for: " + ", ".join(only)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
