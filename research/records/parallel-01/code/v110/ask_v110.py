"""One job, one fresh guarded process: job.json (words, the partial table, read links and questions of the 48 targets) and world.sqlite3 alone. python -B ask_v110.py UNIT_FOLDER
Answers twice: from the experimental view (policy W, only while its record matches the live evidence) and from the protected lesson."""
import os, sys
CODE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(CODE)), "lib"))
import guarded
FOLDER = os.path.abspath(sys.argv[1])
DATA, BASE = os.path.join(FOLDER, "job.json"), os.path.join(FOLDER, "world.sqlite3")
guarded.install([DATA], BASE, code=[CODE])
import json
from core17 import Lang
from readouts import Solver, Story
import mini_kin
import steps_v110 as S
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
with S.D.open_world(BASE, guarded.NX) as w:
    arms = S.fresh_arms(w)
    view = {"experimental": "" if arms is None else arms.get("W", ""), "protected": ",".join(f"{j}={v}" for j, v in sorted(S.D.served(w, S.KEPT, job, True)["experimental"].items()))}
answers = {}
for name, text in view.items():
    rules = {int(x.split("=")[0]): x.split("=")[1] for x in text.split(",") if x}
    answers[name] = {u: Solver(L, Story(None, None, tuple(x["query"]), None, None, None, None), tuple(job["pair"]), rest)(frozenset(tuple(e) for e in x["edges"]), rules)["answer"] for u, x in job["cases"].items()}
print(json.dumps(dict(rules=view, stale=arms is None, answers=answers, probes=probes, refused_during_import=at_start, attempts_while_answering=len(guarded.refused), hidden_keys_visible=sorted(map(str, hidden & set(rest))), full_table_present=bool(L.rules))))
