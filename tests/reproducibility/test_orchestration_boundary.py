# SPDX-License-Identifier: MIT
"""Check the local review inventory and the standard-library entry points."""
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[2]
ARCH = ROOT / "docs/architecture"


class OrchestrationBoundary(unittest.TestCase):
    def test_code_sources_are_pinned_and_scoped(self):
        inventory = json.loads((ARCH / "source-pins.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["schema_version"], 1)
        entries = inventory["sources"]
        by_id = {item["id"]: item for item in entries}
        self.assertEqual(len(by_id), len(entries))
        self.assertEqual(by_id["goapauto"]["decision"], "optional_comparator")
        self.assertEqual(by_id["gtpyhop"]["decision"], "differential_probe")
        self.assertEqual(by_id["xferagent"]["decision"], "paper_only")
        for name in ("evolver-v1", "evolver-v2"):
            self.assertEqual(by_id[name]["decision"], "excluded")
        for item in entries:
            if item["decision"] == "paper_only":
                continue
            with self.subTest(source=item["id"]):
                self.assertRegex(item["revision"], r"^[a-f0-9]{40}$")
                self.assertEqual(set(item["sha256"]), set(item["files"]) | {item["license_path"]})
                for name, digest in item["sha256"].items():
                    self.assertFalse(PurePosixPath(name).is_absolute())
                    self.assertNotIn("..", PurePosixPath(name).parts)
                    self.assertRegex(digest, r"^[a-f0-9]{64}$")

    def test_source_map_links_to_reviewed_revisions(self):
        items = json.loads((ARCH / "source-pins.json").read_text(encoding="utf-8"))
        guide = (ARCH / "SOURCE_MAP.md").read_text(encoding="utf-8")
        for item in items["sources"]:
            if item["decision"] != "paper_only":
                self.assertIn(item["revision"], guide)

    def test_no_site_packages_or_user_environment_needed(self):
        for planner in ("native", "fixed"):
            with self.subTest(planner=planner):
                result = subprocess.run(
                    [sys.executable, "-B", "-I", "-S", str(ROOT / "scripts/orchestration_demo.py"),
                     "--planner", planner, "--check"],
                    cwd=ROOT, capture_output=True, text=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)


if __name__ == "__main__":
    unittest.main()
