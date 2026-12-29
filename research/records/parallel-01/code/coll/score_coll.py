"""All numbers of the learning experiment, after serving is fixed. Evaluator. python -B score_coll.py dev|main|comp"""
from lane import *
import compare as kit
import exact, scorer2
from tables import read_tables

CONTRASTS = dict(primary=("D_graph", "shared_graph"), schedule=("shared_static", "shared_graph"), pair_shared=("shared_graph", "shared_pair"), pair_local=("D_graph", "D_pair"), four_calls=("shared_graph", "plus4"), flat=("shared_flat", "shared_graph"), cache=("D_cache", "shared_graph"),
                 lesson_shared=("no_lesson", "shared_graph"), lesson_local=("no_lesson", "D_graph"), lesson_static=("no_lesson", "shared_static"), lesson_pair=("no_lesson", "shared_pair"))


def rules_of_key(k):
    return {int(x.split("=")[0]): x.split("=")[1] for x in k.split(",") if x}


class Panel:
    def __init__(self, split):
        s = SPLITS[split]
        self.folder, self.sealed = s["folder"], s["sealed"]
        g = load(self.sealed / "gold.json")
        self.stories, self.truth = g["stories"], g["truth"]
        self.eps = {e["episode"]: e for e in load(self.folder / "episodes.json")}
        self.slots, self.block = blocks_of(self.folder)
        self.rows = {n: load(self.folder / "episodes" / f"{n}.json") for n in self.eps}
        self.per = TARGETS * 2

    def answers(self, e, arm, stage=None):
        r = self.rows[e]["arms"][arm]
        a = (r[stage] if stage else r)["answers"]
        if len(a) != TARGETS:
            raise SystemExit("Not every target was answered")
        return a

    def paired(self, control, candidate, stage=None):
        return [dict(block=self.block[e], case=u, gold=self.stories[u]["answer"], control=a[u], candidate=b[u]) for e in sorted(self.eps) for a, b in [(self.answers(e, control, stage), self.answers(e, candidate, stage))] for u in sorted(a)]


def three(paired, slots, per):
    """The registered study, the kit's comparator and the second scorer must agree."""
    x, n = exact.compare(paired, slots, per, len(slots)), len(slots)
    y, z, s = kit.compare(paired, n, per), scorer2.compare(paired, slots), x["study"]
    same = [x["block_sums"] == {b: v["net"] for b, v in z["per_block"].items()}, s["mean"] == z["study"]["mean"], s["interval95"] == z["study"]["interval"], s["slot_interval95"] == z["study"]["slot_interval"], s["leave_best_block_out"] == z["study"]["leave_best_out"], {str(a): b for a, b in s["leave_one_slot_out"].items()} == {str(a): b for a, b in z["study"]["leave_slot_out"].items()},
            abs(y["delta"] - s["mean"]) < 1e-9, all(abs(a - b) < 1e-9 for a, b in zip(y["cluster_interval95"], s["interval95"])), abs(y["leave_best_out"] - s["leave_best_block_out"]) < 1e-9, [y["positive_blocks"], y["negative_blocks"]] == [s["positive"], s["negative"]], dict(y["moves"]) == x["moves"]]
    if not all(same):
        raise SystemExit(f"The scorers disagree: {same}")
    return x


def signal(c):
    """The kit's quality rule and the slot condition."""
    s = c["study"]
    lift = s["mean"] >= Fraction(3, 100) and s["interval95"][0] > 0 and s["leave_best_block_out"] > 0 and c["coverage_candidate"] >= c["coverage_control"]
    return lift, lift and s["slot_interval95"][0] > 0 and s["leave_one_slot_out_least"] > 0


def equivalence(c):
    s = c["study"]
    (lo, hi), (a, b) = s["interval95"], s["slot_interval95"]
    return dict(margin=MARGIN, not_worse=lo > -MARGIN, equivalent=lo > -MARGIN and hi < MARGIN, half_width=(hi - lo) / 2, by_slots=dict(not_worse=a > -MARGIN, equivalent=a > -MARGIN and b < MARGIN))


def arm_table(p, arm):
    c, good, bad, n, calls = Counter(), set(), set(), Counter(), 0
    for e in p.eps:
        r = p.rows[e]["arms"][arm]
        c.update(exact.grade(p.stories[u]["answer"], a) for u, a in p.answers(e, arm).items())
        calls += r["calls"]
        k = rules_of_key(r["key"])
        n["lesson episodes"] += bool(k)
        for j, v in k.items():
            right = p.truth[e][j] == v
            (good if right else bad).add((p.eps[e]["pair"][j], v))
            n["right" if right else "wrong"] += 1
        for f in ("known", "packets", "bytes", "bytes_withdrawal", "relay_steps"):
            n[f] += r.get(f, 0)
    t = sum(c.values())
    return dict(targets=t, **{g: c[g] for g in exact.GRADES}, points=exact.utility(c), utility=Fraction(exact.utility(c), t), coverage=Fraction(c["right"] + c["wrong"] + c["unsupported"], t), false_accept=Fraction(c["unsupported"], c["unsupported"] + c["quiet"]), calls=calls, calls_by_D=calls if arm in ("D_cache", "D_graph", "D_pair") else 0, replies_known=n["known"], lesson_episodes=n["lesson episodes"],
                values_right=n["right"], values_wrong=n["wrong"], distinct_right=len(good), distinct_wrong=len(bad), packets=n["packets"], bytes=n["bytes"], bytes_late_notice=n["bytes_withdrawal"], relay_steps=n["relay_steps"])


