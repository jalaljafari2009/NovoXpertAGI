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

Contradictions (schema v6). One record name and revision stands for one content: what it says and
what it was made from. A second one is kept in ``contents`` with its origins, and the record is
``disputed`` while two of them stand. What was made from it is ``on_hold``, also later, because
nobody knows which content was used. What rests on an origin with two texts is ``on_hold`` too.

Speed. Every query below is written for the whole journal. ``near`` opens a slice of it, chosen
with the lookup tables of index.py, and the same queries then see those records only. A query
that must not be narrowed says ``main.records``, or ``self._all(whole=True)`` for every content.
Each write opens the slice that it needs.
"""
from __future__ import annotations

from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from functools import wraps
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
CONTRADICTED_SCHEMA = "novoxpert.world.v6"
# Each one can read all before it.
_SCHEMAS = (SCHEMA, ROOTED_SCHEMA, SUPPLIED_SCHEMA, HELD_SCHEMA, TRACED_SCHEMA, CONTRADICTED_SCHEMA)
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
# Older code does not know these three tables and loses nothing by it. They are made when they are first needed.
_MADE_TABLE = "CREATE TABLE IF NOT EXISTS made_from (key TEXT NOT NULL, source TEXT NOT NULL, PRIMARY KEY (key, source))"
_SOURCE_TABLE = """
CREATE TABLE IF NOT EXISTS source_floors (owner TEXT NOT NULL, origin TEXT NOT NULL, lineage TEXT NOT NULL,
                       revision INTEGER NOT NULL, PRIMARY KEY (owner, origin, lineage))
"""
_LATE_TABLE = """
CREATE TABLE IF NOT EXISTS late (key TEXT NOT NULL, digest TEXT NOT NULL, owner TEXT NOT NULL,
                       scope TEXT NOT NULL, body TEXT NOT NULL, PRIMARY KEY (key, digest))
"""
# Every content of a record name after the first one. Its key is that of the record with a digest behind it.
_COLUMNS = "key, owner, origin, source_schema, lineage, revision, kind, scope, state, digest, payload, provenance, generation"
_CONTENTS_TABLE = """
CREATE TABLE IF NOT EXISTS main.contents (key TEXT PRIMARY KEY, owner TEXT NOT NULL, origin TEXT NOT NULL,
                       source_schema TEXT NOT NULL, lineage TEXT NOT NULL, revision INTEGER NOT NULL,
                       kind TEXT NOT NULL, scope TEXT NOT NULL, state TEXT NOT NULL, digest TEXT NOT NULL,
                       payload TEXT NOT NULL, provenance TEXT NOT NULL, generation INTEGER NOT NULL, name TEXT NOT NULL)
