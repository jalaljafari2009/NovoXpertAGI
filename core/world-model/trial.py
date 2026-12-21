"""An offline paired intervention on invented local events. Python 3.10+.

A sender retries after losing a receipt. We inspect the resulting rows, not
just the number of successful commands. No persistent files or external I/O.
"""
import argparse
import json
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    # logical_id is known to the evaluator, never to the receiving store.
    logical_id: str
    delivery_key: str
    item: str


@dataclass(frozen=True)
class Case:
    name: str
    sends: tuple[Event, ...]


ONE = Event("first", "key-1", "map")
TWO = Event("second", "key-2", "map")
CASES = (
    Case("single", (ONE,)),
    Case("retry", (ONE, ONE)),
    Case("different-intents", (ONE, TWO)),
    Case("reused-key", (ONE, Event("second", "key-1", "compass"))),
    Case("unstable-key", (ONE, Event("first", "key-2", "map"))),
)
POLICIES = ("append", "unique-key")


def observe(case, policy):
    """Only the choice of storage policy varies within a case."""
    if policy not in POLICIES or not case.sends:
        raise ValueError("Expected a policy and a nonempty case")
    intentions = {}
    for event in case.sends:
        if intentions.setdefault(event.logical_id, event.item) != event.item:
            raise ValueError("Contradictory intended payloads")
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE inbox(delivery_key TEXT NOT NULL, item TEXT NOT NULL)")
        statement = "INSERT INTO inbox VALUES (?, ?)"
        if policy == "unique-key":
            db.execute("CREATE UNIQUE INDEX unique_key ON inbox(delivery_key)")
            statement += " ON CONFLICT(delivery_key) DO NOTHING"
        for event in case.sends:
            # The receiver sees no evaluator identity.
            with db:
                db.execute(statement, (event.delivery_key, event.item))
        observed = Counter(row[0] for row in db.execute("SELECT item FROM inbox"))
    wanted = Counter(intentions.values())
    return {
        "case": case.name,
        "policy": policy,
        "attempts": len(case.sends),
        "expected": dict(wanted),
        "observed": dict(observed),
        "passed": wanted == observed,
    }


def trial():
    """Test the deliberately overbroad claim and preserve evidence against it."""
    rows = []
    nodes = {
        "claim/any-key": {"kind": "claim", "text": "Any request key is sufficient."},
        "claim/stable-unique": {
            "kind": "hypothesis",
            "text": "Each intent has one stable key. Separate intents have distinct keys.",
            "scope": "Serialized inserts into a single local inbox, without external effects.",
        },
    }
    edges = [{"source": "claim/stable-unique", "relation": "narrows", "target": "claim/any-key"}]
    for case in CASES:
        context = "case/" + case.name
        nodes[context] = {"kind": "test"}
        ids = {e.logical_id for e in case.sends}
        keys = {e.delivery_key for e in case.sends}
        pairs = {(e.logical_id, e.delivery_key) for e in case.sends}
        applicable = len(ids) == len(keys) == len(pairs)
        for policy in POLICIES:
            row = observe(case, policy)
            rows.append(row)
            key = "run/" + case.name + "/" + policy
            nodes[key] = {"kind": "run", **row}
            edges.append({"source": key, "relation": "tests", "target": context})
            if policy == "unique-key":
                verdict = "supports" if row["passed"] else "contradicts"
                edges.append({"source": key, "relation": verdict, "target": "claim/any-key"})
                edges.append({"source": key, "relation": verdict if applicable else "out-of-scope",
                              "target": "claim/stable-unique"})
    return {"rows": rows, "nodes": nodes, "edges": edges}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Write the evidence graph to stdout")
    args = parser.parse_args()
    graph = trial()
    if args.json:
        print(json.dumps(graph, indent=2, sort_keys=True))
        return
    print(f"{'Case':22} {'Append':10} {'Unique key':12}")
    for case in CASES:
        rows = [r for r in graph["rows"] if r["case"] == case.name]
        cells = ["pass" if row["passed"] else "fail" for row in rows]
        print(f"{case.name:22} {cells[0]:10} {cells[1]:12}")
    print("Scope: stable key per intent, distinct keys across intents.")
    print("Failure cases are retained. A local inbox is the only effect tested.")


if __name__ == "__main__":
    main()
