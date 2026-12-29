# SPDX-License-Identifier: MIT
"""Large invented journals, made of rows that the real commands wrote.

Every story is stored and confirmed in a small journal of its own, in memory. Its rows are
then copied into one file. Going through the commands for the whole file would take days at
100,000 records, because each command reads all of them. ``test_world_index.py`` shows that a
small file made this way equals one that the commands wrote from start to end.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from adapters.readers.world_bridge import store_reading  # noqa: E402
from applications.cli import v3  # noqa: E402
from core.orchestration.reader import Binding, Reading, ReadResult, Region  # noqa: E402
from core.orchestration.world import World  # noqa: E402

SCOPE = v3.GRAPH_SCOPE
RULES = [("brother", "daughter", "niece"), ("mother", "father", "grandfather"), ("father", "sister", "aunt"),
         ("son", "wife", "daughter-in-law"), ("father", "mother", "grandmother"), ("sister", "son", "nephew"),
         ("daughter", "son", "grandson"), ("wife", "father", "father-in-law")]
TABLES = ("records", "bindings")
AT_ONCE = 4


def story(seed, number):
    """(name, relations): one pair that a rule can join, and two to four relations beside it."""
    rnd, person = random.Random(f"{seed}/{number}"), f"S{number:06}-{{}}".format
    first, second, _ = RULES[number % len(RULES)]
    edges = [(person(0), first, person(1)), (person(1), second, person(2))]
    for i in range(rnd.randint(2, 4)):
        edges.append((person(rnd.randrange(3 + i)), rnd.choice(rnd.choice(RULES)[:2]), person(3 + i)))
    return f"story-{number:06}", edges


def read_in(world, seed, number, told=story):
    name, edges = told(seed, number)
    region = Region(name, " ".join(f"{b} is the {r} of {a}." for a, r, b in edges), "kinship_text")
    reading = Reading(name, tuple(Binding(a, b, r, (0, 5), None) for a, r, b in edges))
    store_reading(world, v3.OWNER, SCOPE, region, ReadResult(
        "ergt", "proposed", "invented", "ergt-nt3/invented", "sha256:" + "0" * 64, reading))
    return name, edges


def add(world, seed, number, confirmed=True, told=story):
    """One story through the functions of the commands."""
    name, edges = read_in(world, seed, number, told)
    for edge in edges if confirmed else ():
        done = v3._confirm(world, SCOPE, {"relation": list(edge), "source": name, "by": "Mina"})
        assert done["ok"], done


def teach(world):
    """Two people teach each rule from two references, so that the rules rest on few origins."""
    for i, rule in enumerate(RULES):
        done = v3._teach(world, SCOPE, {"rule": list(rule), "by": "Omid", "reference": f"book {i % 2}"})
        assert done["ok"], done


def rows_of(job, told=story):
    """The rows of some stories, each from a journal of its own."""
    seed, numbers, confirmed = job
    out = {table: [] for table in TABLES}
    for number in numbers:
        with World(":memory:") as world:
            add(world, seed, number, confirmed, told)
            for table in TABLES if world.rooted else TABLES[:1]:
                out[table] += world._db.execute(f"SELECT * FROM {table}").fetchall()
    return out


def copy_in(world, found):
    """Put the rows of ``rows_of`` into one journal, in one transaction."""
    db, generation = world._db, world.generation
    db.execute("BEGIN IMMEDIATE")
    for table, rows in found.items():
        if rows:                                # The generation is the last column of both tables.
            db.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * len(rows[0]))})",
                           [(*row[:-1], generation) for row in rows])
    db.execute("UPDATE meta SET value=? WHERE key='generation'", (str(generation + 1),))
    db.execute("COMMIT")


def build(path, seed, records, spare=0, at_once=AT_ONCE):
    """A file with at least ``records`` records. The last ``spare`` stories are not confirmed.

    Return the numbers of the confirmed stories and those of the spare ones.
    """
    with World(path) as world:
        teach(world)
        have = world.counts()["records"]
    count, total = 0, have
    while total < records:                      # Per relation: a proposal and a confirmation. Per story: an origin.
        total += 2 * len(story(seed, count)[1]) + 1
        count += 1
    parts = [(seed, range(n, min(n + 50, count)), True) for n in range(0, count, 50)]
    parts += [(seed, range(count, count + spare), False)] if spare else []
    with World(path) as world, ProcessPoolExecutor(at_once) as pool:
        for found in pool.map(rows_of, parts):
            copy_in(world, found)
    return range(count), range(count, count + spare)
