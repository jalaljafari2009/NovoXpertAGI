"""Every target under every partial rule set of its episode, one part, in the heavy slot. python -B tables_v110.py SPLIT K N      (score19.tables through lib/tables.py, unchanged)"""
from lane110 import *
import heavy
from tables import tables
if __name__ == "__main__":
    split, k, n = sys.argv[1:]
    begin(split)
    with heavy.slot(f"v110: tables {split} {k}"):
        tables(SPLITS[split]["folder"], READER, k, n)
