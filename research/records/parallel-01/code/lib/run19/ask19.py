"""One job, one fresh process, guarded from its first line. python -B ask19.py UNIT_FOLDER
The folder holds job.json (words, inverses, the partial table without the two hidden slots, names of the hidden keys, read links of this episode's cases) and world.sqlite3.
Everything else, the network and other programs are refused and counted. No teacher, reference, model, lock, forecast or full table is inside or in reach."""
import sys, os
sys.dont_write_bytecode = True
FOLDER = os.path.abspath(sys.argv[1])
HERE = os.path.dirname(os.path.abspath(__file__))
PATHS = ["<local>", "<local>", "<local>", "<local>", "<local>"]
STORE = "<local>"
low = lambda p: os.path.normcase(os.path.abspath(os.fsdecode(p)))
DATA, BASE = low(os.path.join(FOLDER, "job.json")), low(os.path.join(FOLDER, "world.sqlite3"))
LIBRARY = tuple(low(p) + os.sep for p in {sys.prefix, sys.base_prefix, sys.exec_prefix})
CODE = tuple(low(p) + os.sep for p in [HERE, STORE, *PATHS])
refused = []


def guard(event, args):
    bad = event.startswith(("socket.", "subprocess.", "os.system", "os.exec", "os.spawn", "os.posix_spawn", "os.startfile", "ctypes.dlopen", "urllib."))
    if event in ("open", "sqlite3.connect") and args and not isinstance(args[0], int):
        p = low(os.fsdecode(args[0]))
        bad = p != BASE if event == "sqlite3.connect" else not (p == DATA or p.startswith(LIBRARY) or p.startswith(CODE) and p.endswith((".py", ".pyc")))
    if bad:
        refused.append(event)
        raise PermissionError("not permitted while asking")


sys.addaudithook(guard)
sys.path[:0] = [HERE, *PATHS]
import json
from core17 import Lang, settle
from disputes import OWNER, basis, open_world, served
from readouts import Solver, Story
import mini_kin
at_start = len(refused)
job = json.loads(open(DATA, encoding="utf-8").read())
attempts = [lambda p=p: open(p) for p in job["probes"]] + [lambda: __import__("sqlite3").connect(job["decoy"]), lambda: __import__("socket").socket(), lambda: __import__("subprocess").run([sys.executable, "-V"])]
stopped = 0
for f in attempts:
    try:
        f()
    except PermissionError:
        stopped += 1
refused.clear()
V = job["language"]
WORDS = {w: tuple(x) for w, x in V["words"].items()}
WORD_OF = {x: w for w, x in WORDS.items()}
L = Lang(WORDS, V["inverse"], WORD_OF, {}, [[tuple(k.split("+")) for k in s] for s in V["slots"]], mini_kin.make(WORDS, WORD_OF))
rest = {tuple(k.split("+")): v for k, v in job["partial"].items()}
hidden = {k for s in job["pair"] for k in L.slots[s]}
visible_hidden = sorted(map(str, hidden & set(rest)))
SCOPE, OTHER = "kinship_text/brain019", "kinship_text/brain019-other"
with open_world(BASE, STORE) as w:
    s, other, now = served(w, SCOPE, job, True), served(w, OTHER, job, True), basis(w, SCOPE)
    arms = next((r["payload"] for r in w.project(OWNER, SCOPE)["records"] if r["origin"] == "arms" and r["payload"]["basis"] == now), None)
solvers = {u: (Solver(L, Story(None, None, tuple(x["query"]), None, None, None, None), tuple(job["pair"]), rest), frozenset(tuple(e) for e in x["edges"])) for u, x in job["cases"].items()}
text = lambda r: ",".join(f"{j}={v}" for j, v in sorted((int(j), v) for j, v in r.items()))
kept = {}


def answers(rules):
    if rules not in kept:
        r = {int(x.split("=")[0]): x.split("=")[1] for x in rules.split(",") if x}
        kept[rules] = {u: f(g, r)["answer"] for u, (f, g) in solvers.items()}
    return kept[rules]


served_by = dict(arms["arms"]) if arms else {}
branches = [answers(text(b)) for b in s["committed_branches"]]
for r in served_by.values():
    answers(r)
print(json.dumps(dict(experimental=text(s["experimental"]), stale=s["stale"], other=text(other["experimental"]), arms=served_by, status=arms and arms["status"], durable=arms and arms.get("durable"), answers={**kept, text(s["experimental"]): answers(text(s["experimental"]))},
                      consensus={u: settle([b[u] for b in branches]) for u in solvers}, probes=[stopped, len(attempts)], refused_during_import=at_start, attempts_while_answering=len(refused), what=refused[:5], hidden_keys_visible=visible_hidden, full_table_present=bool(L.rules), cases=len(solvers))))
