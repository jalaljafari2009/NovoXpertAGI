# SPDX-License-Identifier: MIT
"""Find the few records that one request needs, without reading the whole world journal.

The index is a reverse lookup and nothing else. For every record it holds what the record is
about: its name, person, story, pair of relations, origin, content and sources. It holds no state and no
answer. Those are worked out by the code in world.py and above it, which stays as it is and
runs on a **slice**: the records that the request names and everything that decides about them.

A slice is closed. With a record come all revisions of its name, every record that shows one of
its origins, every origin with the same content, the notes about them, what it was made from and
what was made from it, records that say the same on the same origins, and all teachings,
confirmations and challenges of its pair. While a slice is open, temporary views named
``records``, ``bindings`` and ``contents`` stand before the tables, so an unchanged query reads
the slice. Code that has to see the whole table says ``main.records``.

A record name can have several contents (world.py, schema v6). Each one is filed under its own
key, with its own origins and sources. All contents of a name have one lineage, so a slice with
one of them has all.

The index is derived data in the same file, in the tables ``ix_*``:

* It is written in the transaction of the record. An old journal gets it with its first write.
* It carries the ``generation`` of the journal. After a write by code without an index the two
  differ. A reader then reads everything, and the next write builds the index again.
* Deleting the tables, or one of them, loses nothing. Rows that somebody deletes from them are not
  missed: counting them would take as long as a question, and longer with every record.

A record is ``odd`` when it has a fault in shape.py. It supports nothing and can only hold a rule, but every slice of its
scope takes it in, so that each command can name it. That is limited by MAX_ODD, and beyond it
requests read everything, as before. ``Index.crowded`` then says why. A record that the
owner has withdrawn does not count, so the owner can end this. A row that was changed by hand
without a new generation is not noticed.
"""
from __future__ import annotations

from hashlib import sha256
import json

from .shape import doubt_origins, fault

VERSION = "novoxpert.world-index/4"        # 2: odd as in shape.py. 3: every content of a record. 4: every pair of a record.
MAX_ODD = 100                              # So many odd records of one scope a slice takes in.
SMALL = 64                                 # Up to so many records, reading all is faster than choosing.
# Labels from adapters/readers: an opened origin, a teaching, and what was shared in a file.
ORIGIN, TAUGHT, SHARED = "novoxpert.origin/1", "novoxpert.taught-rule/1", "novoxpert.share/1"
_TABLES = (
    "CREATE TABLE ix_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID",
    "CREATE TABLE ix_key (n INTEGER PRIMARY KEY, key TEXT NOT NULL)",
    "CREATE TABLE ix_look (token BLOB NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (token, n)) WITHOUT ROWID",
)
_VIEW = "CREATE TEMP VIEW {0} AS SELECT t.* FROM temp.ix_near n CROSS JOIN main.{0} t ON t.key=n.key"
_VIEWS = ("records", "bindings", "contents")
_PAIRS = {"compose": 2, "rule": 3, "confirms": 3, "refutes": 3}     # field: its number of words
_LINK = {"head", "relation", "tail"}

