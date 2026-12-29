"""All numbers of part A. Joins sealed answers after serving is fixed. python -B score_seed.py SPLIT ROUTE"""
from lane import *
import exact
from tables import read_tables

CONTRASTS = (("split", "pair"), *(("no_lesson", a) for a in (*TWO_CALLS, "all24")), ("forecast_only", "pair"), ("trace_shuffled", "pair"), ("first", "split"), ("informative", "split"), ("hash_eligible", "split"), ("split", "adaptive2"), ("split", "own_choice"))
CORPUS = ("data/nt3/train.csv", "data/nt3/validation.csv")


class Scored:
    """One panel and route: sealed answers, tables, served rule set of every arm and episode."""

    def __init__(self, folder, sealed, route, serve):
        self.folder, self.route = Path(folder), route
        reader, self.readout = route.split("-")
        g = load(Path(sealed) / "gold.json")
        self.stories, self.truth = g["stories"], g["truth"]
        self.table = read_tables(folder, reader)
        self.slots, self.block = blocks_of(folder)
        self.serve = serve                                                   # {(episode, arm): key}

    def answers(self, episode, k):
        t = self.table[episode, k]
        if len(t) != TARGETS:
            raise SystemExit("Not all targets are in the table")
        return {u: by[self.readout] for u, by in t.items()}

    def paired(self, control, candidate, episodes=None):
        out = []
        for e in sorted(episodes or self.block):
            a, b = self.answers(e, self.serve[e, control]), self.answers(e, self.serve[e, candidate])
            out += [dict(block=self.block[e], case=u, gold=self.stories[u]["answer"], control=a[u], candidate=b[u]) for u in sorted(a)]
        return out


def served(folder, route):
    return {(r["episode"], r["arm"]): r["key"] for r in rows(Path(folder) / f"candidates-{route}.jsonl")}


def rules_of_key(k):
    return {int(x.split("=")[0]): x.split("=")[1] for x in k.split(",") if x}


def arm_row(S, cand, arm, times=None):
    R = [r for r in cand if r["arm"] == arm]
    c, right, wrong, slots, bad = Counter(), set(), set(), Counter(), 0
    for r in R:
        c.update(exact.grade(S.stories[u]["answer"], x) for u, x in S.answers(r["episode"], r["key"]).items())
        for j, v in rules_of_key(r["key"]).items():
            slot = S.eps[r["episode"]]["pair"][j]
            good = S.truth[r["episode"]][j] == v
            (right if good else wrong).add((slot, v))
            slots["right" if good else "wrong"] += 1
    calls, base = sum(r["calls"] for r in R), S.base
    n = sum(c.values())
    gain = exact.utility(c) - base
    return dict(targets=n, **{g: c[g] for g in exact.GRADES}, points=exact.utility(c), utility=Fraction(exact.utility(c), n), coverage=Fraction(c["right"] + c["wrong"] + c["unsupported"], n), false_accept=Fraction(c["unsupported"], c["unsupported"] + c["quiet"]) if c["unsupported"] + c["quiet"] else None,
                calls=calls, unknown_replies=sum(r["unknown"] for r in R), conflicts=sum(r["conflict"] for r in R), lesson_episodes=sum(bool(r["key"]) for r in R), slot_values_right=slots["right"], slot_values_wrong=slots["wrong"], distinct_right=len(right), distinct_wrong=len(wrong),
                gain_points=gain, gain_per_call=Fraction(gain, calls) if calls else None, calls_per_distinct_right_value=Fraction(calls, len(right)) if right else None)


def corpus_chains():
    """Relation-word chains of the reader's own corpora, from their stated edges."""
    import ast
    out = set()
    for f in CORPUS:
        for r in old.rows_of(old.NT3 / f):
            out.add(tuple(K.normalise(w) for w in ast.literal_eval(r["edge_types"])))
    return out


def slices(S, sealed, paired, corpus):
    """The contrast by where the target's relation-word chain was seen before."""
    novelty, pools_ = load(Path(sealed) / "novelty.json"), defaultdict(set)
    for u, g in S.stories.items():
        if g["role"] == "donor":
            pools_[g["episode"]].add(tuple(g["chain"]))
    every = set().union(*pools_.values())
    name = {}
    for r in paired:
        g = S.stories[r["case"]]
        c = tuple(g["chain"])
        name[r["case"]] = "own 24 donors" if c in pools_[g["episode"]] else "another donor pool of this panel" if c in every else "an earlier panel only" if novelty[r["case"]] else "chain-disjoint"
    out = {}
    for s in sorted(set(name.values())):
        x = exact.compare([r for r in paired if name[r["case"]] == s])
        out[s] = {k: x[k] for k in ("targets", "control", "candidate", "moves", "net")}
    out["in the reader's training or validation corpus"] = sum(tuple(S.stories[r["case"]]["chain"]) in corpus for r in paired)
    return out


