# SPDX-License-Identifier: MIT
"""Bind stored relations, confirmations and taught rules to the text they came from.

The commands call a story by a name, and a name says nothing about independence. Here the
text is the origin. Two stories with the same text, apart from white space, have one origin
whatever they are called. Each confirmed relation, each confirmation, and each rule taught on
a story is bound to that origin in the world journal, so withdrawing the story stops all of
them, together with every renamed copy. A rule taught from a general reference is bound to
that reference in the same way.

``bind_origins`` looks at what is stored and binds whatever is still open. It can be repeated
and it also finishes an interrupted command and a journal from before this module.

A program that receives a story from somebody else stores it with ``admit_story``, under the
origin that it assigns. If the text equals that of a withdrawn story, the world journal puts the
copy on hold, and ``holds`` names it with the cause.

It cannot recognize a reworded copy. A relation that was stored before text digests were kept
falls back to its region digest, which includes the story name.
"""
from __future__ import annotations

import json

from core.orchestration.shape import checked, fault, records as records_of
from core.orchestration.world import Key, World, digest
from .world_bridge import graph, text_digest

ORIGIN = "novoxpert.origin/1"
STORE = "origins"


def reference_root(text):
    return "reference:" + digest(" ".join(text.split()))


def root_of(world, record):
    """The origin of one relation record: the one it is bound to, or its text, or its region."""
    bound = world.bound_to(record["key"])
    if len(bound) == 1 and len(bound[0]) == 1:
        return bound[0][0]
    known = world.provenance(record["key"], to_bind=True).get("text_digest")
    if known:
        return "text:" + known
    region = record["payload"].get("region_digest")
    return "region:" + region if region else None


def _origins(world, owner, scope, received=False):
    """The names under which origins were opened here. received: with those of other participants."""
    return [r for r in records_of(world, owner, scope) if r["payload"].get("schema") == ORIGIN
            and (r["origin"] == STORE or received)]


def _open_origin(world, owner, scope, root, name, kind):
    key = Key(owner, STORE, ORIGIN, digest([scope, root, name])[:32], 1)
    world.admit_evidence(key, "observation", scope, checked({"schema": ORIGIN, "kind": kind, "name": name, "root": root}),
                         {"provider": "local-provenance"}, "supported", root=root, content=root)
    return key.text


def admit_story(world: World, owner, scope, name, text, *, root, supplier, task="kinship_text", revision=1):
    """Store a story that a participant sent. Return its key and the outcome.

    The local program assigns the root and has checked who the supplier is. Bind the relations
    of the story with ``upstream=[key]``. The text itself is not stored, only its digest.
    Raises ``WrongShape`` and stores nothing if the name is none.
    Another text under the same name is ``disputed``. The right one ends that with the next revision.
    """
    key = Key(owner, STORE + ":" + supplier, ORIGIN, digest([scope, root, name])[:32], revision)
    return key, world.admit_evidence(
        key, "observation", scope, checked({"schema": ORIGIN, "kind": "story", "name": name, "root": root}),
        {"provider": "local-provenance", "supplier": supplier}, "supported", root=root,
        content="text:" + text_digest(task, text)).outcome


def story_roots(world: World, owner, scope, story) -> set:
    """The origins stored under one story name."""
    return {root for r, _ in graph(world, owner, scope) if r["payload"].get("source") == story
            and (root := root_of(world, r))}


def origin_roots(world: World, owner, scope, kind, name) -> set:
    """The roots that were opened under one story or reference name."""
    return {o["payload"]["root"] for o in _origins(world, owner, scope)
            if (o["payload"]["kind"], o["payload"]["name"]) == (kind, name)}


def same_text(world: World, owner, scope, story) -> dict:
    """{"same_text": the other names of this text and one sentence for a person}, or nothing if there is no other name.

    Also nothing once the text is withdrawn, because then it does not count at all.
    """
    told = {(p["source"], p.get("region_digest")): r["key"] for r, _ in graph(world, owner, scope)
            if (p := r["payload"]).get("source")}
    texts = {}
    for (name, _), key in told.items():
        texts.setdefault(name, set()).add(world.provenance(key, to_bind=True).get("text_digest"))
    own = {text for text in texts.pop(story, ()) if text and "text:" + text not in revoked(world, owner, scope)}
    names = sorted(name for name, found in texts.items() if found & own)
    if not names:
        return {}
    others = " and ".join(filter(None, (", ".join(f'"{n}"' for n in names[:-1]), f'"{names[-1]}"')))
    count, fall = ("both count", "both") if len(names) == 1 else ("all count", "all")
    return {"same_text": {"names": names, "note":
            f'"{story}" is the same text as {others}: {count} once, and withdrawing one withdraws {fall}.'}}


