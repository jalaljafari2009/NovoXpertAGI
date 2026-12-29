"""Build one frozen workload: python -B gen.py N ORDER SEED FOLDER
Writes base.jsonl (operations that make the store), goals.json, events.jsonl (operations and what arm A expects) and fresh.json.
Arm A (replay_a) chooses the victims and supplies every expected result, before B or C sees anything.
Shapes of the link graphs come from published native readings. Everything else is generated and labelled KINTYPE."""
import json, random, sys, time
from pathlib import Path
from authority import AUTHORITY
from replay_a import Replay, proof_digest, sha, text

HERE = Path(__file__).resolve().parent
OWNER = "cli-owner"
SHAPES = json.loads((HERE / "shapes.json").read_text(encoding="utf-8"))
WORDS, STORIES = SHAPES["words"], SHAPES["stories"]
RULE = {(a, b): r for a, b, r, _ in SHAPES["rules"]}
KINDS = sorted({t for *_, t in SHAPES["rules"]})
BOOK_ONE = {"T01+T04", "T03+T10", "T04+T08", "T08+T05"}          # The four least used rule types lean on the second register book.
RELATION, CHECK, TAUGHT, RULES = "novoxpert.reading-relation/1", "novoxpert.check/1", "novoxpert.taught-rule/1", "novoxpert.composition-rule/1"
SAY = {"provider": "ergt", "reader": "scale-01", "fingerprint": "generated", "verifier": None, "profile": None}
BATCHES, PLAN = 10, ["add_join"] * 3 + ["add_support"] * 2 + ["add_copy", "add_conflict", "add_story", "add_confirmed", "hub_up"] + ["duplicate"] * 6 + \
    ["withdraw_used", "revoke_used", "withdraw_unused", "shared_rule"] + ["correct"] * 3 + ["correct_skip"] + ["alternative_loss"] * 2 + ["late_same", "late_alias", "hub_down", "open_to_answer"]


def link(source, scope, h, w, t, score, generated):
    return dict(head=h, relation=w, tail=t, span=[0, 1], score=score, score_meaning="comparable within one reader version", source=source,
                region_digest=sha([scope, source]), choice="main", contested=False, filler=generated)


def evidence(reader, source, scope, h, w, t, score, root, generated, rev=1):
    return dict(op="admit", key=[f"ergt:reader-{reader}", RELATION, sha([source, scope, h, w, t])[:32], rev], kind="observation", scope=scope,
                payload=link(source, scope, h, w, t, score, generated), provenance=SAY, state="supported", root=root)


def book_op(scope, k, rev):
    return dict(op="admit", key=["register", "novoxpert.register/1", f"{scope}/book{k}", rev], kind="observation", scope=scope, payload=dict(book=k),
                provenance={"provider": "generated"}, state="supported", root=f"book:{scope}:{k}")


