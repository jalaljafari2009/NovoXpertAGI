"""EXPLORATORY, POST HOC. python -B hub.py build WORK      python -B hub.py timed|checked WORK OUT [BATCHES]
WORK is a folder of harness/gen.py. Every expected result comes from arm A, through its files. The first difference stops the run (exit 3, OUT/first-difference.json).
timed: frozen index C and deferred D side by side, one catch-up directly after each hub change, checks outside the clocks.
checked: D alone, with crashes, restarts and changes that arrive during the catch-up. Every watched question of the touched scopes is compared again and again."""
import json, os, shutil, subprocess, sys, time
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness"))
from adapter import Store
from authority import AUTHORITY
from run import ENV, Difference, busy
STEP, PARTS, SWEEP = 50, 10, 3        # Answers per timed step. Checked run: a tenth of the marks after each later change, all questions compared after every third.
text = lambda v: json.dumps(v, sort_keys=True, separators=(",", ":"))
one = lambda pairs: sha256(text(pairs).encode()).hexdigest()
clock = time.perf_counter_ns


class Worker:
    def __init__(self, arm, path):
        self.p = subprocess.Popen([sys.executable, "-B", str(HERE / "arm_d.py"), arm, str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", env=dict(ENV, **{k: v for k, v in os.environ.items() if k == "DEFER_FAULT"}))

    def __getattr__(self, name):
        def call(*args):
            self.p.stdin.write(json.dumps([name, *args]) + "\n")
            self.p.stdin.flush()
            line = self.p.stdout.readline()
            if not line:
                raise SystemExit("an arm ended")
            return json.loads(line)
        return call

    def close(self):
        self.p.stdin.write('["quit"]\n')
        self.p.stdin.close()
        self.p.wait()


def build(work):
    if (work / "base.sqlite3").exists():
        return print("built already")
    part, t = work / "base.part", clock()
    part.unlink(missing_ok=True)
    s = Store(str(part), False, AUTHORITY)
    s.load([json.loads(l) for l in open(work / "base.jsonl", encoding="utf-8")])
    s.close()
    w = Worker("C", part)
    w.watch({s: [g for g, _ in v] for s, v in json.loads((work / "goals.json").read_text()).items()})
    w.close()
    part.rename(work / "base.sqlite3")
    print("built", round((clock() - t) / 1e9), "s", flush=True)


class Run:
    def __init__(self, how, work, out, batches):
        self.how, self.work, self.out, self.batches = how, work, out, batches
        self.arms = "CD" if how == "timed" else "D"
        self.path = {a: out / f"{a}.sqlite3" for a in self.arms}
        self.ready = json.loads((work / "ready.json").read_text())
        for f, h in self.ready["files"].items():
            assert sha256((work / f).read_bytes()).hexdigest() == h, f
        self.truth = {s: {text(g): x for g, x in v} for s, v in json.loads((work / "goals.json").read_text()).items()}      # Arm A, kept current by its own list of changes.
        self.main = next(iter(self.truth))
        self.m = dict(line=0, rows=0, hubs=0, marks0=0, late=0)

    def note(self, **row):
        self.h.write(json.dumps(dict(row, load=busy()), separators=(",", ":")) + "\n")
        self.h.flush()
        self.m["rows"] += 1

    def same(self, what, want, got, context=None):
        if want != got:
            (self.out / "first-difference.json").write_text(json.dumps(dict(what=what, want=want, got=got, context=context), indent=1)[:200000])
            raise Difference(what)

    def sweep(self, when, scopes, e, arm="D"):
        """Every watched question of the scopes, asked as a user would, against arm A."""
        t, n = clock(), 0
        for s in dict.fromkeys(scopes):
            got = {text(q): x for q, x in self.w[arm].goals(s, [json.loads(q) for q in self.truth[s]])}
            bad = [q for q in got if got[q] != self.truth[s][q]]
            self.same("answers " + when, [], bad[:5], dict(n=e.get("n"), cls=e.get("cls"), scope=s, wrong=len(bad)))
            n += len(got)
        self.note(kind="sweep", when=when, arm=arm, questions=n, marks=len(self.w["D"].marked()), ns=clock() - t)

    def marks(self, e):
        """The marks now. Every question that arm A saw change here is marked, when this change was deferred."""
        return {(s, text(q)) for s, q in self.w["D"].marked()}

    def shot(self, how, given):
        r = subprocess.run([sys.executable, "-B", str(HERE / "arm_d.py"), "D", str(self.path["D"]), "crash", how], input=json.dumps(given) + "\n", capture_output=True, text=True, env=dict(ENV, **{k: v for k, v in os.environ.items() if k == "DEFER_FAULT"}))
        assert r.returncode == 9, (how, r.returncode, r.stderr[-800:])

    def restart(self):
        self.w["D"].close()
        self.w["D"] = Worker("D", self.path["D"])

    def samples(self, e, arm):
        for s, (x, p) in zip(e["sample"], self.w[arm].check(e["scope"], [s["q"] for s in e["sample"]])):
            self.same("sampled answer, proofs and cost", [s["sha"], s["proof_sha"]], [x, p], dict(n=e["n"], cls=e["cls"], arm=arm))

    def drain(self, limit):
        steps = []
        while not steps or steps[-1]["left"]:
            steps.append(self.w["D"].step(limit))
        return steps

    # One change ---------------------------------------------------------------------------------------
    def timed(self, e, hub):
        row = dict(kind="event", n=e["n"], cls=e["cls"], hub=hub, probe=e["probe"], changed=len(e["changed"]))
        for a in "CD" if e["n"] % 2 else "DC":
            g = self.w[a].event(e["ops"])
            self.same("outcome", e["out"], g["out"], dict(n=e["n"], arm=a))
            if e["sample"]:
                q = next((s["q"] for s in e["sample"] if any(s["q"] == c for c, _ in e["changed"])), e["sample"][0]["q"])
                asked = self.w[a].ask(e["scope"], q)
                self.same("first answer", self.truth[e["scope"]][text(q)], asked["sha"], dict(n=e["n"], cls=e["cls"], arm=a))
                row[a + "_ask"] = dict(ns=asked["ns"], cpu=asked["cpu"])
            row[a] = {k: g[k] for k in ("ns", "cpu", "lock_ns", "rows", "written", "journal", "stats")}
            if a == "D" and g["stats"].get("marked"):
                self.same("every changed question is marked", [], sorted({(e["scope"], text(q)) for q, _ in e["changed"]} - self.marks(e))[:5], dict(n=e["n"], cls=e["cls"]))
                steps = self.drain(STEP)
                row["catch_up"] = dict(steps=len(steps), **{k: sum(s[k] for s in steps) for k in ("ns", "cpu", "lock_ns", "rows", "written")}, lock_max_ns=max(s["lock_ns"] for s in steps), step_max_ns=max(s["ns"] for s in steps))
            else:
                self.same("set of changed questions", sorted(e["changed"]), sorted(g["changed"]), dict(n=e["n"], cls=e["cls"], arm=a))
        for a in "CD":
            self.samples(e, a)
        self.note(**row)

    def checked(self, e, hub):
        scopes = [e["scope"], self.main]
        before, crash = self.marks(e), e.get("crash")
        mode = ("plain", "crash behind the commit", "crash before the commit")[self.m["hubs"] % 3] if hub else {"before": "crash before the commit", "after": "crash behind the commit"}.get(crash, "plain")
        if mode == "crash before the commit":
            old = {s: self.truth[s] for s in scopes}
            self.shot("change_before", e["ops"][0])
            self.restart()
            self.same("marks after a crash before the commit", sorted(before), sorted(self.marks(e)), dict(n=e["n"]))
            if hub:
                new, self.truth = self.truth, self.before                # What was true before this change is still true.
                self.sweep("after a crash before the commit", scopes, e)
                self.truth = new
        if mode == "crash behind the commit":
            assert len(e["ops"]) == 1
            self.shot("change", e["ops"][0])
            self.restart()
            changed = None
        else:
            g = self.w["D"].event(e["ops"])
            self.same("outcome", e["out"], g["out"], dict(n=e["n"]))
            changed = {(e["scope"], text(q)): x for q, x in g["changed"]}
        now = self.marks(e)
        want = {(e["scope"], text(q)): x for q, x in e["changed"]}
        self.same("no mark is lost by a change", [], sorted(before - now)[:5], dict(n=e["n"], cls=e["cls"]))
        if changed is None or now - before:
            if hub:
                self.same("every changed question is marked", [], sorted(set(want) - now)[:5], dict(n=e["n"], cls=e["cls"], mode=mode))
        if changed is not None:
            self.same("changed questions without a mark", sorted((k, x) for k, x in want.items() if k not in now), sorted(changed.items()), dict(n=e["n"], cls=e["cls"]))
        self.samples(e, "D")
        self.note(kind="event", n=e["n"], cls=e["cls"], hub=hub, probe=e["probe"], mode=mode, marks_before=len(before), marks=len(now), changed=len(want), during_catch_up=bool(before))
        if hub:
            self.sweep("before any catch-up, " + mode, scopes, e)
            if mode == "crash before the commit" and now:                # And a crash inside one step of the catch-up.
                self.shot("step", max(1, len(now) // PARTS))
                self.restart()
                self.same("marks after a crash inside a step", sorted(now), sorted(self.marks(e)), dict(n=e["n"]))
            if now:
                self.w["D"].step(max(1, len(now) // 2))
                self.sweep("in the middle of the catch-up", scopes, e)
            self.m["marks0"], self.m["hubs"], self.m["late"] = len(now), self.m["hubs"] + 1, 0
        elif now:
            self.m["late"] += 1
            self.w["D"].step(max(1, self.m["marks0"] // (2 * PARTS)))
            if self.m["late"] % SWEEP == 1:
                self.sweep("with changes during the catch-up", scopes, e)

    # The order -------------------------------------------------------------------------------------------
    def boundary(self, e):
        steps = self.drain(STEP) if self.m["hubs"] or self.how == "timed" else [dict(left=0)]
        self.same("marks at the end of a batch", [], self.w["D"].marked())
        for a in self.arms:
            for s, want in e["scopes"].items():
                self.same("live state", want["live"], self.w[a].digest(s), dict(scope=s, arm=a))
                qs = [json.loads(q) for q in self.truth[s]]
                self.same("all kept answers", want["goals"], one(self.w[a].goals(s, qs)), dict(scope=s, arm=a))
        self.note(kind="boundary", batch=e["boundary"], scopes=len(e["scopes"]), questions=sum(len(v) for v in self.truth.values()), steps=len(steps), state={a: self.w[a].state() for a in self.arms})

    def go(self):
        out, mark, rows = self.out, self.out / "mark.json", self.out / "rows.jsonl"
        out.mkdir(parents=True, exist_ok=True)
        if (out / "done.json").exists():
            return print("done already")
        if mark.exists():
            self.m = json.loads(mark.read_text())
            for a in self.arms:
                shutil.copyfile(out / f"{a}.saved", self.path[a])
                Path(str(self.path[a]) + "-journal").unlink(missing_ok=True)
            rows.write_text("".join(open(rows, encoding="utf-8").readlines()[:self.m["rows"]]), encoding="utf-8", newline="\n")
            self.m["resumed"] = self.m.get("resumed", 0) + 1
        else:
            rows.write_text("")
            for a in self.arms:
                shutil.copyfile(self.work / "base.sqlite3", self.path[a])
        self.h, self.w, began = open(rows, "a", encoding="utf-8", newline="\n"), {a: Worker(a, self.path[a]) for a in self.arms}, time.time()
        try:
            for number, line in enumerate(open(self.work / "events.jsonl", encoding="utf-8")):
                e = json.loads(line)
                if "boundary" not in e:
                    self.before = {**self.truth, e["scope"]: dict(self.truth[e["scope"]])}
                    self.truth[e["scope"]].update({text(q): x for q, x in e["changed"]})
                if number < self.m["line"]:
                    continue
                if "boundary" in e:
                    self.boundary(e)
                    self.m["line"] = number + 1
                    for a in self.arms:
                        shutil.copyfile(self.path[a], out / f"{a}.saved")
                    mark.write_text(json.dumps(self.m))
                    print(self.how, "batch", e["boundary"], "same", round(time.time() - began), "s", flush=True)
                    if e["boundary"] == self.batches:
                        break
                    continue
                getattr(self, self.how)(e, e["cls"].startswith("hub"))
            if self.how == "checked":
                self.restart()
                self.sweep("after the last restart", self.truth, {})
                self.same("index built anew", True, self.w["D"].reindex()["equal"])
                self.sweep("after the index was built anew", [self.main], {})
        except Difference as d:
            print("DIFFERENCE", d, flush=True)
            for w in self.w.values():
                w.p.kill()
            sys.exit(3)
        for w in self.w.values():
            w.close()
        self.h.close()
        for f in out.glob("*.s*"):
            if f.suffix in (".sqlite3", ".saved"):
                f.unlink()
        mark.unlink()
        (out / "done.json").write_text(json.dumps(dict(how=self.how, n=self.ready["n"], order=self.ready["order"], seed=self.ready["seed"], files=self.ready["files"], batches=self.batches, step=STEP, resumed=self.m.get("resumed", 0), rows_sha256=sha256(rows.read_bytes()).hexdigest()), indent=1))
        print("done", self.how, self.ready["n"], round(time.time() - began), "s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(Path(sys.argv[2]))
    else:
        Run(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), int((sys.argv + [10])[4])).go()
