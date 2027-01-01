# SPDX-License-Identifier: MIT
"""Pass one rule to another person in a file, receive one, and take it back.

The file ``novoxpert.shared-rule/1`` holds the rule, a number for each teaching (its check) and
the digests of the origins behind it. It holds no text, no name of a story or a teacher, no
note, no path and no verdict of the sender. Its bytes are canonical JSON with a digest. That
finds a change by accident. It is no signature, and a name in it proves nothing. A signature lies in a
file of its own beside it, see signatures.py.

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

from core.orchestration.composition import RECEIVED
from core.orchestration.exchange import preview
from core.orchestration.world import Key, World, WorldError, canonical, digest
from .challenges import rule_views
from .origins import ORIGIN, STORE as ORIGINS, bind_origins
from .signatures import one_name, shown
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
def _notes(world: World, owner, scope):
    """(key, note) for every number that went out from here."""
    return [(Key(*json.loads(r["key"])), r["payload"]) for r in world.project(owner, scope)["records"]
            if r["payload"].get("schema") == SHARE]


def _shared(world: World, owner, scope):
    return [note for _, note in _notes(world, owner, scope)]


def names(world: World, owner, scope) -> set:
    """The names under which something went out from here."""
    return {p["as"] for p in _shared(world, owner, scope)}


def _identity(teaching):
    """Whose number it is: that of a teaching of this brain, or the check of a teaching that was received."""
    return ["check", teaching["payload"]["check"]] if teaching["received"] else [
        "teaching", *json.loads(teaching["key"])[1:4:2]]


def _fits(note, teaching):
    """Whether the number went out for exactly this teaching. Before T56 a note did not hold the origins."""
    origins = sorted(teaching["roots"])
    return note["rule"] == teaching["rule"] and note.get("origins", origins) == origins


def _remember(world, owner, scope, name, identity, teaching, count):
    """Store the number before anybody sees it, so that a takeback can always name it."""
    key = Key(owner, STORE, SHARE, digest([name, identity, count, scope])[:32], 1)
    check = teaching["payload"]["check"] if teaching["received"] else token_hex(16)
    world.admit(key, "decision", scope, {
        "schema": SHARE, "as": name, "identity": identity, "rule": teaching["rule"], "origins": sorted(teaching["roots"]),
        "check": check, "count": count, "taken_back": False}, {"provider": "local-share"}, "proposed")


def _number(world, owner, scope, name, teaching, notes):
    """The number of one teaching under one name, or None. A teaching that was changed here gets a new one."""
    identity, before = _identity(teaching), -1
    while True:
        same = [p for p in notes if p["as"] == name and p["identity"] == identity]
        if len(same) == before:
            raise WorldError("The number was not stored")        # Never give out one that no takeback can name.
        for p in same:
            if _fits(p, teaching) and not p["taken_back"]:
                return p["check"]
        if same and teaching["received"]:
            return None                  # It belongs to somebody else, so there is no new one for it.
        _remember(world, owner, scope, name, identity, teaching, len(same))
        before = len(same)
        notes = _shared(world, owner, scope)     # Another process may have been faster, and then its number counts.


def used_for(world: World, owner, scope, schema, rule, name) -> list[dict]:
    """What a number behind this rule stands for, if that is more than one teaching. Otherwise nothing.

    Whoever receives two teachings under one number from one name counts neither. So this looks at
    the teachings that were received, from anybody, and at what already went out under the name.
    """
    received = [t for t in teachings(world, owner, scope, schema) if t["received"]]
    out, notes = [], [p for p in _shared(world, owner, scope) if p["as"] == name]
    for check in sorted({t["payload"]["check"] for t in received if t["rule"] == list(rule)}):
        here, gone = {}, [p for p in notes if p["identity"] == ["check", check]]
        for t in received:
            if t["payload"]["check"] == check:
                here.setdefault(canonical([t["rule"], sorted(t["roots"])]), []).append(t)
        if len(here) > 1 or not all(_fits(p, same[0]) for p in gone for same in here.values()):
            out += [{"check": check, "rule": same[0]["rule"], "from": sorted(t["by"] for t in same),
                     **({"signed": True} if any(t["signed"] for t in same) else {})}
                    for _, same in sorted(here.items())]
            out += [{"check": check, "rule": p["rule"], "passed_on_as": name} for p in gone]
    return out


def share(world: World, owner, scope, schema, rule, name):
    """(content of a lesson file, None), or (None, reason)."""
    view = rule_views(world, owner, scope, schema, rule[:2]).get(rule[2])
    if view is None:
        return None, "not_found"
    if view.get("held"):
        return None, "rule_under_doubt"
    if view["state"] in ("conflict", "contested"):
        return None, "rule_in_conflict"
    if used_for(world, owner, scope, schema, rule, name):
        return None, "number_used_twice"
    found = [t for t in teachings(world, owner, scope, schema, rule[:2]) if t["rule"] == list(rule)]
    notes, chosen = _shared(world, owner, scope), {}
    for t in sorted(found, key=lambda t: t["received"]):
        # Without all its origins a teaching would look more independent than it is.
        if len(chosen) < MAX_SETS and _names(sorted(t["roots"]), _ORIGIN, MAX_ORIGINS):
            check = _number(world, owner, scope, name, t, notes)
            if check is not None:
                chosen.setdefault(check, sorted(t["roots"]))
    if not chosen:
        return None, "nothing_to_share"
    return {"schema": FORMAT, "kind": "lesson", "publisher": name, "scope": scope, "rule": list(rule),
            "teachings": [{"check": check, "origins": roots} for check, roots in sorted(chosen.items())]}, None


def _perhaps(world, owner, scope, notes):
    """{number: the other rules that may have gone out under it}, for the notes from before T56.

    Such a note holds only the rule that went out first. The others are those that the same
    teaching stood for later, and those that came from anybody under the same number.
    """
    old, stood_for = [p for p in notes if "origins" not in p], {}
    for r in world.originals(owner, scope) if old else ():
        if "rule" in r["payload"] and "taught_by" in r["payload"]:
            *_, store, _, _, revision = json.loads(r["key"])
            received = store.startswith(RECEIVED)
            identity = canonical(_identity(dict(r, received=received)))
            stood_for.setdefault(identity, []).append((0 if received else revision, r["payload"]["rule"]))
    out = {}
    for p in old:
        rules = stood_for.get(canonical(p["identity"]), ())
        first = min((revision for revision, rule in rules if rule == p["rule"]), default=0)
        out[p["check"]] = sorted({tuple(rule) for revision, rule in rules if revision >= first} - {tuple(p["rule"])})
    return {check: [list(rule) for rule in rules] for check, rules in out.items()}


def take_back(world: World, owner, scope, rule, name):
    """(content of a withdrawal file, None, the other rules that end with it), or (None, reason, []).

    It names every number that ever went out for this rule. Only a number from before T56 can end another rule too.
    """
    notes, rule = [(key, p) for key, p in _notes(world, owner, scope) if p["as"] == name], list(rule)
    perhaps = _perhaps(world, owner, scope, [p for _, p in notes])
    mine = [(key, p) for key, p in notes if rule in [p["rule"], *perhaps.get(p["check"], ())]]
    if not mine:
        return None, "never_shared", []
    for key, p in mine:
        if not p["taken_back"]:
            world.admit(Key(owner, key.store, key.schema, key.record, 2), "decision", scope,
                        dict(p, taken_back=True), {"provider": "local-share"}, "proposed")
    also = {tuple(r) for _, p in mine for r in (p["rule"], *perhaps.get(p["check"], ()))} - {tuple(rule)}
    return {"schema": FORMAT, "kind": "withdrawal", "publisher": name, "scope": scope, "rule": rule,
            "checks": sorted({p["check"] for _, p in mine})}, None, [list(r) for r in sorted(also)]


def to_take_back(world: World, owner, scope, schema) -> list[dict]:
    """The rules that went out from here and rest on a teaching that no longer counts here.

    only_if_shared: a version from before T56 did not note whether this one went out. also_taken_back:
    the other rules under the same number, which end with it.
    """
    notes, out = [p for p in _shared(world, owner, scope) if not p["taken_back"]], {}
    live = teachings(world, owner, scope, schema) if notes else []
    perhaps = _perhaps(world, owner, scope, notes)
    for p in notes:
        here, others = [t for t in live if _identity(t) == p["identity"]], perhaps.get(p["check"], [])
        for rule in (p["rule"], *others):
            noted = rule == p["rule"]
            if not any(_fits(p, t) if noted else t["rule"] == rule for t in here):
                view = out.setdefault((*rule, p["as"]), {"certain": False, "also": set()})
                view["certain"] |= noted
                view["also"] |= {tuple(r) for r in (p["rule"], *others)} - {tuple(rule)}
    return [{"rule": list(rule), "as": name, **({} if view["certain"] else {"only_if_shared": True}),
             **({"also_taken_back": [list(r) for r in sorted(view["also"])]} if view["also"] else {})}
            for (*rule, name), view in sorted(out.items(), key=lambda item: item[0])]


# Receiving -----------------------------------------------------------------------
def _store(world, owner, scope, schema, sender, rule, teaching, signed):
    for root in teaching["origins"]:
        # The name of the story or reference is not in the file. Here it is only a digest.
        world.admit_evidence(
            Key(owner, ORIGINS + ":" + sender, ORIGIN, digest([scope, root])[:32], 1), "observation", scope,
            {"schema": ORIGIN, "kind": "story" if root.startswith("text:") else "reference", "name": None, "root": root},
            {"provider": "shared-file", "supplier": sender}, "supported", root=root, content=root)
    return observe_received(world, owner, scope, schema, sender, rule, teaching, signed)


def _standing(world, owner, scope, sender, lessons, signed) -> dict:
    """{check: what became of it} after everything is stored."""
    state, out = world.evidence(owner, scope), {}
    for teaching, outcome in lessons:
        own = received_root(sender, teaching["check"], signed)
        roots = {own, *teaching["origins"]}
        out[teaching["check"]] = (
            "withdrawn" if own in state["revoked"] else "contradicts_another_file" if own in state["disputed"] else
            "source_withdrawn" if roots & set(state["revoked"]) else "on_hold" if roots & set(state["held"]) else
            "already_here" if outcome == "already_seen" else "new")
    return out


def unsigned_from(world: World, owner, scope, schema, name, same=one_name) -> list[dict]:
    """Every teaching that came unsigned under this name, also those that no longer count. same: which names are taken together."""
    live = {t["key"] for t in teachings(world, owner, scope, schema)}
    found = {r["key"]: r["payload"] for r in world.originals(owner, scope) if json.loads(r["key"])[1].startswith(RECEIVED)}
    return [{"rule": p["rule"], "from": p["taught_by"], "check": p["check"], "counts": key in live}
            for key, p in sorted(found.items()) if "signed" not in p and same(p["taught_by"]) == same(name)]


def _take_out(world, owner, scope, schema, sender, check, signed) -> str:
    """A takeback ends what came under this name. A signed one also ends what came unsigned, and never the other way."""
    roots = {(sender, received_root(sender, check, signed))}
    if signed:
        roots |= {(who, received_root(who, check)) for who in {sender, *(
            t["from"] for t in unsigned_from(world, owner, scope, schema, sender))}}
    done = [world.revoke_root(owner, scope, root, by=who).keys for who, root in sorted(roots)]
    return "withdrawn" if any(done) else "not_here_yet"


def receive(world: World, owner, scope, schema, record, sender, signed=None) -> dict:
    """Store what one checked file says. Repeating it changes nothing and finishes an interrupted call.

    signed: the key that signed it, if signatures.py has checked that. ``sender`` is then the name with this key.
    """
    rule = record["rule"]

    def views():
        found = rule_views(world, owner, scope, schema, rule[:2])
        return [found[result] for result in sorted(found)]

    def signed_by_others():
        return {t["key"]: t for t in teachings(world, owner, scope, schema, rule[:2]) if t["signed"] not in (None, signed)}
    bind_origins(world, owner, scope, schema)
    before, at_risk = views(), signed_by_others()
    if record["kind"] == "lesson":
        # A number that this brain gave out itself has come back in a circle. It says nothing new.
        mine = {p["check"] for p in _shared(world, owner, scope) if p["identity"][0] == "teaching"}
        lessons = [(t, _store(world, owner, scope, schema, sender, rule, t, signed))
                   for t in record["teachings"] if t["check"] not in mine]
        settle(world, owner, scope, schema, rule)
        each = {t["check"]: "your_own" for t in record["teachings"]}
        each.update(_standing(world, owner, scope, sender, lessons, signed))
    else:
        each = {check: _take_out(world, owner, scope, schema, sender, check, signed) for check in record["checks"]}
        settle(world, owner, scope, schema, rule)
    counts = {word: list(each.values()).count(word) for word in sorted(set(each.values()))}
    out = {"kind": record["kind"], "from": sender, "rule": rule, "digest": record["digest"], "teachings": counts,
           "before": before, "after": views()}
    still, left = signed_by_others(), {v["rule"][2] for v in out["after"]}
    stopped = {(t["by"], t["rule"][2] not in left) for key, t in at_risk.items() if key not in still}
    if stopped:                              # An equal copy fell, see "Copies on hold" in evidence-and-flow.md.
        out["warning"] = " ".join(
            f"This stops a rule signed by {shown(who)}." if gone else f"This puts a teaching signed by {shown(who)} on hold."
            for who, gone in sorted(stopped)) + (
            " A copy with the same content was taken back under another name, and the signature does not prevent that.")
    waiting = to_take_back(world, owner, scope, schema)
    return dict(out, takeback_to_send=waiting) if waiting else out
