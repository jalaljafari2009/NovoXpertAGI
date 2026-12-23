# SPDX-License-Identifier: MIT
"""G5 and G7: the design 3.0 rehearsal through the existing planner and dispatcher.

All inputs are invented. Every result here comes from the FixtureReader and says so.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
import unittest

from adapters.readers.ast_baseline import AstBaselineReader
from core.orchestration import learning, service
from core.orchestration.reader import ErgtReader, Region
from core.orchestration.rehearsal import Message, Shop, fixture_for
from core.orchestration.service import Check, check_my_fix
from core.orchestration.world import Key, World

ROOT = Path(__file__).resolve().parents[2]
A = Message("shop-a", 27, 100)
B = Message("shop-b", 27, 17)
RELAY = Message("shop-a", 27, 100, "relay-x")


def run(messages, implementation=None, *, execute=True, permission=lambda: True, **options):
    region, fixture = fixture_for(messages, ambiguous_issuer=options.pop("ambiguous", None))
    worker = None
    if implementation:
        shop = Shop(1000, implementation)
        for m in messages:
            shop.submit(m)
        worker = shop.inspect
    check = Check("case-a", "shop-retries/v1", 1000, region, execute=execute, **options)
    return check_my_fix(check, fixture, worker=worker, permission=permission)


class ReceiptCase(unittest.TestCase):
    def test_matching_receipts_leave_the_debit_unknown(self):
        out = run((A, A), execute=False)
        self.assertEqual((out.provider, out.decision, out.next, out.actions_executed),
                         ("fixture", "unresolved", "inspect_balance", 0))
        self.assertEqual(out.hypotheses["none"], 800)
        self.assertEqual(out.hypotheses["issuer_and_number"], 900)

    def test_trusted_balance_separates_the_double_debit(self):
        bad, good = run((A, A), "none"), run((A, A), "issuer_and_number")
        self.assertEqual((bad.decision, bad.observed, bad.expected), ("rejected", 800, 900))
        self.assertEqual((good.decision, good.observed), ("verified", 900))
        for out in (bad, good):
            self.assertEqual(out.actions_executed, 1)
            self.assertTrue(out.recorded_before_replan)
            self.assertEqual(out.trace, ["plan", "supervise", "dispatch", "record", "plan"])
        # One shop cannot tell the number-only rule apart. The report says so.
        self.assertIn("not_excluded:number_only", good.reason)

    def test_second_shop_requires_an_issuer_guard(self):
        right = run((A, A, B), "issuer_and_number")
        wrong = run((A, A, B), "number_only")
        self.assertEqual((right.decision, right.observed), ("verified", 883))
        self.assertEqual((wrong.decision, wrong.observed, wrong.reason),
                         ("rejected", 900, "matches:number_only"))

    def test_relay_endpoint_is_not_an_issuer(self):
        out = run((A, RELAY), "issuer_and_number")
        self.assertEqual((out.decision, out.observed), ("verified", 900))
        unknown = run((A, RELAY), "issuer_and_number", ambiguous=1)
        self.assertEqual((unknown.decision, unknown.next, unknown.actions_executed),
                         ("unresolved", "ask_owner", 0))
        self.assertEqual(unknown.reason, "identity_unknown:issuer")

    def test_no_hard_coded_answer(self):
        for amount in (23, 1, 999):
            m = Message("shop-q", 5, amount)
            out = run((m, m), "none")
            self.assertEqual((out.decision, out.observed), ("rejected", 1000 - 2 * amount))


class Control(unittest.TestCase):
    def test_revocation_between_planning_and_dispatch_blocks(self):
        calls = iter([True, False, False, False])
        out = run((A, A), "none", permission=lambda: next(calls))
        self.assertEqual((out.decision, out.reason, out.actions_executed),
                         ("blocked", "dispatch_stale", 0))

    def test_revoked_authority_dispatches_nothing_and_drops_a_late_reply(self):
        # T25. Authority is granted while planning and revoked afterwards.
        region, fixture = fixture_for((A, A))
        check = Check("case-a", "shop-retries/v1", 1000, region, execute=True)
        with World(":memory:") as world:
            granted, calls = [True], []

            def permission():
                return granted[0]

            def revoke_after_planning():
                answer = granted[0]
                granted[0] = False  # Revoked as soon as the plan has used the grant.
                return answer

            def worker():
                calls.append("worker")
                return 900

            # Revoked after planning, before dispatch: the worker is never called.
            plan = check_my_fix(check, fixture, world=world, permission=revoke_after_planning,
                                worker=worker)
            self.assertEqual(calls, [])
            self.assertEqual((plan.decision, plan.reason, plan.actions_executed),
                             ("blocked", "dispatch_stale", 0))
            self.assertNotIn("dispatch", plan.trace)

            # Revoked while the worker runs: its reply arrives late and is refused.
            granted[0] = True

            def late_worker():
                calls.append("worker")
                granted[0] = False  # The owner revokes before the reply is handled.
                return 900

            late = check_my_fix(check, fixture, world=world, permission=permission,
                                worker=late_worker)
            self.assertEqual(calls, ["worker"])
            self.assertEqual((late.decision, late.reason, late.observed, late.recorded),
                             ("blocked", "dispatch_stale", None, []))
            # The worker ran once and was charged. The summary accounts for the refused
            # reply instead of reporting an unrecorded observation.
            self.assertEqual(late.actions_executed, 1)
            self.assertEqual(late.trace, ["plan", "supervise", "dispatch", "refuse"])
            self.assertTrue(late.recorded_before_replan)
            balances = [r for r in world.project("case-a", "shop-retries/v1")["records"]
                        if "balance" in r["payload"]]
            self.assertEqual(balances, [])  # Nothing from the late reply reached the world.

            # With authority still revoked, a further request dispatches nothing.
            again = check_my_fix(check, fixture, world=world, permission=permission,
                                 worker=late_worker)
            self.assertEqual(calls, ["worker"])
            self.assertEqual(again.actions_executed, 0)
            self.assertIsNone(again.observed)

    def test_a_crashed_worker_is_not_reported_as_a_refused_reply(self):
        # A crash returns no reply to refuse, so the summary must keep the gap visible.
        region, fixture = fixture_for((A, A))
        check = Check("case-a", "shop-retries/v1", 1000, region, execute=True)

        def crash():
            raise RuntimeError("synthetic worker failure")

        with World(":memory:") as world:
            out = check_my_fix(check, fixture, world=world, permission=lambda: True, worker=crash)
        self.assertEqual((out.reason, out.actions_executed),
                         ("dispatch_worker_or_verifier_error", 1))
        self.assertEqual(out.trace, ["plan", "supervise", "dispatch"])
        self.assertFalse(out.recorded_before_replan)

    def test_a_reading_of_another_kind_is_incomplete_not_a_crash(self):
        # A code or kinship reading satisfies the contract but holds no order messages.
        code = ("def f(rows):\n    seen, out = set(), []\n    for r in rows:\n"
                "        if r.k in seen:\n            continue\n"
                "        seen.add(r.k)\n        out.append(r)\n    return out\n")
        check = Check("case-a", "shop-retries/v1", 1000,
                      Region("snippet", code, "python_duplicate_filter"))
        with World(":memory:") as world:
            out = check_my_fix(check, AstBaselineReader(), world=world)
        self.assertEqual((out.decision, out.reason), ("unresolved", "reading_incomplete"))
        self.assertEqual(out.as_dict()["mode"], "baseline")

    def test_planner_responds_to_a_changed_world(self):
        # The same request with the inspector removed routes to the owner instead.
        with_worker = run((A, A), execute=False)
        without = run((A, A), execute=False, balance_reader=False)
        self.assertEqual(with_worker.planned, ["inspect_balance"])
        self.assertEqual(without.planned, ["ask_owner"])
        # A budget too small for any route stops instead of acting.
        broke = run((A, A), execute=False, balance_reader=False, budget=2)
        self.assertEqual((broke.decision, broke.next), ("unresolved", "abstain"))
        # A teacher can never stand in for a private balance.
        taught = run((A, A), execute=False, balance_reader=False, teacher_budget=3)
        self.assertEqual(taught.planned, ["ask_owner"])

    def test_route_needs_one_joint_version(self):
        self.assertEqual(service.joint_versions(({1, 2}, {2, 3}, {1, 3})), frozenset())
        self.assertEqual(service.joint_versions(({1, 2}, {2, 3})), {2})
        out = run((A, A), "none", route_versions=({1, 2}, {2, 3}, {1, 3}))
        self.assertEqual((out.decision, out.reason, out.actions_executed),
                         ("blocked", "incompatible_versions", 0))
        ok = run((A, A), "none", route_versions=({1, 2}, {2, 3}, {2}))
        self.assertEqual(ok.decision, "rejected")

    def test_missing_real_reader_never_falls_back(self):
        region, _ = fixture_for((A, A))
        out = check_my_fix(Check("case-a", "s", 1000, region, execute=True),
                           ErgtReader(environ={}), worker=lambda: 900)
        self.assertEqual((out.provider, out.decision, out.actions_executed),
                         ("unavailable", "blocked", 0))
        self.assertEqual(out.as_dict()["mode"], "real")

    def test_fixed_comparator_with_identical_inputs(self):
        # A fixed button sequence always inspects. The planner declines when it cannot.
        fixed = ["inspect_balance"]
        for reader_available, expected in ((True, fixed), (False, ["ask_owner"])):
            out = run((A, A), execute=False, balance_reader=reader_available)
            self.assertEqual(out.planned, expected)


class Revision(unittest.TestCase):
    def contract(self, world, numbers, revision):
        key = Key("case-a", "owner-contract", "novoxpert.contract/1", "namespace", revision)
        world.admit(key, "observation", "namespace-contract", {"numbers": numbers},
                    {"provider": "owner"}, "supported")

    def test_revision_and_withdrawal_suspend_only_dependents(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "world.sqlite"
            with World(path) as world:
                self.contract(world, "shop_local", 1)
                key, _ = service.propose_lesson(world, "case-a", "issuer-guard", 1, {
                    "condition": "order numbers are issued per shop",
                    "effect": "deduplicate on issuer and order number",
                    "contrast": "shop-a 27 and shop-b 27 are two orders",
                    "exception": "a relay endpoint is not an issuer",
                    "applies_to": [1]}, {"provider": "owner", "verified_by": "inspector"})
                unrelated = Key("case-a", "owner-notes", "novoxpert.note/1", "other", 1)
                world.admit(unrelated, "observation", "unrelated", {"n": 1}, {"provider": "owner"})
                self.assertEqual(service.contract_in_world(world, "case-a"), "shop_local")
                before = run((A, A, B), "number_only", contract="shop_local")
                world.withdraw("case-a", "owner-contract", "owner-contract/namespace", 1)
                contract = service.contract_in_world(world, "case-a")
                self.assertIsNone(contract)
                suspended = run((A, A, B), "number_only", contract=contract)
                self.assertEqual((suspended.decision, suspended.actions_executed),
                                 ("blocked", 0))
                self.assertEqual(suspended.reason, "dependency_withdrawn:contract")
                self.assertEqual(len(world.project("case-a", "unrelated")["records"]), 1)
                self.assertEqual(len(world.project("case-a", "lessons")["records"]), 1)
                # A revised contract (numbers are global) changes which rule is right.
                self.contract(world, "global", 2)
                revised = run((A, A, B), "number_only",
                              contract=service.contract_in_world(world, "case-a"))
                digest = world.state_digest("case-a")
            self.assertEqual(before.decision, "rejected")
            self.assertEqual(revised.decision, "verified")
            # Rebuild from the file in a fresh process: same state, same route.
            code = ("import sys;sys.path.insert(0,sys.argv[2]);"
                    "from core.orchestration.world import World;"
                    "from core.orchestration.service import contract_in_world;"
                    "w=World(sys.argv[1]);print(w.state_digest('case-a'),"
                    "contract_in_world(w,'case-a'))")
            out = subprocess.run([sys.executable, "-B", "-c", code, str(path), str(ROOT)],
                                 capture_output=True, text=True, check=True).stdout.split()
            self.assertEqual(out, [digest, "global"])


class Teacher(unittest.TestCase):
    def test_diagnosis_comes_before_a_question(self):
        out = run((A, A, B), "number_only")
        report = learning.diagnose({"goal": "single_debit", "observed": out.observed,
                                    "expected": out.expected, "hypotheses": out.hypotheses})
        self.assertEqual(report["causes"][0]["cause"], "missing_guard")
        self.assertEqual(report["causes"][0]["rivals"], ["number_only"])
        self.assertFalse(report["trace_is_explanation"])
        cases = [{"name": "one-shop", "cost": 2, "orders": (A, A)},
                 {"name": "two-shops", "cost": 3, "orders": (A, A, B)}]
        rivals = {r: (lambda c, r=r: service.predict(1000, c["orders"], r))
                  for r in ("issuer_and_number", "number_only")}
        case, predictions = learning.discriminating_case(rivals, cases)
        self.assertEqual(case["name"], "two-shops")
        self.assertEqual(predictions, {"issuer_and_number": 883, "number_only": 900})
        private = learning.diagnose({"contract_known": False, "reading_ambiguous": True})
        self.assertEqual([c["settle"] for c in private["causes"]],
                         ["reread_smallest_span", "ask_owner"])

    def test_teacher_stays_local_and_a_reply_is_inert(self):
        draft = learning.draft_question("retransmission vs restart reuse", {"trace": True,
                                                                            "source": False})
        self.assertEqual((draft["status"], draft["sent"], draft["context_fields"]),
                         ("draft_only", False, ["trace"]))
        self.assertEqual(learning.draft_question("balance", {})["route"], "owner")
        asked = []
        with World(":memory:") as world:
            self.assertEqual(learning.ask_local_teacher(world, "case-a", draft, asked.append, 0),
                             {"status": "not_sent", "calls": 0})
            self.assertEqual(asked, [])
            empty = learning.ask_local_teacher(world, "case-a", draft, lambda q: "  ", 1)
            self.assertEqual(empty["status"], "unknown_to_source")
            reply = learning.ask_local_teacher(world, "case-a", draft,
                                               lambda q: "Check whether IDs survive restart.", 1)
            self.assertEqual(reply["status"], "proposal")
            stored = world.project("case-a", "teacher-replies")["records"]
            self.assertEqual(stored[0]["state"], "proposed")
            # The decision does not move because a teacher spoke.
            self.assertEqual(run((A, A), "none").decision, "rejected")
            with self.assertRaises(Exception):
                world.promote(reply["key"], reply["key"])  # Self-support is refused.
        self.assertGreater(learning.question_priority(3, 0.5, 0.8, 1, 1),
                           learning.question_priority(1, 0.5, 0.8, 1, 1))
        self.assertEqual(learning.EXPLORATION_SHARE, 0.0)


class Handoff(unittest.TestCase):
    def test_preview_is_exact_and_approval_is_bound(self):
        out = run((A, A), "issuer_and_number")
        region, _ = fixture_for((A, A))
        data, excluded = service.handoff_preview(out, None, "goal", "change")
        body = json.loads(data)
        self.assertEqual(set(body) - {"format", "provider"}, set(service.HANDOFF_FIELDS))
        self.assertIn("owner", excluded)
        self.assertNotIn(region.text.strip(), data.decode())
        self.assertNotIn("case-a", data.decode())
        approval = service.approval_for(data, "usb-drive")
        self.assertEqual(service.export(data, "usb-drive", approval), data)
        self.assertIsNone(service.export(data, "other-drive", approval))
        self.assertIsNone(service.export(data + b" ", "usb-drive", approval))


class SharedRoute(unittest.TestCase):
    REQUEST = {"v": 1, "op": "check", "orders": [["shop-a", 27, 100, "api"]] * 2,
               "initial": 1000, "execute": True, "implementation": "none"}

    def test_cli_and_editor_worker_agree(self):
        from applications.cli.v3 import handle
        direct = handle(dict(self.REQUEST), environ={})
        with TemporaryDirectory() as tmp:
            store = Path(tmp) / "reminders.sqlite"
            payload = {"v": 1, "op": "v3", "scope": "0" * 64, "request": self.REQUEST}
            proc = subprocess.run([sys.executable, "-I", "-S", "-B",
                                   str(ROOT / "applications/cli/editor_worker.py"), str(store)],
                                  input=json.dumps(payload), capture_output=True, text=True,
                                  timeout=30)
            editor = json.loads(proc.stdout)
            self.assertFalse(store.exists())  # The reminder store was not touched.
        self.assertEqual(editor["result"], direct)
        self.assertEqual((direct["decision"], direct["provider"], direct["offline"]),
                         ("rejected", "fixture", True))
        cli = subprocess.run([sys.executable, "-B", str(ROOT / "applications/cli/v3.py"),
                              "check", "--execute", "--implementation", "none"],
                             capture_output=True, text=True, check=True, timeout=30)
        self.assertEqual(json.loads(cli.stdout), direct)

    def test_status_reports_mode_and_offline(self):
        from applications.cli.v3 import handle
        status = handle({"v": 1, "op": "status"}, environ={})
        self.assertEqual((status["default_mode"], status["offline"], status["teacher_budget"],
                          status["real_reader"]), ("legacy", True, 0, "not_configured"))


if __name__ == "__main__":
    unittest.main()
