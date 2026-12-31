# SPDX-License-Identifier: MIT
"""Data-only lesson exchange and withdrawal, persisted in the world journal (M5 seam).

A sender previews the exact bytes and binds an approval to those bytes and one
destination. A recipient checks the record against its own trust policy, keeps it
in quarantine, and activates it only after a recipient-controlled local check. A
withdrawal floor survives restarts and late or early arrival. No received value is
ever evaluated as code, and a publisher identity grants no tool privilege.

Identity verification and signatures are out of scope here: callers pass an
already authenticated publisher string. Real transport needs its own verification.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import json

from .world import World, canonical, digest

SCHEMA = "novoxpert.exchange/1"
BASE = frozenset({"schema", "kind", "publisher", "lineage", "revision", "scope"})
FIELD_TYPES = {"text": lambda v: type(v) is str and bool(v.strip()),
               "int": lambda v: type(v) is int}


@dataclass(frozen=True)
class ScopePolicy:
    """Recipient configuration for one (publisher, scope). Never received from peers."""
    publisher: str
    scope: str
    lineages: frozenset[str]
    fields: tuple[tuple[str, str], ...]  # (name, type) of the classified items

    @property
    def names(self):
        return tuple(name for name, _ in self.fields)


class Policy:
    def __init__(self, scopes, destinations=frozenset(), schemas=frozenset({SCHEMA})):
        """schemas: record formats this node understands. Configured locally, never received."""
        self._scopes = {(p.publisher, p.scope): p for p in scopes}
        self.destinations = frozenset(destinations)
        self.schemas = frozenset(schemas)

    def get(self, publisher, scope):
        return self._scopes.get((publisher, scope))

    def valid(self, record):
        """Shape and policy check. Unknown keys, payloads and versions are refused."""
        if type(record) is not dict or not BASE <= set(record):
            return None
        if any(type(record[k]) is not str for k in BASE - {"revision"}):
            return None  # Checked first: a peer may send unhashable JSON values.
        if record["schema"] not in self.schemas or type(record["revision"]) is not int:
            return None
        if not 1 <= record["revision"] <= 2**31 - 1:
            return None
        policy = self.get(record["publisher"], record["scope"])
        if policy is None or record["lineage"] not in policy.lineages:
            return None
        if record["kind"] == "withdrawal":
            return policy if set(record) == BASE else None
        if record["kind"] != "lesson" or set(record) != BASE | {"evidence", "key_fields"}:
            return None
        keys = record["key_fields"]
        if (not isinstance(record["evidence"], str) or not record["evidence"].strip()
                or type(keys) is not list or not keys
                or any(type(k) is not str for k in keys) or len(set(keys)) != len(keys)
                or not set(keys) <= set(policy.names)):
            return None
        return policy


def preview(record) -> bytes:
    """The exact bytes an owner reviews before export."""
    return canonical(record).encode("utf-8")


def approval_for(record, destination):
    """The digest binds the destination too, so relabelling it names no consent."""
    return (destination, digest([destination, sha256(preview(record)).hexdigest()]))


def prepare(record, destination, approval, policy: Policy):
    """Return a copy of the approved record, or None. Nothing is sent anywhere."""
    if policy.valid(record) is None or destination not in policy.destinations:
        return None
    if approval != approval_for(record, destination):
        return None
    return deepcopy(record)


class Reply(str):
    """What became of a received record, one of the fixed words.

    still_stands: after a withdrawal, the records that this journal still holds under its publisher and lineage,
    up to its revision. Each has its state, the origins it rests on, the arguments with which ``World.withdraw``
    removes it, and in ``also_removes`` the other records that this call would remove or that would no longer
    count after it. None: not a withdrawal, or rejected, so nobody looked.
    """
    still_stands = None


class Recipient:
    """One recipient node whose state lives in a world journal file."""

    def __init__(self, world: World, owner: str, policy: Policy):
        self._world, self._owner, self._policy = world, owner, policy
        self._db = world._db  # Same file and transaction discipline as the journal.

    def _row(self, publisher, lineage, scope):
        row = self._db.execute(
            "SELECT high, revoked, current, active FROM exchange WHERE owner=? AND publisher=? "
            "AND lineage=? AND scope=?", (self._owner, publisher, lineage, scope)).fetchone()
        if row is None:
            return 0, 0, None, False
        return row[0], row[1], None if row[2] is None else json.loads(row[2]), bool(row[3])

    def _store(self, publisher, lineage, scope, high, revoked, current, active):
        self._db.execute(
            "INSERT INTO exchange VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(owner, publisher, lineage, scope) DO UPDATE SET high=excluded.high, "
            "revoked=excluded.revoked, current=excluded.current, active=excluded.active",
            (self._owner, publisher, lineage, scope, high, revoked,
             None if current is None else canonical(current), int(active)))

    def receive(self, record, authenticated_publisher) -> Reply:
        policy = self._policy.valid(record)
        if policy is None or authenticated_publisher != record.get("publisher"):
            return Reply("rejected")
        reply = Reply(self._receive(record))
        if record["kind"] == "withdrawal":
            reply.still_stands = self._still_stands(record)      # Only now, so that the withdrawal is stored in any case.
        return reply

    def _still_stands(self, record):
        """Nothing is removed here. That is for the owner to decide."""
        out = []
        for item in self._world.project(self._owner, record["scope"])["records"]:
            _, store, _, name, revision = json.loads(item["key"])
            if (store.partition(":")[2], name) == (record["publisher"], record["lineage"]) and revision <= record["revision"]:
                sets = self._world.bound_to(item["key"])
                counts = self._world._standing(self._owner, record["scope"])[0] if sets else ()
                call = [self._owner, store, store + "/" + name, revision]
                out.append({"record": item["key"], "state": item["state"], "rests_on": [c for c in sets if set(c) <= counts],
                            "withdraw": call, "also_removes": self._taken_along(item["key"], call)})
        return out

    def _taken_along(self, record, call):
        """``withdraw`` knows no scope, and an original takes its origin along. So it is tried on a copy."""
        def shown(world):
            scopes = world._db.execute(f"SELECT DISTINCT scope FROM {world._all()} WHERE owner=?", (self._owner,)).fetchall()
            return {r["key"]: r["state"] not in ("on_hold", "disputed") for scope, in scopes
                    for r in world.project(self._owner, scope)["records"]}
        with self._world.copy() as later:
            later.withdraw(*call)
            now, then = shown(self._world), shown(later)
        return sorted(key for key, counts in now.items() if key != record and (key not in then or counts and not then[key]))

    def _receive(self, record):
        ident = (record["publisher"], record["lineage"], record["scope"])
        n = record["revision"]
        with self._world._transaction():
            high, revoked, current, active = self._row(*ident)
            if record["kind"] == "withdrawal":
                if n <= revoked:
                    return "stale"
                if n >= high:
                    current, active = None, False
                self._store(*ident, high, n, current, active)
                return "withdrawn"
            if n <= revoked or n < high:
                return "stale"
            if n == high:
                if record == current:
                    return "duplicate"
                # A contradictory copy of an active revision suspends the claim.
                self._store(*ident, high, revoked, None, False)
                return "conflict"
            self._store(*ident, n, revoked, deepcopy(record), False)
            return "quarantined"

    def _pending(self):
        rows = self._db.execute(
            "SELECT publisher, lineage, scope FROM exchange WHERE owner=? AND current IS NOT NULL "
            "ORDER BY publisher, lineage, scope", (self._owner,)).fetchall()
        return rows

    def review(self, local_check):
        """Run a recipient-controlled check on a copy. Only an explicit True activates."""
        rows = self._pending()
        if len(rows) != 1:
            return False
        ident = rows[0]
        high, revoked, current, _ = self._row(*ident)
        with self._world._transaction():
            self._store(*ident, high, revoked, current, False)
        result = local_check(deepcopy(current))
        with self._world._transaction():
            now = self._row(*ident)
            ok = result is True and now[2] == current
            self._store(*ident, now[0], now[1], now[2], ok)
        return ok

    def classify(self, scope, first, second):
        """True for the same item, False for distinct ones, None when not applicable."""
        rows = self._db.execute(
            "SELECT publisher, current FROM exchange WHERE owner=? AND scope=? AND active=1 "
            "AND current IS NOT NULL", (self._owner, scope)).fetchall()
        if len(rows) != 1:
            return None
        publisher, current = rows[0][0], json.loads(rows[0][1])
        policy = self._policy.get(publisher, scope)
        if policy is None:
            return None
        for item in (first, second):
            if type(item) is not dict:
                return None
            for name, kind in policy.fields:
                if not FIELD_TYPES[kind](item.get(name)):
                    return None
        return all(first[k] == second[k] for k in current["key_fields"])
