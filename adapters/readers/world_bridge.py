# SPDX-License-Identifier: MIT
"""Store one ReaderPort result in the world journal, one record per directed relation.

A reader proposes geometry. The world journal records evidence, revision, dispute and
withdrawal. This bridge keeps the two apart:

* Every relation enters as a ``prediction`` in state ``proposed``. The bridge never
  promotes anything. Only ``World.promote`` with independent evidence can do that.
* Direction, relation name, source span, reader score and reader identity are kept as
  reported. A missing score stays ``None``. A score is never turned into a probability.
* Competing bindings and unresolved mentions are stored too, so a disagreement is
  visible. A relation with a rival is marked ``contested``.
* The provider label comes from the ReadResult. A fixture or parser reading cannot be
  stored as ERGT, and an unusable result stores nothing and returns its status.
* The reader's profile (how it ran) is provenance, not content and not identity. The same
  relation read again under another profile is a replay: one record, first provenance kept.
  Were the content to differ, the world journal would quarantine it as a conflict.
* A reading of code is also checked by the shape profile (core/orchestration/profile.py).
  The outcome is one ``decision`` record per reading, and each relation names it. Until that
  record says the reading may be used, its relations stay visible and support nothing, not
  even after a confirmation. A code task without such a check is never admitted. Relations
  of other tasks carry no such record and are treated as before.
"""
from __future__ import annotations

from dataclasses import dataclass

from core.orchestration.profile import EVENT, PROFILE, Event, admit, support
from core.orchestration.reader import ReadResult, Region
from core.orchestration.shape import checked, records as records_of
from core.orchestration.world import Key, World, digest
from .keyed_filter import syntax_checker

SCHEMA = "novoxpert.reading-relation/1"
ADMISSION = "novoxpert.admission/1"
CODE_TASKS = ("py.", "python_")   # Name prefixes of the tasks whose text is source code.
ROUTES = {"ergt": "pure", "ast-baseline": "parser", "fixture": "fixture"}
PROVIDERS = frozenset(ROUTES)


@dataclass(frozen=True)
class Stored:
    status: str           # "stored" or the reader's own status
    reason: str
    provider: str
    keys: tuple[Key, ...] = ()
    unresolved: tuple[str, ...] = ()
    outcomes: tuple[str, ...] = ()  # one per key: imported, already_seen, conflict, withdrawn
    admission: dict | None = None   # code tasks only: status, reason, usable


def _event(raw) -> Event:
    """An event as stored, back in the form that ``support`` takes."""
    fields = {k: v for k, v in raw.items() if k not in ("schema", "profile")}
    return Event(**{k: tuple(v) if isinstance(v, list) else v for k, v in fields.items()})


def _admissions(records):
    return {r["payload"]["reading"]: r for r in records
            if r["kind"] == "decision" and r["payload"].get("schema") == ADMISSION}


def _usable(admission):
    return (admission is not None and admission["state"] != "disputed"
            and _event(admission["payload"]["event"]).usable)


def _admit_code(world, owner, scope, region, result, store, evidence):
    """Record what the shape profile says about one reading. Return its lineage and the record.

    The first judgement is revision 1. Evidence builds on the live judgement and adds a
    revision, so a dispute stays until it is withdrawn and a repeat cannot erase it.
    """
    reading = result.reading
    identity = [sorted([b.head, b.relation, b.tail, list(b.span)] for b in option)
                for option in (reading.bindings, *reading.alternatives)]
    record = digest([scope, region.digest, identity, sorted(reading.unresolved)])[:32]
    origin = "admission:" + store
    lineage = origin + "/" + record

    def live():
        return _admissions(records_of(world, owner, scope)).get(lineage)

    def put(event, revision):
        world.admit(Key(owner, origin, ADMISSION, record, revision), "decision", scope,
                    {"schema": ADMISSION, "reading": lineage, "event": event.as_dict()},
                    {"provider": result.provider, "reader": result.reader, "verifier": EVENT,
                     "fingerprint": result.fingerprint, "depends_on": [region.digest]}, "proposed")

    now = live()
    if now is None or now["revision"] == 1:
        put(admit(region, result, ROUTES[result.provider], syntax_checker) if region.task == PROFILE
            else Event("unresolved", "no_admission_step", region.digest, ROUTES[result.provider],
                       result.reader), 1)
        now = live()
    if evidence is not None and now is not None and now["state"] != "disputed":
        before = _event(now["payload"]["event"])
        after = support(before, evidence)
        if after.digest != before.digest:
            put(after, now["revision"] + 1)
            now = live()
    return lineage, now


