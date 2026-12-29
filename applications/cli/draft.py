# SPDX-License-Identifier: MIT
"""Draft the one question that would help when ``ask`` finds no answer.

  python -B applications/cli/v3.py draft --world W --question Dan Fred [--source S]

The draft names one missing rule, what each rival result would make of the final answer, and
another stored story that a person could check to settle it. Beside it stands the plain
choice: the missing rule that occurs in most stored stories. LEARN02-B did not find the
clever choice better than frequency, so both are shown.

A rule that is held under a challenge counts as missing here, so the draft may ask for it. The
field ``held`` then shows that rule and who doubts it, as ``ask`` does. Repeating it is no help.

It never says which rival is right, and it only reads the journal. Only confirmed relations
count, as for ``ask``.
"""
from __future__ import annotations

from adapters.readers.challenges import rule_views
from adapters.readers.origins import root_of, story_roots
from adapters.readers.teachings import TAUGHT
from adapters.readers.world_bridge import relations
from core.orchestration.composition import MAX_HOPS, answer, held_rules, question, received_only, rules, settled_answer


def _on_a_path(edges, start, goal):
    """The relations that ``answer`` can use: those on a simple path of at most MAX_HOPS."""
    out, used = {}, set()
    for edge in edges:
        out.setdefault(edge[0], []).append(edge)

    def walk(node, seen, path):
        if node == goal:
            used.update(path)
        elif len(path) < MAX_HOPS:
            for edge in out.get(node, ()):
                if edge[2] not in seen:
                    walk(edge[2], seen | {edge[2]}, (*path, edge))
    walk(start, {start}, ())
    return used


def _cases(edges, records, roots):
    """Every place where one text holds two relations in a row: (pair, root, story, two edges)."""
    texts = {}
    for edge in edges:
        texts.setdefault(roots[edge[3]], []).append(edge)
    for root, told in texts.items():
        for one in told:
            for two in told:
                if one[2] == two[0] and two[2] != one[0]:
                    yield (one[1], two[1]), root, records[one[3]]["payload"]["source"], (one, two)


def _settling(cases, own_roots, own_relations):
    """{pair: story and people}, without the story in question, its copies and its relations."""
    found = {}
    for pair, root, story, two in cases:
        if root not in own_roots and not own_relations & {e[:3] for e in two}:
            found.setdefault(pair, []).append((story, two[0][0], two[1][2]))
    return {pair: {"story": s, "people": [a, b]} for pair, rows in found.items() for s, a, b in [min(rows)]}


def _most_frequent(missing, cases):
    """The missing pair told by most texts. A renamed copy is the same text and adds nothing."""
    texts = {pair: {root for p, root, _, _ in cases if p == pair} for pair in missing}
    if not texts:
        return None
    pair = min(texts, key=lambda p: (-len(texts[p]), p))
    return {"missing_rule": list(pair), "stories": len(texts[pair])}


def _sentence(pair):
    first, second = pair
    return f"What is the {second} of {'an' if first[0].lower() in 'aeiou' else 'a'} {first}?"


def _why_not_one(edges, table, vocabulary, missing, start, goal):
    """Why no single new rule can complete the answer."""
    if not missing:
        return "no_path"
    leads = any(answer(edges, {**table, pair: {word: "hypothetical"}}, start, goal).status != "missing"
                for pair in missing for word in vocabulary)
    return "conflicting_rules" if leads else "several_rules_needed"


def draft(world, owner, scope, request, asked=()):
    """One result dictionary for one question. ``world`` is read and never written.

    asked: pairs that a person was asked about already. The first one that can still complete
    the answer stays the choice, so an open question is not replaced by another one.
    """
    source, (start, goal) = request.get("source"), request["question"]
    records = {r["key"]: r for r in world.project(owner, scope)["records"]}
    stored = relations(world, owner, scope)                 # confirmed relations only
    edges = [e for e in stored if source in (None, records[e[3]]["payload"].get("source"))]
    table, held, received = (find(world, owner, scope) for find in (rules, held_rules, received_only))
    out = {"ok": True, "question": [start, goal], "source": source}
    now = settled_answer(edges, table, start, goal, held, received)      # the same decision as ``ask``
    if now.held:
        out["held"] = [rule_views(world, owner, scope, TAUGHT, rule[:2])[rule[2]] for rule in now.held]
    if now.status in ("answered", "conflict"):
        return dict(out, status="already_answered" if now.status == "answered" else "conflict")
    now = settled_answer(edges, table, start, goal, received=received)   # a held rule is missing for the question

    # A record without any digest has no known text, so its story name has to do.
    roots = {e[3]: root_of(world, records[e[3]]) or "name:" + records[e[3]]["payload"]["source"] for e in stored}
    cases = list(_cases(stored, records, roots))
    own = _on_a_path(edges, start, goal)
    own_roots = {roots[e[3]] for e in own}
    for story in {records[e[3]]["payload"]["source"] for e in own}:
        own_roots |= story_roots(world, owner, scope, story)
    settling = _settling(cases, own_roots, {e[:3] for e in own})
    vocabulary = {e[1] for e in stored} | {w for pair, results in table.items() for w in (*pair, *results)}
    vocabulary |= {result for results in held.values() for result in results}

    # ``question`` returns None for two reasons. The second call tells them apart.
    open_ones = (question(edges, table, vocabulary, start, goal, {pair: settling.get(pair)}, received) for pair in asked)
    found = (next(filter(None, open_ones), None)
             or question(edges, table, vocabulary, start, goal, settling, received)
             or question(edges, table, vocabulary, start, goal, dict.fromkeys(now.missing), received))
    frequent = _most_frequent(now.missing, cases)
    if found is None:
        return dict(out, status="no_single_rule", reason=_why_not_one(edges, table, vocabulary, now.missing, start, goal),
                    missing_rules=[list(pair) for pair in now.missing], most_frequent=frequent)
    out.update(status="drafted", missing_rule=list(found["missing"]), ask=_sentence(found["missing"]),
               rivals=[{"result": r, "final_answer": found["predicted_answer"][r]} for r in found["rivals"]],
               rivals_complete=False,                       # only names that are stored already
               could_settle=found["check"], most_frequent=frequent)
    return out if found["check"] else dict(out, reason="no_story_can_settle")
