# Closed panels

A panel is a fixed test set. After its answers have been seen it can no longer test anything blindly. **All panels below are closed. Do not use them, their seeds or their answer keys for a new blind test, for tuning or for training a system that is later tested on them.** Replaying a published result is fine.

## Answer keys in this folder

Original synthetic program code, made by this project. The keys may be read and reused under those limits.

| Panel | Inputs | Key | SHA-256 of the key |
|---|---|---|---|
| branch-reader-01, contrast, 24 rows | `branch-reader-01/contrast-inputs.jsonl` | `branch-reader-01/contrast-gold.jsonl` | `29ec08b08b73ae86787abc492a96d4b9429fba9d35d1c652486f207aa9bf1cb8` |
| branch-reader-01, decoy, 120 rows | `branch-reader-01/eval/decoy-inputs.jsonl` | `branch-reader-01/eval/decoy-gold.jsonl` | `ef26ceb9ecc82703d264c2153076cde5fe76b7cf796e0820050933980a9accbc` |
| branch-reader-01, far, 480 rows | `branch-reader-01/eval/far-inputs.jsonl` | `branch-reader-01/eval/far-gold.jsonl` | `7232d56742ec77d5e9c07ff79e0c3c43ad90c0ebfb3c4dca4babe1967c6dd685` |
| branch-reader-01, fill, 120 rows | `branch-reader-01/eval/fill-inputs.jsonl` | `branch-reader-01/eval/fill-gold.jsonl` | `53032785d297b37f2300252e8da93cac26bea4a6c0970008fdfe71dccbfa69c8` |
| branch-reader-01, kind, 120 rows | `branch-reader-01/eval/kind-inputs.jsonl` | `branch-reader-01/eval/kind-gold.jsonl` | `309340b148b1c2b015c0cbe7d423fa3e2862ec2681df59e26b2c5c809f4bff08` |
| branch-reader-01, near, 240 rows | `branch-reader-01/eval/near-inputs.jsonl` | `branch-reader-01/eval/near-gold.jsonl` | `5bbdcf34e8389bdb46a24a42fec07058e8ff2a67f8876dea5e165e68147de5c5` |
| branch-reader-02, far, 320 rows | `branch-reader-02/eval/far-inputs.jsonl` | `branch-reader-02/eval/far-gold.jsonl` | `7f515f96f7c1984d819f2b06a74f22cb9b615d8609956e1e930495228997945d` |
| branch-reader-02, near, 160 rows | `branch-reader-02/eval/near-inputs.jsonl` | `branch-reader-02/eval/near-gold.jsonl` | `e6877b41cbb7bce65475a9d4cca87543976fcdca865f702436c0799878935d7a` |
| branch-reader-02, novel, 320 rows | `branch-reader-02/eval/novel-inputs.jsonl` | `branch-reader-02/eval/novel-gold.jsonl` | `fa21f5c0bd6df0258136068810b033bfaaf913c18239c59d8d26d206319ad058` |

## Closed panels whose keys are not here

Their stories come from a generator whose sentence templates derive from CLUTRR (CC BY-NC 4.0). The rows are published apart from this folder, under that licence. [DATA.md](DATA.md) says where. A key that is published there is as closed as the ones above.

| Panel | Seed | Digest of the key |
|---|---|---|
| LEARN01, main and old stories | 71224001 to 71224003 | manifests in `learn01/FROZEN.json` |
| LEARN02 | in `learn02/prepare.py` | manifest in `learn02/FROZEN.json` |
| LEARN02-B | 72225101 (panel), 72225103 (natural menus) | `gold.json` and `checker.json` in `learn02b/FROZEN.json` |
| Brain 01.1 | in `brain-01.1/run/` | `sealed/...` entries in `run/FROZEN-E.json` and `run/F-FROZEN.json` |
| Brain 01.2T | 74100001 | `sealed/labels.json` in `run/FROZEN.json` |
| Brain 01.3 | 74200001 | `sealed/checker.json` and `sealed/future.json` in `run/FROZEN.json` |
| Brain 01.4 | 74300001 | not in the freeze file, which was written before the panel existed |
| Brain 01.5 | 74300015 | as 01.4 |
| Brain 01.6 | 74300016 | as 01.4. The natural stories of 01.5 were used again as old indexes: their key is in `run/FROZEN.json` |
| Brain 01.7 | `brain-017/panel` | listed in [DATA.md](DATA.md) |
| Brain 01.8 | `brain-018/panel` | not published, see the digest of the complete return in [DATA.md](DATA.md) |
| Brain 01.9 | `brain-019` | `gold.json` and `answers.json` in [DATA.md](DATA.md) |
| Parallel-01, all lanes | salts that begin with `p01/`, in [OVERVIEW.md](parallel-01/design/OVERVIEW.md) | references are in `targets.jsonl.gz` of [`research/data/parallel-01`](../data/README.md) |
| Seed 01, Seed 02, XR | 22101, 22102 (Seed 02) | keys were not in the source record |
| XR Head 01, AI Review 01 | made by a task kit | reference answers, without the code, in `results/` of [xr-head-01](code-readers/xr-head-01/README.md) and [ai-review-01](code-readers/ai-review-01/README.md) |
| Branch Reader 03 | in `gen_branch3.py` | hashes in `code-readers/branch-reader-03/FROZEN.sha256` |

A set of corpus items reserved for a blind human review is **not** closed. Nothing about its content is published here.
