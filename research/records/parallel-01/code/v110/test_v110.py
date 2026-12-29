"""Planted faults of design section 10. python -B test_v110.py      Works on development data only."""
from lane110 import *
import copy, shutil
import channel_v110 as CH, score_v110 as S, observed_v110 as OB, scorer2, tree_b
import policy
from coupling import agree, check, expected, law
from durable import after_withdrawal, durable_ok, provisional_ok
from exact import study
begin("dev2")
s = SPLITS["dev2"]
folder, T = s["folder"], LANE / "tmp/test"
shutil.rmtree(T, ignore_errors=True)
T.mkdir(parents=True)
done = []


def ok(what, good):
    done.append(dict(test=what, good=bool(good)))
    print("ok  " if good else "FAIL", what, flush=True)


def refuses(f, kinds=(ValueError, SystemExit, AssertionError)):
    try:
        f()
    except kinds:
        return True
    return False


# 1 laws
one, zero = law(8, "0.05", "1"), law(8, "0.05", "0")
m = {0: Fraction(95, 100), **{k: Fraction(5, 800) for k in range(1, 9)}}
ok("1 rho 1 has no mass off the diagonal, rho 0 is the product, marginals are equal", all(i == j for i, j in one) and all(w == m[i] * m[j] for (i, j), w in zero.items()) and check(one) == check(zero) == m)
bent = dict(one)
bent[0, 0] += Fraction(1, 1000)
ok("1 a law with another mass is refused", refuses(lambda: expected(bent, lambda i, j: 1)) and refuses(lambda: check(bent)))

C, E = rows(folder / f"cells-{ROUTE}.jsonl"), rows(folder / f"expected-{ROUTE}.jsonl")
R = S.Rows(E)
base = {(r["episode"], r["menu"], r["arm"]): r for r in C if set(r["index"]) == {0}}
ok("2 p = 0 is the truthful run, integer for integer", all(unfrac(e["expected"][x]) == base[e["episode"], e["menu"], e["arm"]]["counts"][e["policy"]][x] for e in E if e["p"] == "0" for x in e["expected"]))
ok("3 a contrast between two error rates is refused", refuses(lambda: R.contrast("harm", "clean", S.pick("1", "1"), S.pick("0.05", "0"))))

# 4 ancestry
W = ((("a"), ("b")), ("a", "c"), ("d", "b"), ("d", "c"))
P = [policy.Prediction(u, r, ("t1", "t2", "t3", "t4"), (frozenset({0, 1}),) * 4) for u, r in (("u1", "f1"), ("u2", "f2"))]
R1 = [policy.Receipt(P[0], "t1", "A", ANCESTRY["A"]), policy.Receipt(P[1], "t1", "B", ANCESTRY["B"])]
ok("4 A and B with their declared ancestry corroborate nothing, durable stays false", policy.resolve(W, R1)["candidate"] and not policy.resolve(W, R1)["corroborated"] and provisional_ok(R1) and not durable_ok(R1, conflict=False, replayed=True))
R2 = [R1[0], policy.Receipt(P[1], "t1", "B", frozenset({"impl:tree-b"}))]
ok("4 with the shared ancestry removed from a copy the assertion would fire", policy.resolve(W, R2)["corroborated"] and durable_ok(R2, conflict=False, replayed=True))
ok("4 durable needs every condition", not durable_ok(R2) and not durable_ok(R2, conflict=False) and not durable_ok(R2, conflict=False, replayed=True, replaces=True) and not durable_ok(R2, conflict=False, replayed=True, replaces=True, authority=True) and durable_ok(R2, conflict=False, replayed=True, replaces=True, authority=True, application_test=True))
ok("4 a withdrawal needs no vote", not provisional_ok(after_withdrawal(R1, "f1")) and [r.pred.root for r in after_withdrawal(R1, "f1")] == ["f2"])
no_dep = [policy.Receipt(P[0], "t1", "A", frozenset()), policy.Receipt(P[1], "t1", "B", frozenset({"x"}))]
ok("4 undeclared ancestry is not independence", not durable_ok(no_dep, conflict=False, replayed=True))

