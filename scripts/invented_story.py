# SPDX-License-Identifier: MIT
"""Create a new throwaway journal with invented stories, to try the commands without a reader.

  python -B scripts/invented_story.py alice.sqlite3 north
  python -B scripts/invented_story.py ben.sqlite3 south east

Each story tells of one person's brother and that brother's daughter. Its relations are stored
as confirmed by "invented", and every record names the provider "fixture". Nothing was read by
ERGT. An existing file is refused, so no real journal can receive these stories.
"""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adapters.readers.world_bridge import store_reading  # noqa: E402
from applications.cli import v3  # noqa: E402
from core.orchestration.reader import Binding, FixtureReader, Reading, Region  # noqa: E402
from core.orchestration.world import World  # noqa: E402

PEOPLE = {"north": ("Ava", "Ben", "Cleo"), "south": ("Gina", "Hugo", "Iris"), "east": ("Kim", "Lee", "Mona"),
          "west": ("Dora", "Emil", "Fay")}


def tell(path, name):
    one, two, three = PEOPLE[name]
    region = Region(name, f"[{one}] went {name} with her brother [{two}] and his daughter [{three}].", "kinship_text")
    reading = Reading(name, tuple(Binding(head, tail, word, (region.text.index(head), region.text.index(head) + len(head)))
                                  for head, tail, word in ((one, two, "brother"), (two, three, "daughter"))))
    with World(path) as world:
        store_reading(world, v3.OWNER, v3.GRAPH_SCOPE, region, FixtureReader({region.digest: reading}).read(region))
    for binding in reading.bindings:
        v3.handle({"v": 1, "op": "confirm", "world": str(path), "source": name, "by": "invented",
                   "relation": [binding.head, binding.relation, binding.tail]})
    return region.text


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("world", help="The new journal file")
    parser.add_argument("story", nargs="+", choices=sorted(PEOPLE))
    args = parser.parse_args()
    path = Path(args.world).absolute()
    if path.exists():
        parser.error("This file exists already")
    if not path.parent.is_dir():
        parser.error("The folder does not exist")
    for name in args.story:
        print(f"{name}: {tell(path, name)}")


if __name__ == "__main__":
    main()
