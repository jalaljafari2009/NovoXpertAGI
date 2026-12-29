"""The measured part, from the frozen plan. python -B lane.py freeze | run | summary
freeze: write PLAN.json once (targets, seeds, hashes). run: every rung and order that is not finished, each under the shared heavy lock.
An interrupted order continues from its last batch. Changed code or plan stops the run."""
import ctypes, json, shutil, subprocess, sys, time
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
LANE = HERE.parent
sys.path.append(str(LANE.parent / "lib"))        # The shared admission of heavy steps, frozen, not part of this lane.
import heavy  # noqa: E402
RUNS, PLAN = LANE / "runs" / "measured", LANE / "PLAN.json"
CODE = ["src/core/orchestration/index.py", "src/core/orchestration/world.py", "src/core/orchestration/composition.py", "src/applications/cli/v3.py", "src/adapters/readers/world_bridge.py", "src/tests/integration/test_world_index.py"] + \
    ["harness/" + f for f in ("shapes.json", "authority.py", "replay_a.py", "gen.py", "adapter.py", "arm.py", "run.py", "lane.py", "summary.py", "recount.py", "test_harness.py")]
hashes = lambda: {f: sha256((LANE / f).read_bytes()).hexdigest() for f in CODE}


def freeze():
    if PLAN.exists():
        raise SystemExit("frozen already")
    PLAN.write_text(json.dumps(dict(
        lane="Scale 01", frozen=time.strftime("%Y-%m-%d %H:%M:%S"), source_commit="bfa2da7e2b17604106d44aeef4b4c5d11f421743", rungs=[1000, 10000, 100000], orders=[1, 2, 3], seed="measured-1",
        development=dict(seeds=["dev-7", "dev-8", "dev-9"], sizes=[1000, 10000, 12000]),
        changes_per_order=300, batches=10, probes_per_batch=8, fresh_questions_per_order=96, warm_lookups_per_rung=1000, cold_starts_per_order_and_arm=5,
        primary_gate="exact equality with arm A of: outcome of every delivery, set of changed watched questions (C), answers, minimal proofs and cheapest cost of the sampled questions, live records with state, root states, all kept answers of C at every batch boundary and after a restart, index built anew. No tolerance.",
        targets=dict(rung=100000, update_local_C_p95_ms=250, warm_lookup_C_p95_ms=50, process_tree_MiB=2048, update_local_C_p95_ratio_to_1k=4, zero_samples="no pass"),
        classes=dict(hub="remove or restore the register book that most rules of the first scope lean on. Must change at least 10 % of the watched questions",
                     shared_rule="withdrawal of one check behind one rule type of one scope, chosen evenly over scopes: reported alone", local="every other of the 300 changes"),
        native_arm_above_10k="gives the outcome of every change, but answers and is timed only after every fifth change and every hub change, for 40 of the lookups and 24 of the 96 fresh questions of an order. All fresh questions are checked. At batch boundaries it is compared in full for the first scope and up to three touched scopes, for all scopes at the end.",
        end_to_end_reader="prepared, not run", one_million="forecast only", code=hashes()), indent=1))
    print("frozen", sha256(PLAN.read_bytes()).hexdigest())


def load_now():
    """Share of all processors in use over five seconds, before an order starts."""
    k, F = ctypes.WinDLL("kernel32"), ctypes.c_ulonglong
    def read():
        a, b, c = F(), F(), F()
        k.GetSystemTimes(ctypes.byref(a), ctypes.byref(b), ctypes.byref(c))
        return a.value, b.value + c.value
    i, t = read()
    time.sleep(5)
    j, u = read()
    return round(1 - (j - i) / (u - t), 3)


def run():
    plan = json.loads(PLAN.read_text())
    if hashes() != plan["code"]:
        raise SystemExit("the code is not the frozen code: " + str([f for f, h in hashes().items() if plan["code"][f] != h]))
    RUNS.mkdir(parents=True, exist_ok=True)
    for n in plan["rungs"]:
        for order in plan["orders"]:
            work, out = LANE / "runs" / "work" / f"{n}-{order}", RUNS / f"{n}-{order}"
            if (out / "done.json").exists():
                continue
            with heavy.slot(f"scale: rung {n} order {order}", usage=LANE / "runs" / "USAGE.jsonl"):
                if shutil.disk_usage("<local>").free < 14 << 30:
                    raise SystemExit("less than 14 GiB free")
                with open(LANE / "runs" / "telemetry.jsonl", "a") as h:
                    h.write(json.dumps(dict(n=n, order=order, at=time.strftime("%H:%M:%S"), host_load_before=load_now(), free_gib=round(shutil.disk_usage("<local>").free / (1 << 30), 1))) + "\n")
                for args in ([str(HERE / "gen.py"), str(n), str(order), plan["seed"], str(work)], [str(HERE / "run.py"), str(work), str(out), *(["--keep"] if order == 1 else [])]):
                    began = time.time()
                    p = subprocess.run([sys.executable, "-B", *args], stdin=subprocess.DEVNULL)
                    print(n, order, Path(args[0]).stem, "exit", p.returncode, round(time.time() - began), "s", flush=True)
                    if p.returncode:
                        raise SystemExit("stopped")
    print("all orders finished", flush=True)


def summary():
    for args in ([str(HERE / "summary.py"), str(RUNS), str(LANE / "summary.json")], [str(HERE / "recount.py"), str(RUNS), str(LANE / "summary.json")]):
        p = subprocess.run([sys.executable, "-B", *args], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        print(Path(args[0]).stem, "exit", p.returncode, p.stderr[-500:])
    (LANE / "recount.json").write_text(p.stdout)


if __name__ == "__main__":
    {"freeze": freeze, "run": run, "summary": summary}[sys.argv[1]]()
