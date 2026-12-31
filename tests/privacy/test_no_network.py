# SPDX-License-Identifier: MIT
"""The core works without an account and without a network (issue #11).

Every command runs in a process of its own in which each use of a socket is written down and
refused, see offline_guard.py. A stub stands in for a local reader. All people are invented.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[2]
GUARD = Path(__file__).with_name("offline_guard.py")
LAB = "research/experiments/skill-transfer/"
CLI = "applications/cli/v3.py"
NIECE = ("--rule", "brother", "daughter", "niece")
WORKER = """import json, sys
q = json.load(sys.stdin)
text = q["region"]["text"].split()
print(json.dumps({"schema": "novoxpert.reader.response/1", "status": "proposed", "reason": "stub",
    "reader": {"version": "ergt-nt3/contract-stub", "fingerprint": "sha256:" + "0" * 64},
    "reading": {"source": q["region"]["source"], "alternatives": [], "unresolved": [], "bindings": [
        {"head": h, "relation": r, "tail": t, "span": [0, 5]} for h, r, t in zip(text[::3], text[1::3], text[2::3])]}}))
"""
CALL = "import socket\nsocket.create_connection(('127.0.0.1', 9), timeout=1)\n"
HIDDEN = "try:\n    " + CALL.replace("\n", "\n    ").rstrip() + "\nexcept OSError:\n    pass\nprint('all is well')\n"


class NoNetwork(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.attempts = self.home / "attempts.txt"

    def start(self, program, *args, **env):
        """Only what a system needs to start Python: no credential and no setting of ours can help."""
        keep = {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH"}}
        return subprocess.run([sys.executable, "-B", str(GUARD), str(self.attempts), str(ROOT / program), *map(str, args)],
                              cwd=ROOT, env=dict(keep, **env), capture_output=True, text=True, timeout=600)

    def tried(self):
        return self.attempts.read_text(encoding="utf-8").splitlines() if self.attempts.exists() else []

    def run_offline(self, program, *args, **env):
        run = self.start(program, *args, **env)
        self.assertEqual(self.tried(), [], f"{program} {args[:1]} tried to use the network")
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        return run.stdout

    def cli(self, who, op, *args, **env):
        return json.loads(self.run_offline(CLI, op, "--world", self.home / (who + ".sqlite3"), *args, **env))

    # What has to work without a network -----------------------------------------------------------------
    def test_the_world_model_trial(self):
        self.assertTrue(self.run_offline("core/world-model/trial.py").strip())

    def test_the_two_peer_demo(self):
        self.assertTrue(self.run_offline(LAB + "graph.py", "demo").strip())

    def test_the_strategy_replay_check(self):
        self.assertTrue(self.run_offline(LAB + "lab/strategy_replay.py", "--check").strip())

    def test_the_commands_that_people_use(self):
        """Alice reads a story, asks, learns a rule, shares it and takes it back. Ben receives both files."""
        (self.home / "ergt_reader.py").write_text(WORKER, encoding="utf-8")
        for who, people in (("alice", ("Ava", "Ben", "Cleo")), ("ben", ("Gina", "Hugo", "Iris"))):
            a, b, c = people
            read = self.cli(who, "read", "kinship_text", "--source", "one", "--text", f"{a} brother {b} {b} daughter {c}",
                            NOVOX_ERGT_HOME=str(self.home))
            self.assertEqual(read["stored"]["imported"], 2, read)      # The stub ran, as a program of its own.
            for edge in ((a, "brother", b), (b, "daughter", c)):
                self.cli(who, "confirm", "--source", "one", "--relation", *edge, "--by", who)
            self.assertEqual(self.cli(who, "ask", "--question", a, c)["status"], "missing")
        self.assertEqual(self.cli("alice", "pursue", "--question", "Ava", "Cleo", "--budget", "2")["status"], "asked")
        self.cli("alice", "teach", *NIECE, "--story", "one", "--by", "Omid")
        self.assertEqual(self.cli("alice", "ask", "--question", "Ava", "Cleo")["relation"], "niece")

        lesson, takeback = self.home / "lesson.json", self.home / "takeback.json"
        self.cli("alice", "share", *NIECE, "--as", "alice", "--out", lesson)
        self.assertEqual(self.cli("ben", "receive", "--file", lesson, "--from", "alice")["status"], "preview")
        self.assertEqual(self.cli("ben", "receive", "--file", lesson, "--from", "alice", "--accept")["status"], "received")
        self.assertEqual(self.cli("ben", "ask", "--question", "Gina", "Iris")["relation"], "niece")
        self.cli("alice", "withdraw", *NIECE[:3], "--by", "Omid")
        self.assertEqual(self.cli("alice", "ask", "--question", "Ava", "Cleo")["status"], "missing")
        self.cli("alice", "share", *NIECE, "--as", "alice", "--withdraw", "--out", takeback)
        self.cli("ben", "receive", "--file", takeback, "--from", "alice", "--accept")
        self.assertEqual(self.cli("ben", "ask", "--question", "Gina", "Iris")["status"], "missing")

    # The guard notices a network call ---------------------------------------------------------------------
    def plant(self, name, text):
        path = self.home / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_a_planted_call_is_refused_and_written_down(self):
        run = self.start(self.plant("call.py", CALL))
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("no network in this test", run.stderr)
        self.assertTrue(self.tried())

    def test_a_planted_call_counts_although_the_program_hides_the_error(self):
        path = self.plant("hidden.py", HIDDEN)
        run = self.start(path)
        self.assertEqual((run.returncode, run.stdout.strip()), (0, "all is well"))     # The exit code alone would say nothing.
        self.assertTrue(self.tried())
        with self.assertRaisesRegex(AssertionError, "tried to use the network"):
            self.run_offline(path)

    def test_a_planted_call_in_the_reader_that_a_command_starts(self):
        (self.home / "ergt_reader.py").write_text(HIDDEN.replace("print('all is well')\n", "") + WORKER, encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "tried to use the network"):
            self.cli("alice", "read", "kinship_text", "--source", "one", "--text", "Ava brother Ben",
                     NOVOX_ERGT_HOME=str(self.home))

    def test_looking_up_a_name_or_starting_another_program_counts_too(self):
        for name, text in (("name", "import socket\nsocket.getaddrinfo('localhost', 80)\n"),
                           ("other", "import subprocess\nsubprocess.run(['git', '--version'])\n"),
                           ("inline", "import subprocess, sys\nsubprocess.run([sys.executable, '-c', 'pass'])\n"),
                           ("shell", "import os\nos.system('echo')\n")):
            with self.subTest(name):
                self.attempts.unlink(missing_ok=True)
                self.assertNotEqual(self.start(self.plant(name + ".py", text)).returncode, 0)
                self.assertEqual(len(self.tried()), 1)


if __name__ == "__main__":
    unittest.main()
