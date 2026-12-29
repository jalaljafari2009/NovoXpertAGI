"""One arm in its own process, JSON lines as in harness/arm.py. python -B arm_d.py C|D FILE      C is the frozen index, D the deferred one.
python -B arm_d.py D FILE crash change|change_before|step: read one operation (or a step size) and die right behind, or before, the commit."""
import json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "harness"))
import adapter
import arm as base
from deferred import DeferredWorld


class Arm(base.Arm):
    def __init__(self, arm, path):
        if arm == "D":
            adapter.IndexedWorld = DeferredWorld
            DeferredWorld.fault = os.environ.get("DEFER_FAULT")
        super().__init__("C", path)
        self.opened_with = time.perf_counter_ns()

    def step(self, limit):
        self.db.rows, self.db.locked, self.db.counting, self.journal = 0, 0, True, 0
        io, cpu, t = base.written(), time.process_time(), time.perf_counter_ns()
        left = self.w.catch_up(limit)
        row = dict(ns=time.perf_counter_ns() - t, cpu=time.process_time() - cpu, lock_ns=self.db.locked, rows=self.db.rows, written=base.written() - io, left=left)
        self.db.counting = False
        return row

    def marked(self):
        return [[s, json.loads(q)["question"]] for s, q in self.db.execute("SELECT s.scope, g.question FROM ix_mark m JOIN ix_goal g USING (gid) JOIN ix_scope s USING (sid) ORDER BY 1, 2")]


def main():
    a = Arm(*sys.argv[1:3])
    if len(sys.argv) > 3:
        how, given = sys.argv[4], json.loads(sys.stdin.readline())
        if how == "change":                                             # Die right behind the first commit, before anything else can run.
            real = a.db.execute

            def execute(sql, *args):
                out = real(sql, *args)
                if sql == "COMMIT":
                    os._exit(9)
                return out
            a.db.execute = execute
        else:
            a.w._before_commit = lambda: os._exit(9)
        a.w.catch_up(given) if how == "step" else a.store.apply(given)
        os._exit(8)
    for line in sys.stdin:
        name, *args = json.loads(line)
        if name == "quit":
            return a.store.close()
        print(json.dumps(getattr(a, name)(*args), separators=(",", ":")), flush=True)


if __name__ == "__main__":
    main()
