"""The 52 development jobs of 01.9 through every step of run19/store19.py, once on the store of 01.9 and once on P01/src/nx. All outputs must be equal. Works only on copies.
python -B test_store_equal.py            starts both sides and compares
python -B test_store_equal.py side STORE OUT_FOLDER"""
import json, shutil, subprocess, sys
sys.dont_write_bytecode = True
from pathlib import Path
LIB = Path(__file__).resolve().parent
JOBS, TMP = Path("<local>"), LIB / "tmp/store-equal"
STORES = dict(old="<local>", new=str(LIB.parent / "src/nx").replace("\\", "/"))


def side(store, out):
    sys.path.insert(0, str(LIB / "run19"))
    import store19 as S
    S.STORE = store
    out, jobs = Path(out), json.loads(JOBS.read_text(encoding="utf-8"))
    out.mkdir(parents=True)
    result = {}
    for n, j in jobs.items():
        p, r = out / (n + ".sqlite3"), {}
        for step in ("learn", "challenge", "regate", "alone", "rebuild", "withdraw", "rebuild_withdrawn", "restore"):
            r[step] = getattr(S, step)(p, j)
            with S.open_world(p, store) as w:
                r[step + ", served"] = [S.served(w, c, j, how) for c in (S.SCOPE, S.OTHER) for how in (True, False)]
        result[n] = r
    import core.orchestration.world as m
    print(json.dumps(dict(loaded=m.__file__.replace("\\", "/"), jobs=result)))


def main():
    shutil.rmtree(TMP, ignore_errors=True)
    got = {}
    for k, s in STORES.items():
        p = subprocess.run([sys.executable, "-B", __file__, "side", s, str(TMP / k)], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if p.returncode:
            raise SystemExit(p.stderr[-2000:])
        got[k] = json.loads(p.stdout.splitlines()[-1])
        if not got[k]["loaded"].lower().startswith(s.lower()):
            raise SystemExit("Another store was loaded")
    a, b = got["old"]["jobs"], got["new"]["jobs"]
    cells = [(n, s) for n in a for s in a[n]]
    diff = [c for c in cells if a[c[0]][c[1]] != b[c[0]][c[1]]]
    out = dict(jobs=len(a), same_jobs=set(a) == set(b), outputs=len(cells), different=len(diff), served_different=sum("served" in s for _, s in diff), examples=diff[:5])
    (LIB / "STORE-EQUAL.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps(out))


if __name__ == "__main__":
    side(*sys.argv[2:]) if sys.argv[1:2] == ["side"] else main()
