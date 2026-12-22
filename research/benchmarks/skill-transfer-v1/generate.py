# SPDX-License-Identifier: MIT
"""Build and validate the skill-transfer-v1 task manifest.

The manifest freezes task families, split assignments, seeds, mixes, caps and
accounting rules before any policy runs on new cases. Standard library only.

    python -B research/benchmarks/skill-transfer-v1/generate.py --check
    python -B research/benchmarks/skill-transfer-v1/generate.py --write
"""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LAB = ROOT / "research/experiments/skill-transfer/lab"
MANIFEST = HERE / "manifest.json"

SCHEMA = "novoxpert.benchmark-manifest.v1"
UNRELATED_SEED = 2027
UNRELATED_EXTRA = 90
MIX_SIZE = 120
MIX_RATIOS = (0, 25, 50, 75, 100)
ORDER_SEED = 2028
CAPS = (600, 1500)
POLICIES = ("personal", "shared_6", "probe")
HASHED_INPUTS = ("fixtures.py", "skills.py", "experiment.py", "strategy_replay.py")


def _lab():
    sys.path.insert(0, str(LAB))
    try:
        import fixtures
        import skills
        import strategy_replay
        from experiment import aggregate
    finally:
        sys.path.pop(0)
    return fixtures, skills, strategy_replay, aggregate


