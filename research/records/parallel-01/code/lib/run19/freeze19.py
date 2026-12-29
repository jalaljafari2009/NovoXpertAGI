"""python -B freeze19.py write|check   Digests of every file that can change a result, and the machine-readable plan."""
from common19 import *
import lock19, make19, metrics19, run19, score19, store19, tree19
from read19 import HOME, fg
OUT = BASE / "FROZEN.json"
CODE = [HERE / f for f in ("common19.py", "core17.py", "pair19.py", "tree19.py", "policy18.py", "readouts.py", "disputes.py", "mini_kin.py", "make19.py", "read19.py", "lock19.py", "score19.py", "metrics19.py", "safety19.py", "explore19.py", "store19.py", "ask19.py", "run19.py", "check19.py", "test19.py", "freeze19.py", "steps.sh")]


def plan():
    return dict(study="Brain 01.9", seeds=dict(stream_and_challenge=SEED, salt=core17.SALT, bootstrap=f"{SEED}/bootstrap/<number of pairs>", uniform="hash of (uniform19, episode, snapshot, replies KINTYPE far, question)", false_term="hash of (false term, question)"),
        panels=dict(pairs_per_panel=12, episodes_per_pair=2, siblings=48, unsupported=12, stream_donors=make19.STREAM, stream_main_row=24, dose_rows=[12, 48], load_per_slot=make19.LOAD, lengths=make19.LENGTHS, donor_lengths=make19.SHORT, free_stories=make19.FREE, priors=make19.PRIORS, stress_stories=make19.STRESS, other_endpoints=24),
        routes=ROUTES, primary=MAIN, other_view=VIEW, held_back="24733", readers={s: sha(Path(HOME.format(s))) for s in ("21101", "22307", "23509")}, engine=fg.CONFIG["commit"],
        strata=score19.STRATA, conditions=metrics19.CONDITIONS, error_rate=score19.RATE, arms=metrics19.ARMS, contrasts=metrics19.CONTRASTS, primary_contrast=["F3", "UNI"], pairs_needed=metrics19.NEED, bootstrap_draws=metrics19.DRAWS,
        order_of_hypotheses=["F3 - UNI, mixed, truthful, " + MAIN, "F3 - uniform exact", "F3, old recovery - UNI, old recovery", "W - R-matched", "first question 2 x 2", "stream rows", "secondary routes", "safety arms", "everything else"],
        encoding=dict(rules="slot number within the episode = type, joined by commas, sorted; empty means no lesson", probe="[question, family, answer per world, hidden slots on the cheapest proofs per world]", worlds="product of the two domains in stored order", reply_branches={"?": "unknown", "*": "a definite term that no world predicts"}),
        exclusions=["wordings and families of all earlier and development panels and of the reader's corpora", "chains of relation words of 01.7 and 01.8", "slot pairs already used in this run"], absent="recorded, never replaced; no reseeding and no added units",
        from_development=["48 nested stream donors", "row: learner picks its first story", "secondary comparison with the 01.8 recovery order", "size of the stress search"], wall_clock_limit=None, questions_at_most=3)


def files():
    kits = sorted({Path(m.__file__) for m in list(sys.modules.values()) if getattr(m, "__file__", None) and "/ep1/" in m.__file__.replace("\\", "/") and Path(m.__file__).suffix == ".py"} | set(CODE) | {Path(p) for p in ("<local>", "<local>")})
    return [BASE / "PLAN-19.md", BASE / "plan.json", *kits]


if __name__ == "__main__":
    if sys.argv[1] == "write":
        if OUT.exists():
            raise SystemExit("Frozen already")
        save(BASE / "plan.json", plan())
        save(OUT, dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), files={str(p).replace("\\", "/"): sha(p) for p in files()}))
        print("frozen", len(files()))
    else:
        F = load(OUT)["files"]
        changed = [p for p, d in F.items() if sha(Path(p)) != d]
        same = json.loads(json.dumps(plan())) == load(BASE / "plan.json")
        save(BASE / f"FROZEN-CHECK.json", dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), files=len(F), changed=changed, plan_unchanged=same))
        print("files", len(F), "changed", changed, "plan unchanged", same)
