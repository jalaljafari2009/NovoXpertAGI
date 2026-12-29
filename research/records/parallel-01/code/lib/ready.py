"""Ready records between lanes: P01/incoming/<consumer>/. Written last, checked by the consumer once. A record is never a scientific approval."""
import hashlib, json, os, time
from pathlib import Path
P01 = Path(__file__).resolve().parent.parent
FIELDS = {"run", "lane", "artifact", "schema", "classification", "inputs_sha256", "file", "bytes", "sha256", "validated", "eligible_for_durable_writes", "at"}
CLASSES = ("synthetic-quarantine", "real-local-only")


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _put(path, data):
    part = path.with_name(path.name + ".part")
    with open(part, "wb") as h:
        h.write(data)
        h.flush()
        os.fsync(h.fileno())
    os.replace(part, path)


def publish(consumer, run, lane, artifact, file, inputs=(), classification="synthetic-quarantine", validated=False):
    """Copy the file into the consumer's folder, then write the record. Durable writes are never allowed here."""
    if classification not in CLASSES:
        raise ValueError("Unknown classification")
    box, file = P01 / "incoming" / consumer, Path(file)
    box.mkdir(parents=True, exist_ok=True)
    name = f"{lane}.{artifact}{file.suffix}"
    if (box / (name + ".ready.json")).exists():
        raise ValueError("Published already")
    _put(box / name, file.read_bytes())
    r = dict(run=run, lane=lane, artifact=artifact, schema=1, classification=classification, inputs_sha256=[_sha(p) for p in inputs], file=name, bytes=(box / name).stat().st_size, sha256=_sha(box / name), validated=bool(validated), eligible_for_durable_writes=False, at=time.strftime("%Y-%m-%dT%H:%M:%S"))
    _put(box / (name + ".ready.json"), json.dumps(r, indent=1, sort_keys=True).encode())
    return r


def verify(record, run=None):
    """The checked payload path, or ValueError."""
    record = Path(record)
    r = json.loads(record.read_text(encoding="utf-8"))
    if set(r) != FIELDS or r["schema"] != 1 or r["classification"] not in CLASSES or r["eligible_for_durable_writes"] is not False:
        raise ValueError("Unknown record")
    if run is not None and r["run"] != run:
        raise ValueError("Another run")
    p = record.parent / r["file"]
    if Path(r["file"]).name != r["file"] or not p.exists() or p.stat().st_size != r["bytes"] or _sha(p) != r["sha256"]:
        raise ValueError("Changed payload")
    return p