class Scope:
    """Everything of one scope up to ``count`` direct evidence records. A larger count only appends."""

    def __init__(self, number, count):
        self.name, self.number = f"kinship_text/scale-{number}", number
        name = self.name
        self.first, self.rest, self.stories, self.goals, left = [], [], [], [], count - 2 - 2 * len(KINDS)
        self.first += [book_op(name, k, 1) for k in (0, 1)]
        for i, kind in enumerate(KINDS):
            story = f"{name}/story-{i % 3}" if i % 5 == 0 else None
            for ab in "ab":
                self.first.append(dict(op="admit", key=["verifier:check", CHECK, f"{name}/{kind}/{ab}", 1], kind="observation", scope=name,
                                       payload=dict(schema=TAUGHT, rule=[kind], taught_by="checker", story=story, reference=None if story else "generated table", note=ab),
                                       provenance={"provider": "local-verifier"}, state="supported", root=f"family:{name}:{kind}:{ab}"))
        for a, b, r, kind in SHAPES["rules"]:
            book = f"book:{name}:{int(kind in BOOK_ONE)}"
            check = text([OWNER, "verifier:check", CHECK, f"{name}/{kind}/a", 1])
            self.first.append(dict(op="admit", key=["rules", RULES, f"{name}/{a}/{b}", 1], kind="lesson", scope=name, payload=dict(compose=[a, b], result=r, depends_on=[check]),
                                   provenance={"provider": "local-rule"}, state="supported", quorum=2, clauses=[sorted([f"family:{name}:{kind}:{x}", book]) for x in "ab"]))
        i = 0
        while left > 0:
            left = self.story(i, left)
            i += 1

    def story(self, i, left):
        name, n = self.name, self.number
        rng = random.Random(f"scale-01/{n}/{i}")
        at = 2 * i if n == 0 else 2 * ((n - 1) * 60 + i) + 1            # The first scope and the others start with different shapes.
        shape, filler = STORIES[at % len(STORIES)], at >= len(STORIES)
        source = f"{name}/story-{i}"
        who = lambda p: f"s{n}.{i}.{p}"
        people = sorted({p for a, b, _ in shape["links"] for p in (a, b)})
        joined = {people[0]: self.stories[-1]["people"][-1]} if self.stories and rng.random() < .2 else {}
        P = {p: joined.get(p, who(p)) for p in people}
        made = []
        for j, ((a, b, w), score) in enumerate(zip(shape["links"], shape["margins"])):
            if left <= 0:
                break
            op = evidence("a", source, name, P[a], w, P[b], score, f"event-a:{name}:{i}:{j}", filler)
            made.append(op)
            left -= 1
            roll = rng.random()
            if roll < .05:                                              # A corrected reading: the older revision stays in the journal.
                old = json.loads(text(op))
                old["payload"]["relation"] = rng.choice(WORDS)
                op["key"][3] = 2
                made.append(old)
            elif roll < .15 and left > 0:                               # A second, separately rooted support of the same claim.
                made.append(evidence("b", source, name, P[a], w, P[b], round(score * .9, 4), f"event-b:{name}:{i}:{j}", True))
                left -= 1
            elif roll < .18:                                            # A relayed copy: same origin, no second vote.
                made.append(dict(op="admit", key=["copy:relay", RELATION, op["key"][2], 1], kind="observation", scope=name, payload=op["payload"], provenance=dict(SAY, provider="relay"),
                                 state="supported", upstream=[op["key"]]))
            elif roll < .20:                                            # The older form of the command line: an unbound proposal, confirmed by a person.
                x, y = rng.sample(people, 2)
                made += confirmed(name, source, P[x], rng.choice(WORDS), P[y], score)
        self.rest.append(made)
        out = {}
        for a, b, _ in shape["links"]:
            out.setdefault(a, set()).add(b)
        goals, own = [], shape["question"]
        if own and own[0] in P and own[1] in P:
            goals.append(own)
        for _ in range(12):
            a = rng.choice(people)
            near = {a}
            for _ in range(rng.choice([1, 2, 2, 3])):
                near = {y for x in near for y in out.get(x, ())} or near
            near.discard(a)
            if near and len(goals) < 3:
                g = [a, rng.choice(sorted(near))]
                if g not in goals:
                    goals.append(g)
        self.stories.append(dict(people=[P[p] for p in people], filler=filler, source=source, shape=shape["id"]))
        self.goals += [[P[a], P[b]] for a, b in goals if P[a] != P[b]]
        return left


def confirmed(scope, source, h, w, t, score):
    target = ["ergt:reader-c", RELATION, sha([source, scope, h, w, t, "c"])[:32], 1]
    note = ["confirmation:person-1", CHECK, sha(text([OWNER, *target]))[:32], 1]
    return [dict(op="admit", key=target, kind="prediction", scope=scope, payload=link(source, scope, h, w, t, score, True), provenance=SAY, state="proposed"),
            dict(op="admit", key=note, kind="observation", scope=scope, payload=dict(confirmed=text([OWNER, *target]), confirmed_by="person-1", note=None),
                 provenance={"provider": "person", "verifier": "person-1"}, state="supported"),
            dict(op="promote", key=target, evidence=note)]