def decide(c, different_blocks, feasible):
    """The registered words for pair minus split."""
    s = c["study"]
    lift = s["mean"] >= Fraction(3, 100) and s["interval95"][0] > 0 and s["leave_best_block_out"] > 0 and c["coverage_candidate"] >= c["coverage_control"]
    word = "REGRESSION" if s["interval95"][1] < 0 else "INCONCLUSIVE" if different_blocks < 8 else "SIGNAL_FOR_REPLICATION" if lift and feasible else "NO_GAIN_SHOWN"
    fragile = word == "SIGNAL_FOR_REPLICATION" and not (s["slot_interval95"][0] > 0 and s["leave_one_slot_out_least"] > 0)
    return dict(word=word + (", fragile" if fragile else ""), quality_rule_met=lift, feasible=feasible, safety="blocked" if c["harms"] else "no harmful move seen", harmful_moves=len(c["harms"]))


def cached(S, folder):
    """The exact cache: a donor of the same family with the same question. Expected none."""
    reg = load(Path(folder) / "registry.json")
    fam = {reg[u] for u, g in S.stories.items() if g["role"] == "donor"}
    return sum(reg[u] in fam for u, g in S.stories.items() if g["role"] == "target")


def main(split, route):
    s = begin(split)
    folder, sealed = s["folder"], s["sealed"]
    S, cand, lock = Scored(folder, sealed, route, served(folder, route)), rows(folder / f"candidates-{route}.jsonl"), load(folder / f"locked-{route}.json")["episodes"]
    S.eps = {e["episode"]: e for e in load(folder / "episodes.json")}
    S.base = 0
    S.base = arm_row(S, cand, "no_lesson")["points"]
    out = dict(split=split, route=route, arms={a: arm_row(S, cand, a) for a in ARMS}, contrasts={}, exact_cache_hits=cached(S, folder))
    out["arms"]["exact_cache"] = dict(out["arms"]["no_lesson"], calls=out["arms"]["split"]["calls"], note="serves the base table: no target shares a family with a donor", hits=out["exact_cache_hits"])
    for a, b in CONTRASTS:
        P = S.paired(a, b)
        write_rows(folder / f"paired-{route}-{b}-minus-{a}.jsonl", P)
        out["contrasts"][f"{b} - {a}"] = exact.compare(P, S.slots, 2 * TARGETS, len(S.slots))
    differ = {b: any(tuple(lock[e]["plans"]["pair"][k] for k in "ab") != tuple(lock[e]["plans"]["split"][k] for k in "ab") for e in lock if lock[e]["twin"] == b) for b in S.slots}
    served_differ = {b: any(S.serve[e, "pair"] != S.serve[e, "split"] for e in lock if lock[e]["twin"] == b) for b in S.slots}
    out["blocks_with_different_questions"], out["blocks_with_different_served_rules"] = sum(differ.values()), sum(served_differ.values())
    feasible = load(LANE / "feasibility.json")["confirmatory"] if (LANE / "feasibility.json").exists() else None
    out["decision"] = decide(out["contrasts"]["pair - split"], sum(differ.values()), feasible)
    corpus = corpus_chains()
    out["slices"] = {f"{b} - {a}": slices(S, sealed, S.paired(a, b), corpus) for a, b in (("split", "pair"), ("no_lesson", "pair"), ("no_lesson", "split"))}
    times = load(folder / f"lock-times-{route}.json")
    out["seconds"] = dict(forecasts=round(sum(t["forecasts"] for t in times.values()), 2), matrix=round(sum(t["matrix"] for t in times.values()), 2), note="the full 12 x 12 matrix is charged to every active arm; the static first arm alone would need 12 of 144 cells", first_natural_cells=12)
    save(folder / f"metrics-{route}.json", exact.text(out))
    c = out["contrasts"]["pair - split"]
    print(split, route, json.dumps(exact.text(dict(decision=out["decision"], net=c["net"], mean=c["study"]["mean"], interval=c["study"]["interval95"], slot=c["study"]["slot_interval95"], signs=[c["study"][k] for k in ("positive", "negative", "zero")], different=out["blocks_with_different_questions"], arms={a: [x["right"], x["wrong"], x["unsupported"], x["lesson_episodes"]] for a, x in out["arms"].items()}))))


if __name__ == "__main__":
    main(*sys.argv[1:])
