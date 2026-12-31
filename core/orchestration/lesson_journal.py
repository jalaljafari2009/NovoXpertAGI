# SPDX-License-Identifier: MIT
"""Apply a stored lesson with the facts and exceptions that the world journal holds.

The journal alone decides what stands, what is disputed or on hold and what was withdrawn. This
module only sorts its records for ``lesson.apply``. What is only proposed changes no decision.
"""
from __future__ import annotations

import json

from .lesson import apply, is_exception


def _stored(world, owner, scope, item):
    """(key, state it was stored with, payload) of every content under one record name that is not withdrawn."""
    gone, revoked = world._taken_back(owner), set(world.evidence(owner, scope)["revoked"])

    def there(key):
        bound = world._bound_as(key)
        sets = json.loads(bound[0][3]) if bound else []
        return key not in gone and (not sets or any(revoked.isdisjoint(s) for s in sets))
    keys = [key for key, *_ in world._contents(item["key"]) if there(key)]
    return [(key, state, json.loads(payload)) for key, state, payload in world._db.execute(
        f"SELECT key, state, payload FROM {world._all()} WHERE key IN ({', '.join('?' * len(keys))}) ORDER BY key", keys)]


def decide(world, owner, scope, store, record, event, **options):
    """The finding of the lesson ``record`` in ``store``. None: it does not stand as supported."""
    records = world.project(owner, scope)["records"]
    lesson = next((r for r in records if r["kind"] == "lesson" and r["state"] == "supported"
                   and r["origin"] == store and json.loads(r["key"])[3] == record), None)
    if lesson is None:
        return None
    older = {value for value, in world._db.execute(
        f"SELECT digest FROM {world._all()} WHERE owner=? AND origin=? AND lineage=? AND revision<?",
        (owner, store, store + "/" + record, lesson["revision"]))} - {lesson["digest"]}
    facts, exceptions, in_doubt, name = {}, [], set(), {}
    for item in records:
        if item["state"] == "proposed" or item is lesson:
            continue
        stands = item["state"] == "supported"
        for key, state, payload in [(item["key"], "supported", item["payload"])] if stands else _stored(world, owner, scope, item):
            if is_exception(payload):
                if state == "supported" and payload["lesson"] in older | {lesson["digest"]}:
                    exceptions.append((item["key"], payload, "earlier" if payload["lesson"] in older else
                                       "supported" if stands else "held"))
            elif item["kind"] == "observation" and state != "proposed" and type(payload) is dict:
                facts[key], name[key] = payload, item["key"]
                pair = payload.get("subject"), payload.get("predicate")
                if not stands and payload.get("scope") == scope and all(isinstance(p, str) for p in pair):
                    in_doubt.add(pair)
    found = apply(lesson["payload"], event, facts, scope, exceptions=exceptions, in_doubt=in_doubt, **options)
    # The key of a second content depends on which one came first. The name of the record does not.
    return dict(found, consumed=sorted({name.get(key, key) for key in found["consumed"]}))
