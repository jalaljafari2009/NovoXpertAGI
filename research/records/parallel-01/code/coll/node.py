"""One simulated installation, one long-lived process: python -B node.py SITE_FOLDER      (single host, not a physical site)
Commands arrive as JSON lines on stdin, results leave on stdout. The folder holds config.json, register.json, key.stub, state.json, store.sqlite3, inbox/, outbox/.
Nothing is received as a finished rule: a packet says which worlds one observation leaves possible and for which slots it votes; the rule is formed here or not at all."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tripwire
FOLDER = os.path.abspath(sys.argv[1])
STORE, AGAIN = os.path.join(FOLDER, "store.sqlite3"), os.path.join(FOLDER, "again.sqlite3")
tripwire.install([FOLDER], [STORE, AGAIN])
import json, time
from itertools import combinations
import mini_kin, packet, policy
from bridge import from_trace
from core17 import Donor, Lang
from readouts import Solver, Story, Watch
from core.orchestration import exchange
from core.orchestration.world import Key, World
if not os.path.abspath(policy.__file__).startswith(os.path.abspath(tripwire.TOOLS)):
    raise SystemExit("Another policy module was loaded")
OWNER, RECEIPT, RULE, ANSWER = "local-owner", "private/p01-local-receipt/1", "private/p01-candidate/1", "private/p01-answers/1"
CANDIDATE, ANSWERS, LOCAL, MOST = "candidate-rules", "answers", "local-receipts", 10
at = lambda *p: os.path.join(FOLDER, *p)


def read(*p):
    with open(at(*p), encoding="utf-8") as h:
        return json.load(h)


def write(x, *p):
    with open(at(*p) + ".part", "w", encoding="utf-8", newline="\n") as h:
        h.write(x if type(x) is str else json.dumps(x))
    os.replace(at(*p) + ".part", at(*p))


class EvidencePolicy(exchange.Policy):
    """The recipient's own policy for the research schema. Publishers and scopes come from the local register only."""

    def __init__(self, register):
        super().__init__([exchange.ScopePolicy(p, s, frozenset(), ()) for p in register["publishers"] for s in register["scopes"]], {"peer"}, {packet.SCHEMA})

    def valid(self, record):
        return None if packet.problem(record) else self.get(record["publisher"], record["scope"])


