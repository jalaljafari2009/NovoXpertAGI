"""The small solver and the question logic of the replay. Standard library only; written for the replay from the description of the rules, not copied from the code of the lanes.
A word is an alias with a type alias and a form (a or b). An edge (x, y, w) reads: w is what y is to x."""
import heapq, json
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path


class Tongue:
    """The language of one block under its own aliases, with the rules that the learner is given: the table without the two slots under study."""

    def __init__(self, path):
        v = json.loads(Path(path).read_text(encoding="utf-8"))
        self.words = {w: tuple(x) for w, x in v["words"].items()}
        self.word_of = {x: w for w, x in self.words.items()}
        self.order = sorted(self.words)
        self.inverse, self.slots, self.pair = v["inverse"], [[tuple(k) for k in s] for s in v["slots"]], tuple(v["pair"])
        self.partial = {tuple(k.split("+")): t for k, t in v["rules"].items()}
        self.hidden = {k: j for j, s in enumerate(self.slots) for k in s}

    def table(self, values):
        """The visible rules plus values {place in the pair: type}; the mirrored rule of a slot has the inverse type."""
        t = dict(self.partial)
        for j, v in values.items():
            keys = self.slots[int(j)]
            t[keys[0]] = v
            if len(keys) == 2:
                t[keys[1]] = self.inverse[v]
        return t


def close(T, edges, q, table, hidden=()):
    """Cheapest derivations up to the first settled cost of the question. Returns (answer, {item: cost}, whether a hidden key was asked for)."""
    words, word_of, cost, out, into, heap, best, asked, found = T.words, T.word_of, {}, {}, {}, [], None, False, set()
    a0, b0 = q
    for a, b, w in edges:
        if a != b:
            heap.append((1, a, b, w))
    heapq.heapify(heap)
    while heap:
        c, a, b, w = heapq.heappop(heap)
        if best is not None and c > best:
            break
        if (a, b, w) in cost:
            continue
        cost[a, b, w] = c
        if a == a0 and b == b0:
            best = c
            found.add(w)
            continue
        t, form = words[w]
        out.setdefault(a, []).append((b, w, c))
        into.setdefault(b, []).append((a, w, c))
        for y, v, d in out.get(b, ()):
            if y != a:
                k = (t, words[v][0])
                r = table.get(k)
                if r is None:
                    asked = asked or k in hidden
                else:
                    asked = asked or k in hidden
                    n = word_of[r, words[v][1]]
                    if (a, y, n) not in cost:
                        heapq.heappush(heap, (c + d, a, y, n))
        for x, v, d in into.get(a, ()):
            if x != b:
                k = (words[v][0], t)
                r = table.get(k)
                asked = asked or k in hidden
                if r is not None:
                    n = word_of[r, form]
                    if (x, b, n) not in cost:
                        heapq.heappush(heap, (c + d, x, b, n))
    return (next(iter(found)) if len(found) == 1 else None), cost, asked


def solve(T, edges, q, table):
    return close(T, edges, q, table)[0]


def used(T, cost, answer, q, table):
    """The rule keys on all cheapest proofs of the answer, and the links they end in."""
    keys, links, seen, stack = set(), set(), set(), [(*q, answer)]
    after = {}
    for (a, b, w), c in cost.items():
        after.setdefault(a, []).append((b, w, c))
    while stack:
        n = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        a, b, w = n
        c = cost[n]
        if c == 1:
            links.add(n)
            continue
        for m, v, d in after[a]:
            if d < c and m != b:
                for y, u, e in after.get(m, ()):
                    if y == b and d + e == c:
                        k = (T.words[v][0], T.words[u][0])
                        r = table.get(k)
                        if r is not None and T.word_of[r, T.words[u][1]] == w:
                            keys.add(k)
                            stack += [(a, m, v), (m, b, u)]
    return keys, links


def forecast(T, edges, q, W):
    """One definite term or None per complete world, and the places of the pair on its cheapest proofs."""
    hidden = T.hidden
    ans, _, asked = close(T, edges, q, T.partial, hidden)
    if not asked:
        return [ans] * len(W), [[] for _ in W]
    terms, traces = [], []
    for w in W:
        t = T.table(dict(enumerate(w)))
        ans, cost, _ = close(T, edges, q, t)
        terms.append(ans)
        traces.append([] if ans is None else sorted({hidden[k] for k in used(T, cost, ans, q, t)[0] if k in hidden}))
    return terms, traces


