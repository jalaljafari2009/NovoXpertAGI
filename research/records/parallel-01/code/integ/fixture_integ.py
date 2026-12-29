"""Hand-built stories for the mechanics of every step. SYNTHETIC MECHANICS FIXTURE: invented typed links, no text, no reader, no panel. Its counts are never a result and never pooled.
A story is a chain of type pairs; the words follow from the vocabulary, KINTYPE nothing is copied from a study panel. Both hidden slots get their true value and the first two other values as the menu."""
from hashlib import sha256
from common_integ import *

PAIR = tuple(load(LIB / "ALLOCATION.json")["integ"])                       # the slot pair of the real integration block
name = lambda *x: sha256(("fixture|" + "|".join(map(str, x))).encode()).hexdigest()[:12]


def chain(types, sexes, misread=None):
    """Links in both directions along a chain of types. misread: (position, type) changes the read link there, not the true one."""
    def links(ts):
        out = []
        for i, t in enumerate(ts):
            out += [(i, i + 1, L.word_of[t, sexes[i + 1]]), (i + 1, i, L.word_of[L.inverse[t], sexes[i]])]
        return sorted(out)
    read = list(types)
    if misread:
        read[misread[0]] = misread[1]
    return links(read), links(types), (0, len(types)), list(sexes)


def longer(slot, sexes, extra):
    """A chain that needs the hidden slot first and then a known rule on its true value, if the table has one."""
    v = RULES[L.slots[slot][0]]
    nxt = sorted(b for a, b in L.partial(PAIR) if a == v)
    return chain([*L.slots[slot][0], nxt[extra % len(nxt)]], sexes) if nxt else None


class Fixture:
    kind = "synthetic mechanics fixture"

    def __init__(self):
        g, (p, q) = ("male", "female"), PAIR
        sx = lambda n, k: [g[(n >> i) & 1] for i in range(k)]
        one = lambda s, n: chain(L.slots[s][0], sx(n, 3))
        known = sorted(L.partial(PAIR))
        dom = lambda s: [RULES[L.slots[s][0]], *sorted(v for v in set(RULES.values()) if v != RULES[L.slots[s][0]])[:2]]
        self.data, self.reg, self.siblings, self.ep = {}, {}, {}, []
        def put(e, role, i, x):
            u = name(e, role, i)
            self.data[u], self.reg[u] = x, "fam-ix-" + name("family", e, role, i)
            return u
        # positions 0, 2, 4 are pool 1 (site A), 1, 3, 5 pool 2 (site B): slot one has four stories, slot two one, one story touches neither
        first = [one(p, 0), one(p, 1), one(q, 0), one(p, 2), one(p, 3), chain(known[0], sx(1, 3))]
        second = [chain(known[0], sx(2, 3)), one(p, 4), one(q, 1), one(p, 5), one(q, 2), one(q, 3)]
        # the true links of the misread target end elsewhere, KINTYPE the admitted rule produces a wrong answer there
        other = next(t for t in sorted({t for t, _ in L.words.values()}) if t != L.slots[p][0][0] and L.solve(chain([t, L.slots[p][0][1]], sx(1, 3))[0], (0, 2), L.partial(PAIR))["answer"] not in (None, L.word_of[RULES[L.slots[p][0]], sx(1, 3)[2]]))
        bad = chain([other, L.slots[p][0][1]], sx(1, 3), (0, L.slots[p][0][0]))
        silent = next(chain([a, b], sx(5, 3)) for a in sorted(L.inverse) for b in sorted(L.inverse) if (a, b) not in RULES and L.solve(chain([a, b], sx(5, 3))[0], (0, 2), RULES)["answer"] is None)
        targets = [[silent, one(p, 6), chain(known[0], sx(0, 3)), one(q, 4), longer(p, sx(5, 4), 0)], [one(p, 7), longer(p, sx(6, 4), 1), bad, chain(known[1], sx(3, 3)), one(q, 5)]]
        for n, (ds, ts) in enumerate(zip((first, second), targets)):
            e = f"x{n:02d}"
            self.ep.append(dict(panel="fixture", episode=e, twin="X00", pair=list(PAIR), domains=[dom(p), dom(q)], order=[put(e, "donor", i, x) for i, x in enumerate(ds)]))
            self.siblings[e] = sorted(put(e, "target", i, x) for i, x in enumerate(ts) if x)
        self.outside = [str(LIB / "ALLOCATION.json"), str(CODE / "fixture_integ.py")]

    def stories(self, u):
        read, _, q, sex = self.data[u]
        return read, q, sex

    def margin(self, u):
        return {tuple(e): round(1 + (int(name("margin", u, *e), 16) % 900) / 100, 2) for e in self.data[u][0]}

    def references(self):
        true = lambda u: L.solve(self.data[u][1], self.data[u][2], RULES)["answer"]
        return true, true
