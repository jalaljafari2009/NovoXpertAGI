"""Pure logic of Brain 01.7. Standard library only. No labels, no files, no reader.
Works on any vocabulary: `Lang` carries the words, the types, the rule table and the solver. The private run injects the native ERGT solver,
the replay in the return injects the small solver of mini_kin.py, KINTYPE both run this same file."""
from collections import namedtuple
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product
import json

from bridge import Bridge, Donor as BDonor, Forecast, from_trace
from diagnosis import Donor, positive_gate, second, surviving, review, Challenge
from routing import rule_probes
from trace_nt3 import trace

SALT = "brain-017"


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def tie(*x):
    return digest([SALT, *x])


class Lang:
    """words: {word: (type, sex)}, inverse: {type: type}, word_of: {(type, sex): word}, rules: {(type, type): type}, slots: tuple of key tuples."""

    def __init__(self, words, inverse, word_of, rules, slots, solver):
        self.words, self.inverse, self.word_of, self.rules, self.slots, self.solver = dict(words), dict(inverse), dict(word_of), dict(rules), tuple(map(tuple, slots)), solver
        self.order = sorted(self.words)

    def compose(self, a, b, table):
        t = table.get((self.words[a][0], self.words[b][0]))
        return None if t is None else self.word_of[t, self.words[b][1]]

    def solve(self, edges, query, table):
        return self.solver(sorted(edges), query[0], query[1], table)

    def fill(self, slot, value):
        keys = self.slots[slot]
        return {keys[0]: value, **({keys[1]: self.inverse[value]} if len(keys) == 2 else {})}

    def partial(self, pair):
        gone = {k for s in pair for k in self.slots[s]}
        return {k: v for k, v in self.rules.items() if k not in gone}

    def table(self, pair, values, base=None):
        out = dict(self.partial(pair) if base is None else base)
        for j, v in values.items():
            out.update(self.fill(pair[int(j)], v))
        return out

    def look(self, edges, query, table):
        return trace(edges, tuple(query), lambda a, b: self.compose(a, b, table), lambda es: self.solve(es, query, table))

    def forecast(self, uid, root, edges, query, pair, W):
        """One definite term or None per complete world, with the slots on its cheapest proofs. From the read links only."""
        where = {k: j for j, s in enumerate(pair) for k in self.slots[s]}
        slot = lambda a, b: where.get((self.words[a][0], self.words[b][0]))
        base, out = self.partial(pair), []
        for w in W:
            out.append(from_trace(self.look(edges, query, self.table(pair, dict(enumerate(w)), base)), slot))
        return Donor(uid, root, tuple(f.answer for f in out), tuple(f.slots for f in out))


# Gate, evidence views ----------------------------------------------------------
def gate(W, records):
    """The two-source gate on ordinary terms: rules, supporting roots per forced slot, compatible worlds."""
    return positive_gate(W, records) if records else ({}, {}, frozenset(range(len(W))))


def bridge(domains, donors):
    return Bridge(domains, [BDonor(d.uid, d.root, tuple(Forecast(a, s) for a, s in zip(d.ans, d.slots))) for d in donors])


Obs = namedtuple("Obs", "donor mode value role")          # mode: TERM, YES, NO, UNKNOWN; role: receipt or challenge


def allowed(W, obs):
    out = frozenset(range(len(W)))
    for o in obs:
        out &= surviving(W, o.donor, o.mode, o.value)
    return out


def maximal(items, fits):
    """All maximal subsets of a few observations for which fits() holds."""
    out = []
    for n in range(len(items), -1, -1):
        for c in combinations(items, n):
            if not any(set(c) <= set(x) for x in out) and fits(c):
                out.append(c)
    return out


def view(W, obs, replace=True):
    """Everything that follows from the live observations. Order of arrival never enters: observations are sorted by canonical root first.
    served:    rules of the isolated experimental view.   branches: rules under every maximal consistent set of observations (conservative view)."""
    obs = sorted(obs, key=lambda o: (o.role, o.donor.root, o.donor.uid))
    if len({o.donor.root for o in obs}) != len(obs):
        raise ValueError("one origin gives one observation")
    terms = lambda s: [(o.donor, o.value) for o in s if o.mode in ("TERM", "YES")]
    receipts, against = [o for o in obs if o.role == "receipt"], [o for o in obs if o.role == "challenge"]
    lesson, support, own = gate(W, terms(receipts))
    A = allowed(W, against)
    kept, candidate, flags = {}, {}, {}
    if receipts and not own:
        status = "RECEIPTS_CONFLICT"
    elif not A:
        status = "CONFLICT"
    elif not lesson:
        status = "NO_LESSON"
        candidate = gate(W, terms(against))[0]
    elif len(A) == len(W):
        status = "UNCHECKED"
    elif own & A:
        status = "COMPATIBLE"
    else:
        status = "DISPUTED"
        sets = [gate(W, terms(s))[0] for s in maximal(receipts, lambda s: allowed(W, s) & A)]      # originals that a live challenge leaves standing
        kept = {j: v for j, v in sets[0].items() if all(x.get(j) == v for x in sets)}
        candidate = gate(W, terms(against))[0]                                                     # fresh sources only, never a disputed receipt
    if lesson and status in ("UNCHECKED", "COMPATIBLE"):
        served = lesson
    else:
        served = dict(kept)
        if replace:
            for j, v in candidate.items():
                if served.setdefault(j, v) != v:
                    del served[j]
    if lesson and A:
        flags = review(W, lesson, "s", [Challenge("s", o.donor.uid, o.donor.root, surviving(W, o.donor, o.mode, o.value)) for o in against], set())[1]
    branches = [gate(W, terms(s))[0] for s in maximal(obs, lambda s: allowed(W, s))]
    preview = {}
    if status in ("DISPUTED", "NO_LESSON") and A:                                                  # hypothesis only, never served
        preview = {j: next(iter({W[i][j] for i in A})) for j in range(len(W[0])) if len({W[i][j] for i in A}) == 1}
    return dict(status=status, lesson=lesson, support={j: sorted(s) for j, s in support.items()}, kept=kept, candidate=candidate, served=served, flags=flags,
                alive=sorted(A), branches=[dict(t) for t in sorted({tuple(sorted(b.items())) for b in branches})], preview=preview)


