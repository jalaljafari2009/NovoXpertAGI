# SPDX-License-Identifier: MIT
"""Say which stored records one command is about, so that it need not read the whole journal.

Each function returns a ``fill`` for ``World.near``. It names the starting points only: a story,
a pair of relations, a person. Everything that decides about these records comes with them, see
core/orchestration/index.py. Nothing is decided here. A record too many costs time. A missing
one would change an answer, so ``test_world_index.py`` compares every command with and without.
"""
from __future__ import annotations

from adapters.readers.origins import reference_root, root_of
from core.orchestration.composition import MAX_HOPS, answer, paths
from core.orchestration.index import TAUGHT, line_of


class _Rules(dict):
    """Every rule ever stored for a pair, live or not, loaded when ``answer`` looks for the pair."""

    def __init__(self, near):
        super().__init__()
        self._near = near

    def _load(self, pair):
        if not super().__contains__(pair):
            self[pair] = {
                p["result"] if "compose" in p else p["rule"][2]: key
                for key, p in self._near.records("pair", list(pair)) if "compose" in p or p.get("schema") == TAUGHT}
        return self[pair]

    def __contains__(self, pair):
        return bool(self._load(pair))

    def get(self, pair, default=None):
        return self._load(pair) or default


class about_question:
    """The relations on every path between two people, whatever their state, and every pair they could need.

    More relations and rules only ever make ``answer`` look for more pairs. So the pairs found
    here include those that it looks for later, when it sees only what counts.

    longer: is there a path of more than MAX_HOPS links? The slice then holds one of them.
    every_path: take in every relation that can be reached from the first person.
    """
    def __init__(self, start, goal, source=None, keys=(), every_path=False):
        self._start, self._goal, self._source, self._keys, self._every = start, goal, source, keys, every_path
        self.longer = False

    def __call__(self, near):
        told, start, goal = {}, self._start, self._goal

        def after(person):
            """{(next person): {relation: record keys}} of one person, read once."""
            if person not in told:
                told[person] = {}
                for key, p in near.records("head", person):
                    if self._source in (None, p.get("source")):
                        told[person].setdefault(p["tail"], {}).setdefault(p["relation"], []).append(key)
            return told[person]

        def reachable(first, avoid=()):
            """{person: the one before} of everybody who can be reached, the nearest first."""
            before, todo = {first: None}, [first]
            for person in todo:
                for other in after(person):
                    if other not in before and other not in avoid:
                        before[other] = person
                        todo.append(other)
            return before
        people, far = {start}, {start}
        for _ in range(MAX_HOPS):
            far = {other for person in far for other in after(person)} - people
            people |= far
        edges = {(a, relation, b): keys for a in people for b, words in told.get(a, {}).items() for relation, keys in words.items()}
        path = {e[:3] for way in paths([(*e, "") for e in edges], start, goal) for e in way}
        table = _Rules(near)
        answer([(*e, edges[e][0]) for e in sorted(path)], table, start, goal)
        wanted = [key for e in path for key in edges[e]]
        longer = self._longer(after, reachable)
        self.longer = longer is not None
        if self._every:
            longer = [(a, b) for a in reachable(start) for b in after(a)]
        wanted += [key for a, b in longer or () for keys in after(a)[b].values() for key in keys]
        near.reach([("line", line_of(key)) for key in (*wanted, *self._keys)] + [("pair", list(pair)) for pair in table])

    def _longer(self, after, reachable):
        """The links (person, next person) of one path of more than MAX_HOPS links, or None."""
        start, goal = self._start, self._goal
        if goal not in reachable(start):
            return None

        def walks(way):
            if len(way) > MAX_HOPS:
                yield way
                return
            for other in after(way[-1]):
                if other not in way and other != goal:
                    yield from walks((*way, other))
        for way in walks((start,)):
            before = reachable(way[-1], way[:-1])
            if goal in before:
                rest = [goal]
                while before[rest[-1]] is not None:
                    rest.append(before[rest[-1]])
                people = [*way, *rest[-2::-1]]
                return list(zip(people, people[1:]))
        return None


def about_command(world, op, request):
    """What ``confirm``, ``teach``, ``challenge``, ``withdraw``, ``release`` and ``share`` look at and may change."""
    def fill(near):
        def told(records):
            """Relations with their text, which may be known as an origin although nothing is bound to it yet."""
            for key, p in records:
                root = root_of(world, {"key": key, "payload": p})
                near.reach([("line", line_of(key))] + ([("root", root)] if root else []))
        if op in ("withdraw", "share"):
            near.reach([("shared", None)])                # A withdrawal says which shared rules to take back.
        if op not in ("withdraw", "share") or {"story", "reference"} & set(request):
            told(near.records("open", None))               # ``bind_origins`` finishes what is still open.
        if "relation" in request:
            told((key, p) for key, p in near.records("head", request["relation"][0])
                 if [p[k] for k in ("head", "relation", "tail")] == request["relation"]
                 and request.get("source") in (None, p.get("source")))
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
