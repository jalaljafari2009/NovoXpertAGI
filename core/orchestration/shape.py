# SPDX-License-Identifier: MIT
"""Has a stored record the form that the commands can read?

The journal stores any payload and does not judge what it means. Whoever stores a relation, a
rule or an origin asks here first, and whoever reads one asks again, because another program may
have stored it. The index asks too. A record with a wrong shape supports nothing, and ``misshapen``
names it, so that the owner can withdraw it.

Supporting nothing is the safe side for a relation. For a doubt it is the other side. So a damaged
challenge or refutation that still says which rule it means goes on holding this rule, see
``damaged_doubts``, until the owner withdraws it.

Only fields that some command reads are checked. Another program may add fields of its own.
"""
from __future__ import annotations

import json

LONGEST, LONGEST_KEY = 500, 5000


def _word(value):
    return type(value) is str and 0 < len(value) <= LONGEST


def _maybe(check):
    return lambda value: value is None or check(value)


def _words(count):
    return lambda value: type(value) is list and len(value) == count and all(map(_word, value))


def _any_words(value):
    return type(value) is list and all(map(_word, value))


def _flag(value):
    return type(value) is bool


def _number(value):
    return type(value) is int


def key_parts(value):
    """The five parts of the text of a key, or None."""
    if type(value) is not str or len(value) > LONGEST_KEY:
        return None
    try:
        parts = json.loads(value)
    except (ValueError, RecursionError):
        return None
    good = type(parts) is list and len(parts) == 5 and all(type(p) is str for p in parts[:4]) and type(parts[4]) is int
    return parts if good else None


def _key(value):
    return key_parts(value) is not None


def _keys(value):
    return type(value) is list and all(map(_key, value))


def _pairs(value):
    return type(value) is list and all(_keys(pair) and len(pair) == 2 for pair in value)


def _event(value):
    lists = ("assertions", "support", "open_fields")
    return (type(value) is dict and all(_word(value.get(f)) for f in ("status", "reason", "region", "route"))
            and set(value) <= {"schema", "profile", "status", "reason", "region", "route", "reader", "reading", "attrs",
                               "roles", "supplied", *lists}
            and all(type(value.get(f, [])) is list for f in lists))


_TAUGHT = {"story": _maybe(_word), "reference": _maybe(_word), "note": _maybe(_word)}
# schema: (needed fields, fields that may be missing)
SCHEMAS = {
    "novoxpert.origin/1": ({"kind": _word, "name": _maybe(_word), "root": _word}, {}),
    "novoxpert.taught-rule/1": ({"rule": _words(3), "taught_by": _word}, {
        **_TAUGHT, "origin_roots": _any_words, "check": _word}),
    "novoxpert.rule-challenge/1": ({"refutes": _words(3), "challenged_by": _word, "origin_roots": _any_words, **_TAUGHT}, {}),
    "novoxpert.rule-confirmation/1": ({"confirms": _words(3), "pairs": _pairs}, {}),
    "novoxpert.rule-refutation/1": ({"refutes": _words(3), "pairs": _pairs}, {}),
    "novoxpert.share/1": ({"as": _word, "identity": _any_words, "rule": _words(3), "check": _word, "count": _number,
                           "taken_back": _flag}, {}),
    "novoxpert.admission/1": ({"reading": _word, "event": _event}, {}),
}
# The other schemas of this project. Their own modules check them, and the commands on the graph do not read them.
OTHERS = {"novoxpert.pursuit/1", "novoxpert.lesson/1", "novoxpert.lesson/2", "novoxpert.fact/1", "novoxpert.event/2"}
# Forms without a schema: the fields that show the form, all that it needs, and what may be missing.
_LINK = {"head": _word, "relation": _word, "tail": _word}
FORMS = (
    (("head", "tail"), {**_LINK, "source": _word}, {"region_digest": _maybe(_word)}),
    (("compose",), {"compose": _words(2), "result": _word}, {"depends_on": _maybe(_keys)}),
    (("confirmed",), {"confirmed": _key}, {"confirmed_by": _word}),
    (("withdrawn",), {"withdrawn": _key, "withdrawn_by": _word}, {}),
    (("withdrawn_origin",), {"withdrawn_origin": _word, "withdrawn_by": _word}, {}),
)


