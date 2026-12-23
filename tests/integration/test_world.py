# SPDX-License-Identifier: MIT
"""G4: shadow import of an M1 journal into the design 3.0 world journal.

The legacy fixture is written through the real M1 API into a temporary folder.
Nothing here opens a user store.
"""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest

from core.orchestration.journal import Journal
from core.orchestration.world import (Key, SourceDrift, UnsupportedWorld, World, WorldError,
                                      source_identity)

ROOT = Path(__file__).resolve().parents[2]
OWNER = "owner-a"


def receipt(status="confirmed", against=None, scope=None, skill="read_schema"):
    return {"v": 1, "skill": skill, "contract": "c-" + skill, "worker": "w",
            "verifier": "catalogue-v1", "status": status, "charged": 1,
            "scope": scope, "against": against}


def legacy_fixture(path):
    """Ten events: seven accepted receipts, one accepted rejection, two stale writes."""
    with Journal(path) as journal:
        for i in range(7):
            journal.append(OWNER, "t1", f"step-{i}", journal.head(OWNER), receipt())
        journal.append(OWNER, "t1", "step-7", journal.head(OWNER),
                       receipt("rejected", "compact", "identifier/leading_zero=True", "check"))
        journal.append(OWNER, "t2", "step-0", 0, receipt())  # stale expected revision
        journal.append(OWNER, "t2", "step-1", 0, receipt())
        journal.audit(OWNER)


def file_digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def legacy_events(path):
    with Journal(path) as journal:
        return journal.events(OWNER)


