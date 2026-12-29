"""Readout arms of Brain 01.8. Standard library only. No label, no file, no reader. Runs unchanged in the private run and in the replay.
A story is (edges, evidence, question, sexes by position) and three optional graphs made from the reader's own stored scores: joint, loose, sharp."""
from readout_tools import anchor_top, views
from collections import namedtuple

Story = namedtuple("Story", "edges evidence query sexes joint loose sharp")
ARMS = ("A", "B", "C", "D", "J", "J0", "Q", "F", "X", "S")


def joint(scores, order, words, inverse, sexes, typed=True):
    """Ours. The best typed pair for two people together: a word one way and its declared inverse the other way, against no link (score zero both ways).
    scores[a][b][k] is the reader's stored score of word order[k]. No threshold, no parameter. A tie gives no link.
    typed=False is the control: the inverse is still required, the two forms are not compared with the given forms of the people."""
    out, n = [], len(sexes)
    back = {}
    for k, w in enumerate(order):
        back.setdefault(words[w][0], []).append((k, w, words[w][1]))
    for a in range(n):
        for b in range(a + 1, n):
            rows = [(0.0, "", "")]
            for k, w in enumerate(order):
                t, s = words[w]
                if s == sexes[b] or not typed:
                    rows += [(scores[a][b][k] + scores[b][a][m], w, r) for m, r, form in back.get(inverse[t], ()) if form == sexes[a] or not typed]
            rows.sort(reverse=True)
            if rows[0][1] and rows[0][0] > rows[1][0]:
                out += [(a, b, rows[0][1]), (b, a, rows[0][2])]
    return sorted(out)


class Reader:
    """All readout arms of one story under one rule table. solve(graph) -> dict(answer, status, cost), kept per graph."""

    def __init__(self, story, words, inverse):
        self.s, V = story, dict(words=words, inverse=inverse)
        form = dict(enumerate(story.sexes))
        A = frozenset(map(tuple, story.edges))
        B = anchor_top([tuple(e) for e in story.edges], story.evidence)
        self.g = dict(A=A, B=B)
        self.derived = {}
        for k in "AB":
            _, pairs, full, extra = views(self.g[k], form, V)
            self.g[k + "2"], self.g[k + "+"], self.derived[k] = pairs, frozenset(full), extra
        for k, e in (("J", story.joint), ("J0", story.loose), ("S", story.sharp)):
            if e is not None:
                self.g[k] = frozenset(map(tuple, e))

    def answers(self, solve, arms=ARMS):
        """{arm: answer}, plus {'A': trigger on A, 'B': trigger on B}. Graphs that are equal are solved once."""
        kept = {}
        def at(k):
            g = self.g[k]
            if g not in kept:
                kept[g] = solve(g)["answer"]
            return kept[g]
        hit = {k: at(k) != at(k + "2") for k in "AB"}
        out = dict(A=at("A"), B=at("B"), C=at("A+") if hit["A"] else at("A"), D=at("B+") if hit["B"] else at("B"), F=at("A+"), X=None if hit["A"] else at("A"))
        if "J" in self.g:
            out["J"], out["Q"] = at("J"), at("J") if hit["A"] else at("A")
        for k in ("J0", "S"):
            if k in self.g:
                out[k] = at(k)
        return {k: v for k, v in out.items() if k in arms}, hit


class Watch(dict):
    """A rule table that notes whether a key of the lesson's slots was ever asked for. If not, no lesson can change the decision."""

    def __init__(self, table, keys):
        super().__init__(table)
        self.keys_, self.hit = keys, False

    def get(self, k, default=None):
        self.hit |= k in self.keys_
        return dict.get(self, k, default)


class Solver:
    """One rule table per call, graphs that never touch the lesson's slots are solved once."""

    def __init__(self, L, story, pair, rest):
        self.L, self.q, self.pair, self.rest, self.free, self.seen = L, story.query, pair, rest, {}, {}
        self.keys = {k for s in pair for k in self.L.slots[s]}
        self.solved = 0

    def __call__(self, graph, rules):
        if graph not in self.free:
            w = Watch(self.rest, self.keys)
            z = self.L.solve(graph, self.q, w)
            self.free[graph], self.solved = (z, w.hit), self.solved + 1
        z, hit = self.free[graph]
        if not hit or not rules:
            return z
        k = graph, tuple(sorted(rules.items()))
        if k not in self.seen:
            self.seen[k], self.solved = self.L.solve(graph, self.q, self.L.table(self.pair, rules, self.rest)), self.solved + 1
        return self.seen[k]
