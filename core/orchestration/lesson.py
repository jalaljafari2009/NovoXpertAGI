# SPDX-License-Identifier: MIT
"""Data-only lessons (novoxpert.lesson/2): strict validation and pure application.

``apply`` reads event attributes and scoped facts. It never sees text, spans or scores,
runs no code, and predicts only. A missing fact is unknown, never false.

An exception (novoxpert.exception/1) is a record of its own. It names one lesson by digest and
says: not where the key already belongs to one value of the group. One fact can state this for one
field (``field:h``) or for several together (``fields:["a","b"]``).
"""
from __future__ import annotations

from heapq import heappop, heappush
from itertools import combinations
import json

from .profile import PROFILE, Event, dedup
from .world import digest

SCHEMA = "novoxpert.lesson/2"
FACT = "novoxpert.fact/1"
EXCEPTION = "novoxpert.exception/1"
UNLESS = "the_key_already_belongs_to_one_group"
BELONGS = "belongs_to_one:"
PRIMITIVES = frozenset({"dedup_first/1"})
CLASSES = frozenset({"restored_fact", "recovered_rule", "induced_rule", "composed_rule",
                     "teacher_supplied", "authored_rule"})
ATOMS = {"fact": 3, "in": 2, "not_in": 2}
KEYS = {"schema", "lineage", "revision", "applies", "guard", "claim", "check", "requires",
        "class", "state"}


def _variable(value):
    return isinstance(value, str) and value[:1] == "$" and value[1:].isidentifier()


def validate(lesson):
    """Raise ValueError for anything outside the closed form."""
    try:
        return _validate(lesson)
    except (TypeError, KeyError, AttributeError, IndexError):
        raise ValueError("Malformed lesson") from None


def _namespace(value):
    return value == "global" or (isinstance(value, str) and value.startswith("local_to:")
                                 and value[9:] == value[9:].strip() != "")


def _facts(facts, scope):
    """Facts of one scope with the closed form, and the keys of malformed ones by (subject, predicate).

    A malformed fact establishes nothing. It also stops a valid one about the same matter
    from being used, because the two may disagree.
    """
    out, doubt = {}, {}
    for key, f in facts.items():
        if (type(f) is not dict or f.get("scope") != scope or not isinstance(f.get("subject"), str)
                or not isinstance(f.get("predicate"), str)):
            continue
        if (f.get("schema") == FACT and f["subject"].startswith("field:")
                and ((f.get("predicate") == "namespace" and _namespace(f.get("value")))
                     or (f.get("predicate") == "partitioned_upstream" and f.get("value") in ("yes", "no")))):
            out[key] = f
        else:
            doubt.setdefault((f["subject"], f["predicate"]), []).append(key)
    return out, doubt


def is_exception(payload):
    """One closed form. Anything else excepts nothing."""
    return (type(payload) is dict and set(payload) == {"schema", "lesson", "unless"}
            and payload["schema"] == EXCEPTION and payload["unless"] == UNLESS
            and isinstance(payload["lesson"], str))


def _counting(exceptions, lesson):
    """(sorted keys of the records that count, are they supported). Held ones count only alone."""
    supported, held = set(), set()
    for key, payload, state in exceptions:
        if state not in ("supported", "held", "earlier"):
            raise ValueError("Unknown state of an exception")
        if is_exception(payload) and (state == "earlier" or payload["lesson"] == lesson):
            (supported if state == "supported" else held).add(key)
    return sorted(supported or held), bool(supported)


def _names(text):
    """The fields of a joint statement. None: the text says nothing."""
    try:
        names = json.loads(text)
    except Exception:       # Deep nesting raises RecursionError, which is no ValueError.
        return None
    if (type(names) is list and len(names) > 1 and all(isinstance(n, str) and n for n in names)
            and len(set(names)) == len(names)):
        return names
    return None


def _spelled(names):
    return json.dumps(sorted(names), ensure_ascii=False, separators=(",", ":"))


def _matter(subject, predicate):
    """((set of fields, group), is it spelled right) of a ``belongs_to_one`` statement, or None."""
    if not (isinstance(subject, str) and isinstance(predicate, str) and predicate.startswith(BELONGS)
            and predicate != BELONGS):
        return None
    group = predicate[len(BELONGS):]
    if subject.startswith("field:") and subject != "field:":
        return (frozenset([subject[6:]]), group), True
    names = _names(subject[7:]) if subject.startswith("fields:") else None
    return names and ((frozenset(names), group), subject[7:] == _spelled(names))