# 5 sign flip
slots = {p["block"]: tuple(p["pair"]) for p in opened(s["sealed"] / f"replies-{ROUTE}.json")["picks"].values()}
D = R.contrast("harm", "clean", S.pick("0.20", "1"), S.pick("0.20", "0"))
names = [b for b in D if D[b]]
if True:                                                                    # dev2 has one clean block, KINTYPE the sign test uses invented values on the six dev blocks
    X = {b: Fraction(i - 2, 96) for i, b in enumerate(sorted(slots))}
    flip = dict(X)
    flip[sorted(slots)[5]] *= -1
    a, b = scorer2.values(X, slots), scorer2.values(flip, slots)
    ok("5 one flipped sign is found by both scorers", (a["positive"], a["negative"]) != (b["positive"], b["negative"]) and [study(flip, slots)[k] for k in ("positive", "negative", "zero")] == [b[k] for k in ("positive", "negative", "zero")])
ok("5 both scorers agree on every dev contrast", all(S.both(R.contrast(x, k, S.pick(p, "0", policy=a), S.pick(p, "1", policy=a)), slots) for p in P_GRID for a in ("W", "R", "E+") for x, k in (("harm", "clean"), ("utility", "mixed"), ("harm", "double-fault"))))

# 6 and 7 store
import subprocess, sys as _s
import store_v110 as ST
G = T / "store"
(G / "world").mkdir(parents=True)
jobs = json.loads(json.dumps(ST.make_jobs("dev2", 2)[0]))
n0 = next(n for n in jobs if n.endswith("truthful"))
j = {n0: jobs[n0]}
save(G / "jobs.json", j)
step = lambda name, w="world", f="jobs.json": ST.process("steps_v110.py", name, G / f, G / w)
first = step("learn")[n0]
moved, now, alone = step("deliver")[n0], step("regate")[n0], step("alone")[n0]
ok("6 withdrawal: stale views are not served, late copies revive nothing, protected scope unchanged", all(x["moved"]["arms"] is None and x["after_late"] == x["after"] and set(x["again"]) <= {"withdrawn", "revoked"} and x["after"]["protected"] == first["protected"] for x in alone.values()) and len(alone) == 4 + len(jobs[n0]["receipts"]))
merged = copy.deepcopy(j)
q = [u for u, _ in merged[n0]["receipts"]]
merged[n0]["register"][q[1]] = merged[n0]["register"][q[0]]
save(G / "merged.json", merged)
(G / "world2").mkdir()
one_family = step("learn", "world2", "merged.json")[n0]
ok("7 two receipts under one family root lose a vote: the full lesson is gone", first["arms"] and first["arms"]["U"] == jobs[n0]["lesson"] and not (one_family["arms"] or {}).get("U") == first["arms"]["U"])

# 8 planted error in B
z = [dict(a="KINWORD", a2="KINWORD", b="KINWORD", c="KINWORD", c_covers=True, block=0, family="f") for _ in range(10)]
bad = copy.deepcopy(z)
bad[0]["b"] = "KINWORD"
t = OB.tell(bad, "a", "b")
both = copy.deepcopy(bad)
both[0]["a"] = "KINWORD"
t2 = OB.tell(both, "a", "b")
ok("8 one planted error of B is one error and not a joint one; it is joint only when A errs too", (t["error_b"], t["error_a"], t["both_wrong"], t["conditional_b_given_a"]) == (1, 0, 0, None) and (t2["both_wrong"], t2["same_wrong"], t2["conditional_b_given_a"]) == (1, 1, 1.0))
ev, an = load(s["sealed"] / "events.json"), load(s["sealed"] / "answers.json")
diff, seen, silent, extra, kinds = 0, 0, 0, 0, Counter()
for u, a in an.items():
    for q_, v in a.items():
        if v["in_tree"]:
            x, y = tree_b.reply(ev[u], *map(int, q_.split(",")))  , v["tree"]
            seen += 1
            silent += x is None and y is not None
            extra += x is not None and y is None
            diff += None not in (x, y) and x != y
            if x != y:
                kinds[f"{y} read as {x}"] += 1
