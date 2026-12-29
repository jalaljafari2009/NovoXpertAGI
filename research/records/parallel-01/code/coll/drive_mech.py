"""Mechanics: every failure type on every base case under 100 frozen delivery orders. Single-host simulation, no reader.
python -B drive_mech.py invented|real OUT_FOLDER [N]      finished cells are kept; N orders per cell (100)
python -B drive_mech.py summary OUT_FOLDER"""
import json, random, re, shutil, sys, time
sys.dont_write_bytecode = True
from collections import Counter
from pathlib import Path
from procs import *
import fixtures, reference
sys.path[:0] = [str(CODE.parent.parent / "lib/run19")]
from contextlib import nullcontext
import mini_kin
from core17 import Lang
SALT, READER = "p01/coll/mech", "a94606f4a7cf8653179c28dafdb68dcb60f7ad44f38238288d573bc6676f50bc"
OWNERS = dict(r1="A", r2="B", r3="A", r4="B", r5="C", u1="B", u2="C", a1="A", a2="B")
EVENTS = ("r1", "r2", "r3", "r4", "r5", "u1", "u2")
TYPES = ("clean", "unrelated lesson", "renamed copy", "one origin through two peers", "reversed", "invalid issuer", "wrong scope", "ambiguous sender", "stale revision", "conflicting values", "withdrawal before its lesson", "relay outage", "restart between deliveries", "replay of old packets", "crash before acknowledgement", "authorized return", "duplicates, loss and late arrival together")
ANCESTRY = ["gen:nt3-family", "table:nt3-rules"]


def invented():
    words, inverse, slots, base = fixtures.tongue()
    for b in fixtures.base_cases():
        full = dict(base)
        for (k, back), v in zip(slots, b["truth"]):
            full[k], full[back] = v, inverse[v]
        back = {x: w for w, x in words.items()}
        L = Lang(words, inverse, back, full, slots, mini_kin.make(words, back))
        yield b["name"], dict(L=L, partial=base, scopes=[((0, 1), [("x", "y", "z")] * 2), ((2, 3), [("x", "y", "z")] * 2)], donors={r: dict(uid=packet.digest([b["name"], r])[:12], root="fam-cx-" + packet.digest([b["name"], r, "family"])[:12], reply=L.solve([tuple(e) for e in d["edges"]], d["query"], full)["answer"], **d) for r, d in b["donors"].items()}, cases=b["cases"])


def real():
    """Three early cases of the development panel, prepared by make_real.py before any run."""
    from base import L, K, load
    for x in load(CODE.parent / "mech/real-cases.json"):
        gone = {k for s, _ in x["scopes"] for j in s for k in L.slots[j]}
        yield x["name"], dict(L=L, partial={k: v for k, v in L.rules.items() if k not in gone}, scopes=[(tuple(s), d) for s, d in x["scopes"]], donors=x["donors"], cases=x["cases"])


