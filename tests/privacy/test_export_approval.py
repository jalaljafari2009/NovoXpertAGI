# SPDX-License-Identifier: MIT
"""T27: changing the bytes or the destination voids an export approval, per route.

Routes with an approval in code: the core handoff export (service), the lesson
exchange (exchange), the v3 CLI handoff and the editor worker that forwards the
same request. The editor's own "handoff" button opens an unsent, editable draft and
carries no approval; tests/editor/actions.test.cjs covers it. Invented data only.
"""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from applications.cli.v3 import handle
from core.orchestration import exchange, service

ROOT = Path(__file__).resolve().parents[2]
WORKER = ROOT / "applications/cli/editor_worker.py"
REQUEST = {"v": 1, "op": "handoff", "orders": [["shop-a", 27, 100, "api"]] * 2,
           "initial": 1000, "execute": True, "implementation": "issuer_and_number"}
CHANGED = dict(REQUEST, initial=999)


def bound(data, destination, approval):
    """(exact bytes kept, other bytes refused, other destination refused)."""
    other = "usb-drive" if destination != "usb-drive" else "local-file"
    return (service.export(data, destination, approval) == data,
            service.export(data + b"\n", destination, approval) is None,
            service.export(data, other, (other,) + tuple(approval[1:])) is None)


class Approval(unittest.TestCase):
    def test_core_handoff_export(self):
        data = b'{"format":"novoxpert.handoff/1"}\n'
        approval = service.approval_for(data, "local-file")
        self.assertEqual(bound(data, "local-file", approval), (True, True, True))
        self.assertIsNone(service.export(data, "usb-drive", approval))

    def test_lesson_exchange(self):
        scope = "shop-retries/v1"
        policy = exchange.Policy([exchange.ScopePolicy(
            "demo-lab", scope, frozenset({"retry-dedup"}),
            (("issuer", "text"), ("number", "int")))], {"peer-b", "peer-c"})
        record = {"schema": exchange.SCHEMA, "kind": "lesson", "publisher": "demo-lab",
                  "lineage": "retry-dedup", "revision": 1, "scope": scope,
                  "evidence": "synthetic-observation-024", "key_fields": ["issuer", "number"]}
        self.assertIsNotNone(policy.valid(record))
        approval = exchange.approval_for(record, "peer-b")
        self.assertEqual(exchange.prepare(record, "peer-b", approval, policy), record)
        self.assertIsNone(exchange.prepare(dict(record, revision=2), "peer-b", approval, policy))
        self.assertIsNone(exchange.prepare(record, "peer-c", approval, policy))
        # Both peers are allowed. Relabelling the approved digest still names no consent.
        self.assertIsNone(exchange.prepare(record, "peer-c", ("peer-c", approval[1]), policy))

    def test_cli_handoff(self):
        first, second = handle(dict(REQUEST), environ={}), handle(dict(CHANGED), environ={})
        data = first["preview"].encode("utf-8")
        self.assertFalse(first["transmitted"])
        self.assertEqual(first["approval_destination"], "local-file")
        approval = ("local-file", first["approval_digest"])
        self.assertEqual(bound(data, "local-file", approval), (True, True, True))
        # Changed bytes from a changed request: the earlier approval does not carry over.
        self.assertNotEqual(second["preview"], first["preview"])
        self.assertIsNone(service.export(second["preview"].encode(), "local-file", approval))
        # The printed digest is not a bare hash of the bytes, so no destination can reuse it.
        self.assertNotEqual(first["approval_digest"],
                            service.approval_for(data, "usb-drive")[1])

    def test_editor_worker_forwarded_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            def call(request):
                body = {"v": 1, "op": "v3", "scope": "0" * 64, "request": request}
                proc = subprocess.run([sys.executable, "-I", "-S", "-B", str(WORKER),
                                       str(Path(tmp) / "checks.sqlite3")],
                                      cwd=tmp, input=json.dumps(body).encode(),
                                      capture_output=True, timeout=12, check=True)
                return json.loads(proc.stdout)["result"]
            first, second = call(dict(REQUEST)), call(dict(CHANGED))
            self.assertFalse((Path(tmp) / "checks.sqlite3").exists())
        self.assertEqual(first, handle(dict(REQUEST), environ={}))
        data = first["preview"].encode("utf-8")
        approval = (first["approval_destination"], first["approval_digest"])
        self.assertEqual(bound(data, "local-file", approval), (True, True, True))
        self.assertIsNone(service.export(second["preview"].encode(), "local-file", approval))


if __name__ == "__main__":
    unittest.main()
