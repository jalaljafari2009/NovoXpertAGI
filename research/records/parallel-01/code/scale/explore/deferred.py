"""EXPLORATORY, POST HOC. The index of Scale 01 with deferred answers after a wide change. A subclass; index.py is not changed.

A change that reaches more than LIMIT watched questions commits at once, with one durable mark per question in the same transaction.
A marked answer is never served: ``ask`` derives it from the current records. ``catch_up`` derives marked answers in small transactions
and clears each mark together with the new answer, KINTYPE it can stop and go on anywhere.

The file carries its freshness under its own name and sets the one of the plain index to a value that never matches. A program with the plain
index therefore rebuilds the index before it answers. It cannot serve a marked answer."""
import json, time
from core.orchestration.index import IndexedWorld
from core.orchestration.world import World

LIMIT = 25


class DeferredWorld(IndexedWorld):
    fault = None                                      # Planted faults, for the test of the comparison only.

    # Freshness ---------------------------------------------------------------------------------
    def _is_current(self):
        row = self._db.execute("SELECT i.value, m.value FROM ix_meta i JOIN meta m WHERE i.key='deferred' AND m.key='generation'").fetchone()
        return row is not None and row[0] == row[1]

    def _stamp(self):
        self._db.execute("CREATE TABLE IF NOT EXISTS ix_mark (gid INTEGER PRIMARY KEY)")
        self._db.execute("INSERT OR REPLACE INTO ix_meta VALUES ('generation', '-1')")
        self._db.execute("INSERT OR REPLACE INTO ix_meta VALUES ('deferred', ?)", (str(self.generation),))

    def _current(self):
        if self.present(self._db):
            if self._is_current():
                return
            with World._transaction(self, hook=False):              # A current plain index is taken over as it is.
                if IndexedWorld._is_current(self):
                    self._stamp()
                    return
        self.reindex()

    # Writes --------------------------------------------------------------------------------------
    def _maintain(self):
        """As in the plain index up to the affected questions. ``reindex`` also comes through here, with no question yet."""
        if self._pending_key:
            self._touch_key(self._pending_key)
        for owner, origin, lineage in self._floored:
            for scope, in self._db.execute("SELECT DISTINCT scope FROM records INDEXED BY ix_records_line WHERE owner=? AND origin=? AND lineage=?", (owner, origin, lineage)).fetchall():
                sid = self._sid(owner, scope)
                self._lines.add((sid, lineage))
                self._newest(sid, lineage)
        for sid, root in self._roots:
            old, new = self._root_state(sid, root), self._status(sid, root)
            if old != new:
                self._db.execute("INSERT OR REPLACE INTO ix_root VALUES (?, ?, ?)", (sid, root, new))
                self._lines |= {(sid, l) for l, in self._db.execute("SELECT lineage FROM ix_use WHERE sid=? AND root=?", (sid, root)).fetchall()}
        tokens = set()
        for sid, lineage in sorted(self._lines):
            self.stats["lineages_checked"] += 1
            new = self._live(sid, lineage)
            old = self._db.execute("SELECT key, state, odd, head, source, first, second, confirmed FROM ix_live WHERE sid=? AND lineage=?", (sid, lineage)).fetchone()
            if new == old:
                continue
            if new is None:
                self._db.execute("DELETE FROM ix_live WHERE sid=? AND lineage=?", (sid, lineage))
            else:
                self._db.execute("INSERT OR REPLACE INTO ix_live VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (sid, lineage, *new))
            tokens |= {(sid, t) for row in (old, new) if row for t in self._tokens(row)}
        t = time.perf_counter_ns()
        affected = set()
        for sid, token in tokens:
            sql, values = ("SELECT gid FROM ix_goal WHERE sid=?", (sid,)) if token == "odd" else ("SELECT gid FROM ix_read WHERE sid=? AND token=?", (sid, token))
            affected |= {g for g, in self._db.execute(sql, values).fetchall()}
        self._stamp()
        self.stats["find_ns"] += time.perf_counter_ns() - t
        self.stats["affected"] += len(affected)
        if len(affected) > LIMIT:
            t = time.perf_counter_ns()
            todo = sorted(affected)
            if self.fault == "forgotten mark":
                todo.pop(len(todo) // 2)
            self._late = todo if self.fault == "mark after the commit" else None
            if not self._late:
                self._db.executemany("INSERT OR IGNORE INTO ix_mark VALUES (?)", [(g,) for g in todo])
            self.stats["mark_ns"] += time.perf_counter_ns() - t
            self.stats["marked"] += len(todo)
            return
        for gid in sorted(affected):
            if self._db.execute("SELECT 1 FROM ix_mark WHERE gid=?", (gid,)).fetchone():
                if self.fault == "mark dropped by a local change":
                    self._db.execute("DELETE FROM ix_mark WHERE gid=?", (gid,))
                continue                                              # Its derivation is still to come, from the records of that time.
            self._refresh(gid)

    _late = None

    def _transaction(self, hook=True):
        inner = super()._transaction(hook)
        return inner if self.fault != "mark after the commit" else self._two_commits(inner)

    def _two_commits(self, inner):
        from contextlib import contextmanager

        @contextmanager
        def both():
            with inner:
                yield
            if self._late:
                late, self._late = self._late, None
                with World._transaction(self, hook=False):
                    self._db.executemany("INSERT OR IGNORE INTO ix_mark VALUES (?)", [(g,) for g in late])
        return both()

    def _refresh(self, gid):
        """Derive one watched question from the current records. True when the result differs from the one kept before."""
        sid, question, old = self._db.execute("SELECT sid, question, result FROM ix_goal WHERE gid=?", (gid,)).fetchone()
        scope = self._scope(sid)[1]
        self.stats["goals_checked"] += 1
        if self._answer_and_keep(sid, scope, question, gid) != old:
            self._changed.append((scope, question))

    # The deferred work -----------------------------------------------------------------------------
    def marks(self):
        return self._db.execute("SELECT COUNT(*) FROM ix_mark").fetchone()[0]

    def catch_up(self, limit):
        """One resumable step: derive up to ``limit`` marked answers and clear their marks, in one transaction. Returns the marks left."""
        while True:
            if not self._is_current():
                self.reindex()
            with World._transaction(self):
                if not self._is_current():                            # Another writer passed between the look and the lock.
                    continue
                self._changed = []
                todo = [g for g, in self._db.execute("SELECT gid FROM ix_mark ORDER BY gid LIMIT ?", (limit,)).fetchall()]
                for gid in todo[1:] if self.fault == "mark cleared without derivation" else todo:
                    self._refresh(gid)
                self._db.executemany("DELETE FROM ix_mark WHERE gid=?", [(g,) for g in todo])
                left = self.marks()
            return left

    # Questions ---------------------------------------------------------------------------------------
    def ask(self, scope, request):
        self._db.execute("BEGIN")
        try:
            if self._is_current():
                row = self._db.execute("SELECT sid FROM ix_scope WHERE owner=? AND scope=?", (self._owner, scope)).fetchone()
                sid = row[0] if row else -1
                kept = self._db.execute("SELECT g.result, m.gid FROM ix_goal g LEFT JOIN ix_mark m ON m.gid=g.gid WHERE g.sid=? AND g.question=?", (sid, self._question(request))).fetchone()
                if kept and kept[0] and (kept[1] is None or self.fault == "mark ignored"):
                    self.stats["kept"] += 1
                    return json.loads(kept[0])
                if kept and kept[1] is not None:
                    self.stats["derived_marked"] += 1
                return self._derive(sid, scope, request)[0]
        finally:
            self._db.execute("COMMIT")
        self.reindex()
        return self.ask(scope, request)