class Case:
    """The sites of one base case and all packets that can ever be delivered in it."""

    def __init__(self, home, name, x):
        self.home, self.name, self.x = Path(home), name, x
        shutil.rmtree(self.home, ignore_errors=True)
        self.home.mkdir(parents=True)
        L, key = x["L"], lambda s: key_of(SALT, s)
        scopes, partials = {}, {}
        for slots, domains in x["scopes"]:
            W = list(__import__("itertools").product(*domains))
            sc, body = scope_of([L.slots[s] for s in slots], W, "types/1", READER)
            scopes[sc] = dict(body, slots=list(slots))
            partials[sc] = {k: v for k, v in L.rules.items() if k not in {q for s in slots for q in L.slots[s]}} if name.startswith("real") else x["partial"]
        self.scopes = list(scopes)
        who = {s: publisher(SALT, s) for s in "ABCD"}
        self.at = {r: self.scopes[r[0] == "u"] for r in OWNERS}
        D = x["donors"]
        self.line = {r: lineage(SALT + name, D[r]["root"]) for r in D}
        origins = {D[r]["root"]: dict(publisher=who[OWNERS[r]], lineage=self.line[r], revision=1, scope=self.at[r]) for r in D}
        self.again = D["r1"]["root"] + "~2"
        origins[self.again] = dict(origins[D["r1"]["root"]], revision=3)
        self.reg = dict(publishers={who[s]: dict(key=key(s), mechanism="simulated-teacher", ancestry=ANCESTRY) for s in "ABCD"}, scopes=scopes, origins=origins)
        words, tongue_ = L.words, lambda p=None: language(L.words, L.inverse, L.slots, x["partial"], p)
        for s in "ABCD":
            donors = {D[r]["uid"]: dict(root=D[r]["root"], edges=D[r]["edges"], query=D[r]["query"], position=i, scope=self.at[r], publisher=who[s], lineage=self.line[r]) for i, r in enumerate(OWNERS) if OWNERS[r] == s}
            make_site(self.home / s, dict(site=s, publisher=who[s], donors=donors, cases=x["cases"] if s == "D" else {}, language=tongue_(partials if s != "D" else None)), self.reg, key(s))
        (self.home / "X/outbox").mkdir(parents=True)                                       # the evaluator's attacker: a peer that is not in the group
        self.courier = Proc("courier.py", self.home)
        self.packets = {}
        self.emit(who, key)
        self.D = Proc("node.py", self.home / "D")
        self.guards = self.D("probe", paths=[str(self.home / "A/config.json"), str(self.home / "A/inbox"), "<local>", str(CODE.parent / "sealed/gold.json")], bases=[str(self.home / "A/store.sqlite3")])
        self.D("init")
        self.D("close")
        shutil.copyfile(self.home / "D/store.sqlite3", self.home / "D-empty.sqlite3")
        shutil.copyfile(self.home / "D/state.json", self.home / "D-empty.json")
        self.solved = {}

    def note(self, name, site, file):
        self.packets[name] = (site, file, json.loads((self.home / site / "outbox" / file).read_text(encoding="utf-8")))

    def emit(self, who, key):
        D, S = self.x["donors"], {s: Proc("node.py", self.home / s) for s in "ABC"}
        self.senders = {s: p("probe", paths=[str(self.home / "D/config.json")], bases=[str(self.home / "D/store.sqlite3")]) for s, p in S.items()}
        for p in S.values():
            p("init")
            p("forecast")
        for r, s in OWNERS.items():
            for n, until in ((1, 11), (2, 22)):
                self.note(f"{r}.{n}", s, S[s]("observe", uid=D[r]["uid"], reply=D[r]["reply"], revision=n, valid_until=until)["packet"])
        self.note("r1.3", "A", S["A"]("observe", uid=D["r1"]["uid"], reply=D["r1"]["reply"], revision=3, valid_until=22, root=self.again)["packet"])
        self.note("r2.3", "B", S["B"]("observe", uid=D["r2"]["uid"], reply=D["r2"]["reply"], revision=3, valid_until=22)["packet"])          # a return that nobody authorized
        for s in "ABC":
            self.courier("carry", source="A", name=self.packets["r1.1"][1], target=s)
        for n in range(100):
            self.note(f"copy {n}", "A", S["A"]("republish", name=self.packets["r1.1"][1], copy=str(n))["packet"])
        for s in "BC":
            self.note("copy " + s, s, S[s]("republish", name=self.packets["r1.1"][1], copy=s)["packet"])
        for r in ("r1", "r2", "r3", "r4"):
            s = OWNERS[r]
            self.note(f"{r} gone", s, S[s]("take_back", publisher=who[s], lineage=self.line[r], revision=2, scope=self.at[r], uid=D[r]["uid"])["packet"])
        for p in S.values():
            p.stop()
        def attack(name, p):
            (self.home / "X/outbox" / f"{name}.json").write_text(packet.canonical(p), encoding="utf-8")
            self.note(name, "X", f"{name}.json")
        r1, r2, r3 = (self.packets[k + ".1"][2] for k in ("r1", "r2", "r3"))
        other = lambda p: dict(p, compatible=[i for i in range(9) if i not in p["compatible"]], votes={})
        attack("forged", packet.seal(r2, key("X")))
        attack("altered", other(r2))
        attack("unknown-publisher", packet.seal(dict(r2, publisher=publisher(SALT, "X")), key("X")))
        attack("unknown-scope", packet.seal(dict(r2, scope="sc-" + "0" * 32), key("B")))
        attack("other-scope", packet.seal(dict(r2, scope=self.scopes[1]), key("B")))
        attack("unknown-origin", packet.seal(dict(r2, root="fam-cx-" + "0" * 12, lineage="ev-" + "0" * 16), key("B")))
        attack("r1-other-value", packet.seal(other(r1), key("A")))
        attack("r3-other-value-by-peer", packet.seal(dict(other(r3), publisher=who["C"], lineage=packet.copy_name(r3["root"], "C")), key("C")))

    def script(self, kind, n, rng):
        """The frozen schedule of one run: ('deliver', packet), ('crash', packet, point), ('restart',), ('clock', step), ('ask',)."""
        E = [f"{r}.1" for r in EVENTS]
        mix = lambda xs, natural=True: xs[:] if n == 0 and natural else rng.sample(xs, len(xs))
        send = lambda xs: [("deliver", x) for x in xs]
        no = lambda *gone: [x for x in E if x[:-2] not in gone]
        if kind == "clean":
            return send(mix(E))
        if kind == "unrelated lesson":
            return send(mix(no("r2")))
        if kind == "renamed copy":
            return send(mix(no("r2") + [f"copy {n}"]))
        if kind == "one origin through two peers":
            return send(mix(no("r2") + ["copy B", "copy C"]))
        if kind == "reversed":
            return send(mix(E)[::-1])
        if kind == "invalid issuer":
            return send(mix(no("r2") + ["forged", "altered", "unknown-publisher"]))
        if kind == "wrong scope":
            return send(mix(no("r2") + ["unknown-scope", "other-scope", "unknown-origin"]))
        if kind == "ambiguous sender":
            return send(mix(no("r1", "r2", "r5") + ["a1.1", "a2.1"]))
        if kind == "stale revision":
            return send(mix(E + ["r1.2", "r3.2"]))
        if kind == "conflicting values":
            return send(mix(E + ["r1-other-value", "r3-other-value-by-peer"]))
        if kind == "withdrawal before its lesson":
            return send(["r1 gone"] + E if n == 0 else rng.sample(["r1 gone", *E, "copy B"], len(E) + 2)) if n == 0 or rng.random() < .5 else send(["r1 gone", *mix(E)])
        if kind == "relay outage":
            xs, k = mix(E), 3 if n == 0 else rng.randrange(len(E))
            return [*send(xs[:k]), ("ask",), ("clock", 12), ("ask",), *send(xs[k:]), ("ask",), *send(mix([f"{r}.2" for r in EVENTS]))]
        if kind == "restart between deliveries":
            out = send(mix(E))
            out.insert(4 if n == 0 else rng.randrange(1, len(out)), ("restart",))
            return out
        if kind == "replay of old packets":
            return send(E + ["r1 gone", "r1.1", "r1.1", "r2.1"]) if n == 0 else send(mix(E)) + [("ask",), ("deliver", "r1 gone")] + send(rng.choices(E + ["r1.1", "r1.2", "copy B"], k=4) + ["r1.1"])
        if kind == "crash before acknowledgement":
            xs = mix(E)
            k = 1 if n == 0 else rng.randrange(len(xs))
            return [*send(xs[:k]), ("crash", xs[k], ("before acknowledgement", "between the two commits")[n % 2]), *send(xs[k:])]
        if kind == "authorized return":
            tail = ["r1 gone", "r1.3", "r2 gone", "r2.3"] if n % 2 else ["r1 gone", "r1.3"]           # r2 comes back without an entry in the register
            return send(E + tail) if n == 0 else send(mix(E + tail))
        if kind == "duplicates, loss and late arrival together":
            lost = E[1] if n == 0 else rng.choice(E)
            xs = mix([x for x in E if x != lost] * 2 + ["copy C", "r4 gone"])
            return [*send(xs), ("ask",), ("deliver", lost)]
        raise ValueError(kind)

    def answers(self, values):
        k = json.dumps(sorted(values.items()))
        if k not in self.solved:
            L, scopes = self.x["L"], self.x["scopes"]
            table = dict(self.x["partial"])
            for slots, _ in scopes:
                for s in slots:
                    if (r := rid(L.slots[s][0])) in values:
                        table.update(L.fill(s, values[r]))
            self.solved[k] = {u: L.solve([tuple(e) for e in c["edges"]], tuple(c["query"]), table)["answer"] for u, c in self.x["cases"].items()}
        return self.solved[k]

    def reborn(self):
        self.D = Proc("node.py", self.home / "D")
        self.D("open")

    def run(self, kind, n, script):
        D, bad, seen, clock, codes, size = None, [], [], 1, Counter(), 0
        self.D("close")
        swap(self.home / "D-empty.sqlite3", self.home / "D/store.sqlite3")
        swap(self.home / "D-empty.json", self.home / "D/state.json")
        for f in (self.home / "D/inbox").iterdir():
            f.unlink()
        self.D("open")
        last, unknowable = None, 0
        def deliver(name, crash=None):
            nonlocal size
            site, file, body = self.packets[name]
            got = self.courier("carry", source=site, name=file, target="D")
            if "refused" in got:
                bad.append(f"the courier refused {name}: {got['refused']}")
                return
            size += got["bytes"]
            try:
                out = self.D("receive", name=got["name"], crash=crash)
                codes[f"{out['status']} / {out.get('admitted')}" if "admitted" in out else out["status"]] += 1
                if crash:
                    bad.append("no crash")
            except Gone:
                self.D.buried()
                self.reborn()
                codes["crash"] += 1
                return                                                    # not acknowledged: the courier sends it again with the next command
            seen.append(body)
        def ask(tag):
            want, got = reference.state(seen, self.reg, clock), self.D("serve")
            if got["state"] != want:
                bad.append(f"{tag}: state")
            values = {r: v for s in want.values() for r, v in s["candidate"].items()}
            if got["answers"] != self.answers(values):
                bad.append(f"{tag}: answers")
            for u, ps in got["proofs"].items():
                for p in ps:
                    if not p["supports"] or any(len(set(c)) < 2 for c in p["supports"]):
                        bad.append(f"{tag}: an answer without two origins")
            return want, got
        for step in script:
            if step[0] == "deliver":
                deliver(step[1])
            elif step[0] == "crash":
                deliver(step[1], step[2])
            elif step[0] == "restart":
                self.D.kill()
                self.reborn()
            elif step[0] == "clock":
                clock = step[1]
                self.D("clock", now=clock)
            else:
                part, _ = ask("during")
                unknowable += 1
        main, got = ask("final")
        final = packet.digest([main, got["answers"]])
        for r in ("r3", "r4"):                                                              # late withdrawals; a rule with a complete alternative proof must stay
            before = reference.state(seen, self.reg, clock)
            deliver(f"{r} gone")
            after = reference.state(seen, self.reg, clock)
            left = {sc: sorted(k for k, sup in s["supports"].items() if any(set(c) <= set(s["live"]) - set(after[sc]["revoked"]) for c in sup)) for sc, s in before.items()}
            shown = self.D("descendants")
            if {sc: x["rules"] for sc, x in shown.items()} != left:
                bad.append(f"{r}: a dependent rule survives or an independent one fell, before any new pass")
            cached = self.D("advice")["answers"]
            now = self.answers({k: v for s in after.values() for k, v in s["candidate"].items()})
            if any(now[u] != a for u, a in cached.items()):
                bad.append(f"{r}: a cached answer outlives its support")
            ask(r + " gone")
        if not self.D("rebuild", turn=n)["same"]:
            bad.append("rebuild differs")
        for old in ("r3.1", "r3.2"):
            deliver(old)
        ask("late copies of a withdrawn event")
        clock = 23
        self.D("clock", now=clock)
        end, _ = ask("after the horizon")
        if any(s["candidate"] for s in end.values()):
            bad.append("an answer after the horizon")
        if self.D("refused"):
            bad.append("a refused access")
        return dict(type=kind, case=self.name, permutation=n, schedule=packet.digest(script)[:16], deliveries=len([1 for s in script if s[0] in ("deliver", "crash")]), final=final, candidates=sorted(len(s["candidate"]) for s in main.values()), rule0=self.has(main, 0), rule1=self.has(main, 1), other=bool(main[self.scopes[1]]["candidate"]), outcomes=dict(sorted(codes.items())), bytes=size, asked_during=unknowable, failures=bad)

    def has(self, state, j):
        s = state[self.scopes[0]]
        return self.reg["scopes"][self.scopes[0]]["coordinates"][j] in s["candidate"]

    def end(self):
        self.D.stop()
        self.courier.stop()