class Node:
    def __init__(self):
        self.w, self.crash = None, None
        self.load()

    def load(self, **_):
        """Configuration of this site. The table never holds the hidden slots of the scopes."""
        c = self.c = read("config.json")
        self.reg = read("register.json")
        with open(at("key.stub"), encoding="utf-8") as h:
            self.key = h.read().split("\n")[1]
        V = c["language"]
        words = {w: tuple(x) for w, x in V["words"].items()}
        back = {x: w for w, x in words.items()}
        partial = {tuple(k.split("+")): v for k, v in V["partial"].items()}
        self.L = Lang(words, V["inverse"], back, partial, [[tuple(k.split("+")) for k in s] for s in V["slots"]], mini_kin.make(words, back))
        self.rest, self.scopes = partial, self.reg["scopes"]
        self.own = {sc: Lang(words, V["inverse"], back, {tuple(k.split("+")): v for k, v in t.items()}, self.L.slots, self.L.solver) for sc, t in V.get("partials", {}).items()}      # donors of two scopes: each reads with its own scope hidden
        self.hidden = tuple(s for sc in self.scopes.values() for s in sc["slots"])
        self.place = {(sc, r): self.hidden.index(s) for sc, x in self.scopes.items() for r, s in zip(x["coordinates"], x["slots"])}
        self.W = {sc: tuple(map(tuple, x["worlds"])) for sc, x in self.scopes.items()}
        self.solvers = {u: Solver(self.L, Story(None, None, tuple(x["query"]), None, None, None, None), self.hidden, partial) for u, x in c["cases"].items()}
        self.edges = {u: frozenset(map(tuple, x["edges"])) for u, x in c["cases"].items()}
        self.casts = {}
        return dict(hidden_visible=sorted(map(str, {k for s in self.hidden for k in self.L.slots[s]} & set(partial))))

    # Store --------------------------------------------------------------------
    def init(self, **_):
        if os.path.exists(STORE) or self.w:
            raise ValueError("There is a store already")
        self.w = World(STORE)
        self.w._db.execute("SELECT 1")
        write(dict(clock=1, sequence=0), "state.json")
        return self.open(True)

    def open(self, new=False, **_):
        if not os.path.exists(STORE):
            raise ValueError("There is no store")
        self.w = self.w if new else World(STORE)
        self.box, self.s = exchange.Recipient(self.w, OWNER, EvidencePolicy(self.reg)), read("state.json")
        return dict(clock=self.s["clock"])

    def close(self, **_):
        if self.w:
            self.w.close()
        self.w = None

    def clock(self, now, **_):
        self.s["clock"] = now
        write(self.s, "state.json")

    # Donor side -----------------------------------------------------------------
    def cast(self, d):
        """What every world would answer for one own story, from its read links."""
        sc = d["scope"]
        W, pair, e, q = self.W[sc], tuple(self.scopes[sc]["slots"]), [tuple(x) for x in d["edges"]], tuple(d["query"])
        L = self.own.get(sc, self.L)
        w = Watch(L.partial(pair), {k for s in pair for k in L.slots[s]})
        z = L.solve(e, q, w)
        return L.forecast("d", "d", e, q, pair, W) if w.hit else Donor("d", "d", (z["answer"],) * len(W), (frozenset(),) * len(W))

    def forecast(self, publish=False, **_):
        """Forecasts of the own donors; kept in the own folder. publish: a selection summary with opaque word numbers for the group."""
        t = time.perf_counter()
        for u, d in self.c["donors"].items():
            x = self.cast(d)
            self.casts[u] = (tuple(x.ans), tuple(map(frozenset, x.slots)))
        write({u: [list(a), [sorted(s) for s in t_]] for u, (a, t_) in self.casts.items()}, "forecast.json")
        out = dict(donors=len(self.casts), seconds=round(time.perf_counter() - t, 4))
        if publish:
            write(self.summary(), "outbox", "summary.json")
        return out

    def recall(self, **_):
        self.casts = {u: (tuple(a), tuple(map(frozenset, s))) for u, (a, s) in read("forecast.json").items()}

    def summary(self):
        n = {w: f"t{i}" for i, w in enumerate(self.L.order)}
        return dict(schema="private/p01-selection/1", rows=[dict(uid=u, root=self.c["donors"][u]["root"], position=self.c["donors"][u]["position"], terms=[None if x is None else n[x] for x in a], traces=[sorted(s) for s in t]) for u, (a, t) in sorted(self.casts.items())])

    def select(self, arms, scope, salt, inputs=None, **_):
        """The kit's chooser on 24 forecasts, two pools by parity of the draw position. inputs: summaries in the inbox; default: the own donors."""
        rows_ = []
        for s in [read("inbox", f) for f in inputs] if inputs else [self.summary()]:
            if packet.summary_problem(s):
                raise ValueError("not a summary")
            rows_ += s["rows"]
        rows_.sort(key=lambda r: r["position"])
        P = [policy.Prediction(r["uid"], r["root"], tuple(r["terms"]), tuple(map(frozenset, r["traces"]))) for r in rows_]
        out, t = {}, time.perf_counter()
        for arm in arms:
            a, b, v = policy.choose(self.W[scope], P[::2], P[1::2], arm, salt)
            out[arm] = dict(a=a.uid, b=b.uid, value=[v.numerator, v.denominator])
        return dict(plans=out, donors=len(P), seconds=round(time.perf_counter() - t, 4))

    def observe(self, uid, reply, revision=1, valid_until=11, root=None, own=False, **_):
        """One reply of the teacher about an own story becomes a local receipt and an abstract event for one packet."""
        d = self.c["donors"][uid]
        terms, traces = self.casts[uid]
        W, s = self.W[d["scope"]], self.scopes[d["scope"]]
        near = policy.neighbours(W)
        keep = [i for i, t in enumerate(terms) if reply is None or t in (None, reply)]
        votes = {r: [i for i in keep if reply is not None and terms[i] == reply and j in traces[i] and any(terms[k] not in (None, reply) for k in near[i, j])] for j, r in enumerate(s["coordinates"])}
        if not keep:
            return dict(status="no world fits the reply", packet=None)                  # nothing lawful to send: the version set would be empty
        receipt = dict(question=uid, reply=reply, revision=revision, nonce=packet.digest(["nonce", self.key, uid, revision]))
        self.w.admit_evidence(Key(OWNER, LOCAL, RECEIPT, uid, revision), "observation", LOCAL, receipt, {"provider": "simulated-teacher"}, "supported", root=root or d["root"], content=dict(question=uid, reply=reply))
        who = self.reg["publishers"][d["publisher"]]
        self.s["sequence"] += 1
        write(self.s, "state.json")
        p = packet.seal(dict(schema=packet.SCHEMA, kind="evidence", publisher=d["publisher"], lineage=d["lineage"], revision=revision, scope=d["scope"], coordinates=s["coordinates"], worlds_digest=s["worlds_digest"], compatible=keep, votes={r: v for r, v in votes.items() if v}, root=root or d["root"], mechanism=who["mechanism"],
                             ancestry=who["ancestry"], sequence=self.s["sequence"], valid_until=valid_until, evidence="sha256:" + packet.digest(receipt)), who["key"])
        return self.receive_one(p) if own else self.send(p, f"{d['lineage']}.{revision}.json")

    def send(self, p, name):
        q = EvidencePolicy(self.reg)
        ready = exchange.prepare(p, "peer", exchange.approval_for(p, "peer"), q)
        if ready is None:
            raise ValueError("the own packet is not valid: " + str(packet.problem(p)))
        data = exchange.preview(ready)
        write(data.decode("ascii"), "outbox", name)
        return dict(status="sent", packet=name, bytes=len(data))

    def take_back(self, publisher, lineage, revision, scope, uid=None, own=False, **_):
        """The owner withdraws one receipt, here and by a packet. The packet names no reason, no question and no origin."""
        if uid:
            self.w.withdraw(OWNER, LOCAL, LOCAL + "/" + uid, revision)
        self.s["sequence"] += 1
        write(self.s, "state.json")
        p = packet.seal(dict(schema=packet.SCHEMA, kind="withdrawal", publisher=publisher, lineage=lineage, revision=revision, scope=scope, sequence=self.s["sequence"]), self.reg["publishers"][publisher]["key"])
        return self.receive_one(p) if own else self.send(p, f"{lineage}.{revision}.gone.json")

    def republish(self, name, copy, **_):
        """A received event again under the own name: a copy, never a second origin."""
        p, me = read("inbox", name), self.c["publisher"]
        who = self.reg["publishers"][me]
        self.s["sequence"] += 1
        q = packet.seal(dict(p, publisher=me, lineage=packet.copy_name(p["root"], copy), revision=1, sequence=self.s["sequence"], mechanism=who["mechanism"], ancestry=who["ancestry"]), who["key"])
        return self.send(q, f"copy-{copy}.json")

    # Recipient side ---------------------------------------------------------------
    def receive(self, name, crash=None, **_):
        self.crash = crash
        with open(at("inbox", name), encoding="utf-8") as h:
            text = h.read()
        try:
            p = json.loads(text)
        except ValueError:
            return dict(status="rejected: not a record")
        out = self.receive_one(p)
        if crash == "before acknowledgement":
            os._exit(9)
        return out

    def receive_one(self, p):
        why = packet.problem(p)
        if why:
            return dict(status="rejected: " + why)
        who = self.reg["publishers"].get(p["publisher"])
        if who is None or not packet.genuine(p, who["key"]):
            return dict(status="rejected: issuer")
        s = self.scopes.get(p["scope"])
        if s is None:
            return dict(status="rejected: scope")
        if p["kind"] == "withdrawal":
            return self.revoke(p)
        if p["coordinates"] != s["coordinates"] or p["worlds_digest"] != s["worlds_digest"] or p["compatible"][-1] >= len(s["worlds"]):
            return dict(status="rejected: scope")
        if p["mechanism"] != who["mechanism"] or p["ancestry"] != who["ancestry"]:
            return dict(status="rejected: ancestry")
        origins = self.reg["origins"]
        if p["root"] not in origins:
            return dict(status="held: unknown origin")
        if not p["lineage"].startswith("cp-"):
            mine = [(o["revision"], r) for r, o in origins.items() if o["publisher"] == p["publisher"] and o["lineage"] == p["lineage"] and o["revision"] <= p["revision"]]
            if not mine or max(mine)[1] != p["root"]:
                return dict(status="held: this revision is not authorized for this origin")
        status = self.box.receive(p, p["publisher"])
        if self.crash == "between the two commits":
            os._exit(9)
        if status in ("quarantined", "duplicate", "conflict"):
            got = self.w.admit_evidence(Key(OWNER, "peer:" + p["publisher"], packet.SCHEMA, p["lineage"], p["revision"]), "observation", p["scope"], p, {"provider": "peer-packet", "mechanism": p["mechanism"], "ancestry": p["ancestry"]}, "supported", root=p["root"], content=packet.content(p)).outcome
            return dict(status=status, admitted=got)
        return dict(status=status, admitted=None)

    def revoke(self, p):
        """The authority of one source ends at once. The register, not the packet, says which origins it was: this also holds when the original never arrived."""
        status = self.box.receive(p, p["publisher"])
        store, line = "peer:" + p["publisher"], "peer:" + p["publisher"] + "/" + p["lineage"]
        gone = sorted(r for r, o in self.reg["origins"].items() if (o["publisher"], o["lineage"], o["scope"]) == (p["publisher"], p["lineage"], p["scope"]) and o["revision"] <= p["revision"])
        done = set(self.w.evidence(OWNER, p["scope"])["revoked"])
        for r in gone:
            if r not in done:
                self.w.revoke_root(OWNER, p["scope"], r, "source withdrawn")
        (self.w.withdraw if gone else self.w.remove_alias)(OWNER, store, line, p["revision"])
        return dict(status=status, revoked=len(gone))

    def events(self, scope):
        """The events that may count now, by origin; and those that may not, by reason."""
        if not self.w.rooted:
            return {}, [], [], []
        by, revoked, origins = {}, self.w.evidence(OWNER, scope)["revoked"], self.reg["origins"]
        for r in self.w.project(OWNER, scope)["records"]:
            if r["kind"] == "observation" and r["origin"].startswith("peer:"):
                by.setdefault(r["payload"]["root"], []).append(r)
        live, disputed, expired = {}, [], []
        for root, rs in by.items():
            own = [r["payload"] for r in rs if (r["payload"]["publisher"], r["payload"]["lineage"]) == (origins[root]["publisher"], origins[root]["lineage"])]
            if any(r["state"] != "supported" for r in rs):
                disputed.append(root)
            elif (own[0]["valid_until"] if own else min(r["payload"]["valid_until"] for r in rs)) < self.s["clock"]:
                expired.append(root)
            else:
                live[root] = rs[0]["payload"]
        for root in [r for r in live if "~" in r]:                                       # a newly authorized return and its predecessor are one family
            for r in [r for r in live if r != root and r.split("~")[0] == root.split("~")[0] and origins[r]["revision"] < origins[root]["revision"]]:
                del live[r]
        return live, sorted(disputed), sorted(expired), sorted(revoked)

    def combine(self, scope, live):
        """policy.resolve on abstract events: a slot is a candidate only if every remaining world has the same value and two origins vote for it in all of them."""
        W, names = self.W[scope], self.scopes[scope]["coordinates"]
        ev = {r: (frozenset(p["compatible"]), {k: frozenset(v) for k, v in p["votes"].items()}) for r, p in live.items()}
        def fixed(roots):
            alive = frozenset(range(len(W))).intersection(*(ev[r][0] for r in roots))
            out = {}
            for j, name in enumerate(names):
                v = {W[i][j] for i in alive}
                if len(v) == 1 and sum(alive <= ev[r][1].get(name, frozenset()) for r in roots) >= 2:
                    out[name] = next(iter(v))
            return out
        have, sup = fixed(ev), {}
        if len(ev) > MOST:
            raise ValueError("too many events to list every support")
        for n in range(2, len(ev) + 1) if have else ():
            for c in combinations(sorted(ev), n):
                left = [k for k in have if not any(set(f) <= set(c) for f in sup.get(k, ()))]
                if left:
                    f = fixed(c)
                    for k in left:
                        if f.get(k) == have[k]:
                            sup.setdefault(k, []).append(list(c))
        return have, {k: sorted(v) for k, v in sup.items()}

    def basis(self, live):
        return packet.digest(sorted([r, packet.digest(packet.content(p))] for r, p in live.items()))

    def held(self, scope):
        """{rule: live candidate record} of the store."""
        return {r["payload"]["rule"]: r for r in self.w.project(OWNER, scope)["records"] if r["origin"] == CANDIDATE}

    def pass_(self, scope):
        """Recompute the candidates from the live events and write only what changed. State `proposed`, quorum 2, never promoted."""
        live, disputed, expired, revoked = self.events(scope)
        want, sup = self.combine(scope, live)
        now, have = self.basis(live), self.held(scope)
        for rule in self.scopes[scope]["coordinates"]:
            r, line = have.get(rule), scope + "/" + rule
            if rule not in want:
                if r:
                    self.w.withdraw(OWNER, CANDIDATE, CANDIDATE + "/" + line, r["revision"])
            elif r is None or r["payload"] != dict(rule=rule, value=want[rule], basis=now, supports=sup[rule]):
                self.w.admit_evidence(Key(OWNER, CANDIDATE, RULE, line, self.w.latest(OWNER, CANDIDATE, CANDIDATE + "/" + line) + 1), "lesson", scope, dict(rule=rule, value=want[rule], basis=now, supports=sup[rule]), {"provider": "local-rule", "verifier": "two-origin gate"}, "proposed", clauses=sup[rule], quorum=2)
        return dict(live=sorted(live), disputed=disputed, expired=expired, revoked=revoked, candidate=want, supports=sup), now

    def view(self, **_):
        """The derived state of every scope, comparable between files: no revision number, no generation."""
        return {sc: self.pass_(sc)[0] for sc in self.scopes}

    def table(self, values):
        return {self.place[k]: v for k, v in values.items()}

    def solve(self, rules):
        """{case: answer}, and for answers that use a hidden slot {case: positions on its cheapest proofs}."""
        out, uses = {}, {}
        T = self.L.table(self.hidden, rules, self.rest)
        where = {k: j for j, s in enumerate(self.hidden) for k in self.L.slots[s]}
        slot = lambda a, b: where.get((self.L.words[a][0], self.L.words[b][0]))
        for u, f in self.solvers.items():
            out[u] = f(self.edges[u], rules)["answer"]
            if rules and out[u] is not None and f.free[self.edges[u]][1]:
                q = tuple(self.c["cases"][u]["query"])
                used = sorted(from_trace(self.L.look(sorted(self.edges[u]), q, T), slot).slots)
                if used:
                    uses[u] = used
        return out, uses

    def serve(self, keep=True, **_):
        """Form the rules from the live events, read them back from the store, answer every case, keep dependent answers as records under their candidates."""
        t = time.perf_counter()
        state, values, now = {}, {}, {}
        for sc in self.scopes:
            state[sc], now[sc] = self.pass_(sc)
            back = {k: r["payload"]["value"] for k, r in self.held(sc).items() if r["payload"]["basis"] == now[sc]}
            if back != state[sc]["candidate"]:
                raise ValueError("The store does not hold what was derived")
            values.update({(sc, k): v for k, v in back.items()})
        answers, uses = self.solve(self.table(values))
        proofs = {}
        for u, used in uses.items():
            names = [next(k for k, i in self.place.items() if i == j) for j in used]
            proofs[u] = [dict(rule=r, value=values[sc, r], supports=state[sc]["supports"][r]) for sc, r in names]
            sc = {s for s, _ in names}
            uses[u] = (names, sc.pop() if len(sc) == 1 else None)
        for sc in self.scopes if keep else ():
            mine = {u: answers[u] for u, (_, s) in uses.items() if s == sc}
            old = next((r for r in self.w.project(OWNER, sc)["records"] if r["origin"] == ANSWERS), None)
            body = dict(basis=now[sc], answers=mine)
            if mine and (old is None or old["payload"] != body):
                keys = [Key(*json.loads(r["key"])) for k, r in self.held(sc).items() if any((sc, k) in n for u, (n, s) in uses.items() if s == sc)]
                line = sc + "/answers"
                self.w.admit_evidence(Key(OWNER, ANSWERS, ANSWER, line, self.w.latest(OWNER, ANSWERS, ANSWERS + "/" + line) + 1), "prediction", sc, body, {"provider": "local-solver"}, "proposed", upstream=keys, quorum=2)
        return dict(state=state, answers=answers, proofs=proofs, seconds=round(time.perf_counter() - t, 4))

    def advice(self, **_):
        """Cached answers that the store still shows, before any new pass. A record whose evidence moved is refused and counted."""
        out, stale = {}, 0
        for sc in self.scopes:
            now = self.basis(self.events(sc)[0])
            for r in self.w.project(OWNER, sc)["records"]:
                if r["origin"] == ANSWERS:
                    if r["payload"]["basis"] == now:
                        out.update(r["payload"]["answers"])
                    else:
                        stale += 1
        return dict(answers=out, refused_as_stale=stale)

    def descendants(self, **_):
        """What the store alone still shows of rules and cached answers, without this program's own pass: used to test reverse dependencies."""
        return {sc: dict(rules=sorted(self.held(sc)), answers=any(r["origin"] == ANSWERS for r in self.w.project(OWNER, sc)["records"])) for sc in self.scopes}

    def rebuild(self, turn=1, **_):
        """A new file from the surviving events, in another order, must give the same rules and answers."""
        was, keep = self.serve(False), []
        for sc in self.scopes:
            _, disputed, _, revoked = self.events(sc)
            keep += [r["payload"] for r in self.w.project(OWNER, sc)["records"] if r["kind"] == "observation" and r["origin"].startswith("peer:") and r["payload"]["root"] not in (*disputed, *revoked)]
        keep.sort(key=lambda p: packet.digest([turn, p]))
        if os.path.exists(AGAIN):
            os.remove(AGAIN)
        w, box = self.w, self.box
        self.w = World(AGAIN)
        self.box = exchange.Recipient(self.w, OWNER, EvidencePolicy(self.reg))
        try:
            for p in keep:
                self.receive_one(p)
            new = self.serve(False)
        finally:
            self.w.close()
            self.w, self.box = w, box
            os.remove(AGAIN)
        part = lambda x: {sc: {k: v for k, v in s.items() if k not in ("revoked", "disputed")} for sc, s in x["state"].items()}
        return dict(same=part(was) == part(new) and was["answers"] == new["answers"], events=len(keep))

    # Controls ---------------------------------------------------------------------
    def flat_keep(self, **_):
        """The flat table: values without origin, support or validity."""
        write([[*k, v] for k, v in self._values().items()], "flat.json")

    def _values(self):
        return {(sc, k): r["payload"]["value"] for sc in self.scopes for k, r in self.held(sc).items()}

    def flat_serve(self, **_):
        values = {(sc, k): v for sc, k, v in read("flat.json")}
        return dict(rules={k: v for (_, k), v in values.items()}, answers=self.solve(self.table(values))[0])

    def lookup(self, seen, **_):
        """Exact cache: a reply is used only for the same origin and question. Otherwise the base table answers."""
        hit = {u: r for u, x in self.c["cases"].items() for root, q, r in seen if x["root"] == root and list(x["query"]) == q}
        return dict(answers={**self.solve({})[0], **hit}, hits=len(hit))

    def probe(self, paths, bases, **_):
        return tripwire.tried(paths, bases)

    def refused(self, **_):
        return len(tripwire.refused)

    def plant(self, answers, **_):
        """Test only: a cached answer with a foreign evidence digest."""
        sc = next(iter(self.scopes))
        self.w.admit(Key(OWNER, ANSWERS, ANSWER, sc + "/planted", 1), "prediction", sc, dict(basis="0" * 64, answers=answers), {"provider": "planted"})

    def plant_cast(self, uid, terms, traces, **_):
        """Test only: an invented forecast."""
        self.casts[uid] = (tuple(terms), tuple(map(frozenset, traces)))


COMMANDS = {n.rstrip("_"): n for n in ("load", "init", "open", "close", "clock", "forecast", "recall", "select", "observe", "take_back", "republish", "receive", "view", "serve", "advice", "descendants", "rebuild", "flat_keep", "flat_serve", "lookup", "probe", "refused", "plant", "plant_cast")}


def main():
    say = lambda x: (sys.stdout.write(json.dumps(x) + "\n"), sys.stdout.flush())
    node = Node()
    say(dict(ok=True, pid=os.getpid(), refused=len(tripwire.refused)))
    for line in sys.stdin:
        x = json.loads(line)
        try:
            say(dict(ok=True, value=getattr(node, COMMANDS[x.pop("do")])(**x)))
        except Exception as e:
            say(dict(ok=False, error=type(e).__name__ + ": " + str(e)[:300]))
    node.close()


if __name__ == "__main__":
    main()
