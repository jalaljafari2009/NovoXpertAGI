"""Names, folders, sources and small helpers of the integrated milestone (run integ-01). Import first.
A source is where a run gets its stories: `main` (the integration panel), `dev-0`..`dev-5` (blocks of the opened Seed development panel) or `fixture` (hand-built, never a result).
Collective's `lane` module is the binding; Seed's module of the same name must never be loaded in this process (export_seed.py is a process of its own)."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
CODE = Path(__file__).resolve().parent
INTEG, P01 = CODE.parent, CODE.parent.parent
COLL, V110, SEED, SCALE = P01 / "coll/code", P01 / "v110/code", P01 / "seed/code", P01 / "scale"
for _p in (str(P01 / "lib"), str(COLL), str(CODE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from lane import *                                                        # Collective's names over lib/base.py; nothing is bound yet
import lane as _lane
if Path(_lane.__file__).resolve() != (COLL / "lane.py").resolve():
    raise SystemExit("Another lane module was loaded")
import os, shutil, subprocess
import procs
CODE = Path(__file__).resolve().parent                                   # `lane` brings its own CODE and LANE
LANE = INTEG

RUN = "integ-01"
SCOPE = "kinship_text/p01-integ"
PANEL, SEALED = INTEG / "main", INTEG / "sealed/main"
CONTROLLER, ARMS_ = "pair", ("pair", "split", "first")                    # the chain follows `pair`; the other two are comparators with their own calls
SITE_OF_POOL = ("A", "B")                                                 # pool 1 (even positions of episode 0) lives at A, pool 2 (odd) at B, episode 1 at C, D has no donor
RUNGS = ("1000-1", "10000-1")
CLOCK = dict(cold=3, withdrawal=4)
ENV = {x: os.environ[x] for x in ("PATH", "SYSTEMROOT", "WINDIR") if x in os.environ} | dict(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", TEMP=str(INTEG / "tmp"), TMP=str(INTEG / "tmp"))


def begin_(mode):
    """Bind the salt of one mode. Everything on the real panel first proves that nothing frozen has changed."""
    if mode == "main":
        import freeze
        bind("p01/integ", INTEG)
        freeze.check("integ", True)
    elif mode == "fixture" or mode.startswith("dev-"):
        bind("p01/integ/" + mode.split("-")[0], INTEG)
    else:
        raise SystemExit("Unknown mode " + mode)
    return source(mode)


class Source:
    """One block of two episodes: ep (two rows with episode, twin, pair, domains, order), siblings {episode: ids}, stories(uid) -> (links, question, sexes), reg {uid: family}, margin(uid) -> {link: margin}."""
    kind = "main"

    def __init__(self, folder, block):
        self.folder = Path(folder)
        eps = load(self.folder / "episodes.json")
        twin = sorted({e["twin"] for e in eps})[block]
        self.ep = [e for e in eps if e["twin"] == twin]
        self._stories, self.reg, self._panel = view_of(self.folder, ROUTE), load(self.folder / "registry.json"), None
        self.siblings = {e["episode"]: sorted(x["id"] for x in load(self.folder / "siblings.json") if x["episode"] == e["episode"]) for e in self.ep}
        self.outside = [str(self.folder / "items.json"), str(self.folder / "registry.json")]

    def stories(self, u):
        return self._stories(u)

    def margin(self, u):
        if self._panel is None:
            self._panel = {r["id"]: {tuple(e): m for e, m in zip(r["edges"], r["margins"])} for r in rows(self.folder / f"panel-{READER}.jsonl")}
        return self._panel[u]

    def references(self):
        """Evaluator only, on the integration panel: (reply(uid), gold(uid)). It opens this lane's own sealed folder and is called after a lock."""
        import oracle
        o, g = oracle.Oracle(SEALED, self.folder), load(SEALED / "gold.json")["stories"]
        return o.raw_reply, lambda u: g[u]["answer"]


class Dev(Source):
    """Development: replies and references come from the files that the Seed lane scored and opened, never from a sealed folder."""
    kind = "development"

    def references(self):
        said = {r["uid"]: r["reply"] for r in rows(self.folder / f"receipts-{ROUTE}.jsonl") if r["arm"] == "all24"}
        gold = {r["case"]: r["gold"] for r in rows(self.folder / f"paired-{ROUTE}-pair-minus-no_lesson.jsonl")}
        return said.__getitem__, gold.__getitem__


def source(mode):
    if mode == "main":
        s = Source(PANEL, 0)
    elif mode == "fixture":
        from fixture_integ import Fixture
        s = Fixture()
    else:
        s = Dev(P01 / "seed/dev", int(mode.split("-")[1]))
    a, b = s.ep
    if a["pair"] != b["pair"] or a["domains"] != b["domains"]:
        raise SystemExit("The two episodes do not share a slot pair")
    fam = [s.reg[u] for e in s.ep for u in (*e["order"], *s.siblings[e["episode"]])]
    if len(set(fam)) != len(fam):
        raise SystemExit("A family appears twice")
    return s


