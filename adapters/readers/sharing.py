# SPDX-License-Identifier: MIT
"""Pass one rule to another person in a file, receive one, and take it back.

The file ``novoxpert.shared-rule/1`` holds the rule, a number for each teaching (its check) and
the digests of the origins behind it. It holds no text, no name of a story or a teacher, no
note, no path and no verdict of the sender. Its bytes are canonical JSON with a digest. That
finds a change by accident. It is no signature, and a name in it proves nothing.

A received teaching is stored like a teaching of this brain, with the person who sent it as
the supplier. Independence, states, withdrawals and copies on hold are therefore decided by
the modules that decide them anyway. Three things differ:

* Its root is made here, from the name that the receiver gave and the check in the file.
  A takeback under one name therefore reaches only what came under that name.
* Its content is the rule, the origins and the check, not the sender. When somebody passes a
  teaching on, both copies are equal, and a takeback of one puts the other one on hold.
* It is recognized as received, see ``received_only`` in composition.py. It adds an answer
  where the evidence of this brain gives none, and it never changes one that it does give.
"""
from __future__ import annotations

import json
import re
from secrets import token_hex

from core.orchestration.exchange import preview
from core.orchestration.shape import checked, records as records_of
from core.orchestration.world import Key, World, canonical, digest
from .challenges import rule_views
from .origins import ORIGIN, STORE as ORIGINS, bind_origins
from .teachings import CHECK, MAX_SETS, observe_received, received_root, settle, teachings

FORMAT = "novoxpert.shared-rule/1"
SHARE = "novoxpert.share/1"          # What this brain remembers about a teaching that it shared.
STORE = "shared"
MAX_BYTES = 64 * 1024
MAX_ORIGINS = 16                     # Of one teaching.
_BASE = {"schema", "kind", "publisher", "scope", "rule", "digest"}
FIELDS = {"lesson": _BASE | {"teachings"}, "withdrawal": _BASE | {"checks"}}
_TEACHING = {"check", "origins"}
_CHECK = re.compile(r"[0-9a-f]{32}")
_ORIGIN = re.compile(r"(text|reference):[0-9a-f]{64}")


# The file ------------------------------------------------------------------------
def pack(body) -> bytes:
    """The exact bytes of the file."""
    return preview(dict(body, digest=digest(body)))


def _word(value, limit=100):
    return isinstance(value, str) and value == value.strip() and 0 < len(value) <= limit


def _names(value, pattern, limit):
    """A sorted list of different names of one form."""
    return (type(value) is list and 0 < len(value) <= limit and all(
        isinstance(v, str) and pattern.fullmatch(v) for v in value) and value == sorted(set(value)))


def _well_formed(record):
    rule = record["rule"]
    if not (_word(record["publisher"]) and _word(record["scope"], 200) and type(rule) is list and len(rule) == 3
            and all(_word(w) and "/" not in w for w in rule)):
        return False
    if record["kind"] == "withdrawal":
        return _names(record["checks"], _CHECK, MAX_BYTES)
    found = record["teachings"]
    return (type(found) is list and 0 < len(found) <= MAX_SETS
            and all(type(t) is dict and set(t) == _TEACHING and _names(t["origins"], _ORIGIN, MAX_ORIGINS)
                    for t in found) and _names([t["check"] for t in found], _CHECK, MAX_SETS))


def unpack(raw: bytes, sender, scope):
    """(record, None), or (None, reason). A refusal repeats nothing from the file."""
    if len(raw) > MAX_BYTES:
        return None, "file_too_large"
    try:
        text = raw.decode("utf-8-sig").strip()
        record = json.loads(text)
        if type(record) is not dict:
            return None, "not_a_shared_rule"
        if record.get("schema") != FORMAT:
            return None, "unknown_format"
        # Any other spelling of the same content is a change too, for example a field given twice.
        body = {k: v for k, v in record.items() if k != "digest"}
        if canonical(record) != text or record.get("digest") != digest(body):
            return None, "changed_file"
    except (ValueError, RecursionError):
        return None, "not_a_shared_rule"
    kind = record.get("kind")
    inner = record["teachings"] if type(record.get("teachings")) is list else []
    if (not isinstance(kind, str) or set(record) != FIELDS.get(kind)
            or any(type(t) is dict and set(t) - _TEACHING for t in inner)):
        return None, "unknown_field"
    if not _well_formed(record):
        return None, "malformed_file"
    if record["publisher"] != sender:
        return None, "other_sender"
    return (None, "other_scope") if record["scope"] != scope else (record, None)


# Sharing -------------------------------------------------------------------------
def _shared(world: World, owner, scope):
    return [r["payload"] for r in records_of(world, owner, scope) if r["payload"].get("schema") == SHARE]


def _identity(teaching):
    """What a check stands for: a teaching of this brain, or the check of a teaching that was received."""
    return ["check", teaching["payload"]["check"]] if teaching["received"] else [
        "teaching", *json.loads(teaching["key"])[1:4:2]]


def _remember(world, owner, scope, name, identity, rule, count, check):
    """Store the number before anybody sees it, so that a takeback can always name it."""
    key = Key(owner, STORE, SHARE, digest([name, identity, count])[:32], 1)
    world.admit(key, "decision", scope, checked({
        "schema": SHARE, "as": name, "identity": identity, "rule": list(rule), "check": check, "count": count,
        "taken_back": False}), {"provider": "local-share"}, "proposed")