# Questions ---------------------------------------------------------------------
def signatures(edges, sexes, query):
    """A name for every person that does not depend on numbering: sex, place in the public question, and the labelled links around, five rounds."""
    c = {p: digest([sexes[p], p == query[0], p == query[1]]) for p in range(len(sexes))}
    for _ in range(5):
        c = {p: digest([c[p], sorted([w, c[b]] for a, b, w in edges if a == p), sorted([w, c[a]] for a, b, w in edges if b == p)]) for p in c}
    return c


def endpoints(uid, edges, sexes, query, most=24):
    """Other ordered questions of one donor graph: connected in the read links, no direct link, not the standard question or its mirror. Fixed hash order."""
    c, near = signatures(edges, sexes, query), {}
    for a, b, _ in edges:
        near.setdefault(a, set()).add(b)
        near.setdefault(b, set()).add(a)
    part = {}
    for p in near:
        if p not in part:
            stack = [p]
            while stack:
                x = stack.pop()
                if x not in part:
                    part[x] = p
                    stack.extend(near[x])
    single = [p for p in part if sum(c[q] == c[p] for q in c) == 1]                # two people the graph cannot tell apart are no lawful question
    rows = [(tie("endpoint", uid, c[a], c[b]), a, b) for a in single for b in single if a != b and part[a] == part[b] and b not in near[a] and {a, b} != set(query)]
    rows.sort()
    return [(uid + "." + h[:10], (a, b)) for h, a, b in rows[:most]], len(rows), len(part) - len(single)


class Desk:
    """The question desk of one episode. standard: {uid: Donor}; extend(uid) gives the other endpoints of that donor, computed when first needed."""

    def __init__(self, W, standard, extend):
        self.W, self.standard, self._extend, self.more, self._second = W, standard, extend, {}, {}

    def extra(self, uid):
        if uid not in self.more:
            self.more[uid] = {d.uid: d for d in self._extend(uid)}
        return self.more[uid]

    def find(self, uid):
        return self.standard[uid] if uid in self.standard else self.more[uid.split(".")[0]][uid]

    def first(self, lesson, bank, spent=frozenset(), needs=None):
        """Questions that every world with the lesson answers alike and some other world differently, best first. Extension only when the standard bank has none.
        needs: a lesson slot that the question must expose (arm C)."""
        def ranked(qs):
            rows = rule_probes(self.W, lesson, {q.uid: q.ans for q in qs}, {q.uid: q.root for q in qs}, spent)
            by = {q.uid: q for q in qs}
            return [dict(uid=p.uid, expected=p.expected, separates=p.separates, rivals=p.alternatives, exposes=self.exposes(by[p.uid], lesson)) for p in rows if needs is None or needs in self.exposes(by[p.uid], lesson)]
        rows, extended = ranked([self.standard[u] for u in bank]), False
        if not rows:
            rows, extended = ranked([q for u in bank for q in self.extra(u).values()]), True
        return rows, extended

    def exposes(self, q, lesson):
        """Lesson slots whose change alone gives another definite answer in some world that keeps the rest of the lesson."""
        out = set()
        for i, w in enumerate(self.W):
            if all(w[j] == v for j, v in lesson.items()) and q.ans[i] is not None:
                for h, x in enumerate(self.W):
                    d = [j for j in range(len(w)) if w[j] != x[j]]
                    if len(d) == 1 and d[0] in lesson and q.ans[h] not in (None, q.ans[i]):
                        out.add(d[0])
        return sorted(out)

    def again(self, first, term, bank, focus, spent):
        """Second question by the kit's rule: expected number of lesson slots that earn two fresh sources. The whole positive pool is returned, best first."""
        k = first.uid, term, tuple(sorted(bank)), tuple(sorted(focus)), tuple(sorted(spent))
        if term not in first.ans:                                                          # the first reply supports nothing, KINTYPE no two sources can be earned
            return [], False
        if k not in self._second:
            def ranked(qs):
                qs, A, rows = [q for q in qs if q.root not in spent and q.root != first.root], surviving(self.W, first, "TERM", term), []
                for q in qs if A else ():
                    n = sum(len(set(self.earns(first, term, q, q.ans[i])) & set(focus)) for i in A if q.ans[i] is not None)
                    if n:
                        rows.append((-Fraction(n, len(A)), sha256(("NX017-v1|" + q.uid).encode()).hexdigest(), q.uid))
                return [dict(uid=u, score=[-s.numerator, s.denominator]) for s, _, u in sorted(rows)]
            rows, extended = ranked([self.standard[u] for u in bank]), False
            if not rows:
                rows, extended = ranked([q for u in bank for q in self.extra(u).values()]), True
            self._second[k] = rows, extended
        return self._second[k]

    def earns(self, first, term, q, reply, _kept={}):
        k = self.W, first.ans, first.slots, term, q.ans, q.slots, reply
        if k not in _kept:
            _kept[k] = tuple(sorted(gate(self.W, [(first, term), (Donor("other", "other-root", q.ans, q.slots), reply)])[0]))
        return _kept[k]


