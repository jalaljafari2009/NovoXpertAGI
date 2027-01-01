# SPDX-License-Identifier: MIT
"""Keep the teachings of a rule apart, and confirm the rule when two independent ones agree.

A teaching is an original observation with a root of its own (its check), so withdrawing it
revokes that root. It also names the roots of the story or reference it was taught on. Two
lessons in the world journal rest on these roots:

* The rule has one support set per teaching: the check and the origin. It lives while one
  teaching does.
* The confirmation has one support set per pair of independent teachings, with a quorum of
  four: two checks and two origins. A live rule without a live confirmation is provisional.
  That word is stored nowhere, so a withdrawal needs no second step.

Two teachings are independent when their ``--by`` names and their origins differ, at least
one of them comes from a story, and the text of every story is known. ``--by`` is only a
name. Nothing here can prove that two names are two people.

A teaching can also come from another person in a file, see sharing.py. It is stored in the same
form under a root of its own, and two received ones never confirm each other. What this brain
decides from its own teachings and challenges stays as it is, whatever arrives or is taken back.

A package that somebody installed teaches too, but installing it checks nothing. A package and a
received teaching never confirm each other. That takes a person who teaches the rule here.

A record holds at most MAX_SETS support sets, own teachings first. The surplus is left out.
``settle`` runs with every teaching and every withdrawal by command, and then takes in what was
left out before.
"""
from __future__ import annotations

import json
import re

from core.orchestration.composition import (CONFIRMATION, RECEIVED, RULE, confirmed_rules, firm_rules, held_rules,
                                             received_only, stored_rules)
from core.orchestration.world import Key, World, digest
from .origins import held, open_reference, origin_roots, reference_root, revoked
from .signatures import key_digits

TAUGHT = "novoxpert.taught-rule/1"     # The label of a teaching. v3.py names it too and loads this module late.
CHECK = "novoxpert.check/1"
MAX_SETS = 64              # The world journal refuses a record with more.
QUORUM = 4                 # Two checks and two origins.
PACKAGE_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*-[0-9]+")     # For example family-rules-1.


def _lineage(key):
    """A record key without its revision."""
    return json.loads(key)[:4]


def _check_root(key: Key):
    return "check:" + digest(key.text)


def received_root(sender, check, signed=None):
    """The root of a teaching from a file. It is made from the name that the receiver gave.

    signed: the key, if the file was signed. It is a field of its own, so no name can look like it. Whatever
    comes unsigned under the same name has another root and can neither take this one back nor contradict it.
    """
    return RECEIVED + digest([sender, check] if signed is None else [{"name": sender, "signed": signed}, check])


def _root(teaching):
    """The root of one teaching or challenge, beside its origins."""
    if teaching.get("received"):
        return received_root(teaching["by"], teaching["payload"]["check"], teaching["signed"])
    return _check_root(Key(*json.loads(teaching["key"])))


def _rule_records(records, pair, result=None):
    return [r for r in records if r["kind"] == "lesson" and r["payload"].get("compose") == list(pair)
            and result in (None, r["payload"]["result"])]


def content_of(payload):
    """What makes two teachings equal: person, rule and origin. The note and the name of the story do not count."""
    return {k: payload[k] for k in ("schema", "rule", "taught_by", "origin_roots")}


def teachings(world: World, owner, scope, schema, pair=None, on_hold=False) -> list[dict]:
    """The teachings that still count: the check is live, and no origin was withdrawn or is on hold.

    on_hold: with those that wait only because of a hold.
    A teaching from before this module has no root of its own. It counts only while a rule
    cites it, because the earlier ``withdraw --rule`` removed the rule and left the teaching.
    """
    records, dead, out = world.project(owner, scope)["records"], revoked(world, owner, scope), []
    dead |= set() if on_hold else held(world, owner, scope)
    counts = ("supported", "on_hold") if on_hold else ("supported",)
    cited = {k for r in records if "compose" in r["payload"] and r["state"] == "supported"
             for k in r["payload"].get("depends_on", ())}
    for r in records:
        p = r["payload"]
        if (p.get("schema") != schema or r["kind"] != "observation" or r["state"] not in counts
                or (pair is not None and p["rule"][:2] != list(pair))):
            continue
        roots, rooted = p.get("origin_roots"), "origin_roots" in p
        if not rooted:
            if r["key"] not in cited:
                continue
            roots = ([reference_root(p["reference"])] if p.get("story") is None and p.get("reference")
                     else sorted(origin_roots(world, owner, scope, "story", p.get("story")) - dead))
        if set(roots) & dead:
            continue
        out.append({"key": r["key"], "payload": p, "rule": p["rule"], "by": p["taught_by"], "story": p.get("story"),
                    "reference": p.get("reference"), "roots": roots, "rooted": rooted,
                    "received": r["origin"].startswith(RECEIVED), "signed": p.get("signed")})
    return out


def dependent(a, b) -> bool:
    return a["by"] == b["by"] or bool(set(a["roots"]) & set(b["roots"]))


