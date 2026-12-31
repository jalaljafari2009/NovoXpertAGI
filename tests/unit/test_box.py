# SPDX-License-Identifier: MIT
"""The box: everything that can be decided without a box. No attempt is made and nothing is started here.

The answers below are simulated. test_box_real.py makes the attempts, on Linux only."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from agents.runtime import box
from agents.runtime.box import Limits, Program, Report, Row, run_boxed
from core.orchestration.reader import ENTRY, ENV, ErgtReader, Region

REGION = Region("receipts", "receipt r27 from shop-a\n", "shop_receipts")


def sides():
    """What a good trial would say."""
    outside = {name: ("done", "") for attempts, _ in box.ROWS.values() for name in attempts}
    inside = {name: ("refused", sorted(box.REFUSALS[name])[0]) for name in outside}
    inside.update({name: ("done", "") for _, facts in box.ROWS.values() for name in facts})
    return dict(outside), inside, dict(outside)


def command(**change):
    values = dict(python="/usr/bin/python3", folders=("/usr", "/opt/py"), links=(("/lib", "usr/lib"),),
                  program="/home/a/check.py", entry_name="check.py", whole_folder=False,
                  inputs={"case.json": "/home/a/case.json"}, limits=Limits(), sized=True, status=7, block=8)
    values.update(change)
    return box.build_command(**values)


def pairs(line, option, width):
    return [tuple(line[n + 1:n + 1 + width]) for n, word in enumerate(line) if word == option]


class CommandLine(unittest.TestCase):
    def test_the_guards_are_on_the_command_line(self):
        line = command()
        self.assertEqual(line[0], "/usr/bin/bwrap")
        for option in ("--unshare-all", "--clearenv", "--new-session", "--die-with-parent"):
            self.assertIn(option, line)
        self.assertNotIn("--share-net", line)
        self.assertEqual(line[line.index("--") + 1:], ["/usr/bin/python3", "-I", "-B", "/box/program/check.py"])
        self.assertLess(line.index("--clearenv"), line.index("--setenv"))      # Later it would clear ours.

    def test_only_the_named_places_are_shown_and_all_read_only(self):
        line = command()
        self.assertEqual(pairs(line, "--ro-bind", 2),
                         [("/usr", "/usr"), ("/opt/py", "/opt/py"), ("/home/a/check.py", "/box/program/check.py"),
                          ("/home/a/case.json", "/box/in/case.json")])
        self.assertFalse({"--bind", "--dev-bind", "--bind-try", "--dev-bind-try"} & set(line))
        self.assertFalse([word for word in line if word.startswith("/run")])
        self.assertEqual(pairs(line, "--tmpfs", 1), [("/box/work",)])
        self.assertEqual(pairs(line, "--remount-ro", 1), [("/dev",), ("/",)])
        self.assertGreater(line.index("--remount-ro"), line.index("--tmpfs"))

    def test_the_size_stands_directly_before_the_folder_or_nowhere(self):
        line = command()
        at = line.index("--size")
        self.assertEqual(line[at:at + 4], ["--size", str(Limits().disk), "--tmpfs", "/box/work"])
        self.assertNotIn("--size", command(sized=False))

    def test_a_whole_folder_becomes_the_working_directory(self):
        line = command(program="/home/a/reader", whole_folder=True)
        self.assertIn(("/home/a/reader", "/box/program"), pairs(line, "--ro-bind", 2))
        self.assertEqual(pairs(line, "--chdir", 1), [("/box/program",)])


class Answers(unittest.TestCase):
    def test_a_good_trial_holds_every_limit_that_exists(self):
        rows = box.judge(*sides())
        self.assertEqual({n for n, row in rows.items() if row.state == "held"}, set(box.ROWS))
        self.assertEqual({n: rows[n].state for n in box.ALWAYS},
                         {"network_beyond_loopback": "not_tried", "services_through_files": "not_tried",
                          "total_memory": "not_available", "process_count": "not_available"})
        self.assertTrue(all(row.how for row in rows.values()))
        self.assertEqual(box.refusals_of_gate(rows, box.REQUIRE), [])

    def test_only_a_named_error_is_a_refusal(self):
        for row, (attempts, _) in box.ROWS.items():
            for name in attempts:
                for answer in (("refused", "EIO"), ("refused", "TimeoutError"), ("error", "ValueError"), ("begun", ""), None):
                    before, inside, after = sides()
                    inside.pop(name)
                    if answer:
                        inside[name] = answer
                    with self.subTest(name=name, answer=answer):
                        self.assertEqual(box.judge(before, inside, after)[row].state, "not_tried")

    def test_an_attempt_that_works_inside_has_failed(self):
        for row, (attempts, facts) in box.ROWS.items():
            for name in attempts + facts:
                before, inside, after = sides()
                inside[name] = ("refused", "x") if name in facts else ("done", "")
                with self.subTest(name=name):
                    self.assertEqual(box.judge(before, inside, after)[row].state, "failed")

    def test_an_attempt_that_did_not_work_outside_proves_nothing(self):
        for which in (0, 2):                                    # Before, and after.
            for row, (attempts, _) in box.ROWS.items():
                for name in attempts:
                    answers = sides()
                    answers[which][name] = ("refused", "EACCES")
                    with self.subTest(name=name, which=which):
                        self.assertEqual(box.judge(*answers)[row].state, "not_tried")

    def test_the_observer_outside_decides(self):
        said = {"udp": ("done", ""), "tcp": ("refused", "ECONNREFUSED"), "child": ("done", ""),
                "write_input": ("refused", "EROFS")}
        quiet = box.observed(said, True, set(), set(), 0)
        self.assertEqual((quiet["udp"], quiet["child"]), (("refused", "NOT_ARRIVED"), ("refused", "GONE")))
        loud = box.observed(said, True, {"udp", "tcp"}, {"write_input"}, 1)
        self.assertEqual({loud[n][0] for n in said}, {"done"})
        self.assertEqual(box.observed(said, True, set(), set(), None)["child"][0], "error")     # Unknown is not zero.
        outside = box.observed(said, False, set(), set(), 0)
        self.assertEqual((outside["udp"][0], outside["child"][0]), ("error", "error"))

    def test_answers_are_read_as_data(self):
        raw = b'["tcp","begun",""]\n["tcp","refused","EPERM"]\n\xff\xfe\n{"a":1}\n[1,2,3]\n["udp","done"]\nnull\n__import__("os")\n'
        self.assertEqual(box.read_words(raw), {"tcp": ("refused", "EPERM")})

    def test_status_of_bwrap(self):
        raw = b'{\n  "child-pid": 12,\n "net-namespace": 5 }\n{ "exit-code": 3 }\n{ "exit-'
        self.assertEqual(box.read_status(raw), {"child-pid": 12, "net-namespace": 5, "exit-code": 3})
        self.assertEqual(box.read_status(b'{"child-pid": true} [1] {"exit-code": "0"}'), {})

    def test_namespaces_must_differ_and_be_known(self):
        own = dict.fromkeys(box.APART, 1)
        self.assertEqual(box.not_apart(own, dict.fromkeys(box.APART, 2)), [])
        self.assertEqual(box.not_apart(own, dict(dict.fromkeys(box.APART, 2), net=1)), ["net"])
        self.assertEqual(box.not_apart(own, dict(dict.fromkeys(box.APART, 2), pid=None)), ["pid"])
        self.assertEqual(box.not_apart({}, dict.fromkeys(box.APART, 2)), list(box.APART))

    def test_outcomes_are_kept_apart(self):
        run = box._Run
        for expected, value in (
                ("ended", run(True, child=5, exit_code=1, returncode=1)),
                ("stopped", run(True, "time", child=5, returncode=-9)),
                ("runner_failed", run(False, "time", returncode=-9)),
                ("not_started", run(False, "not_apart", child=5, returncode=-9)),
                ("not_started", run(False, err=b"bwrap: no permission", returncode=1)),
                ("not_started", run(False, problem="cannot start the command: OSError")),
                ("runner_failed", run(True, child=5, returncode=-9))):
            self.assertEqual(box.outcome_of(value)[0], expected, value)


class Gate(unittest.TestCase):
    def rows(self, **change):
        rows = box.judge(*sides())
        rows.update({name: Row(state, "simulated") for name, state in change.items()})
        return rows

    def test_what_forbids_a_start(self):
        for state in ("failed", "not_tried", "not_available"):
            self.assertEqual(box.refusals_of_gate(self.rows(loopback=state), box.REQUIRE), ["loopback: " + state])
        self.assertEqual(box.refusals_of_gate(self.rows(disk="not_available"), box.REQUIRE), [])
        self.assertTrue(box.refusals_of_gate(self.rows(disk="not_available"), ("disk",)))
        self.assertTrue(box.refusals_of_gate(self.rows(disk="failed"), ()))       # Known to be broken: never.
        self.assertTrue(box.refusals_of_gate(self.rows(), ("total_memory",)))

    def simulate(self, trial, start=None, require=box.REQUIRE):
        with TemporaryDirectory() as folder:
            entry = Path(folder) / "check.py"
            entry.write_text("raise SystemExit('never on this machine')\n", encoding="utf-8")
            start = start or mock.Mock(side_effect=AssertionError("the program was started"))
            left = Path(folder) / "trial"
            settings = box._Settings("/usr/bin/python3", ("/usr",), (), True, Limits())
            with mock.patch.multiple(box, unsupported=lambda: None, _settings=lambda *a: settings, _trial=trial, _boxed=start,
                                     too_wide=lambda *a: False,
                                     tempfile=mock.Mock(mkdtemp=lambda **k: (left.mkdir(), str(left))[1])):
                report = run_boxed(Program(str(entry)), require=require)
            self.assertFalse(left.exists())
            self.assertIsNone(report.folder_left)
            return report, start

    def test_one_open_limit_and_the_program_is_not_started(self):
        report, start = self.simulate(lambda *a: (self.rows(loopback="failed"), None))
        self.assertEqual((report.outcome, report.survivors), ("not_started", None))
        self.assertIn("loopback: failed", report.reason)
        start.assert_not_called()

    def test_all_held_and_the_program_is_started_with_the_look_at_its_own_box(self):
        start = mock.Mock(return_value=box._Run(True, out=b"7", child=5, exit_code=0, returncode=0, survivors=0))
        report, _ = self.simulate(lambda *a: (self.rows(), None), start)
        self.assertEqual((report.outcome, report.exit_code, report.stdout, report.survivors), ("ended", 0, b"7", 0))
        self.assertIs(start.call_args.kwargs["guard"], True)

    def test_an_error_of_the_runner_is_not_called_not_started(self):
        report, start = self.simulate(mock.Mock(side_effect=FileNotFoundError("x.")))
        self.assertEqual((report.outcome, report.reason), ("runner_failed", "error of the runner: FileNotFoundError"))
        start.assert_not_called()

    def test_no_answer_from_the_trial(self):
        report, _ = self.simulate(lambda *a: (None, "bwrap could not make the box: no permission"))
        self.assertEqual((report.outcome, report.limits), ("not_started", {}))


class Machine:
    """Simulated handles, clock and process, so that the loop of the runner can be followed on every system."""

    def __init__(self, texts, ends_after=3, theirs=2):
        self.texts = {name: list(parts) for name, parts in texts.items()}       # Handle: what it gives, piece by piece.
        self.log, self.now, self.polls, self.ends_after, self.theirs = [], 0.0, 0, ends_after, theirs
        self.returncode, self.pid = None, 4
        self.stdin, self.stdout, self.stderr = (mock.Mock(**{"fileno.return_value": n}) for n in (10, 11, 12))
        self.pipes = iter(((20, 21), (22, 23)))

    def poll(self):
        self.polls += 1
        if self.polls > self.ends_after and "begin" in self.log:
            self.returncode = 0
        return self.returncode

    def kill(self):
        self.log.append("kill")
        self.returncode = -9

    def wait(self, _):
        return self.returncode

    def read(self, handle, most):
        parts = self.texts.get(handle) or [b""]
        piece, parts[0] = parts[0][:most], parts[0][most:]
        if not parts[0] and len(parts) > 1:
            parts.pop(0)
        return piece

    def write(self, handle, data):
        self.log.append("begin" if handle == 23 else "stdin")
        return len(data)

    def run(self, wall=5.0, most=100, guard=True):
        machine = self

        class Selector:
            def __init__(self):
                self.map = {}

            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

            def register(self, thing, _, data):
                self.map[id(thing)] = mock.Mock(fileobj=thing, fd=thing if type(thing) is int else thing.fileno(), data=data)

            def unregister(self, thing):
                del self.map[id(thing)]

            def get_map(self):
                return self.map

            def select(self, _):
                machine.now += 0.05
                begun = "begin" in machine.log                  # Before that the program waits and says nothing.
                return [(key, None) for key in list(self.map.values()) if begun or key.fd not in (11, 12)]
        fake_os = mock.Mock(wraps=box.os, pipe=lambda: next(self.pipes), read=self.read, write=self.write,
                            set_blocking=mock.Mock(), close=lambda n: self.log.append(f"close {n}"))
        ready = mock.Mock(**{"poll.return_value": [1]})
        self.popen = mock.Mock(return_value=self)
        with mock.patch.multiple(box, os=fake_os, selectors=mock.Mock(DefaultSelector=Selector),
                                 select=mock.Mock(poll=lambda: ready), time=mock.Mock(monotonic=lambda: self.now),
                                 _set_limits=lambda limits: None, _watch=lambda child, parent: (99, False),
                                 _end=lambda handle: self.log.append("end box"),
                                 _namespaces=lambda pid, said=None: dict.fromkeys(box.APART, 1 if pid == "self" else self.theirs)), \
                mock.patch.object(box.subprocess, "Popen", self.popen):
            return box._run(lambda status, block: ["bwrap", status, block], b"in", wall, most, most,
                            environ={"SECRET": "x"}, limits=Limits(), guard=guard)


STATUS = b'{"child-pid": 7}\n'


class Loop(unittest.TestCase):
    """The runner's loop on simulated handles. Whether Linux behaves like this is shown only by test_box_real.py."""

    def test_a_program_ends(self):
        machine = Machine({11: [b"7"], 12: [b"warning"], 20: [STATUS, b'{"exit-code": 0}']})
        run = machine.run()
        self.assertEqual((box.outcome_of(run)[0], run.out, run.err, run.survivors, run.exit_code), ("ended", b"7", b"warning", 0, 0))
        self.assertEqual(machine.popen.call_args.kwargs["env"], {})
        self.assertEqual(machine.popen.call_args.kwargs["pass_fds"], (21, 22))
        self.assertIn("begin", machine.log)

    def test_text_is_cut_while_it_is_read(self):
        for handle, name in ((11, "output"), (12, "errors")):
            machine = Machine({handle: [b"y" * 1000], 20: [STATUS]}, ends_after=1000)
            run = machine.run()
            self.assertEqual((box.outcome_of(run)[0], run.stop, len(run.out + run.err), run.survivors), ("stopped", name, 100, 0))
            self.assertIn("kill", machine.log)
        exact = Machine({11: [b"y" * 100], 20: [STATUS, b'{"exit-code": 0}']}).run()
        self.assertEqual((exact.stop, len(exact.out)), (None, 100))

    def test_time(self):
        machine = Machine({20: [STATUS]}, ends_after=10 ** 6)
        run = machine.run(wall=1.0)
        self.assertEqual((box.outcome_of(run)[0], run.stop), ("stopped", "time"))
        self.assertLess(run.seconds, 1.2)

    def test_a_box_that_shares_something_is_ended_before_the_program_begins(self):
        machine = Machine({20: [STATUS]}, ends_after=10 ** 6, theirs=1)
        run = machine.run()
        self.assertEqual((box.outcome_of(run)[0], run.stop), ("not_started", "not_apart"))
        self.assertNotIn("begin", machine.log)
        # A closed handle would let the waiting program begin.
        self.assertLess(machine.log.index("end box"), machine.log.index("close 23"))
        self.assertLess(machine.log.index("kill"), machine.log.index("close 23"))

    def test_an_error_in_the_loop_ends_everything(self):
        machine = Machine({20: [STATUS]}, ends_after=10 ** 6)
        with mock.patch.object(box, "read_status", side_effect=[{"child-pid": 7}, RuntimeError]), self.assertRaises(RuntimeError):
            machine.read = mock.Mock(side_effect=[STATUS, RuntimeError])
            machine.run()
        self.assertTrue({"end box", "kill", "close 99"} <= set(machine.log))


