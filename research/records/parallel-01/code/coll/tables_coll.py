"""One part of the native solver's table of every target under every rule set, inside the heavy slot. python -B tables_coll.py SPLIT K N"""
from lane import *
import heavy
from score19 import tables
split, k, n = sys.argv[1:]
s = begin(split)
with heavy.slot(f"coll: tables {split} {k}"):
    tables(s["folder"], READER, k, n)