def from_package(teaching) -> bool:
    """``install`` names the package as the teacher and a group of the same package as the reference."""
    by, text = teaching["by"], teaching["reference"]
    return bool(text and PACKAGE_NAME.fullmatch(by) and text.startswith(by + ": "))


def can_confirm(a, b) -> bool:
    """Two teachings of one result that together confirm it. A person taught at least one of them here."""
    return (not dependent(a, b) and all(t["roots"] for t in (a, b))
            and not all(t.get("received") or from_package(t) for t in (a, b))
            and any(t["story"] or t.get("received") and t["roots"][0].startswith("text:") for t in (a, b))
            # A region root holds the story name, so a renamed copy would look independent.
            and not any(root.startswith("region:") for t in (a, b) for root in t["roots"]))


def _put(world, key, kind, scope, payload, by, **origins):
    return world.admit_evidence(key, kind, scope, payload, {"provider": "local-rule", "verifier": by},
                                "supported", **origins).outcome


def _next(world, owner, store, schema, record):
    return Key(owner, store, schema, record, 1 + world.latest(owner, store, store + "/" + record))


def observe(world: World, owner, scope, store, schema, about, payload, roots, by, content_of):
    """Store what one person says on one origin, with a root of its own."""
    if payload["reference"] is not None:
        open_reference(world, owner, scope, payload["reference"])
    payload = dict(payload, origin_roots=sorted(roots))
    key = _next(world, owner, store, schema, digest([*about, payload["origin_roots"]])[:32])
    _put(world, key, "observation", scope, payload, by, root=_check_root(key), content=content_of(payload))


def add(world: World, owner, scope, label, roots):
    """Store one teaching."""
    observe(world, owner, scope, "verifier:" + label["taught_by"], CHECK, [scope, *label["rule"][:2]], label, roots,
            label["taught_by"], content_of)


def observe_received(world: World, owner, scope, schema, sender, rule, teaching, signed=None):
    """Store one teaching from a file, supplied by the sender. Its origins are stored already.

    signed: the key with which the file was signed. It does not belong to the content, so a copy is still found.

    Two different contents for one check of one sender are both kept, and then neither counts.
    """
    content = [list(rule), teaching["origins"], teaching["check"]]
    return world.admit_evidence(
        Key(owner, RECEIVED + sender, CHECK, digest([scope, *content, *([{"signed": signed}] if signed else [])])[:32], 1),
        "observation", scope,
        {"schema": schema, "rule": list(rule), "taught_by": sender, "story": None, "reference": None, "note": None,
         "origin_roots": teaching["origins"], "check": teaching["check"], **({"signed": signed} if signed else {})},
        {"provider": "shared-file", "supplier": sender}, "supported",
        root=received_root(sender, teaching["check"], signed), content=content).outcome


def _support(found) -> dict:
    """{key: roots} with the origins of a teaching or challenge and its check."""
    return {t["key"]: [*t["roots"], _root(t)] for t in found}


def settle_pairs(world: World, owner, scope, schema, field, rule, found):
    """Store the lesson that rests on every independent pair of ``found``, unless it is there."""
    # Pairs among the earliest ones first, so that the sets kept cover each other well.
    pairs = [[found[i]["key"], found[j]["key"]] for j in range(len(found)) for i in range(j)
             if can_confirm(found[i], found[j])][:MAX_SETS]
    now = next((r["payload"]["pairs"] for r in world.project(owner, scope)["records"]
                if r["payload"].get("schema") == schema and r["payload"][field] == list(rule)), [])
    if any(p not in now for p in pairs):
        support = _support(found)
        _put(world, _next(world, owner, "rules", schema, digest([schema, scope, *rule])[:32]), "lesson", scope,
             {"schema": schema, field: list(rule), "pairs": pairs}, found[0]["by"],
             clauses=[support[a] + support[b] for a, b in pairs], quorum=QUORUM)


def _ordered(found, known):
    """Own teachings first. Then in the order of teaching: what the stored rule cites, then the rest."""
    place = {tuple(_lineage(k)): i for i, k in enumerate(known)}
    return sorted(found, key=lambda t: (t["received"], place.get(tuple(_lineage(t["key"])), len(place)), t["key"]))


def settle(world: World, owner, scope, schema, rule):
    """Bring the rule and its confirmation in line with the live teachings. Repeating it changes nothing."""
    pair, result = tuple(rule[:2]), rule[2]
    found = [t for t in teachings(world, owner, scope, schema, pair) if t["rule"] == list(rule)]
    if not found:
        return
    records = world.project(owner, scope)["records"]
    # A rule that another program stored without a label keeps its own record.
    taught = [_lineage(r["key"]) for r in records if r["payload"].get("schema") == schema]
    stored = next((r for r in _rule_records(records, pair, result) if r["state"] == "supported"
                   and any(_lineage(k) in taught for k in r["payload"].get("depends_on", ()))), None)
    known = stored["payload"]["depends_on"] if stored else []
    if len(found) > 1:
        for t in found:
            if not t["rooted"]:          # The same content once more, now with a root of its own.
                key, payload = _next(world, *_lineage(t["key"])), dict(t["payload"], origin_roots=t["roots"])
                _put(world, key, "observation", scope, payload, t["by"], root=_check_root(key),
                     content=content_of(payload))
                t.update(key=key.text, rooted=True)
    found = _ordered(found, known)
    support = _support(found)
    cited = [t["key"] for t in found[:MAX_SETS]]
    if not set(cited) <= set(known):
        store, record = _lineage(stored["key"])[1::2] if stored else (
            "rules", digest([scope, *rule])[:32])
        _put(world, _next(world, owner, store, RULE, record), "lesson", scope,
             {"compose": list(pair), "result": result, "depends_on": cited}, found[0]["by"],
             clauses=[support[k] for k in cited])
    settle_pairs(world, owner, scope, CONFIRMATION, "confirms", rule, found)


