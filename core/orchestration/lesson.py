# SPDX-License-Identifier: MIT
"""Data-only lessons (novoxpert.lesson/2): strict validation and pure application.

``apply`` reads event attributes and scoped facts. It never sees text, spans or scores,
runs no code, and predicts only. A missing fact is unknown, never false.
"""
from __future__ import annotations

from .profile import PROFILE, Event, dedup
from .world import digest

SCHEMA = "novoxpert.lesson/2"
FACT = "novoxpert.fact/1"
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


def apply(lesson, event: Event, facts, scope, versions=("dedup_first/1", PROFILE)):
    """Predict on the recipient's own event. facts: {world key: fact payload}."""
    validate(lesson)
    base = [event.digest, digest(lesson)]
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
    # ``blocked``: facts that keep a key field from being used. Later results rest on them too.
    unknown, seen, blocked = [], [], []
    for name in attrs["key_fields"]:
        found = [(k, f["value"]) for k, f in sorted(local.items())
                 if f["subject"] == "field:" + name and f["predicate"] == "namespace"]
        malformed = doubt.get(("field:" + name, "namespace"), [])
        used = base + blocked + [k for k, _ in found]
        seen += [k for k, _ in found]
        if len({v for _, v in found}) != 1 or malformed:
            blocked += [k for k, _ in found] + malformed if found else []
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
            return finding(lesson, event, "abstain", "unknown_partition", used,
                           needs="fact:partitioned_upstream:" + group)
        used += [k for k, f in local.items() if f in split]
        if ("field:" + group, "partitioned_upstream") in doubt:
            return finding(lesson, event, "abstain", "unknown_partition",
                           used + doubt["field:" + group, "partitioned_upstream"],
                           needs="conflict:partitioned_upstream:" + group)
        if {f["value"] for f in split} != {"no"}:
            return finding(lesson, event, "abstain", "infeasible_probe", used)
        # Every key field the lesson does not vary stays present and constant.
        rows = [dict({f: "same" for f in attrs["key_fields"]}, **{bound[v]: x for v, x in r.items()})
                for r in lesson["check"]["probe"]]
        observed = dedup(attrs, rows)
        intended = dedup(dict(attrs, key_fields=[*attrs["key_fields"], group]), rows)
        if intended != lesson["check"]["expected_kept"] or observed == intended:
            return finding(lesson, event, "abstain", "check_does_not_discriminate", used)
        return finding(lesson, event, "predicted_defect", "guard_holds", used, bindings=bound,
                       check={"rows": rows, "observed": observed, "intended": intended,
                              "about": "intent", "source": found[0][0]})
    if unknown:
        return finding(lesson, event, "abstain", "unknown_fact", base + seen + blocked, needs=unknown[0])
    return finding(lesson, event, "inapplicable", "guard_false", base + sorted(
        k for k, f in local.items() if f["subject"][6:] in attrs["key_fields"]))