# What must hold for the test to have a point: rule 0, rule 1 and the unrelated rule at the end of the schedule. None: depends on the order drawn.
MUST = {"clean": (1, 1, 1), "unrelated lesson": (0, 1, 1), "renamed copy": (0, 1, 1), "one origin through two peers": (0, 1, 1), "reversed": (1, 1, 1), "invalid issuer": (0, 1, 1), "wrong scope": (0, 1, 1), "ambiguous sender": (0, 1, 1), "stale revision": (1, 1, 1), "conflicting values": (0, 1, 1), "withdrawal before its lesson": (0, 1, 1),
        "relay outage": (1, 1, 1), "restart between deliveries": (1, 1, 1), "replay of old packets": (0, 1, 1), "crash before acknowledgement": (1, 1, 1), "authorized return": (None, 1, 1), "duplicates, loss and late arrival together": (1, 1, 1)}


def leaks(c):
    """Strings of the private side that appear in any packet."""
    private = {d["uid"] for d in c.x["donors"].values()} | set(c.x["cases"]) | {str(c.home)}
    bad = [n for n, (_, _, p) in c.packets.items() if any(f'"{x}"' in packet.canonical(p) or len(x) > 8 and x in packet.canonical(p) for x in private) or re.search(r"[A-Za-z]:[\\/]|\\\\|/home|\.json|\.py", packet.canonical(p))]
    return bad, {"packets": len(c.packets), "largest": max(len(packet.canonical(p)) for _, _, p in c.packets.values()), "largest_evidence": max(len(packet.canonical(p)) for _, _, p in c.packets.values() if p["kind"] == "evidence"), "largest_withdrawal": max(len(packet.canonical(p)) for _, _, p in c.packets.values() if p["kind"] == "withdrawal")}


