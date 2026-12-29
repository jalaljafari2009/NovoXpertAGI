"""Test of e2e_composed.py with a stub reader and invented items. python -B test_composed.py STORE_FOLDER WORK      No model is started."""
import json, os, sys
from pathlib import Path
import e2e_composed as E
from e2e_reader import ENV_PYTHON
stores, work = sys.argv[1], Path(sys.argv[2]).resolve()
work.mkdir(parents=True, exist_ok=True)
(work / "ergt_reader.py").write_text('''import json, sys
q = json.load(sys.stdin); text = q["region"]["text"]; g = sorted(q["context"]["genders"])
w = ["KINWORD", "KINWORD"] if "x" in text else ["KINWORD", "KINWORD"]
reader = dict(family="ergt-nt3", version="ergt-nt3/stub", fingerprint="sha256:" + "0" * 64, tasks=["kinship_text"])
b = [dict(head=g[i], tail=g[i + 1], relation=w[i], span=[0, len(text)]) for i in (0, 1)]
print(json.dumps(dict(schema="novoxpert.reader.response/1", status="proposed", reason="stub", reader=reader, reading=dict(source=q["region"]["source"], bindings=b, alternatives=[], unresolved=[]))))
''')
os.environ.update({E.ENV: str(work), ENV_PYTHON: sys.executable})
items = [dict(id=str(k), text="[A] [B] [C]" + " y" * k + " x" * (k == 1), genders=dict(A="male", B="male", C="male"), question=["A", "C"]) for k in range(3)]
plan = dict(rules=[["KINWORD", "KINWORD", "KINWORD"], ["KINWORD", "KINWORD", "KINWORD"]], withdrawn=["KINWORD", "KINWORD"], expected=[["answered", "KINWORD"], ["answered", "KINWORD"], ["answered", "KINWORD"]], expected_after=[["missing", None], ["answered", "KINWORD"], ["missing", None]])


def go():
    out = work / "rows.jsonl"
    out.unlink(missing_ok=True)
    E.run(items, plan, stores, out)
    return [json.loads(l) for l in open(out)]


R = go()
of = lambda k: [r for r in R if r["kind"] == k]
assert all(r["equal"] for r in R[1:-1]) and R[-1]["stores_equal"] and R[-1]["resting"] == [0, 2]
assert len(of("teach")) == 2 and len(of("confirm")) == 6 and all(r["as_expected"] and r["rules"] == 1 and r["hops"] == 2 for r in of("ask"))
assert all(r["as_expected"] for r in of("ask after the rule was withdrawn"))
print("after the check alone was withdrawn:", [r["status"] for r in of("ask after the check was withdrawn")], "records", R[-1]["records_added_by_teaching"], R[-1]["records_added_in_all"])
real = E.v3.handle                                                      # Planted: the withdrawal never reaches C.
E.v3.handle = lambda q, *a: real(dict(q, rule=["none", "none"]), *a) if q["op"] == "withdraw" and ".C." in q["world"] else real(q, *a)
R = go()
assert not of("rule withdrawn")[0]["equal"] and [r["equal"] for r in of("ask after the rule was withdrawn")] == [False, True, False] and not R[-1]["stores_equal"]
print("2 checks passed")
