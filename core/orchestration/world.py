# SPDX-License-Identifier: MIT
"""A versioned world journal for design 3.0, kept beside the M1 journal (shadow mode).

The M1 decision journal (journal.py) stays authoritative for execution attempts and
is never written here. This sidecar stores admitted observations, lessons and
objections under a stable source key, separates proposals from supported records,
remembers withdrawal floors per origin and lineage, and can import an M1 journal in
checkpointed, resumable batches. The projection is always rebuilt from rows.

Identity of a record is (owner_partition, source_store_id, source_schema,
record_id, source_revision) plus a canonical payload digest. Same key and digest is
a replay. Same key and a different digest is a conflict kept in quarantine. Row
order is never identity.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import sqlite3

SCHEMA = "novoxpert.world.v1"
LEGACY_SCHEMA = "novoxpert.journal.v1"
KINDS = frozenset({"observation", "prediction", "objection", "lesson", "decision"})
STATES = frozenset({"proposed", "supported", "disputed"})

_TABLES = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE records (key TEXT PRIMARY KEY, owner TEXT NOT NULL, origin TEXT NOT NULL,
                      source_schema TEXT NOT NULL, lineage TEXT NOT NULL,
                      revision INTEGER NOT NULL, kind TEXT NOT NULL, scope TEXT NOT NULL,
                      state TEXT NOT NULL, digest TEXT NOT NULL, payload TEXT NOT NULL,
                      provenance TEXT NOT NULL, generation INTEGER NOT NULL);
CREATE TABLE quarantine (key TEXT NOT NULL, digest TEXT NOT NULL, reason TEXT NOT NULL,
                         generation INTEGER NOT NULL, PRIMARY KEY (key, digest));
CREATE TABLE floors (owner TEXT NOT NULL, origin TEXT NOT NULL, lineage TEXT NOT NULL,
                     revision INTEGER NOT NULL, PRIMARY KEY (owner, origin, lineage));
CREATE TABLE checkpoints (import_id TEXT PRIMARY KEY, source TEXT NOT NULL,
                          position INTEGER NOT NULL, counts TEXT NOT NULL,
                          done INTEGER NOT NULL);
CREATE TABLE exchange (owner TEXT NOT NULL, publisher TEXT NOT NULL, lineage TEXT NOT NULL,
                       scope TEXT NOT NULL, high INTEGER NOT NULL, revoked INTEGER NOT NULL,
                       current TEXT, active INTEGER NOT NULL,
                       PRIMARY KEY (owner, publisher, lineage, scope));
"""


class WorldError(Exception):
    """Refused. Nothing was written."""


class UnsupportedWorld(WorldError):
    """Unknown, foreign or newer schema. No implicit upgrade."""


class SourceDrift(WorldError):
    """The import source changed since the last checkpoint."""


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(value) -> str:
    return sha256(canonical(value).encode()).hexdigest()


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ValueError("Invalid " + label)


@dataclass(frozen=True)
class Key:
    owner: str
    store: str
    schema: str
    record: str
    revision: int

    def __post_init__(self):
        for label in ("owner", "store", "schema", "record"):
            _text(getattr(self, label), label)
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError("Invalid revision")

    @property
    def text(self):
        return canonical([self.owner, self.store, self.schema, self.record, self.revision])


@dataclass(frozen=True)
class Admitted:
    outcome: str  # imported, already_seen, conflict, withdrawn
    key: str