save(folder / "tree-b-on-dev.json", dict(pairs=seen, other_word=diff, silent=silent, answers_where_c_has_none=extra, kinds=dict(kinds.most_common())))
print("tree_b against the family relation on dev:", dict(pairs=seen, other_word=diff, silent=silent, extra=extra), dict(kinds.most_common(12)))
ok("8 B was measured against C on dev (its differences are its errors)", seen > 1000)

# 9 enumeration against simulation, dev only, never a result
rng_ = random.Random(1)
r9 = {tuple(r["index"]): r["counts"]["W"]["harm"] for r in C if r["kind"] == "clean" and r["menu"] == "standard" and r["arm"] == "A+B" and r["block"] == (names or sorted(D))[0]}
good9 = True
for rho in RHO_GRID:
    d = law(8, "0.20", rho)
    ks = list(d)
    got = rng_.choices([r9[k] for k in ks], weights=[float(d[k]) for k in ks], k=200000)
    mean = sum(got) / len(got)
    se = (sum((x - mean) ** 2 for x in got) / len(got) / len(got)) ** .5
    good9 &= abs(mean - float(expected(d, lambda i, j: r9[i, j]))) <= max(3 * se, 1e-12)
ok("9 enumeration and 200,000 draws agree within three standard errors", good9)

# 10 order and parts
shuffled = E[:]
random.Random(2).shuffle(shuffled)
parts = [e for n in (4, 5) for k in range(n) for e in E[k::n]]
ok("10 other orders and numbers of parts give identical rationals", S.row(S.Rows(shuffled), slots, "0.20", 6) == S.row(R, slots, "0.20", 6) == S.row(S.Rows([e for k in range(5) for e in E[k::5]]), slots, "0.20", 6) == S.row(S.Rows([e for k in range(4) for e in E[k::4]]), slots, "0.20", 6))
ok("10 a repeated row is refused", refuses(lambda: S.Rows(parts)))

# 11 missing stratum
Z = R.contrast("harm", "double-fault", S.pick("0.20", "1"), S.pick("0.20", "0"))
gone = sorted(Z)[0]
less = S.Rows([e for e in E if not (e["kind"] == "double-fault" and e["block"] == gone)])
d2 = less.contrast("harm", "double-fault", S.pick("0.20", "1"), S.pick("0.20", "0"))
ok("11 a missing stratum leaves the mean, it is not a zero", gone not in d2 and len(d2) == len(Z) - 1 and S.study(d2)["mean"] == sum(v for b, v in Z.items() if b != gone) / (len(Z) - 1))
one_block = S.Rows([e for e in E if e["kind"] != "mixed" or e["block"] == R.blocks("mixed")[0]])
w1 = S.word(S.row(one_block, slots, "0.20", 6), 9, "POWERED")
ok("11 a stratum with fewer than two blocks gives no gate and no pass", w1["gate"] is None and w1["word"] == "INCONCLUSIVE")

# locks
fake = T / "lock.json"
seal(fake, dict(a=1))
x = load(fake)
x["body"]["a"] = 2
fake.write_text(json.dumps(x), encoding="utf-8")
ok("a changed lock and a missing lock are refused", refuses(lambda: opened(fake)) and refuses(lambda: opened(T / "none.json")) and refuses(lambda: seal(fake, {})))
import make_v110
real = make_v110.P01
make_v110.P01 = T
(T / "x/dev/done").mkdir(parents=True)
(T / "x/dev/done/made.json").write_text("", encoding="utf-8")
free = make_v110.panels() == {}
(T / "x/dev/made.json").write_text("", encoding="utf-8")
ok("an empty marker in `done` is skipped, an unreadable panel record stops the generation", free and refuses(make_v110.panels))
make_v110.P01 = real
save(LANE / "tests.json", dict(passed=sum(t["good"] for t in done), of=len(done), tests=done))
print(sum(t["good"] for t in done), "of", len(done))
if not all(t["good"] for t in done):
    raise SystemExit(1)