def open_reference(world: World, owner, scope, text):
    _open_origin(world, owner, scope, reference_root(text), text, "reference")


def revoked(world: World, owner, scope) -> set:
    return set(world.evidence(owner, scope)["revoked"])


def held(world: World, owner, scope) -> set:
    return set(world.evidence(owner, scope)["held"])


def _called(original):
    """(kind, name) of one stored original, for a person."""
    p = original["payload"]
    if fault(p):
        return "record", json.loads(original["key"])[3]
    if p.get("schema") == ORIGIN:
        return p["kind"], p["name"]
    for kind, rule, by in (("teaching", "rule", "taught_by"), ("challenge", "refutes", "challenged_by")):
        if rule in p and by in p:
            return kind, " ".join(p[rule]) + ", by " + p[by]
    return "record", json.loads(original["key"])[3]


def named_roots(world: World, owner, scope, kind, name) -> set:
    """The origins that one name ever stood for, withdrawn ones and those of participants too."""
    return {o["root"] for o in world.originals(owner, scope) if _called(o) == (kind, name)}


def story_withdrawn(world: World, owner, scope, name) -> bool:
    """Whether a person withdrew a story under this name, and nothing that came under it later counts.

    What a participant took back is not told. For that no person gave the command, so no note is stored.
    """
    noted = {r["payload"].get("withdrawn_origin") for r in records_of(world, owner, scope)}
    return (not noted.isdisjoint(named_roots(world, owner, scope, "story", name))
            and story_roots(world, owner, scope, name) <= revoked(world, owner, scope))


def set_aside(world: World, owner, scope) -> dict:
    """{key: what a person should see} of the relations and rules that wait for another cause than a copy.

    made_from: where it begins. A record that was taken back or that several contents came under, or an
    origin with several texts, for each text with the names of the story and with the records to remove.
    """
    def about(key, p):
        p = {} if fault(p) else p
        words = [p["head"], p["relation"], p["tail"]] if "head" in p else [*p["compose"], p["result"]] if "compose" in p else []
        if p.get("schema") == ORIGIN:
            return {"record": json.loads(key)[3], "kind": p["kind"], "names": [p["name"]] if p["name"] else []}
        return {"record": json.loads(key)[3], "kind": "relation" if "head" in p else "rule" if words else "record",
                "names": [" ".join(words)] if words else []}
    records, people = records_of(world, owner, scope), {}
    for r in records:                                         # Who gave the command, when the owner withdrew.
        if r["payload"].get("withdrawn"):
            people.setdefault(r["payload"]["withdrawn"], set()).add(r["payload"]["withdrawn_by"])

    def called(who, owners=("local owner",)):
        return sorted({name for one in who for name in ([one] if one else owners)})

    def text(given):
        found = [about(key, world.payload(key)) for key in given["records"]]
        return {"names": sorted({n for f in found for n in f["names"]}), "supplied_by": called(given["supplied_by"]),
                "records": [{"store": store, "record": record, "revision": revision}
                            for _, store, _, record, revision in map(json.loads, given["records"])]}

    def cause(m):
        if "origin" in m:
            return {"origin": m["origin"], "texts": [text(given) for given in m["texts"]]}
        out = about(m["record"], world.payload(m["record"]))
        if "contents_by" in m:
            out["contents_by"] = called(m["contents_by"])
        if "taken_back_by" in m:
            out["taken_back_by"] = called(m["taken_back_by"], people.get(m["record"], ["local owner"]))
        return out
    return {r["key"]: dict(
        about(r["key"], r["payload"]), supplied_by=[world.provenance(r["key"]).get("supplier") or "local owner"],
        reason=r["reason"], made_from=[cause(m) for m in r["made_from"]])
        for r in records if "reason" in r and {"head", "compose"} & set(r["payload"])}