def settle_all(world: World, owner, scope, schema):
    for rule in sorted({tuple(t["rule"]) for t in teachings(world, owner, scope, schema)}):
        settle(world, owner, scope, schema, rule)


def _waits(origins):
    """What is missing when a rule rests on nothing from this brain, in one sentence."""
    names = sorted({o["taught_by"] for o in origins})
    return f"received from {' and '.join(filter(None, (', '.join(names[:-1]), names[-1])))}, waits for a check of your own"


def describe(world: World, owner, scope, schema, pair) -> dict:
    """{result: state, origins and the results against it} for every live rule of one pair.

    A result that rests on received teachings only stands behind the results of this brain.
    """
    stored, sure = stored_rules(world, owner, scope).get(tuple(pair), {}), confirmed_rules(world, owner, scope)
    records, found = world.project(owner, scope)["records"], teachings(world, owner, scope, schema, pair)
    confirmed, held = {r for r in stored if (*pair, r) in sure}, held_rules(world, owner, scope).get(tuple(pair), {})
    sure, foreign = firm_rules(world, owner, scope), received_only(world, owner, scope)
    firm, own = {r for r in stored if (*pair, r) in sure} - set(held), {r for r in stored if stored[r] not in foreign}
    origins = {}
    for result in stored:
        known = [k for r in _rule_records(records, pair, result) for k in r["payload"].get("depends_on", ())]
        lineages = [_lineage(k) for k in known]
        origins[result] = [{"story": t["story"], "reference": t["reference"], "taught_by": t["by"],
                            **({"received": True} if t["received"] else {}),
                            **({"signed": key_digits(t["signed"])} if t["signed"] else {})}
                           for t in _ordered(found, known) if t["rule"][2] == result and _lineage(t["key"]) in lineages]
    out = {}
    for result in stored:
        others = [{"result": r, "origins": origins[r], **({"held": True} if r in held else {})}
                  for r in sorted(stored) if r != result]
        # Results of one kind stand against each other. An own one always stands before a received one.
        equal = [o for o in others if (o["result"] in own) == (result in own)]
        view = {"state": "confirmed" if result in confirmed else "provisional", "origins": origins[result]}
        if result in held:
            view["held"] = True
        if own and result not in own:
            view.update(state="contested", contested_by=others)
        elif equal and len(firm) != 1:
            view.update(state="conflict", rivals=equal)
            if len(others) > len(equal):
                view["contested_by"] = [o for o in others if o not in equal]
        elif others:
            view.update(state=view["state"] if result in firm or not equal else "contested", contested_by=others)
        if result not in own:
            view["hint"] = _waits(origins[result])
        out[result] = view
    return out


def withdraw_rule(world: World, owner, scope, schema, pair, by, note, sender=None, unsigned=False) -> list | None:
    """Withdraw every result, confirmation and teaching of one pair. Return the results, or None.

    The teachings go first. If the process stops in between, whatever is left is still shown
    and still found, and the same command finishes the work. What is on hold goes too, so that
    a release does not bring the rule back. sender: only the teachings that came in a file from
    this person. What rests on others stays. unsigned: and of these only what came without a signature.
    """
    records, live = world.project(owner, scope)["records"], teachings(world, owner, scope, schema, pair, on_hold=True)
    lessons = _rule_records(records, pair)
    if sender is not None:
        live, lessons, records = [t for t in live if t["received"] and t["by"] == sender
                                  and not (unsigned and t["signed"])], [], []
    if not lessons and not live and sender is None:
        return None
    sure = [r for r in records if r["payload"].get("schema") == CONFIRMATION
            and r["payload"]["confirms"][:2] == list(pair)]
    for text in [t["key"] for t in live] + [r["key"] for r in (*lessons, *sure)]:
        target = Key(*json.loads(text))
        world.admit(Key(owner, "withdrawal:" + by, "novoxpert.withdrawal/1", digest(text)[:32], 1), "objection",
                    scope, {"withdrawn": text, "withdrawn_by": by, "note": note},
                    {"provider": "person", "verifier": by}, "supported")
        world.withdraw(owner, target.store, target.store + "/" + target.record, target.revision)
    if sender is not None:                            # As after a takeback from this person. Also when nothing is left to withdraw.
        settle_all(world, owner, scope, schema)
    return sorted({(*pair, r["payload"]["result"]) for r in lessons} | {tuple(t["rule"]) for t in live}) or None
