# Optional offline import checks

[Source review](../../docs/INTEGRATION_REVIEW.md) · [Engineering plan](../../docs/ORCHESTRATION_PLAN.md) · [Evaluation companion](../../docs/CLAUDE_ROADMAP.md) · [Probe script](check_imports.py) · [Frozen output](expected.txt)

The format checks below are separate from the standard-library [paired audit](../../research/experiments/skill-transfer/skill-effect-audit/README.md). These scripts import third-party Python and JavaScript modules. Use only reviewed sources in an isolated environment with no credentials or network. Node's permission flags limit the child process. They do not isolate Python. Do not point either argument at an untrusted checkout.

## Planner and subgoal checks

Use a trusted checkout of [goapauto](https://github.com/magitech-ai/goapauto/tree/13f480351b4b231182886f10c4ffa0b41be2dcdc) and [GTPyhop](https://github.com/dananau/GTPyhop/tree/1ca7773963443476d0e83d03f10efab325327565) as sibling directories with original line endings. Either flag can be used alone. Review the [dependency requirements](../../adapters/goapauto_bridge/README.md) first.

```sh
python -B scripts/interop/check_planners.py --goapauto ../goapauto --gtpyhop ../GTPyhop
```

The [probe](check_planners.py) checks the selected upstream files against [pinned hashes](../../docs/architecture/source-pins.json) before staging their Python source. GTPyhop supplies only `m_split_multigoal`. All eight subsets of a three-part synthetic objective matched the open conditions derived by Novo. The optional goapauto route matched the native solver on all ten catalogue outcomes, action units and step sequences in the reviewed run. Its internal state counts have different semantics. The probe never installs packages or calls GTPyhop's executor.

## Compare with the frozen format observations

Run from the NovoXpertAGI repository root with the two source trees as siblings.

Use reviewed local copies of [SkillClaw](https://github.com/AMAP-ML/SkillClaw/tree/334ddf82856826b7a259470c6670fb0ef5ce2dc4) and the [published SDK source](https://github.com/EvoMap/gep-sdk-js/tree/dc16d000426088f473770f78db181c02c5a74f19) or the verified npm 1.15.0 package contents. The SDK argument names the directory containing `src/` and `schemas/`. These probes used Python 3.12, jsonschema 4.26.0 and Node 24.24.0. The module loader reads the selected local sources. No script embedded in a skill is run.

```sh
python -B scripts/interop/check_imports.py --sdk ../gep-sdk-js --skillclaw ../SkillClaw
```

Compare the output with [expected.txt](expected.txt). The first fixture is a synthetic two-file bundle. The second is a partial legacy object with a correct format-specific digest. The third is a well-formed non-execution reference with a sender-declared success. The fourth fixture tests a Recipe create payload without its own asset ID and a malformed step. A syntactically valid step still needs a locally resolved asset. These checks distinguish file identity, format validity and behavioral evidence. They are not a live interoperability test.

## Upstream test selection

From the root of NovoXpertAGI, run `python -B scripts/check.py`. In the pinned SDK source checkout, run the following command with Node 24.

```sh
node --permission --allow-fs-read="$PWD/" --test --test-isolation=none test/*.test.js
```

For the SkillClaw subset, use a disposable environment with its dependencies, pytest 8.4.2, anyio and pytest-asyncio 1.2.0. Use synthetic data and a fresh temporary home. The original review used a Python audit hook refusing socket connections, address lookups, binding, datagram sends, subprocess launches and shell execution. A Python audit hook is a test guard, not a sandbox.

From the SkillClaw root, the following command selects the same files. Enforce isolation independently.

```sh
python -B -m pytest -q -p no:cacheprovider \
  tests/test_skill_path_safety.py tests/test_skill_bundle_support.py \
  tests/test_skill_hub_backups.py tests/test_session_upload_control.py \
  tests/test_evidence_window.py
```

No installation of Evolver or connection to EvoMap is necessary.
