# SPDX-License-Identifier: MIT
"""The V3 transfer study is frozen before data. Nothing may look completed by accident."""
import csv
import json
from pathlib import Path
import unittest

STUDY = Path(__file__).resolve().parents[2] / "research/benchmarks/v3-transfer-v1"
COLUMNS = ["episode_id", "parent_family", "source_revision", "permitted_use",
           "permission_evidence", "partition", "control", "reader_version",
           "observable_contrast", "positive_relations", "null_relations", "reset_target",
           "independent_oracle", "labeler_a", "labeler_b", "disagreement", "resolution",
           "review_minutes", "usable_lesson_id", "exclusion_reason"]


class V3Manifest(unittest.TestCase):
    def test_audit_counts_are_honest(self):
        manifest = json.loads((STUDY / "sources.json").read_text(encoding="utf-8"))
        audit = manifest["audit"]
        target = audit["target_candidates"] + audit["target_controls"]
        self.assertEqual(target, 100)
        self.assertGreaterEqual(audit["reviewed"], audit["double_reviewed"])
        self.assertEqual(audit["reviewed"] + audit["unverifiable"] + audit["missing"], target)
        with (STUDY / "audit-template.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], COLUMNS)
        # Reviewed rows must exist for every reviewed count. None exist today.
        self.assertEqual(len(rows) - 1, audit["reviewed"])

    def test_no_source_is_used_without_permission(self):
        manifest = json.loads((STUDY / "sources.json").read_text(encoding="utf-8"))
        ids = [s["id"] for s in manifest["sources"]]
        self.assertEqual(len(ids), len(set(ids)))
        for source in manifest["sources"]:
            with self.subTest(source=source["id"]):
                if source["obtained"]:
                    self.assertEqual(source["license_review"], "done")
                    self.assertNotIn(source["permission"], {"unverified", "private_noncommercial"})
        private = [s for s in manifest["sources"] if s["permission"] == "private_noncommercial"]
        self.assertTrue(all(s["role"] == "excluded" and not s["obtained"] for s in private))


if __name__ == "__main__":
    unittest.main()