class OtherSystems(unittest.TestCase):
    def test_every_other_system_starts_nothing(self):
        for platform in ("win32", "darwin", "cygwin", "freebsd14"):
            self.assertIn("only for Linux", box.unsupported(platform, uid=1000) or "nothing refused")
            with self.subTest(platform=platform), mock.patch.object(box.sys, "platform", platform), \
                    mock.patch.object(box.subprocess, "Popen", side_effect=AssertionError("started")), \
                    mock.patch.object(box.tempfile, "mkdtemp", side_effect=AssertionError("made a folder")):
                self.assertEqual(run_boxed(Program("/x.py")).outcome, "not_started")

    def test_linux_without_bwrap_or_as_root(self):
        with TemporaryDirectory() as folder:
            self.assertIn("not installed", box.unsupported("linux", str(Path(folder) / "bwrap"), uid=1000))
        self.assertIn("root", box.unsupported("linux", uid=0))

    def test_a_folder_that_contains_the_home_is_too_wide(self):
        s = box.os.path.sep
        home = s + s.join(("home", "a"))
        self.assertTrue(all(box.too_wide(p, home) for p in (s, s + "home", home, home + s)))
        self.assertFalse(any(box.too_wide(p, home) for p in (s + "usr", home + s + "py", s + "hom")))

    def test_wrong_arguments(self):
        with self.assertRaises(ValueError):
            run_boxed(Program("/x.py"), require=("everything",))
        for wrong in ({"wall": 0}, {"wall": True}, {"memory": 1}, {"output": 10}, {"errors": 2.5}, {"open_files": -1}):
            with self.assertRaises(ValueError):
                Limits(**wrong)


