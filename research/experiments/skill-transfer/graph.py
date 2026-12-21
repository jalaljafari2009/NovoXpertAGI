"""Open Skill Graph, a deliberately small offline reference implementation.

Use a separate, trusted local SQLite file per task context. Only exchange
reviewed packets. Treat cases as local test data, never as executable code.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import sqlite3
import sys
from contextlib import closing

DIGITS = str.maketrans("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669", "01234567890123456789")
OPS = {
    "ascii_digits": lambda value: value.translate(DIGITS),
    "drop_spaces": lambda value: value.replace(" ", ""),
    "strip_edges": str.strip,
    "casefold": str.casefold,
}
ROOT = Path(__file__).resolve().parent
FORMAT = "osg-text-1"


def read_bounded(path, limit):
    with Path(path).open("rb") as f:
        data = f.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError("Input empty or too large")
    return data


def cases(path):
    pairs = json.loads(read_bounded(path, 65536).decode("utf-8"))
    return validate_cases(pairs)


def validate_cases(pairs):
    if type(pairs) not in (list, tuple) or not 1 <= len(pairs) <= 128:
        raise ValueError("Expected 1 to 128 test pairs")
    for pair in pairs:
        if type(pair) not in (list, tuple) or len(pair) != 2 or not all(
            type(s) is str and len(s) <= 1024 for s in pair
        ):
            raise ValueError("Expected two short strings per case")
    return pairs


def validate(ops):
    if type(ops) is not list or not 1 <= len(ops) <= 3:
        raise ValueError("Expected a list of 1 to 3 operations")
    if any(type(op) is not str or op not in OPS for op in ops):
        raise ValueError("Unknown operation")
    if len(set(ops)) != len(ops):
        raise ValueError("Repeated operation")
    return tuple(ops)


def transform(value, ops):
    for name in ops:
        value = OPS[name](value)
    return value


def check(pairs, ops):
    return all(transform(x, ops) == y for x, y in validate_cases(pairs))


def infer(pairs):
    """Return the first shortest nonempty sequence matching the entire suite."""
    validate_cases(pairs)
    if all(x == y for x, y in pairs):
        raise ValueError("Identity fits every example. Add a distinguishing case.")
    for length in range(1, 4):
        for ops in itertools.permutations(sorted(OPS), length):
            if check(pairs, ops):
                return ops
    raise ValueError("No candidate fits these examples. No skill recorded.")


def packet(ops, verdict):
    validate(list(ops))
    if verdict not in ("pass", "fail"):
        raise ValueError("Invalid verdict")
    body = dict(format=FORMAT, ops=list(ops), verdict=verdict)
    return (json.dumps(body, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def parse(data):
    if type(data) is not bytes or not 1 <= len(data) <= 256:
        raise ValueError("Invalid packet size")
    obj = json.loads(data.decode("ascii"))
    if type(obj) is not dict or set(obj) != {"format", "ops", "verdict"}:
        raise ValueError("Unexpected packet fields")
    ops = validate(obj["ops"])
    verdict = obj["verdict"]
    if packet(ops, verdict) != data:
        raise ValueError("Packet must use the exact v1 encoding")
    return ops, verdict


def receipt(data):
    """Identify the exact reviewed bytes. This does not authenticate authors."""
    return hashlib.sha256(data).hexdigest()


def export(data, destination, approval):
    parse(data)
    if approval != receipt(data):
        raise ValueError("Review the packet with preview and approve those bytes")
    with Path(destination).open("xb") as f:
        f.write(data)


def connect(path):
    db = sqlite3.connect(path)
    db.execute("""CREATE TABLE IF NOT EXISTS runs(
        id INTEGER PRIMARY KEY, operations TEXT NOT NULL,
        verdict TEXT NOT NULL CHECK(verdict IN ('pass','fail')),
        reported TEXT CHECK(reported IN ('pass','fail'))
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS observations(
        id INTEGER PRIMARY KEY, slot INTEGER NOT NULL, exit_code INTEGER NOT NULL
    )""")
    return db


def observe(db, slot, code):
    """Keep an opt-in process result separate from reproducible skill evidence."""
    if type(slot) is not int or not 1 <= slot <= 9999:
        raise ValueError("Choose a local suite number between 1 and 9999")
    if type(code) is not int or not 0 <= code <= 255:
        raise ValueError("Expected an exit code from 0 to 255")
    with db:
        cursor = db.execute(
            "INSERT INTO observations(slot,exit_code) VALUES (?,?)", (slot, code))
    return cursor.lastrowid


def record(db, ops, passed, reported=None):
    verdict = "pass" if passed else "fail"
    validate(list(ops))
    with db:
        cursor = db.execute(
            "INSERT INTO runs(operations,verdict,reported) VALUES (?,?,?)",
            (json.dumps(list(ops)), verdict, reported))
    return cursor.lastrowid, verdict


def learn(db, pairs):
    ops = infer(pairs)
    return record(db, ops, check(pairs, ops))


def replay(db, data, pairs):
    ops, claim = parse(data)
    # A peer's report is context only. A local check supplies our evidence.
    return record(db, ops, check(pairs, ops), claim)


def preview(db, run_id):
    row = db.execute("SELECT operations,verdict FROM runs WHERE id=?", (run_id,)).fetchone()
    if row is None:
        raise ValueError("Unknown run")
    return packet(validate(json.loads(row[0])), row[1])


def graph(db):
    """Materialize a graph view. One failure keeps a recipe under review."""
    nodes, edges, outcomes = {}, [], {}
    for rid, raw, verdict, claim in db.execute(
            "SELECT id,operations,verdict,reported FROM runs ORDER BY id"):
        ops = validate(json.loads(raw))
        sid = "skill/" + "+".join(ops)
        run = f"run/{rid}"
        nodes[run] = dict(kind="run", reported=claim)
        edges.append(dict(source=run, target=sid, relation=verdict))
        if sid not in outcomes:
            outcomes[sid] = set()
            for index, name in enumerate(ops, 1):
                op = "op/" + name
                nodes[op] = dict(kind="operation")
                edges.append(dict(source=sid, target=op, relation="step", position=index))
        outcomes[sid].add(verdict)
        nodes[sid] = dict(kind="skill", status=(
            "review" if "fail" in outcomes[sid] else "local-pass"))
    for oid, slot, code in db.execute(
            "SELECT id,slot,exit_code FROM observations ORDER BY id"):
        src, dst = f"observation/{oid}", f"suite/{slot}"
        nodes[src] = dict(kind="observation", exit_code=code)
        nodes[dst] = dict(kind="suite")
        edges.append(dict(source=src, target=dst, relation="observed"))
    return dict(nodes=nodes, edges=edges)


def demo():
    with closing(connect(":memory:")) as author, closing(connect(":memory:")) as peer:
        rid, _ = learn(author, cases(ROOT / "examples/author.json"))
        data = preview(author, rid)
        print("Author learned", data.decode().strip())
        print("Peer replay", replay(peer, data, cases(ROOT / "examples/peer.json"))[1])
        fid, verdict = replay(peer, data, cases(ROOT / "examples/boundary.json"))
        print("Peer boundary", verdict)
        feedback = preview(peer, fid)
        print("Feedback", feedback.decode().strip())
        # The author constructs a new local probe. No peer input is transferred.
        probe = [["\u06f0\u06f1 \u06f0\u06f2", "01 02"]]
        replay(author, feedback, probe)
        print("Author status", graph(author)["nodes"]["skill/ascii_digits+drop_spaces"]["status"])
        print("Narrower alternative", list(infer(probe)))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=".osg/local.sqlite", help="Trusted local database")
    cmds = parser.add_subparsers(dest="command", required=True)
    cmds.add_parser("demo", help="Two simulated peers with in-memory databases")
    cmds.add_parser("show", help="Print local graph as JSON")
    observation = cmds.add_parser("observe", help="Log only a suite number and exit code locally")
    observation.add_argument("slot", type=int)
    observation.add_argument("code", type=int)
    cmds.add_parser("learn").add_argument("cases")
    cmds.add_parser("preview").add_argument("run", type=int)
    out = cmds.add_parser("export")
    out.add_argument("run", type=int)
    out.add_argument("destination")
    out.add_argument("--approve", required=True)
    peer = cmds.add_parser("replay")
    peer.add_argument("packet")
    peer.add_argument("cases")
    args = parser.parse_args(argv)
    if args.command == "demo":
        demo()
        return 0
    path = Path(args.db)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as db:
        if args.command == "show":
            print(json.dumps(graph(db), indent=2))
        elif args.command == "observe":
            print("Local observation", observe(db, args.slot, args.code))
        elif args.command in ("preview", "export"):
            data = preview(db, args.run)
            if args.command == "preview":
                print(data.decode("ascii"), end="")
                print("Approval for these exact bytes", receipt(data))
            else:
                export(data, args.destination, args.approve)
                print("Local file written. Nothing was sent.")
        else:
            if args.command == "learn":
                run, result = learn(db, cases(args.cases))
            else:
                run, result = replay(db, read_bounded(args.packet, 256), cases(args.cases))
            print(f"Run {run} {result}")
            return 0 if result == "pass" else 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RecursionError, OSError, sqlite3.Error) as exc:
        print("Cannot continue.", exc, file=sys.stderr)
        sys.exit(2)