def holds(world: World, owner, scope) -> dict:
    """{origin on hold: what a person should see}: its names, who supplied it, and the withdrawn origins it equals."""
    waiting = world.evidence(owner, scope)["held"]
    if not waiting:
        return {}
    stored, people = {}, {}
    for o in world.originals(owner, scope):
        stored.setdefault(o["root"], []).append(o)
    keys = {o["key"]: root for root, found in stored.items() for o in found}
    for r in records_of(world, owner, scope):          # Who gave the command, when the owner withdrew.
        root = r["payload"].get("withdrawn_origin") or keys.get(r["payload"].get("withdrawn"))
        if root:
            people.setdefault(root, set()).add(r["payload"]["withdrawn_by"])

    def about(root):
        called = [_called(o) for o in stored.get(root, ())]
        return {"origin": root, "kind": called[0][0] if called else "record", "names": sorted({n for _, n in called} - {None})}
    return {root: dict(
        about(root), supplied_by=sorted({o["supplier"] or "local owner" for o in stored.get(root, ())}),
        same_content_as=[dict(about(other), withdrawn_by=sorted({
            name for who in by for name in ([who] if who else people.get(other, ["local owner"]))}))
            for other, by in equals.items()]) for root, equals in waiting.items()}


def bind_origins(world: World, owner, scope, taught_schema):
    """Bind every open relation, confirmation, teaching and taught rule of one scope."""
    opened = {}

    def origin(root, name, kind):
        if (root, name) not in opened:
            opened[root, name] = _open_origin(world, owner, scope, root, name, kind)
        return opened[root, name]

    state = world.evidence(owner, scope)
    unbound, dead = set(state["unbound"]), set(state["revoked"])
    records = records_of(world, owner, scope)

    def bind(record, upstream):
        if upstream:
            world.bind(Key(*json.loads(record["key"])), upstream=sorted(set(upstream)))
            unbound.discard(record["key"])

    for r, _ in graph(world, owner, scope):
        source = r["payload"].get("source")
        root = root_of(world, r) if source and r["key"] in unbound else None       # Asking about every relation is slow.
        # An unconfirmed copy of a withdrawn text stays visible as a proposal. ``confirm`` refuses it.
        if root and not (root in dead and r["state"] == "proposed"):
            bind(r, [origin(root, source, "story")])
    live = {r["key"] for r in records}
    for r in records:
        target = r["payload"].get("confirmed")
        if r["key"] in unbound and r["kind"] == "observation" and target in live and target not in unbound:
            bind(r, [target])
    for r in records:
        p = r["payload"]
        if r["key"] not in unbound or p.get("schema") != taught_schema:
            continue
        if p.get("story") is not None:
            bind(r, [o["key"] for o in _origins(world, owner, scope)
                     if (o["payload"]["kind"], o["payload"]["name"]) == ("story", p["story"])])
        elif p.get("reference"):
            bind(r, [origin(reference_root(p["reference"]), p["reference"], "reference")])
    taught = {r["key"] for r in records if r["payload"].get("schema") == taught_schema}
    for r in records:
        cited = r["payload"].get("depends_on") or []
        if (r["key"] in unbound and r["kind"] == "lesson" and cited and set(cited) <= taught
                and not set(cited) & unbound):
            bind(r, cited)


def withdraw_origin(world: World, owner, scope, kind, name, by, note, taught_schema):
    """Withdraw a story or a reference for good. Return what stopped with it, or None if unknown."""
    bind_origins(world, owner, scope, taught_schema)
    origins = [o for o in _origins(world, owner, scope, received=True) if o["payload"]["kind"] == kind]
    if kind == "story":
        roots = {o["payload"]["root"] for o in origins if o["payload"]["name"] == name}
    else:
        roots = {reference_root(name)} & {o["payload"]["root"] for o in origins}
    if not roots:
        return None
    names = {o["payload"]["name"] for o in origins if o["payload"]["root"] in roots} - {None}   # None: from a file.
    before = records_of(world, owner, scope)
    for root in sorted(roots):          # The note goes first, as for every other withdrawal.
        world.admit(Key(owner, "withdrawal:" + by, "novoxpert.withdrawal/1", digest([scope, root])[:32], 1),
                    "objection", scope, {"withdrawn_origin": root, "withdrawn_by": by, "note": note},
                    {"provider": "person", "verifier": by}, "supported")
        world.revoke_root(owner, scope, root, kind + " withdrawn")
    after = {r["key"] for r in records_of(world, owner, scope)}
    gone = [r for r in before if r["key"] not in after]
    return {kind: name, "same_origin": sorted(names - {name}),
            "relations_stopped": sum("head" in r["payload"] and r["state"] == "supported" for r in gone),
            "rules_stopped": sorted([*r["payload"]["compose"], r["payload"]["result"]]
                                    for r in gone if "compose" in r["payload"])}