class World:
    """One private SQLite file. Each write is one serialized transaction."""

    def __init__(self, path, *, timeout=30.0):
        self._db = sqlite3.connect(str(path), timeout=timeout, isolation_level=None)
        self._before_commit = None  # Fault injection for tests only.
        try:
            self._open()
        except sqlite3.DatabaseError as exc:
            self.close()
            raise UnsupportedWorld(f"Not a world journal: {exc}") from None
        except BaseException:
            self.close()
            raise

    def _open(self):
        with self._transaction(hook=False):
            tables = {r[0] for r in self._db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if not tables:
                for statement in _TABLES.split(";"):
                    if statement.strip():
                        self._db.execute(statement)
                self._db.execute("INSERT INTO meta VALUES ('schema', ?)", (SCHEMA,))
                self._db.execute("INSERT INTO meta VALUES ('generation', '0')")
                return
        if "meta" not in tables:
            raise UnsupportedWorld("A foreign database is not a world journal")
        row = self._db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
        if row is None or row[0] != SCHEMA:
            raise UnsupportedWorld(f"Unsupported world schema {row and row[0]!r}")

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    @contextmanager
    def _transaction(self, hook=True):
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
            if hook and self._before_commit is not None:
                self._before_commit()
            self._db.execute("COMMIT")
        except BaseException:
            self._db.execute("ROLLBACK")
            raise

    def _bump(self):
        generation = int(self._db.execute(
            "SELECT value FROM meta WHERE key='generation'").fetchone()[0]) + 1
        self._db.execute("UPDATE meta SET value=? WHERE key='generation'", (str(generation),))
        return generation

    @property
    def generation(self):
        return int(self._db.execute("SELECT value FROM meta WHERE key='generation'").fetchone()[0])

    # Admission -------------------------------------------------------------
    def _admit(self, key: Key, kind, scope, payload, provenance, state, generation):
        if kind not in KINDS or state not in STATES:
            raise WorldError("Unknown kind or state")
        _text(scope, "scope")
        text, value = key.text, digest(payload)
        lineage = key.store + "/" + key.record
        floor = self._db.execute(
            "SELECT revision FROM floors WHERE owner=? AND origin=? AND lineage=?",
            (key.owner, key.store, lineage)).fetchone()
        if floor and key.revision <= floor[0]:
            return Admitted("withdrawn", text)
        row = self._db.execute("SELECT digest FROM records WHERE key=?", (text,)).fetchone()
        if row:
            if row[0] == value:
                return Admitted("already_seen", text)
            self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                             (text, value, "conflict", generation))
            return Admitted("conflict", text)
        self._db.execute(
            "INSERT INTO records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (text, key.owner, key.store, key.schema, lineage, key.revision, kind, scope,
             state, value, canonical(payload), canonical(provenance), generation))
        return Admitted("imported", text)

    def admit(self, key: Key, kind, scope, payload, provenance, state="proposed") -> Admitted:
        """Admit one record. Provenance names the reader, verifier and policy versions."""
        if type(provenance) is not dict or "provider" not in provenance:
            raise WorldError("Provenance must name the provider")
        with self._transaction():
            generation = self._bump()
            return self._admit(key, kind, scope, payload, provenance, state, generation)

    def quarantine(self, key: Key, payload, reason):
        _text(reason, "reason")
        with self._transaction():
            generation = self._bump()
            self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                             (key.text, digest(payload), reason, generation))

    def promote(self, key: Key, evidence_key: Key):
        """Mark a proposal supported, citing a different, already admitted record."""
        with self._transaction():
            rows = {r[0]: r for r in self._db.execute(
                "SELECT key, origin, state FROM records WHERE key IN (?, ?)",
                (key.text, evidence_key.text))}
            if key.text not in rows or evidence_key.text not in rows:
                raise WorldError("Both records must be admitted")
            if rows[evidence_key.text][1] == rows[key.text][1]:
                raise WorldError("Promotion needs evidence from an independent origin")
            self._bump()
            self._db.execute("UPDATE records SET state='supported' WHERE key=?", (key.text,))

    def withdraw(self, owner, origin, lineage, revision) -> tuple[str, ...]:
        """Revoke one lineage through a revision. Return the keys that became inactive."""
        _text(lineage, "lineage")
        with self._transaction():
            self._bump()
            row = self._db.execute(
                "SELECT revision FROM floors WHERE owner=? AND origin=? AND lineage=?",
                (owner, origin, lineage)).fetchone()
            if row and row[0] >= revision:
                return ()
            self._db.execute(
                "INSERT INTO floors VALUES (?, ?, ?, ?) ON CONFLICT(owner, origin, lineage) "
                "DO UPDATE SET revision=excluded.revision", (owner, origin, lineage, revision))
            return tuple(r[0] for r in self._db.execute(
                "SELECT key FROM records WHERE owner=? AND origin=? AND lineage=? "
                "AND revision<=? ORDER BY key", (owner, origin, lineage, revision)))

    # Projection ------------------------------------------------------------
    def project(self, owner, scope=None) -> dict:
        """Rebuild the active state: highest live revision per lineage, above floors."""
        floors = {(o, l): r for o, l, r in self._db.execute(
            "SELECT origin, lineage, revision FROM floors WHERE owner=?", (owner,))}
        best = {}
        for key, origin, lineage, revision, kind, sc, state, value, payload in self._db.execute(
                "SELECT key, origin, lineage, revision, kind, scope, state, digest, payload "
                "FROM records WHERE owner=? ORDER BY key", (owner,)):
            if scope is not None and sc != scope:
                continue
            if revision <= floors.get((origin, lineage), -1):
                continue
            if lineage in best and best[lineage]["revision"] >= revision:
                continue
            best[lineage] = {"key": key, "origin": origin, "revision": revision,
                             "kind": kind, "scope": sc, "state": state, "digest": value,
                             "payload": json.loads(payload)}
        conflicts = sorted(k for k, in self._db.execute(
            "SELECT DISTINCT q.key FROM quarantine q JOIN records r ON r.key=q.key "
            "WHERE r.owner=? AND q.reason='conflict'", (owner,)))
        for item in best.values():
            if item["key"] in conflicts:
                item["state"] = "disputed"
        return {"records": [best[k] for k in sorted(best)], "conflicts": conflicts}

    def state_digest(self, owner, scope=None) -> str:
        return digest(self.project(owner, scope))

    def counts(self):
        return {"records": self._db.execute("SELECT COUNT(*) FROM records").fetchone()[0],
                "quarantine": self._db.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0],
                "floors": self._db.execute("SELECT COUNT(*) FROM floors").fetchone()[0]}

    # Shadow import from the M1 journal ---------------------------------------
    def import_journal(self, events, *, owner, store, source_identity, import_id,
                       batch=8, exclude_statuses=frozenset()) -> dict:
        """Import M1 events in checkpointed batches. Resume after the last checkpoint.

        events: the list returned by Journal.events(owner), in revision order.
        source_identity: schema plus a digest of the full event list. A restart with a
        different identity raises SourceDrift instead of mixing two sources.
        """
        if type(batch) is not int or batch <= 0:
            raise ValueError("Positive batch size required")
        row = self._db.execute("SELECT source, position, counts, done FROM checkpoints "
                               "WHERE import_id=?", (import_id,)).fetchone()
        if row and row[0] != canonical(source_identity):
            raise SourceDrift("Import source changed since the last checkpoint")
        position = row[1] if row else 0
        counts = json.loads(row[2]) if row else {
            "input": len(events), "imported": 0, "already_seen": 0, "quarantined": 0,
            "excluded": 0, "conflicts": 0}
        if row and row[3]:
            return counts
        while position < len(events):
            chunk = events[position:position + batch]
            with self._transaction():
                generation = self._bump()
                for event in chunk:
                    record = event.record
                    key = Key(owner, store, LEGACY_SCHEMA,
                              f"{event.task_id}/{event.attempt_id}", event.revision)
                    if record["status"] in exclude_statuses:
                        counts["excluded"] += 1
                        continue
                    if not event.accepted:
                        cur = self._db.execute(
                            "INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                            (key.text, digest(record), "stale_expected_revision", generation))
                        counts["quarantined"] += 1
                        continue
                    kind = "objection" if record["against"] is not None else "observation"
                    result = self._admit(key, kind, record["scope"] or "unscoped", record,
                                         {"provider": "legacy-journal",
                                          "source_schema": LEGACY_SCHEMA,
                                          "verifier": record["verifier"]},
                                         "supported", generation)
                    if result.outcome == "conflict":
                        counts["quarantined"] += 1
                        counts["conflicts"] += 1
                    else:
                        counts[result.outcome if result.outcome != "withdrawn"
                               else "excluded"] += 1
                position += len(chunk)
                done = int(position >= len(events))
                self._db.execute(
                    "INSERT INTO checkpoints VALUES (?, ?, ?, ?, ?) ON CONFLICT(import_id) "
                    "DO UPDATE SET position=excluded.position, counts=excluded.counts, "
                    "done=excluded.done",
                    (import_id, canonical(source_identity), position, canonical(counts), done))
        return counts

    def rollback_delta(self, owner) -> dict:
        """Classify records for a return to the legacy client. Nothing is deleted.

        Legacy-derived rows already exist in the old journal. V3-native rows have no
        old representation and stay preserved and flagged in this sidecar.
        """
        rows = self._db.execute(
            "SELECT source_schema, COUNT(*) FROM records WHERE owner=? GROUP BY source_schema",
            (owner,)).fetchall()
        compatible = sum(n for s, n in rows if s == LEGACY_SCHEMA)
        preserved = sum(n for s, n in rows if s != LEGACY_SCHEMA)
        return {"compatible": compatible, "incompatible_preserved": preserved,
                "lossless_downgrade": preserved == 0}


def source_identity(events, schema=LEGACY_SCHEMA):
    """A stable identity for an M1 event list, independent of row order in SQLite."""
    return {"schema": schema, "count": len(events),
            "digest": digest([[e.revision, e.task_id, e.attempt_id, e.accepted, e.record]
                              for e in events])}