def sizes(n):
    """One scope up to 1,000. Then half of the records in the first scope and the rest in scopes of 1,000 (or 100 in small tests)."""
    unit = 1000 if n >= 1000 else n
    return [n] if n <= unit else [n // 2] + [unit] * (n // 2 // unit)


class Maker:
    def __init__(self, n, order, seed):
        self.rng = random.Random(f"scale-01/order/{order}/{seed}")
        self.scopes = [Scope(i, c) for i, c in enumerate(sizes(n))]
        self.first = [op for s in self.scopes for op in s.first]
        groups = [g for s in self.scopes for g in s.rest]
        self.rng.shuffle(groups)
        self.base = self.first + [op for g in groups for op in g]
        self.names = {s.name: s for s in self.scopes}
        self.goals = {s.name: sorted({tuple(g) for g in s.goals}) for s in self.scopes}
        self.a = Replay(OWNER, AUTHORITY)
        for op in self.base:
            got = self.a.apply(op)
            assert op["op"] == "promote" or got == "imported", (got, op)
        self.log = list(self.base)
        self.view, self.result, self.lost, self.serial = {}, {}, [], 0
        for s in self.goals:
            self.refresh(s)

    def refresh(self, scope):
        """The state of one scope from all its records, and every watched question of it."""
        v = self.view[scope] = self.a.scope_view(scope)
        old = self.result.get(scope, {})
        new = self.result[scope] = {g: v.ask(*g)[0] for g in self.goals[scope]}
        return [g for g in new if new[g] != old.get(g)], old

    # Victims ---------------------------------------------------------------------------------------
    def pick(self, scope, want, tries=400):
        """An answered question and an original link of its proof, with ('alternative') or without ('only') another proof after the loss of that origin."""
        v, r = self.view[scope], self.result[scope]
        pool = [g for g in self.goals[scope] if r[g]["status"] == "answered"]
        self.rng.shuffle(pool)
        for g in pool[:tries]:
            out, _, proofs = v.ask(*g)
            used = next(k for w, k in v.proofs(*g)[0] if w == out["relation"])
            for key in sorted(used):
                rec = self.a.by_key[key]
                if not rec["original"] or "head" not in rec["payload"]:
                    continue
                root, = rec["sets"][0]
                dead = {k for k in v.at if False} | {x["key"] for x, _ in (v.at[k] for p in proofs for k in p[1]) if x["sets"] and any(root in c for c in x["sets"]) and x["kind"] == "observation"}
                left = {w for w, k in proofs if not k & dead}
                if want == "alternative" and left == {out["relation"]} or want == "only" and not left:
                    return g, rec, root
        return None

    def some_link(self, scope, original=True):
        v = self.view[scope]
        keys = self.rng.sample(sorted(v.at), min(400, len(v.at)))
        return next(v.at[k][0] for k in keys if "head" in v.at[k][0]["payload"] and v.at[k][1] == "supported" and v.at[k][0]["original"] == original and v.at[k][0]["store"].startswith("ergt"))

    def key(self, rec):
        return json.loads(rec["key"])[1:]

    def fresh_link(self, scope, h, w, t, source):
        self.serial += 1
        op = evidence("a", source, scope, h, w, t, 9.5, f"event-a:{scope}:new:{self.serial}", True)
        op["key"][2] = sha([op["key"][2], self.serial])[:32]            # Never the name of an older or withdrawn record.
        return op

    def wd(self, rec, by=None):
        return dict(op="withdraw", origin=rec["store"], lineage=rec["line"], revision=rec["rev"], by=by or AUTHORITY[rec["store"]])

    # Events ------------------------------------------------------------------------------------------
    def make(self, cls, batch):
        """(scope, operations, target question or None, check of the path that the event must take)."""
        rng, main = self.rng, self.scopes[0].name
        scope = main if rng.random() < .5 else rng.choice(self.scopes).name
        S, v = self.names[scope], self.view[scope]
        ok = lambda out, old, new: True
        if cls in ("add_join", "add_story", "add_support"):
            story = rng.choice(S.stories)
            h, t = rng.sample(story["people"], 2)
            if cls == "add_story":
                self.serial += 1
                h, t = f"n{self.serial}.0", f"n{self.serial}.1"
                story = dict(source=f"{scope}/new-{self.serial}")
            op = self.fresh_link(scope, h, rng.choice(WORDS), t, story["source"])
            if cls == "add_support":
                facts = [f for x in self.result[scope].values() if x["status"] == "answered" for f in x["facts"]]
                keys = {k for f in rng.sample(facts, min(20, len(facts))) for k in self.view[scope].at if json.loads(k)[3] == f["record"] and json.loads(k)[1] == "ergt:reader-a"} if len(self.view[scope].at) < 2000 else set()
                p = (self.a.by_key[rng.choice(sorted(keys))] if keys else self.some_link(scope))["payload"]
                op = evidence("b", p["source"], scope, p["head"], p["relation"], p["tail"], 8.5, f"event-b:{scope}:new:{self.serial}", True)
                self.serial += 1
                op["key"][2] = sha([op["key"][2], self.serial])[:32]
            return scope, [op], None, lambda out, old, new: out == ["imported"]
        if cls == "add_copy":
            rec = self.some_link(scope)
            return scope, [dict(op="admit", key=["copy:relay", RELATION, sha([rec["key"], len(self.log)])[:32], 1], kind="observation", scope=scope, payload=rec["payload"],
                                provenance=dict(SAY, provider="relay"), state="supported", upstream=[self.key(rec)])], None, lambda out, old, new: out == ["imported"]
        if cls == "add_conflict":
            rec = self.some_link(scope)
            return scope, [dict(op="admit", key=self.key(rec), kind="observation", scope=scope, payload=dict(rec["payload"], relation=rng.choice([w for w in WORDS if w != rec["payload"]["relation"]])),
                                provenance=SAY, state="supported", root=min(rec["sets"][0]))], None, lambda out, old, new: out == ["conflict"]
        if cls == "add_confirmed":
            story = rng.choice(S.stories)
            h, t = rng.sample(story["people"], 2)
            return scope, confirmed(scope, f"{story['source']}#{len(self.log)}", h, rng.choice(WORDS), t, 7.5), None, lambda out, old, new: out == ["imported", "imported", None]
        if cls in ("hub_down", "hub_up"):
            op = book_op(main, 0, batch + 1)
            if cls == "hub_up":
                return main, [op], None, lambda out, old, new: out == ["imported"]
            if batch == BATCHES:
                return main, [dict(op="revoke_root", scope=main, root=op["root"], by="desk")], None, ok
            return main, [dict(op="remove_alias", origin="register", lineage="register/" + op["key"][2], revision=batch, by="desk")], None, ok
        if cls == "duplicate":
            while True:
                op = rng.choice(self.log[-200:] if rng.random() < .3 else self.base)
                if op["op"] == "admit" and op["kind"] != "lesson":          # A lesson whose checks are gone would wait again instead.
                    k = text([OWNER, *op["key"]])
                    if k in self.view[op["scope"]].at and self.view[op["scope"]].at[k][1] != "disputed":
                        return op["scope"], [op], None, lambda out, old, new: out == ["already_seen"] and not new
        if cls in ("withdraw_used", "revoke_used", "alternative_loss"):
            for s in [scope, *rng.sample(sorted(self.goals), len(self.goals))]:
                hit = self.pick(s, "alternative" if cls == "alternative_loss" else "only")
                if hit:
                    g, rec, root = hit
                    op = dict(op="revoke_root", scope=s, root=root, by=AUTHORITY[root.split(":")[0]]) if cls == "revoke_used" else self.wd(rec)
                    self.lost.append((s, rec, root))
                    if cls == "alternative_loss":
                        return s, [op], g, lambda out, old, new: g in new and new[g]["status"] == "answered" and new[g]["relation"] == old[g]["relation"]
                    return s, [op], g, lambda out, old, new: g in new and new[g]["status"] == "missing"
            raise SystemExit("no victim for " + cls)
        if cls == "withdraw_unused":
            used = {f["record"] for r in self.result[scope].values() for f in r["facts"]}
            for _ in range(300):
                rec = self.some_link(scope)
                if json.loads(rec["key"])[3] not in used:
                    break
            self.lost.append((scope, rec, min(rec["sets"][0])))
            return scope, [self.wd(rec)], None, ok
        if cls == "shared_rule":
            scope = rng.choice(self.scopes).name
            live = [r for r, _ in self.view[scope].at.values() if r["store"] == "verifier:check"]
            both = [r for r in live if any(o["line"] != r["line"] and o["line"][:-1] == r["line"][:-1] for o in live)] or live
            rec = rng.choice(sorted(both, key=lambda r: r["key"]))
            return scope, [self.wd(rec)], None, ok
        if cls in ("correct", "correct_skip"):
            rec = self.some_link(scope)
            p = dict(rec["payload"], relation=rng.choice([w for w in WORDS if w != rec["payload"]["relation"]]))
            store, schema, name, rev = self.key(rec)
            return scope, [dict(op="admit", key=[store, schema, name, rev + (2 if cls == "correct_skip" else 1)], kind="observation", scope=scope, payload=p, provenance=SAY, state="supported",
                                root=min(rec["sets"][0]))], None, lambda out, old, new: out == ["imported"]
        if cls in ("late_same", "late_alias"):
            s, rec, root = rng.choice(self.lost[-12:])
            op = dict(op="admit", key=self.key(rec), kind="observation", scope=s, payload=rec["payload"], provenance=SAY, state="supported", root=root)
            if cls == "late_alias":
                self.serial += 1
                op["key"] = [op["key"][0], op["key"][1], f"alias-{self.serial}", 1]
            return s, [op], None, lambda out, old, new: out[0] in ("withdrawn", "revoked") and not new
        if cls == "open_to_answer":
            for s in [scope, *rng.sample(sorted(self.goals), len(self.goals))]:
                v = self.view[s]
                pool = [g for g in self.goals[s] if self.result[s][g]["status"] == "missing"]
                rng.shuffle(pool)
                for g in pool[:300]:
                    for w1, mid, _, src in v.out.get(g[0], ()):
                        for w2 in rng.sample(WORDS, len(WORDS)):
                            if (w1, w2) in v.rule and mid != g[1]:
                                v.out.setdefault(mid, []).append((w2, g[1], "trial", src))
                                words = {w for w, _ in v.proofs(*g)[0]}
                                v.out[mid].pop()
                                if len(words) == 1:
                                    return s, [self.fresh_link(s, mid, w2, g[1], src)], g, lambda out, old, new: g in new and old[g]["status"] == "missing" and new[g]["status"] == "answered"
            raise SystemExit("no open question to answer")
        raise ValueError(cls)

    def happen(self, cls, scope, ops, target, check, **more):
        out = [self.a.apply(op) for op in ops]
        self.log += ops
        changed, old = self.refresh(scope)
        new = {g: self.result[scope][g] for g in changed}
        assert check(out, old, new), (cls, out, target)
        rest = self.goals[scope]
        sample = ([target] if target else []) + self.rng.sample(changed, min(2, len(changed))) + self.rng.sample(rest, min(2, len(rest)))
        v = self.view[scope]
        return dict(cls=cls, scope=scope, ops=ops, out=out, changed=[[list(g), sha(r)] for g, r in new.items()], goals=sum(map(len, self.goals.values())),
                    turned={f"{a}>{b}": n for (a, b), n in count((old[g]["status"], r["status"]) for g, r in new.items()).items()},
                    sample=[self.expect(v, g) for g in dict.fromkeys(map(tuple, sample))], live=sha([v.rows(), v.roots()]), **more)

    @staticmethod
    def expect(v, g):
        out, cost, proofs = v.ask(*g)
        return dict(q=list(g), sha=sha(out), status=out["status"], cost=cost, proofs=len(proofs), proof_sha=proof_digest(proofs))

    def probes(self, batch):
        """Extra deliveries outside the 300 changes: (class, scope, operations, target, check, how)."""
        rng, scope = self.rng, rng_choice(self.rng, self.scopes)
        quiet = lambda out, old, new: out == ["refused"] and not new
        g, rec, root = next(h for h in (self.pick(s, "only") for s in [scope, *sorted(self.goals)]) if h)
        at = rec["scope"]
        yield "unauthorized", at, [self.wd(rec, by="stranger")], g, quiet, None
        yield "unauthorized", at, [dict(op="revoke_root", scope=at, root=root, by="node-b" if root.startswith("event-a") else "node-a")], g, quiet, None
        yield "foreign_partition", at, [dict(self.wd(rec), partition="another-owner")], g, None, None
        S = self.names[scope]
        h, t = rng.sample(rng.choice(S.stories)["people"], 2)
        early = self.fresh_link(scope, h, rng.choice(WORDS), t, S.stories[0]["source"])
        yield "withdraw_first", scope, [dict(op="withdraw", origin=early["key"][0], lineage=early["key"][0] + "/" + early["key"][2], revision=1, by="node-a"), early], None, lambda o, a, n: o == [[], "withdrawn"] and not n, None
        early = self.fresh_link(scope, t, rng.choice(WORDS), h, S.stories[0]["source"])
        yield "withdraw_first", scope, [dict(op="revoke_root", scope=scope, root=early["root"], by="node-a"), early], None, lambda o, a, n: o == [None, "revoked"] and not n, None
        up = self.fresh_link(scope, h, rng.choice(WORDS), t, S.stories[0]["source"])
        descendant = dict(op="admit", key=["copy:relay", RELATION, sha(up["key"])[:32], 1], kind="observation", scope=scope, payload=up["payload"], provenance=dict(SAY, provider="relay"), state="supported", upstream=[up["key"]])
        yield "child_first", scope, [descendant, up], None, lambda o, a, n: o == ["unresolved", "imported"], None
        op = self.fresh_link(scope, t, rng.choice(WORDS), h, S.stories[0]["source"])
        yield "crash_before_commit", scope, [op], None, lambda o, a, n: o == ["imported"], "before"
        hit = next(h for h in (self.pick(s, "only") for s in [scope, *sorted(self.goals)]) if h)
        yield "crash_after_commit", hit[1]["scope"], [self.wd(hit[1])], hit[0], lambda o, a, n: hit[0] in n, "after"

    def fresh(self, each=24):
        """New questions that nobody watches, by the kind that arm A finds."""
        out, seen = {k: [] for k in ("direct", "multi_hop", "alternative", "unsupported")}, set()
        for _ in range(400000):
            scope = self.scopes[0].name if self.rng.random() < .5 else rng_choice(self.rng, self.scopes)
            g = tuple(self.rng.sample(self.rng.choice(self.names[scope].stories)["people"], 2))
            if g in seen or g in self.result[scope]:
                continue
            seen.add(g)
            r, cost, proofs = self.view[scope].ask(*g)
            least = [k for w, k in proofs if not any(j < k for _, j in proofs)]
            apart = any(not (a & b) for a in least for b in least)
            kind = {"missing": "unsupported", "conflict": None}.get(r["status"], "alternative" if apart else "direct" if cost == 1 else "multi_hop" if len(least) == 1 else None)
            if kind and len(out[kind]) < each:
                out[kind].append(dict(self.expect(self.view[scope], g), scope=scope))
            if all(len(x) == each for x in out.values()):
                return out
        raise SystemExit("not enough questions: " + str({k: len(v) for k, v in out.items()}))

    def boundary(self, batch):
        """A whole new replay of the log into an empty view, against the running one."""
        a = Replay(OWNER, AUTHORITY)
        for op in self.log:
            if not op.get("partition"):
                a.apply(op)
        out = {}
        for s in self.goals:
            v = a.scope_view(s)
            res = [[list(g), sha(v.ask(*g)[0])] for g in self.goals[s]]
            assert res == [[list(g), sha(r)] for g, r in self.result[s].items()] and v.rows() == self.view[s].rows()
            out[s] = dict(live=sha([v.rows(), v.roots()]), goals=sha(res), n=len(res), active=len(v.active), records=len(v.live))
        return dict(boundary=batch, scopes=out)


def rng_choice(rng, scopes):
    return rng.choice(scopes).name


def count(items):
    out = {}
    for x in items:
        out[x] = out.get(x, 0) + 1
    return out


def main(n, order, seed, folder):
    began, folder = time.time(), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    if (folder / "ready.json").exists():
        return print("ready already")
    m = Maker(n, order, seed)
    line = lambda h, x: h.write(json.dumps(x, separators=(",", ":")) + "\n")
    with open(folder / "base.jsonl", "w", encoding="utf-8", newline="\n") as h:
        for op in m.base:
            line(h, op)
    links = [op for op in m.base if op["op"] == "admit" and "head" in op["payload"]]
    claims = {(op["scope"], op["payload"]["head"], op["payload"]["relation"], op["payload"]["tail"]) for op in links}
    stories = [s for x in m.scopes for s in x.stories]
    facts = dict(direct_active=sum(len(v.active) for v in m.view.values()), records=len(m.a.by_key), live_records=sum(len(v.live) for v in m.view.values()), scopes=len(m.scopes), scope_sizes=sizes(n)[:2],
                 link_supports=len(links), unique_semantic_claims=len(claims), stories=len(stories), stories_with_a_new_shape=sum(not s["filler"] for s in stories), stories_generated_from_a_used_shape=sum(s["filler"] for s in stories),
                 links_marked_generated=sum(op["payload"]["filler"] for op in links), lessons=64 * len(m.scopes), distinct_rules=len(RULE), checks_and_books=34 * len(m.scopes),
                 goals=sum(map(len, m.goals.values())), goal_status=count(r["status"] for x in m.result.values() for r in x.values()))
    assert facts["direct_active"] == n, facts
    (folder / "goals.json").write_text(json.dumps({s: [[list(g), sha(m.result[s][g])] for g in gs] for s, gs in m.goals.items()}), encoding="utf-8")
    serial = 0
    with open(folder / "events.jsonl", "w", encoding="utf-8", newline="\n") as h:
        line(h, m.boundary(0))
        for batch in range(1, BATCHES + 1):
            plan = [c for c in PLAN if not c.startswith(("hub", "late"))]
            m.rng.shuffle(plan)
            calm = [c for c in plan if c in ("add_join", "duplicate", "correct")][:3]      # While the register book is gone few questions have an answer to lose.
            for c in calm:
                plan.remove(c)
            block = ["hub_down", *calm, "hub_up"] if batch < BATCHES else [*calm, "add_join", "hub_down"]      # The last hub loss is a permanent revocation.
            at = m.rng.randrange(4, 20) if batch < BATCHES else len(plan)
            plan[at:at] = block
            for late in ("late_same", "late_alias"):
                plan.insert(m.rng.randrange(24, len(plan) + 1), late)
            assert len(plan) == 30
            if batch == 1:
                plan.sort(key=lambda c: c.startswith("late"))
            for cls in plan:
                serial += 1
                line(h, dict(m.happen(cls, *m.make(cls, batch)), n=serial, batch=batch, probe=False))
            for k, (cls, scope, ops, target, check, how) in enumerate(m.probes(batch)):
                serial += 1
                if cls == "foreign_partition":           # Another owner may withdraw in its own partition. Nothing of this owner moves.
                    row = m.happen(cls, scope, [], target, lambda o, a, x: not x)
                    row.update(ops=ops, out=[[]])
                else:
                    row = m.happen(cls, scope, ops, target, check)
                line(h, dict(row, n=serial, batch=batch, probe=True, crash=how))
            line(h, m.boundary(batch))
            print("batch", batch, round(time.time() - began), "s", flush=True)
    (folder / "fresh.json").write_text(json.dumps(m.fresh()), encoding="utf-8")
    pool = [(s, g) for s in sorted(m.goals) for g in m.goals[s]]
    look = [m.rng.choice(pool) for _ in range(334 if order == 1 else 333)]
    (folder / "lookups.json").write_text(json.dumps([dict(scope=s, q=list(g), sha=sha(m.result[s][g])) for s, g in look]), encoding="utf-8")
    from hashlib import sha256
    (folder / "ready.json").write_text(json.dumps(dict(n=n, order=order, seed=seed, facts=facts, seconds=round(time.time() - began, 1),
                                                       files={f: sha256((folder / f).read_bytes()).hexdigest() for f in ("base.jsonl", "goals.json", "events.jsonl", "fresh.json", "lookups.json")}), indent=1), encoding="utf-8")
    print(json.dumps(facts))


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4])
