"""The channel model, by exact enumeration. python -B channel_v110.py dev2|main      Evaluator only; simulated replies, simulated dependence.
For every lesson all 81 pairs of checker worlds (index 0 = ordinary reply, 1..8 = one false world for the whole lesson). Only equal definite replies count. Then the expectation under every law as exact rationals.
Rows: cells (one per lesson, menu, arm and index pair) and expected (one per lesson, menu, arm, policy, p, rho). Counts are integers per 48 targets, against the protected answer (the lesson before the check)."""
from lane110 import *
import heavy
from coupling import agree, check, expected, law
from exact import HARM, grade
from tables import read_tables
from tree19 import make_case, serve

ARMS = {"A+B": ("A", "B"), "A+A2": ("A", "A2")}                              # the primary contrast uses A+B in both arms: same calls, same honest replies, only the law differs
FALSE = {(k, k): Fraction(1, 8) for k in range(1, 9)}                         # both checkers always in the same false world


def laws():
    out = {(p, r): law(8, p, r) for p in P_GRID for r in RHO_GRID}
    out["1", "1"] = FALSE
    for d in out.values():
        check(d)
    return out


class Lesson:
    """One protected lesson: what every policy serves after given agreed replies, and the integer counts of its targets."""

    def __init__(self, ep, sid, table, gold):
        self.ep, self.z, D = ep, ep["lessons"][sid], ep["seen"]
        self.S = D["standard"]
        std = [D["standard"][u] for u in self.z["bank"]]
        self.case = make_case(ep["episode"], sid, D["worlds"], self.z["rules"], [(D["standard"][u], a) for u, a in self.z["receipts"]], std, std)
        self.table, self.gold, self.served, self.counted = table, gold, {}, {}
        self.lesson = key(self.z["rules"])
        self.base = {u: grade(gold[u], by["B"]) for u, by in table[ep["episode"], self.lesson].items()}
        if len(self.base) != TARGETS:
            raise SystemExit("Targets are missing")

    def serve(self, uids, agreed, clash=False):
        k = tuple(zip(uids, agreed))
        if k not in self.served:
            got, note = serve(self.case, [(self.S[u], t) for u, t in k])
            self.served[k] = {a: got[a] for a in POLICIES if a != "HOLD"}, note["status"], note["forced"]
        got, status, forced = self.served[k]
        return dict(got, HOLD="" if clash or status in ("DISPUTED", "CONFLICT") else self.lesson), status

    def counts(self, rules):
        """right, wrong, open, unsupported, quiet, harm, utility, coverage of the 48 targets under a rule set."""
        if rules not in self.counted:
            t = self.table[self.ep["episode"], rules]
            g = {u: grade(self.gold[u], t[u]["B"]) for u in self.base}
            n = Counter(g.values())
            c = {k: n[k] for k in ("right", "wrong", "open", "unsupported", "quiet")}
            self.counted[rules] = dict(c, harm=sum((self.base[u], g[u]) in HARM for u in g), utility=c["right"] - c["wrong"] - c["unsupported"], coverage=c["right"] + c["wrong"] + c["unsupported"])
        return self.counted[rules]


def lessons(split):
    s = SPLITS[split]
    lock, sealed = opened(s["folder"] / f"locked-{ROUTE}.json"), opened(s["sealed"] / f"replies-{ROUTE}.json")
    table, gold = read_tables(s["folder"], READER), {u: g["answer"] for u, g in load(s["sealed"] / "gold.json")["stories"].items()}
    said = defaultdict(dict)
    for r in sealed["replies"]:
        said[r["episode"]][r["probe"]] = r
    for name, p in sorted(sealed["picks"].items()):
        if p["lesson"]:
            yield p, Lesson(lock[name], p["lesson"], table, gold), said[name]


def cells(x, said, uids, arm):
    """{(i, j): row} for two checkers; {(i,): row} for one reply per probe."""
    out = {}
    two = isinstance(arm, tuple)
    for ij in product(range(9), repeat=2 if two else 1):
        raw = [[said[u][c][i] for c, i in zip(arm if two else (arm,), ij)] for u in uids]
        got = [agree(*r) if two else r[0] for r in raw]
        clash = two and any(None not in r and r[0] != r[1] for r in raw)
        rules, status = x.serve(uids, got, clash)
        out[ij] = dict(agreed=got, clash=clash, status=status, rules=rules, counts={a: x.counts(k) for a, k in rules.items()})
    return out


def main(split):
    begin(split)
    folder, all_laws, C, E = SPLITS[split]["folder"], laws(), [], []
    with heavy.slot("v110: channel " + split):
        for p, x, said in lessons(split):
            head = {k: p[k] for k in ("block", "episode", "kind")}
            jobs = [("standard", n, a, x.z["checks"]["standard"]["probes"]) for n, a in ARMS.items()] + [("standard", "A, 2 calls", "A", x.z["checks"]["standard"]["probes"]), ("four", "A, 4 probes", "A", x.z["four"])]
            for menu, arm, who, uids in jobs:
                if len(uids) < 2:
                    uids = []                                                 # no opportunity: the protected state stays, the lesson stays in every denominator
                got = cells(x, said, uids, who)
                C += [dict(head, menu=menu, arm=arm, probes=len(uids), index=list(ij), agreed=r["agreed"], clash=r["clash"], status=r["status"], rules=r["rules"], counts=r["counts"]) for ij, r in got.items()]
                for (pp, rho), d in all_laws.items():
                    if len(next(iter(got))) == 1:
                        if rho != "1":
                            continue                                          # one checker has one world: only its marginal exists
                        d = {(i,): w for (i, _), w in d.items()}
                    for a in POLICIES:
                        ex = {m: expected(d if len(next(iter(d))) == 2 else {(i, 0): w for (i,), w in d.items()}, (lambda i, j, m=m, a=a: got[(i, j) if (i, j) in got else (i,)]["counts"][a][m])) for m in ("harm", "utility", "coverage", "wrong", "unsupported", "right")}
                        E.append(dict(head, menu=menu, arm=arm, probes=len(uids), policy=a, p=pp, rho=rho, expected={m: frac(v) for m, v in ex.items()}))
    write_rows(folder / f"cells-{ROUTE}.jsonl", C)
    write_rows(folder / f"expected-{ROUTE}.jsonl", E)
    print("cells", len(C), "expected", len(E))


if __name__ == "__main__":
    main(sys.argv[1])
