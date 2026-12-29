"""python -B freeze.py lib            digests of the shared library, the store source and everything they import: lib/FROZEN.json
python -B freeze.py LANE           the lane's code, PLAN.md, config.json and feasibility.json on top of an unchanged library: LANE/FROZEN.json
python -B freeze.py lib|LANE check must pass at the start of every later step. scorer2.py (and test_scorer2.py) come from another author later; a lane freeze requires scorer2.py. CORRECTIONS.md may grow."""
from base import *
import reader


def modules():
    """Every Python file of the older kits, the study's package and the run copy that can be imported."""
    import disputes, fg, forecasts, gen, lock19, metrics19, oracle, readouts, readout_tools, routing, safety19, score19, tables, trace_nt3, trace_reader, tree19, mini_kin, bridge, diagnosis, pair19, policy, compare, coupling, recount19, seed_audit   # noqa: F401
    got = {Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
    return sorted(p for p in got if p.suffix == ".py" and ("ep1" in p.parts or "ERGT-NT3" in p.parts) and P01 not in p.parents)


def store():
    return fingerprint(P01 / "src/nx")


def lib_files():
    return [*sorted(LIB.glob("*.py")), *sorted((LIB / "run19").glob("*.py")), LIB / "ALLOCATION.json", *sorted((KIT / "tools").glob("*.py")), KIT / "MANIFEST.json", *modules(), NT3 / "data/nt3/template_pools.json", NT3 / "data/nt3/names.json", NT3 / "data/nt3/train.csv"]


NT3 = old.NT3
name = lambda p: str(p).replace("\\", "/")


def lib():
    import fg, read19
    files = {name(p): sha(p) for p in lib_files() if "scorer2" not in p.name}
    readers = {s: sha(Path(read19.HOME.format(s))) for s in reader.READERS}
    if readers != reader.READERS:
        raise SystemExit("A checkpoint differs from the registered one")
    engine = {k: v for k, v in fingerprint(fg.ENGINE / "src").items() if k.endswith(".py")}
    return dict(files=files, readers=readers, engine=dict(commit=fg.commit(), files=digest(engine)), store=dict(source="bd030f5", files=len(store()), tree=digest(store())), python=sys.version)


def lane(who):
    base = P01 / who
    must = [base / "PLAN.md", base / "config.json", base / "feasibility.json", LIB / "scorer2.py"]
    if missing := [p.name for p in must if not p.exists()]:
        raise SystemExit(f"Not ready to freeze: {missing}")
    return dict(lib=load(LIB / "FROZEN.json")["digest"], files={name(p): sha(p) for p in [*sorted((base / "code").rglob("*.py")), *must]})


def write(who):
    out, body = (LIB if who == "lib" else P01 / who) / "FROZEN.json", lib() if who == "lib" else (check("lib"), lane(who))[1]
    if out.exists():
        raise SystemExit("Frozen already")
    body = json.loads(json.dumps(body))
    save(out, dict(body, at=time.strftime("%Y-%m-%dT%H:%M:%S"), digest=digest(body)))
    print(who, "frozen", len(body["files"]), "files", digest(body))


def check(who, quiet=False):
    """Raises on any difference. A lane check includes the library check."""
    was = load((LIB if who == "lib" else P01 / who) / "FROZEN.json")
    if who != "lib":
        check("lib", True)
    now = json.loads(json.dumps(lib() if who == "lib" else lane(who)))
    if digest(now) != was["digest"]:
        changed = sorted(k for k in {*now["files"], *was["files"]} if now["files"].get(k) != was["files"].get(k)) + [k for k in now if k != "files" and now[k] != was[k]]
        raise SystemExit(f"Changed since the freeze of {who}: {changed}")
    if not quiet:
        print(who, "unchanged", was["digest"])
    return was


if __name__ == "__main__":
    (check if sys.argv[2:] == ["check"] else write)(sys.argv[1])