# Read links ------------------------------------------------------------------------
def by_scores(T, row):
    """Readout A from the stored scores: per ordered pair the best word above zero."""
    s, out = row["scores"], []
    for a, b in product(range(len(s)), repeat=2):
        if a != b and max(s[a][b]) > 0:
            out.append((a, b, T.order[s[a][b].index(max(s[a][b]))]))
    return out


def by_claims(row):
    """Readout S from the stored claims [anchor, slot, a, b, word, score, ties]: the best claim above zero per ordered pair."""
    best = {}
    for _, _, a, b, w, x, _ in row["claims"]:
        if a != b and x > best.get((a, b), (0.0,))[0]:
            best[a, b] = (x, w)
    return sorted((a, b, w) for (a, b), (_, w) in best.items())


def anchor(edges, evidence):
    """Per anchor and evidence slot only the links with the highest score."""
    top = {}
    for e in evidence:
        k = (e["anchor"], e["slot"])
        top[k] = max(top.get(k, float("-inf")), e["score"])
    return sorted(tuple(x) for x, e in zip(edges, evidence) if e["score"] == top[e["anchor"], e["slot"]])


def mirrored(T, edges, forms):
    """The links whose declared inverse is read too."""
    g = set(map(tuple, edges))
    return sorted((i, j, w) for i, j, w in g if T.words[w][1] == forms[j] and (j, i, T.word_of[T.inverse[T.words[w][0]], forms[i]]) in g)


# Gate and choices ------------------------------------------------------------------
class World:
    """The nine complete worlds of an episode as bit masks."""

    def __init__(self, worlds):
        self.W = [tuple(w) for w in worlds]
        self.n, self.k, self.all = len(self.W), len(self.W[0]), (1 << len(self.W)) - 1
        self.near = [[sum(1 << h for h, v in enumerate(self.W) if v[j] != w[j] and all(x == y for i, (x, y) in enumerate(zip(v, w)) if i != j)) for j in range(self.k)] for w in self.W]
        self.value = [{} for _ in range(self.k)]
        for i, w in enumerate(self.W):
            for j, v in enumerate(w):
                self.value[j][v] = self.value[j].get(v, 0) | 1 << i

    def vote(self, terms, traces, t):
        """(worlds that admit the reply t, per place the worlds in which it is a vote for that place)."""
        if t is None:
            return self.all, [0] * self.k
        fit = sum(1 << i for i, x in enumerate(terms) if x in (None, t))
        other = sum(1 << i for i, x in enumerate(terms) if x not in (None, t))
        return fit, [sum(1 << i for i, x in enumerate(terms) if x == t and j in traces[i] and self.near[i][j] & other) for j in range(self.k)]

    def fixed(self, alive):
        """{place: value} that all surviving worlds share."""
        return {j: v for j in range(self.k) for v, m in self.value[j].items() if alive and not alive & ~m}

    def gate(self, votes):
        """votes: [(family, vote)]. (rules with two families, families per fixed place, surviving worlds)."""
        alive = self.all
        for _, (fit, _) in votes:
            alive &= fit
        if not votes:
            return {}, {}, alive
        fix = self.fixed(alive)
        who = {j: sorted(f for f, (fit, p) in votes if p[j] and not alive & ~p[j]) for j in fix}
        return {j: v for j, v in fix.items() if len(who[j]) > 1}, who, alive

    def bits(self, m):
        return [i for i in range(self.n) if m >> i & 1]


def split(terms):
    n = Counter(t for t in terms if t is not None)
    s = sum(n.values())
    return sum(x * (s - x) for x in n.values())