def checks(p):
    """Integers that must be zero, and how much was looked at."""
    bad, seen, table, desk = Counter(), Counter(), read_tables(p.folder, READER), load(p.folder / "desk.json")
    import oracle, mini_kin
    o, small = oracle.Oracle(p.sealed, p.folder), mini_kin.make(L.words, L.word_of)
    for e, x in p.rows.items():
        A = x["arms"]
        W, P = tuple(map(tuple, desk[e]["worlds"])), {u: policy.Prediction(d[0], d[1], tuple(d[2]), tuple(map(frozenset, d[3]))) for u, d in desk[e]["standard"].items()}
        no = A["no_lesson"]["answers"]
        for arm, r in A.items():
            seen["served sets"] += 1
            bad["answers differ from the native solver's table"] += any(by["B"] != r["answers"][u] for u, by in table[e, r["key"]].items()) or set(table[e, r["key"]]) != set(r["answers"])
            if arm not in STORE_ARMS:
                continue
            said = []
            for u in r["selected"]:
                t = o.raw_reply(u)
                if arm == "plus4" and t != small([tuple(q) for q in p.stories[u]["edges"]], *o.place(u), RULES)["answer"]:
                    t = None
                said.append((u, t))
            z = policy.resolve(W, [policy.Receipt(P[u], t, "simulated-teacher", frozenset(ANCESTRY)) for u, t in said])
            bad["rules differ from policy.resolve"] += key(z["candidate"]) != r["key"]
            bad["corroborated"] += bool(z["corroborated"])
            bad["a value left out of the version set"] += p.truth[e] not in [list(W[i]) for i in z["alive"]]
            bad["cold restart differs"] += not r["restart_equal"]
            for w in ("without_first", "without_second"):
                q = r[w]
                seen["withdrawals"] += q["sent"]
                bad["rebuild differs"] += not q["rebuild_equal"]
                bad["a rule stands on one origin"] += bool(q["key"]) and q["sent"]
                bad["answers after withdrawal differ from the base table"] += q["sent"] and q["answers"] != no
                bad["dependent rule or answer shown before the pass"] += q["sent"] and bool(q["dependent_rules_before_pass"] or q["dependent_answers_before_pass"] or q["cached"])
        g = A["shared_graph"]
        for other in ("central", "exact_local"):
            bad[f"{other} differs from shared_graph"] += A[other]["key"] != g["key"] or A[other]["answers"] != g["answers"] or A[other]["selected"] != g["selected"]
            seen["identity episodes"] += 1
        bad["guard"] += any(v[0] or v[1] != v[2] or v[2] != v[3] for v in x["guards"].values()) + sum(x["refused"].values())
        bad["exact cache hits"] += A["D_cache"]["hits"]
    return dict(differences={k: bad[k] for k in sorted(bad)}, looked_at=dict(seen))


def stale(p):
    """Answers still served after the only support of a rule was withdrawn."""
    out = {}
    for arm in ("shared_flat", "shared_graph"):
        by, grade = Counter(), Counter()
        for e in p.eps:
            now = p.answers(e, "shared_graph", "without_first")
            for u, a in p.answers(e, arm, "without_first").items():
                if a != now[u]:
                    by[p.block[e]] += 1
                    grade[exact.grade(p.stories[u]["answer"], a)] += 1
        out[arm] = dict(stale_answers=sum(by.values()), blocks=len(by), by_block=dict(sorted(by.items())), as_graded=dict(grade))
    return out


def traces(p):
    """Every answer of D that differs from its answer without a lesson, with rules, supports and what the late notice did."""
    out, n = [], Counter()
    for e, x in p.rows.items():
        g, no = x["arms"]["shared_graph"], x["arms"]["no_lesson"]["answers"]
        for u, a in sorted(g["answers"].items()):
            if a == no[u]:
                continue
            pr = g["proofs"].get(u, [])
            gone = [g[w]["answers"][u] != a for w in ("without_first", "without_second")]
            n["changed"] += 1
            n["with a rule and two transferred origins on a cheapest proof"] += bool(pr) and all(len(c) == 2 for q in pr for c in q["supports"])
            n["falls with either origin"] += all(gone)
            n["donors at two peers"] += len(g["donors"]) == 2
            n[exact.grade(p.stories[u]["answer"], a)] += 1
            out.append(dict(block=x["block"], episode=e, case=u, grade=exact.grade(p.stories[u]["answer"], a), rules=[q["rule"] for q in pr], supports=[q["supports"] for q in pr], falls_with=gone, calls_by_D=0))
    return out, dict(n)


