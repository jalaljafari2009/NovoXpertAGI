# SPDX-License-Identifier: MIT
"""Offline format checks for reviewed checkouts. Requires Node 24 and Python jsonschema."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft7Validator


SOURCE = "---\nname: preserve-code\ndescription: Test fixture\n---\nPreserve the zeros in 007.\n"

CAPSULE_PROBE = """
import { readFileSync } from 'node:fs'
import { computeAssetId, verifyAssetId, classifyCapsuleEvidence } from './src/index.js'

const items = JSON.parse(readFileSync(0, 'utf8'))
const results = items.map(obj => {
  obj.asset_id = computeAssetId(obj)
  const { valid, mode } = classifyCapsuleEvidence(obj)
  return { obj, idOK: verifyAssetId(obj), valid, mode }
})
console.log(JSON.stringify(results))
"""


def check_bundle(skill_root):
    """Read only the two in-memory fixtures using the selected SkillClaw module."""
    sys.path.insert(0, str(skill_root))
    try:
        from skillclaw.skill_bundle import (
            bundle_entrypoint_text,
            bundle_file_records,
            bundle_tree_sha256,
        )
    finally:
        sys.path.pop(0)

    only = {"SKILL.md": SOURCE}
    more = {**only, "notes/extra.txt": "Synthetic attachment"}
    assert bundle_entrypoint_text(only) == bundle_entrypoint_text(more) == SOURCE
    assert bundle_tree_sha256(only) != bundle_tree_sha256(more)
    assert len(bundle_file_records(more)) == 2
    print("SkillClaw: same entry text, two different bundle digests. "
          "Give a filtered derivative a new identity.")


def validator_for(sdk, name):
    path = sdk / "schemas" / f"{name}.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft7Validator.check_schema(schema)
    return Draft7Validator(schema)


def check_capsules(sdk):
    """Compare SDK identity and evidence checks with the complete Capsule schema."""
    data = SOURCE.encode("utf-8")
    mime = "text/plain"
    partial = {"type": "Capsule", "schema_version": "1.15.0"}
    reference = {
        **partial,
        "id": "test-1",
        "trigger": ["identifier"],
        "gene": "preserve-code",
        "summary": "Declarative reference only",
        "confidence": 1,
        "outcome": {"status": "success", "score": 1},
        "evidence_mode": "reference_only",
        "source_type": "reference",
        "blast_radius": {"files": 0, "lines": 0},
        "execution_trace": [],
        "content": {"text": SOURCE, "mime": mime},
        "proof_of_work": {
            "kind": "artifact_hash",
            "artifact_hash": {
                "sha256": hashlib.sha256(data).hexdigest(),
                "size": len(data),
                "mime": mime,
            },
        },
    }
    result = subprocess.run(
        ["node", "--permission", f"--allow-fs-read={sdk}/", "--input-type=module",
         "-e", CAPSULE_PROBE],
        cwd=sdk,
        input=json.dumps([partial, reference]),
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    validator = validator_for(sdk, "capsule")
    expectations = (("legacy", False), ("reference_only", True))
    records = json.loads(result.stdout)
    for record, (mode, expected) in zip(records, expectations, strict=True):
        valid = validator.is_valid(record["obj"])
        assert record["mode"] == mode and valid == expected
        assert record["valid"] and record["idOK"]
        print(f"GEP: {mode} ID check passed, evidence helper passed, full schema valid = {valid}")
    assert records[1]["obj"]["execution_trace"] == []
    print("Neither fixture is an observation of successful local execution.")
    return records[1]["obj"]


def check_recipe(sdk, capsule):
    """A Recipe create payload references assets. It is not itself a GEP asset."""
    validator = validator_for(sdk, "recipe")
    step = {"asset_type": "Gene", "asset_id": "sha256:" + "0" * 64}
    recipe = {"title": "Preserve identifiers", "steps": [step]}
    assert "schema_version" not in recipe and "asset_id" not in recipe
    assert validator.is_valid(recipe)
    invalid = {**step, "asset_type": "Recipe"}
    assert not validator.is_valid({**recipe, "steps": [invalid]})

    # The only known asset in this fixture is a Capsule, not the requested Gene.
    local_assets = {(capsule["type"], capsule["asset_id"])}
    assert (step["asset_type"], step["asset_id"]) not in local_assets
    print("GEP Recipe accepted without a top-level version or asset ID. Invalid step rejected. "
          "The referenced Gene is missing locally, so execution remains unverified.")


def main():
    if not __debug__:
        raise SystemExit("Run without -O so the probe checks are active.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True, help="Reviewed GEP 1.15.0 package")
    parser.add_argument("--skillclaw", type=Path, required=True, help="Reviewed SkillClaw checkout")
    args = parser.parse_args()
    skill_root = args.skillclaw.resolve()
    sdk = args.sdk.resolve()
    if not (skill_root / "skillclaw" / "skill_bundle.py").is_file():
        parser.error("Expected a local SkillClaw checkout with skillclaw/skill_bundle.py")
    if not (sdk / "src" / "index.js").is_file():
        parser.error("Expected a local GEP SDK package with src/index.js")
    check_bundle(skill_root)
    capsule = check_capsules(sdk)
    check_recipe(sdk, capsule)


if __name__ == "__main__":
    main()
