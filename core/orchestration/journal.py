# SPDX-License-Identifier: MIT
"""A private, versioned SQLite journal of execution attempts for one local node.

The journal owns attempts, charged action units and the scoped objections derived
from observed rejections. It stores no grants, bindings, callables, raw inputs or
model output, and it never dispatches work. Replaying it can only narrow a later
choice. A caller keeps the database outside any project checkout.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
import json
import sqlite3

SCHEMA = "novoxpert.journal.v1"
RECORD_VERSION = 1
# Receipt statuses from agents/orchestrator/dispatch.py. Only "rejected" is evidence.
STATUSES = frozenset({"confirmed", "rejected", "stale", "worker_or_verifier_error",
                      "missing_binding", "invalid_route", "no_dispatch"})
_TEXT = ("skill", "contract", "worker", "verifier", "status")
_OPTIONAL = ("scope", "against")
FIELDS = frozenset(_TEXT + _OPTIONAL + ("v", "charged"))

_TABLES = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE heads (owner_scope TEXT PRIMARY KEY,
                    revision INTEGER NOT NULL CHECK (revision >= 0),
                    spent INTEGER NOT NULL CHECK (spent >= 0));
CREATE TABLE events (owner_scope TEXT NOT NULL, revision INTEGER NOT NULL,
                     task_id TEXT NOT NULL, attempt_id TEXT NOT NULL,
                     expected INTEGER NOT NULL, accepted INTEGER NOT NULL,
                     digest TEXT NOT NULL, record TEXT NOT NULL,
                     PRIMARY KEY (owner_scope, task_id, attempt_id),
                     UNIQUE (owner_scope, revision));
CREATE TABLE objections (owner_scope TEXT NOT NULL, skill TEXT NOT NULL,
                         scope TEXT NOT NULL, verifier TEXT NOT NULL,
                         revision INTEGER NOT NULL,
                         PRIMARY KEY (owner_scope, skill, scope, verifier));
"""


class JournalError(Exception):
    """The journal refused an operation. Nothing was written."""


class UnsupportedSchema(JournalError):
    """Unknown, foreign or newer data. There is no implicit upgrade or downgrade."""


class AttemptConflict(JournalError):
    """An attempt ID was reused with different content."""


@dataclass(frozen=True)
class Appended:
    revision: int
    accepted: bool  # False: written against a stale revision. Charged, not evidence.
    duplicate: bool  # True: an exact retry returned the recorded result.


@dataclass(frozen=True, order=True)
class Objection:
    skill: str
    scope: str
    verifier: str
    revision: int


@dataclass(frozen=True)
class Event:
    revision: int
    task_id: str
    attempt_id: str
    accepted: bool
    record: dict


def contract_id(skill) -> str:
    """A stable reference to a skill declaration, not to its implementation."""
    declaration = {"name": skill.name, "requires": sorted(skill.requires),
                   "produces": sorted(skill.produces), "maintains": sorted(skill.maintains),
                   "capability": skill.capability, "verifier": skill.verifier,
                   "cost": skill.cost}
    return "sha256:" + sha256(_canonical(declaration).encode()).hexdigest()[:32]