class Desk:
    """Forecasts of the stories of one episode with cached votes. P: {uid: (family, terms, traces)}."""

    def __init__(self, worlds, P):
        self.w, self.P, self.kept = World(worlds), P, {}

    def vote(self, u, t):
        if (u, t) not in self.kept:
            self.kept[u, t] = self.P[u][0], self.w.vote(self.P[u][1], self.P[u][2], t)
        return self.kept[u, t]

    def gate(self, asked):
        return self.w.gate([self.vote(u, t) for u, t in asked if t is not None])

    def value(self, a, b):
        """Expected number of values that two questions pass through the gate, every world with equal weight."""
        n = sum(c * len(self.gate([(a, x), (b, y)])[0]) for (x, y), c in Counter(zip(self.P[a][1], self.P[b][1])).items() if x is not None and y is not None)
        return Fraction(n, self.w.n)

    def choose(self, first, second, salt):
        """All five registered choices from one matrix. Returns ({arm: (a, b, value)}, matrix)."""
        tie = lambda u: (sha256((salt + "|" + u).encode()).digest(), u)
        M = {(a, b): self.value(a, b) for a in first for b in second}
        mate = {a: min(second, key=lambda b: (-M[a, b], tie(b))) for a in first}
        s = {a: split(self.P[a][1]) for a in first}
        able = [a for a in first if s[a] > 0] or first
        pick = dict(first=first[0], informative=able[0], hash_eligible=min(able, key=tie), split=min(first, key=lambda a: (-s[a], tie(a))), pair=min(first, key=lambda a: (-M[a, mate[a]], -s[a], tie(a))))
        return {k: (a, mate[a], M[a, mate[a]]) for k, a in pick.items()}, M

    def second(self, a, t, others, salt):
        """The second question after the first reply t: most expected values among the surviving worlds."""
        alive = self.gate([(a, t)])[2]
        out = []
        for u in others:
            n = sum(len(self.gate([(a, t), (u, self.P[u][1][i])])[0]) for i in self.w.bits(alive) if self.P[u][1][i] is not None)
            if n:
                out.append((-Fraction(n, bin(alive).count("1")), sha256((salt + "|" + u).encode()).hexdigest(), u))
        return min(out)[2] if out else None

    def trace_rank(self, prior, t, menu, salt="brain-014-v1"):
        """The 01.4 second question: expected new values, weighted by how many other stories also show the place."""
        alive, before = self.gate([(prior, t)])[2], {}
        if not alive or not menu:
            return None
        idx = self.w.bits(alive)
        shows = {u: {j for j in range(self.w.k) if any(j in self.P[u][2][i] and self.P[u][1][i] is not None for i in idx)} for u in menu}
        trace, cut = {}, {}
        for u in menu:
            c = Counter(self.P[u][1][i] for i in idx)
            c.pop(None, None)
            trace[u] = sum((Fraction(n, len(idx)) * (1 + Fraction(sum(j in shows[v] for v in menu if v != u), max(1, len(menu) - 1))) for y, n in c.items() for j in self.gate([(prior, t), (u, y)])[0]), Fraction(0))
            s = sum(c.values())
            cut[u] = sum(n * (s - n) for n in c.values())
        score = trace if any(trace.values()) else cut
        best = min(menu, key=lambda u: (-score[u], sha256((salt + "|" + u).encode()).hexdigest(), u))
        return best if score[best] > 0 else None

    def own_choice(self, order):
        """The first story whose own forecast depends on the hidden rules, then the ranked second."""
        prior, menu = order[0], sorted(order[1::2])
        u = next((u for u in order if len({x for x in self.P[u][1] if x is not None}) > 1), None)
        if u is not None and u != prior:
            menu = sorted(({*menu, prior} if u in menu else {*menu}) - {u})
            prior = u
        return dict(first=prior, second={t: self.trace_rank(prior, t, menu) for t in sorted({x for x in self.P[prior][1] if x is not None})}, otherwise=None)


def key(rules):
    return ",".join(f"{j}={v}" for j, v in sorted((int(j), v) for j, v in rules.items()))


def unkey(k):
    return {int(p.split("=")[0]): p.split("=")[1] for p in k.split(",") if p}