class ReaderOption(unittest.TestCase):
    ANSWER = {"schema": "novoxpert.reader.response/1", "status": "proposed", "reason": "stub",
              "reader": {"version": "contract-stub/1"},
              "reading": {"source": "receipts", "bindings": [], "alternatives": [], "unresolved": []}}

    def read(self, report, keep=None):
        with TemporaryDirectory() as home:
            marker = Path(home) / "started.txt"
            (Path(home) / ENTRY).write_text(f"open({str(marker)!r}, 'w').close()\n", encoding="utf-8")
            with mock.patch.object(box, "run_boxed", return_value=report) as run:
                result = ErgtReader(environ={ENV: home}, timeout=5, box=box.box_for_reader(keep=keep)).read(REGION)
            self.assertFalse(marker.exists())                   # No open start, whatever the box said.
            self.assertTrue(run.call_args.args[0].whole_folder)
            self.assertEqual(run.call_args.args[2].wall, 5)
        return result

    def test_no_silent_fall_back(self):
        for report, reason in ((Report("not_started", "why"), "box_not_started: why"),
                               (Report("runner_failed", "why"), "box_failed: why"),
                               (Report("ended", "why", exit_code=0, survivors=None), "box_failed: why"),
                               (Report("stopped", "", stopped_by="time", survivors=0), "timeout"),
                               (Report("stopped", "", stopped_by="output", survivors=0), "reader_failed"),
                               (Report("ended", "", exit_code=3, survivors=0), "reader_failed")):
            result = self.read(report)
            self.assertEqual((result.provider, result.status, result.reason, result.usable),
                             ("unavailable", "unavailable", reason, False))

    def test_an_answer_from_the_box_is_validated_like_any_other(self):
        good, kept = json.dumps(self.ANSWER).encode(), []
        report = Report("ended", "", exit_code=0, survivors=0, stdout=good, stderr=b"a warning")
        self.assertTrue(self.read(report, kept.append).usable)
        self.assertEqual(kept, [report])
        self.assertEqual(self.read(Report("ended", "", exit_code=0, survivors=0, stdout=b"x")).reason, "malformed_response")

    def test_an_error_in_the_box_does_not_open_it(self):
        with TemporaryDirectory() as home, mock.patch("core.orchestration.reader.subprocess.run") as open_start:
            (Path(home) / ENTRY).write_text("", encoding="utf-8")
            result = ErgtReader(environ={ENV: home}, box=mock.Mock(side_effect=RuntimeError)).read(REGION)
        self.assertEqual(result.reason, "box_failed: RuntimeError")
        open_start.assert_not_called()

    @unittest.skipIf(box.sys.platform == "linux", "Here the box may really start.")
    def test_on_this_system_the_reading_is_unavailable(self):
        with TemporaryDirectory() as home:
            (Path(home) / ENTRY).write_text("", encoding="utf-8")
            result = ErgtReader(environ={ENV: home}, box=box.box_for_reader()).read(REGION)
        self.assertTrue(result.reason.startswith("box_not_started: the box exists only for Linux"))


if __name__ == "__main__":
    unittest.main()
