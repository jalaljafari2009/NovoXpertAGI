# SPDX-License-Identifier: MIT
"""Roadmap step 1: the skill-transfer-v1 manifest is frozen, honest and self-checking."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import importlib.util
import json
import unittest

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "research/benchmarks/skill-transfer-v1"
spec = importlib.util.spec_from_file_location("skill_transfer_v1", HERE / "generate.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
MANIFEST = json.loads((HERE / "manifest.json").read_text(encoding="ascii"))


def family(manifest, prefix):
    return next(f for f in manifest["families"] if f["id"].startswith(prefix))


class ManifestTests(unittest.TestCase):
    def test_the_file_is_exactly_what_the_generator_builds(self):
        built = gen.build()
        self.assertTrue(gen.validate(built))
        self.assertEqual(gen.encode(built), (HERE / "manifest.json").read_bytes())

    def test_inputs_are_pinned_to_the_current_lab_files(self):
        lab = ROOT / MANIFEST["inputs"]["lab"]
        for name, digest in MANIFEST["inputs"]["sha256"].items():
            self.assertEqual(sha256((lab / name).read_bytes()).hexdigest(), digest, name)

    def test_development_only_and_nothing_independent(self):
        self.assertEqual(MANIFEST["status"], "development-only")
        self.assertEqual(MANIFEST["splits"]["evaluation"]["status"], "missing")
        self.assertEqual(MANIFEST["splits"]["evaluation"]["independent_families"], [])
        for fam in MANIFEST["families"]:
            self.assertEqual((fam["split"], fam["independent"]), ("development", False))
            self.assertIn("local generation", fam["author"])

    def test_counts_and_mix_construction(self):
        sizes = {f["id"]: len(f["tasks"]) for f in MANIFEST["families"]}
        self.assertEqual(sum(sizes.values()), 520)
        self.assertEqual(sizes["dev-unrelated-v1"], 90)
        mixes = MANIFEST["mixes"]
        self.assertEqual((mixes["size"], mixes["ratios_percent_related"]), (120, [0, 25, 50, 75, 100]))
        wrapped = [f for f in MANIFEST["families"] if f["id"].startswith("wrapped-")]
        self.assertEqual(len(wrapped), 6)
        first = [tid.split(":")[0] for tid in mixes["related_order"][:6]]
        self.assertEqual(len(set(first)), 6, "related order interleaves the six clusters")
        self.assertEqual(MANIFEST["accounting"]["caps"], [600, 1500])

    def test_the_validator_rejects_each_corruption(self):
        def corrupt(change):
            copy = deepcopy(MANIFEST)
            change(copy)
            return copy

        def mark_independent(m):
            family(m, "lab-other")["independent"] = True

        def local_evaluation(m):
            fam = family(m, "dev-unrelated")
            fam.update(split="evaluation", independent=True)
            m["splits"]["evaluation"].update(status="sealed", independent_families=[fam["id"]])

        def edit_program(m):
            family(m, "lab-other")["tasks"][0]["program"] = ["casefold"]

        def foreign_id(m):
            fam = family(m, "lab-other")
            fam["tasks"][0]["id"] = "elsewhere:1"
            fam["digest"] = gen._digest(fam["tasks"])

        def duplicate(m):
            fam = family(m, "lab-other")
            fam["tasks"].append(deepcopy(fam["tasks"][0]))
            fam["digest"] = gen._digest(fam["tasks"])

        def empty(m):
            fam = family(m, "lab-unsupported")
            fam["tasks"] = []
            fam["digest"] = gen._digest([])

        def claimed_evaluation(m):
            m["splits"]["evaluation"]["status"] = "sealed"

        def short_mix(m):
            m["mixes"]["related_order"].pop()

        def repeated(m):
            m["mixes"]["unrelated_order"][1] = m["mixes"]["unrelated_order"][0]

        def missing(m):
            m["mixes"]["related_order"][0] = "lab-compositions:999"

        def wrong_relation(m):
            m["mixes"]["related_order"][0] = m["mixes"]["unrelated_order"][-1]
            m["mixes"]["unrelated_order"][-1] = family(m, "dev-unrelated")["tasks"][-1]["id"]

        cases = {"schema": lambda m: m.update(schema="other"),
                 "split": lambda m: family(m, "lab-other").update(split="test"),
                 "independent": mark_independent, "local evaluation": local_evaluation,
                 "digest": edit_program, "foreign": foreign_id, "duplicate": duplicate,
                 "empty": empty, "evaluation status": claimed_evaluation,
                 "mix size": short_mix, "repeat": repeated, "missing": missing,
                 "relation": wrong_relation}
        for name, change in cases.items():
            with self.subTest(case=name), self.assertRaises(gen.ManifestError):
                gen.validate(corrupt(change))
        self.assertTrue(gen.validate(deepcopy(MANIFEST)))


if __name__ == "__main__":
    unittest.main()