def out_of(mode, base=None):
    d = Path(base) if base else INTEG / "out" / mode
    d.mkdir(parents=True, exist_ok=True)
    return d


def lock(path, body):
    """A body with its digest, written once."""
    path = Path(path)
    if path.exists():
        raise SystemExit("Written already: " + path.name)
    body = json.loads(json.dumps(body))
    part = path.with_name(path.name + ".part")
    save(part, dict(body=body, digest=digest(body)))
    part.replace(path)
    return body


def opened(path):
    if not Path(path).exists():
        raise SystemExit("There is no " + Path(path).name)
    x = load(path)
    if digest(x["body"]) != x["digest"]:
        raise SystemExit("Changed after it was written: " + Path(path).name)
    return x["body"]


def descendant(script, *args, cwd=None, fails=False):
    """One fresh process. Its last line is JSON. fails=True gives the finished process instead."""
    p = subprocess.run([sys.executable, "-B", str(script), *map(str, args)], stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", env=ENV, cwd=cwd)
    if fails:
        return p
    if p.returncode:
        raise SystemExit(f"{Path(script).name} failed\n" + p.stderr[-3000:])
    return json.loads(p.stdout.splitlines()[-1])


def predictions(desk):
    return {u: policy.Prediction(p[0], p[1], tuple(p[2]), tuple(map(frozenset, p[3]))) for u, p in desk["standard"].items()}


def resolve(W, P, asked):
    """The kit's gate, one verification origin. Corroborated must stay empty."""
    z = policy.resolve(W, [policy.Receipt(P[u], t, "simulated-teacher", frozenset(ANCESTRY)) for u, t in asked])
    if z["corroborated"]:
        raise SystemExit("One verification origin cannot corroborate")
    g = gate(W, [(Donor(u, P[u].root, P[u].terms, P[u].traces), t) for u, t in asked if t is not None])
    if g[0] != z["candidate"] or set(g[2]) != set(z["alive"]):
        raise SystemExit("The two gates disagree")
    return z


def answers_of(src, ids, rules, pair):
    """The native solver on the read links under the partial table plus these rules."""
    T = L.table(tuple(pair), {int(j): v for j, v in rules.items()})
    return {u: L.solve(src.stories(u)[0], src.stories(u)[1], T)["answer"] for u in ids}


def proof(src, u, rules, pair):
    """What the answer rests on: links and hidden slots of all cheapest proofs, their number, rival labels, the link with the lowest reader margin."""
    e, q, _ = src.stories(u)
    tr = L.look(e, q, L.table(tuple(pair), {int(j): v for j, v in rules.items()}))
    links = sorted(set().union(*(tr.leaves(r) for r in tr.roots))) if tr.roots else []
    seen, stack, keys_ = set(), list(tr.roots), set()
    while stack:
        n = stack.pop()
        if n not in seen:
            seen.add(n)
            for i, j in tr.parents[n] if tr.costs[n] > 1 else ():
                keys_.add((L.words[i[2]][0], L.words[j[2]][0]))
                stack += [i, j]
    m = src.margin(u)
    weak = min(links, key=lambda x: (m[tuple(x)], x)) if links else None
    return dict(answer=tr.outcome["answer"], status=tr.outcome["status"], cost=tr.outcome["cost"], links=[list(x) for x in links], hidden_slots=[j for j, s in enumerate(pair) if keys_ & set(L.slots[s])],
                least_cost_labels=sorted(r[2] for r in tr.roots), rivals=[[c[2], tr.costs[c]] for c in tr.contenders if c not in tr.roots], weakest_link=weak and list(weak), weakest_margin=weak and m[tuple(weak)])


def consumed(what, path, want=None, **more):
    """Digest of one artifact, once per path. A changed payload is refused."""
    path, book = Path(path), INTEG / "consumed.jsonl"
    name, now = path.resolve().relative_to(P01).as_posix(), sha(path)
    if want is not None and now != want:
        raise SystemExit("Changed payload: " + name)
    old = next((r for r in rows(book) if r["file"] == name), None) if book.exists() else None
    if old and old["sha256"] != now:
        raise SystemExit("Changed since it was first consumed: " + name)
    if not old:
        with open(book, "a", encoding="utf-8", newline="\n") as h:
            h.write(json.dumps(dict(what=what, file=name, sha256=now, bytes=path.stat().st_size, at=time.strftime("%Y-%m-%dT%H:%M:%S"), **more)) + "\n")
    return now