def _digest(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def unrelated_programs(fixtures, skills, existing):
    """Seeded programs with no contiguous familiar triple and a new visible signature."""
    rng = random.Random(UNRELATED_SEED)
    inputs = fixtures.PUBLIC_CAL + fixtures.VISIBLE
    seen = set(existing)
    out = []
    while len(out) < UNRELATED_EXTRA:
        program = tuple(rng.sample(sorted(skills.OPS), rng.choice((3, 4, 5, 6))))
        if any(program[i:i + 3] in fixtures.MOTIFS for i in range(len(program) - 2)):
            continue
        signature = skills.execute(program, inputs)
        if signature in seen or signature == tuple(inputs):
            continue
        seen.add(signature)
        out.append(program)
    return out


def build():
    """Return the manifest as a dict. Deterministic for a given lab checkout."""
    fixtures, skills, strategy_replay, aggregate = _lab()
    libraries, _ = aggregate()
    shared = tuple(libraries["shared_6"])
    inputs = fixtures.PUBLIC_CAL + fixtures.VISIBLE

    families = []

    def family(fid, relation, source, programs, numbers=None):
        numbers = numbers or range(1, len(programs) + 1)
        tasks = [{"id": f"{fid}:{n}", "program": None if p is None else " ".join(p)}
                 for n, p in zip(numbers, programs)]
        families.append({
            "id": fid, "relation": relation, "source": source, "split": "development",
            "independent": False, "author": "NovoXpertAGI maintainers (local generation)",
            "tasks": tasks, "digest": _digest(tasks)})

    original = fixtures.make_tasks()
    for group, relation in (("compositions", "related"), ("other", "unrelated"),
                            ("unsupported", "unsupported")):
        rows = [t for t in original if t[0] == group]
        family(f"lab-{group}", relation, f"lab/fixtures.py make_tasks() group '{group}'",
               [t[2] for t in rows], [int(t[1]) for t in rows])

    wrapped = list(strategy_replay.wrapped_programs(shared))
    for triple in shared:
        members = [(n, p) for n, p in enumerate(wrapped, 1) if p[1:4] == triple]
        family("wrapped-" + "+".join(triple), "related",
               "lab/strategy_replay.py wrapped_programs(), middle triple " + " ".join(triple),
               [p for _, p in members], [n for n, _ in members])

    existing = {skills.execute(t[2], inputs) for t in original if t[2] is not None}
    existing |= {skills.execute(p, inputs) for p in wrapped}
    family("dev-unrelated-v1", "unrelated",
           f"generate.py unrelated_programs(), seed {UNRELATED_SEED}",
           unrelated_programs(fixtures, skills, existing))

    # Nested mixes: the related list interleaves the six wrapped clusters so every
    # prefix stays balanced. The unrelated list is a seeded shuffle of both pools.
    clusters = [f for f in families if f["id"].startswith("wrapped-")]
    per = MIX_SIZE // len(clusters)
    related = [c["tasks"][i]["id"] for i in range(per) for c in clusters]
    unrelated = [t["id"] for f in families if f["id"] in ("lab-other", "dev-unrelated-v1")
                 for t in f["tasks"]]
    random.Random(ORDER_SEED).shuffle(unrelated)

    hashes = {name: hashlib.sha256((LAB / name).read_bytes()).hexdigest()
              for name in HASHED_INPUTS}
    return {
        "schema": SCHEMA,
        "benchmark": "skill-transfer-v1",
        "status": "development-only",
        "protocol": "protocol.md",
        "inputs": {"lab": "research/experiments/skill-transfer/lab", "sha256": hashes},
        "seeds": {"unrelated_programs": UNRELATED_SEED, "mix_order": ORDER_SEED},
        "accounting": {
            "unit": "one primitive operation applied to the visible example vector",
            "macro_cost": "a three-step skill costs three units",
            "caps": list(CAPS),
            "excluded": "grading, library construction and fixture generation",
        },
        "policies": {"source": "lab/strategy_replay.py solve()", "arms": list(POLICIES),
                     "library_order": [" ".join(t) for t in shared]},
        "scoring": {"pass": "visible match that passes all hidden examples",
                    "hidden_fail": "visible match that fails at least one hidden example",
                    "abstain": "no visible match within the cap"},
        "primary_effect": "paired difference in passes per assignment against personal at 600 operations, per mix",
        "splits": {
            "development": "all families below; public and locally generated",
            "evaluation": {"status": "missing", "independent_families": [],
                           "requirement": "at least three families designed by a contributor "
                                          "who did not design the policies, sealed before release"},
        },
        "mixes": {"size": MIX_SIZE, "ratios_percent_related": list(MIX_RATIOS),
                  "construction": "mix p uses the first p% of related_order and the first "
                                  "(100-p)% of unrelated_order",
                  "related_order": related[:MIX_SIZE], "unrelated_order": unrelated[:MIX_SIZE]},
        "families": families,
    }


class ManifestError(ValueError):
    pass


def validate(manifest):
    """Raise ManifestError on a missing task, duplicate key, split overlap or false independence."""
    if manifest.get("schema") != SCHEMA:
        raise ManifestError("unknown schema")
    ids, split_of, relation_of = set(), {}, {}
    for fam in manifest["families"]:
        if fam["split"] not in ("development", "evaluation"):
            raise ManifestError(f"unknown split for {fam['id']}")
        if fam["independent"] and (fam["split"] != "evaluation"
                                   or "local generation" in fam["author"]):
            raise ManifestError(f"{fam['id']} is labeled independent without an external author")
        if not fam["tasks"]:
            raise ManifestError(f"{fam['id']} has no tasks")
        if _digest(fam["tasks"]) != fam["digest"]:
            raise ManifestError(f"{fam['id']} task digest mismatch")
        for task in fam["tasks"]:
            tid = task["id"]
            if not tid.startswith(fam["id"] + ":"):
                raise ManifestError(f"{tid} is outside its family")
            if tid in ids:
                raise ManifestError(f"duplicate task {tid}")
            ids.add(tid)
            split_of[tid] = fam["split"]
            relation_of[tid] = fam["relation"]
    independent = [f["id"] for f in manifest["families"] if f["independent"]]
    evaluation = manifest["splits"]["evaluation"]
    if sorted(evaluation["independent_families"]) != sorted(independent):
        raise ManifestError("evaluation split does not list exactly the independent families")
    if (evaluation["status"] == "missing") != (not independent):
        raise ManifestError("evaluation status disagrees with the independent families")
    mixes = manifest["mixes"]
    for key, relation in (("related_order", "related"), ("unrelated_order", "unrelated")):
        order = mixes[key]
        if len(order) != mixes["size"] or len(set(order)) != len(order):
            raise ManifestError(f"{key} has the wrong size or a duplicate")
        for tid in order:
            if tid not in ids:
                raise ManifestError(f"missing task {tid}")
            if split_of[tid] != "development" or relation_of[tid] != relation:
                raise ManifestError(f"{tid} is not a development {relation} task")
    if set(mixes["related_order"]) & set(mixes["unrelated_order"]):
        raise ManifestError("related and unrelated orders overlap")
    return True


def encode(manifest):
    return (json.dumps(manifest, indent=1, ensure_ascii=True) + "\n").encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="rebuild and compare with manifest.json")
    action.add_argument("--write", action="store_true", help="write manifest.json")
    args = parser.parse_args()
    manifest = build()
    validate(manifest)
    data = encode(manifest)
    if args.write:
        MANIFEST.write_bytes(data)
        print(f"Wrote {MANIFEST.name} with {sum(len(f['tasks']) for f in manifest['families'])} tasks.")
    elif MANIFEST.read_bytes() != data:
        raise SystemExit("manifest.json differs from the generator output")
    else:
        print("manifest.json matches the generator and passes validation.")


if __name__ == "__main__":
    main()