"""
_MAX_CLAUSES = 64
MADE_FROM_TAKEN_BACK = "made from a record that was taken back"
MADE_FROM_CONTRADICTION = "made from contents that contradict each other"
MADE_FROM_BOTH = "made from a record that was taken back and from contents that contradict each other"
# How the origins of one content stand, from the worst to the best. Older: their text is another one now, or they are too few.
_GONE, _OLDER, _CONTESTED, _HELD, _ACTIVE = range(5)
_NOT_SETTLED = ""       # Stands beside the text of an origin for which only disputed records speak.


class WorldError(Exception):
    """Refused. Nothing was written."""


class WithdrawalRefused(WorldError):
    """The caller supplied nothing here, and somebody else did. Nothing of theirs was touched.

    The attempt is noted, and the withdrawal stands for what the caller supplies later.
    """


class StoreRefused(WorldError):
    """A record that a participant supplies goes into a store with the name of this participant after the first colon.

    Otherwise one participant could contradict or replace what another one supplied.
    """
    reason = "store_without_supplier_name"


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


class Withdrawn(tuple):
    """The result of a withdrawal by the local owner: the keys of the records that became inactive.

    also_behind: {origin: the records of others that stood behind it} of the origins that fell with them.
    """
    def __new__(cls, keys=(), also_behind=()):
        out = super().__new__(cls, keys)
        out.also_behind = dict(also_behind)
        return out


def _supplier(provenance):
    return json.loads(provenance).get("supplier")


def _people(names):
    """Sorted, with the local owner (None) at the end."""
    return sorted(names, key=lambda who: (who is None, who or ""))


@dataclass(frozen=True)
class _Several:
    """A record name that several contents came under."""
    contents: tuple[str, ...]  # their keys, in an order that does not depend on the order of arrival
    complete: bool             # False: one more is known only by its digest, or it waits for its source


@dataclass(frozen=True)
class _Traced:
    """What can be said about something that was made from a record with several contents."""
    alive: bool = False                    # it stands with at least one of the contents that may have been used
    roots: frozenset = frozenset()         # the origins of all these contents
    origins: str | None = ""               # its support sets, "" as long as unknown, None if the contents differ in them
    level: int = _ACTIVE                   # how it stands with the worst of these contents that have not fallen
    quorum: int = 1                        # so many origins does one of its support sets need
    alone: frozenset = frozenset()         # the origins that it may have been made from alone


def _remembered(work):
    """Within one answer this is worked out once. Nobody may change the result."""
    @wraps(work)
    def once(self, *args):
        if self._memory is None:
            return work(self, *args)
        name = work.__name__, args, self._index.stamp            # Another slice shows something else.
        if name not in self._memory:
            self._memory[name] = work(self, *args)
        return self._memory[name]
    return once


def _one_answer(work):
    """Nothing is written inside, so what the parts of this answer have in common is worked out once."""
    @wraps(work)
    def answer(self, *args, **kwargs):
        if self._memory is not None:
            return work(self, *args, **kwargs)
        self._memory = {}
        try:
            return work(self, *args, **kwargs)
        finally:
            self._memory = None
    return answer


def _about_its_key(work):
    """With several contents, a record can only be understood with everything that decides about it."""
    @wraps(work)
    def answer(self, key, *args, **kwargs):
        if not self._several_possible():
            return work(self, key, *args, **kwargs)
        with self._about(key):
            return work(self, key, *args, **kwargs)
    return answer


class World:
    """One private SQLite file. Each write is one serialized transaction."""

    _memory = None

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

    def _about(self, key):
        """A slice with everything that decides about one record, by key text."""
        line = line_of(key)
        self._index.fresh()
        return nullcontext() if line is None or self._index.has(key) else self._reach(json.loads(key)[0], None, ("line", line))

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
    def _admit(self, key: Key, kind, scope, payload, provenance, state, generation, plain=True):
        """plain: without origins. Then a second content is kept here, otherwise by ``_admit_bound``."""
        self._check_kind(kind, scope, state)
        text, value = key.text, digest(payload)
        lineage = key.store + "/" + key.record
        floor = self._db.execute(
            "SELECT revision FROM floors WHERE owner=? AND origin=? AND lineage=?",
            (key.owner, key.store, lineage)).fetchone()
        withdrawn = floor is not None and key.revision <= floor[0]
        row = self._db.execute("SELECT digest, kind, scope FROM main.records WHERE key=?", (text,)).fetchone()
        if row:
            same = row == (value, kind, scope)
            if not same and plain and any(what == [value, kind, scope] for _, *what in self._contents(text)):
                return Admitted("withdrawn" if withdrawn else "conflict", text)     # These words are there already.
            if not same:
                self._note_conflict(text, value if row[0] != value else digest([value, kind, scope]), generation)
            if not same and plain:
                self._keep(key, kind, scope, payload, provenance, state, digest([value, kind, scope]), generation)
            return Admitted("withdrawn" if withdrawn else "already_seen" if same else "conflict", text)
        self._db.execute(
            "INSERT INTO main.records VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (text, key.owner, key.store, key.schema, lineage, key.revision, kind, scope,
             state, value, canonical(payload), canonical(provenance), generation))
        self._index.file(text, key.owner, scope, lineage, kind, payload)
        # Stored in any case, so that a copy of it is found whatever came first.
        return Admitted("withdrawn" if withdrawn else "imported", text)

    def _note_conflict(self, key, value, generation):
        # Also when this content was set aside for another reason, for example because it came before its source.
        self._db.execute("INSERT INTO quarantine VALUES (?, ?, 'conflict', ?) ON CONFLICT(key, digest) DO UPDATE "
                         "SET reason=excluded.reason, generation=excluded.generation WHERE reason<>excluded.reason",
                         (key, value, generation))

    def _contents(self, name):
        """(key, digest, kind, scope) of every stored content of one record name, the first one too."""
        return self._db.execute(f"SELECT key, digest, kind, scope FROM {self._all(True)} WHERE key=?1" + (
            " OR key IN (SELECT key FROM main.contents WHERE name=?1)" if self._has("contents") else ""), (name,)).fetchall()

    def _keep(self, key, kind, scope, payload, provenance, state, mark, generation) -> str:
        """Store one more content of a record name. Return its key."""
        text = canonical([*json.loads(key.text), mark])
        self._db.execute(_CONTENTS_TABLE)
        lineage = key.store + "/" + key.record
        if self._db.execute(f"INSERT OR IGNORE INTO main.contents ({_COLUMNS}, name) VALUES ({', '.join('?' * 14)})", (
                text, key.owner, key.store, key.schema, lineage, key.revision, kind, scope, state,
                digest(payload), canonical(payload), canonical(provenance), generation, key.text)).rowcount:
            self._index.file(text, key.owner, scope, lineage, kind, payload)
        return text

    @_remembered
    def _all(self, whole=False):
        """The table of every stored content: ``records`` holds the first one of each name. whole: also outside the slice."""
        at = "main." if whole else ""
        return at + "records" if not self._has("contents") else (
            f"(SELECT {_COLUMNS} FROM {at}records UNION ALL SELECT {_COLUMNS} FROM {at}contents)")

    def admit(self, key: Key, kind, scope, payload, provenance, state="proposed") -> Admitted:
        """Admit one record. Provenance names the reader, verifier and policy versions."""
        self._check_provenance(key, provenance)
        bare = dict(root=None, upstream=[], clauses=[], content=None)
        with self._transaction():
            if self._index.sliced:                    # The caller reads on after this write.
                with self._reach_new(key, kind, scope, payload, bare):
                    pass
            generation = self._bump()
            if key.revision <= self._meant(key):
                return self._set_apart(key, kind, scope, payload, provenance, state)
            admitted = self._admit(key, kind, scope, payload, provenance, state, generation)
            if self.rooted and not self._at_least(CONTRADICTED_SCHEMA):
                with self._about(key.text):
                    self._mark_contradictions(key.owner)
            return self._unless_taken_back(admitted, key.owner)

    def _meant(self, key):
        """Up to which revision the owner withdrew this as a source, and not only its name. -1 for never."""
        row = self._has("source_floors") and self._db.execute(
            "SELECT revision FROM source_floors WHERE owner=? AND origin=? AND lineage=?",
            (key.owner, key.store, key.store + "/" + key.record)).fetchone()
        return row[0] if row else -1

    def _set_apart(self, key, kind, scope, payload, provenance, state, origins=None):
        """Keep what comes under a name after the owner withdrew it. Nothing else reads it, so it changes nothing.

        The owner took back what was there at that moment.
        """
        self._check_kind(kind, scope, state)
        body = canonical([kind, payload, provenance, state, origins])
        self._db.execute(_LATE_TABLE)
        self._db.execute("INSERT OR IGNORE INTO late VALUES (?, ?, ?, ?, ?)", (key.text, digest([scope, body]), key.owner, scope, body))
        return Admitted("withdrawn", key.text)

    @staticmethod
    def _check_kind(kind, scope, state):
        if kind not in KINDS or state not in STATES:
            raise WorldError("Unknown kind or state")
        _text(scope, "scope")

    @staticmethod
    def _check_provenance(key, provenance):
        if type(provenance) is not dict or "provider" not in provenance:
            raise WorldError("Provenance must name the provider")
        if "supplier" in provenance:
            _text(provenance["supplier"], "supplier")
            if key.store.partition(":")[2] != provenance["supplier"]:
                raise StoreRefused(StoreRefused.reason + ": the store of " + key.text)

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
            with self._about(key.text):
                content = self._content_of(key.text)           # What a person sees, and not the others under this name.
            for table in ("records", "contents")[:1 + self._has("contents")]:
                self._db.execute(f"UPDATE main.{table} SET state='supported' WHERE key=?", (content,))

    def withdraw(self, owner, origin, lineage, revision, *, by=None) -> Withdrawn | TakenBack:
        """Revoke one lineage through a revision. Return the keys that became inactive.

        Withdrawing an observation that is bound directly to a root revokes the root, so its
        copies and derivatives fall with it, and ``also_behind`` names the records of others behind
        this root. Withdrawing a derivative removes only that record. What comes under this name
        afterwards is kept and changes nothing.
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
        others = {}
        with self._transaction(), self._reach(owner, None, ("line", lineage)):
            self._bump()
            # Before the early return: a name that was only removed can still be withdrawn later.
            if source:
                self._db.execute(_SOURCE_TABLE)
                self._db.execute(
                    "INSERT INTO source_floors VALUES (?, ?, ?, ?) ON CONFLICT(owner, origin, lineage) "
                    "DO UPDATE SET revision=MAX(revision, excluded.revision)", (owner, origin, lineage, revision))
                roots = self._own_roots(owner, origin, lineage, revision)
                others = self._others_behind(owner, origin, roots)
                for scope, root in roots:
                    self._revoke(owner, scope, root, "original withdrawn")
            row = self._db.execute(
                "SELECT revision FROM floors WHERE owner=? AND origin=? AND lineage=?",
                (owner, origin, lineage)).fetchone()
            self._mark_holds(owner)
            if row and row[0] >= revision:
                return Withdrawn((), others)
            self._db.execute(
                "INSERT INTO floors VALUES (?, ?, ?, ?) ON CONFLICT(owner, origin, lineage) "
                "DO UPDATE SET revision=excluded.revision", (owner, origin, lineage, revision))
            return Withdrawn((r[0] for r in self._db.execute(
                "SELECT key FROM records WHERE owner=? AND origin=? AND lineage=? "
                "AND revision<=? ORDER BY key", (owner, origin, lineage, revision))), others)

    def _others_behind(self, owner, store, roots) -> dict[str, tuple[str, ...]]:
        """{origin: the current records from other stores behind it} of these (scope, origin) that still count."""
        out = {}
        for scope, root in roots:
            given = {} if root in self._revoked(owner, scope) else self._texts(owner, scope).get(root, {})
            found = {record for records in given.values() for record, _ in records if json.loads(record)[1] != store}
            if found:
                out[root] = tuple(sorted(found.union(out.get(root, ()))))
        return out

    def latest(self, owner, origin, lineage) -> int:
        """Highest revision ever stored or withdrawn for one lineage, 0 when there is none."""
        with self._reach(owner, None, ("line", lineage)):
            return self._db.execute(
                "SELECT MAX(COALESCE((SELECT MAX(revision) FROM records WHERE owner=?1 AND origin=?2 "
                "AND lineage=?3), 0), COALESCE((SELECT revision FROM floors WHERE owner=?1 AND origin=?2 "
                "AND lineage=?3), 0))", (owner, origin, lineage)).fetchone()[0]

    @_one_answer
    def _content_of(self, key) -> str:
        """The key of the content that a record name stands for: the one that is shown, otherwise always the same one."""
        if not self._has("contents") or not self._db.execute("SELECT 1 FROM main.contents WHERE name=?", (key,)).fetchone():
            return key
        owner = json.loads(key)[0]
        return self._project(owner)[2].get(key) or self._contradicted(owner)[key].contents[0]

    @_one_answer
    def _to_bind(self, key) -> str:
        """The key of the content that ``bind`` gives its origins: the one that is shown. While two stand, the first one."""
        shown = self._content_of(key)
        return key if shown != key and self._in_dispute(json.loads(key)[0]).get(key) else shown

    @_about_its_key
    @_one_answer
    def provenance(self, key, to_bind=False) -> dict:
        """The provenance stored with one record, by key text. Empty when there is no such record.

        to_bind: that of the content that ``bind`` takes, if several contents came under this name.
        """
        row = self._db.execute(f"SELECT provenance FROM {self._all(True)} WHERE key=?",
                               ((self._to_bind if to_bind else self._content_of)(key),)).fetchone()
        return json.loads(row[0]) if row else {}

    @_about_its_key
    @_one_answer
    def payload(self, key) -> dict:
        """What one stored record says, by key text, also after a withdrawal. For names, not as evidence."""
        row = self._db.execute(f"SELECT payload FROM {self._all(True)} WHERE key=?", (self._content_of(key),)).fetchone()
        return json.loads(row[0]) if row else {}

    # Evidence roots ----------------------------------------------------------
    @_remembered
    def _schema(self):
        return self._db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()[0]

    @property
    def rooted(self):
        return self._schema() != SCHEMA

    def _at_least(self, schema):
        return _SCHEMAS.index(self._schema()) >= _SCHEMAS.index(schema)

    @_remembered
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
            f"SELECT r.scope, b.clauses FROM {self._all()} r JOIN bindings b ON b.key=r.key WHERE r.owner=? "
            "AND r.origin=? AND r.lineage=? AND r.revision<=? AND b.original=1",
            (owner, origin, lineage, revision))})

    @_about_its_key
    @_one_answer
    def bound_to(self, key) -> list[list[str]]:
        """The support sets of one record, by key text. Empty when it is not bound.

        If it was made from contents with different origins, one set with all of them: it may rest on each.
        """
        key = self._content_of(key)
        row = self.rooted and self._db.execute("SELECT clauses FROM main.bindings WHERE key=?", (key,)).fetchone()
        traced = row and self._traced(json.loads(key)[0]).get(key)
        if traced and (traced.origins or traced.roots):
            return json.loads(traced.origins) if traced.origins else [sorted(traced.roots)]
        return json.loads(row[0]) if row else []

    @_one_answer
    def _traced(self, owner):
        several, known = self._contradicted(owner), {}

        def standing(scope):
            return known[scope] if scope in known else known.setdefault(scope, self._standing(owner, scope))
        return self._trace(owner, several, standing)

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

    @_one_answer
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
                    f"SELECT r.key, r.provenance, r.origin, r.lineage, r.revision, b.clauses, b.content FROM {self._all()} r "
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
        return {root: {other: _people(who) for other, who in sorted(found.items())}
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
        self._mark_contradictions(owner)

    def _several_possible(self):
        """Not if nothing was ever set aside, which is quick to see."""
        return self.rooted and any(self._db.execute(query).fetchone() for query in (
            "SELECT 1 FROM quarantine LIMIT 1", "SELECT 1 FROM pending LIMIT 1"))

    # Contents that contradict each other -------------------------------------------------
    def _mark_contradictions(self, owner):
        """Older code would count what was made from a record with several contents."""
        if self.rooted and not self._at_least(CONTRADICTED_SCHEMA) and self._contradicted(owner):
            self._enable(CONTRADICTED_SCHEMA)

    @_remembered
    def _contradicted(self, owner) -> dict[str, _Several]:
        """{record: its contents} of the stored records that several contents came under, for good."""
        known, noted, waiting = {}, {}, set()
        if self._has("contents"):
            for key, name in self._db.execute("SELECT key, name FROM contents WHERE owner=?", (owner,)):
                known.setdefault(name, []).append(key)
        for key, value in self._db.execute(
                "SELECT q.key, q.digest FROM " + ("records r CROSS JOIN quarantine q" if self._index.sliced else
                                                  "quarantine q CROSS JOIN records r") + " ON r.key=q.key "
                "WHERE r.owner=? AND q.reason IN ('conflict', 'binding_conflict')", (owner,)):
            noted.setdefault(key, set()).add(value)
        if self.rooted:
            waiting = {key for key, in self._db.execute(
                "SELECT DISTINCT p.key FROM pending p JOIN bindings b ON b.key=p.key WHERE p.owner=?", (owner,))}
        out = {}
        for name in {*known, *noted, *waiting}:
            order, marks = [], set()
            for key in (name, *known.get(name, ())):
                value, kind, scope = self._db.execute(
                    f"SELECT digest, kind, scope FROM {self._all()} WHERE key=?", (key,)).fetchone()
                bound, sources = self._bound_as(key) or ((None, None, None, ""), [])
                order.append((value, kind, scope, sources, bound[3] if not sources else "", bound[2] or "", key))
                # By these a content is noted, the second one by an earlier version.
                marks |= {value, digest([name, *bound]), *json.loads(key)[5:]}
            complete = name not in waiting and noted.get(name, set()) <= marks
            if len(order) > 1 or not complete:
                out[name] = _Several(tuple(key for *_, key in sorted(order)), complete)
        return out

    def _from_several(self, key) -> bool:
        """Was this record made from one with several contents, directly or further on?"""
        return self._at_least(CONTRADICTED_SCHEMA) and not self._contradicted(key.owner).keys().isdisjoint(
            source for source, in self._db.execute(
                "WITH RECURSIVE up(source) AS (SELECT source FROM made_from WHERE key=? "
                "UNION SELECT m.source FROM made_from m JOIN up ON m.key=up.source) SELECT source FROM up", (key.text,)))

    @_remembered
    def _bound_as(self, key):
        """((original, quorum, content, support sets), what it was made from) of one content. None: it is not bound."""
        row = self.rooted and self._db.execute(
            "SELECT original, quorum, content, clauses FROM main.bindings WHERE key=?", (key,)).fetchone()
        return (row, [source for source, in self._db.execute("SELECT source FROM made_from WHERE key=? ORDER BY source", (key,))]
                if self._has("made_from") else []) if row else None

    def _standing(self, owner, scope):
        """(active, sound, there, texts) of the origins in one scope, each part of the next one.

        active: they count. sound: also those on hold because of a copy. there: also those with
        several texts, or for which only disputed records stand.
        """
        present, revoked = self._present(owner, scope), self._revoked(owner, scope)
        sound = {root for root, texts in present.items() if len(texts) == 1} - revoked
        return sound - set(self._held(owner, scope, present)), sound, set(present) - revoked, present

    @staticmethod
    def _level(clauses, content, quorum, standing):
        """How one content stands with these support sets. What was made from one origin also needs its present text."""
        active, sound, there, texts = standing
        if not any(set(c) <= there for c in clauses):
            return _GONE
        if content is not None and len(clauses) == 1 and len(clauses[0]) == 1 and content not in texts[clauses[0][0]]:
            return _OLDER
        return next((level for level, roots in ((_ACTIVE, active), (_HELD, sound), (_CONTESTED, there))
                     if any(len(c) >= quorum and set(c) <= roots for c in clauses)), _OLDER)

    def _shown(self, key, kind, bound, traced, standing):
        """How one content stands. ``_GONE``: a record with this one alone would not be shown."""
        if not bound:
            return _ACTIVE
        (_, quorum, content, clauses), _ = bound
        if traced is None:
            level = self._level(json.loads(clauses), content, quorum, standing)
        elif not traced.alive:
            return _GONE
        else:
            few = traced.origins and not any(len(c) >= traced.quorum for c in json.loads(traced.origins))
            level = _OLDER if few else traced.level
        return _GONE if level == _OLDER and kind != "observation" else level

    @_remembered
    def _made_from(self, owner):
        """({content: the records it was made from}, {record: the contents made from it})"""
        sources, made = {}, {}
        for key, source in self._db.execute(
                f"SELECT m.key, m.source FROM made_from m JOIN {self._all()} r ON r.key=m.key "
                "WHERE r.owner=? ORDER BY m.key, m.source", (owner,)) if self._has("made_from") else ():
            sources.setdefault(key, []).append(source)
            made.setdefault(source, []).append(key)
        return sources, made

    def _trace(self, owner, several, standing) -> dict[str, _Traced]:
        """{content: what can be said about it} of all that was made from a record with several contents, and further on.

        It rests on the origins of one of these contents, and nobody knows of which one. Worked out from
        the bottom, also through circles. standing: gives the origins of a scope as ``_standing`` does.
        None: only the support sets are needed.
        """
        if not several:
            return {}
        sources, made = self._made_from(owner)
        of = {key: name for name, found in several.items() for key in found.contents}
        below, todo = set(), [name for name in several if name in made]
        while todo:
            for key in made.get(todo.pop(), ()):
                if key not in below:
                    below.add(key)
                    todo.append(of.get(key, key))
        out, plain = {}, {}

        def content(key):
            if key in below:
                return out.get(key, _Traced())
            if key not in plain:
                (_, quorum, text, clauses), _ = self._bound_as(key) or ((None, 1, None, "[]"), ())
                sets, level, roots = json.loads(clauses), _ACTIVE, ()
                if standing and sets:
                    origins = standing(self._db.execute(f"SELECT scope FROM {self._all()} WHERE key=?", (key,)).fetchone()[0])
                    level, roots = self._level(sets, text, quorum, origins), (r for c in sets if set(c) <= origins[2] for r in c)
                alone = frozenset(sets[0]) if len(sets) == 1 and len(sets[0]) == 1 else frozenset()
                plain[key] = _Traced(level > _GONE, frozenset(roots), clauses, level, quorum, alone)
            return plain[key]

        def record(name):
            if name not in several:
                return content(name)
            found = [content(key) for key in several[name].contents]
            origins = {f.origins for f in found} - {""}
            unknown = len(origins) > 1 or not several[name].complete
            return _Traced(any(f.alive for f in found), frozenset().union(*(f.roots for f in found)),
                           None if unknown else next(iter(origins), ""),
                           min((f.level for f in found if f.alive), default=_GONE), max(f.quorum for f in found),
                           frozenset().union(*(f.alone for f in found)))

        def joined(parts):
            """The support sets of something that was made from all of these, as in ``_clauses``."""
            if None in parts or "" in parts:
                return None if None in parts else ""
            parts = [json.loads(p) for p in parts]
            if prod(map(len, parts)) > _MAX_CLAUSES ** 2:
                return None
            sets = {tuple(sorted(set().union(*choice))) for choice in product(*parts)}
            return canonical([list(c) for c in sorted(sets)])
        todo = sorted(below)
        while todo:
            again = set()
            for key in todo:
                found = [record(name) for name in sources[key]]
                alive = all(f.alive for f in found)
                now = _Traced(alive, frozenset().union(*(f.roots for f in found)) if alive else frozenset(),
                              joined([f.origins for f in found]), min(f.level for f in found),
                              max(self._bound_as(key)[0][1], *(f.quorum for f in found)),
                              frozenset.intersection(*(f.alone for f in found)))
                if now != content(key) or key not in out:
                    out[key] = now
                    again.update(made.get(of.get(key, key), ()))
            todo = sorted(again)
        return out

    @_remembered
    def _in_dispute(self, owner) -> dict[str, bool]:
        """{record with several contents: do two of them stand now, or one beside a content that is not known?}

        False: only the last content is left. A record that is not shown at all is missing here.
        """
        several = self._contradicted(owner)
        if not several:
            return {}
        floors, gone = self._floors(owner), self._taken_back(owner)
        there = {}

        def standing(scope):
            if scope not in there:                       # Only whether an origin is there, however many texts it has.
                texts = self._texts(owner, scope)
                roots = set(texts) - self._revoked(owner, scope)
                there[scope] = roots, roots, roots, texts
            return there[scope]
        traced, out = self._trace(owner, several, standing) if self.rooted else {}, {}
        mine, rows, newest = {key for found in several.values() for key in found.contents}, {}, {}
        for key, *line, revision, scope, kind in self._db.execute(        # Read once for all names, and not again for each.
                f"SELECT key, origin, lineage, revision, scope, kind FROM {self._all()} WHERE owner=?", (owner,)):
            line = tuple(line)
            if key in mine:
                rows[key] = line, revision, scope, kind
            if key not in gone:
                newest[line, scope] = max(revision, newest.get((line, scope), -1))
        for name, found in several.items():
            left = 0
            for key in found.contents:
                line, revision, scope, kind = rows[key]
                if key not in gone and floors.get(line, -1) < revision == newest[line, scope]:
                    bound = self._bound_as(key)
                    left += self._shown(key, kind, bound, traced.get(key), bound and standing(scope)) > _GONE
            if left:
                out[name] = left > 1 or not found.complete
        return out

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

    def _set_aside(self, owner, shown, several, traced, disputed, standing):
        """Put on hold what was made from a record that was taken back or that several contents came under.

        shown: {record: (its item, the key of the content)}. It counts again only while every content that
        may have been used is said by something that stands. Worked out from the bottom: at first only what was
        not made from such a record stands. Records that support each other in a circle therefore never do.
        """
        gone = {key: who for key, who in self._sources_taken_back(owner).items() if key not in several}
        if not gone and not several:
            return
        sources, made = self._made_from(owner)
        first = {*gone, *several} & set(made)
        of = {key: name for name, found in several.items() for key in found.contents}
        waiting, todo = set(), sorted(first)
        while todo:                                          # Everything further on.
            new = set(made.get(todo.pop(), ())) - waiting
            waiting |= new
            todo.extend(of.get(key, key) for key in new)
        live, same = {}, {}
        for record, (item, key) in shown.items():
            on_hold_as_a_copy = item["state"] == "on_hold" and "made_from" not in item
            if not disputed.get(record) if key in traced else item["state"] != "disputed" and not on_hold_as_a_copy:
                live[key] = item
            if item["state"] == "supported":                 # An idea or a disputed record replaces nothing.
                same.setdefault((item["scope"], item["digest"]), []).append(key)
        if not waiting & set(live):
            return

        def origins(key, text):
            bound = self._bound_as(key)
            sets = traced[key].origins if key in traced else bound and bound[0][3]
            return sets and (sets, bound[0][2] if text else None)
        says = {}
        for source in {source for key in waiting for source in sources[key]}:
            if source in first or source in waiting:
                for key in several[source].contents if source in several else (source,):
                    scope, value, original = self._db.execute(
                        f"SELECT r.scope, r.digest, b.original FROM {self._all(True)} r LEFT JOIN main.bindings b "
                        "ON b.key=r.key WHERE r.key=?", (key,)).fetchone()
                    rests_on = origins(key, original)
                    says[key] = [other for other in same.get((scope, value), ())
                                 if rests_on and origins(other, original) == rests_on]

        def said(key):
            return any(other not in waiting for other in says[key])

        def rests(source):
            if source in several:                            # Nobody knows which of its contents was used.
                return several[source].complete and all(map(said, several[source].contents))
            return source not in gone and source not in waiting or said(source)
        progress = True
        while progress:
            new = {key for key in waiting if all(map(rests, sources[key]))}
            waiting -= new                                   # What was taken back itself stays so.
            progress = bool(new)

        causes = {key: {} for key in waiting}                # Which records at the beginning.
        for name in sorted(name for name in first if not rests(name)):
            reached, todo = set(), [name]
            while todo:
                new = {key for key in made.get(todo.pop(), ()) if key in waiting} - reached
                reached |= new
                todo.extend(key for key in (of.get(key, key) for key in new)
                            if key in made and key not in first and not rests(key))
            cause = self._cause(owner, name, several, gone)
            for key in reached:
                causes[key][name] = cause
        for key in waiting & set(live):
            item, more = live[key], {}
            if key in traced:
                more = self._contested(owner, traced[key].roots, several, disputed, standing(item["scope"]), item["scope"])
            elif "made_from" in item:
                more = {canonical(cause): cause for cause in item["made_from"]}
                more = {cause.get("record", text): cause for text, cause in more.items()}
            self._hold(item, {**more, **causes[key]})

    def _cause(self, owner, name, several, gone):
        """One record at the beginning, as ``project`` shows it."""
        if name not in several:
            return {"record": name, "taken_back_by": gone[name]}
        rows = [self._db.execute(f"SELECT key, origin, lineage, revision, provenance FROM {self._all()} WHERE key=?", (key,)).fetchone()
                for key in several[name].contents]
        out = {"record": name, "contents_by": _people({_supplier(p) for *_, p in rows})}
        backs = [self._who_took_back(owner, *row) for row in rows]
        return dict(out, taken_back_by=_people(set().union(*backs))) if all(backs) else out

    def _who_took_back(self, owner, key, origin, lineage, revision, provenance) -> set:
        """Who withdrew one content as a source, and not only its name. None is the local owner."""
        supplier, out = _supplier(provenance), set()
        if key in self._withdrawn_by_suppliers(owner, False)[1] or self._at_least(SUPPLIED_SCHEMA) and self._db.execute(
                "SELECT 1 FROM supplier_floors WHERE owner=? AND supplier=? AND target=? AND revision>=?",
                (owner, supplier or "", canonical(["source", origin, lineage]), revision)).fetchone():
            out.add(supplier)
        if self._has("source_floors") and self._db.execute(
                "SELECT 1 FROM source_floors WHERE owner=? AND origin=? AND lineage=? AND revision>=?",
                (owner, origin, lineage, revision)).fetchone():
            out.add(None)
        return out

    def _contested(self, owner, roots, several, disputed, standing, scope) -> dict:
        """{record or origin: the cause} of those of these origins that have several texts, or only disputed records."""
        out, (_, _, there, present) = {}, standing
        roots = sorted(root for root in roots if root in there and len(present[root]) > 1)
        texts = self._texts(owner, scope) if roots else {}
        for root in roots:
            records = {record for given in texts[root].values() for record, _ in given}
            for record in sorted(records & set(several)):
                if disputed.get(record, True):               # Also one whose name was removed.
                    out[record] = self._cause(owner, record, several, {})
            if len(texts[root]) > 1 and len(records) > 1:
                out[canonical(["origin", root])] = {"origin": root, "texts": sorted((
                    {"records": sorted({record for record, _ in given}), "supplied_by": _people({who for _, who in given})}
                    for given in texts[root].values()), key=canonical)}
        return out

    @staticmethod
    def _hold(item, causes):
        """Mark one item with the reason and with what stands at the beginning, the records first."""
        found = [causes[name] for name in sorted(causes, key=lambda name: ("origin" in causes[name], name))]
        taken_back, contradicted = (any(field in cause for cause in found for field in fields) for fields in (
            ("taken_back_by",), ("contents_by", "origin")))
        item.update(state="on_hold", made_from=found, reason=(
            MADE_FROM_BOTH if taken_back and contradicted else MADE_FROM_CONTRADICTION if contradicted else MADE_FROM_TAKEN_BACK))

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
                    f"SELECT key, provenance FROM {self._all()} WHERE owner=? AND origin=? AND lineage=? AND revision<=?",
                    (owner, place, name, revision))]
                keys = {key for key, who in hit if who == by}
                roots = {(scope, root) for key, _, scope, root in originals if key in keys and kind == "source"}
            of = {key: name for name, found in self._contradicted(owner).items() for key in found.contents}
            mine = tuple(sorted({of.get(key, key) for key, who in hit if who == by}))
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
                      if (scope, root) in roots and of.get(key, key) in live and key not in gone and who != by}
            self._mark_holds(owner)
        if refused:
            raise WithdrawalRefused("Only the supplier or the local owner can withdraw this")
        return TakenBack("withdrawn" if mine else "waiting", mine, tuple(_people(others)))

    @_remembered
    def _originals(self, owner):
        """(key, supplier, scope, root) of every observation that is bound directly to a root."""
        return [(key, _supplier(p), scope, json.loads(c)[0][0]) for key, p, scope, c in self._db.execute(
            f"SELECT r.key, r.provenance, r.scope, b.clauses FROM {self._all()} r JOIN bindings b ON b.key=r.key "
            "WHERE r.owner=? AND b.original=1", (owner,))]

    def originals(self, owner, scope) -> list[dict]:
        """Every stored original observation of one scope, the withdrawn ones too. For names, not as evidence."""
        self._index.fresh()
        return [{"key": canonical(json.loads(key)[:5]), "supplier": _supplier(p), "root": json.loads(c)[0][0],
                 "payload": json.loads(payload)}
                for key, p, payload, c in (self._db.execute(
                    f"SELECT r.key, r.provenance, r.payload, b.clauses FROM {self._all()} r JOIN bindings b ON b.key=r.key "
                    "WHERE r.owner=? AND r.scope=? AND b.original=1 ORDER BY r.key", (owner, scope)) if self.rooted else ())]

    def _taken_back(self, owner, replaced=True) -> set:
        """Keys of the records that their own supplier withdrew. Worked out from what is stored.

        replaced: with the older revisions that the same supplier had put a withdrawn one over.
        """
        return self._withdrawn_by_suppliers(owner, replaced)[0]

    @_remembered
    def _withdrawn_by_suppliers(self, owner, replaced=True) -> tuple[set, set]:
        """The keys of ``_taken_back``, and those of them that are originals taken back as a source, not only by name."""
        if not self._at_least(SUPPLIED_SCHEMA):
            return set(), set()
        floors = {(who, target): revision for who, target, revision in self._db.execute(
            "SELECT supplier, target, revision FROM supplier_floors WHERE owner=?", (owner,))}
        out, named, newest = set(), set(), {}
        rows = [(key, origin, lineage, revision, _supplier(p)) for key, origin, lineage, revision, p in self._db.execute(
            f"SELECT key, origin, lineage, revision, provenance FROM {self._all()} WHERE owner=?", (owner,))]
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
                if row is None and self._has("contents"):               # Only another content of this name has origins.
                    row = self._db.execute(
                        "SELECT b.clauses, b.content, r.scope, r.owner, b.quorum FROM main.bindings b JOIN main.contents r "
                        "ON r.key=b.key WHERE r.name=? ORDER BY r.key", (key,)).fetchone()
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
        known = {*self._texts(owner, scope), *(root for _, _, sc, root in self._originals(owner) if sc == scope)}
        found = {tuple(sorted(set(c))) for c in clauses}
        if len(found) > _MAX_CLAUSES:
            raise WorldError("Too many support sets")
        for c in found:
            if len(c) < quorum:
                raise WorldError("A support set has fewer independent origins than the quorum")
            if not set(c) <= known:
                return None
        return [list(c) for c in sorted(found)], False, None, quorum

    def _resolve(self, owner, scope, kind, value, root, upstream, clauses, quorum, content):
        """(original, quorum, content, support sets) as they are stored, or None when an origin is unknown."""
        resolved = self._clauses(owner, scope, kind, root, upstream, clauses, quorum)
        if resolved is None:
            return None
        support, original, inherited, quorum = resolved
        content = content if content is not None else inherited
        if kind == "observation" and content is None:
            content = value
        return int(original), quorum, content, canonical(support)

    def _attach(self, key, owner, row, upstream, generation):
        """Store the origins of one content. They never change."""
        self._db.execute("INSERT INTO main.bindings VALUES (?, ?, ?, ?, ?, ?)", (key, *row, generation))
        scope, lineage, kind, value = self._db.execute(
            f"SELECT scope, lineage, kind, digest FROM {self._all(True)} WHERE key=?", (key,)).fetchone()
        self._index.file_origins(key, owner, scope, lineage, kind, row[0], row[2], json.loads(row[3]), value, upstream)
        if upstream:
            self._db.execute(_MADE_TABLE)
            self._db.executemany("INSERT INTO made_from VALUES (?, ?)", [(key, source) for source in sorted(set(upstream))])
            if self._sources_taken_back(owner, key):
                self._enable(TRACED_SCHEMA)

    def _same_origins(self, key, row, upstream):
        """Whether a stored content was bound in this way. An earlier version did not note what it was made from."""
        bound = self._bound_as(key)
        return bound is not None and bound[0] == row and (not bound[1] or bound[1] == sorted(set(upstream)))

    def _bind(self, key, owner, scope, kind, value, root, upstream, clauses, quorum, content, generation):
        """Attach the origins of one stored record. Others under the same name are another content."""
        row = self._resolve(owner, scope, kind, value, root, upstream, clauses, quorum, content)
        if row is None:
            self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                             (key, value, "unresolved_root", generation))
            return "unresolved"
        if self._bound_as(key) is None:
            self._attach(key, owner, row, upstream, generation)
            return "bound"
        return "already_seen" if self._same_origins(key, row, upstream) else "conflict"

    def _further(self, key, kind, scope, payload, provenance, state, origins, generation):
        """Keep one more content of a record name together with its origins. False: its source has not arrived yet."""
        value = digest(payload)
        row = self._resolve(key.owner, scope, kind, value, **origins)
        if row is None:
            return False
        there = [other for other, *what in self._contents(key.text) if what == [value, kind, scope]]
        if any(self._same_origins(other, row, origins["upstream"]) for other in there):
            return True
        for other in there:
            if self._bound_as(other) is None:                    # The same words came without origins before.
                self._attach(other, key.owner, row, origins["upstream"], generation)
                return True
        mark = digest([value, kind, scope, row, sorted(set(origins["upstream"]))])
        if self._db.execute("SELECT 1 FROM main.records WHERE key=? AND digest=?", (key.text, value)).fetchone():
            self._note_conflict(key.text, mark, generation)      # Another payload is noted with its own digest.
        kept = self._keep(key, kind, scope, payload, provenance, state, mark, generation)
        self._attach(kept, key.owner, row, origins["upstream"], generation)
        return True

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
        self._check_provenance(key, provenance)
        upstream = sorted({k.text if isinstance(k, Key) else k for k in upstream})
        origins = dict(root=root, upstream=upstream, clauses=sorted(sorted(set(c)) for c in clauses), quorum=quorum,
                       content=None if content is None else digest(content))
        with self._transaction(), self._reach_new(key, kind, scope, payload, origins):
            generation = self._bump()
            if key.revision <= self._meant(key):
                return self._set_apart(key, kind, scope, payload, provenance, state, origins)
            self._enable(ROOTED_SCHEMA)
            admitted, waits = self._admit_bound(key, kind, scope, payload, provenance, state, origins, generation)
            if waits and (upstream or clauses or root is not None):
                self._wait(key, kind, scope, payload, provenance, state, origins)
            elif admitted.outcome in ("imported", "revoked", "withdrawn", "conflict"):
                self._settle(key.owner, scope, generation)
            self._mark_contradictions(key.owner)
            admitted = self._unless_taken_back(admitted, key.owner)
            if admitted.outcome == "imported" and kind == "observation":
                held = self._held(key.owner, scope)           # Nothing outside this scope has changed.
                if held:
                    self._enable(HELD_SCHEMA)
                    if {r for c in self.bound_to(key.text) for r in c} & set(held):
                        return Admitted("on_hold", key.text)
            if admitted.outcome == "withdrawn":
                self._mark_holds(key.owner)               # Its content is known only now.
            elif admitted.outcome == "imported" and upstream and (
                    self._from_several(key) or self._sources_taken_back(key.owner, key.text)) and any(
                    r["key"] == key.text and "reason" in r for r in self.project(key.owner, scope)["records"]):
                return Admitted("on_hold", key.text)
            return admitted

    def _wait(self, key, kind, scope, payload, provenance, state, origins):
        """Remember a content until its source arrives. The same content once more changes nothing."""
        value, body = digest(payload), canonical([kind, payload, provenance, state, origins])
        for other in self._db.execute("SELECT scope, body FROM pending WHERE key=?", (key.text,)).fetchall():
            what = json.loads(other[1])
            if (other[0], what[0], digest(what[1]), what[4]) == (scope, kind, value, json.loads(canonical(origins))):
                return
        taken = self._db.execute("SELECT 1 FROM pending WHERE key=? AND digest=?", (key.text, value)).fetchone()
        self._db.execute("INSERT INTO pending VALUES (?, ?, ?, ?, ?)", (
            key.text, digest(body) if taken else value, key.owner, scope, body))      # The same words from another source.

    def _admit_bound(self, key, kind, scope, payload, provenance, state, origins, generation):
        """(what became of it, does it wait for its source)"""
        self._db.execute("SAVEPOINT evidence")
        admitted, value = self._admit(key, kind, scope, payload, provenance, state, generation, plain=False), digest(payload)
        done = lambda outcome, waits=False: self._db.execute("RELEASE evidence") and (Admitted(outcome, key.text), waits)
        first = (value, kind, scope) == self._db.execute(
            "SELECT digest, kind, scope FROM main.records WHERE key=?", (key.text,)).fetchone()
        if first and admitted.outcome == "already_seen" and self._bound_as(key.text) is None and not any(
                self._bound_as(other) for other, *_ in self._contents(key.text)):
            return done("unresolved", True)                 # an old record is bound through bind() only
        bound = self._bind(key.text, key.owner, scope, kind, value, generation=generation, **origins) if first else "conflict"
        if bound == "unresolved" and admitted.outcome == "imported" or bound == "unresolved" and self._bound_as(key.text) is None:
            self._db.execute("ROLLBACK TO evidence")
            self._db.execute("INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)",
                             (key.text, value, "unresolved_root", generation))
            return done("unresolved", True)
        outcome = "withdrawn" if admitted.outcome == "withdrawn" else "conflict"
        if bound == "unresolved":                           # The same words, and their source is not known yet.
            return done(outcome, True)
        if bound == "conflict" and not self._further(key, kind, scope, payload, provenance, state, origins, generation):
            return done(outcome, True)
        # Also if its words came without origins before, beside another content that has some.
        if bound == "conflict" or admitted.outcome == "withdrawn" or bound == "bound" and admitted.outcome == "already_seen":
            return done(outcome)
        roots = {r for c in json.loads(self._bound_as(key.text)[0][3]) for r in c}
        if kind == "observation" and roots & self._revoked(key.owner, scope):
            return done("revoked")
        return done(admitted.outcome)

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
                    _, waits = self._admit_bound(key, kind, scope, payload, provenance, state, origins, generation)
                if not waits:
                    self._db.execute("DELETE FROM pending WHERE key=? AND digest=?", (text, value))
                    if not any(digest(json.loads(other)[1]) == digest(payload) for other, in self._db.execute(
                            "SELECT body FROM pending WHERE key=?", (text,))):
                        self._db.execute("DELETE FROM quarantine WHERE key=? AND digest=? "
                                         "AND reason='unresolved_root'", (text, digest(payload)))
                    progress = True

    def bind(self, key: Key, *, root=None, upstream=(), clauses=(), quorum=1, content=None) -> str:
        """Give a record from before v2 its origins, resolved from trusted local provenance.

        If several contents came under this name, these are the origins of the last one that is left,
        and of the one that came first as long as they contradict each other.
        """
        origins = dict(root=root, upstream=[k.text if isinstance(k, Key) else k for k in upstream], clauses=clauses,
                       quorum=quorum, content=None if content is None else digest(content))
        with self._transaction(), self._about(key.text):
            self._enable(ROOTED_SCHEMA)
            content_key = self._to_bind(key.text)
            row = self._db.execute(
                f"SELECT owner, scope, kind, digest, payload, provenance, state FROM {self._all(True)} WHERE key=?",
                (content_key,)).fetchone()
            if row is None:
                raise WorldError("Unknown record")
            with self._reach_new(key, row[2], row[1], json.loads(row[4]), origins):
                generation = self._bump()
                outcome = self._bind(content_key, *row[:4], generation=generation, **origins)
                if outcome == "conflict":
                    self._further(key, row[2], row[1], json.loads(row[4]), json.loads(row[5]), row[6], origins, generation)
                if outcome in ("bound", "conflict"):
                    self._settle(row[0], row[1], generation)
                    self._mark_holds(row[0])
            return outcome

    def _floors(self, owner):
        return {(o, l): r for o, l, r in self._db.execute("SELECT origin, lineage, revision FROM floors WHERE owner=?", (owner,))}

    @_remembered
    def _revoked(self, owner, scope):
        return {r for r, in self._db.execute(
            "SELECT root FROM root_floors WHERE owner=? AND scope=?", (owner, scope))}

    @_remembered
    def _present(self, owner, scope):
        """{root: set of contents} over the current originals.

        If only disputed records stand for an origin, ``_NOT_SETTLED`` is one of them. So the origin of an
        observation counts exactly when there is one content.
        """
        texts = self._texts(owner, scope)
        out, several = {root: set(given) for root, given in texts.items()}, self._contradicted(owner) if texts else {}
        if several:
            now = self._in_dispute(owner)
            disputed = {name for name in several if now.get(name, True)}    # Also if only its name was removed.
            for root, given in texts.items():
                if {record for found in given.values() for record, _ in found} <= disputed:
                    out[root].add(_NOT_SETTLED)
        return out

    @_remembered
    def _texts(self, owner, scope) -> dict:
        """{root: {content: {(record, supplier)}}} over the current originals, with every content of a record.

        Only an original says that its origin is there and what it contains. What was made from it says
        neither, so it falls with the origin. One exception: when an original has only lost its name
        (``remove_alias``), what was made from it still stands for the origin.
        """
        floors, newest, last, (gone, sources) = self._floors(owner), {}, {}, self._withdrawn_by_suppliers(owner)
        rows = [(key, (origin, lineage), revision, json.loads(clauses), content, original, p)
                for key, origin, lineage, revision, clauses, content, original, p in self._db.execute(
                "SELECT r.key, r.origin, r.lineage, r.revision, b.clauses, b.content, b.original, r.provenance "
                f"FROM {self._all()} r JOIN bindings b ON b.key=r.key "
                "WHERE r.owner=? AND r.scope=? AND r.kind='observation'", (owner, scope))]
        for row in rows:
            key, name, revision, *_ = row
            for found, counts in ((newest, key not in gone and revision > floors.get(name, -1)), (last, True)):
                if counts and revision >= (now := found.get(name, (-1, ())))[0]:
                    found[name] = revision, ((*now[1], row) if revision == now[0] else (row,))
        out, nameless = {}, {}

        def give(where, row):
            key, _, _, clauses, content, _, p = row
            where.setdefault(clauses[0][0], {}).setdefault(content, set()).add((canonical(json.loads(key)[:5]), _supplier(p)))
        standing = [row for _, found in newest.values() for row in found]
        for row in standing:
            if row[5]:
                give(out, row)
        if {row[3][0][0] for row in rows if row[5]} - set(out):
            traced, made = self._trace(owner, self._contradicted(owner), None), set()
            for key, _, _, clauses, _, original, _ in standing:
                if key in traced:
                    made |= traced[key].alone
                elif not original and len(clauses) == 1 and len(clauses[0]) == 1:
                    made.add(clauses[0][0])
            latest = {}
            for row in rows:
                # Neither taken back as a source nor replaced by a revision with another origin.
                if row[5] and row[3][0][0] in made and row[0] not in sources and any(
                        row[3] == other[3] for other in last[row[1]][1]):
                    latest.setdefault((row[1], row[3][0][0]), []).append(row)
            for found in latest.values():                     # A text that was corrected does not come back.
                for row in found:
                    if row[2] == max(other[2] for other in found):
                        give(nameless, row)
        return {**nameless, **out}

    @_one_answer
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
        records, _, shown = self._project(owner, scope)
        if shown:    # As long as its contents contradict each other, it is enough that the first one has its origins.
            disputed = self._in_dispute(owner)
            shown = {name: key for name, key in shown.items() if not (name in bound and disputed.get(name))}
        return {"active": {r: next(iter(c)) for r, c in sorted(present.items())
                           if len(c) == 1 and r not in revoked and r not in held},
                "held": held, "released": self._released(owner, scope),
                "disputed": sorted(r for r, c in present.items() if len(c) > 1 and r not in revoked),
                "revoked": sorted(revoked | left),
                "unbound": [r["key"] for r in records if shown.get(r["key"], r["key"]) not in bound]}

    # Projection ------------------------------------------------------------
    def project(self, owner, scope=None) -> dict:
        """Rebuild the active state: highest live revision per lineage, above floors."""
        self._index.fresh()
        records, conflicts, _ = self._project(owner, scope)
        return {"records": records, "conflicts": conflicts}

    @_one_answer
    def _project(self, owner, scope=None):
        """(records, conflicts, {record with several contents: the key of the one that is shown})"""
        floors, gone, best, several = self._floors(owner), self._taken_back(owner), {}, self._contradicted(owner)
        of = {key: name for name, found in several.items() for key in found.contents}
        for key, origin, lineage, revision, kind, sc, state, value, payload in self._db.execute(
                "SELECT key, origin, lineage, revision, kind, scope, state, digest, payload "
                f"FROM {self._all()} WHERE owner=? ORDER BY key", (owner,)):
            if scope is not None and sc != scope:
                continue
            if key in gone or revision <= floors.get((origin, lineage), -1):
                continue
            name = origin, lineage      # "a" with the record "b/c" and "a/b" with the record "c" have the same lineage.
            record = of.get(key, key)
            if name in best:
                (now, _), *_ = best[name]
                if (now["revision"], record) > (revision, now["key"]):
                    continue
                if now["key"] != record:
                    best[name] = []
            best.setdefault(name, []).append(({
                "key": record, "origin": origin, "revision": revision, "kind": kind, "scope": sc, "state": state, "digest": value,
                "payload": json.loads(payload)}, key))
        shown = {item["key"]: (name, found) for name, found in best.items() for item, _ in found[:1]}
        disputed = self._in_dispute(owner)
        kept = self._apply_roots(owner, shown, several, disputed)
        return ([kept[record][0] for record in sorted(kept, key=lambda record: shown[record][0][::-1])], sorted(several),
                {record: key for record, (_, key) in kept.items() if record in several})

    def _apply_roots(self, owner, shown, several, disputed) -> dict:
        """{record: (its item, the key of the content)} of the records that are shown, each with its state.

        A bound record without a live support set is dropped. A superseded revision never returns.
        A record that would stand if its origins were not on hold stays visible as ``on_hold``. So does
        one that rests on an origin with several texts. What was made from an older text of its origin
        does not stand either. An observation is then ``disputed``.
        """
        known, out = {}, {}

        def standing(scope):
            if scope not in known:
                known[scope] = self._standing(owner, scope)
            return known[scope]
        bindings = {k: (row, ()) for k, *row in self._db.execute(
            "SELECT key, original, quorum, content, clauses FROM bindings")} if self.rooted else {}
        traced = self._trace(owner, several, standing) if self.rooted else {}
        for record, (_, found) in shown.items():
            left = []
            for item, key in found:
                if key not in bindings:
                    left.append((item, key))
                    continue
                (original, _, _, clauses), _ = bindings[key]
                level = self._shown(key, item["kind"], bindings[key], traced.get(key), standing(item["scope"]))
                if level == _GONE:
                    continue
                if level == _OLDER or level == _CONTESTED and original:
                    item["state"] = "disputed"                  # shown, never counted as evidence
                elif level == _HELD:
                    item["state"] = "on_hold"
                elif level == _CONTESTED and item["state"] != "disputed":
                    there = standing(item["scope"])
                    roots = traced[key].roots if key in traced else {
                        root for c in json.loads(clauses) if set(c) <= there[2] for root in c}
                    self._hold(item, self._contested(owner, roots, several, disputed, there, item["scope"]))
                left.append((item, key))
            if left:
                place = {key: i for i, key in enumerate(several[record].contents)}.get if record in several else None
                out[record] = min(left, key=lambda x: place(x[1])) if place else left[0]
                if disputed.get(record):
                    out[record][0].update(state="disputed")
                    for field in ("reason", "made_from"):
                        out[record][0].pop(field, None)
        if self.rooted:
            self._set_aside(owner, out, several, traced, disputed, standing)
        return out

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

    def _project(self, owner, scope=None):
        return self._once(super()._project, owner, scope)

    def _traced(self, owner):
        return self._once(super()._traced, owner)

    def evidence(self, owner, scope):
        return self._once(super().evidence, owner, scope)


def source_identity(events, schema=LEGACY_SCHEMA):
    """A stable identity for an M1 event list, independent of row order in SQLite."""
    return {"schema": schema, "count": len(events),
            "digest": digest([[e.revision, e.task_id, e.attempt_id, e.accepted, e.record]
                              for e in events])}
