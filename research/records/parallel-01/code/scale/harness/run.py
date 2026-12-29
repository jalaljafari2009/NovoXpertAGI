"""Run one order of one rung on arms B and C: python -B run.py WORK OUT [--keep]
WORK is a folder made by gen.py. Rows go to OUT/rows.jsonl, one per delivery. After every batch the two files are copied, KINTYPE an
interrupted run continues from the last finished batch. The first difference to arm A stops the run and is written to OUT/first-difference.json."""
import ctypes, json, os, shutil, subprocess, sys, time
from hashlib import sha256
from pathlib import Path
from adapter import Store
from arm import memory
from authority import AUTHORITY

HERE = Path(__file__).resolve().parent
ENV = dict(os.environ, **{k: "1" for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS")})
SAMPLE, LAST = 200, 1000          # Questions per batch boundary that the native arm answers again; at the end of the order.
# Above 10,000 records one native request takes many seconds. There the native arm gives the outcome of every change, but it answers and is
# timed only after every fifth change and every hub change, for 40 lookups and for 6 fresh questions per kind (all fresh ones are checked).
# Arm C is checked and timed after every change at every size.
TIMED_EVENT, TIMED_LOOKUPS, TIMED_FRESH, TOUCHED = 5, 40, 6, 3


def busy(last=[0, 0]):
    """Share of all processors that the whole host used since the previous row, this run included."""
    t = [ctypes.c_ulonglong() for _ in range(3)]
    ctypes.WinDLL("kernel32").GetSystemTimes(*map(ctypes.byref, t))
    idle, total = t[0].value, t[1].value + t[2].value
    share = 1 - (idle - last[0]) / max(1, total - last[1])
    last[:] = idle, total
    return round(share, 3)


class Worker:
    def __init__(self, arm, path):
        self.arm, self.path = arm, path
        self.p = subprocess.Popen([sys.executable, "-B", str(HERE / "arm.py"), arm, str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", env=ENV)

    def __getattr__(self, name):
        def call(*args):
            self.p.stdin.write(json.dumps([name, *args], separators=(",", ":")) + "\n")
            self.p.stdin.flush()
            line = self.p.stdout.readline()
            if not line:
                raise SystemExit(f"arm {self.arm} ended")
            return json.loads(line)
        return call

    def close(self):
        self.p.stdin.write('["quit"]\n')
        self.p.stdin.close()
        self.p.wait()


class Difference(Exception):
    pass


def one_shot(arm, path, *args, feed=None):
    return subprocess.run([sys.executable, "-B", str(HERE / "arm.py"), arm, str(path), *args], input=feed, stdin=None if feed else subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", env=ENV)


def main(work, out, keep):
    work, out = Path(work), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if (out / "done.json").exists():
        return print("done already")
    ready = json.loads((work / "ready.json").read_text())
    for f, h in ready["files"].items():
        if sha256((work / f).read_bytes()).hexdigest() != h:
            raise SystemExit("changed input " + f)
    goals = json.loads((work / "goals.json").read_text())
    path = {a: out / f"{a}.sqlite3" for a in "BC"}
    save = {a: out / f"{a}.saved" for a in "BC"}
    mark, rows_file, small = out / "mark.json", out / "rows.jsonl", ready["n"] <= 10000
    clock = time.perf_counter_ns

    def load():
        for a in "BC":
            path[a].unlink(missing_ok=True)
        t = clock()
        s = Store(str(path["B"]), False, AUTHORITY)
        got = s.load([json.loads(l) for l in open(work / "base.jsonl", encoding="utf-8")])
        s.close()
        assert set(got) <= {"imported", None}
        native = clock() - t
        shutil.copyfile(path["B"], path["C"])
        t = clock()
        c = Worker("C", path["C"])
        opened = c.state()["opened_ns"]
        watched = c.watch({s: [g for g, _ in v] for s, v in goals.items()})
        c.close()
        return dict(native_load_ns=native, index_build_ns=opened, watch_ns=watched, build_wall_ns=clock() - t, bytes_native=path["B"].stat().st_size, bytes_indexed=path["C"].stat().st_size)

    if mark.exists():
        m = json.loads(mark.read_text())
        for a in "BC":
            shutil.copyfile(save[a], path[a])
            Path(str(path[a]) + "-journal").unlink(missing_ok=True)
        lines = open(rows_file, encoding="utf-8").readlines()[:m["rows"]]
        rows_file.write_text("".join(lines), encoding="utf-8", newline="\n")
        m["resumed"] = m.get("resumed", 0) + 1
    else:
        rows_file.write_text("")
        m = dict(line=0, rows=0, build=load(), began=time.time())
    W = {a: Worker(a, path[a]) for a in "BC"}
    h = open(rows_file, "a", encoding="utf-8", newline="\n")

    def note(**row):
        h.write(json.dumps(dict(row, load=busy()), separators=(",", ":")) + "\n")
        h.flush()
        m["rows"] += 1

    def same(what, arm, want, got, context=None):
        if want != got:
            report = dict(what=what, arm=arm, want=want, got=got, context=context)
            (out / "first-difference.json").write_text(json.dumps(report, indent=1)[:200000])
            raise Difference(f"{what} of {arm}")

    def boundary(e, last, fresh_process=False):
        touched = m.setdefault("touched", [])
        for scope, want in e["scopes"].items():
            qs = [g for g, _ in goals[scope]]
            t = clock()
            same("live state", "C", want["live"], W["C"].digest(scope), scope)
            same("all kept answers", "C", want["goals"], one(W["C"].goals(scope, qs)), scope)
            full = small or last or scope in touched[:TOUCHED] or scope == next(iter(goals))
            if full:
                same("live state", "B", want["live"], W["B"].digest(scope), scope)
            if last and (small or scope in touched):
                same("native projection of the indexed file", "C", want["live"], W["C"].digest(scope, True), scope)
            part = qs if small and len(qs) < 400 else qs[::max(1, len(qs) // (LAST if last and len(e["scopes"]) == 1 else SAMPLE if scope in touched[:TOUCHED] or small else 5) + 1)] if full else []
            kept = dict((json.dumps(q), s) for q, s in W["C"].goals(scope, part)) if part else {}
            if part:
                same("sampled answers", "B", kept, dict((json.dumps(q), s) for q, s in W["B"].goals(scope, part)), scope)
            note(kind="boundary", batch=e["boundary"], scope=scope, goals_c=len(qs), goals_b=len(part), native_b=bool(full), after_restart=fresh_process, ns=clock() - t)
        m["touched"] = []

    one = lambda pairs: sha256(json.dumps(pairs, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    try:
        events = open(work / "events.jsonl", encoding="utf-8")
        e = None
        for number, line in enumerate(events):
            e = json.loads(line)
            if number < m["line"]:
                continue
            if "boundary" in e:
                last = e["boundary"] == 10
                boundary(e, last)
                note(kind="state", batch=e["boundary"], B=W["B"].state(), C=W["C"].state())
                if not last:
                    for a in "BC":
                        shutil.copyfile(path[a], save[a])
                    m["line"] = number + 1
                    mark.write_text(json.dumps(m))
                    print("batch", e["boundary"], "same", round(time.time() - m["began"]), "s", flush=True)
                continue
            scope = e["scope"]
            if scope not in m.setdefault("touched", []):
                m["touched"].append(scope)
            order = "BC" if e["n"] % 2 else "CB"
            row = dict(kind="event", n=e["n"], batch=e["batch"], cls=e["cls"], probe=e["probe"], scope=scope.rsplit("-", 1)[1], ops=len(e["ops"]), first=order[0], changed=len(e["changed"]), goals=e["goals"],
                       logical=sum(len(json.dumps(o)) for o in e["ops"]), turned=e["turned"])
            crash = e.get("crash")
            got = {}
            for a in order:
                w = W[a]
                if crash:
                    q = e["sample"][0]["q"]
                    before = [w.check(scope, [q]), w.state()["generation"]]
                    r = one_shot(a, path[a], "crash", crash, feed=json.dumps(e["ops"][0]) + "\n")
                    assert r.returncode == 9, r.stderr
                    w.event([])                                     # Forget the harness memo.
                    after = [w.check(scope, [q]), w.state()["generation"]]
                    if crash == "before":
                        same("state after a crash before the commit", a, before, after, e["n"])
                    else:
                        same("answer after a crash behind the commit", a, e["sample"][0]["sha"], after[0][0][0], e["n"])
                        same("the crashed write is there", a, True, before != after, e["n"])
                g = got[a] = w.event(e["ops"])
                want = e["out"] if crash != "after" else [[]]          # The write was there already. The repeat changes nothing.
                same("outcome", a, want, g["out"], e)
                asks = a == "C" or small or e["n"] % TIMED_EVENT == 0 or e["cls"].startswith("hub")
                row["checks_" + a] = 0
                if e["sample"] and asks:
                    s = e["sample"][0]
                    asked = w.ask(scope, s["q"])
                    same("first answer after the change", a, s["sha"], asked["sha"], e)
                    row[a + "_ask"] = {k: asked[k] for k in ("ns", "cpu")}
                    for s, (x, p) in zip(e["sample"], w.check(scope, [s["q"] for s in e["sample"]])):
                        same("answer", a, s["sha"], x, dict(e, sample=s))
                        same("proofs and cost", a, s["proof_sha"], p, dict(e, sample=s))
                        row["checks_" + a] += 1
                row[a] = {k: g[k] for k in ("ns", "cpu", "written", "journal", "rows", "lock_ns", "stats") if k in g}
            want = sorted(e["changed"]) if crash != "after" else []
            same("set of changed questions", "C", want, sorted(got["C"]["changed"]), e)
            note(**row)
            if e["n"] % 37 == 1:
                q = e["sample"][0]["q"] if e["sample"] else goals[scope][0][0]
                note(kind="counted", batch=e["batch"], B=W["B"].ask(scope, q, True)["rows"], C=W["C"].ask(scope, q, True)["rows"], C_derived=W["C"].ask(scope, q, True, True)["rows"])
        for i, x in enumerate(json.loads((work / "lookups.json").read_text())):
            row = dict(kind="lookup")
            for a in ("BC" if i % 2 else "CB"):
                if a == "B" and not small and i >= TIMED_LOOKUPS:
                    continue
                r = W[a].ask(x["scope"], x["q"])
                same("warm lookup", a, x["sha"], r["sha"], x)
                row[a] = dict(ns=r["ns"], cpu=r["cpu"])
            r = W["C"].ask(x["scope"], x["q"], False, True)
            same("derived lookup", "C", x["sha"], r["sha"], x)
            note(**row, C_derived=dict(ns=r["ns"], cpu=r["cpu"]))
        for kind, xs in json.loads((work / "fresh.json").read_text()).items():
            for i, x in enumerate(xs):
                row = dict(kind="fresh", cls=kind, cost=x["cost"], proofs=x["proofs"])
                for a in ("BC" if i % 2 else "CB"):
                    if a == "C" or small or i < TIMED_FRESH:
                        r = W[a].ask(x["scope"], x["q"])
                        same("fresh question", a, x["sha"], r["sha"], x)
                        row[a] = dict(ns=r["ns"], cpu=r["cpu"])
                    same("fresh answer, proofs and cost", a, [x["sha"], x["proof_sha"]], W[a].check(x["scope"], [x["q"]])[0], x)
                note(**row)
        note(kind="state", batch="end", B=W["B"].state(), C=W["C"].state(), driver=memory())
        for w in W.values():
            w.close()
        probe = json.loads((work / "lookups.json").read_text())[:5]
        for i, x in enumerate(probe):
            for a in "BC":
                t = clock()
                r = one_shot(a, path[a], "cold", x["scope"], *x["q"])
                wall, r = clock() - t, json.loads(r.stdout)
                same("cold answer", a, x["sha"], r["sha"], x)
                note(kind="cold", arm=a, wall_ns=wall, **{k: v for k, v in r.items() if k != "sha"})
        W.update({a: Worker(a, path[a]) for a in "BC"})
        m["touched"] = list(e["scopes"])[:3]
        boundary(e, True, True)
        again = W["C"].reindex()
        same("index built anew", "C", True, again["equal"])
        note(kind="rebuild", arm="C", ns=again["ns"])
        note(kind="state", batch="restarted", B=W["B"].state(), C=W["C"].state())
        for w in W.values():
            w.close()
    except Difference as d:
        print("DIFFERENCE", d, flush=True)
        sys.exit(3)
    h.close()
    sizes = {a: path[a].stat().st_size for a in "BC"}
    (out / "done.json").write_text(json.dumps(dict(ready=ready, build=m["build"], resumed=m.get("resumed", 0), seconds=round(time.time() - m["began"], 1), final_bytes=sizes, rows=m["rows"], rows_sha256=sha256(rows_file.read_bytes()).hexdigest()), indent=1))
    for a in "BC":
        save[a].unlink(missing_ok=True)
        if not keep:
            path[a].unlink()
    mark.unlink(missing_ok=True)
    print("done", out.name, round(time.time() - m["began"]), "s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], "--keep" in sys.argv)