def _named(value):
    return type(value) is list and all(type(v) is str and len(v) <= LONGEST_KEY for v in value)


# Read from every record, whatever wrote it.
COMMON = {"origin_roots": _any_words, "depends_on": _maybe(_named), "source": _maybe(_word), "story": _maybe(_word),
          "reference": _maybe(_word), "admission": _maybe(_word)}


_SHOWN = {field: form for form in FORMS for field in form[0]}
_NOTHING = {}


def is_rule(value) -> bool:
    """Three words. Another program may use a field ``rule`` for something else."""
    return _words(3)(value)


def fault(payload) -> str | None:
    """What is wrong with the shape of one payload, in a few words, or None."""
    if type(payload) is not dict:
        return "the payload is not an object"
    schema, wanted = payload.get("schema"), [(_NOTHING, COMMON)]
    if "schema" in payload and not _word(schema):
        return "the name of the schema has a wrong form"
    if schema in SCHEMAS:
        wanted.append(SCHEMAS[schema])
    elif schema is not None and schema.startswith("novoxpert.") and schema not in OTHERS:
        return "the schema is not known, perhaps a newer version wrote it"
    if schema not in OTHERS:
        wanted += {form[0]: form[1:] for f in payload if (form := _SHOWN.get(f))}.values()
    for needed, may in wanted:
        for field, good in needed.items():
            if field not in payload:
                return f"{field} is missing"
            if not good(payload[field]):
                return f"{field} has a wrong form"
        for field in payload.keys() & may.keys():
            if not may[field](payload[field]):
                return f"{field} has a wrong form"
    return None


DOUBTS = {"novoxpert.rule-challenge/1": "observation", "novoxpert.rule-refutation/1": "lesson"}    # schema: kind


def doubted(payload) -> list | None:
    """The rule that a challenge or a refutation speaks against, if that can be read, whatever else is wrong with it."""
    if type(payload) is not dict or type(payload.get("schema")) is not str or payload["schema"] not in DOUBTS:
        return None
    return payload["refutes"] if is_rule(payload.get("refutes")) else None


def doubt_origins(payload) -> list:
    """The origins that a damaged doubt names. It falls with them, as a sound one does."""
    return payload["origin_roots"] if doubted(payload) and _any_words(payload.get("origin_roots")) else []


class WrongShape(ValueError):
    """Nothing was stored. ``reason`` is for the caller of a command."""
    reason = "wrong_shape"


def checked(payload):
    """The payload, if it has the right shape."""
    problem = fault(payload)
    if problem:
        raise WrongShape(problem)
    return payload


def records(world, owner, scope) -> list[dict]:
    """The live records of one scope that the commands can read."""
    view = world.project(owner, scope)
    if "readable" not in view:                                # ``install`` keeps one view for many readers.
        view["readable"] = [r for r in view["records"] if fault(r["payload"]) is None]
    return view["readable"]


def damaged_doubts(world, owner, scope, schema) -> list[dict]:
    """The live challenges or refutations of a wrong shape that still name their rule."""
    return [r for r in world.project(owner, scope)["records"]
            if r["kind"] == DOUBTS[schema] and r["state"] == "supported" and doubted(r["payload"])
            and r["payload"]["schema"] == schema and fault(r["payload"])]


def misshapen(world, owner, scope) -> list[dict]:
    """The other live records, with everything that the owner needs to withdraw them."""
    return [{"key": r["key"], "record": json.loads(r["key"])[3], "store": r["origin"], "revision": r["revision"],
             "supplied_by": world.provenance(r["key"]).get("supplier") or "local owner", "problem": problem,
             **({"doubts": doubted(r["payload"])} if doubted(r["payload"]) else {})}
            for r in world.project(owner, scope)["records"] if (problem := fault(r["payload"]))]
