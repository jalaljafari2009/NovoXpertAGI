# SPDX-License-Identifier: MIT
"""docs/TASKS.md stays usable by anyone who arrives: stable IDs, known states, evidence."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "docs/TASKS.md"
STATES = {"done", "ready", "waiting", "blocked", "owner", "reserved", "in review"}
LINK = re.compile(r"\[[^\]]+\]\([^)]+\)")


def rows():
    """Yield (id, cells) for every task row of every table on the board."""
    for line in BOARD.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| T") and re.fullmatch(r"T\d\d", cells[0]):
            yield cells[0], cells


class TaskBoard(unittest.TestCase):
    def setUp(self):
        self.rows = list(rows())

    def test_ids_are_unique_and_states_known(self):
        ids = [i for i, _ in self.rows]
        self.assertGreaterEqual(len(ids), 20)
        self.assertEqual(len(ids), len(set(ids)), "duplicate task ID")
        for task, cells in self.rows:
            states = re.findall(r"`([a-z ]+)`", cells[2])
            self.assertEqual(len(states), 1, task + " needs exactly one state")
            self.assertIn(states[0], STATES, task)

    def test_every_task_says_how_to_finish_and_where_to_look(self):
        for task, cells in self.rows:
            self.assertTrue(LINK.search(cells[-1]), task + " needs a link")
            state = re.findall(r"`([a-z ]+)`", cells[2])[0]
            if len(cells) == 6 and state in {"done", "ready", "waiting", "in review"}:
                self.assertTrue(cells[4], task + " needs a done-when check")

    def test_waiting_tasks_name_what_they_wait_for(self):
        ids = {i for i, _ in self.rows}
        for task, cells in self.rows:
            if "`waiting`" in cells[2]:
                needs = set(re.findall(r"T\d\d", cells[3]))
                self.assertTrue(needs, task + " must name the task it waits for")
                self.assertLessEqual(needs, ids, task)

    def test_entry_pages_point_to_the_board(self):
        for page in ("README.md", "CONTRIBUTING.md", "CLAUDE.md", "docs/STATUS.md",
                     "docs/CONTRIBUTOR_ONE.md", "docs/COLLABORATION.md"):
            self.assertIn("TASKS.md", (ROOT / page).read_text(encoding="utf-8"), page)


if __name__ == "__main__":
    unittest.main()
