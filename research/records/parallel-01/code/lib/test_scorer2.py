"""Planted changes for scorer2.py."""
import random, sys
from collections import Counter
from fractions import Fraction as F
sys.path.insert(0, "<local>")
import scorer2 as S

n_ok = 0
def ok(what, good):
    global n_ok
    print("ok  " if good else "FAIL", what)
    if not good: raise SystemExit(1)
    n_ok += 1
def refuses(f):
    try: f()
    except (ValueError, KeyError): return True
    return False

rng = random.Random(5)
slots, rows = {}, []
for b in range(24):
    slots[f"b{b:02}"] = tuple(rng.sample([0, 1, 2, 3, 4, 5, 6, 7, 9], 2))
    for c in range(96):
        g = None if c % 4 == 3 else rng.choice("xyz")
        rows.append({"block": f"b{b:02}", "case": f"{b}-{c}", "gold": g, "control": rng.choice(["x", "y", None, None]), "candidate": rng.choice([g, g, "x", None])})
a = S.compare(rows, slots)
hand = Counter()
for r in rows:
    p = lambda z: 0 if z is None else (1 if z == r["gold"] else -1)
    hand[r["block"]] += p(r["candidate"]) - p(r["control"])
ok("block integers equal a hand count", all(a["per_block"][b]["net"] == hand[b] for b in slots) and a["net"] == sum(hand.values()))
ok("mean is exact", a["study"]["mean"] == F(sum(hand.values()), 96 * 24))
for z in (rows[::-1], rng.sample(rows, len(rows))):
    ok("another order gives the identical result", S.compare(z, slots) == a)
def plant(want, new):
    q = [dict(r) for r in rows]
    i = next(i for i, r in enumerate(q) if S.kind(r["gold"], r["candidate"]) == want)
    q[i]["candidate"] = new(q[i])
    return q[i]["block"], S.compare(q, slots)
for want, new, step in (("right", lambda r: None, -1), ("right", lambda r: "bad", -2), ("open", lambda r: r["gold"], 1), ("quiet", lambda r: "bad", -1)):
    b, c = plant(want, new)
    ok(f"planted {want} change moves its block by {step}", c["net"] == a["net"] + step and [k for k in slots if c["per_block"][k] != a["per_block"][k]] == [b])
ok("missing row refused", refuses(lambda: S.compare(rows[1:], slots)))
ok("repeated case refused", refuses(lambda: S.compare(rows + rows[:1], slots)))
ok("a block without slots refused", refuses(lambda: S.compare(rows, {k: v for k, v in slots.items() if k != "b03"})))
v = {b: F(i - 3, 7 * (i + 1)) for i, b in enumerate(sorted(slots))}
s = S.values(v, slots)
f = dict(v); f["b20"] = -f["b20"]
t = S.values(f, slots)
ok("one flipped sign changes the sign counts", (t["positive"], t["negative"]) == (s["positive"] - 1, s["negative"] + 1))
w = {b: 0 for b in slots}; w["b05"] = 1
one = S.values(w, slots)
ok("one-block effect: best-out mean 0, lower end 0, fragile", one["leave_best_out"] == 0 and one["interval"][0] == 0 and one["fragile"] and one["zero"] == 23)
c = S.values({b: F(1, 10) for b in slots}, slots)
ok("constant effect: every interval is the constant, not fragile", c["interval"] == [F(1, 10)] * 2 == c["slot_interval"] and not c["fragile"])
drop = S.values({b: v[b] for b in v if 0 not in slots[b]})
ok("leave-one-slot-out equals the study without those blocks", drop["mean"] == s["leave_slot_out"][0])
ok("ends: index 250 and 9749", S.ends(list(range(10000))) == [250, 9749])
two = S.values({"a": 1, "b": 0}, {"a": (0, 1), "b": (2, 3)})
ok("empty slot draws are redrawn and counted", two["slot_redrawn"] > 0)
print(n_ok, "of", n_ok)