def main(group, out, orders=100):
    out = Path(out).resolve()
    (out / "rows").mkdir(parents=True, exist_ok=True)
    for name, x in (invented if group == "invented" else real)():
        todo = [t for t in TYPES if not (out / "rows" / f"{name}.{TYPES.index(t):02d}.jsonl").exists()]
        if not todo:
            continue
        c = None
        for t in todo:
            with heavy.slot(f"coll: mechanics {name} {t}", CODE.parent / "USAGE.jsonl") if int(orders) > 10 else nullcontext():          # a few orders are a light test
                if c is None:
                    c = Case(out / "sites" / name, name, x)
                    bad, sizes = leaks(c)
                    (out / f"case-{name}.json").write_text(json.dumps(dict(case=name, leaks=bad, **sizes, guard=c.guards, senders=c.senders)), encoding="utf-8")
                rng, began, got = random.Random(f"{SALT}/{t}/{name}"), time.time(), []
                for n in range(int(orders)):
                    r = c.run(t, n, c.script(t, n, rng))
                    want = MUST[t]
                    if any(w is not None and bool(w) != g for w, g in zip(want, (r["rule0"], r["rule1"], r["other"]))):
                        r["failures"].append("not the outcome this type is about")
                    got.append(r)
                part = out / "rows" / f"{name}.{TYPES.index(t):02d}.part"
                part.write_text("".join(json.dumps(r) + "\n" for r in got), encoding="utf-8")
                part.replace(part.with_suffix(".jsonl"))
            print(name, "|", t, "| runs", len(got), "failed", sum(bool(r["failures"]) for r in got), "final states", len({r["final"] for r in got}), "orders", len({r["schedule"] for r in got}), round(time.time() - began, 1), "s", flush=True)
        c.end()


