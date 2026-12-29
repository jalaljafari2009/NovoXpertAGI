"""Tests of e2e_reader.py with a stub reader and invented items. python -B test_e2e.py STORE_FOLDER WORK. No model is started."""
import json, os, sys
from pathlib import Path
import e2e_reader as E
stores, work = sys.argv[1], Path(sys.argv[2]).resolve()
work.mkdir(parents=True, exist_ok=True)
(work / "ergt_reader.py").write_text('''import json, sys
from pathlib import Path
here = Path(__file__).parent
q, plan = json.load(sys.stdin), json.loads((here / "plan.json").read_text())
n = int((here / "n").read_text()); (here / "n").write_text(str(n + 1))
how, ctx, text = plan[n % len(plan)], q["context"], q["region"]["text"]
a, b = ctx["question"]
if how == "crash": sys.exit(1)
reader = dict(family="ergt-nt3", version="ergt-nt3/stub", fingerprint="sha256:" + "0" * 64, tasks=["kinship_text"], profile=dict(requested="X", used="Y" if how == "fallback" else "X", reason="stub", fallback=how == "fallback", error_type=None, threads=1, closure_function=None, closure_calls=0, steps_executed=None))
out = dict(schema="novoxpert.reader.response/1", status="unsupported_task" if how == "refuse" else "proposed", reason="input_refused" if how == "refuse" else "stub", reader=reader)
if how != "refuse":
    out["reading"] = dict(source=q["region"]["source"], bindings=[dict(head=a, tail=b, relation="other" if how == "other" else "friend", span=[0, len(text)])], alternatives=[], unresolved=[])
print(json.dumps(out))
''')
items = [dict(id=f"i{k}", text=f"[P{k}] and [Q{k}] meet." + " x" * k, genders={f"P{k}": "male", f"Q{k}": "female"}, question=[f"P{k}", f"Q{k}"]) for k in range(5)]
(work / "items.json").write_text(json.dumps(items))
try:
    E.allowed(work)
    raise AssertionError("a foreign panel was accepted")
except SystemExit:
    pass
E.allowed = lambda p: Path(p) / "items.json"
os.environ.update({E.ENV: str(work), E.ENV_PYTHON: sys.executable})


def go(plan, prepare=None):
    (work / "plan.json").write_text(json.dumps(plan)), (work / "n").write_text("0")
    out = work / "rows.jsonl"
    out.unlink(missing_ok=True)
    if prepare:
        prepare(out)
    E.run(work, stores, out, 3)
    assert not any(s in out.read_text() for s in ("P0", "Q0", "meet", "friend")), "a name or text in the output"
    return [json.loads(l) for l in open(out)]


rows = go(["ok"])
assert all(r["equal"] and r["B"]["reader_calls"] == 1 and r["C"]["stored"] == 1 and r["B"]["store_ns"] > 0 for r in rows[1:-1]) and rows[-1]["stores_equal"] and len(rows) == 5
rows = go(["ok", "ok", "refuse", "refuse", "fallback", "fallback"])
assert [r["B"]["refused"] for r in rows[1:-1]] == [False, True, False] and rows[2]["B"]["reason"] == "input_refused" and rows[3]["C"]["fallback"] is True and rows[-1]["stores_equal"]
rows = go(["ok", "other", "ok", "ok", "ok", "crash"])                   # The reader says something else to one arm.
assert [r["equal"] for r in rows[1:-1]] == [False, True, False] and not rows[-1]["stores_equal"] and rows[3]["B"]["reason"] == "reader_failed"
rows = go(["ok"], lambda out: out.write_text('{"kind": "start"}\n'))    # An interrupted output is kept, the rung starts again.
assert len(rows) == 5 and list(work.glob("rows.jsonl.part-*"))
assert not list(work.glob("*.sqlite3"))
print("5 checks passed")
