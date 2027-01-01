# SPDX-License-Identifier: MIT
"""Answer a relation question from supported records, or ask the one question that is missing.

Input is a list of directed relations and scoped composition rules, both read from the
world journal. ``answer`` uses supported records only and names every record it used.
When no answer follows, ``question`` derives the missing fact from the failed
derivation, lists rival rules and states what each predicts before anyone checks. It
never proposes a rule as true. A tie or two different answers gives ``conflict``.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from itertools import combinations

from .shape import damaged_doubts, doubt_origins, is_rule, records as records_of
from .world import Key, World

RULE = "novoxpert.composition-rule/1"
CHALLENGE = "novoxpert.rule-challenge/1"
REFUTATION = "novoxpert.rule-refutation/1"
CONFIRMATION = "novoxpert.rule-confirmation/1"   # It has no field "compose", so it is never read as a rule.
RECEIVED = "received:"                           # Begins the root of a teaching that somebody else sent.
MAX_HOPS = 4
MAX_TOGETHER = 6                                 # So many rules under doubt are also tried together: 57 sets at most.


@dataclass(frozen=True)
class Answer:
    status: str                      # answered, missing, conflict; ``settled_answer`` also gives held
    relation: str | None = None
    used: tuple[str, ...] = ()       # record keys that the answer depends on
    missing: tuple[tuple[str, str], ...] = ()
    held: tuple[tuple[str, str, str], ...] = ()   # rules under doubt that stand in the way


def _own(world: World, owner, scope):
    """A test for the key of one live record: does it also stand without anything received?"""
    active = None

    def own(key):
        nonlocal active
        sets = world.bound_to(key)
        sent = [any(root.startswith(RECEIVED) for root in c) for c in sets]
        if not any(sent):
            return True
        if active is None:
            active = set(world.evidence(owner, scope)["active"])
        return any(not s and set(c) <= active for c, s in zip(sets, sent))
    return own


def stored_rules(world: World, owner, scope) -> dict:
    """Every supported, live composition rule of one scope: {(first, second): {result: key}}.

    If two records hold the same rule, one that stands without anything received is named.

    A rule stored before its teachings had roots of their own stays in the journal when the
    record it cites is withdrawn. It is left out here once none of the cited records is live. A
    later revision of a cited record counts in its place only if it teaches the same rule.
    """
    table, records, own = {}, records_of(world, owner, scope), _own(world, owner, scope)
    live = {r["key"] for r in records}
    teaches = {(r["key"].rpartition(",")[0], *r["payload"]["rule"]) for r in records
               if is_rule(r["payload"].get("rule"))}
    for r in records:
        if r["kind"] == "lesson" and r["state"] == "supported" and "compose" in r["payload"]:
            cited = r["payload"].get("depends_on")
            first, second = r["payload"]["compose"]
            said = (first, second, r["payload"]["result"])
            if cited and not any(k in live or (k.rpartition(",")[0], *said) in teaches for k in cited):
                continue
            results = table.setdefault((first, second), {})
            if r["payload"]["result"] not in results or own(r["key"]):
                results[r["payload"]["result"]] = r["key"]
    return table


def received_only(world: World, owner, scope) -> set:
    """The keys of the stored rules that rest on nothing but teachings from other people."""
    own = _own(world, owner, scope)
    return {key for results in stored_rules(world, owner, scope).values() for key in results.values() if not own(key)}


def _paired(world, owner, scope, schema, field, counts=lambda key: True) -> set:
    """Rules named by a live lesson on independent pairs. The world journal checks its quorum."""
    return {tuple(r["payload"][field]) for r in records_of(world, owner, scope)
            if r["kind"] == "lesson" and r["state"] == "supported" and r["payload"].get("schema") == schema
            and counts(r["key"])}


def confirmed_rules(world: World, owner, scope) -> set:
    """(first, second, result) of every live confirmation."""
    return _paired(world, owner, scope, CONFIRMATION, "confirms")


def firm_rules(world: World, owner, scope) -> set:
    """The confirmed rules with two independent teachings given here.

    Only they outweigh another result or a single challenge. If a received teaching could do
    that, its sender could later stop an answer of this brain by taking it back.
    """
    return _paired(world, owner, scope, CONFIRMATION, "confirms", _own(world, owner, scope))


def live_challenges(world: World, owner, scope) -> list:
    """The records of challenges whose check and origin still stand."""
    evidence = world.evidence(owner, scope)
    fallen = {*evidence["revoked"], *evidence["held"]}
    return [r for r in records_of(world, owner, scope)
            if r["kind"] == "observation" and r["state"] == "supported"
            and r["payload"].get("schema") == CHALLENGE and not fallen & set(r["payload"]["origin_roots"])]


def held_rules(world: World, owner, scope) -> dict:
    """The stored rules under doubt, in the form of ``stored_rules``. Nothing may rest on them.

    A challenge or refutation of a wrong shape counts here too, if it still names its rule. It does not
    help to make a new refutation, because that needs two people and their origins.

    One challenge holds a provisional rule. One of ``firm_rules`` needs a refutation, which is
    two independent challenges.
    """
    sure, out = firm_rules(world, owner, scope), {}
    evidence = world.evidence(owner, scope)
    fallen = {*evidence["revoked"], *evidence["held"]}
    damaged = {schema: {tuple(r["payload"]["refutes"]) for r in damaged_doubts(world, owner, scope, schema)
                        if not fallen & set(doubt_origins(r["payload"]))} for schema in (REFUTATION, CHALLENGE)}
    refuted = _paired(world, owner, scope, REFUTATION, "refutes") | damaged[REFUTATION]
    challenged = {tuple(r["payload"]["refutes"]) for r in live_challenges(world, owner, scope)} | damaged[CHALLENGE]
    for pair, results in stored_rules(world, owner, scope).items():
        for result, key in results.items():
            if (*pair, result) in (refuted if (*pair, result) in sure else challenged):
                out.setdefault(pair, {})[result] = key
    return out


def rules(world: World, owner, scope) -> dict:
    """The rules to answer with. A held rule is left out, and ``held_rules`` gives it.

    A received result is left out when this brain has one of its own for the same pair, held or not.
    Of the rest, one of ``firm_rules`` that is not held outweighs the others. Otherwise a pair
    keeps all its results, held ones too: doubt about one does not make its rival right.
    Use ``settled_answer``, which takes no answer from a pair with several results.
    """
    return _counting(*(find(world, owner, scope) for find in (stored_rules, firm_rules, held_rules, received_only)))


def _counting(stored, sure, held, received) -> dict:
    """``rules`` from what is stored."""
    table = _own_first(stored, received)
    for pair, results in list(table.items()):
        firm = {r: k for r, k in results.items() if (*pair, r) in sure and r not in held.get(pair, {})}
        if len(firm) == 1:
            table[pair] = firm
        elif len(results) == 1 and set(results) <= set(held.get(pair, {})):
            del table[pair]
    return table


def _without(table, received):
    left = {pair: {r: k for r, k in results.items() if k not in received} for pair, results in table.items()}
    return {pair: results for pair, results in left.items() if results}


def _own_first(table, received):
    """Received results count only for a pair without a result of this brain."""
    return {**table, **_without(table, received)}


def paths(edges, start, goal):
    """The paths that ``answer`` composes, as tuples of edges: at most MAX_HOPS links, and nobody is met twice."""
    out = {}
    for edge in edges:
        out.setdefault(edge[0], []).append(edge)

    def walk(node, seen, path):
        if path and node == goal:
            yield path
        if node == goal or len(path) == MAX_HOPS:
            return
        for edge in sorted(out.get(node, ()), key=lambda e: e[1:]):
            if edge[2] not in seen:
                yield from walk(edge[2], seen | {edge[2]}, (*path, edge))
    return walk(start, {start}, ())


def _between(near, start, goal):
    """Everybody on a path between two people, if the direction of the links does not count.

    With one more link from start to goal, these are the people of the block that holds this link. Who is
    cut off by a single person is in another block: a way there would have to come back through that person.
    """
    order, low, block, place = {start: 0, goal: 1}, {start: 0, goal: 1}, [goal], {goal: 0}
    todo = [(goal, start, iter(near.get(goal, ())))]
    while todo:
        node, parent, others = todo[-1]
        for other in others:
            if other not in order:
                order[other] = low[other] = len(order)
                place[other] = len(block)
                block.append(other)
                todo.append((other, node, iter(near[other])))
                break
            low[node] = min(low[node], order[other])
        else:
            todo.pop()
            low[parent] = min(low[parent], low[node])
            if parent != start and low[node] >= order[parent]:
                del block[place[node]:]                   # Only parent joins these people to the others.
    return {start, *block}


def longer_path(edges, start, goal) -> bool:
    """Does a path of more than MAX_HOPS links lead there too? ``answer`` does not look at it.

    Such a path has MAX_HOPS - 2 links, then one to somebody, a way from there to somebody else, and the last
    link to the goal. So one look back from the goal is enough for each way of MAX_HOPS - 2 links.
    """
    if start == goal:                                     # Nobody is met twice, so no path leads back to the start.
        return False
    near, out, into = {}, {}, {}
    for head, _, tail, _ in edges:
        near.setdefault(head, set()).add(tail)
        near.setdefault(tail, set()).add(head)
    people = _between(near, start, goal)
    for head, _, tail, _ in edges:
        if head in people and tail in people:
            out.setdefault(head, set()).add(tail)
            into.setdefault(tail, set()).add(head)

    def goes_on(way):
        """Can the next person reach the goal through yet another one, without the people on the way?"""
        met = {goal, *way}
        first = {p for p in out.get(way[-1], set()) - met if out.get(p, set()) - met}
        lasts = into.get(goal, set()) - met
        ends = {last: {last} for last in lasts}           # Whom somebody can reach of the last ones. Two are enough.
        todo = [(last, last) for last in lasts] if first else []
        while todo:
            node, last = todo.pop()
            for person in into.get(node, set()) - met:
                known = ends.setdefault(person, set())
                if last not in known and len(known) < 2:
                    known.add(last)
                    todo.append((person, last))
        return any(ends.get(person, set()) - {person} for person in first)

    ways = [(start,)]
    for _ in range(MAX_HOPS - 2):
        ways = [(*way, person) for way in ways for person in out.get(way[-1], set()) - {goal, *way}]
    return any(map(goes_on, ways))


def search_limit(edges, start, goal) -> dict:
    """What ``ask``, ``read``, ``draft`` and ``pursue`` say about a longer path: one field, or nothing."""
    return {"search_limit": {"links": MAX_HOPS, "hint": (
        f"Only paths of up to {MAX_HOPS} links are followed. A longer path also joins these two people. "
        "It was not looked at, and it may lead to an answer or to a different one.")}
    } if longer_path(edges, start, goal) else {}


def search_limit_unknown(count) -> dict:
    """The same field when nobody looked far enough to say it."""
    return {"search_limit": {"links": MAX_HOPS, "determined": False, "hint": (
        f"Only paths of up to {MAX_HOPS} links are followed. Whether a longer path also joins these two people is not "
        f"determined, because more than {count} relations would have to be read. It may lead to an answer or to a different one.")}}


def _reduce(seq, keys, table, met):
    """All results of composing seq in any bracketing, with the records used. met: takes every pair that is needed."""
    if len(seq) == 1:
        return {seq[0]: keys}
    results = {}
    for cut in range(1, len(seq)):
        left, right = _reduce(seq[:cut], keys[:cut], table, met), _reduce(seq[cut:], keys[cut:], table, met)
        for a, ka in left.items():
            for b, kb in right.items():
                met.add((a, b))
                for res, rule_key in table.get((a, b), {}).items():
                    results.setdefault(res, ka + kb + (rule_key,))
    return results


def _compose(edges, table, start, goal):
    """({result: records used}, every pair that a path needs a rule for)."""
    found, met = {}, set()
    for path in paths(edges, start, goal):
        results = _reduce(tuple(e[1] for e in path), tuple(e[3] for e in path), table, met)
        for res, used in results.items():
            found.setdefault(res, tuple(sorted(set(used))))
    return found, met


def pairs_met(edges, table, start, goal) -> set:
    """Every pair of relations that comes up on a path, with a rule in the table or without one."""
    return _compose(edges, table, start, goal)[1]


def leads_to(edges, table, start, goal) -> set:
    """Every relation that a path composes to. More edges and more rules never make it smaller."""
    return set(_compose(edges, table, start, goal)[0])


def answer(edges, table, start, goal) -> Answer:
    """edges: (head, relation, tail, key). Every simple path of at most MAX_HOPS is composed."""
    found, met = _compose(edges, table, start, goal)
    if len(found) == 1:
        (rel, used), = found.items()
        return Answer("answered", rel, used)
    if found:
        return Answer("conflict", None, tuple(sorted({k for v in found.values() for k in v})))
    return Answer("missing", None, (), tuple(sorted(met - set(table))))


def settled_answer(edges, table, start, goal, held=None, received=frozenset()) -> Answer:
    """The one decision behind ``ask``, ``read``, ``draft`` and ``question``.

    It is ``answer``, but never on one of several results that stand beside each other for a
    pair. Only one of them may lead anywhere. That does not settle which one is right.

    held: the rules under doubt, from ``held_rules``. An answer that needs none of them is
    given. If only they would answer, the status is ``held`` and no relation is named, or
    ``conflict`` when two results stand against each other. Without ``held`` a rule under
    doubt counts as missing.

    received: the keys from ``received_only``. An answer or a conflict that follows without them
    is given as it is. They count only where there is neither, so that no file and no takeback
    changes what this brain knows by itself. If a rule of its own is under doubt, ``held`` names
    it also beside an answer that came from a file.
    """
    if received:
        own = settled_answer(edges, _without(table, received), start, goal, _without(held or {}, received))
        if own.status in ("answered", "conflict"):
            return own
        now = settled_answer(edges, table, start, goal, _own_first(held or {}, received))
        return replace(now, held=tuple(sorted({*own.held, *now.held})))
    now = answer(edges, table, start, goal)
    rivals = {k for results in table.values() if len(results) > 1 for k in results.values()}
    if now.status == "answered" and rivals & set(now.used):
        sure = answer(edges, {pair: r for pair, r in table.items() if len(r) == 1}, start, goal)
        return sure if sure.status == "answered" else Answer("conflict", None, now.used)
    doubtful = {pair: results for pair, results in (held or {}).items() if pair not in table}
    if now.status != "missing" or not set(doubtful) & set(now.missing):
        return now
    names = {key: (*pair, result) for pair, results in doubtful.items() for result, key in results.items()}
    then = settled_answer(edges, {**table, **doubtful}, start, goal)
    if then.status == "missing":
        return Answer("missing", None, (), then.missing, tuple(sorted(
            name for name in names.values() if name[:2] in now.missing)))
    return Answer("held" if then.status == "answered" else "conflict", None,
                  tuple(k for k in then.used if k not in names), (), tuple(sorted(names[k] for k in then.used if k in names)))


def _one_of_each(edges, table, start, goal) -> list:
    """One path for each series of relations that this table composes to something, with people of its own.

    Only the relations on a path decide where it leads. So these paths give the same status and relation.
    """
    out, seen = [], set()
    for path in paths(edges, start, goal):
        series = tuple(edge[1] for edge in path)
        if series not in seen:
            seen.add(series)
            if _reduce(series, tuple(edge[3] for edge in path), table, set()):
                people = [start, *(f"{len(seen)}/{i}/{start}/{goal}" for i in range(1, len(path))), goal]
                out += [(head, edge[1], tail, edge[3]) for head, edge, tail in zip(people, path, people[1:])]
    return out


def doubts_against(world: World, owner, scope, edges, start, goal) -> list[tuple]:
    """The rules under doubt that would turn an answer into a conflict: [(rule, the others that have to count too)].

    Without others, the rule does it alone. Rules that do it only together stand with each other, in the
    smallest set. Of these, the first MAX_TOGETHER are tried. Nothing here changes the answer.
    """
    stored, sure, held, received = (find(world, owner, scope) for find in (stored_rules, firm_rules, held_rules, received_only))
    if not held:
        return []
    edges = _one_of_each(edges, stored, start, goal)

    def decided(again):
        """The decision if these rules were not under doubt."""
        left = {pair: {r: k for r, k in results.items() if (*pair, r) not in again} for pair, results in held.items()}
        left = {pair: results for pair, results in left.items() if results}
        return settled_answer(edges, _counting(stored, sure, left, received), start, goal, left, received)
    now = decided(())
    if now.status != "answered":
        return []
    found, met = _compose(edges, stored, start, goal)
    if set(found) == {now.relation} and all(len(stored.get(pair, ())) < 2 for pair in met):
        return []                                         # Even if everything counted, nothing leads elsewhere.
    doubtful = sorted((*pair, result) for pair in met & set(held) for result in held[pair])
    out = {rule: () for rule in doubtful if decided({rule}).status == "conflict"}
    rest, sets = [rule for rule in doubtful if rule not in out][:MAX_TOGETHER], []
    for some in (some for size in range(2, len(rest) + 1) for some in combinations(rest, size)):
        if not any(known <= set(some) for known in sets) and decided(set(some)).status == "conflict":
            sets.append(set(some))
            for rule in some:
                out.setdefault(rule, tuple(other for other in some if other != rule))
    return sorted(out.items())


def question(edges, table, vocabulary, start, goal, checkable, received=frozenset()):
    """Choose one missing rule from the failed derivation and a case that can settle it.

    vocabulary: relation names already in the scope, the source of rival results.
    checkable: (first, second) -> a case name that a local verifier can inspect, other
    than the case under question. Returns None when nothing follows or can be checked.
    """
    now = settled_answer(edges, table, start, goal, received=received)
    if now.status != "missing":
        return None
    options = []
    for pair in now.missing:
        if pair not in checkable:
            continue
        predicted = {}
        for rival in sorted(vocabulary):
            trial = {**table, pair: {rival: "hypothetical"}}
            predicted[rival] = settled_answer(edges, trial, start, goal, received=received).relation
        if any(predicted.values()):
            options.append((-len({v for v in predicted.values() if v}), pair, predicted))
    if not options:
        return None
    _, pair, predicted = min(options, key=lambda o: (o[0], o[1]))
    return {"origin": "graph", "missing": pair, "check": checkable[pair],
            "rivals": sorted(predicted), "predicted_answer": predicted,
            "affects": [start, goal]}


def learn_rule(world: World, owner, scope, pair, result, evidence_payload, verifier, *, revision=1):
    """Store the verifier's observation, then a rule that cites it. Return the rule key."""
    seen = Key(owner, "verifier:" + verifier, "novoxpert.check/1", f"{scope}/{pair[0]}/{pair[1]}", revision)
    world.admit(seen, "observation", scope, evidence_payload,
                {"provider": "local-verifier", "verifier": verifier}, "supported")
    rule = Key(owner, "rules", RULE, f"{scope}/{pair[0]}/{pair[1]}", revision)
    world.admit(rule, "lesson", scope, {"compose": list(pair), "result": result, "depends_on": [seen.text]},
                {"provider": "local-rule", "verifier": verifier}, "proposed")
    world.promote(rule, seen)
    return rule
