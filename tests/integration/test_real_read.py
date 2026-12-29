# SPDX-License-Identifier: MIT
"""The ordinary "read" request, from the command line to a stored relation and an answer.

A stub worker written into a temporary folder stands in for a local install. It claims
the family name the command expects and says "contract-stub" in its version. Nothing here
runs or measures ERGT.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from adapters.readers.world_bridge import relations, store_reading
from applications.cli import v3
from applications.cli.editor_worker import handle as editor_handle
from core.orchestration.composition import learn_rule
from core.orchestration.reader import (ENTRY, ENV, ENV_PYTHON, Binding, FixtureReader, ReadResult,
                                       Reading, Region)
from core.orchestration.world import Key, World

ROOT = Path(__file__).resolve().parents[2]
TEXT = "[Ava] planted beans beside her brother [Ben]. [Ben] later showed them to his daughter [Cleo]."
CONTEXT = {"genders": {"Ava": "female", "Ben": "male", "Cleo": "female"}, "question": ["Ava", "Cleo"]}
EDGES = [("Ava", "brother", "Ben"), ("Ben", "daughter", "Cleo")]
PROFILE = {"requested": "OPTIMIZED", "used": "OPTIMIZED", "reason": "requested", "fallback": False,
           "error_type": None, "threads": 2, "closure_calls": 3, "closure_function": "stub.closure",
           "steps_executed": 12}
FALLBACK = dict(PROFILE, used="REFERENCE", reason="optimized_path_failed", fallback=True,
                error_type="RuntimeError")
# Reads reply.json beside itself, so one install can answer differently from call to call.
WORKER = """import json, pathlib, sys, time
q = json.load(sys.stdin)
r = json.loads((pathlib.Path(__file__).parent / "reply.json").read_text())
time.sleep(r.pop("sleep", 0))
if r.pop("crash", False):
    raise SystemExit(3)
if r.get("reading"):
    r["reading"]["source"] = q["region"]["source"]
