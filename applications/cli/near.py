# SPDX-License-Identifier: MIT
"""Say which stored records one command is about, so that it need not read the whole journal.

Each function returns a ``fill`` for ``World.near``. It names the starting points only: a story,
a pair of relations, a person. Everything that decides about these records comes with them, see
core/orchestration/index.py. Nothing is decided here. A record too many costs time. A missing
one would change an answer, so ``test_world_index.py`` compares every command with and without.
"""
from __future__ import annotations

from adapters.readers.origins import reference_root, root_of
from core.orchestration.composition import MAX_HOPS, answer, longer_path, paths
from core.orchestration.index import TAUGHT, line_of
from core.orchestration.shape import fault


MAX_FAR = 5000             # So many relations are read to say whether a longer path exists.
MAX_STEPS = 100000


class _Rules(dict):
    """Every rule ever stored for a pair, live or not, loaded when ``answer`` looks for the pair."""

    def __init__(self, near):
        super().__init__()
        self._near = near

    def _load(self, pair):
        if not super().__contains__(pair):
            self[pair] = {
                p["result"] if "compose" in p else p["rule"][2]: key
                for key, p in self._near.records("pair", list(pair))
                if (isinstance(p.get("result"), str) if "compose" in p else p.get("schema") == TAUGHT and "rule" in p)}
        return self[pair]

    def __contains__(self, pair):
        return bool(self._load(pair))

    def get(self, pair, default=None):
        return self._load(pair) or default


class about_question:
    """The relations on every path between two people, whatever their state, and every pair they could need.

    More relations and rules only ever make ``answer`` look for more pairs. So the pairs found
    here include those that it looks for later, when it sees only what counts.

    Whether a path of more than MAX_HOPS links joins them too is looked up among all relations that
    are stored, at most MAX_FAR of them beyond the first MAX_HOPS links. If there is one, the
    slice holds one such path. ``every_path`` takes in all of them, for the case that it does not count.

    longer: is such a path stored? complete: was everything read that can be reached from the first person?
    """
    def __init__(self, start, goal, source=None, keys=(), every_path=False):
        self._start, self._goal, self._source, self._keys, self._every = start, goal, source, keys, every_path
        self.longer, self.complete = False, True

    def __call__(self, near):
        start, goal, edges, met, now, far = self._start, self._goal, {}, {self._start}, [self._start], 0
        self.complete, hops = True, 0
        while now and self.complete:
            found = []
            for person in now:
                for key, p in near.records("head", person):
                    if self._source in (None, p.get("source")):
                        edges.setdefault((p["head"], p["relation"], p["tail"]), []).append(key)
                        far += hops >= MAX_HOPS
                        if p["tail"] not in met:
                            met.add(p["tail"])
                            found.append(p["tail"])
                if far > MAX_FAR:
                    self.complete = False
                    break
            now, hops = found, hops + 1
        all_edges = [(*e, "") for e in sorted(edges)]
        path = {e[:3] for way in paths(all_edges, start, goal) for e in way}
        table = _Rules(near)
        answer([(*e, edges[e][0]) for e in sorted(path)], table, start, goal)
        self.longer = goal in met and longer_path(all_edges, start, goal)
        links = (_every_link if self._every else _one_longer_way)(all_edges, start, goal) if self.longer else set()
        near.reach([("line", line_of(key)) for e in path | {e for e in edges if (e[0], e[2]) in links} for key in edges[e]]
                   + [("line", line_of(key)) for key in self._keys] + [("pair", list(pair)) for pair in table])


def _every_link(edges, start, goal):
    return {(a, b) for a, _, b, _ in edges}


def _one_longer_way(edges, start, goal):
    """The links of one path of more than MAX_HOPS links. All links, if none is found within MAX_STEPS steps."""
    out, steps = {}, 0
    for a, _, b, _ in edges:
        out.setdefault(a, []).append(b)
    ways = [(start,)]
    while ways:
        way = ways.pop()
        if len(way) <= MAX_HOPS:
            steps += 1
            ways += [(*way, b) for b in dict.fromkeys(out.get(way[-1], ())) if b != goal and b not in way]
            continue
        before, todo = {way[-1]: None}, [way[-1]]
        for person in todo:
            for b in out.get(person, ()):
                steps += 1
                if b not in before and b not in way:
                    before[b] = person
                    todo.append(b)
            if goal in before:
                rest = [goal]
                while before[rest[-1]] is not None:
                    rest.append(before[rest[-1]])
                people = [*way, *rest[-2::-1]]
                return set(zip(people, people[1:]))
        if steps > MAX_STEPS:
            break
    return _every_link(edges, start, goal)


def about_command(world, op, request):
    """What ``confirm``, ``teach``, ``challenge``, ``withdraw``, ``release`` and ``share`` look at and may change."""
    def fill(near):
        def told(records):
            """Relations with their text, which may be known as an origin although nothing is bound to it yet."""
            for key, p in records:
                root = None if fault(p) else root_of(world, {"key": key, "payload": p})
                near.reach([("line", line_of(key))] + ([("root", root)] if root else []))
        if op in ("withdraw", "share"):
            near.reach([("shared", None)])                # A withdrawal says which shared rules to take back.
        if op not in ("withdraw", "share") or {"story", "reference"} & set(request):
            told(near.records("open", None))               # ``bind_origins`` finishes what is still open.
        if "relation" in request:
            told((key, p) for key, p in near.records("head", request["relation"][0])
                 if [p[k] for k in ("head", "relation", "tail")] == request["relation"]
                 and request.get("source") in (None, p.get("source")))
            if request.get("source") is not None:         # The name may be that of a withdrawn story.
                near.reach([("name", ["story", request["source"]])])
        for rule in (request.get("rule"), request.get("challenge")):
            if rule is not None:
                near.reach([("pair", rule[:2])])
        if "story" in request:
            told(near.records("source", request["story"]))
            near.reach([("name", ["story", request["story"]])])
        if "reference" in request:
            near.reach([("name", ["reference", request["reference"]]), ("root", reference_root(request["reference"]))])
        near.reach([("root", origin) for origin in (request.get("origin"), *request.get("origins", ())) if origin])
        if op == "release" or op == "withdraw" and {"story", "reference"} & set(request):
            near.reach_what_rests_on_it()
    return fill
