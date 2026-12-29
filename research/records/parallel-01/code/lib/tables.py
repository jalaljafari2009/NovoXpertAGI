"""Every target under every partial rule set of its episode. python -B tables.py LANE_FOLDER PANEL_FOLDER READER K N      Same rows as 01.9 (readouts A, B, S and the reciprocal parts A2, B2, S2)."""
from base import *
from score19 import sets_of, tables


def read_tables(folder, reader):
    """{(episode, rules): {case: {readout: answer}}}, refuses repeated rows."""
    out = {}
    for p in sorted(Path(folder).glob(f"tables-{reader}.*.jsonl")):
        for r in rows(p):
            t = out.setdefault((r["episode"], r["rules"]), {})
            if r["case"] in t:
                raise SystemExit("A table row is repeated")
            t[r["case"]] = r["by"]
    return out


def answer(edges, query, pair, rules):
    """One target under the partial table plus rules {position in the pair: value}."""
    return L.solve(edges, query, L.table(tuple(pair), {int(j): v for j, v in rules.items()}))["answer"]


if __name__ == "__main__":
    bind("tables", sys.argv[1])
    tables(*sys.argv[2:])