_canonical = json.JSONEncoder(sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode   # As in world.py.


def _token(owner, scope, sort, value):
    """Sixteen bytes. Two values with one token would only make a slice larger."""
    # ascii() writes strings, whole numbers, lists and None in one way only, and is much faster than json.
    return sha256(ascii((owner, None if sort == "line" else scope, sort, value)).encode()).digest()[:16]


def _words(value, count=None):
    return type(value) is list and all(isinstance(w, str) for w in value) and count in (None, len(value))


def line_of(key):
    """The lineage in the text of a key, or None."""
    try:
        _, store, _, record, *_ = json.loads(key)
        return store + "/" + record
    except (TypeError, ValueError):
        return None


def name_of(key):
    """The key of the record that this content came under. The first content has the key of its record."""
    parts = json.loads(key)
    return _canonical(parts[:5]) if len(parts) > 5 else key


def _pairs(p):
    """Every pair that a record is about. Another program may add a field ``rule`` of its own to a challenge."""
    return [list(pair) for pair in sorted({tuple(p[f][:2]) for f, n in _PAIRS.items() if _words(p.get(f), n)})]


def _odd(p):
    """Nothing rests on such a record. A slice takes it in so that it can be named, and can hold a rule."""
    return fault(p) is not None


def _filed(lineage, p):
    """(sort, value) of everything a record is found by, without the origins that it is bound to."""
    yield "line", lineage
    if _odd(p):
        yield "odd", None                  # Every slice takes it in, so nothing else has to find it.
        return
    if _LINK <= set(p) and all(isinstance(p[f], str) for f in _LINK):
        yield "head", p["head"]
    if isinstance(p.get("source"), str):
        yield "source", p["source"]
    for pair in _pairs(p):
        yield "pair", pair
    if isinstance(p.get("confirmed"), str):
        yield "confirmed", p["confirmed"]
    for field in ("withdrawn", "withdrawn_origin"):
        if isinstance(p.get(field), str):
            yield "note", p[field]
    if _words(p.get("origin_roots")):                         # A teaching may wait for its origin without a rule.
        for root in sorted(set(p["origin_roots"])):
            yield "use", root
    if p.get("schema") == ORIGIN and isinstance(p.get("kind"), str) and isinstance(p.get("name"), (str, type(None))):
        yield "name", [p["kind"], p["name"]]
    if p.get("schema") == SHARED:
        yield "shared", None
    if p.get("schema") in (SHARED, TAUGHT) and isinstance(p.get("check"), str):
        yield "check", p["check"]


def _bindable(p):
    """Would ``bind_origins`` look at this record while it has no origin?"""
    return not _odd(p) and (
        _LINK <= set(p) or "compose" in p or p.get("schema") == TAUGHT or p.get("confirmed") is not None)


def _filed_origins(kind, original, content, clauses, value, sources):
    yield "same", [value, clauses]
    for source in sources:
        yield "made", source
    for root in sorted({r for c in clauses for r in c}):
        yield "use", root
    if original or (kind == "observation" and len(clauses) == 1 and len(clauses[0]) == 1):
        yield "show", clauses[0][0]
    if original:
        yield "content", content


def _about_root(root):
    # An origin that is opened later has its own name as its content.
    return [("show", root), ("note", root), ("content", sha256(_canonical(root).encode()).hexdigest())]


def links(key, p, content=None, clauses=(), value=None, sources=()):
    """(sort, value) of everything that decides about one record or is shown with it."""
    name = name_of(key)
    out = [("line", line_of(key)), ("confirmed", name), ("note", name), ("made", name)]
    out += [("line", line_of(source)) for source in sources]
    if clauses:                            # Another record that says the same can stand in for a source.
        out.append(("same", [value, [list(c) for c in clauses]]))
    roots = {r for c in clauses for r in c}
    if content is not None:
        out.append(("content", content))
    if not _odd(p):
        roots |= {*p.get("origin_roots", ()), *([p["root"]] if p.get("schema") == ORIGIN else ())}
        out += [("line", line_of(k)) for k in (*(p.get("depends_on") or ()), p.get("confirmed")) if k and line_of(k)]
        if p.get("schema") in (SHARED, TAUGHT) and isinstance(p.get("check"), str):
            out.append(("check", p["check"]))          # One number can stand for teachings of different rules.
        if p.get("schema") == SHARED:                  # The teaching behind it may have had another rule before.
            out.append(("line", "/".join(map(str, p["identity"][1:]))))
        if p.get("admission") is not None:
            out.append(("line", p["admission"]))
        if _pairs(p):
            out += [("pair", pair) for pair in _pairs(p)]
            if p.get("story") is not None:
                out += [("source", p["story"]), ("name", ["story", p["story"]])]
            if p.get("reference") is not None:
                out.append(("name", ["reference", p["reference"]]))
    else:
        roots |= set(doubt_origins(p))                 # A damaged doubt holds its rule until they fall.
    for root in sorted(roots):
        out += _about_root(root)
    return out


class Index:
    """The lookup tables of one open journal, and at most one open slice."""

    def __init__(self, db):
        self._db = db
        self._writing = False
        self._fill = None                  # Set while a slice is open: [(owner, scope, function)].
        self._keys, self._seen, self._roots, self._at = set(), set(), set(), None
        self._strange = []                 # The names of the odd records that every slice takes in.
        self.stamp = 0                     # Another number whenever the slice shows something else.
        self.crowded = None                # How many odd records made a request read everything.

    # The tables ------------------------------------------------------------------
    def _exists(self, name):
        return self._db.execute("SELECT 1 FROM main.sqlite_master WHERE name=?", (name,)).fetchone() is not None

    def _generation(self):
        return self._db.execute("SELECT value FROM meta WHERE key='generation'").fetchone()[0]

    def current(self):
        """Is there a whole index of this version that has seen every write? Its rows are not counted."""
        tables, = self._db.execute(
            "SELECT COUNT(*) FROM main.sqlite_master WHERE type='table' AND name IN ('ix_meta', 'ix_key', 'ix_look')").fetchone()
        return tables == len(_TABLES) and dict(self._db.execute("SELECT key, value FROM ix_meta")) == {
            "version": VERSION, "generation": self._generation()}

    def _stored(self):
        """The tables that hold contents."""
        return ("records", "contents") if self._exists("contents") else ("records",)

    def _stored_as(self, key, columns):
        """These columns of one content, from the whole journal."""
        return next(row for table in self._stored() if (row := self._db.execute(
            f"SELECT {columns} FROM main.{table} WHERE key=?", (key,)).fetchone()))

    def has(self, key):
        """Is this record in the open slice?"""
        return self._fill is not None and key in self._keys

    def _size(self):
        return self._db.execute("SELECT MAX(n) FROM ix_key").fetchone()[0] or 0

    def drop(self):
        for name in ("ix_look", "ix_key", "ix_meta"):
            self._db.execute("DROP TABLE IF EXISTS main." + name)

    def build(self):
        """Everything again from the stored rows, inside the transaction of the caller."""
        self.drop()
        for statement in _TABLES:
            self._db.execute(statement)
        self._db.executemany("INSERT INTO ix_meta VALUES (?, ?)", [("version", VERSION), ("generation", "")])
        rooted, rows, n = self._exists("bindings"), [], 0
        for table in self._stored():
            for key, owner, scope, lineage, kind, payload, value, original, content, clauses in self._db.execute(
                    "SELECT r.key, r.owner, r.scope, r.lineage, r.kind, r.payload, r.digest, "
                    + (f"b.original, b.content, b.clauses FROM main.{table} r LEFT JOIN main.bindings b ON b.key=r.key "
                       if rooted else f"NULL, NULL, NULL FROM main.{table} r ") + "ORDER BY r.rowid"):
                n, p = n + 1, json.loads(payload)
                filed = list(_filed(lineage, p))
                if clauses is not None:
                    filed += _filed_origins(kind, original, content, json.loads(clauses), value, self.sources(key))
                elif _bindable(p):
                    filed.append(("open", None))
                self._db.execute("INSERT INTO ix_key VALUES (?, ?)", (n, key))
                rows += [(token, n) for token in {_token(owner, scope, *f) for f in filed}]
                if any(sort == "odd" for sort, _ in filed):
                    rows.append((_token(owner, None, "odd", None), n))
                if len(rows) > 500000:
                    self._db.executemany("INSERT OR IGNORE INTO ix_look VALUES (?, ?)", sorted(rows))
                    rows = []
        self._db.executemany("INSERT OR IGNORE INTO ix_look VALUES (?, ?)", sorted(rows))

    def contents(self):
        """{(token, record key)}: what the index says, without its internal numbers. For checks."""
        return {(token.hex(), key) for token, key in self._db.execute(
            "SELECT l.token, k.key FROM ix_look l JOIN ix_key k ON k.n=l.n")}

    def sources(self, key):
        """The records that one record was made from."""
        return [source for source, in self._db.execute("SELECT source FROM made_from WHERE key=? ORDER BY source", (key,))
                ] if self._exists("made_from") else []

    # One write -------------------------------------------------------------------
    def begin(self):
        """Called first in every writing transaction. Return whether the index had to be built."""
        built = not self.current()
        if built:
            self.close()
            self.build()
        else:
            self.fresh()
        self._writing = True
        return built

    def finish(self):
        self._at = self._generation()
        self._db.execute("UPDATE ix_meta SET value=? WHERE key='generation'", (self._at,))

    def ended(self, committed):
        self._writing = False
        if not committed:
            self._at = None                # What was added to the slice is gone. It is filled again.
            if self._fill is None:
                self._drop_views()         # A slice that was closed in this transaction has come back.

    def _put(self, n, owner, scope, filed):
        self._db.executemany("INSERT OR IGNORE INTO ix_look VALUES (?, ?)",
                             [(_token(owner, scope, *f), n) for f in filed])

    def file(self, key, owner, scope, lineage, kind, payload):
        """One new record, or one more content of it."""
        payload = json.loads(_canonical(payload))         # As it is read again, for example without tuples.
        filed = list(_filed(lineage, payload))
        if _bindable(payload):
            filed.append(("open", None))
        n = self._db.execute("INSERT INTO ix_key (key) VALUES (?)", (key,)).lastrowid
        self._put(n, owner, scope, filed)
        if ("odd", None) in filed:
            self._put(n, owner, None, [("odd", None)])
        if self._fill is not None:
            self._take(key)

    def file_origins(self, key, owner, scope, lineage, kind, original, content, clauses, value, sources):
        """The origins of a record that is filed already."""
        n, = self._db.execute("SELECT k.n FROM ix_look l CROSS JOIN ix_key k ON k.n=l.n WHERE l.token=? AND k.key=?",
                              (_token(owner, scope, "line", lineage), key)).fetchone()
        self._put(n, owner, scope, _filed_origins(
            kind, original, content, json.loads(_canonical(clauses)), value, sorted(set(sources))))
        self._db.execute("DELETE FROM ix_look WHERE token=? AND n=?", (_token(owner, scope, "open", None), n))

    # The slice -------------------------------------------------------------------
    @property
    def sliced(self):
        return self._fill is not None

    def _find(self, owner, scope, sort, value):
        return [k for k, in self._db.execute(
            "SELECT k.key FROM ix_look l CROSS JOIN ix_key k ON k.n=l.n WHERE l.token=?",
            (_token(owner, scope, sort, value),))]

    def _take(self, key):
        self._keys.add(key)
        self.stamp += 1
        self._db.execute("INSERT OR IGNORE INTO temp.ix_near VALUES (?)", (key,))

    def open(self, owner, scope, fill):
        """Open a slice, or widen the open one. ``fill(near)`` says what belongs to it.

        It is closed again when there are too many odd records. That must happen before a
        savepoint, because a rollback to it would bring the views back.

        Return True when this call opened it. Without a usable index nothing happens, and every
        query reads the whole journal. scope: None for all scopes of the owner.
        """
        if not (self._writing or self.current()) or self._fill is None and self._size() <= SMALL or self._crowd(owner, scope):
            self.close()
            return False
        opened = self._fill is None
        if opened:
            self._db.execute("CREATE TEMP TABLE IF NOT EXISTS ix_near (key TEXT PRIMARY KEY) WITHOUT ROWID")
            self._clear()
            for name in _VIEWS:
                self._db.execute(_VIEW.format(name))
            self._fill, self._at = [], self._generation()
        else:
            self.fresh()
        if self._fill is None:             # Another writer has just passed the index by.
            return False
        self._fill.append((owner, scope, fill))
        self._choose(owner, scope, fill)
        return opened and self._fill is not None

    def _choose(self, owner, scope, fill):
        near = Near(self, owner, scope)
        near.reach([("line", lineage) for lineage in self._strange])
        fill(near)

    def _crowd(self, owner, scope, more=0):
        """Are there too many odd records for a slice? more: how many are about to be stored."""
        found = [row for table in self._stored() for row in self._db.execute(
            f"SELECT r.lineage FROM ix_look l CROSS JOIN ix_key k ON k.n=l.n CROSS JOIN main.{table} r ON r.key=k.key "
            "LEFT JOIN floors f ON f.owner=r.owner AND f.origin=r.origin AND f.lineage=r.lineage "
            "WHERE l.token=? AND r.revision > COALESCE(f.revision, -1) LIMIT ?",
            (_token(owner, scope, "odd", None), MAX_ODD + 1))]
        self._strange = sorted({lineage for lineage, in found})
        count = len(found) + more
        crowded = count > MAX_ODD
        self.crowded = count if crowded else None
        return crowded

    def _clear(self):
        self.stamp += 1
        self._db.execute("DELETE FROM temp.ix_near")
        self._keys, self._seen, self._roots = set(), set(), set()

    def fresh(self):
        """Another writer may have added to the slice. Then it is chosen again."""
        if self._fill is None or self._writing or self._at == self._generation():
            return
        if not self.current():
            return self.close()
        self._clear()
        self._at = self._generation()
        for owner, scope, fill in list(self._fill):
            if self._crowd(owner, scope):
                return self.close()
            self._choose(owner, scope, fill)
            if self._fill is None:
                return

    def close(self):
        if self._fill is not None:
            self._fill = None
            self._drop_views()

    def _drop_views(self):
        self.stamp += 1
        for name in _VIEWS:
            self._db.execute("DROP VIEW IF EXISTS temp." + name)


class NoIndex:
    """For a small copy, and to compare with: no tables and no slice. Every request reads everything."""
    sliced, crowded, stamp = False, None, 0

    def __init__(self, db=None):
        pass

    def begin(self):
        return False

    def open(self, *_):
        return False

    def has(self, key):
        return False

    def nothing(self, *_):
        pass
    finish = ended = fresh = file = file_origins = close = nothing


class Near:
    """What a slice is chosen with: look something up, and take it in with all that decides about it."""

    def __init__(self, index, owner, scope):
        self._index, self._owner, self._scope = index, owner, scope

    def records(self, sort, value):
        """[(key, payload)] of the records filed under one value, whatever their state is."""
        return [(name_of(key), json.loads(self._index._stored_as(key, "payload")[0]))
            for key in self._index._find(self._owner, self._scope, sort, value)]

    def expect(self, key, payload):
        """A record is about to be stored. If it is one odd record too many, everything is read from now on."""
        if _odd(payload) and self._index._crowd(self._owner, self._scope, 1):
            self._index.close()

    def reach(self, wanted):
        """Take in everything filed under these (sort, value), and what decides about it.

        "root" stands for an origin with its notes and the origins of equal content.
        """
        ix, db = self._index, self._index._db
        if not ix.sliced:
            return
        rooted = ix._exists("bindings")
        todo = [(self._scope, *link) for w in wanted for link in (_about_root(w[1]) if w[0] == "root" else [w])]
        while todo:
            scope, sort, value = todo.pop()
            if sort == "show":
                ix._roots.add((scope, value))
            token = _token(self._owner, scope, sort, value)
            if token in ix._seen:
                continue
            ix._seen.add(token)
            for key in ix._find(self._owner, scope, sort, value):
                if key in ix._keys:
                    continue
                ix._take(key)
                own, payload, value = ix._stored_as(key, "scope, payload, digest")
                bound = rooted and db.execute("SELECT content, clauses FROM main.bindings WHERE key=?", (key,)).fetchone()
                todo += [(own, *link) for link in links(
                    key, json.loads(payload), *((bound[0], json.loads(bound[1]), value, ix.sources(key)) if bound else ()))]

    def reach_what_rests_on_it(self):
        """Also the records that rest on an origin of the slice, as far as it has been chosen."""
        self.reach([("use", root) for scope, root in sorted(self._index._roots, key=str) if scope == self._scope])
