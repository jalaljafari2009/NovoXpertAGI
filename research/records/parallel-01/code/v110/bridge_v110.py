"""Real-use bridge, small and never pooled with the kinship numbers. python -B bridge_v110.py
Two trusted invented programs of <local> (sources and rows only, read, nothing run there). A: the written contract, read by the credited parser and the syntax checker of src/nx, interpreted by core/orchestration/profile.py:dedup.
B: what the program does in its own process. Twelve cases: 2 programs x 2 scopes of the state (one call; kept across two calls) x 3 non-empty starting states. The starting state is put into the program's own set by a trace, the source is not edited.
Both sides start from the same source text: this is mechanism diversity, not two origins."""
import importlib.util, json, subprocess, sys
sys.dont_write_bytecode = True
from pathlib import Path
CODE = Path(__file__).resolve().parent
LANE, P01 = CODE.parent, CODE.parent.parent
sys.path.insert(0, str(P01 / "src/nx"))
from adapters.readers.keyed_filter import ParserReader, syntax_checker
from core.orchestration.profile import PROFILE, admit, dedup
from core.orchestration.reader import Region
spec = importlib.util.spec_from_file_location("fixtures_b", "<local>")
F = importlib.util.module_from_spec(spec)
spec.loader.exec_module(F)

RUN = """import json, sys
src, rows, start = json.loads(sys.stdin.read())
start = {tuple(k) if isinstance(k, list) else k for k in start}
g, done = {}, [False]
exec(compile(src, 'fx', 'exec'), g)
def trace(f, e, a):
    if f.f_code.co_filename == 'fx' and e == 'line' and not done[0]:
        s = next((v for v in f.f_locals.values() if isinstance(v, set)), None)
        if s is not None:
            s.update(start)
            done[0] = True
    return trace
out = []
for call in range(2):
    sys.settrace(trace)
    kept = g['process'](rows)
    sys.settrace(None)
    out.append([next(i for i, r in enumerate(rows) if r is o) for o in kept])
print(json.dumps(dict(calls=out, started=done[0])))
"""


def behaviour(source, rows, start):
    p = subprocess.run([sys.executable, "-I", "-B", "-c", RUN], input=json.dumps([source, rows, start]), capture_output=True, text=True, check=True, timeout=60)
    return json.loads(p.stdout)


def main():
    out = []
    for name in ("defect", "correct"):
        source, _, table = F.CASES[name]
        region = Region("fixture-" + name, source, PROFILE)
        event = admit(region, ParserReader().read(region), "parser", syntax_checker)
        fields = event.attrs.get("key_fields") or []
        keys = [tuple(r[f] for f in fields) for r in table]
        absent = tuple("absent" for _ in fields)
        starts = {"first key": [keys[0]], "every key": sorted(set(keys), key=str), "a key of no row": [absent]}
        for label, start in starts.items():
            plain = [k[0] if len(fields) == 1 else list(k) for k in start]
            seen = behaviour(source, table, plain)
            for scope in ("one call", "kept across calls"):
                state = {tuple(k) for k in start}
                said = dedup(event.attrs, table, state) if event.attrs.get("effect") else None
                if scope == "kept across calls" and said is not None:
                    said = dedup(event.attrs, table, state)                       # the second call under a state that lives on
                did = seen["calls"][0 if scope == "one call" else 1]
                out.append(dict(program=name, start=label, scope=scope, contract_status=event.status, declared_state_scope=event.attrs.get("state_scope"), contract=said, behaviour=did, started=seen["started"], agree=None if said is None else said == did,
                                explained=None if said is None or said == did else "scope: the program makes a new state in every call, the contract was read as if the state lived on" if scope != "one call" else "unexplained"))
    n = dict(cases=len(out), agree=sum(r["agree"] is True for r in out), differ=sum(r["agree"] is False for r in out), unknown=sum(r["agree"] is None for r in out), differ_in_scope_one_call=sum(r["agree"] is False and r["scope"] == "one call" for r in out), differ_across_calls=sum(r["agree"] is False and r["scope"] != "one call" for r in out))
    (LANE / "bridge").mkdir(exist_ok=True)
    (LANE / "bridge/bridge.json").write_text(json.dumps(dict(summary=n, rows=out), indent=1), encoding="utf-8")
    print(json.dumps(n))


if __name__ == "__main__":
    main()
