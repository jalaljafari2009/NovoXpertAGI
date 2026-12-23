# skill-transfer-v1 · Benchmark protocol

[Benchmarks](../README.md) · [Manifest](manifest.json) · [Generator](generate.py) · [Evaluation roadmap](../../../docs/CLAUDE_ROADMAP.md) · [Strategy replay](../../experiments/skill-transfer/lab/STRATEGY_REPLAY.md)

**Status: development-only, frozen before any policy runs on new cases.** This is step 1 of the evaluation roadmap. It fixes which tasks exist, how they are mixed, how work is charged and how outcomes are scored. It contains no results. The evaluation split is empty on purpose.

## What is frozen

| Item | Value in [manifest.json](manifest.json) |
|---|---|
| Families | Ten development families with 520 tasks. `lab-compositions` (30, related), `lab-other` (30, unrelated), `lab-unsupported` (6), six `wrapped-<triple>` clusters (53, 43, 56, 69, 66 and 77, related) and `dev-unrelated-v1` (90, unrelated). Each task stores its operation program. Each family stores a SHA-256 digest of its tasks. |
| New unrelated tasks | Seed 2027. Programs of three to six distinct operations that contain no familiar three-step motif, deduplicated by their output signature on the public calibration and visible inputs. |
| Mixes | 120 tasks at 0, 25, 50, 75 and 100 percent related. Mix p takes the first p% of `related_order`, which interleaves the six clusters, and the first (100 − p)% of `unrelated_order`, a seed-2028 shuffle of `lab-other` and `dev-unrelated-v1`. |
| Arms and caps | `personal`, `shared_6` and `probe` from `solve()` in the strategy replay, each at 600 and 1,500 operations. The shared library order is recorded. |
| Accounting | One unit is one primitive operation applied to the visible example vector. A three-step skill costs three units. Grading, library construction and fixture generation are not charged. |
| Scoring | `pass` is a visible match that passes every hidden example. `hidden_fail` is a visible match that fails at least one. `abstain` is no visible match within the cap. |
| Primary effect | The paired difference in passes per assignment against `personal` at 600 operations, reported separately for each mix. |
| Stopping rule and tolerance | Each assignment runs once, with no early stopping and no rerun after results are seen. The solver is deterministic, so a replay must match byte for byte. |
| Inputs | SHA-256 of `fixtures.py`, `skills.py`, `experiment.py` and `strategy_replay.py`. A change to any of them requires a new manifest version. |

## Rules

1. **Nothing here is independent.** Every family is `development`, `independent: false` and authored by local generation. The validator refuses a development family marked independent, and an evaluation family whose author is local generation.
2. **The evaluation split stays `missing`** until at least three families arrive from a contributor who did not design the policies. They must be sealed before release. Adding them is a new manifest version, reviewed separately.
3. **Development results never become claims of transfer.** Report every mix, both caps, abstentions and hidden failures next to passes. Report losses against `personal` next to gains.
4. **Do not tune on the evaluation split.** Do not edit the manifest to fit an outcome. Regenerate only after a reviewed change to the generator or the hashed inputs, and record why.

## Reproduce

```sh
python -B research/benchmarks/skill-transfer-v1/generate.py --check
python -B -m unittest discover -s tests/reproducibility -p test_manifest.py -v
```

`--check` rebuilds the manifest from the lab code and compares bytes. The [tests](../../../tests/reproducibility/test_manifest.py) also corrupt copies of the manifest to show that the validator rejects false independence, digest mismatches, duplicate or foreign task IDs, wrong mix sizes, missing tasks, wrong relations and overlapping orders.

**Roadmap step 2, development evidence only.** The [mixed replay](../../experiments/skill-transfer/lab/MIXED_REPLAY.md) runs the three arms on the five mixes at both caps, writes [new result files](../../experiments/skill-transfer/lab/mixed_results/skill-transfer-v1/) and reproduces them byte for byte with `--check`. It reads this manifest without changing it. At 600 operations `personal` wins at 0% and 25% related and `shared_6` from 50% upward. The fixed probe wins at no mix.