print(json.dumps(r))
"""


def reply(task="kinship_text", edges=EDGES, status="proposed", reason="stub", profile=None, decision=None,
          version=None, **extra):
    reader = {"version": version or v3.READ_TASKS[task] + "/contract-stub", "fingerprint": "sha256:" + "0" * 64}
    if profile is not None:
        reader["profile"] = profile
    if decision is not None:
        reader["decision"] = decision
    body = {"source": "", "alternatives": [], "unresolved": [], "bindings": [
        {"head": h, "relation": r, "tail": t, "span": [0, 5]} for h, r, t in edges]}
    return dict({"schema": "novoxpert.reader.response/1", "status": status, "reason": reason,
                 "reader": reader, "reading": body if status == "proposed" else None}, **extra)


class RealRead(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.home.mkdir()
        self.world = str(Path(tmp.name) / "world.sqlite3")
        self.environ = {ENV: str(self.home)}
        (self.home / ENTRY).write_text(WORKER, encoding="utf-8")

    def ask(self, answer=None, environ=None, **fields):
        if answer is not None:
            (self.home / "reply.json").write_text(json.dumps(answer), encoding="utf-8")
        request = {"v": 1, "op": "read", "task": "kinship_text", "text": TEXT, "context": CONTEXT}
        request.update(fields)
        return v3.handle(request, self.environ if environ is None else environ)

    def cli(self, *args, answer=None, environ=None, **options):
        if answer is not None:
            (self.home / "reply.json").write_text(json.dumps(answer), encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if k not in (ENV, ENV_PYTHON)}
        env.update(self.environ if environ is None else environ)
        return subprocess.run([sys.executable, "-B", str(ROOT / "applications/cli/v3.py"), "read", *args],
                              capture_output=True, text=True, timeout=60, env=env, **options)

    def rows(self, scope="kinship_text"):
        with World(self.world) as w:
            return [r[:3] for r in relations(w, v3.OWNER, scope, supported_only=False)]

    # What a reader reports ---------------------------------------------------
    def test_optimized_run_is_shown_and_kept_as_provenance(self):
        out = self.ask(reply(profile=PROFILE), world=self.world)
        self.assertEqual((out["ok"], out["provider"], out["reader"], out["status"], out["reason"]),
                         (True, "ergt", "ergt-nt3/contract-stub", "proposed", "stub"))
        self.assertEqual((out["profile"], out["profile_note"]),
                         (PROFILE, "OPTIMIZED was requested and used."))
        self.assertEqual((out["stored"]["imported"], out["stored"]["persisted"]), (2, True))
        self.assertEqual(self.rows(), EDGES)
        with World(self.world) as w:
            stored = [json.loads(p) for p, in w._db.execute("SELECT provenance FROM records")]
        self.assertEqual([p["profile"] for p in stored], [PROFILE, PROFILE])

    def test_fallback_is_said_in_words(self):
        out = self.ask(reply(profile=FALLBACK))
        self.assertTrue(out["ok"])
        self.assertEqual(out["profile"]["used"], "REFERENCE")
        self.assertEqual(out["profile_note"],
                         "Fallback: OPTIMIZED was requested, REFERENCE was used (RuntimeError).")
        other = self.ask(reply(profile=dict(PROFILE, used="REFERENCE", reason="not_for_this_task")))
        self.assertEqual(other["profile_note"],
                         "OPTIMIZED was requested, REFERENCE was used (not_for_this_task).")

    def test_a_reader_without_a_profile_still_works(self):
        out = self.ask(reply())
        self.assertEqual((out["ok"], out["profile"]), (True, "not reported"))

    def test_a_malformed_profile_refuses_the_reading(self):
        out = self.ask(reply(profile=dict(PROFILE, threads="2")), world=self.world)
        self.assertEqual((out["ok"], out["provider"], out["reason"], out["profile"]),
                         (False, "unavailable", "malformed_profile", "not reported"))
        self.assertFalse(Path(self.world).exists())

    def test_decision_of_a_two_way_problem_is_shown(self):
        decision = {"answer": "candidate_a", "candidate_costs": [3.5, None]}
        out = self.ask(reply("a3_problem_text", decision=decision, profile=PROFILE),
                       task="a3_problem_text", text="nodes a b", context={})
        self.assertEqual((out["ok"], out["decision"]), (True, decision))
        self.assertNotIn("answer", out)

    # Failure is visible ------------------------------------------------------
    def test_missing_worker_refuses_with_its_reason(self):
        for environ, reason in (({}, "not_configured"), ({ENV: "relative"}, "home_not_absolute"),
                                ({ENV: self.world}, "not_installed"),
                                (dict(self.environ, **{ENV_PYTHON: self.world}), "launch_failed")):
            with self.subTest(reason=reason):
                out = self.ask(environ=environ)
                self.assertEqual((out["ok"], out["provider"], out["status"], out["reason"]),
                                 (False, "unavailable", "unavailable", reason))
                self.assertNotIn("reading", out)

    def test_command_line_exit_codes_and_reason(self):
        args = ("kinship_text", "--text", TEXT, "--gender", "Ava=female", "--question", "Ava", "Cleo")
        good = self.cli(*args, answer=reply(profile=PROFILE))
        self.assertEqual((good.returncode, json.loads(good.stdout)["profile"]), (0, PROFILE), good.stderr)
        for answer, reason in ((reply(status="unsupported_task", reason="input_refused"), "input_refused"),
                               (reply(profile={}), "malformed_profile"), (dict(reply(), crash=True), "reader_failed")):
            with self.subTest(reason=reason):
                bad = self.cli(*args, answer=answer)
                self.assertEqual((bad.returncode, json.loads(bad.stdout)["reason"]), (1, reason))
                self.assertIn(reason, bad.stderr)
        gone = self.cli(*args, environ={})
        self.assertEqual((gone.returncode, json.loads(gone.stdout)["reason"]), (1, "not_configured"))

    def test_text_from_a_file_or_standard_input(self):
        path = self.home / "story.txt"
        path.write_text(TEXT, encoding="utf-8-sig")
        a = self.cli("kinship_text", "--text-file", str(path), answer=reply())
        b = self.cli("kinship_text", "--text-file", "-", input=TEXT)
        self.assertEqual((a.returncode, a.stdout), (0, b.stdout), a.stderr + b.stderr)
        self.assertEqual(self.cli("kinship_text", "--text-file", str(path) + ".none").returncode, 2)

    def test_timeout_is_reported_and_can_be_raised(self):
        slow = dict(reply(), sleep=1.5)
        self.assertEqual(self.ask(slow, timeout=0.3)["reason"], "timeout")
        self.assertTrue(self.ask(slow, timeout=30)["ok"])
        with mock.patch.object(v3, "ErgtReader", wraps=v3.ErgtReader) as made:
            self.ask(reply())
            self.assertEqual(made.call_args.kwargs["timeout"], 180)
        for value in (0, -1, 3601, True, "60", float("nan")):
            with self.assertRaises(ValueError):
                self.ask(timeout=value)

    # Nothing stands in -------------------------------------------------------
    def test_no_fixture_can_be_selected_or_substituted(self):
        for extra in ({"reader": "fixture"}, {"reader": "real"}, {"fixture": {}}):
            with self.assertRaises(ValueError):
                self.ask(reply(), **extra)
        self.assertEqual(self.cli("kinship_text", "--text", TEXT, "--reader", "fixture").returncode, 2)
        with mock.patch.object(FixtureReader, "read", side_effect=AssertionError("fixture used")), \
                mock.patch.object(v3, "fixture_for", side_effect=AssertionError("fixture built")):
            self.assertEqual(self.ask(environ={})["provider"], "unavailable")
            self.assertEqual(self.ask(reply())["provider"], "ergt")

    def test_another_program_in_the_folder_is_refused_by_its_own_name(self):
        for version in ("ast-baseline/1", "fixture/1", "ergt-a3/contract-stub", "ergt-nt3", "contract-stub/1"):
            with self.subTest(version=version):
                out = self.ask(reply(version=version), world=self.world)
                self.assertEqual((out["ok"], out["provider"], out["status"], out["reason"], out["reader"]),
                                 (False, "unavailable", "incompatible", "reader_identity", version))
        unsigned = reply()
        del unsigned["reader"]["fingerprint"]
        self.assertEqual(self.ask(unsigned)["reason"], "reader_identity")
        self.assertFalse(Path(self.world).exists())
        # The repository's own parser, copied into the folder, does not read these tasks either.
        (self.home / ENTRY).write_bytes((ROOT / "adapters/readers/ast_baseline.py").read_bytes())
        self.assertFalse(self.ask()["ok"])

    # The graph ---------------------------------------------------------------
    def confirm(self):
        """An independent, invented check supports every relation of the reading."""
        with World(self.world) as w:
            for i, row in enumerate(relations(w, v3.OWNER, "kinship_text", supported_only=False)):
                seen = Key(v3.OWNER, "inspector", "novoxpert.check/1", str(i), 1)
                w.admit(seen, "observation", "kinship_text", {"confirmed": row[3]},
                        {"provider": "local-verifier"}, "supported")
                w.promote(Key(*json.loads(row[3])), seen)

    def teach(self, scope="kinship_text"):
        with World(self.world) as w:
            return learn_rule(w, v3.OWNER, scope, ("brother", "daughter"), "niece", {"case": "bench"}, "bench")

    def test_a_proposal_says_that_a_longer_path_was_not_looked_at(self):
        people = ["Ava", "Ben", "Dora", "Emil", "Finn", "Cleo"]
        row = [(a, "sibling", b) for a, b in zip(people, people[1:])]
        out = self.ask(reply(edges=row), text=" and ".join(f"[{p}]" for p in people), world=self.world)
        self.assertEqual((out["proposal"]["status"], out["proposal"]["search_limit"]["links"]), ("missing", 4))
        self.assertNotIn("search_limit", out["answer"])                  # No relation of it is supported yet.

    def test_a_proposal_is_never_shown_as_the_answer(self):
        out = self.ask(reply(), world=self.world)
        self.assertEqual((out["answer"]["status"], out["proposal"]["missing"]),
                         ("missing", [["brother", "daughter"]]))
        self.teach()
        out = self.ask(world=self.world)
        self.assertEqual((out["answer"]["status"], out["proposal"]["relation"]), ("missing", "niece"))
        self.confirm()
        out = self.ask(world=self.world)
        self.assertEqual((out["answer"]["status"], out["answer"]["relation"]), ("answered", "niece"))

    def test_wrong_scope_gives_no_rule_and_no_relation(self):
        self.ask(reply(), world=self.world)
        self.teach("another-family")
        self.confirm()
        self.assertEqual(self.ask(world=self.world)["answer"]["status"], "missing")
        self.assertEqual(self.ask(world=self.world, scope="another-family")["answer"]["status"], "missing")

    def test_restart_keeps_the_answer_and_withdrawal_removes_it(self):
        self.ask(reply(), world=self.world)
        self.confirm()
        rule = self.teach()
        args = ("kinship_text", "--text", TEXT, "--question", "Ava", "Cleo", "--world", self.world)
        first, second = (json.loads(self.cli(*args).stdout) for _ in range(2))   # two new processes
        self.assertEqual((first["answer"]["relation"], first["stored"]["already_seen"]), ("niece", 2))
        self.assertEqual(first, second)
        with World(self.world) as w:
            w.withdraw(v3.OWNER, rule.store, rule.store + "/" + rule.record, rule.revision)
            key = relations(w, v3.OWNER, "kinship_text")[0][3]
        self.assertEqual(self.ask(world=self.world)["answer"]["missing"], [["brother", "daughter"]])
        owner, store, _, record, revision = json.loads(key)
        with World(self.world) as w:
            w.withdraw(owner, store, store + "/" + record, revision)
        out = self.ask(world=self.world)                    # Reading again cannot bring it back.
        self.assertEqual((out["ok"], out["stored"]["withdrawn"], out["stored"]["already_seen"]), (True, 1, 1))
        self.assertEqual((out["proposal"]["status"], len(self.rows())), ("missing", 1))

    def test_another_profile_adds_no_record_and_no_conflict(self):
        self.ask(reply(profile=PROFILE), world=self.world)
        self.confirm()
        for profile in (FALLBACK, dict(PROFILE, used="REFERENCE", requested="REFERENCE"), None):
            out = self.ask(reply(profile=profile), world=self.world)
            self.assertEqual((out["ok"], out["stored"]["already_seen"], out["stored"]["conflict"]), (True, 2, 0))
        with World(self.world) as w:
            self.assertEqual([r[:3] for r in relations(w, v3.OWNER, "kinship_text")], EDGES)
            self.assertEqual(w.counts()["quarantine"], 0)

    def test_conflicting_content_is_reported_and_not_merged(self):
        self.ask(reply(), world=self.world, source="story")
        out = self.ask(world=self.world, source="story", text=TEXT + " They waved.")
        self.assertEqual((out["ok"], out["stored"]["conflict"], out["stored"]["reason"]),
                         (False, 2, "conflicting_record"))
        self.assertTrue(self.ask(world=self.world, text=TEXT + " They waved.")["ok"])   # own default source

    def test_without_a_world_nothing_is_persisted(self):
        out = self.ask(reply())
        self.assertEqual((out["stored"]["persisted"], out["stored"]["imported"]), (False, 2))
        self.assertEqual(sorted(p.name for p in self.home.parent.iterdir()), ["home"])

    def test_an_unusable_world_stops_before_the_reader(self):
        Path(self.world).write_text("not a database, only text that is long enough to be read as one")
        with mock.patch.object(v3.ErgtReader, "read", side_effect=AssertionError("reader started")):
            self.assertEqual(self.ask(world=self.world)["reason"], "world_unusable")
            self.assertEqual(self.ask(world=str(self.home / "no" / "w.sqlite3"))["reason"], "world_unusable")
            with self.assertRaises(ValueError):
                self.ask(world="relative.sqlite3")

    def test_malformed_requests_are_refused(self):
        for bad in ({"task": "shop_receipts"}, {"task": None}, {"text": " "}, {"text": 3}, {"scope": 3},
                    {"context": {"answer": "niece"}}, {"context": {"question": ["Ava"]}},
                    {"context": {"question": ["Ava", "Ava"]}}, {"context": {"genders": ["Ava"]}},
                    {"task": "a3_problem_text"}):               # carries kinship context
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.ask(reply(), **bad)

    # Status and the shared handler -------------------------------------------
    def test_status_says_whether_a_reader_is_installed(self):
        none = v3.handle({"v": 1, "op": "status"}, {})["configured_reader"]
        self.assertEqual((none["installed"], none["provider"], none["reason"]), (False, "none", "not_configured"))
        self.assertIn("No ERGT reader is installed", none["note"])
        some = v3.handle({"v": 1, "op": "status"}, self.environ)["configured_reader"]
        self.assertEqual((some["installed"], some["provider"], some["verified"]), (True, "ergt", False))

    def test_editor_worker_function_returns_the_same_result(self):
        """The Python worker only. The VS Code extension has no read command."""
        request = {"v": 1, "op": "read", "task": "kinship_text", "text": TEXT, "context": CONTEXT}
        direct = self.ask(reply(profile=PROFILE))
        with mock.patch.dict(os.environ, self.environ):
            shared = editor_handle({"v": 1, "op": "v3", "scope": "0" * 64, "request": request}, Path("unused"))
        self.assertEqual(shared["result"], direct)


class ProfileInTheBridge(unittest.TestCase):
    def test_a_changed_score_is_quarantined_not_duplicated(self):
        """Two profiles that disagree on content are a finding. The journal keeps it visible."""
        region = Region("s", "a feeds b", "invented")

        def result(score, profile):
            reading = Reading("s", (Binding("a", "b", "feeds", (0, 9), score),))
            return ReadResult("ergt", "proposed", "r", "stub/1", None, reading, profile)
        with World(":memory:") as w:
            outcomes = [store_reading(w, "me", "x", region, result(*pair)).outcomes for pair in
                        ((0.5, PROFILE), (0.5, FALLBACK), (0.25, FALLBACK))]
            self.assertEqual(outcomes, [("imported",), ("already_seen",), ("conflict",)])
            self.assertEqual(w.counts()["records"], 1)
            self.assertEqual(relations(w, "me", "x", supported_only=False), [])


if __name__ == "__main__":
    unittest.main()
