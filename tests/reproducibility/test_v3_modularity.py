# SPDX-License-Identifier: MIT
"""Each design 3.0 lane imports only what docs/COLLABORATION.md allows."""
import ast
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "core/orchestration"
M0 = {"model", "planning", "agents.orchestrator.dispatch"}
ALLOWED = {
    "reader": set(),
    "shape": set(),
    "index": {"shape"},
    "world": {"index"},
    "exchange": {"world"},
    "learning": {"world"},
    "composition": {"shape", "world"},
    "profile": {"reader", "world"},
    "lesson": {"profile", "world"},
    "rehearsal": {"reader"},
    "service": {"reader", "rehearsal", "world"} | M0,
}
PROJECT = ("core", "agents", "applications", "adapters", "research", "scripts")


def imports(path):
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom):
            if node.level:  # Relative import inside core/orchestration.
                found.add(node.module)
            elif node.module.startswith(PROJECT):
                found.add(node.module)
        elif isinstance(node, ast.Import):
            found.update(a.name for a in node.names if a.name.startswith(PROJECT))
    return found


class Modularity(unittest.TestCase):
    def test_lanes_respect_declared_dependencies(self):
        for lane, allowed in ALLOWED.items():
            with self.subTest(lane=lane):
                self.assertLessEqual(imports(PACKAGE / f"{lane}.py"), allowed)

    def test_lanes_use_only_the_standard_library(self):
        stdlib = sys.stdlib_module_names
        for lane in ALLOWED:
            tree = ast.parse((PACKAGE / f"{lane}.py").read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                names = ([a.name for a in node.names] if isinstance(node, ast.Import) else
                         [node.module] if isinstance(node, ast.ImportFrom) and not node.level
                         else [])
                for name in names:
                    top = name.split(".")[0]
                    with self.subTest(lane=lane, module=name):
                        self.assertTrue(top in stdlib or top == "__future__" or top in PROJECT)

    def test_no_private_reader_material_in_the_tree(self):
        suffixes = {".pt", ".ckpt", ".safetensors", ".pkl"}
        tracked = [p for p in ROOT.rglob("*") if ".git" not in p.parts and p.is_file()]
        self.assertFalse([p for p in tracked if p.suffix in suffixes])
        self.assertFalse((ROOT / "ergt_text").exists() or (ROOT / "_locked_runtime").exists())


if __name__ == "__main__":
    unittest.main()
