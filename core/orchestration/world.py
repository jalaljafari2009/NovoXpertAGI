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

Evidence roots (schema v2). A record may be bound to the canonical origins it rests on.
An original observation has one root. A copy, inverse or other derivative names its
upstream records and inherits their roots. A lesson names complete support sets
(clauses). ``revoke_root`` is a permanent floor on one origin in one scope and holds
for records that arrive later. A bound record is live only while one whole clause is.
A file becomes v2 with its first binding, so that older code, which would ignore the
revocations, refuses to open it. Unbound records project exactly as before.

Suppliers (schema v3). Provenance may name the ``supplier`` of a record. The local program
that admits the record sets it, never the sender. ``withdraw``, ``remove_alias`` and
``revoke_root`` take the caller as ``by``. Without it the local owner calls and may withdraw
anything. A named participant takes back only what it supplied itself, before or after the
arrival. An origin counts while one supplier still stands behind it. A name is not a proof
of identity: the calling program must have checked who sent the message.

Copies (schema v4). An origin whose content equals that of a withdrawn origin of the same scope
is on hold: it stays visible with the state ``on_hold``, and nothing may rest on it. This is
worked out when the records are read, so neither the order of arrival nor a restart matters.
The local owner can release one origin with ``release_root``. A reworded copy is not found.

Records made from other records (schema v5). A derivative rests on the origins of its sources,
and also on what those sources say. If one of them was taken back although its origin stands,
for example a misreading, everything made from it is ``on_hold`` with a ``reason``. It counts
again while another record that stands says the same about the same origins. Nothing is deleted.

Speed. Every query below is written for the whole journal. ``near`` opens a slice of it, chosen
with the lookup tables of index.py, and the same queries then see those records only. A query
that must not be narrowed says ``main.records``. Each write opens the slice that it needs.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
import json
from math import prod
import sqlite3

from .index import Index, NoIndex, line_of, links

SCHEMA = "novoxpert.world.v1"
ROOTED_SCHEMA = "novoxpert.world.v2"
SUPPLIED_SCHEMA = "novoxpert.world.v3"
HELD_SCHEMA = "novoxpert.world.v4"
TRACED_SCHEMA = "novoxpert.world.v5"
_SCHEMAS = (SCHEMA, ROOTED_SCHEMA, SUPPLIED_SCHEMA, HELD_SCHEMA, TRACED_SCHEMA)     # Each one can read all before it.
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


_ROOT_TABLES = """
CREATE TABLE IF NOT EXISTS bindings (key TEXT PRIMARY KEY, original INTEGER NOT NULL,
                       quorum INTEGER NOT NULL, content TEXT, clauses TEXT NOT NULL,
                       generation INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS root_floors (owner TEXT NOT NULL, scope TEXT NOT NULL,
                       root TEXT NOT NULL, reason TEXT NOT NULL, generation INTEGER NOT NULL,
                       PRIMARY KEY (owner, scope, root));
CREATE TABLE IF NOT EXISTS pending (key TEXT NOT NULL, digest TEXT NOT NULL, owner TEXT NOT NULL,
                       scope TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY (key, digest));
"""
_SUPPLIER_TABLE = """
CREATE TABLE IF NOT EXISTS supplier_floors (owner TEXT NOT NULL, supplier TEXT NOT NULL,
                       target TEXT NOT NULL, revision INTEGER NOT NULL, generation INTEGER NOT NULL,
                       PRIMARY KEY (owner, supplier, target))
"""
_RELEASE_TABLE = """
CREATE TABLE IF NOT EXISTS releases (owner TEXT NOT NULL, scope TEXT NOT NULL, root TEXT NOT NULL,
                       released_by TEXT, reason TEXT NOT NULL, generation INTEGER NOT NULL,
                       PRIMARY KEY (owner, scope, root))
"""
# Older code does not know these two tables and loses nothing by it. They are made when they are first needed.
_MADE_TABLE = "CREATE TABLE IF NOT EXISTS made_from (key TEXT NOT NULL, source TEXT NOT NULL, PRIMARY KEY (key, source))"
_SOURCE_TABLE = """
CREATE TABLE IF NOT EXISTS source_floors (owner TEXT NOT NULL, origin TEXT NOT NULL, lineage TEXT NOT NULL,
                       revision INTEGER NOT NULL, PRIMARY KEY (owner, origin, lineage))
"""
_MAX_CLAUSES = 64
MADE_FROM_TAKEN_BACK = "made from a record that was taken back"


class WorldError(Exception):
    """Refused. Nothing was written."""


class WithdrawalRefused(WorldError):
    """The caller supplied nothing here, and somebody else did. Nothing of theirs was touched.

    The attempt is noted, and the withdrawal stands for what the caller supplies later.
    """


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
    outcome: str  # imported, already_seen, conflict, withdrawn; bound records also revoked, unresolved, on_hold
    key: str


@dataclass(frozen=True)
class TakenBack:
    """The result of a withdrawal by a participant."""
    status: str               # withdrawn, or waiting when nothing of this kind has arrived yet
    keys: tuple[str, ...]     # the records of this participant that it covers
    still_supplied_by: tuple  # who else stands behind the same origin. None: a record without a supplier


def _supplier(provenance):
    return json.loads(provenance).get("supplier")


