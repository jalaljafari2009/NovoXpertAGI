"""The comparison of run.py must stop on planted faults, and arm A must refuse what it should. python -B test_harness.py WORK (a small gen.py folder)"""
import json, os, shutil, subprocess, sys, tempfile
from hashlib import sha256
from pathlib import Path
from authority import AUTHORITY
from replay_a import Replay, View
HERE, work = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
result = {}


def run(name, folder=work, fault=None):
    with tempfile.TemporaryDirectory(dir=HERE.parent / "runs") as t:
        env = dict(os.environ, **({"SCALE_FAULT": fault} if fault else {}))
        p = subprocess.run([sys.executable, "-B", str(HERE / "run.py"), str(folder), t + "/out"], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env)
        first = Path(t) / "out" / "first-difference.json"
        what = json.loads(first.read_text()) if first.exists() else {}
        c = what.get("context")
        result[name] = dict(exit=p.returncode, what=what.get("what"), arm=what.get("arm"), event=c.get("n") if isinstance(c, dict) else None, cls=c.get("cls") if isinstance(c, dict) else None, error=p.stderr[-300:] if p.returncode not in (0, 3) else None)
        print(name, json.dumps(result[name]), flush=True)
        assert p.returncode == 3, name


def tampered(name, change):
    with tempfile.TemporaryDirectory(dir=HERE.parent / "runs") as t:
        t = Path(t) / "work"
        shutil.copytree(work, t)
        rows = [json.loads(l) for l in open(t / "events.jsonl", encoding="utf-8")]
        change(rows)
        (t / "events.jsonl").write_text("".join(json.dumps(r, separators=(",", ":")) + "\n" for r in rows), encoding="utf-8", newline="\n")
        ready = json.loads((t / "ready.json").read_text())
        ready["files"]["events.jsonl"] = sha256((t / "events.jsonl").read_bytes()).hexdigest()
        (t / "ready.json").write_text(json.dumps(ready))
        run(name, t)


def wrong_answer(rows):
    next(r for r in rows if r.get("sample"))["sample"][0]["sha"] = "0" * 64


def missing_change(rows):
    next(r for r in rows if r.get("changed"))["changed"].pop()


def wrong_cost(rows):
    next(r for r in rows if r.get("sample"))["sample"][-1]["proof_sha"] = "0" * 64


for fault in ("stale", "resurrected", "late copy", "missed join", "wrong tie"):
    run("planted in C: " + fault, fault=fault)
tampered("planted in the reference: wrong answer", wrong_answer)
tampered("planted in the reference: one changed question missing", missing_change)
tampered("planted in the reference: wrong proof set", wrong_cost)
(HERE.parent / "fault-tests.json").write_text(json.dumps(result, indent=1))
print("all planted faults stopped the comparison")
