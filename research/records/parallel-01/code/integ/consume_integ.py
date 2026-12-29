"""Everything the integration takes from the other lanes, checked by digest once. python -B consume_integ.py [strict]      strict: the Seed artifact must be there.
Code of a lane must equal that lane's FROZEN.json. A ready record is checked by lib/ready.py. Digests go to consumed.jsonl, the state to consume.json."""
from common_integ import *
import ready
USED = {"coll": ("lane.py", "node.py", "packet.py", "courier.py", "procs.py", "tripwire.py", "reference.py"), "v110": ("durable.py", "lane110.py", "steps_v110.py", "ask_v110.py"), "seed": ("lane.py", "build_seed.py", "load_seed.py", "ask_seed.py", "patience.py")}


def artifact(zip_, record):
    """Unpack a copy, let Seed's loader verify the manifest and open a copy of the store in a fresh process."""
    from zipfile import ZipFile
    box = INTEG / "tmp/seed-artifact"
    shutil.rmtree(box, ignore_errors=True)
    with ZipFile(zip_) as z:
        if any(Path(n).is_absolute() or ".." in Path(n).parts for n in z.namelist()):
            raise SystemExit("A bad name in the archive")
        z.extractall(box)
    folder, = [p.parent for p in box.glob("*/MANIFEST.json")]
    x = descendant(SEED / "load_seed.py", folder, NX)
    shutil.rmtree(box)
    return dict(state="verified", name=x["name"], classification=x["classification"], rules=len(x["rules"]), supported=sum(r["state"] == "supported" for r in x["rules"].values()))


def main(strict=False):
    out = {}
    for who, files in USED.items():
        frozen = load(P01 / who / "FROZEN.json")
        by = {Path(k).name: v for k, v in frozen["files"].items() if f"/{who}/code/" in k.replace("\\", "/")}
        for f in files:
            consumed(f"{who} code", P01 / who / "code" / f, by[f], frozen=frozen["digest"])
        out[who] = dict(state="equal to its freeze", digest=frozen["digest"], files=len(files))
    consumed("allocation", LIB / "ALLOCATION.json")
    records = {}
    for r in sorted((P01 / "incoming/integ").glob("*.ready.json")):
        payload = ready.verify(r)
        consumed("ready record", r)
        consumed("handed over", payload, load(r)["sha256"])
        records[load(r)["artifact"]] = payload
    zips = {k: p for k, p in records.items() if k.startswith("seed-v1")}
    out["seed artifact"] = artifact(next(iter(zips.values())), None) if zips else dict(state="missing", waits_for="incoming/integ/seed.seed-v1.zip and its .ready.json")
    if strict and not zips:
        raise SystemExit("The Seed artifact has not arrived")
    save(INTEG / "consume.json", out)
    print(json.dumps(out))


if __name__ == "__main__":
    bind("p01/integ/consume", INTEG)
    main(sys.argv[1:] == ["strict"])