def _payload(binding, region, choice, contested):
    return {"head": binding.head, "relation": binding.relation, "tail": binding.tail,
            "span": list(binding.span), "score": binding.score,
            "score_meaning": None if binding.score is None else "comparable within one reader version",
            "source": region.source, "region_digest": region.digest,
            "choice": choice, "contested": contested}


def text_digest(task, text):
    """Identity of a text without its name. Line breaks and spacing matter in code only."""
    return digest([task, text if task.startswith(CODE_TASKS) else " ".join(text.split())])


def _text_digest(region):
    return text_digest(region.task, region.text)


def store_reading(world: World, owner, scope, region: Region, result: ReadResult, *, revision=1,
                  evidence=None) -> Stored:
    """Store every relation of a usable result as a proposal. Never fall back.

    evidence: behaviour evidence about a ``py.keyed_filter/2`` reading, in the form that
    ``core.orchestration.profile.support`` takes. It has no meaning for another task.
    Raises ``WrongShape`` and stores nothing if a name in the reading is empty or too long.
    """
    if evidence is not None and region.task != PROFILE:
        raise ValueError("Behaviour evidence belongs to a " + PROFILE + " reading")
    if not result.usable:
        return Stored(result.status, result.reason, result.provider)
    if result.provider not in PROVIDERS:
        raise ValueError("Unknown provider")
    reading = result.reading
    main = {(b.head, b.relation, b.tail) for b in reading.bindings}
    options = [("main", reading.bindings)]
    options += [(f"alternative:{i}", alt) for i, alt in enumerate(reading.alternatives)]
    for choice, bindings in options:                          # All of them first, so that nothing is stored in part.
        for b in bindings:
            checked(_payload(b, region, choice, False))
    # A slot is one head and relation. Several tails in the main reading are allowed.
    # A tail that appears only in an alternative makes the slot contested.
    slots = {(b.head, b.relation) for _, alt in options[1:] for b in alt
             if (b.head, b.relation, b.tail) not in main}
    provenance = {"provider": result.provider, "reader": result.reader,
                  "fingerprint": result.fingerprint, "verifier": None, "profile": result.profile,
                  "depends_on": [region.digest], "unresolved": list(reading.unresolved),
                  "text_digest": _text_digest(region)}
    store = f"{result.provider}:{result.reader or 'unversioned'}"
    code, judged = region.task.startswith(CODE_TASKS), None
    if code:
        lineage, record = _admit_code(world, owner, scope, region, result, store, evidence)
        judged = {"status": "withdrawn", "reason": "withdrawn", "usable": False}
        if record is not None:
            event = record["payload"]["event"]
            judged = {"status": event["status"], "reason": event["reason"], "usable": _usable(record)}
            if record["state"] == "disputed":
                judged.update(status="disputed", reason="conflicting_admission")
    keys, outcomes, seen = [], [], set()
    for choice, bindings in options:
        for b in bindings:
            triple = (b.head, b.relation, b.tail)
            if triple in seen:
                continue
            seen.add(triple)
            payload = _payload(b, region, choice, (b.head, b.relation) in slots)
            if code:
                payload["admission"] = lineage
            record = digest([region.source, scope, *triple])[:32]
            key = Key(owner, store, SCHEMA, record, revision)
            outcomes.append(world.admit(key, "prediction", scope, payload, provenance, "proposed").outcome)
            keys.append(key)
    return Stored("stored", result.reason, result.provider, tuple(keys), reading.unresolved,
                  tuple(outcomes), judged)


def graph(world: World, owner, scope):
    """Every live relation record with the reason why it can support no decision, or None.

    A confirmation does not remove such a reason.
    """
    records = records_of(world, owner, scope)
    admissions, rows = _admissions(records), []
    for r in records:
        p = r["payload"]
        if r["kind"] not in ("prediction", "observation") or not {"head", "relation", "tail"} <= set(p):
            continue
        rows.append((r, r["state"] if r["state"] in ("disputed", "on_hold") else
                     "contested" if p.get("contested") else
                     "not_admitted" if "admission" in p and not _usable(admissions.get(p["admission"]))
                     else None))
    return rows


def relations(world: World, owner, scope, *, supported_only=True):
    """The live normalized graph: sorted (head, relation, tail, record key)."""
    rows = []
    for r, blocked in graph(world, owner, scope):
        if r["state"] in ("disputed", "on_hold") or (supported_only and (r["state"] != "supported" or blocked)):
            continue
        p = r["payload"]
        rows.append((p["head"], p["relation"], p["tail"], r["key"]))
    return sorted(rows)
