"""The only program that reads an outbox and writes an inbox. python -B courier.py SITES_FOLDER      It can open nothing but files directly in an inbox or outbox.
Order, repetition, delay and loss are decided by the evaluator's schedule; this program carries one file per command and counts its bytes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tripwire
SITES = os.path.abspath(sys.argv[1])
tripwire.install([SITES], only=("inbox", "outbox"))
import json, re
import packet
NAME = re.compile(r"[A-Za-z0-9.~_-]{1,80}")


def carry(source, name, target, kind="packet", **_):
    if not all(NAME.fullmatch(x) and x not in (".", "..") for x in (source, name, target)):
        raise ValueError("a bad name")
    with open(os.path.join(SITES, source, "outbox", name), encoding="utf-8") as h:
        text = h.read()
    try:
        x = json.loads(text)
        why = packet.summary_problem(x) if kind == "summary" else packet.problem(x)
    except ValueError:
        why = "not a record"
    if why:
        return dict(refused=why)
    new = f"{source}-{name}" if kind == "summary" else name
    path = os.path.join(SITES, target, "inbox", new)
    with open(path + ".part", "w", encoding="utf-8", newline="\n") as h:
        h.write(text)
    os.replace(path + ".part", path)
    return dict(name=new, bytes=len(text.encode()))


if __name__ == "__main__":
    say = lambda x: (sys.stdout.write(json.dumps(x) + "\n"), sys.stdout.flush())
    say(dict(ok=True, pid=os.getpid(), refused=0))
    for line in sys.stdin:
        x = json.loads(line)
        try:
            say(dict(ok=True, value=tripwire.tried(x["paths"], x["bases"]) if x["do"] == "probe" else carry(**x)))
        except Exception as e:
            say(dict(ok=False, error=type(e).__name__ + ": " + str(e)[:300]))
