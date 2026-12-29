# Release files

Two studies have files outside Git: Brain 01.9, below, and [Parallel-01](#parallel-01).

## Brain 01.9

Three files are too large for git. They are attached to a [release of this repository](https://github.com/jalaljafari2009/NovoXpertAGI/releases), proposed tag `data-brain-01.9`. If you do not find them there, they have not been released yet. They are under CC BY-NC 4.0 like all data here, see [NOTICE.md](NOTICE.md).

| File | Bytes | SHA-256 | Needed for |
|---|---:|---|---|
| `brain-01.9-panel-21101.jsonl.gz` | 23,569,107 | `1d41e22d8867bd1a1ee6cd95c880df1de20419b7f8fd11c237f85634e7ab707b` | Brain 01.9 replay with `--main`, and the full replay. The primary reader |
| `brain-01.9-panel-22307.jsonl.gz` | 23,527,116 | `4aaa8f789a76767d34b56f58f95235c748b2f8266b85e3b42aafb730ae166865` | full replay only. Second reader |
| `brain-01.9-panel-23509.jsonl.gz` | 23,307,212 | `175e8d3d91f833558a3294992f6081d1918016942a400b85c152ef5a8eeb60eb` | Brain 01.9 replay with `--main` (weakest-link recheck), and the full replay. Third reader |

Each file holds one line per story, 3,560 lines: the links that one training seed of the reader found, with every positive score. The fields are in [FIELDS.md](FIELDS.md#brain-019).

**Everything else works without them.** `check_data.py`, the replays of Brain 01.7 and 01.8 and `replay_study.py brain-01.9 --tables-only` use only files in this folder.

```sh
python replay_study.py brain-01.9 --main --assets FOLDER_WITH_THE_FILES
```

The script checks the digests before it starts and names any file that is missing.

The digests are of the compressed files. The uncompressed content has the digests listed for `data/panel-*.jsonl` in the [records](../records/DATA.md).

## Parallel-01

Six zips in the release [`data-parallel-01`](https://github.com/jalaljafari2009/NovoXpertAGI/releases/tag/data-parallel-01), under CC BY-NC 4.0 like all data here. Together they are the package of the study. The core zip is a public copy: the programs that made the package and a cover message are left out, and its manifest says so. The replay needs them: what is in Git is not enough, because the panels below are only in the zips.

| File | Bytes | SHA-256 | Content |
|---|---:|---|---|
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-core-public.zip` | 621,286 | `b4c4db53e0f1ec8ef5dd1241fecda695f71724e2a6c2be3a747100c7644366fd` | reports, code, replay, plans, manifest. Open it first |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-seed.zip` | 73,825,596 | `0a0f5b0b154efb7700600fb2073a5f7d7a00abf8832e9f104b076dd0e8c69e5c` | rows of the seed lane |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-v110.zip` | 46,764,575 | `3e1e09e36dd61f46417d674c36d28935ce65c01b6baf26e0f23b0ff74d2d8bc6` | rows of Brain 01.10 |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-coll.zip` | 45,446,147 | `976aab1c6afd167afb5c5ebb0c89183e9315ae6a5598b0698ef5b21d172c3929` | rows of the collective lane |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-scale.zip` | 643,765 | `9781489a826656cecc861c5ca1c0a14d48f71c20520f0eea56e0b9168e6e6613` | rows of the Scale lane |
| `NovoXpertAGI-Parallel-01-Return-P01-20261229-integ.zip` | 1,018,638 | `95e1f8a83a50b8988726ab0de32f79822ccf523ee9abadc76c386c0875a1991e` | rows of the integrated run |

Extract all six into one folder. Then run, with Python 3.10 or later and nothing else:

```sh
python -I NovoXpertAGI-Parallel-01-Return-P01-20261229/replay/replay.py
```

It takes about three minutes with four processes and ends with exit code 3, on purpose: everything recomputed is equal, and five failures of the runs themselves are listed as KNOWN FAILURE. The digest at the end must be `9c30ed134ab74bbf8b1b5a4a4c3a889c341414fd8d5b9f4945faa2b44bd06a06`. It starts from stored reader scores and does not run the reader.

These 13 panels, the readings of the stories, are in the zips and not in Git. Sizes and digests are of the uncompressed files, as in the package manifest. One of them is close to the limit of 100 MB for a file in Git.

| File in the package | Bytes | SHA-256 | Zip |
|---|---:|---|---|
| `rows/seed/build/panel-21101.jsonl` | 8,043,149 | `489d349eb0f355d684fa6fab6f3fa580adccf75b028f936702bd841671572afa` | `seed` |
| `rows/seed/dev/panel-21101.jsonl` | 14,130,965 | `919409839e40769c265903da54f15b7cedf1046fb0888ee84f454c6a5e50c85e` | `seed` |
| `rows/seed/dev/panel-22307.jsonl` | 14,076,112 | `0efe4ec6629fdfb5cfee314bf0b6c5ce30ebe48d32b3b3cf00f418384401d6d6` | `seed` |
| `rows/seed/main/panel-21101.jsonl` | 61,299,218 | `96a7964a8d95ab60ecff43281651f3c2a4cb408e093ae3d84d2a6520a387deef` | `seed` |
| `rows/seed/main/panel-22307.jsonl` | 61,029,729 | `6d4d7c73b993a2e276c0eafe51b83337468368e2cd71263ab7f78bcd94524066` | `seed` |
| `rows/seed/oom/panel-21101.jsonl` | 14,074,341 | `d3a52cd39effbee2c4a5456ee3769a3824ad220b43b03b2b57cfa4f1b1fbad63` | `seed` |
| `rows/seed/oom/panel-22307.jsonl` | 14,016,413 | `0513bce52aaec87d41ad2669e7d8403d98685947f466f12f98e0b9dceaae7711` | `seed` |
| `rows/v110/dev2/panel-21101.jsonl` | 22,185,088 | `8f2e2fcae3a9938a7c1c8d3eeff97f3fc9e18c646ee8b19cd2036180622cd643` | `v110` |
| `rows/v110/main/panel-21101.jsonl` | 93,846,903 | `b6b41c7ae104c95da4fa83ded4346a33a6532f1308c89d2cbe0380e91ffab841` | `v110` |
| `rows/v110/prev/panel-21101.jsonl` | 3,951,204 | `e71e477ffd9829df6ccfd5c9a1dd4cc59974d0d7c0324eb6902a2f0d62fe7747` | `v110` |
| `rows/coll/comp/panel-21101.jsonl` | 18,603,622 | `79e1a90b37d1f07984feb23ae0a7739714122dada0973cbc41b9d8f66114f340` | `coll` |
| `rows/coll/dev/panel-21101.jsonl` | 18,542,631 | `1507670101425e40b1fd62d8ca2cda4356cbe62d98905ffae30e47608e57b3b5` | `coll` |
| `rows/coll/main/panel-21101.jsonl` | 78,844,314 | `26af1467b17197f68c10f330e6d91453ed8dbc46a6009b68040213fb729d6933` | `coll` |

Three row files with 0 rows are also only in the zips: `rows/seed/dev/diagnosis-21101-B.jsonl`, `rows/seed/oom/diagnosis-21101-B.jsonl` and `rows/seed/oom/diagnosis-22307-B.jsonl`.