def _canonical(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _identifier(value, label):
    if (not isinstance(value, str) or not value.strip() or len(value) > 200
            or any(ord(c) < 32 or ord(c) == 127 for c in value)):
        raise ValueError(f"Invalid {label}")


def check_record(record) -> dict:
    """Accept only the allowlisted receipt fields. Authority cannot be expressed."""
    if not isinstance(record, dict) or set(record) != FIELDS:
        raise JournalError("A record has exactly the allowlisted fields")
    if type(record["v"]) is not int or record["v"] != RECORD_VERSION:
        raise UnsupportedSchema("Unsupported record version")
    for key in _TEXT:
        _identifier(record[key], key)
    for key in _OPTIONAL:
        if record[key] is not None:
            _identifier(record[key], key)
    if record["status"] not in STATUSES:
        raise JournalError("Unknown receipt status")
    if type(record["charged"]) is not int or record["charged"] < 0:
        raise JournalError("Charged units must be a nonnegative integer")
    if record["against"] is not None and (record["status"] != "rejected"
                                          or record["scope"] is None):
        # A timeout, revocation or missing checker carries no evidence against a skill.
        raise JournalError("Only a scoped rejection can object to a skill")
    return record


class Journal:
    """One private SQLite file. Each append is a single serialized transaction."""

    def __init__(self, path, *, timeout=30.0):
        self._db = sqlite3.connect(str(path), timeout=timeout, isolation_level=None)
        self._before_commit = None  # Fault injection for tests only.
        try:
            self._open()
        except sqlite3.DatabaseError as exc:
            self.close()
            raise UnsupportedSchema(f"Not a journal: {exc}") from None
        except BaseException:
            self.close()
            raise

    def _open(self):
        with self._transaction(hook=False):
            tables = {row[0] for row in self._db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if not tables:
                for statement in _TABLES.split(";"):
                    if statement.strip():
                        self._db.execute(statement)
                self._db.execute("INSERT INTO meta VALUES ('schema', ?)", (SCHEMA,))
                return
        if "meta" not in tables:
            raise UnsupportedSchema("A foreign database is not a journal")
        row = self._db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
        if row is None or row[0] != SCHEMA:
            raise UnsupportedSchema(f"Unsupported journal schema {row and row[0]!r}")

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

    def append(self, owner_scope, task_id, attempt_id, expected_revision, record) -> Appended:
        """Record one receipt and debit its units exactly once.

        A stale expected revision still records the charge, because the work was
        done, but the record is not accepted as evidence.
        """
        for value, label in ((owner_scope, "owner scope"), (task_id, "task ID"),
                             (attempt_id, "attempt ID")):
            _identifier(value, label)
        if type(expected_revision) is not int or expected_revision < 0:
            raise ValueError("Expected revision must be a nonnegative integer")
        text = _canonical(check_record(record))
        digest = sha256(text.encode()).hexdigest()
        with self._transaction():
            row = self._db.execute(
                "SELECT revision, digest, accepted FROM events "
                "WHERE owner_scope=? AND task_id=? AND attempt_id=?",
                (owner_scope, task_id, attempt_id)).fetchone()
            if row:
                if row[1] != digest:
                    raise AttemptConflict("Attempt ID reused with different content")
                return Appended(row[0], bool(row[2]), True)
            head, spent = self._head(owner_scope)
            if expected_revision > head:
                raise JournalError("Expected revision is ahead of the journal")
            accepted = expected_revision == head
            revision = head + 1
            self._db.execute("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                             (owner_scope, revision, task_id, attempt_id,
                              expected_revision, int(accepted), digest, text))
            self._db.execute(
                "INSERT INTO heads VALUES (?, ?, ?) ON CONFLICT(owner_scope) DO UPDATE "
                "SET revision=excluded.revision, spent=excluded.spent",
                (owner_scope, revision, spent + record["charged"]))
            if accepted and record["against"] is not None:
                self._db.execute("INSERT OR IGNORE INTO objections VALUES (?, ?, ?, ?, ?)",
                                 (owner_scope, record["against"], record["scope"],
                                  record["verifier"], revision))
        return Appended(revision, accepted, False)

    def _head(self, owner_scope):
        row = self._db.execute("SELECT revision, spent FROM heads WHERE owner_scope=?",
                               (owner_scope,)).fetchone()
        return row or (0, 0)

    def head(self, owner_scope) -> int:
        return self._head(owner_scope)[0]

    def spent(self, owner_scope, task_id=None) -> int:
        if task_id is None:
            return self._head(owner_scope)[1]
        return sum(e.record["charged"] for e in self.events(owner_scope) if e.task_id == task_id)

    def excluded(self, owner_scope, scope, verifier) -> frozenset[str]:
        return frozenset(row[0] for row in self._db.execute(
            "SELECT skill FROM objections WHERE owner_scope=? AND scope=? AND verifier=?",
            (owner_scope, scope, verifier)))

    def objections(self, owner_scope) -> tuple[Objection, ...]:
        return tuple(sorted(Objection(*row) for row in self._db.execute(
            "SELECT skill, scope, verifier, revision FROM objections WHERE owner_scope=?",
            (owner_scope,))))

    def events(self, owner_scope) -> list[Event]:
        rows = self._db.execute(
            "SELECT revision, task_id, attempt_id, accepted, record FROM events "
            "WHERE owner_scope=? ORDER BY revision", (owner_scope,))
        return [Event(r, t, a, bool(ok), check_record(json.loads(text)))
                for r, t, a, ok, text in rows]

    def replay(self, owner_scope) -> frozenset[tuple[str, str, str]]:
        """Rebuild exclusions from accepted rejections in order. Calls no worker."""
        return frozenset((e.record["against"], e.record["scope"], e.record["verifier"])
                         for e in self.events(owner_scope)
                         if e.accepted and e.record["against"] is not None)

    def audit(self, owner_scope):
        """Compare the stored projection and debit with a full replay."""
        events = self.events(owner_scope)
        head, spent = self._head(owner_scope)
        projected = frozenset((o.skill, o.scope, o.verifier)
                              for o in self.objections(owner_scope))
        if ([e.revision for e in events] != list(range(1, head + 1))
                or spent != sum(e.record["charged"] for e in events)
                or projected != self.replay(owner_scope)):
            raise JournalError("Projection differs from replay")


class JournalHistory:
    """The LocalHistory interface for one owner and one task, backed by a journal.

    The expected revision is the one observed when the task started. A concurrent
    writer therefore makes this task's later receipts stale rather than evidence.
    """

    def __init__(self, journal: Journal, owner_scope: str, task_id: str):
        _identifier(owner_scope, "owner scope")
        _identifier(task_id, "task ID")
        self._journal = journal
        self._owner = owner_scope
        self._task = task_id
        self._seen = journal.head(owner_scope)
        self._rejections = set()

    def excluded(self, scope, verifier):
        return self._journal.excluded(self._owner, scope, verifier)

    def record(self, attempt, skill, worker, receipt, scope, against):
        """Journal one dispatch receipt. Called by the decision loop, never by replay."""
        result = self._journal.append(self._owner, self._task, f"step-{attempt}", self._seen, {
            "v": RECORD_VERSION, "skill": skill.name, "contract": contract_id(skill),
            "worker": worker, "verifier": skill.verifier, "status": receipt.status,
            "charged": receipt.charged, "scope": scope, "against": against})
        if result.accepted:
            self._seen = result.revision
        if against is not None:
            self._rejections.add((against, scope, skill.verifier))
        return result

    def observe_failure(self, skill, scope, verifier):
        # Objections come from recorded receipts. Refuse an unrecorded one.
        if (skill, scope, verifier) not in self._rejections:
            raise JournalError("Record the rejected receipt before observing a failure")
