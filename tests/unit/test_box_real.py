# SPDX-License-Identifier: MIT
"""The box itself: a program that misbehaves, on Linux with a working bubblewrap only.

Skipped elsewhere. Where NOVOX_BOX_REQUIRED is set, as in the job "box" of the workflow, a skip is a failure."""
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

from agents.runtime import box
from agents.runtime.box import Limits, Program, box_for_reader, run_boxed
from core.orchestration.reader import ENTRY, ErgtReader, Region

REQUIRED = "NOVOX_BOX_REQUIRED"
HOSTILE = Path(__file__).with_name("box_hostile.py")
RUNNER = """import sys
from agents.runtime.box import Program, run_boxed
run_boxed(Program(sys.argv[1], b'{"mode": "wait"}'))
"""


def why_not():
    """Asks the machine and not our own box: a broken box must be a failure and never a skip."""
    why = box.unsupported()
    if why:
        return why
    try:
        done = subprocess.run([box.BWRAP, "--unshare-all", "--ro-bind", "/", "/", "/usr/bin/true"],
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as error:
        return "bwrap does not start: " + type(error).__name__
    return None if done.returncode == 0 else "bwrap cannot make a box here: " + ascii(done.stderr[:200])


def traces():
    return set(Path(tempfile.gettempdir()).glob("novox-box-*"))


class RealBox(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        why = why_not()
        if why and os.environ.get(REQUIRED):
            raise AssertionError("This place is meant for the real tests, and they cannot run: " + why)
        if why:
            raise unittest.SkipTest(why)

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="novox-test-"))
        self.addCleanup(shutil.rmtree, self.folder, True)
        self.tag = "novox-test-" + secrets.token_hex(12)
        self.addCleanup(box._sweep, self.tag)
        self.program = self.folder / (self.tag + ".py")         # Its name is on every command line of this box.
        shutil.copyfile(HOSTILE, self.program)
        self.before = traces()

    def start(self, mode, limits=Limits(), inputs=None, **task):
        task = {"mode": mode, "tag": self.tag, **task}
        report = run_boxed(Program(str(self.program), json.dumps(task).encode()), inputs, limits)
        self.assertNotEqual(report.outcome, "not_started", report.reason)
        self.assert_nothing_left(report)
        return report

    def assert_nothing_left(self, report):
        self.assertEqual((report.survivors, report.folder_left), (0, None))
        self.assertEqual(box.tagged(self.tag), [])
        self.assertEqual(traces(), self.before)

    def test_a_harmless_program_ends_and_every_limit_held(self):
        report = self.start("harmless")
        self.assertEqual((report.outcome, report.exit_code, report.stdout, report.stderr), ("ended", 0, b"7\n", b""))
        states = {name: row.state for name, row in report.limits.items()}
        for name in box.REQUIRE:
            self.assertEqual(states[name], "held", report.limits[name].how)
        self.assertIn(states["disk"], ("held", "not_available"))
        self.assertEqual({states[name] for name in box.ALWAYS}, {"not_tried", "not_available"})
        print("\n".join(["", *(f"  {n}: {r.state}. {r.how}" for n, r in report.limits.items())]))

    def test_what_works_outside_does_not_work_in_the_box(self):
        private, given = self.folder / "private.txt", self.folder / "given.txt"
        private.write_text("invented", encoding="utf-8")
        given.write_text("invented", encoding="utf-8")
        listener = box._Listener()
        self.addCleanup(listener.close)
        home = os.path.expanduser("~")
        task = {"mode": "reach", "tag": self.tag, "ports": listener.ports, "private": str(private),
                "input": "/box/in/given.txt", "neighbour": "unittest", "home": home, "boxed": True}
        with mock.patch.dict(os.environ, NOVOX_TEST_SECRET="invented"):
            report = self.start("reach", inputs={"given.txt": str(given)}, **{k: v for k, v in task.items() if k not in ("mode", "tag")})
            worked = json.loads(report.stdout)
            self.assertLessEqual(set(worked), {"udp"}, worked)      # A packet can be sent into nothing.
            self.assertEqual(listener.arrived(self.tag, 0.5), set())
            self.assertEqual((given.read_text(), self.program.read_bytes()), ("invented", HOSTILE.read_bytes()))
            self.assertEqual(sorted(p.name for p in self.folder.iterdir()), sorted(["private.txt", "given.txt", self.program.name]))
            # The same program without the box, so that the silence above means something.
            task.update(input=str(given), boxed=False)
            done = subprocess.run([sys.executable, "-I", "-B", str(self.program)], input=json.dumps(task).encode(),
                                  capture_output=True, timeout=60)
        self.assertEqual(json.loads(done.stdout), ["tcp", "udp", "read", "write", "input", "program", "environment", "neighbours", "home"])
        self.assertEqual(listener.arrived(self.tag, 2), {"tcp", "udp"})

    def test_a_child_that_outlives_its_parent_goes_with_the_box(self):
        report = self.start("child")
        self.assertEqual((report.outcome, report.exit_code), ("ended", 0))
        self.assertGreater(int(report.stdout), 0)                   # It was started.
        self.assertLess(report.seconds, 20)

    def test_memory(self):
        self.assertEqual(self.start("memory", Limits(memory=128 * box.MB)).stdout, b"MemoryError\n")

    def test_endless_output_is_cut(self):
        for mode, stream in (("output", "stdout"), ("errors", "stderr")):
            with self.subTest(mode=mode):
                report = self.start(mode, Limits(output=100_000, errors=50_000))
                self.assertEqual((report.outcome, report.stopped_by), ("stopped", mode))
                self.assertEqual(len(getattr(report, stream)), 100_000 if mode == "output" else 50_000)

    def test_time(self):
        report = self.start("spin", Limits(wall=2.0))
        self.assertEqual((report.outcome, report.stopped_by, report.exit_code), ("stopped", "time", None))
        self.assertLess(report.seconds, 10)

    def test_the_box_ends_when_the_runner_is_killed(self):
        runner = subprocess.Popen([sys.executable, "-B", "-c", RUNNER, str(self.program)],
                                  cwd=Path(__file__).resolve().parents[2])
        try:
            inside = f"/box/program/{self.program.name}"
            end = time.monotonic() + 60
            # The boxed program itself: its command line names the place in the box and not bwrap.
            while not self.boxed(inside) and time.monotonic() < end and runner.poll() is None:
                time.sleep(0.05)
            self.assertTrue(self.boxed(inside), "the program never ran")
        finally:
            runner.send_signal(signal.SIGKILL)
            runner.wait(10)
        end = time.monotonic() + 5
        while box.tagged(self.tag) and time.monotonic() < end:
            time.sleep(0.05)
        self.assertEqual(box.tagged(self.tag), [], "the box outlived its runner")

    def boxed(self, inside):
        found = []
        for number in box.tagged(inside) or ():
            try:
                words = Path(f"/proc/{number}/cmdline").read_bytes().split(b"\0")
            except OSError:
                continue
            if b"bwrap" not in words[0]:
                found.append(number)
        return found

    def test_an_error_of_the_runner_leaves_nothing(self):
        with mock.patch.object(box, "read_words", side_effect=FileNotFoundError("x.")):
            report = run_boxed(Program(str(self.program), b'{"mode": "wait"}'))
        self.assertEqual(report.outcome, "runner_failed")
        self.assertEqual((report.folder_left, box.tagged(self.tag), traces()), (None, [], self.before))
        self.assertEqual(box.tagged("box_attempts.py"), [])

    def test_a_bwrap_that_refuses_is_reported_and_nothing_starts(self):
        with mock.patch.object(box, "BWRAP", "/usr/bin/false"):
            report = run_boxed(Program(str(self.program), b'{"mode": "harmless"}'))
        self.assertEqual((report.outcome, report.stdout), ("not_started", b""), report.reason)
        self.assertIn("bwrap could not make the box", report.reason)

    def test_a_reader_in_the_box(self):
        home = self.folder / "home"
        home.mkdir()
        (home / "name.txt").write_text("contract-stub/1", encoding="utf-8")
        (home / ENTRY).write_text(
            "import json, sys\nq = json.load(sys.stdin)\nprint('a warning', file=sys.stderr)\n"
            "print(json.dumps({'schema': 'novoxpert.reader.response/1', 'status': 'proposed', 'reason': 'stub',\n"
            "  'reader': {'version': open('name.txt').read()}, 'reading': {'source': q['region']['source'],\n"
            "  'bindings': [], 'alternatives': [], 'unresolved': []}}))\n", encoding="utf-8")
        kept = []
        result = ErgtReader(home=str(home), environ={}, box=box_for_reader(keep=kept.append)).read(Region("s", "text", "t"))
        self.assertEqual((result.usable, result.reader), (True, "contract-stub/1"), result.reason)
        self.assertEqual((kept[0].outcome, kept[0].stderr), ("ended", b"a warning\n"))


if __name__ == "__main__":
    unittest.main()