def _statements(facts, scope, in_doubt):
    """{(set of fields, group): (yes, no or open, keys of its facts, all that is said: yes, no, open)}"""
    said = {}
    for pair in in_doubt:
        matter = _matter(*pair)
        if matter:
            said[matter[0]] = {"open"}, []
    for key, f in facts.items():
        matter = _matter(f.get("subject"), f.get("predicate")) if type(f) is dict and f.get("scope") == scope else None
        if matter:
            (fields, group), right = matter
            right = right and f.get("schema") == FACT and group not in fields and f.get("value") in ("yes", "no")
            values, keys = said.setdefault((fields, group), (set(), []))
            values.add(f["value"] if right else "open")
            keys.append(key)
    return {matter: (min(values) if len(values) == 1 else "open", keys, values) for matter, (values, keys) in said.items()}


def _near(by_field, others):
    """The statements with a field in ``others`` or in the group of a near statement."""
    near, names = {}, dict.fromkeys(others)
    todo = list(names)
    for name in todo:
        for matter in by_field.get(name, ()):
            near[matter] = True
            if matter[1] not in names:
                names[matter[1]] = None
                todo.append(matter[1])
    return list(near)


def _path(steps, start, field, group):
    """The statements of ``steps`` that lead from the key fields ``start`` to the group, or None.

    steps: {field: statements about it}. Every name reached takes a place: first the start, then
    round by round the new ones. The statement with the lowest places gives a new name. What
    ``field`` alone belongs to is not followed from a start that holds it.
    """
    place, through, fresh = {name: i for i, name in enumerate(start)}, {}, start
    while group not in place:
        lowest = {}
        for matter in (m for name in fresh for m in steps.get(name, ())):
            fields, target = matter
            if (target not in place and all(n in place for n in fields)
                    and not (field in start and fields == {field})):
                rank = sorted(place[n] for n in fields)
                if target not in lowest or rank < lowest[target][0]:
                    lowest[target] = rank, matter
        if not lowest:
            return None
        fresh = sorted(lowest, key=lambda name: (lowest[name][0], name))
        for name in fresh:
            place[name], through[name] = len(place), lowest[name][1]
    path, todo = [], [group]
    for name in todo:
        if name in through:
            path.append(through.pop(name))
            todo += path[-1][0]
    return path


def _first_path(steps, key, field, group):
    """The path from the smallest start that has one, in key order. ``field`` alone is no start."""
    starts = (start for size in range(1, len(key) + 1) for start in combinations(key, size) if start != (field,))
    return next((path for path in (_path(steps, start, field, group) for start in starts) if path), None)


def _by_field(matters):
    steps = {}
    for matter in matters:
        for name in matter[0]:
            steps.setdefault(name, []).append(matter)
    return steps


def _in_order(matters):
    """The statements, each after those that give its fields. In a circle one of them has to come too early."""
    after, rank = {}, {}
    for fields, target in matters:
        for name in fields:
            after.setdefault(name, []).append(target)
    seen = set()
    for root in after:
        todo = [] if root in seen else [(root, iter(after[root]))]
        seen.add(root)
        while todo:
            name, targets = todo[-1]
            fresh = next((n for n in targets if n not in seen), None)
            if fresh is None:
                rank[name] = -len(rank)
                todo.pop()
            else:
                seen.add(fresh)
                todo.append((fresh, iter(after.get(fresh, ()))))
    return sorted(matters, key=lambda m: rank[m[1]])


def _forwards(matters, denied):
    """Where each no gets from its fields: never by way of its target and never back into its fields.

    All no walk together: each is one bit of a number. Returns the statements in order and, as bits,
    the fields and the target of each no, the names it reaches and the statements it follows.
    """
    start, goal = {}, {}
    for i, (fields, target) in enumerate(denied):
        goal[target] = goal.get(target, 0) | 1 << i
        for name in fields:
            start[name] = start.get(name, 0) | 1 << i
    order, reached, follow, moved = _in_order(matters), dict(start), {}, True
    while moved:                            # Twice without a circle: the second round finds nothing new.
        moved = False
        for matter in order:
            fields, target = matter
            bits = ~start.get(target, 0)
            for name in fields:
                bits &= reached.get(name, 0) & ~goal.get(name, 0)
            follow[matter], before = bits, reached.get(target, 0)
            if bits & ~before:
                reached[target], moved = before | bits, True
    return order, start, goal, reached, follow


