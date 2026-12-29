"""Take the shape of 1,100 published, de-identified native readings (relation labels, link positions, link margins).
No text and no name is in the source or in the output. python -B shapes.py DATA_FOLDER OUT"""
import gzip, hashlib, json, sys
from pathlib import Path
data, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = lambda f: [json.loads(l) for l in gzip.open(data / f, "rt", encoding="utf-8")]
files = ["brain-01.3/readings.jsonl.gz", "brain-01.2T/readings.jsonl.gz", "brain-01.2T/history-readings.jsonl.gz"]
asked = {r["story"]: [int(p[1:]) for p in r["question"]] for f in ("brain-01.3/stories.jsonl.gz", "brain-01.2T/stories.jsonl.gz") for r in rows(f)}
words = json.loads((data / "vocabulary-aliases.json").read_text(encoding="utf-8"))
stories = [dict(id=r["id"], links=r["edges"], margins=[round(m, 4) for m in r["margins"]], question=asked.get(r["id"])) for f in files for r in rows(f)]
stories.sort(key=lambda s: hashlib.sha256(("scale01/" + s["id"]).encode()).hexdigest())
of = {tuple(v): k for k, v in words["words"].items()}
rules = [[a, b, of[words["rules"][ta + "+" + tb], fb], ta + "+" + tb] for a, (ta, _) in sorted(words["words"].items()) for b, (tb, fb) in sorted(words["words"].items()) if ta + "+" + tb in words["rules"]]
pins = {f: hashlib.sha256((data / f).read_bytes()).hexdigest() for f in [*files, "vocabulary-aliases.json"]}
out.write_text(json.dumps(dict(source=pins, words=sorted(words["words"]), rules=rules, stories=stories), separators=(",", ":")), encoding="utf-8")
print(len(stories), "stories", sum(len(s["links"]) for s in stories), "links", len(rules), "rules")
