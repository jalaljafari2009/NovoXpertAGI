"""One job, one fresh process, guarded from its first line. python -B ask.py UNIT_FOLDER
The folder holds job.json (words, inverses, the partial table without the hidden slots, read links and questions of the cases, the scope) and world.sqlite3. Copy of run19/ask19.py on the current store.
No teacher, reference, model, lock, forecast or full table is inside or in reach. Prints one JSON line."""
import guarded, os, sys
FOLDER = os.path.abspath(sys.argv[1])
DATA, BASE = os.path.join(FOLDER, "job.json"), os.path.join(FOLDER, "world.sqlite3")
guarded.install([DATA], BASE)
import json
from core17 import Lang
from disputes import basis, open_world, served
from readouts import Solver, Story
import mini_kin
at_start = len(guarded.refused)
job = json.loads(open(DATA, encoding="utf-8").read())
probes = guarded.tried(job["probes"], job["decoy"])
V = job["language"]
WORDS = {w: tuple(x) for w, x in V["words"].items()}
WORD_OF = {x: w for w, x in WORDS.items()}
L = Lang(WORDS, V["inverse"], WORD_OF, {}, [[tuple(k.split("+")) for k in s] for s in V["slots"]], mini_kin.make(WORDS, WORD_OF))
rest = {tuple(k.split("+")): v for k, v in job["partial"].items()}
hidden = {k for s in job["pair"] for k in L.slots[s]}
if not os.path.exists(BASE):
    raise SystemExit("There is no store")
with open_world(BASE, guarded.NX) as w:
    s, now = served(w, job["scope"], job, True), basis(w, job["scope"])
text = lambda r: ",".join(f"{j}={v}" for j, v in sorted((int(j), v) for j, v in r.items()))
rules = {int(j): v for j, v in s["experimental"].items()}
answers = {}
for u, x in job["cases"].items():
    answers[u] = Solver(L, Story(None, None, tuple(x["query"]), None, None, None, None), tuple(job["pair"]), rest)(frozenset(tuple(e) for e in x["edges"]), rules)["answer"]
print(json.dumps(dict(rules=text(rules), stale=s["stale"], basis=now, answers=answers, probes=probes, refused_during_import=at_start, attempts_while_answering=len(guarded.refused), what=guarded.refused[:5], hidden_keys_visible=sorted(map(str, hidden & set(rest))), full_table_present=bool(L.rules), cases=len(answers))))