def _contested(matters, denied, touch):
    """(the statements in the cone of a no, the no whose cone meets ``touch``, all statements of these cones)

    The cone of a no: what can be used on a way from its fields to its target. Backwards from the
    target over what was followed forwards.
    """
    order, _, goal, _, follow = _forwards(matters, denied)
    needed, cone, moved = dict(goal), {}, True
    while moved:
        moved = False
        for matter in reversed(order):
            cone[matter] = bits = follow[matter] & needed.get(matter[1], 0)
            for name in matter[0]:
                before = needed.get(name, 0)
                if bits & ~before:
                    needed[name], moved = before | bits, True
    meets = 0
    for matter in touch:
        meets |= cone.get(matter, 0)
    return ({m for m in order if cone[m]}, [m for i, m in enumerate(denied) if meets >> i & 1],
            {m for m in order if cone[m] & meets})


def _unanswered(yes, denied, doubts):
    """The ``doubts`` that no ``denied`` contests when this doubt alone is added to the statements ``yes``."""
    order, start, goal, reached, _ = _forwards(yes, denied)
    steps, rank, onward = _by_field(yes), {matter[1]: i for i, matter in enumerate(order)}, {}

    def follow(matter, new):
        """The no that follow the statement. ``new``: {name: the no that get there with the doubt}"""
        bits = ~start.get(matter[1], 0)
        for name in matter[0]:
            bits &= (reached.get(name, 0) | new.get(name, 0)) & ~goal.get(name, 0)
        return bits

    def ends(target):
        """The no that get from ``target`` to their own target, once a doubt has brought them there.

        No no changes the way of another, so one walk serves all of them and all doubts with this target.
        The names come in the order of the statements: without a circle each is left once.
        """
        new, todo, waiting, found = {target: onward[target]}, [(-1, target)], {target}, 0
        while todo and found != onward[target]:
            name = heappop(todo)[1]
            waiting.remove(name)
            found |= new[name] & goal.get(name, 0)
            for matter in steps.get(name, ()):
                bits, before = follow(matter, new) & new[name], new.get(matter[1], 0)
                if bits & ~before:
                    new[matter[1]] = before | bits
                    if matter[1] not in waiting:
                        waiting.add(matter[1])
                        heappush(todo, (rank[matter[1]], matter[1]))
        return found

    arrive = {doubt: follow(doubt, {}) for doubt in doubts}
    for doubt, bits in arrive.items():
        onward[doubt[1]] = onward.get(doubt[1], 0) | bits
    ended = {target: ends(target) for target in onward}
    return [doubt for doubt, bits in arrive.items() if not bits & ended[doubt[1]]]


def _excepted(said, key, field, group):
    """(true, unknown, whole or false, keys of the facts that decide it, is a no stated about the whole key,
    the first no that contests the path)

    Does the key already fix the group? ``field`` is the key field that the lesson accuses. ``whole``:
    not known, and only an answer about the whole key can help, because the other fields are answered.
    """
    others = [name for name in key if name != field]
    near = _near(_by_field(said), others)

    def about(names):
        """What is stated about the group and a set of fields that contains ``names``."""
        return {said[m][0] for m in near if m[1] == group and m[0].issuperset(names)}

    def named(matters):
        return [k for m in matters for k in said[m][1]]

    whole, yes = "no" in about(key), [m for m in said if said[m][0] == "yes"]
    path = _first_path(_by_field(yes), key, field, group)
    if path is None:
        value, near = "false" if not others or whole else "unknown", dict.fromkeys(near)
        if value == "unknown" and "no" in about(others):
            # The other fields are answered. Is a way left open, by doubts that no sound no answers?
            sound, doubts = [m for m in said if said[m][0] == "no"], [m for m in said if said[m][0] == "open" and m[1] not in m[0]]
            contested = _contested(yes, sound, ())[0]
            left = _by_field([m for m in yes if m not in contested] + _unanswered(yes, sound, doubts))
            value = "whole" if _first_path(left, key, field, group) else "false"
            _, meets, cones = _contested(yes + doubts, [m for m in said if "no" in said[m][2]], near)
            near.update(dict.fromkeys([*meets, *cones]))
        return value, named(near), whole, None
    # A no contests also when it is in doubt itself. ``may``: a yes that would stand without the other voices.
    denied = sorted((m for m in said if "no" in said[m][2]), key=lambda m: (len(m[0]), sorted(m[0]), m[1]))
    may = [m for m in said if said[m][0] == "open" and "yes" in said[m][2]]
    contested, against, _ = _contested(yes, denied, path)
    free = _first_path(_by_field(m for m in yes if m not in contested), key, field, group)
    if free:
        beside = _contested(yes + may, denied, free)[2].intersection(may) if may else ()
        return "true", named([*free, *beside]), whole, None
    _, meets, cones = _contested(yes + may, denied, near)
    return "unknown", named({*near, *meets, *cones}), whole, against[0]