# Policies ----------------------------------------------------------------------
def receipts_of(desk, snap):
    return [Obs(desk.standard[u], "TERM", a, "receipt") for u, a in snap["receipts"]]


def play(desk, snap, bank, plan, reply, first_by=None, second_uid=None):
    """All arms of one lesson for one checker. plan: the locked first question. reply(question uid, stage) -> term or None.
    Gives {arm: dict(obs, asked, view, ...)}; the arms share the first question and its reply."""
    W, lesson = desk.W, {int(j): v for j, v in snap["rules"].items()}
    spent = {desk.standard[u].root for u, _ in snap["receipts"]}
    base, out = receipts_of(desk, snap), {}
    unchecked = view(W, base)
    arm = lambda obs, asked, replace=True, **more: dict(view=view(W, base + obs, replace), asked=asked, challenges=[[o.donor.uid, o.mode, o.value] for o in obs], **more)
    out["U"] = dict(view=unchecked, asked=[], challenges=[])
    pick = first_by or plan
    if pick is None:
        for a in "BDTRHVC":
            out[a] = dict(out["U"], stop="no first question")
        out["Cv"] = out["C"]
        return out
    q, y = desk.find(pick["uid"]), pick["expected"]
    z = reply(q.uid, 1)
    ask1 = [q.uid, y, z]
    one = [Obs(q, "TERM" if z else "UNKNOWN", z, "challenge")]
    against = z is not None and z != y
    bit = [Obs(q, "UNKNOWN" if z is None else "NO" if against else "YES", y if z else None, "challenge")]
    out["B"] = dict(view=unchecked, asked=[ask1], challenges=[], removed=against)              # the bundle is taken away, nothing is stored
    out["D"], out["T"] = arm(bit, [ask1]), arm(one, [ask1])
    if against:
        rows, extended = desk.again(q, z, bank, lesson, spent)
        for a, two in (("R", dict(uid=second_uid) if second_uid else rows[0] if rows else None), ("H", min(rows, key=lambda r: tie("second by hash", snap["id"], r["uid"])) if rows else None)):
            if two is None:
                out[a] = arm(one, [ask1], stop="no second question")
            else:
                p = desk.find(two["uid"])
                x = reply(p.uid, 2)
                out[a] = arm(one + [Obs(p, "TERM" if x else "UNKNOWN", x, "challenge")], [ask1, [p.uid, None, x]], extended=extended)
        r = out["R"]
        out["V"] = arm([Obs(desk.find(u), m, v, "challenge") for u, m, v in r["challenges"]], r["asked"], False)
        out["C"], out["Cv"] = out["R"], out["V"]
        return out
    for a in "RHV":
        out[a] = out["T"]
    # Arm C, ours: the first question did not contradict; the spare question goes to a lesson slot that it could not expose.
    left = [j for j in lesson if z is None or j not in desk.exposes(q, lesson)]
    out["C"] = dict(out["T"], stop="nothing left to expose")
    for j in left:
        rows, extended = desk.first(lesson, [u for u in bank if desk.standard[u].root != q.root], spent, needs=j)
        if rows:
            p = desk.find(rows[0]["uid"])
            x = reply(p.uid, 2)
            two = one + [Obs(p, "TERM" if x else "UNKNOWN", x, "challenge")]
            asks = [ask1, [p.uid, rows[0]["expected"], x]]
            out["C"], out["Cv"] = arm(two, asks, extended=extended, slot=j), arm(two, asks, False, extended=extended, slot=j)
            return out
        out["C"] = dict(out["T"], stop="no question exposes the other slot")
    out["Cv"] = out["C"]
    return out


def settle(answers):
    """One definite answer shared by every branch, else abstain."""
    s = set(answers)
    return next(iter(s)) if len(s) == 1 else None


def key(rules):
    return ",".join(f"{j}={v}" for j, v in sorted((int(j), v) for j, v in rules.items()))
