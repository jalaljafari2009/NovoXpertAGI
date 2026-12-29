# SPDX-License-Identifier: MIT
"""Say which stored records one command is about, so that it need not read the whole journal.

Each function returns a ``fill`` for ``World.near``. It names the starting points only: a story,
a pair of relations, a person. Everything that decides about these records comes with them, see
core/orchestration/index.py. Nothing is decided here. A record too many costs time. A missing
one would change an answer, so ``test_world_index.py`` compares every command with and without.
"""
from __future__ import annotations

from adapters.readers.origins import reference_root, root_of
from core.orchestration.composition import MAX_HOPS, answer
from core.orchestration.index import TAUGHT, line_of
from .draft import _on_a_path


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


def about_question(start, goal, source=None, keys=()):
    """The relations on every path between two people, whatever their state, and every pair they could need.

    More relations and rules only ever make ``answer`` look for more pairs. So the pairs found
    here include those that it looks for later, when it sees only what counts.
    """
    def fill(near):
        edges, seen, people = {}, set(), {start}
        for _ in range(MAX_HOPS):
            seen |= people
            for person in people:
                for key, p in near.records("head", person):
                    if source in (None, p.get("source")):
                        edges.setdefault((p["head"], p["relation"], p["tail"]), []).append(key)
            people = {tail for _, _, tail in edges} - seen
        path = [e[:3] for e in _on_a_path([(*e, "") for e in edges], start, goal)]
        table = _Rules(near)
        answer([(*e, edges[e][0]) for e in sorted(path)], table, start, goal)
        near.reach([("line", line_of(key)) for e in path for key in edges[e]] + [("line", line_of(k)) for k in keys]
                   + [("pair", list(pair)) for pair in table])
    return fill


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
        if "origin" in request:
            near.reach([("root", request["origin"])])
        if op == "release" or op == "withdraw" and {"story", "reference"} & set(request):
            near.reach_what_rests_on_it()
    return fill