def peers(p):
    """Blocks with a gain over no lesson that rests on receipts of one peer only."""
    win, one = 0, 0
    for b in p.slots:
        who, net = set(), 0
        for e in (e for e in p.eps if p.block[e] == b):
            A = p.rows[e]["arms"]
            d = sum(exact.points(exact.grade(p.stories[u]["answer"], A["shared_graph"]["answers"][u])) - exact.points(exact.grade(p.stories[u]["answer"], a)) for u, a in A["no_lesson"]["answers"].items())
            net += d
            who |= set(A["shared_graph"]["donors"]) if d else set()
        win += net > 0
        one += net > 0 and len(who) == 1
    return dict(blocks_with_gain=win, resting_on_one_peer=one)


def slices(p, paired):
    novelty, pool = load(p.sealed / "novelty.json"), {tuple(g["chain"]) for g in p.stories.values() if g["role"] == "donor"}
    out = {}
    for name, f in (("chain in a donor pool of this panel", lambda c, u: c in pool), ("chain only in an earlier panel", lambda c, u: c not in pool and novelty[u]), ("chain-disjoint", lambda c, u: c not in pool and not novelty[u])):
        r = [x for x in paired if f(tuple(p.stories[x["case"]]["chain"]), x["case"])]
        out[name] = {k: v for k, v in exact.compare(r).items() if k in ("targets", "control", "candidate", "net")} if r else dict(targets=0)
    return out


def costs(p, T):
    lock = [load(p.folder / "locked" / f"{e}.json")["cost"] for e in p.eps]
    base = T["no_lesson"]["points"]
    ratio = lambda a, b: Fraction(a, b) if b > 0 else None
    out = dict(forecast_seconds={s: round(sum(c["forecast"][s]["seconds"] for c in lock), 1) for s in "ABCDX"}, choose_seconds={k: round(sum(c["choose"][k] for c in lock), 1) for k in lock[0]["choose"]}, summary_bytes_inside_the_group=sum(c["summary_bytes"] for c in lock), arms={})
    for a in ("D_graph", "D_pair", "shared_graph", "shared_static", "shared_pair", "plus4"):
        t, net = T[a], T[a]["right"] - T["no_lesson"]["right"]
        out["arms"][a] = dict(calls=t["calls"], calls_by_D=t["calls_by_D"], net_correct=net, net_points=t["points"] - base, calls_per_net_correct=ratio(t["calls"], net), D_calls_per_net_correct=ratio(t["calls_by_D"], net), bytes_per_net_correct=ratio(t["bytes"], net), donors_forecast_per_episode=DONORS)
    return out


def main(split):
    begin(split)
    p = Panel(split)
    T, out = {a: arm_table(p, a) for a in ARMS}, dict(split=split, label="single-host simulation; one reply origin; reader " + ROUTE, episodes=len(p.eps), blocks=len(p.slots))
    out["arms"], out["contrasts"] = T, {}
    for name, (a, b) in CONTRASTS.items():
        P = p.paired(a, b)
        write_rows(p.folder / f"paired-{name}.jsonl", P)
        out["contrasts"][name] = dict(control_arm=a, candidate_arm=b, **three(P, p.slots, p.per))
    c = out["contrasts"]
    out["checks"], out["stale"], out["cost"], out["peers"], out["slices"] = checks(p), stale(p), costs(p, T), peers(p), slices(p, p.paired(*CONTRASTS["primary"]))
    t, out["traces"] = traces(p)
    write_rows(p.folder / "traces.jsonl", t)
    ident = out["checks"]["differences"]
    lock = {e: load(p.folder / "locked" / f"{e}.json")["plans"]["shared"] for e in p.eps}
    differ = {p.block[e] for e, x in lock.items() if (x["split"]["a"], x["split"]["b"]) != (x["first"]["a"], x["first"]["b"])}
    lift, firm = signal(c["schedule"])
    out["decision"] = dict(equivalence=equivalence(c["primary"]), kit_quality_rule_primary=signal(c["primary"])[0], all_identity_checks_zero=not any(ident.values()), blocks_with_another_first_choice=len(differ), blocks_with_another_answer=sum(any(r["control"] != r["candidate"] for r in p.paired(*CONTRASTS["schedule"]) if r["block"] == b) for b in p.slots), schedule_rule=lift, schedule_firm=firm)
    new = {k: c[k]["harms"] for k in ("lesson_shared", "primary")}
    out["safety"] = {k: dict(Counter(h["move"] for h in v)) for k, v in new.items()}
    save(p.folder / "score.json", exact.text(out))
    s = c["primary"]["study"]
    print(json.dumps(exact.text(dict(arms={a: [t[g] for g in exact.GRADES] + [t["lesson_episodes"], t["values_right"], t["values_wrong"]] for a, t in T.items()}, primary={k: s[k] for k in ("mean", "interval95", "slot_interval95", "positive", "negative", "zero", "leave_best_block_out", "leave_one_slot_out_least")}, checks=out["checks"], stale={k: v["stale_answers"] for k, v in out["stale"].items()}, decision=out["decision"], traces=out["traces"], peers=out["peers"], safety=out["safety"]))))


if __name__ == "__main__":
    main(sys.argv[1])
