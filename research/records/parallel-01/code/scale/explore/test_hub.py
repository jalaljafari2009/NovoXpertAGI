"""Planted faults in the deferred index: the checked run must stop at each. Also what the plain index does with a file that holds marks.
python -B test_hub.py WORK (small, built)"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
HERE, work = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
result = {}
for fault in (None, "forgotten mark", "mark ignored", "mark after the commit", "mark cleared without derivation", "mark dropped by a local change"):
    with tempfile.TemporaryDirectory(dir=HERE.parent / "runs") as t:
        env = {k: v for k, v in os.environ.items() if k != "DEFER_FAULT"}
        p = subprocess.run([sys.executable, "-B", str(HERE / "hub.py"), "checked", str(work), t + "/out", "3"], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=dict(env, **({"DEFER_FAULT": fault} if fault else {})))
        first = Path(t) / "out/first-difference.json"
        d = json.loads(first.read_text()) if first.exists() else {}
        result[fault or "no fault"] = dict(exit=p.returncode, what=d.get("what"), event=(d.get("context") or {}).get("n"), cls=(d.get("context") or {}).get("cls"), error=p.stderr[-300:] if p.returncode not in (0, 3) else None)
        print(fault, json.dumps(result[fault or "no fault"]), flush=True)
        assert p.returncode == (3 if fault else 0)

sys.path.insert(0, str(HERE.parent / "harness"))
from adapter import OWNER, _ask
from authority import AUTHORITY
from core.orchestration.index import IndexedWorld
from deferred import DeferredWorld
from adapter import Store
with tempfile.TemporaryDirectory(dir=HERE.parent / "runs") as t:
    f = t + "/x.sqlite3"
    shutil.copyfile(work / "base.sqlite3", f)
    plain = IndexedWorld(f, OWNER, _ask)                       # Open before the marks are written.
    s = Store(f, False, AUTHORITY)
    s.close()
    s.world, s.indexed = DeferredWorld(f, OWNER, _ask), True
    hub = next(e for e in map(json.loads, open(work / "events.jsonl")) if e.get("cls") == "hub_down")
    assert s.apply(hub["ops"][0]) and s.world.marks() > 25
    scope, q = hub["scope"], hub["changed"][0][0]
    n = plain.stats["reindex"]
    got = plain.ask(scope, {"question": q})
    assert plain.stats["reindex"] == n + 1 and got == _ask(plain, scope, {"question": q}), "a plain index served a marked answer"
    assert s.world.ask(scope, {"question": q}) == got and s.world.marks() == 0      # Rebuilt again on its own side: every answer derived.
    plain.close(), s.close()
result["plain index on a file with marks"] = "rebuilds before it answers"
(HERE / "fault-tests.json").write_text(json.dumps(result, indent=1))
print("all caught")