def share(world: World, owner, scope, schema, rule, name):
    """(content of a lesson file, None), or (None, reason)."""
    view = rule_views(world, owner, scope, schema, rule[:2]).get(rule[2])
    if view is None:
        return None, "not_found"
    if view.get("held"):
        return None, "rule_under_doubt"
    if view["state"] in ("conflict", "contested"):
        return None, "rule_in_conflict"
    found = [t for t in teachings(world, owner, scope, schema, rule[:2]) if t["rule"] == list(rule)]
    earlier, chosen = [p for p in _shared(world, owner, scope) if p["as"] == name], []
    for t in sorted(found, key=lambda t: t["received"]):
        # Without all its origins a teaching would look more independent than it is.
        identity, usable = _identity(t), _names(sorted(t["roots"]), _ORIGIN, MAX_ORIGINS)
        same = [p for p in earlier if p["identity"] == identity]
        if not usable or t["received"] and any(p["taken_back"] for p in same):
            continue                 # A received number belongs to somebody else, so there is no new one for it.
        if identity not in [i for i, _ in chosen] and len(chosen) < MAX_SETS:
            chosen.append((identity, sorted(t["roots"])))
            if all(p["taken_back"] for p in same):
                _remember(world, owner, scope, name, identity, rule, len(same),
                          t["payload"]["check"] if t["received"] else token_hex(16))
    if not chosen:
        return None, "nothing_to_share"
    # Read again: another process may have been faster, and then its numbers count.
    checks = {canonical(p["identity"]): p["check"] for p in _shared(world, owner, scope)
              if p["as"] == name and not p["taken_back"]}
    return {"schema": FORMAT, "kind": "lesson", "publisher": name, "scope": scope, "rule": list(rule),
            "teachings": sorted(({"check": checks[canonical(i)], "origins": roots} for i, roots in chosen),
                                key=lambda t: t["check"])}, None


def take_back(world: World, owner, scope, rule, name):
    """(content of a withdrawal file, None), or (None, reason). It names everything ever shared of this rule."""
    mine = [p for p in _shared(world, owner, scope) if p["as"] == name and p["rule"] == list(rule)]
    if not mine:
        return None, "never_shared"
    for p in mine:
        if not p["taken_back"]:
            world.admit(Key(owner, STORE, SHARE, digest([name, p["identity"], p["count"]])[:32], 2), "decision", scope,
                        dict(p, taken_back=True), {"provider": "local-share"}, "proposed")
    return {"schema": FORMAT, "kind": "withdrawal", "publisher": name, "scope": scope, "rule": list(rule),
            "checks": sorted({p["check"] for p in mine})}, None


def to_take_back(world: World, owner, scope, schema) -> list[dict]:
    """The rules that were shared from here and rest on a teaching that no longer counts here."""
    mine = [p for p in _shared(world, owner, scope) if not p["taken_back"]]
    live = [_identity(t) for t in teachings(world, owner, scope, schema)] if mine else []
    return [{"rule": list(rule), "as": name} for *rule, name in sorted(
        {(*p["rule"], p["as"]) for p in mine if p["identity"] not in live})]


# Receiving -----------------------------------------------------------------------
def _store(world, owner, scope, schema, sender, rule, teaching):
    for root in teaching["origins"]:
        # The name of the story or reference is not in the file. Here it is only a digest.
        world.admit_evidence(
            Key(owner, ORIGINS + ":" + sender, ORIGIN, digest([scope, root])[:32], 1), "observation", scope,
            checked({"schema": ORIGIN, "kind": "story" if root.startswith("text:") else "reference", "name": None, "root": root}),
            {"provider": "shared-file", "supplier": sender}, "supported", root=root, content=root)
    return observe_received(world, owner, scope, schema, sender, rule, teaching)


def _standing(world, owner, scope, sender, lessons) -> dict:
    """{check: what became of it} after everything is stored."""
    state, out = world.evidence(owner, scope), {}
    for teaching, outcome in lessons:
        own = received_root(sender, teaching["check"])
        roots = {own, *teaching["origins"]}
        out[teaching["check"]] = (
            "withdrawn" if own in state["revoked"] else "contradicts_another_file" if own in state["disputed"] else
            "source_withdrawn" if roots & set(state["revoked"]) else "on_hold" if roots & set(state["held"]) else
            "already_here" if outcome == "already_seen" else "new")
    return out


def receive(world: World, owner, scope, schema, record, sender) -> dict:
    """Store what one checked file says. Repeating it changes nothing and finishes an interrupted call."""
    rule = record["rule"]

    def views():
        found = rule_views(world, owner, scope, schema, rule[:2])
        return [found[result] for result in sorted(found)]
    bind_origins(world, owner, scope, schema)
    before = views()
    if record["kind"] == "lesson":
        # A number that this brain gave out itself has come back in a circle. It says nothing new.
        mine = {p["check"] for p in _shared(world, owner, scope) if p["identity"][0] == "teaching"}
        lessons = [(t, _store(world, owner, scope, schema, sender, rule, t))
                   for t in record["teachings"] if t["check"] not in mine]
        settle(world, owner, scope, schema, rule)
        each = {t["check"]: "your_own" for t in record["teachings"]}
        each.update(_standing(world, owner, scope, sender, lessons))
    else:
        each = {check: "withdrawn" if world.revoke_root(
            owner, scope, received_root(sender, check), by=sender).keys else "not_here_yet" for check in record["checks"]}
        settle(world, owner, scope, schema, rule)
    counts = {word: list(each.values()).count(word) for word in sorted(set(each.values()))}
    out = {"kind": record["kind"], "from": sender, "rule": rule, "digest": record["digest"], "teachings": counts,
           "before": before, "after": views()}
    waiting = to_take_back(world, owner, scope, schema)
    return dict(out, takeback_to_send=waiting) if waiting else out
