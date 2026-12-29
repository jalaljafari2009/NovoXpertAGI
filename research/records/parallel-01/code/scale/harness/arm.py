"""One arm in its own process: python -B arm.py B|C FILE. One JSON command per line in, one JSON answer per line out.
python -B arm.py B|C FILE cold SCOPE A B: open and answer once. python -B arm.py B|C FILE crash before|after: read one event, die around its commit."""
import ctypes, json, os, sys, time
from ctypes import wintypes
START = time.perf_counter_ns()
from adapter import OWNER, Store, _ask, canonical, sha
from adapters.readers.world_bridge import relations
from core.orchestration.composition import rules
from core.orchestration.index import _Cone
from authority import AUTHORITY


class Memory(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ("peak_set", "set", "a", "b", "c", "d", "commit", "peak_commit")]


class Io(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in ("reads", "writes", "other", "read_bytes", "write_bytes", "other_bytes")]


K = ctypes.WinDLL("kernel32")
K.GetCurrentProcess.restype = wintypes.HANDLE
K.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
K.GetProcessIoCounters.argtypes = [wintypes.HANDLE, ctypes.c_void_p]


def memory():
    m = Memory()
    K.K32GetProcessMemoryInfo(K.GetCurrentProcess(), ctypes.byref(m), ctypes.sizeof(m))
    return dict(peak_resident=m.peak_set, resident=m.set, peak_committed=m.peak_commit)


def written():
    i = Io()
    K.GetProcessIoCounters(K.GetCurrentProcess(), ctypes.byref(i))
    return i.write_bytes


class Rows:
    """A cursor that counts the rows handed to Python."""

    def __init__(self, cursor, db):
        self.c, self.db = cursor, db

    def __iter__(self):
        for row in self.c:
            self.db.rows += 1
            yield row

    def fetchone(self):
        row = self.c.fetchone()
        self.db.rows += row is not None
        return row

    def fetchall(self):
        rows = self.c.fetchall()
        self.db.rows += len(rows)
        return rows

    @property
    def lastrowid(self):
        return self.c.lastrowid


class Database:
    """The connection with a write-lock clock and, when asked, a row counter."""

    def __init__(self, db):
        self.db, self.rows, self.counting, self.locked, self._at = db, 0, False, 0, None

    def execute(self, sql, *args):
        cursor = self.db.execute(sql, *args)
        if sql == "BEGIN IMMEDIATE":
            self._at = time.perf_counter_ns()
        elif self._at and sql in ("COMMIT", "ROLLBACK"):
            self.locked += time.perf_counter_ns() - self._at
            self._at = None
        return Rows(cursor, self) if self.counting else cursor

    def __getattr__(self, name):
        return getattr(self.db, name)


class Memo:
    """The native projection of one moment, computed once and read many times. For checks, never for timing."""

    def __init__(self, world):
        self.world, self.kept = world, {}

    def project(self, owner, scope=None):
        if scope not in self.kept:
            self.kept[scope] = self.world.project(owner, scope)
        return self.kept[scope]


def proofs(links, table, start, goal):
    """Every derivation of the records an arm really holds: (relation, set of record keys). Digest of the minimal ones and of the cheapest cost."""
    out, found = {}, set()
    for h, w, t, k in links:
        out.setdefault(h, []).append((w, t, k))

    def join(part):
        if len(part) == 1:
            return {(part[0][0], frozenset([part[0][1]]))}
        return {(w, a | b | {rule}) for cut in range(1, len(part)) for x, a in join(part[:cut]) for y, b in join(part[cut:]) for w, rule in table.get((x, y), {}).items()}

    def go(node, seen, part):
        if node == goal and part:
            found.update(join(part))
        elif len(part) < 4:
            for w, t, k in out.get(node, ()):
                if t not in seen:
                    go(t, seen | {t}, part + [(w, k)])
    go(start, {start}, [])
    least = [(w, k) for w, k in found if not any(v == w and j < k for v, j in found)]
    cost = {}
    for w, k in least:
        cost[w] = min(cost.get(w, 99), len(k))
    return sha([sorted([w, sorted(k)] for w, k in least), sorted(cost.items())])


