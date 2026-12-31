# SPDX-License-Identifier: MIT
"""Data-only lessons (novoxpert.lesson/2): strict validation and pure application.

``apply`` reads event attributes and scoped facts. It never sees text, spans or scores,
runs no code, and predicts only. A missing fact is unknown, never false.

An exception (novoxpert.exception/1) is a record of its own. It names one lesson by digest and
says: not where the key already belongs to one value of the group.
"""
from __future__ import annotations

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


def _pair(subject, predicate):
    """(h, g) of "field:h belongs_to_one:g", or None."""
    if (isinstance(subject, str) and isinstance(predicate, str) and subject.startswith("field:")
            and predicate.startswith(BELONGS) and subject[6:] and predicate[len(BELONGS):]):
        return subject[6:], predicate[len(BELONGS):]
    return None


def _steps(facts, scope, in_doubt):
    """{h: {g: (yes, no or open, keys of its facts)}}"""
    said = {pair: ({"open"}, []) for pair in (_pair(*p) for p in in_doubt) if pair}
    for key, f in facts.items():
        pair = _pair(f.get("subject"), f.get("predicate")) if type(f) is dict and f.get("scope") == scope else None
        if pair:
            good = f.get("schema") == FACT and pair[0] != pair[1] and f.get("value") in ("yes", "no")
            values, keys = said.setdefault(pair, (set(), []))
            values.add(f["value"] if good else "open")
            keys.append(key)
    out = {}
    for (h, g), (values, keys) in said.items():
        out.setdefault(h, {})[g] = next(iter(values)) if len(values) == 1 else "open", keys
    return out


def _path(steps, h, g):
    """Keys of the facts on the shortest path of yes steps, the first by its names. None: no path."""
    todo, seen = [(h, [])], {h}
    for name, used in todo:
        if name == g:
            return used
        for after, (value, keys) in sorted(steps.get(name, {}).items()):
            if value == "yes" and after not in seen:
                seen.add(after)
                todo.append((after, used + keys))
    return None


def _excepted(steps, others, group):
    """(true, unknown or false, first unknown field, keys of the facts that decide it)"""
    unknown = None
    for h in others:
        direct, path = steps.get(h, {}).get(group, (None, ()))[0], _path(steps, h, group)
        if path is not None and direct in (None, "yes"):
            return "true", None, path
        if unknown is None and (path is not None or direct != "no"):
            unknown = h
    reached = list(others)
    for name in reached:
        reached += [after for after in steps.get(name, {}) if after not in reached]
    return ("unknown" if unknown is not None else "false"), unknown, [
        k for name in reached for _, keys in steps.get(name, {}).values() for k in keys]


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
    """
    validate(lesson)
    base = [event.digest, digest(lesson)]
    records, supported = _counting(exceptions, digest(lesson))
    if not {"dedup_first/1", PROFILE} <= set(versions):
        return finding(lesson, event, "abstain", "incompatible_version", base)
    if not event.usable:
        return finding(lesson, event, "abstain", "event_" + event.status, base)
    attrs = event.attrs
    if attrs["effect"] != "keep_unseen":
        return finding(lesson, event, "inapplicable", "effect", base)
    if attrs["state_scope"] != "call" or attrs["order"] != "input":
        return finding(lesson, event, "abstain", "unknown_frame", base, needs="frame")
    if attrs["uses_position"]:
        return finding(lesson, event, "inapplicable", "key_is_position", base)
    local, doubt = _facts(facts, scope)
    for pair in in_doubt:
        doubt.setdefault(pair, [])
    # ``blocked``: facts that keep a key field from being used. Later results rest on them too.
    unknown, seen, blocked = [], [], []
    steps = _steps(facts, scope, in_doubt) if records else {}
    silenced, excepted, trace = None, False, []         # trace: of the defects that an exception was asked about
    for name in attrs["key_fields"]:
        found = [(k, f["value"]) for k, f in sorted(local.items())
                 if f["subject"] == "field:" + name and f["predicate"] == "namespace"]
        matter = "field:" + name, "namespace"
        used = base + blocked + [k for k, _ in found]
        seen += [k for k, _ in found]
        if len({v for _, v in found}) != 1 or matter in doubt:
            blocked += [k for k, _ in found] + doubt.get(matter, []) if found else []
            unknown.append("fact:namespace:" + name if not found else "conflict:namespace:" + name)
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
        if records:
            value, field, decided = _excepted(steps, [f for f in attrs["key_fields"] if f != name], group)
            trace += used + records + decided
            if value == "true" and supported:
                excepted = True
                continue
            if value != "false":
                silenced = silenced or dict(bindings=bound, reason="exception_unknown" if supported else "exception_held",
                                            needs=f"fact:{BELONGS}{field}:{group}" if supported else "exception:" + records[0])
                continue
        return finding(lesson, event, "predicted_defect", "guard_holds", used + trace, bindings=bound,
                       check={"rows": rows, "observed": observed, "intended": intended,
                              "about": "intent", "source": found[0][0]})
    if silenced:
        return finding(lesson, event, "abstain", consumed=base + blocked + trace, **silenced)
    if unknown:
        return finding(lesson, event, "abstain", "unknown_fact", base + seen + blocked + trace, needs=unknown[0])
    return finding(lesson, event, "inapplicable", "exception" if excepted else "guard_false", base + trace + sorted(
        k for k, f in local.items() if f["subject"][6:] in attrs["key_fields"]))
