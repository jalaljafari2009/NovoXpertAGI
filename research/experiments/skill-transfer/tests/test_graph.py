"""Exercise the offline protocol using only invented data."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import graph as g

EXAMPLES = g.ROOT / "examples"
OPS = ("ascii_digits", "drop_spaces")
SID = "skill/ascii_digits+drop_spaces"


class GraphTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.db = g.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_infer_shortest_compatible_recipe(self):
        self.assertEqual(g.infer(g.cases(EXAMPLES / "author.json")), OPS)
        self.assertEqual(g.infer(g.cases(EXAMPLES / "boundary.json")), ("ascii_digits",))
        self.assertEqual(g.transform("\u06f0\u06f0 \u0667\u06f2", OPS), "0072")
        self.assertEqual(g.transform("\u06f0\u06f3 \u06f1\u06f4", OPS[:1]), "03 14")

    def test_ambiguous_identity_and_unsolved_leave_no_history(self):
        for pairs in ([["Hello", "Hello"]], [["X", "something else"]]):
            with self.assertRaises(ValueError):
                g.learn(self.db, pairs)
        self.assertEqual(g.graph(self.db), {"nodes": {}, "edges": []})

    def test_reject_invalid_suites(self):
        path = self.folder / "cases.json"
        for invalid in ([], [["a"]], [["a", 3]], [["x" * 1025, "y"]], [["a", "b"]] * 129):
            path.write_text(json.dumps(invalid), encoding="utf-8")
            with self.assertRaises(ValueError):
                g.cases(path)

    def test_direct_calls_refuse_empty_evidence(self):
        for pairs in ([], ()):
            with self.assertRaises(ValueError):
                g.check(pairs, OPS)
            with self.assertRaises(ValueError):
                g.learn(self.db, pairs)
            with self.assertRaises(ValueError):
                g.replay(self.db, g.packet(OPS, "pass"), pairs)
        self.assertEqual(g.graph(self.db)["nodes"], {})

    def test_private_examples_stay_out_of_storage_and_transfer(self):
        run, _ = g.learn(self.db, [["private-id-\u06f9 \u06f2", "private-id-92"]])
        body = g.preview(self.db, run)
        self.assertEqual(json.loads(body), {"format": "osg-text-1", "ops": list(OPS), "verdict": "pass"})
        self.assertNotIn("private-id", "".join(self.db.iterdump()))
        self.assertNotIn("private-id", json.dumps(g.graph(self.db)))

    def test_peer_report_never_overrides_local_evidence(self):
        peer = g.cases(EXAMPLES / "peer.json")
        boundary = g.cases(EXAMPLES / "boundary.json")
        first, result = g.replay(self.db, g.packet(OPS, "fail"), peer)
        self.assertEqual(result, "pass")
        self.assertEqual(g.graph(self.db)["nodes"][SID]["status"], "local-pass")
        self.assertEqual(g.preview(self.db, first), g.packet(OPS, "pass"))
        second, result = g.replay(self.db, g.packet(OPS, "pass"), boundary)
        self.assertEqual(result, "fail")
        self.assertEqual(g.preview(self.db, second), g.packet(OPS, "fail"))
        g.replay(self.db, g.packet(OPS, "pass"), peer)
        view = g.graph(self.db)
        self.assertEqual(view["nodes"][SID]["status"], "review")
        self.assertEqual(view["nodes"]["run/1"]["reported"], "fail")
        self.assertEqual(view["nodes"]["run/2"]["reported"], "pass")
        steps = [(e["position"], e["target"]) for e in view["edges"] if e["source"] == SID]
        self.assertEqual(steps, [(1, "op/ascii_digits"), (2, "op/drop_spaces")])
        self.assertEqual([e["relation"] for e in view["edges"] if e["target"] == SID],
                         ["pass", "fail", "pass"])

    def test_no_malformed_or_extended_packets(self):
        body = g.packet(OPS, "pass")
        invalid = [
            b"", b"\xff", b" " * 257, b"{", b"null", body.rstrip(), body + b" ",
            body.replace(b"osg-text-1", b"osg-text-2"),
            body.replace(b"drop_spaces", b"ascii_digits"),
            body.replace(b"drop_spaces", b"run_script"),
            body.replace(b"pass", b"unknown"),
            body.replace(b"{", b'{"extra":"private",'),
            body.replace(b"{", b'{"verdict":"fail",'),
        ]
        for data in invalid:
            with self.subTest(data=data), self.assertRaises(ValueError):
                g.replay(self.db, data, [["\u06f1", "1"]])
        self.assertEqual(g.graph(self.db)["nodes"], {})

    def test_approval_binds_bytes_and_existing_file_is_kept(self):
        path = self.folder / "record.packet"
        data = g.packet(OPS, "pass")
        approval = g.receipt(data)
        for changed in (g.packet(OPS, "fail"), g.packet(OPS[:1], "pass")):
            with self.assertRaises(ValueError):
                g.export(changed, path, approval)
        self.assertFalse(path.exists())
        g.export(data, path, approval)
        replacement = g.packet(OPS, "fail")
        with self.assertRaises(FileExistsError):
            g.export(replacement, path, g.receipt(replacement))
        self.assertEqual(path.read_bytes(), data)

    def test_observations_stay_local_and_never_vote_on_skills(self):
        for code in (0, 2, 1):
            g.observe(self.db, 7, code)
        view = g.graph(self.db)
        self.assertEqual([x["target"] for x in view["edges"]], ["suite/7"] * 3)
        self.assertEqual(view["nodes"]["observation/2"]["exit_code"], 2)
        self.assertFalse(any(n["kind"] == "skill" for n in view["nodes"].values()))
        with self.assertRaises(ValueError):
            g.preview(self.db, 1)
        for args in ((0, 0), (1, 256), (2, -1), ("private", 1)):
            with self.assertRaises(ValueError):
                g.observe(self.db, *args)

    def test_cli_two_databases_and_feedback(self):
        def run(db, *args, code=0):
            command = [sys.executable, "-B", str(g.ROOT / "graph.py"), "--db", db, *args]
            result = subprocess.run(command, cwd=self.folder, capture_output=True, text=True)
            self.assertEqual(result.returncode, code, result.stderr)
            return result.stdout

        def share(db, number, dest):
            preview = run(db, "preview", number)
            run(db, "export", number, dest, "--approve", preview.split()[-1])
            self.assertEqual((self.folder / dest).read_text(), preview.splitlines()[0] + "\n")

        a, b = "author.sqlite", "peer.sqlite"
        run(a, "learn", EXAMPLES / "author.json")
        share(a, "1", "out.packet")
        run(b, "replay", "out.packet", EXAMPLES / "peer.json")
        run(b, "replay", "out.packet", EXAMPLES / "boundary.json", code=1)
        share(b, "2", "back.packet")
        self.assertEqual(json.loads(run(a, "show"))["nodes"][SID]["status"], "local-pass")
        run(a, "replay", "back.packet", EXAMPLES / "boundary.json", code=1)
        self.assertEqual(json.loads(run(a, "show"))["nodes"][SID]["status"], "review")
        (self.folder / "too-big.packet").write_bytes(b"x" * 257)
        run(a, "replay", "too-big.packet", EXAMPLES / "peer.json", code=2)


if __name__ == "__main__":
    unittest.main()