def _validate(lesson):
    if type(lesson) is not dict or set(lesson) != KEYS or lesson["schema"] != SCHEMA:
        raise ValueError("Unknown lesson form")
    if (not isinstance(lesson["lineage"], str) or not lesson["lineage"].strip()
            or type(lesson["revision"]) is not int or lesson["revision"] < 1):
        raise ValueError("Invalid lineage or revision")
    if lesson["class"] not in CLASSES or lesson["state"] != "proposed":
        raise ValueError("A lesson arrives as a proposal of a known class")
    if lesson["applies"] != {"profile": PROFILE, "effect": "keep_unseen"}:
        raise ValueError("Unknown target")
    if lesson["requires"] != {"primitives": ["dedup_first/1"], "profiles": [PROFILE]}:
        raise ValueError("Unknown requirement")
    guard = lesson["guard"]
    if type(guard) is not list or not guard or len(guard) > 8:
        raise ValueError("Invalid guard")
    bound = set()
    for atom in guard:
        if type(atom) is not list or not atom or ATOMS.get(atom[0]) != len(atom) - 1:
            raise ValueError("Unknown guard atom")
        if atom[0] == "fact":
            if atom[1] != "namespace" or not _variable(atom[2]) or not (
                    atom[3] == "global" or (isinstance(atom[3], str)
                                            and atom[3].startswith("local_to:") and _variable(atom[3][9:]))):
                raise ValueError("Unknown fact atom")
            bound |= {atom[2]} | ({atom[3][9:]} if atom[3] != "global" else set())
        elif not _variable(atom[1]) or atom[2] != "key_fields":
            raise ValueError("Unknown membership atom")
    used = {a[1] for a in guard if a[0] != "fact"}
    include = lesson["claim"].get("include") if type(lesson["claim"]) is dict else None
    if (set(lesson["claim"]) != {"include"} or type(include) is not list or len(include) != 1
            or not _variable(include[0]) or not used | set(include) <= bound):
        raise ValueError("Unbound variable")
    check = lesson["check"]
    if type(check) is not dict or set(check) != {"probe", "expected_kept"}:
        raise ValueError("Invalid check")
    if (type(check["probe"]) is not list or not 2 <= len(check["probe"]) <= 6
            or any(type(r) is not dict or not r or not set(r) <= bound
                   or not all(isinstance(v, str) for v in r.values()) for r in check["probe"])
            or type(check["expected_kept"]) is not list
            or not all(type(i) is int and 0 <= i < len(check["probe"]) for i in check["expected_kept"])):
        raise ValueError("Invalid check")
    return lesson


def finding(lesson, event, verdict, reason, consumed=(), **extra):
    """Verdicts: predicted_defect, inapplicable, abstain. None of them is a verified absence."""
    return {"schema": "novoxpert.finding/1", "lesson": digest(lesson), "event": event.digest,
            "route": event.route, "verdict": verdict, "reason": reason,
            "needs": extra.get("needs"), "bindings": extra.get("bindings", {}),
            "check": extra.get("check"), "consumed": sorted(set(consumed))}


