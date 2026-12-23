# SPDX-License-Identifier: MIT
"""Design 3.0 rehearsal from the command line. Invented data, offline, preview first.

  python -B applications/cli/v3.py status
  python -B applications/cli/v3.py check --initial 1000 --order shop-a:27:100 --order shop-a:27:100
  python -B applications/cli/v3.py check ... --execute --implementation none
  python -B applications/cli/v3.py check ... --reader real      (needs NOVOX_ERGT_HOME)
  python -B applications/cli/v3.py handoff ...

The editor worker calls handle() with the same request, so both routes share one
service. "fixture" mode is a rehearsal and says so in every result.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.orchestration import learning, service
from core.orchestration.reader import ENV, ErgtReader
from core.orchestration.rehearsal import IMPLEMENTATIONS, Message, Shop, fixture_for

MAX_ORDERS = 8


def _orders(raw):
    if type(raw) is not list or not 1 <= len(raw) <= MAX_ORDERS:
        raise ValueError("One to eight orders")
    out = []
    for item in raw:
        if type(item) is not list or len(item) != 4:
            raise ValueError("An order is [issuer or null, number, amount, endpoint]")
        issuer, number, amount, endpoint = item
        if issuer is not None and (not isinstance(issuer, str) or not issuer.strip()):
            raise ValueError("Invalid issuer")
        if type(number) is not int or type(amount) is not int or amount <= 0 or number < 0:
            raise ValueError("Integer order number and positive amount")
        if not isinstance(endpoint, str) or not endpoint.strip():
            raise ValueError("Invalid endpoint")
        out.append(Message(issuer, number, amount, endpoint))
    return tuple(out)


def status(environ=None):
    entry, problem = ErgtReader(environ=environ).locate()
    return {"version": service.VERSION, "modes": ["legacy", "rehearsal", "real"],
            "default_mode": "legacy", "offline": True, "external_calls": 0,
            "teacher_budget": learning.DEFAULT_TEACHER_BUDGET,
            "real_reader": "located" if entry else problem, "real_reader_env": ENV,
            "pending_judgments": []}


def handle(request, environ=None):
    """One request dictionary in, one result dictionary out. Shared by CLI and editor."""
    if type(request) is not dict or request.get("v") != 1:
        raise ValueError("Unsupported request")
    op = request.get("op")
    if op == "status":
        return status(environ)
    if op not in ("check", "handoff"):
        raise ValueError("Unknown operation")
    messages = _orders(request["orders"])
    initial = request["initial"]
    if type(initial) is not int or initial < 0:
        raise ValueError("Initial balance must be a nonnegative integer")
    region, fixture = fixture_for(messages)
    reader = fixture if request.get("reader", "fixture") == "fixture" else ErgtReader(environ=environ)
    implementation = request.get("implementation")
    worker = None
    if request.get("execute"):
        if implementation not in IMPLEMENTATIONS:
            raise ValueError("Execution needs an invented implementation to inspect")
        shop = Shop(initial, implementation)
        for message in messages:
            shop.submit(message)
        worker = shop.inspect
    contract = request.get("contract", "shop_local")
    check = service.Check("cli-owner", "shop-retries/v1", initial, region,
                          contract=contract, observed=request.get("observed"),
                          balance_reader=request.get("balance_reader", True),
                          execute=bool(request.get("execute")))
    outcome = service.check_my_fix(check, reader, worker=worker)
    result = outcome.as_dict()
    if op == "handoff":
        data, excluded = service.handoff_preview(
            outcome, check, "Confirm that a retried order is debited once",
            "Deduplicate retried orders by issuer and order number")
        result = {"preview": data.decode("utf-8"), "excluded": excluded,
                  "approval_destination": "local-file",
                  "approval_digest": service.approval_for(data, "local-file")[1],
                  "transmitted": False}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("op", choices=("status", "check", "handoff"))
    parser.add_argument("--initial", type=int, default=1000)
    parser.add_argument("--order", action="append", default=[],
                        help="issuer:number:amount[:endpoint]; use '?' for an unknown issuer")
    parser.add_argument("--observed", type=int)
    parser.add_argument("--contract", choices=("shop_local", "global", "withdrawn"),
                        default="shop_local")
    parser.add_argument("--reader", choices=("fixture", "real"), default="fixture")
    parser.add_argument("--execute", action="store_true",
                        help="Dispatch one inspection of an invented shop (never a real one)")
    parser.add_argument("--implementation", choices=IMPLEMENTATIONS)
    args = parser.parse_args(argv)
    orders = []
    for text in args.order or ["shop-a:27:100", "shop-a:27:100"]:
        parts = text.split(":")
        if len(parts) not in (3, 4):
            parser.error("Use issuer:number:amount[:endpoint]")
        orders.append([None if parts[0] == "?" else parts[0], int(parts[1]), int(parts[2]),
                       parts[3] if len(parts) == 4 else "api"])
    request = {"v": 1, "op": args.op, "orders": orders, "initial": args.initial,
               "observed": args.observed, "reader": args.reader, "execute": args.execute,
               "implementation": args.implementation,
               "contract": None if args.contract == "withdrawn" else args.contract}
    try:
        print(json.dumps(handle(request), indent=2, sort_keys=True))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