class Import(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)  # Runs last, after any open world is closed.
        self.legacy = Path(self.tmp.name) / "m1.sqlite"
        legacy_fixture(self.legacy)
        self.protected = file_digest(self.legacy)
        self.events = legacy_events(self.legacy)
        self.identity = source_identity(self.events)

    def world(self, name="world.sqlite"):
        return World(Path(self.tmp.name) / name)

    def run_import(self, world, import_id="first", **options):
        return world.import_journal(self.events, owner=OWNER, store="m1-local",
                                    source_identity=self.identity, import_id=import_id,
                                    batch=3, **options)

    def test_counts_reconcile_and_repeat_adds_nothing(self):
        with self.world() as world:
            counts = self.run_import(world)
            self.assertEqual(counts["input"], 10)
            self.assertEqual(counts["input"], counts["imported"] + counts["already_seen"]
                             + counts["quarantined"] + counts["excluded"])
            self.assertEqual((counts["imported"], counts["quarantined"]), (8, 2))
            state = world.state_digest(OWNER)
            stored = world.counts()
            again = self.run_import(world, "repeat")
            self.assertEqual((again["imported"], again["already_seen"], again["quarantined"]),
                             (0, 8, 2))
            self.assertEqual(world.counts(), stored)  # No double support, no duplicate quarantine.
            self.assertEqual(world.state_digest(OWNER), state)
            self.assertEqual(self.run_import(world), counts)  # Finished checkpoint is final.
            kinds = sorted(r["kind"] for r in world.project(OWNER)["records"])
            self.assertEqual(kinds.count("objection"), 1)

    def test_interrupted_import_resumes_to_the_same_state(self):
        with self.world("clean.sqlite") as clean:
            self.run_import(clean)
            expected = clean.state_digest(OWNER)
        world = self.world()
        calls = []

        def crash():
            calls.append(1)
            if len(calls) == 2:  # Fail inside the second batch, after its writes.
                raise RuntimeError("simulated power loss")

        world._before_commit = crash
        with self.assertRaises(RuntimeError):
            self.run_import(world)
        world.close()
        with self.world() as world:  # A restart sees only committed batches.
            self.assertEqual(world.counts()["records"], 3)
            counts = self.run_import(world)
            self.assertEqual(world.state_digest(OWNER), expected)
            self.assertEqual((counts["imported"], counts["quarantined"]), (8, 2))

    def test_new_process_reopens_the_same_semantic_state(self):
        path = Path(self.tmp.name) / "world.sqlite"
        with World(path) as world:
            self.run_import(world)
            expected = world.state_digest(OWNER)
        code = ("import sys;sys.path.insert(0,sys.argv[2]);"
                "from core.orchestration.world import World;"
                "print(World(sys.argv[1]).state_digest('owner-a'))")
        out = subprocess.run([sys.executable, "-B", "-c", code, str(path), str(ROOT)],
                             capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(out, expected)

    def test_source_drift_is_refused(self):
        world = self.world()
        self.addCleanup(world.close)
        calls = []

        def stop():
            calls.append(1)
            if len(calls) == 2:  # The first batch and its checkpoint are committed.
                raise RuntimeError("stop")

        world._before_commit = stop
        with self.assertRaises(RuntimeError):
            self.run_import(world)
        world._before_commit = None
        with Journal(self.legacy) as journal:  # The source gains an event meanwhile.
            journal.append(OWNER, "t3", "step-0", journal.head(OWNER), receipt())
        self.events = legacy_events(self.legacy)
        changed = source_identity(self.events)
        with self.assertRaises(SourceDrift):
            world.import_journal(self.events, owner=OWNER, store="m1-local",
                                 source_identity=changed, import_id="first")

    def test_legacy_store_untouched_and_old_client_still_works(self):
        with self.world() as world:
            self.run_import(world)
            new = Key(OWNER, "v3-native", "novoxpert.world.v1", "lesson-1", 1)
            world.admit(new, "lesson", "lessons", {"rule": "x"}, {"provider": "owner"})
            delta = world.rollback_delta(OWNER)
        self.assertEqual(file_digest(self.legacy), self.protected)
        # Disable the new route: the old client reopens and replays its own fixture.
        with Journal(self.legacy) as journal:
            journal.audit(OWNER)
            self.assertEqual(len(journal.replay(OWNER)), 1)
        self.assertEqual(delta, {"compatible": 8, "incompatible_preserved": 1,
                                 "lossless_downgrade": False})

    def test_unknown_schema_and_conflicts(self):
        bad = Path(self.tmp.name) / "foreign.sqlite"
        with self.assertRaises(UnsupportedWorld):
            World(self.legacy)  # An M1 journal is not a world journal.
        with World(bad) as world:
            world._db.execute("UPDATE meta SET value='novoxpert.world.v9' WHERE key='schema'")
        with self.assertRaises(UnsupportedWorld):
            World(bad)
        with self.world() as world:
            key = Key(OWNER, "peer-1", "novoxpert.lesson/1", "rule", 1)
            self.assertEqual(world.admit(key, "lesson", "s", {"a": 1}, {"provider": "p"}).outcome,
                             "imported")
            self.assertEqual(world.admit(key, "lesson", "s", {"a": 2}, {"provider": "p"}).outcome,
                             "conflict")
            self.assertEqual(world.admit(key, "lesson", "s", {"a": 2}, {"provider": "p"}).outcome,
                             "conflict")
            self.assertEqual(world.counts()["quarantine"], 1)  # Replay does not duplicate.
            self.assertEqual(world.project(OWNER)["records"][0]["state"], "disputed")
            with self.assertRaises(WorldError):
                world.admit(key, "lesson", "s", {"a": 1}, {})  # Provenance is mandatory.


class Withdrawal(unittest.TestCase):
    def test_older_copy_cannot_revive_and_independent_support_survives(self):
        with World(":memory:") as world:
            def lesson(origin, revision, value="guard"):
                key = Key(OWNER, origin, "novoxpert.lesson/1", "issuer-guard", revision)
                return key, world.admit(key, "lesson", "lessons", {"rule": value},
                                        {"provider": origin})
            k1, _ = lesson("publisher-a", 1)
            k2, _ = lesson("publisher-a", 2, "guard v2")
            other, _ = lesson("publisher-b", 1)
            gone = world.withdraw(OWNER, "publisher-a", "publisher-a/issuer-guard", 2)
            self.assertEqual(set(gone), {k1.text, k2.text})
            # A late, older copy arrives after the withdrawal and stays inactive.
            self.assertEqual(lesson("publisher-a", 1)[1].outcome, "withdrawn")
            self.assertEqual(world.admit(Key(OWNER, "publisher-a", "novoxpert.lesson/1",
                                             "issuer-guard", 2), "lesson", "lessons",
                                         {"rule": "different"}, {"provider": "a"}).outcome,
                             "withdrawn")
            active = world.project(OWNER, "lessons")["records"]
            self.assertEqual([r["origin"] for r in active], ["publisher-b"])
            self.assertEqual(world.withdraw(OWNER, "publisher-a", "publisher-a/issuer-guard", 1),
                             ())  # Out-of-order lower withdrawal changes nothing.
            # Promotion needs a different origin.
            check = Key(OWNER, "local-worker", "novoxpert.world.v1", "check-1", 1)
            world.admit(check, "observation", "lessons-check", {"ok": True},
                        {"provider": "local-worker"}, "supported")
            world.promote(other, check)
            self.assertEqual(world.project(OWNER, "lessons")["records"][0]["state"], "supported")
            new = lesson("publisher-a", 3, "guard v3")[1]
            self.assertEqual(new.outcome, "imported")  # A higher revision starts again.


if __name__ == "__main__":
    unittest.main()