class World:
    """One private SQLite file. Each write is one serialized transaction."""

    def __init__(self, path, *, timeout=30.0):
        self._db = sqlite3.connect(str(path), timeout=timeout, isolation_level=None)
        self._before_commit = None  # Fault injection for tests only.
        self._whole = None           # The kind of transaction that a whole command runs in.
        self._index = Index(self._db)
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
        if row is None or row[0] not in _SCHEMAS:
            raise UnsupportedWorld(f"Unsupported world schema {row and row[0]!r}")

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def copy(self) -> World:
        """The same content in memory, to see what a change would do."""
        return self.snapshot()

    def snapshot(self) -> World:
        """The content of this moment in memory. The file stays as it is.

        While a slice is open, only the slice is copied, with all withdrawals and releases.
        """
        out = _Trial(":memory:")
        if self._index.sliced or isinstance(self._index, NoIndex):
            out._index = NoIndex()
        if not self._index.sliced:
            self._db.backup(out._db)
            return out
        out._db.execute("BEGIN")
        for name, statement in self._db.execute(
                "SELECT name, sql FROM main.sqlite_master WHERE type='table' AND sql IS NOT NULL").fetchall():
            if name.startswith(("ix_", "sqlite_")):
                continue
            out._db.execute(f"DROP TABLE IF EXISTS {name}")
            out._db.execute(statement)
            found = self._db.execute(f"SELECT * FROM {name}" + (
                " WHERE key IN (SELECT key FROM temp.ix_near)" if name == "made_from" else ""))
            out._db.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(found.description))})", found)
        out._db.execute("COMMIT")
        return out

    @property
    def crowded(self):
        """How many records of an unknown form made the last request read the whole journal, or None."""
        return self._index.crowded

    @contextmanager
    def one_state(self, writes=False):
        """Every read in the block sees the same state, whatever other processes do meanwhile.

        A reader lets other readers in, and a writer waits for its end before it commits. With
        ``writes`` other writers wait from the start, so what was read still holds when it is
        written about. If the block raises, nothing of it is stored. So do not catch an error of the
        journal inside the block and go on: the half that was done would then be stored.
        """
        if self._whole:
            raise WorldError("A command has one state")
        self._db.execute("BEGIN IMMEDIATE" if writes else "BEGIN")
        self._whole = "write" if writes else "read"
        try:
            yield
            self._whole = None
            self._db.execute("COMMIT")
        except BaseException:
            self._whole = None
            self._db.execute("ROLLBACK")
            self._index.ended(False)
            raise

    @contextmanager
    def _transaction(self, hook=True):
        if self._whole == "read":
            raise WorldError("This block only reads")
        if self._whole:                       # one_state() begins, commits and takes back.
            yield from self._changes(hook)
            self._index.ended(True)
            return
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield from self._changes(hook)
            self._db.execute("COMMIT")
        except BaseException:
            self._db.execute("ROLLBACK")
            self._index.ended(False)
            raise
        self._index.ended(True)

    def _changes(self, hook):
        if hook and self._index.begin():         # Built just now. The holds of an old journal are marked once.
            for owner, in self._db.execute("SELECT DISTINCT owner FROM main.records").fetchall():
                self._mark_holds(owner)
        yield
        if hook:
            self._index.finish()
            if self._before_commit is not None:
                self._before_commit()

    # The slice ---------------------------------------------------------------
    @contextmanager
    def near(self, owner, scope, fill):
        """Run the block on the records that ``fill(near)`` reaches, and all that decides about them.

        ``fill`` gets a ``Near`` of index.py. It must reach everything that the block asks about.
        Without a current index the block reads the whole journal and gives the same result. The
        value of the ``with`` says whether there is a slice.
        """
        opened = self._index.open(owner, scope, fill)
        try:
            yield self._index.sliced
        finally:
            if opened:
                self._index.close()

    def _reach(self, owner, scope, *wanted):
        return self.near(owner, scope, lambda near: near.reach(wanted))

    def _reach_new(self, key, kind, scope, payload, origins):
        """A slice with everything that decides about a record that is about to get these origins."""
        content = origins["content"] or (digest(payload) if kind == "observation" else None)
        root = [] if origins["root"] is None else [[origins["root"]]]
        wanted = [*links(key.text, payload, content, [*root, *origins["clauses"]]),
                  *(("line", line_of(k)) for k in origins["upstream"])]

        def fill(near):
            near.expect(key.text, payload)
            near.reach(wanted)
        return self.near(key.owner, scope, fill)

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
        withdrawn = floor is not None and key.revision <= floor[0]
        row = self._db.execute("SELECT digest FROM main.records WHERE key=?", (text,)).fetchone()
        if row and withdrawn:
            return Admitted("withdrawn", text)
        if row:
            if row[0] == value:
                return Admitted("already_seen", text)
            self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                             (text, value, "conflict", generation))
            return Admitted("conflict", text)
        self._db.execute(
            "INSERT INTO main.records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (text, key.owner, key.store, key.schema, lineage, key.revision, kind, scope,
             state, value, canonical(payload), canonical(provenance), generation))
        self._index.file(text, key.owner, scope, lineage, key.revision, kind, payload)
        # Stored in any case, so that a copy of it is found whatever came first.
        return Admitted("withdrawn" if withdrawn else "imported", text)

    def admit(self, key: Key, kind, scope, payload, provenance, state="proposed") -> Admitted:
        """Admit one record. Provenance names the reader, verifier and policy versions."""
        self._check_provenance(provenance)
        bare = dict(root=None, upstream=[], clauses=[], content=None)
        with self._transaction():
            if self._index.sliced:                    # The caller reads on after this write.
                with self._reach_new(key, kind, scope, payload, bare):
                    pass
            generation = self._bump()
            admitted = self._admit(key, kind, scope, payload, provenance, state, generation)
            return self._unless_taken_back(admitted, key.owner)

    @staticmethod
    def _check_provenance(provenance):
        if type(provenance) is not dict or "provider" not in provenance:
            raise WorldError("Provenance must name the provider")
        if "supplier" in provenance:
            _text(provenance["supplier"], "supplier")

    def _unless_taken_back(self, admitted, owner):
        """Stored in any case, so that the state does not depend on the order of arrival."""
        if admitted.outcome != "imported":
            return admitted
        with self._reach(owner, None, ("line", line_of(admitted.key))):
            gone = admitted.key in self._taken_back(owner)
        return Admitted("withdrawn", admitted.key) if gone else admitted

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
                "SELECT key, origin, state FROM main.records WHERE key IN (?, ?)",
                (key.text, evidence_key.text))}
            if key.text not in rows or evidence_key.text not in rows:
                raise WorldError("Both records must be admitted")
            if rows[evidence_key.text][1] == rows[key.text][1]:
                raise WorldError("Promotion needs evidence from an independent origin")
            self._bump()
            self._db.execute("UPDATE main.records SET state='supported' WHERE key=?", (key.text,))

    def withdraw(self, owner, origin, lineage, revision, *, by=None) -> tuple[str, ...] | TakenBack:
        """Revoke one lineage through a revision. Return the keys that became inactive.

        Withdrawing an observation that is bound directly to a root revokes the root, so its
        copies and derivatives fall with it. Withdrawing a derivative removes only that record.
        by: the participant that calls, see ``revoke_root``.
        """
        if by is not None:
            return self._take_back(owner, by, ["source", origin, lineage], revision)
        return self._floor(owner, origin, lineage, revision, True)

    def remove_alias(self, owner, origin, lineage, revision, *, by=None) -> tuple[str, ...] | TakenBack:
        """Delete one record name for good and leave its source alone, if another record shows it."""
        if by is not None:
            return self._take_back(owner, by, ["name", origin, lineage], revision)
        return self._floor(owner, origin, lineage, revision, False)

    def _floor(self, owner, origin, lineage, revision, source):
        _text(lineage, "lineage")
        with self._transaction(), self._reach(owner, None, ("line", lineage)):
            self._bump()
            # Before the early return: a name that was only removed can still be withdrawn later.
            if source:
                self._db.execute(_SOURCE_TABLE)
                self._db.execute(
                    "INSERT INTO source_floors VALUES (?, ?, ?, ?) ON CONFLICT(owner, origin, lineage) "
                    "DO UPDATE SET revision=MAX(revision, excluded.revision)", (owner, origin, lineage, revision))
                for scope, root in self._own_roots(owner, origin, lineage, revision):
                    self._revoke(owner, scope, root, "original withdrawn")
            row = self._db.execute(
                "SELECT revision FROM floors WHERE owner=? AND origin=? AND lineage=?",
                (owner, origin, lineage)).fetchone()
            self._mark_holds(owner)
            if row and row[0] >= revision:
                return ()
            self._db.execute(
                "INSERT INTO floors VALUES (?, ?, ?, ?) ON CONFLICT(owner, origin, lineage) "
                "DO UPDATE SET revision=excluded.revision", (owner, origin, lineage, revision))
            return tuple(r[0] for r in self._db.execute(
                "SELECT key FROM records WHERE owner=? AND origin=? AND lineage=? "
                "AND revision<=? ORDER BY key", (owner, origin, lineage, revision)))

    def latest(self, owner, origin, lineage) -> int:
        """Highest revision ever stored or withdrawn for one lineage, 0 when there is none."""
        with self._reach(owner, None, ("line", lineage)):
            return self._db.execute(
                "SELECT MAX(COALESCE((SELECT MAX(revision) FROM records WHERE owner=?1 AND origin=?2 "
                "AND lineage=?3), 0), COALESCE((SELECT revision FROM floors WHERE owner=?1 AND origin=?2 "
                "AND lineage=?3), 0))", (owner, origin, lineage)).fetchone()[0]

    def provenance(self, key) -> dict:
        """The provenance stored with one record, by key text. Empty when there is no such record."""
        row = self._db.execute("SELECT provenance FROM main.records WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else {}

    def payload(self, key) -> dict:
        """What one stored record says, by key text, also after a withdrawal. For names, not as evidence."""
        row = self._db.execute("SELECT payload FROM main.records WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else {}

    # Evidence roots ----------------------------------------------------------
    def _schema(self):
        return self._db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0]

    @property
    def rooted(self):
        return self._schema() != SCHEMA

    def _at_least(self, schema):
        return _SCHEMAS.index(self._schema()) >= _SCHEMAS.index(schema)

    def _has(self, table):
        return self._db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None

    def _enable(self, schema):
        """Raise the format of the file, never lower it, and create the tables that belong to it."""
        now, wanted = _SCHEMAS.index(self._schema()), _SCHEMAS.index(schema)
        if now < wanted:
            for table in (*_ROOT_TABLES.split(";")[:-1], _SUPPLIER_TABLE, _RELEASE_TABLE)[:2 + wanted]:
                self._db.execute(table)
            self._db.execute("UPDATE meta SET value=? WHERE key='schema'", (schema,))

    def _own_roots(self, owner, origin, lineage, revision):
        if not self.rooted:
            return []
        return sorted({(scope, json.loads(c)[0][0]) for scope, c in self._db.execute(
            "SELECT r.scope, b.clauses FROM records r JOIN bindings b ON b.key=r.key WHERE r.owner=? "
            "AND r.origin=? AND r.lineage=? AND r.revision<=? AND b.original=1",
            (owner, origin, lineage, revision))})

    def bound_to(self, key) -> list[list[str]]:
        """The support sets of one record, by key text. Empty when it is not bound."""
        row = self.rooted and self._db.execute("SELECT clauses FROM main.bindings WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else []

    def _revoke(self, owner, scope, root, reason):
        self._enable(ROOTED_SCHEMA)
        self._db.execute("INSERT OR IGNORE INTO root_floors VALUES (?, ?, ?, ?, ?)",
                         (owner, scope, root, reason, self._bump()))

    def revoke_root(self, owner, scope, root, reason="source withdrawn", *, by=None) -> TakenBack | None:
        """Permanently withdraw one origin in one scope, whether or not anything has arrived.

        by: the participant that calls. It takes back its own word only and gets a ``TakenBack``,
        which names the others behind the origin. If only others supplied it, the call raises
        ``WithdrawalRefused``. Without ``by`` the local owner withdraws the whole origin.
        """
        for value, label in ((owner, "owner"), (scope, "scope"), (root, "root"), (reason, "reason")):
            _text(value, label)
        if by is not None:
            return self._take_back(owner, by, ["root", scope, root], 0)
        with self._transaction(), self._reach(owner, scope, ("show", root)):
            self._revoke(owner, scope, root, reason)
            self._mark_holds(owner)

    # Copies of withdrawn origins ---------------------------------------------------
    def release_root(self, owner, scope, root, reason, *, released_by=None):
        """Let one origin count although its content equals that of a withdrawn origin.

        This is a decision of the local owner, so there is no ``by`` for a participant.
        released_by: the recorded name of the person. The first release stays, also against
        later copies and before the origin arrives. A withdrawal of this origin still wins.
        """
        for value, label in ((owner, "owner"), (scope, "scope"), (root, "root"), (reason, "reason")):
            _text(value, label)
        if released_by is not None:
            _text(released_by, "name of the person")
        with self._transaction():
            self._enable(HELD_SCHEMA)
            self._db.execute("INSERT OR IGNORE INTO releases VALUES (?, ?, ?, ?, ?, ?)",
                             (owner, scope, root, released_by, reason, self._bump()))

    def _released(self, owner, scope):
        return {} if not self._at_least(HELD_SCHEMA) else {
            root: {"released_by": who, "reason": reason} for root, who, reason in self._db.execute(
                "SELECT root, released_by, reason FROM releases WHERE owner=? AND scope=? ORDER BY root", (owner, scope))}

    def _held(self, owner, scope, present=None) -> dict:
        """{origin on hold: {withdrawn origin with equal content: who withdrew it}}. None is the local owner.

        A withdrawal by the owner holds every other origin with that content. A withdrawal by
        a participant never holds what the owner supplied. An owner's withdrawal of an origin
        does not either, when participants alone gave it more than one content: otherwise one of
        them could silence the owner by sending the owner's text under a withdrawn root.
        """
        if not self.rooted:
            return {}
        floors = self._revoked(owner, scope)
        rows = {}
        if floors or self._at_least(SUPPLIED_SCHEMA):
            gone = self._taken_back(owner, False)
            for key, p, origin, lineage, revision, c, content in self._db.execute(
                    "SELECT r.key, r.provenance, r.origin, r.lineage, r.revision, b.clauses, b.content FROM records r "
                    "JOIN bindings b ON b.key=r.key WHERE r.owner=? AND r.scope=? AND b.original=1", (owner, scope)):
                rows.setdefault(json.loads(c)[0][0], []).append(
                    (key in gone, _supplier(p), (origin, lineage), revision, content))
        if not floors and not any(row[0] for found in rows.values() for row in found):
            return {}
        present = self._present(owner, scope) if present is None else present
        withdrawn = {}              # content: [(origin, who withdrew it, does it reach the owner, {name: revision})]
        for root, found in rows.items():
            if root not in floors and root in present:
                continue            # Somebody still stands behind it.
            contents = {content for *_, content in found}
            for by in {None} if root in floors else {who for back, who, *_ in found if back}:
                own = [row for row in found if row[1] == by]
                for content in contents if root in floors else {row[4] for row in own if row[0]}:
                    withdrawn.setdefault(content, []).append((
                        root, by, root in floors and (len(contents) == 1 or any(row[4] == content for row in own)),
                        {name: revision for _, _, name, revision, c in sorted(own, key=lambda row: row[3], reverse=True)
                         if c == content}))
        out, released = {}, self._released(owner, scope)
        for root, contents in present.items():
            if root in floors or root in released or len(contents) != 1:
                continue
            live = [row for row in rows.get(root, ()) if not row[0]]
            for other, by, reaches_owner, names in withdrawn.get(next(iter(contents)), ()):
                if other == root or (not reaches_owner and any(who is None for _, who, *_ in live)):
                    continue
                # The same supplier says it again under the same name. That is no copy.
                if any(who == by and revision > names.get(name, revision) for _, who, name, revision, _ in live):
                    continue
                out.setdefault(root, {}).setdefault(other, set()).add(by)
        return {root: {other: sorted(who, key=lambda w: (w is None, w or "")) for other, who in sorted(found.items())}
                for root, found in sorted(out.items())}

    def _mark_holds(self, owner):
        """Older code would count what is on hold, so the first hold of each kind changes the format of the file.

        For what was made from a taken-back record the format changes also when it still counts because another
        record says the same. That one can fall later, and older code could not know what depends on it.
        """
        if self.rooted and not self._at_least(HELD_SCHEMA) and any(self._held(owner, scope) for scope, in self._db.execute(
                "SELECT DISTINCT scope FROM records WHERE owner=?", (owner,)).fetchall()):
            self._enable(HELD_SCHEMA)
        if self.rooted and not self._at_least(TRACED_SCHEMA) and self._sources_taken_back(owner):
            self._enable(TRACED_SCHEMA)

    # What was made from a record that was taken back --------------------------------------
    def _sources_taken_back(self, owner, key=None) -> dict:
        """{record: who took it back} of the derivatives that something was made from. None is the local owner.

        key: only of those that this one record was made from, directly or further on.
        An original is left out. What was made from it stands and falls with its origin, for which
        somebody else can still stand. ``remove_alias`` takes only a name and is left out as well.
        """
        own = {(o, l): r for o, l, r in (self._db.execute(
            "SELECT origin, lineage, revision FROM source_floors WHERE owner=?", (owner,)) if self._has("source_floors") else ())}
        theirs = {(who, target): r for who, target, r in (self._db.execute(
            "SELECT supplier, target, revision FROM supplier_floors WHERE owner=?", (owner,))
            if self._at_least(SUPPLIED_SCHEMA) else ())}
        if not own and not theirs or not self._has("made_from"):
            return {}
        out, sources = {}, "SELECT source FROM made_from" if key is None else (
            "WITH RECURSIVE up(source) AS (SELECT source FROM made_from WHERE key=?2 "
            "UNION SELECT m.source FROM made_from m JOIN up ON m.key=up.source) SELECT source FROM up")
        for source, origin, lineage, revision, p in self._db.execute(
                "SELECT r.key, r.origin, r.lineage, r.revision, r.provenance FROM records r JOIN bindings b ON b.key=r.key "
                f"WHERE r.owner=?1 AND b.original=0 AND r.key IN ({sources})", (owner, *([key] if key else []))):
            supplier = _supplier(p)
            who = [supplier] if theirs.get((supplier, canonical(["source", origin, lineage])), -1) >= revision else []
            who += [None] if own.get((origin, lineage), -1) >= revision else []
            if who:
                out[source] = who
        return out

    def _set_aside(self, owner, best):
        """Put on hold what rests on a record that was taken back, unless something that stands says the same.

        Worked out from the bottom: at first only what was not made from such a record stands.
        Records that support each other in a circle therefore never do.
        """
        gone = self._sources_taken_back(owner)
        if not gone:
            return
        sources, made = {}, {}
        for key, source in self._db.execute("SELECT m.key, m.source FROM made_from m JOIN records r ON r.key=m.key "
                                            "WHERE r.owner=? ORDER BY m.key, m.source", (owner,)):
            sources.setdefault(key, []).append(source)
            made.setdefault(source, []).append(key)
        waiting, todo = set(), sorted(gone)
        while todo:                                          # Everything further on.
            new = set(made.get(todo.pop(), ())) - waiting
            waiting |= new
            todo.extend(new)
        live, same = {}, {}
        for item in best.values():
            if item["state"] not in ("on_hold", "disputed"):
                live[item["key"]] = item
            if item["state"] == "supported":                 # An idea or a disputed record replaces nothing.
                same.setdefault((item["scope"], item["digest"]), []).append(item["key"])
        if not waiting & set(live):
            return
        doubtful, instead = set(gone) | waiting, {}
        for source in {source for key in waiting for source in sources[key]} & doubtful:
            scope, value = self._db.execute("SELECT scope, digest FROM records WHERE key=?", (source,)).fetchone()
            instead[source] = [other for other in same.get((scope, value), ()) if self.bound_to(other) == self.bound_to(source)]

        def rests(source):
            return source not in doubtful or any(other not in doubtful for other in instead[source])
        progress = True
        while progress:
            new = {key for key in waiting if all(map(rests, sources[key]))}
            waiting -= new
            doubtful -= new - set(gone)                      # What was taken back itself stays so.
            progress = bool(new)

        causes = {key: [] for key in waiting}                # Which records at the beginning, sorted.
        for first in sorted(source for source in gone if not rests(source)):
            reached, todo = set(), [first]
            while todo:
                new = {key for key in made.get(todo.pop(), ()) if key in waiting} - reached
                reached |= new
                todo.extend(key for key in new if key in made and key not in gone and not rests(key))
            for key in reached:
                causes[key].append({"record": first, "taken_back_by": gone[first]})
        for key in waiting & set(live):
            live[key].update(state="on_hold", reason=MADE_FROM_TAKEN_BACK, made_from=causes[key])

    # Suppliers -----------------------------------------------------------------
    def _take_back(self, owner, by, target, revision) -> TakenBack:
        """Remember a withdrawal for one participant, whoever supplied the target."""
        _text(by, "name of the caller")
        kind, place, name = target
        _text(name, "root" if kind == "root" else "lineage")
        with self._transaction(), self._reach(
                owner, place if kind == "root" else None, ("show" if kind == "root" else "line", name)):
            generation = self._bump()
            self._enable(SUPPLIED_SCHEMA)
            self._db.execute(
                "INSERT INTO supplier_floors VALUES (?, ?, ?, ?, ?) ON CONFLICT(owner, supplier, target) "
                "DO UPDATE SET revision=MAX(revision, excluded.revision)",
                (owner, by, canonical(target), revision, generation))
            originals = self._originals(owner)
            if kind == "root":
                hit = [(key, who) for key, who, scope, root in originals if (scope, root) == (place, name)]
                roots = {(place, name)}
            else:
                hit = [(key, _supplier(p)) for key, p in self._db.execute(
                    "SELECT key, provenance FROM records WHERE owner=? AND origin=? AND lineage=? AND revision<=?",
                    (owner, place, name, revision))]
                keys = {key for key, who in hit if who == by}
                roots = {(scope, root) for key, _, scope, root in originals if key in keys and kind == "source"}
            mine = tuple(sorted(key for key, who in hit if who == by))
            refused = bool(hit) and not mine
            if refused:
                note = canonical(["withdrawal", by, target, revision])
                self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                                 (note, digest(note), "withdrawal_refused", generation))
            for scope, in self._db.execute("SELECT DISTINCT scope FROM pending WHERE owner=?", (owner,)).fetchall():
                self._settle(owner, scope, generation)    # An origin can count again without a withdrawn rival.
            gone = self._taken_back(owner)
            live = {r["key"] for r in self.project(owner)["records"]}
            others = {who for key, who, scope, root in originals
                      if (scope, root) in roots and key in live and key not in gone and who != by}
            self._mark_holds(owner)
        if refused:
            raise WithdrawalRefused("Only the supplier or the local owner can withdraw this")
        return TakenBack("withdrawn" if mine else "waiting", mine, tuple(sorted(others, key=lambda w: (w is None, w or ""))))

    def _originals(self, owner):
        """(key, supplier, scope, root) of every observation that is bound directly to a root."""
        return [(key, _supplier(p), scope, json.loads(c)[0][0]) for key, p, scope, c in self._db.execute(
            "SELECT r.key, r.provenance, r.scope, b.clauses FROM records r JOIN bindings b ON b.key=r.key "
            "WHERE r.owner=? AND b.original=1", (owner,))]

    def originals(self, owner, scope) -> list[dict]:
        """Every stored original observation of one scope, the withdrawn ones too. For names, not as evidence."""
        self._index.fresh()
        return [{"key": key, "supplier": _supplier(p), "root": json.loads(c)[0][0], "payload": json.loads(payload)}
                for key, p, payload, c in (self._db.execute(
                    "SELECT r.key, r.provenance, r.payload, b.clauses FROM records r JOIN bindings b ON b.key=r.key "
                    "WHERE r.owner=? AND r.scope=? AND b.original=1 ORDER BY r.key", (owner, scope)) if self.rooted else ())]

    def _taken_back(self, owner, replaced=True) -> set:
        """Keys of the records that their own supplier withdrew. Worked out from what is stored.

        replaced: with the older revisions that the same supplier had put a withdrawn one over.
        """
        return self._withdrawn_by_suppliers(owner, replaced)[0]

    def _withdrawn_by_suppliers(self, owner, replaced=True) -> tuple[set, set]:
        """The keys of ``_taken_back``, and those of them that are originals taken back as a source, not only by name."""
        if not self._at_least(SUPPLIED_SCHEMA):
            return set(), set()
        floors = {(who, target): revision for who, target, revision in self._db.execute(
            "SELECT supplier, target, revision FROM supplier_floors WHERE owner=?", (owner,))}
        out, named, newest = set(), set(), {}
        rows = [(key, origin, lineage, revision, _supplier(p)) for key, origin, lineage, revision, p in self._db.execute(
            "SELECT key, origin, lineage, revision, provenance FROM records WHERE owner=?", (owner,))]
        for key, origin, lineage, revision, who in rows:
            for kind in ("source", "name"):
                if floors.get((who, canonical([kind, origin, lineage])), -1) >= revision:
                    out.add(key)
                    if kind == "source":
                        named.add(key)
        originals = self._originals(owner)
        # A withdrawn source takes the other names that this participant gave it.
        roots = {(who, scope, root) for key, who, scope, root in originals
                 if key in named or (who, canonical(["root", scope, root])) in floors}
        sources = {key for key, who, scope, root in originals if (who, scope, root) in roots}
        out |= sources
        if not replaced:
            return out, sources
        for key, origin, lineage, revision, who in rows:
            if key in out:
                newest[origin, lineage, who] = max(revision, newest.get((origin, lineage, who), -1))
        # A revision that the same participant had already replaced does not return.
        return out | {key for key, origin, lineage, revision, who in rows
                      if revision < newest.get((origin, lineage, who), -1)}, sources

    def _clauses(self, owner, scope, kind, root, upstream, clauses, quorum):
        """Resolve the support sets of one record, or None when its origin is unknown."""
        if sum((root is not None, bool(upstream), bool(clauses))) != 1:
            return None
        if type(quorum) is not int or quorum < 1:
            raise WorldError("The quorum must be a positive integer")
        if root is not None:
            _text(root, "root")
            if kind != "observation" or quorum != 1:
                raise WorldError("Only an observation can be an origin")
            return [[root]], True, None, 1
        if upstream:
            parts, contents = [], []
            for key in upstream:
                row = self._db.execute(
                    "SELECT b.clauses, b.content, r.scope, r.owner, b.quorum FROM main.bindings b JOIN main.records r "
                    "ON r.key=b.key WHERE b.key=?", (key,)).fetchone()
                if row is None or row[2] != scope or row[3] != owner:
                    return None
                parts.append(json.loads(row[0]))
                contents.append(row[1])
                quorum = max(quorum, row[4])
            if prod(map(len, parts)) > _MAX_CLAUSES ** 2:          # Checked before they are combined.
                raise WorldError("Too many support sets")
            joined = {tuple(sorted(set().union(*choice))) for choice in product(*parts)}
            if len(joined) > _MAX_CLAUSES:
                raise WorldError("Too many support sets")
            one = len(joined) == 1 and len(next(iter(joined))) == 1            # Several names of one origin.
            content = contents[0] if len(contents) == 1 or one and len(set(contents)) == 1 else None
            return [list(c) for c in sorted(joined)], False, content, quorum
        # Known once it has arrived, also when it was withdrawn or replaced since. Whether it counts is decided later.
        known = {*self._present(owner, scope), *(root for _, _, sc, root in self._originals(owner) if sc == scope)}
        found = {tuple(sorted(set(c))) for c in clauses}
        if len(found) > _MAX_CLAUSES:
            raise WorldError("Too many support sets")
        for c in found:
            if len(c) < quorum:
                raise WorldError("A support set has fewer independent origins than the quorum")
            if not set(c) <= known:
                return None
        return [list(c) for c in sorted(found)], False, None, quorum

    def _bind(self, key, owner, scope, kind, value, root, upstream, clauses, quorum, content, generation):
        """Attach the origins of one stored record. A binding never changes."""
        resolved = self._clauses(owner, scope, kind, root, upstream, clauses, quorum)
        if resolved is None:
            self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                             (key, value, "unresolved_root", generation))
            return "unresolved"
        support, original, inherited, quorum = resolved
        content = content if content is not None else inherited
        if kind == "observation" and content is None:
            content = value
        row = (key, int(original), quorum, content, canonical(support))
        old = self._db.execute(
            "SELECT key, original, quorum, content, clauses FROM main.bindings WHERE key=?", (key,)).fetchone()
        if old is not None:
            if old == row:
                return "already_seen"
            self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                             (key, digest(row), "binding_conflict", generation))
            return "conflict"
        self._db.execute("INSERT INTO main.bindings VALUES (?, ?, ?, ?, ?, ?)", (*row, generation))
        self._index.file_origins(key, owner, scope, line_of(key), kind, original, content, support, value, upstream)
        if upstream:
            self._db.execute(_MADE_TABLE)
            self._db.executemany("INSERT INTO made_from VALUES (?, ?)", [(key, source) for source in sorted(set(upstream))])
            if self._sources_taken_back(owner, key):
                self._enable(TRACED_SCHEMA)
        return "bound"

    def admit_evidence(self, key: Key, kind, scope, payload, provenance, state="proposed", *,
                       root=None, upstream=(), clauses=(), quorum=1, content=None) -> Admitted:
        """Admit one record together with its origins: exactly one of root, upstream, clauses.

        root: the canonical origin of an original observation, resolved by trusted local
        provenance, never by the sender's record name. upstream: keys of bound records in the
        same scope this one was made from. clauses: complete sets of origins of a lesson,
        each with at least ``quorum`` of them. content: the normalized evidence, by which two
        records of one origin are compared. An unknown origin is quarantined. A record that names
        its sources waits there and is admitted when they arrive.
        """
        self._check_provenance(provenance)
        upstream = [k.text if isinstance(k, Key) else k for k in upstream]
        origins = dict(root=root, upstream=upstream, clauses=[sorted(set(c)) for c in clauses], quorum=quorum,
                       content=None if content is None else digest(content))
        with self._transaction(), self._reach_new(key, kind, scope, payload, origins):
            self._enable(ROOTED_SCHEMA)
            generation = self._bump()
            admitted = self._admit_bound(key, kind, scope, payload, provenance, state, origins, generation)
            if admitted.outcome == "unresolved" and (upstream or clauses):
                self._db.execute("INSERT OR IGNORE INTO pending VALUES (?, ?, ?, ?, ?)", (
                    key.text, digest(payload), key.owner, scope, canonical([kind, payload, provenance, state, origins])))
            elif admitted.outcome in ("imported", "revoked", "withdrawn"):
                self._settle(key.owner, scope, generation)
            admitted = self._unless_taken_back(admitted, key.owner)
            if admitted.outcome == "imported" and kind == "observation":
                held = self._held(key.owner, scope)           # Nothing outside this scope has changed.
                if held:
                    self._enable(HELD_SCHEMA)
                if {r for c in self.bound_to(key.text) for r in c} & set(held):
                    return Admitted("on_hold", key.text)
            if admitted.outcome == "withdrawn":
                self._mark_holds(key.owner)               # Its content is known only now.
            elif admitted.outcome == "imported" and upstream and self._sources_taken_back(key.owner, key.text) and any(
                    r["key"] == key.text and "reason" in r for r in self.project(key.owner, scope)["records"]):
                return Admitted("on_hold", key.text)
            return admitted

    def _admit_bound(self, key, kind, scope, payload, provenance, state, origins, generation):
        self._db.execute("SAVEPOINT evidence")
        admitted = self._admit(key, kind, scope, payload, provenance, state, generation)
        done = lambda outcome: self._db.execute("RELEASE evidence") and Admitted(outcome, key.text)
        if admitted.outcome == "conflict" or admitted.outcome == "withdrawn" and self._db.execute(
                "SELECT 1 FROM main.bindings WHERE key=?", (key.text,)).fetchone():
            return done(admitted.outcome)
        if admitted.outcome == "already_seen" and self._db.execute(
                "SELECT 1 FROM main.bindings WHERE key=?", (key.text,)).fetchone() is None:
            return done("unresolved")                       # an old record is bound through bind() only
        bound = self._bind(key.text, key.owner, scope, kind, digest(payload), generation=generation, **origins)
        if bound == "unresolved":
            self._db.execute("ROLLBACK TO evidence")
            self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                             (key.text, digest(payload), "unresolved_root", generation))
            return done("unresolved")
        if bound == "conflict":
            return done("conflict")
        roots = {r for c in json.loads(self._db.execute(
            "SELECT clauses FROM main.bindings WHERE key=?", (key.text,)).fetchone()[0]) for r in c}
        if admitted.outcome == "withdrawn":
            # The owner withdrew it before it came. A source goes with its origin, as in the other order.
            for sc, own in self._own_roots(key.owner, key.store, key.store + "/" + key.record, self._meant(key)):
                self._revoke(key.owner, sc, own, "original withdrawn")
            return done("withdrawn")
        if kind == "observation" and roots & self._revoked(key.owner, scope):
            return done("revoked")
        return done(admitted.outcome)

    def _meant(self, key):
        """Up to which revision the owner withdrew this as a source, and not only its name. -1 for never."""
        row = self._has("source_floors") and self._db.execute(
            "SELECT revision FROM source_floors WHERE owner=? AND origin=? AND lineage=?",
            (key.owner, key.store, key.store + "/" + key.record)).fetchone()
        return row[0] if row else -1

    def _settle(self, owner, scope, generation):
        """Try waiting records again, so that the order of arrival does not matter."""
        progress = True
        while progress:
            progress = False
            for text, value, body in self._db.execute(
                    "SELECT key, digest, body FROM pending WHERE owner=? AND scope=? ORDER BY key, digest",
                    (owner, scope)).fetchall():
                kind, payload, provenance, state, origins = json.loads(body)
                key = Key(*json.loads(text))
                with self._reach_new(key, kind, scope, payload, origins):
                    now = self._admit_bound(key, kind, scope, payload, provenance, state, origins, generation)
                if now.outcome != "unresolved":
                    self._db.execute("DELETE FROM pending WHERE key=? AND digest=?", (text, value))
                    self._db.execute("DELETE FROM quarantine WHERE key=? AND digest=? "
                                     "AND reason='unresolved_root'", (text, value))
                    progress = True

    def bind(self, key: Key, *, root=None, upstream=(), clauses=(), quorum=1, content=None) -> str:
        """Give a record from before v2 its origins, resolved from trusted local provenance."""
        origins = dict(root=root, upstream=[k.text if isinstance(k, Key) else k for k in upstream], clauses=clauses,
                       quorum=quorum, content=None if content is None else digest(content))
        with self._transaction():
            self._enable(ROOTED_SCHEMA)
            row = self._db.execute(
                "SELECT owner, scope, kind, digest, payload FROM main.records WHERE key=?", (key.text,)).fetchone()
            if row is None:
                raise WorldError("Unknown record")
            with self._reach_new(key, row[2], row[1], json.loads(row[4]), origins):
                generation = self._bump()
                outcome = self._bind(key.text, *row[:4], generation=generation, **origins)
                if outcome == "bound":
                    self._settle(row[0], row[1], generation)
                    self._mark_holds(row[0])
            return outcome

    def _revoked(self, owner, scope):
        return {r for r, in self._db.execute(
            "SELECT root FROM root_floors WHERE owner=? AND scope=?", (owner, scope))}

    def _present(self, owner, scope):
        """{root: set of contents} over the current originals.

        Only an original says that its origin is there and what it contains. What was made from it says
        neither, so it falls with the origin. One exception: when an original has only lost its name
        (``remove_alias``), what was made from it still stands for the origin.
        """
        floors = {(o, l): r for o, l, r in self._db.execute(
            "SELECT origin, lineage, revision FROM floors WHERE owner=?", (owner,))}
        newest, last, (gone, sources) = {}, {}, self._withdrawn_by_suppliers(owner)
        rows = [(key, origin, lineage, revision, json.loads(clauses), content, original)
                for key, origin, lineage, revision, clauses, content, original in self._db.execute(
                "SELECT r.key, r.origin, r.lineage, r.revision, b.clauses, b.content, b.original FROM records r JOIN bindings b "
                "ON b.key=r.key WHERE r.owner=? AND r.scope=? AND r.kind='observation' "
                "ORDER BY r.generation, r.key", (owner, scope))]
        for key, origin, lineage, revision, clauses, content, original in rows:
            if key not in gone and revision > floors.get((origin, lineage), -1) and revision >= newest.get(lineage, (-1,))[0]:
                newest[lineage] = revision, clauses, content, original
            if revision >= last.get(lineage, (-1,))[0]:
                last[lineage] = revision, clauses
        out, made, nameless = {}, set(), {}
        for _, clauses, content, original in newest.values():
            if original:
                out.setdefault(clauses[0][0], set()).add(content)
            elif len(clauses) == 1 and len(clauses[0]) == 1:
                made.add(clauses[0][0])
        if made - set(out):
            for key, origin, lineage, revision, clauses, content, original in rows:
                # Neither taken back as a source nor replaced by a revision with another origin.
                if original and clauses[0][0] in made and key not in sources and last[lineage][1] == clauses:
                    nameless.setdefault(clauses[0][0], set()).add(content)
        return {**nameless, **out}

    def evidence(self, owner, scope) -> dict:
        """Active, disputed, revoked and held origins of one scope, and records without a known origin.

        held: the origins on hold, each with the withdrawn origins of equal content and who withdrew
        them. released: the origins that the owner let count again, with the name and the reason.
        """
        self._index.fresh()
        if not self.rooted:
            return {"active": {}, "disputed": [], "revoked": [], "held": {}, "released": {}, "unbound": [
                r["key"] for r in self.project(owner, scope)["records"]]}
        revoked, present = self._revoked(owner, scope), self._present(owner, scope)
        bound, gone = {k for k, in self._db.execute("SELECT key FROM bindings")}, self._taken_back(owner, False)
        # An origin that all its suppliers took back is withdrawn, until somebody new supplies it.
        left = {root for key, _, sc, root in self._originals(owner) if key in gone and sc == scope} - set(present)
        held = self._held(owner, scope, present)
        return {"active": {r: next(iter(c)) for r, c in sorted(present.items())
                           if len(c) == 1 and r not in revoked and r not in held},
                "held": held, "released": self._released(owner, scope),
                "disputed": sorted(r for r, c in present.items() if len(c) > 1 and r not in revoked),
                "revoked": sorted(revoked | left),
                "unbound": [r["key"] for r in self.project(owner, scope)["records"] if r["key"] not in bound]}

    # Projection ------------------------------------------------------------
    def project(self, owner, scope=None) -> dict:
        """Rebuild the active state: highest live revision per lineage, above floors."""
        self._index.fresh()
        floors = {(o, l): r for o, l, r in self._db.execute(
            "SELECT origin, lineage, revision FROM floors WHERE owner=?", (owner,))}
        best, gone = {}, self._taken_back(owner)
        for key, origin, lineage, revision, kind, sc, state, value, payload in self._db.execute(
                "SELECT key, origin, lineage, revision, kind, scope, state, digest, payload "
                "FROM records WHERE owner=? ORDER BY key", (owner,)):
            if scope is not None and sc != scope:
                continue
            if key in gone or revision <= floors.get((origin, lineage), -1):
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
        if self.rooted:
            self._apply_roots(owner, best)
            self._set_aside(owner, best)
        return {"records": [best[k] for k in sorted(best)], "conflicts": conflicts}

    def _apply_roots(self, owner, best):
        """Drop bound records without a live support set. A superseded revision never returns.

        A record that would stand if its origins were not on hold stays visible as ``on_hold``.
        What was made from an older text of its origin does not stand. An observation is then ``disputed``.
        """
        bindings = {k: (q, json.loads(c), content) for k, q, c, content in self._db.execute(
            "SELECT key, quorum, clauses, content FROM bindings")}
        states = {}
        for lineage, item in list(best.items()):
            if item["key"] not in bindings:
                continue
            scope = item["scope"]
            if scope not in states:
                present, revoked = self._present(owner, scope), self._revoked(owner, scope)
                sound = {r for r, c in present.items() if len(c) == 1} - revoked
                states[scope] = sound - set(self._held(owner, scope, present)), sound, set(present) - revoked, present
            active, sound, unrevoked, present = states[scope]
            quorum, clauses, content = bindings[item["key"]]
            older = content is not None and len(clauses) == 1 and len(clauses[0]) == 1 and (
                content not in present.get(clauses[0][0], (content,)))
            if not older and any(len(c) >= quorum and set(c) <= active for c in clauses):
                continue
            if not older and any(len(c) >= quorum and set(c) <= sound for c in clauses):
                item["state"] = "on_hold"
            elif item["kind"] == "observation" and any(set(c) <= unrevoked for c in clauses):
                item["state"] = "disputed"                  # shown, never counted as evidence
            else:
                del best[lineage]

    def state_digest(self, owner, scope=None) -> str:
        return digest(self.project(owner, scope))

    def counts(self):
        return {"records": self._db.execute("SELECT COUNT(*) FROM main.records").fetchone()[0],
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
            "SELECT source_schema, COUNT(*) FROM main.records WHERE owner=? GROUP BY source_schema",
            (owner,)).fetchall()
        compatible = sum(n for s, n in rows if s == LEGACY_SCHEMA)
        preserved = sum(n for s, n in rows if s != LEGACY_SCHEMA)
        return {"compatible": compatible, "incompatible_preserved": preserved,
                "lossless_downgrade": preserved == 0}


class _Trial(World):
    """A copy that nobody else can write to. What it has worked out holds until its next own write.

    Whoever reads from it gets the same objects again and must not change them.
    """
    _known, _at = None, None

    def _once(self, work, *args):
        if self._db.in_transaction:               # A write that is not finished can still be undone.
            return work(*args)
        if self._at != self._db.total_changes:
            self._known, self._at = {}, self._db.total_changes
        name = work.__name__, args, self._index.sliced       # A slice shows less.
        if name not in self._known:
            self._known[name] = work(*args)
        return self._known[name]

    def project(self, owner, scope=None):
        return self._once(super().project, owner, scope)

    def evidence(self, owner, scope):
        return self._once(super().evidence, owner, scope)


def source_identity(events, schema=LEGACY_SCHEMA):
    """A stable identity for an M1 event list, independent of row order in SQLite."""
    return {"schema": schema, "count": len(events),
            "digest": digest([[e.revision, e.task_id, e.attempt_id, e.accepted, e.record]
                              for e in events])}
