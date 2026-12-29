# SPDX-License-Identifier: MIT
"""The large invented journals for the measurement of T45. Nothing here runs or measures ERGT."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from applications.cli import v3
from core.orchestration.world import World
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "research/benchmarks/world-index-1"))
import journals  # noqa: E402
import measure  # noqa: E402


class Journals(unittest.TestCase):
    def test_a_file_of_copied_rows_equals_one_written_by_the_commands(self):
        with TemporaryDirectory() as folder:
            copied, written = (str(Path(folder) / name) for name in ("copied", "written"))
            stories, spare = journals.build(copied, "test", 90, spare=2, at_once=1)
            with World(written) as w:
                journals.teach(w)
                for number in (*stories, *spare):
                    journals.add(w, "test", number, confirmed=number in stories)
            self.assertGreaterEqual(len(stories), 5)
            states = []
            for path in (copied, written):
                with World(path) as w:
                    states.append((w.state_digest(v3.OWNER), w.evidence(v3.OWNER, journals.SCOPE), w.counts()))
            self.assertEqual(states[0], states[1])
            for number in stories:
                _, edges = journals.story("test", number)
                out = v3.handle({"v": 1, "op": "ask", "world": copied, "question": [edges[0][0], edges[1][2]]}, {})
                self.assertEqual(out["relation"], journals.RULES[number % len(journals.RULES)][2])
            _, edges = journals.story("test", spare[0])
            self.assertTrue(v3.handle({"v": 1, "op": "confirm", "world": copied, "relation": list(edges[0]),
                                       "source": journals.story("test", spare[0])[0], "by": "Mina"}, {})["ok"])

    def test_every_step_of_the_measurement_does_what_it_says(self):
        """The steps check their own results. The times of so small a journal mean nothing."""
        with TemporaryDirectory() as folder, mock.patch.multiple(measure, SAMPLES=2, LEAST=1):
            out = measure.measure(150, folder)
        self.assertGreaterEqual(out["records"], 150)
        self.assertEqual({t["runs"] for t in out["times"].values()}, {2})
        self.assertEqual(len(out["times"]), 7)


if __name__ == "__main__":
    unittest.main()