def apply(lesson, event: Event, facts, scope, versions=("dedup_first/1", PROFILE), exceptions=(), in_doubt=()):
    """Predict on the recipient's own event. facts: {world key: fact payload}.

    exceptions: (world key, payload, state). ``supported``; ``held``, when it was supported and is in
    doubt now; ``earlier``, when it names an older revision of this lesson. A held or earlier one
    never excepts, it asks. in_doubt: (subject, predicate) pairs that are treated like a malformed fact.
    A ``belongs_to_one`` fact with the value no still contradicts there.
    """
    validate(lesson)
    in_doubt = {tuple(pair) for pair in in_doubt}
    base = [event.digest, digest(lesson)]
    records, supported = _counting(exceptions, digest(lesson))
    if not {"dedup_first/1", PROFILE} <= set(versions):
        return finding(lesson, event, "abstain", "incompatible_version", base)
    if not event.usable:
        return finding(lesson, event, "abstain", "event_" + event.status, base)
    attrs = event.attrs
    if attrs["effect"] != "keep_unseen":
        return finding(lesson, event, "inapplicable", "effect", base)
    if attrs["state_scope"] not in ("call", "unknown") or attrs["order"] not in ("input", "unknown"):
        return finding(lesson, event, "inapplicable", "frame", base)       # Known, so there is nothing to ask.
    if "unknown" in (attrs["state_scope"], attrs["order"]):
        return finding(lesson, event, "abstain", "unknown_frame", base, needs="frame")
    if attrs["uses_position"]:
        return finding(lesson, event, "inapplicable", "key_is_position", base)
    local, doubt = _facts(facts, scope)
    for pair in in_doubt:
        doubt.setdefault(pair, [])
    # ``blocked``: facts that keep a key field from being used. Later results rest on them too.
    unknown, seen, blocked = [], [], []
    said = _statements(facts, scope, in_doubt) if records else {}
    silenced, excepted, trace = None, False, []         # trace: of the defects that an exception was asked about
    for name in attrs["key_fields"]:
        found = [(k, f["value"]) for k, f in sorted(local.items())
                 if f["subject"] == "field:" + name and f["predicate"] == "namespace"]
        matter = "field:" + name, "namespace"
        used = base + blocked + [k for k, _ in found]
        seen += [k for k, _ in found]
        if len({v for _, v in found}) != 1 or matter in doubt:
            blocked += [k for k, _ in found] + doubt.get(matter, [])
            unknown.append("conflict:namespace:" + name if found or matter in doubt else "fact:namespace:" + name)
            continue
        value = found[0][1]
        bound, ok = {}, True
        for atom in lesson["guard"]:
            if atom[0] == "fact":
                if atom[3] == "global":
                    ok = ok and value == "global"
                elif value.startswith("local_to:"):
                    bound[atom[3][9:]] = value[9:]
                else:
                    ok = False
                bound[atom[2]] = name
        for atom in lesson["guard"]:
            if atom[0] != "fact":
                ok = ok and atom[1] in bound and (
                    (bound[atom[1]] in attrs["key_fields"]) == (atom[0] == "in"))
        if not ok:
            continue
        group = bound[lesson["claim"]["include"][0]]
        split = [f for f in local.values() if f["subject"] == "field:" + group
                 and f["predicate"] == "partitioned_upstream"]
        if not split:
            return finding(lesson, event, "abstain", "unknown_partition", used + trace,
                           needs="fact:partitioned_upstream:" + group)
        used += [k for k, f in local.items() if f in split]
        if ("field:" + group, "partitioned_upstream") in doubt:
            return finding(lesson, event, "abstain", "unknown_partition",
                           used + trace + doubt["field:" + group, "partitioned_upstream"],
                           needs="conflict:partitioned_upstream:" + group)
        if {f["value"] for f in split} != {"no"}:
            return finding(lesson, event, "abstain", "infeasible_probe", used + trace)
        # Every key field the lesson does not vary stays present and constant.
        rows = [dict({f: "same" for f in attrs["key_fields"]}, **{bound[v]: x for v, x in r.items()})
                for r in lesson["check"]["probe"]]
        observed = dedup(attrs, rows)
        intended = dedup(dict(attrs, key_fields=[*attrs["key_fields"], group]), rows)
        if intended != lesson["check"]["expected_kept"] or observed == intended:
            return finding(lesson, event, "abstain", "check_does_not_discriminate", used + trace)
        # What the finding says about an exception. ``whole``: somebody said no about the whole key.
        key, whole = attrs["key_fields"], False
        if records:
            value, decided, whole, against = _excepted(said, key, name, group)
            trace += used + records + decided
            if value == "true" and supported:
                excepted = True
                continue
            if value != "false":
                fields, target = against or (key if len(key) > 2 or value == "whole" else [f for f in key if f != name], group)
                kind = "fact" if not against else "conflict" if said[against][0] == "no" else "conflict_in_doubt"
                asked = _spelled(fields) if len(fields) > 1 else next(iter(fields))
                needs = f"{kind}:{BELONGS}{asked}:{target}"
                silenced = silenced or dict(bindings=bound, reason="exception_unknown" if supported else "exception_held",
                                            needs=needs if supported else "exception:" + records[0])
                continue
        return dict(finding(lesson, event, "predicted_defect", "guard_holds", used + trace, bindings=bound,
                            check={"rows": rows, "observed": observed, "intended": intended,
                                   "about": "intent", "source": found[0][0]}),
                    exception="none_applies" if len(key) == 1 or whole else
                    "whole_key_open" if records else "none_known")
    if silenced:
        return finding(lesson, event, "abstain", consumed=base + blocked + trace, **silenced)
    if unknown:
        return finding(lesson, event, "abstain", "unknown_fact", base + seen + blocked + trace, needs=unknown[0])
    return finding(lesson, event, "inapplicable", "exception" if excepted else "guard_false", base + trace + sorted(
        k for k, f in local.items() if f["subject"][6:] in attrs["key_fields"]))