def digest(x):
    return sha256(json.dumps(x, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# Checks of a lesson (Brain 01.10) ------------------------------------------------------
B16 = lambda u: sha256(("B016-v1|" + u).encode()).digest()


class Lesson:
    """A learned lesson, its lawful checks and what every policy serves after the replies."""

    def __init__(self, desk, rules, receipts):
        self.d, self.w, self.rules, self.receipts = desk, desk.w, {int(j): v for j, v in rules.items()}, [tuple(r) for r in receipts]
        m = self.w.all
        for j, v in self.rules.items():
            m &= self.w.value[j].get(v, 0)
        self.same, self.spent = m, {desk.P[u][0] for u, _ in self.receipts}

    def lawful(self, bank, spent):
        """{uid: (expected term, worlds that it separates, per slot the separated worlds that differ in that slot alone)}"""
        out, inside = {}, self.w.bits(self.same)
        for u in bank:
            root, y, _ = self.d.P[u]
            e = {y[i] for i in inside}
            if root in spent or len(e) != 1 or None in e:
                continue
            t = next(iter(e))
            sep = sum(1 << h for h, z in enumerate(y) if z not in (t, None))
            if sep:
                out[u] = t, sep, {j: sep & _any(self.w.near[i][j] for i in inside) for j in self.rules}
        return out

    def first(self, bank, spent):
        L = self.lawful(bank, spent)
        return min(L, key=lambda u: (-sum(bool(m) for m in L[u][2].values()), -bin(L[u][1]).count("1"), B16(u), u)) if L else None

    def pair(self, bank, spent):
        L, best = self.lawful(bank, spent), None
        for a, b in combinations(sorted(L), 2):
            if self.d.P[a][0] == self.d.P[b][0]:
                continue
            show = [bin(L[a][2][j] | L[b][2][j]).count("1") for j in self.rules]
            earn = sum(c * len(set(self.d.gate([(a, x), (b, y)])[0]) & set(self.rules)) for (x, y), c in Counter(zip(self.d.P[a][1], self.d.P[b][1])).items() if x is not None and y is not None)
            r = (-sum(x > 0 for x in show), -min(show), -earn, -bin(L[a][1] | L[b][1]).count("1"), sha256(("P19|" + a + "|" + b).encode()).digest(), a, b)
            best = r if best is None or r < best else best
        if best:
            return list(best[-2:])
        u = self.first(bank, spent)
        return [u] if u else []

    def serve(self, asked):
        """({policy: rules}, status) after agreed replies [(uid, term or None)]."""
        d, w, les = self.d, self.w, self.rules
        rec, new = self.receipts, [(u, t) for u, t in asked if t is not None]
        A, (cand, _, _) = d.gate(new)[2], d.gate(new)
        fit = lambda obs: _all((d.vote(u, t)[1][0] for u, t in obs), w.all)
        inside = bool(A & self.same)
        status = "CONFLICT" if not A else "UNCHECKED" if A == w.all else "COMPATIBLE" if fit(rec) & A else "DISPUTED"
        if status in ("UNCHECKED", "COMPATIBLE"):
            relearn = dict(les)
        elif status == "CONFLICT":
            relearn = {}
        else:
            top = []
            for n in range(len(rec), -1, -1):
                for c in combinations(rec, n):
                    if fit(c) & A and not any(set(c) <= set(x) for x in top):
                        top.append(c)
            sets = [d.gate(list(c))[0] for c in top]
            relearn = {j: v for j, v in sets[0].items() if all(s.get(j) == v for s in sets)}
            for j, v in cand.items():
                if relearn.setdefault(j, v) != v:
                    del relearn[j]
        out = dict(U=dict(les), R=relearn, D={} if status in ("DISPUTED", "CONFLICT") else dict(les))
        gone = {j for j, v in les.items() if not A & w.value[j].get(v, 0)}
        out["E+"] = {**{j: v for j, v in les.items() if j not in gone}, **cand} if status == "DISPUTED" and gone else relearn
        two, fixed = {j: v for j, v in cand.items() if j in les}, w.fixed(A) if new else {}
        out["W"] = {} if not A else dict(les) if inside else {**{j: v for j, v in les.items() if fixed.get(j) == v}, **two}
        out["W2"] = {} if not A else dict(les) if inside else two
        return out, status


def _any(ms):
    r = 0
    for m in ms:
        r |= m
    return r


def _all(ms, r):
    for m in ms:
        r &= m
    return r


def lessons(desk, world, ids, episode, salt, most=6, tries=4000):
    """Receipt sets of one world: all of the smallest size whose forecasts of that world pass the gate for every place, in hash order; and how many were looked at."""
    w, P = desk.w, desk.P
    able = [u for u in ids if P[u][1][world] is not None and P[u][2][world] and any(t not in (None, P[u][1][world]) for t in P[u][1])]
    able.sort(key=lambda u: digest([salt, "receipt", episode, world, u]))
    want, out, looked = dict(enumerate(w.W[world])), [], 0
    for n in range(2, 2 * w.k + 1):
        tried = 0
        for c in combinations(able, n):
            if any(sum(j in P[u][2][world] for u in c) < 2 for j in range(w.k)):
                continue
            tried += 1
            if desk.gate([(u, P[u][1][world]) for u in c])[0] == want:
                out.append(list(c))
            if len(out) == most or tried == tries:
                break
        looked += tried
        if out:
            break
    return out, looked