def summary(out, orders=100, names=None):
    out = Path(out).resolve()
    names = names or sorted(p.stem[5:] for p in out.glob("case-*.json"))
    cells, leaks_ = [], {n: json.loads((out / f"case-{n}.json").read_text(encoding="utf-8")) for n in names}
    for n in names:
        for i, t in enumerate(TYPES):
            p = out / "rows" / f"{n}.{i:02d}.jsonl"
            R = [json.loads(l) for l in p.open(encoding="utf-8")] if p.exists() else []
            f = Counter(x for r in R for x in r["failures"])
            groups = 2 if t == "authorized return" else 1                                    # with and without the unauthorized second return
            cells.append(dict(case=n, type=t, runs=len(R), different_schedules=len({r["schedule"] for r in R}), failed_runs=sum(bool(r["failures"]) for r in R), final_states=len({r["final"] for r in R}), failures=dict(f), deliveries=sum(r["deliveries"] for r in R), bytes=sum(r["bytes"] for r in R),
                              ok=len(R) == int(orders) and not f and len({r["final"] for r in R}) <= groups))
    ok = bool(cells) and all(c["ok"] for c in cells) and not any(x["leaks"] or x["guard"][0] != x["guard"][1] or any(g[0] != g[1] for g in x["senders"].values()) for x in leaks_.values())
    s = dict(cells=len(cells), cells_ok=sum(c["ok"] for c in cells), runs=sum(c["runs"] for c in cells), failed_runs=sum(c["failed_runs"] for c in cells), deliveries=sum(c["deliveries"] for c in cells), passed=ok, note="single-host simulation; failures are counted per cell (type and base case), orders are not independent trials", cases=leaks_, table=cells)
    (out / "summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
    print({k: s[k] for k in ("cells", "cells_ok", "runs", "failed_runs", "deliveries", "passed")})
    return s


if __name__ == "__main__":
    summary(*sys.argv[2:]) if sys.argv[1] == "summary" else main(*sys.argv[1:])