class Arm:
    def __init__(self, arm, path):
        t = time.perf_counter_ns()
        self.arm, self.path, self.store = arm, path, Store(path, arm == "C", AUTHORITY)
        fault = os.environ.get("SCALE_FAULT")                  # Planted faults, for the test of the comparison only.
        if fault and arm == "C":
            from tests.integration.test_world_index import Faulty
            self.store.world.__class__ = Faulty
            self.store.world.fault = fault
        self.opened = time.perf_counter_ns() - t
        self.w = self.store.world
        self.db = self.w._db = Database(self.w._db)
        self.w._before_commit = self.look
        self.journal, self.memo = 0, None

    def look(self):
        try:
            self.journal += os.stat(self.path + "-journal").st_size
        except OSError:
            pass

    def event(self, ops):
        self.memo, self.journal, self.db.rows, self.db.locked, self.db.counting = None, 0, 0, 0, True
        before = dict(self.w.stats) if self.arm == "C" else {}
        io, cpu, t, out, changed = written(), time.process_time(), time.perf_counter_ns(), [], {}
        for op in ops:
            out.append(self.store.apply(op))
            for s, q in self.store.changed or () if out[-1] != "refused" else ():
                changed[s, tuple(q)] = 1
        ns = time.perf_counter_ns() - t
        row = dict(out=out, ns=ns, cpu=time.process_time() - cpu, written=written() - io, journal=self.journal, rows=self.db.rows, lock_ns=self.db.locked)
        self.db.counting = False
        if self.arm == "C":
            row.update(changed=[[list(q), sha(self.store.query(s, *q))] for s, q in sorted(changed)], stats={k: v - before.get(k, 0) for k, v in self.w.stats.items() if v != before.get(k, 0)})
        return row

    def ask(self, scope, q, count=False, derive=False):
        self.db.rows, self.db.counting = 0, count
        cpu, t = time.process_time(), time.perf_counter_ns()
        if derive:
            sid, = self.db.execute("SELECT sid FROM ix_scope WHERE owner=? AND scope=?", (OWNER, scope)).fetchone()
            self.db.execute("BEGIN")
            out = self.w._derive(sid, scope, {"question": q})[0]
            self.db.execute("COMMIT")
        else:
            out = self.store.query(scope, *q)
        row = dict(ns=time.perf_counter_ns() - t, cpu=time.process_time() - cpu, sha=sha(out), rows=self.db.rows)
        self.db.counting = False
        return row

    def check(self, scope, qs, proof=True):
        out = []
        if self.arm == "B":
            self.memo = self.memo or Memo(self.w)
            links, table = relations(self.memo, OWNER, scope), rules(self.memo, OWNER, scope)
        else:
            sid, = self.db.execute("SELECT sid FROM ix_scope WHERE owner=? AND scope=?", (OWNER, scope)).fetchone()
        for q in qs:
            if self.arm == "C" and proof:
                cone = _Cone(self.w.cone(sid, scope, {"question": q})[0])
                links, table = relations(cone, OWNER, scope), rules(cone, OWNER, scope)
            answer = _ask(self.memo, scope, {"question": q}) if self.arm == "B" else self.store.query(scope, *q)
            out.append([sha(answer), proofs(links, table, *q) if proof else None])
        return out

    def goals(self, scope, qs):
        return [[q, a] for q, (a, _) in zip(qs, self.check(scope, qs, proof=False))]

    def digest(self, scope, native=False):
        return self.store.digest(scope, native)

    def watch(self, goals):
        t = time.perf_counter_ns()
        for scope, qs in goals.items():
            self.store.watch(scope, qs)
        return time.perf_counter_ns() - t

    def reindex(self):
        dump = lambda: sha([list(map(list, self.db.execute(q))) for q in (
            "SELECT s.scope, l.lineage, l.key, l.state, l.odd FROM ix_live l JOIN ix_scope s USING (sid) ORDER BY 1, 2", "SELECT s.scope, g.question, g.result, g.tokens FROM ix_goal g JOIN ix_scope s USING (sid) ORDER BY 1, 2",
            "SELECT s.scope, r.root, r.status FROM ix_root r JOIN ix_scope s USING (sid) WHERE r.status != 'absent' ORDER BY 1, 2", "SELECT s.scope, r.token, g.question FROM ix_read r JOIN ix_scope s USING (sid) JOIN ix_goal g USING (gid) ORDER BY 1, 2, 3")])
        old, t = dump(), time.perf_counter_ns()
        self.w.reindex()
        return dict(ns=time.perf_counter_ns() - t, equal=old == dump())

    def state(self):
        return dict(memory(), opened_ns=self.opened, generation=self.w.generation, counts=self.w.counts(), file=os.path.getsize(self.path), cpu=time.process_time(), stats=dict(getattr(self.w, "stats", {})),
                    pending=self.db.execute("SELECT COUNT(*) FROM pending").fetchone()[0] if self.w.rooted else 0, mode=self.db.execute("PRAGMA journal_mode").fetchone()[0], sync=self.db.execute("PRAGMA synchronous").fetchone()[0])


def main():
    arm, path = sys.argv[1:3]
    a = Arm(arm, path)
    if len(sys.argv) > 3 and sys.argv[3] == "cold":
        t = time.perf_counter_ns()
        got = sha(a.store.query(sys.argv[4], *sys.argv[5:7]))
        return print(json.dumps(dict(import_ns=t - START - a.opened, open_ns=a.opened, first_answer_ns=time.perf_counter_ns() - t, sha=got, reindex=getattr(a.w, "stats", {}).get("reindex", 0))))
    if len(sys.argv) > 3 and sys.argv[3] == "crash":
        op = json.loads(sys.stdin.readline())
        if sys.argv[4] == "before":
            a.w._before_commit = lambda: os._exit(9)
        a.store.apply(op)
        os._exit(9)
    for line in sys.stdin:
        c = json.loads(line)
        name, args = c[0], c[1:]
        if name == "quit":
            a.store.close()
            return
        print(json.dumps(getattr(a, name)(*args), separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
