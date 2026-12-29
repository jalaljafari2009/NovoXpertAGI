"""The store adapter of Scale 01, for the lab arms and for the integration step. It adds no semantics of its own except one:
a withdrawal is delivered only when its sender is the registered holder of the source. The native journal has no such check.

    store = Store(path, indexed=True, authority=AUTHORITY)      open(path); indexed=False is the native projection (arm B)
    store.apply(event)            one operation of the log -> outcome       store.withdraw(origin, lineage, revision, by)
    store.query(scope, a, b)      the result of the command line request ``ask``       store.watch(scope, [[a, b], ...])
    store.rebuild(events)         a new empty file fed with a log, native calls, one transaction per 2,000 operations
    store.digest(scope)           hash of the live records with state, and of active, disputed and revoked origins
    store.changed                 questions whose result the last write changed (indexed only)
"""
from contextlib import nullcontext
import hashlib, json, sys
from pathlib import Path
SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from applications.cli.v3 import OWNER, _ask  # noqa: E402
from core.orchestration.index import IndexedWorld  # noqa: E402
from core.orchestration.world import Key, World, canonical  # noqa: E402

sha = lambda v: hashlib.sha256(canonical(v).encode()).hexdigest()


class Store:
    def __init__(self, path, indexed, authority):
        self.world = IndexedWorld(path, OWNER, _ask) if indexed else World(path)
        self.indexed, self.authority = indexed, authority

    def close(self):
        self.world.close()

    def apply(self, op):
        w, how = self.world, op["op"]
        if how in ("withdraw", "remove_alias", "revoke_root"):
            name = op["root"].split(":")[0] if how == "revoke_root" else op["origin"]
            if self.authority.get(name) != op["by"]:
                return "refused"
            owner = op.get("partition", OWNER)
            if how == "revoke_root":
                return w.revoke_root(owner, op["scope"], op["root"])
            return list(getattr(w, how)(owner, op["origin"], op["lineage"], op["revision"]))
        key = Key(OWNER, *op["key"])
        if how == "promote":
            return w.promote(key, Key(OWNER, *op["evidence"]))
        args = (key, op["kind"], op["scope"], op["payload"], op["provenance"], op["state"])
        if not any(op.get(k) for k in ("root", "upstream", "clauses")):
            return w.admit(*args).outcome
        return w.admit_evidence(*args, root=op.get("root"), upstream=[Key(OWNER, *k) for k in op.get("upstream", ())], clauses=op.get("clauses", ()),
                                quorum=op.get("quorum", 1), content=op.get("content")).outcome

    def withdraw(self, origin, lineage, revision, by):
        return self.apply(dict(op="withdraw", origin=origin, lineage=lineage, revision=revision, by=by))

    def query(self, scope, a, b):
        request = {"question": [a, b]}
        return self.world.ask(scope, request) if self.indexed else _ask(self.world, scope, request)

    def watch(self, scope, questions):
        if self.indexed:
            self.world.watch(scope, [{"question": list(q)} for q in questions])

    @property
    def changed(self):
        return [(s, json.loads(q)["question"]) for s, q in self.world.changed] if self.indexed else None

    def load(self, ops, chunk=2000):
        """Many operations through the same native methods, with fewer commits."""
        w, real, out = self.world, self.world._transaction, []
        for i in range(0, len(ops), chunk):
            with real():
                w._transaction = lambda hook=True: nullcontext()
                try:
                    out += [self.apply(op) for op in ops[i:i + chunk]]
                finally:
                    del w._transaction
        return out

    @classmethod
    def rebuild(cls, path, events, authority, indexed=False):
        with_new = cls(path, False, authority)
        with_new.load(events)
        if not indexed:
            return with_new
        with_new.close()
        return cls(path, True, authority)

    def digest(self, scope, native=False):
        if self.indexed and not native:
            rows, roots = self.world.view(scope)
            return sha([rows, {k: [r for r, s in roots.items() if s == k] for k in ("active", "disputed", "revoked")}])
        e = self.world.evidence(OWNER, scope)
        return sha([[[r["key"], r["state"]] for r in self.world.project(OWNER, scope)["records"]], {k: sorted(e[k]) for k in ("active", "disputed", "revoked")}])
