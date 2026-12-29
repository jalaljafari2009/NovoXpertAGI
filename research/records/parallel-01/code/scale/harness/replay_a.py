"""Arm A: the reference. Replays an operation log into an empty view, in memory.

Written from the documented rules of the journal, separately from world.py, composition.py, v3.py and index.py. It imports
none of them. It keeps only primary facts (records, floors, revoked origins, origins of records) and has no incremental view:
``scope_view`` always derives the live state of a scope from all its records.
"""
import hashlib, json


def text(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha(v):
    return hashlib.sha256(text(v).encode()).hexdigest()


class Replay:
    def __init__(self, owner, authority):
        self.owner, self.authority = owner, authority
        self.records = {}               # scope -> lineage -> [record]
        self.by_key = {}
        self.floors = {}                # (origin, lineage) -> revision
        self.revoked = set()            # (scope, root)
        self.doubted = set()            # keys that met other content
        self.waiting = []

    # The log -----------------------------------------------------------------------------------
    def allowed(self, op):
        """Only the registered holder of a source may take it back. Evidence itself needs no permission."""
        if op["op"] == "admit" or op["op"] == "promote":
            return True
        name = op["root"].split(":")[0] if op["op"] == "revoke_root" else op["origin"]
        return self.authority.get(name) == op["by"]

    def apply(self, op):
        if not self.allowed(op):
            return "refused"
        return getattr(self, "_" + op["op"])(op)

    def _admit(self, op, settle=True):
        store, schema, name, rev = op["key"]
        line, key, scope = store + "/" + name, text([self.owner, store, schema, name, rev]), op["scope"]
        if rev <= self.floors.get((store, line), -1):
            return "withdrawn"
        old = self.by_key.get(key)
        if old is not None and text(old["payload"]) != text(op["payload"]):
            self.doubted.add(key)
            return "conflict"
        given = [k for k in ("root", "upstream", "clauses") if op.get(k)]
        sets = None
        if given:
            sets = self._origins(op, given[0])
            if sets is None:
                if given[0] != "root" and op not in self.waiting:
                    self.waiting.append(op)
                return "unresolved"
        if old is None:
            old = dict(key=key, store=store, line=line, rev=rev, kind=op["kind"], state=op["state"], payload=op["payload"], sets=None, quorum=1, content=None, original=False)
            self.records.setdefault(scope, {}).setdefault(line, []).append(old)
            self.by_key[key] = old
            old["scope"] = scope
            out = "imported"
        else:
            out = "already_seen"
        if given and old["sets"] is None:
            up = [self.by_key[text([self.owner, *k])] for k in op.get("upstream", ())]
            old["sets"], old["original"] = sets, given[0] == "root"
            old["quorum"] = max([op.get("quorum", 1), *(u["quorum"] for u in up)])
            old["content"] = sha(op["content"]) if op.get("content") is not None else up[0]["content"] if len(up) == 1 else sha(op["payload"]) if op["kind"] == "observation" else None
        if given and op["kind"] == "observation" and any((scope, r) in self.revoked for s in old["sets"] for r in s):
            out = "revoked"
        if settle and given and out in ("imported", "revoked"):
            again = True
            while again:
                again = False
                for w in list(self.waiting):
                    if w["scope"] == scope and self._admit(w, False) != "unresolved":
                        self.waiting.remove(w)
                        again = True
        return out

    def _origins(self, op, how):
        if how == "root":
            return [frozenset([op["root"]])]
        if how == "upstream":
            sets = {frozenset()}
            for k in op["upstream"]:
                u = self.by_key.get(text([self.owner, *k]))
                if u is None or u["sets"] is None or u["scope"] != op["scope"]:
                    return None
                sets = {a | b for a in sets for b in u["sets"]}
            return sorted(sets, key=sorted)
        shown = self._shown(op["scope"], {r for c in op["clauses"] for r in c})
        return [frozenset(c) for c in op["clauses"]] if all(r in shown for c in op["clauses"] for r in c) else None

    def _withdraw(self, op, source=True):
        origin, line, rev = op["origin"], op["lineage"], op["revision"]
        hit = [(s, r) for s, lines in self.records.items() for r in lines.get(line, ()) if r["store"] == origin and r["rev"] <= rev]
        if source:
            self.revoked |= {(s, min(r["sets"][0])) for s, r in hit if r["original"]}
        if self.floors.get((origin, line), -1) >= rev:
            return []
        self.floors[origin, line] = rev
        return sorted(r["key"] for _, r in hit)

    def _remove_alias(self, op):
        return self._withdraw(op, False)

    def _revoke_root(self, op):
        self.revoked.add((op["scope"], op["root"]))
        return None

    def _promote(self, op):
        self.by_key[text([self.owner, *op["key"]])]["state"] = "supported"
        return None

    # The live state of one scope, always from all records ------------------------------------------
    def _shown(self, scope, only=None):
        """{origin: contents} of the newest single-origin observation of every lineage."""
        out = {}
        for line, rows in self.records.get(scope, {}).items():
            top = None
            for r in rows:
                if r["kind"] == "observation" and r["sets"] and r["rev"] > self.floors.get((r["store"], line), -1) and (top is None or r["rev"] > top["rev"]):
                    top = r
            if top and len(top["sets"]) == 1 and len(top["sets"][0]) == 1:
                root, = top["sets"][0]
                if only is None or root in only:
                    out.setdefault(root, set()).add(top["content"])
        return out

    def scope_view(self, scope):
        shown = self._shown(scope)
        gone = {r for s, r in self.revoked if s == scope}
        active = {r for r, c in shown.items() if len(c) == 1} - gone
        torn = {r for r, c in shown.items() if len(c) > 1} - gone
        live = []
        for line, rows in self.records.get(scope, {}).items():
            rows = [r for r in rows if r["rev"] > self.floors.get((r["store"], line), -1)]
            if not rows:
                continue
            r = max(rows, key=lambda r: r["rev"])
            state = "disputed" if r["key"] in self.doubted else r["state"]
            if r["sets"]:
                if not any(len(c) >= r["quorum"] and c <= active for c in r["sets"]):
                    if r["kind"] != "observation" or not any(c <= active | torn for c in r["sets"]):
                        continue
                    state = "disputed"
            live.append((line, r, state))
        live.sort(key=lambda x: x[0])
        return View(live, active, torn, gone)


class View:
    def __init__(self, live, active, torn, gone):
        self.live, self.active, self.torn, self.gone = live, active, torn, gone
        self.at, self.out, self.rule, self.seen_by, self.story = {}, {}, {}, {}, {}
        for line, r, state in live:
            p = r["payload"]
            self.at[r["key"]] = (r, state)
            if "head" in p and r["kind"] in ("observation", "prediction"):
                self.story.setdefault(p["source"], []).append((r, (p["head"], p["relation"], p["tail"])))
                if state == "supported" and not p["contested"]:
                    self.out.setdefault(p["head"], []).append((p["relation"], p["tail"], r["key"], p["source"]))
            if r["kind"] == "lesson" and state == "supported" and "compose" in p:
                self.rule.setdefault(tuple(p["compose"]), {})[p["result"]] = r["key"]
            if r["kind"] == "observation" and "confirmed" in p:
                self.seen_by.setdefault(p["confirmed"], set()).add(p["confirmed_by"])
        for v in self.out.values():
            v.sort()

    def rows(self):
        return [[r["key"], state] for _, r, state in self.live]

    def roots(self):
        return dict(active=sorted(self.active), disputed=sorted(self.torn), revoked=sorted(self.gone))

    def proofs(self, start, goal, source=None):
        """Every derivation in the fixed order of the search: ([(relation, records)], pairs without a rule)."""
        found, holes, stack = [], set(), [((), (start,))]
        while stack:
            path, people = stack.pop()
            if people[-1] == goal and path:
                found += self._trees([(p[0], p[2]) for p in path], holes)
                continue
            if len(path) == 4:
                continue
            for link in reversed(self.out.get(people[-1], ())):
                if link[1] not in people and source in (None, link[3]):
                    stack.append((path + (link,), people + (link[1],)))
        return found, holes

    def _trees(self, links, holes):
        """All bracketings bottom-up by length. Order: first cut, then left, then right, then rule."""
        n, cell = len(links), {}
        for i, (word, key) in enumerate(links):
            cell[i, i + 1] = [(word, frozenset([key]))]
        for size in range(2, n + 1):
            for i in range(n - size + 1):
                here = cell[i, i + size] = []
                for cut in range(i + 1, i + size):
                    for a, ka in cell[i, cut]:
                        for b, kb in cell[cut, i + size]:
                            if (a, b) not in self.rule:
                                holes.add((a, b))
                            here += [(word, ka | kb | {key}) for word, key in self.rule.get((a, b), {}).items()]
        return cell[0, n]

    def ask(self, start, goal, source=None):
        """(the full result of an ask request, its cheapest cost, the set of all proofs)."""
        found, holes = self.proofs(start, goal, source)
        words = {}
        for word, keys in found:
            words.setdefault(word, keys)
        status = "missing" if not words else "answered" if len(words) == 1 else "conflict"
        used = sorted(set().union(*words.values())) if words else []
        out = dict(basis="supported records", status=status, relation=next(iter(words)) if status == "answered" else None,
                   missing=[] if words else [list(h) for h in sorted(holes)], ok=True, question=[start, goal], source=source, facts=[], rules=[])
        facts = [self.at[k] for k in used if "head" in self.at[k][0]["payload"]]
        for r, state in facts:
            p = r["payload"]
            out["facts"].append(dict(relation=[p["head"], p["relation"], p["tail"]], source=p["source"], reader=r["store"], record=json.loads(r["key"])[3], state=state, confirmed_by=sorted(self.seen_by.get(r["key"], ()))))
        for k in used:
            p = self.at[k][0]["payload"]
            if "compose" not in p:
                continue
            label = next((c for c in (self.at[d][0]["payload"] for d in p["depends_on"] if d in self.at) if c.get("schema") == "novoxpert.taught-rule/1"), {})
            story, how = label.get("story"), "general_reference" if label.get("reference") else "unlabelled"
            if story is not None:
                own = {t for _, t in self.story.get(story, ())}
                mine = any(r["payload"]["source"] == story or (r["payload"]["head"], r["payload"]["relation"], r["payload"]["tail"]) in own for r, _ in facts)
                how = "supplied_for_this_story" if mine else "reused_from_another_story"
            out["rules"].append(dict(rule=[*p["compose"], p["result"]], taught_by=label.get("taught_by"), story=story, reference=label.get("reference"), use=how))
        proofs = {(w, k) for w, k in found}
        return out, min((len(k) for _, k in proofs), default=None), proofs


def proof_digest(proofs):
    """All derivations as [relation, sorted records], minimal ones only (no other proof of the same answer inside), and the cheapest cost per answer."""
    least = [(w, k) for w, k in proofs if not any(v == w and j < k for v, j in proofs)]
    cost = {}
    for w, k in least:
        cost[w] = min(len(k), cost.get(w, 99))
    return sha([sorted([w, sorted(k)] for w, k in least), sorted(cost.items())])
