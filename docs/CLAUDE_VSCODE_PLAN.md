# Claude Code plan for the three-action VS Code pilot

[User guide](../applications/vscode/README.md) · [Seven-source review](architecture/VSCODE_REUSE.md) · [Pinned source inventory](architecture/vscode-pins.json) · [Core roadmap](ORCHESTRATION_PLAN.md) · [Contribution rules](../CLAUDE.md)

**Design 3.0 (23 December 2026).** The canonical target is now [design 3.0](V3.md). This page stays valid for its milestones and identifiers. Where the two disagree on direction, follow design 3.0 and the [status page](STATUS.md).

**Scope of this branch.** Review one local change, let the owner retain one useful expectation and prepare a portable, editable question. Measure whether the owner comes back to do it again. The current product preview runs alongside M0 of the core plan. The small reminder database does not implement the M1 execution journal. Keep the two concerns separate.

## 1. Begin with the existing integration

Check `git status --short --branch`, `git log -3 --oneline` and `git worktree list`. Preserve edits and use a new review branch. If using the external kit, follow its `START_HERE.md` before editing. A checkout containing the three actions already includes the previous planner. Do not import the earlier bundle twice. For a drifted base, verify the contract and port only missing behavior.

| Layer | File | Already implemented | Boundaries |
|---|---|---|---|
| View and actions | [manifest](../applications/vscode/package.json), [view](../applications/vscode/media/view.html), [controller](../applications/vscode/extension.js) | One WebviewView, three visible actions and a separate command for deleting file reminders. VS Code owns consent dialogs. | Only fixed action IDs cross from the view. Never accept commands, file paths or interpreter choices from view messages. |
| Snapshot | [local.js](../applications/vscode/local.js) | Built-in Git repository selection, pinned HEAD, literal file lookup, raw bounded blob, current editor buffer including unsaved changes. | Exclude other files, projects, Git history and user transcripts. Reject an unavailable baseline. The displayed revision identifies the baseline, not the uncommitted edits. |
| Local process | [worker](../applications/cli/editor_worker.py) | One v1 request on stdin to a short-lived Python interpreter. SQLite for explicit notes. Allowlisted text for the handoff. | No model, API key, service, telemetry, executable project imports or provider integration. An unsaved draft may be backed up by editor settings. |
| Decision | [review](../applications/cli/editor_review.py), [native model](../core/orchestration/model.py), [planner](../core/orchestration/planning.py), [dispatcher](../agents/orchestrator/dispatch.py) | Construct a local view, select a route, dispatch one trusted pure step, validate its result shape and replan until the report is ready. | Checked data shapes are local execution evidence. They do not prove that user code behaves correctly. |
| Storage | [worker](../applications/cli/editor_worker.py) | SHA-256 of the exact repository root and relative path selects one scoped reminder list in profile storage. Repeated text is deduplicated. | The hash is a lookup key. Plaintext notes remain sensitive. Do not sync, train on, promote or publish them. |
| Packaging | [build script](../scripts/build_vscode.py) | Copy a fixed allowlist to a temporary stage, invoke a local VSCE and compare each packaged source with this checkout. | The VSIX contains the native modules it uses, built from this branch. Core changes reach installed users only after rebuilding and reinstalling. |

### Why this architecture is small

Use [VS Code samples and Git API v1](architecture/VSCODE_REUSE.md) as references. Use Git for a bounded baseline, CPython for AST, line matching and SQLite. Use a short-lived JSON process instead of a server. Use no mandatory npm or pip runtime packages. Repomix informs the filter-before-format approach only. Defer pytest and coverage.py ingestion until the evidence gap is the observed reason for return. Avoid a second planner, automatic test collection and a repository packer.

The source checkout and packaged extension use the same core files. In a development or test host they resolve from the checkout. In an installed extension they resolve from `runtime/`. Never use the active user's project as a library path. Python runs with `-I -S -B` and an explicit trusted root. Honor only an absolute user-level interpreter setting or trusted executables on the host PATH.

## 2. Protocol and user decisions

| v1 operation | Additional input beyond `v`, `op` and a 64-character scope ID | Expected behavior |
|---|---|---|
| `review` | `before`, `after`, `language` | No database creation. Return scoped reminders and static findings, limits, counts and plan route. |
| `remember` | `note`, a single user-entered line | Add at most 20 unique reminders per file. No source goes to this operation. Return the list after the write. |
| `handoff` | Snapshot fields plus a boolean `includeNotes` | Refresh the review. The default choice excludes note text and reminder-derived routing. Generate an unsent plain-text document. |
| `forget` | None | Require a native confirmation before deleting all reminders for that file. Then write the store anew, so that no erased text stays in it. `erased` is `false` if that was not possible, and the person is told. Never alter project files. |

A changed Python buffer normally produces `compare_lines` followed by `inspect_python`. When a reminder is present, `recall_checks` becomes an additional prerequisite. Other text languages have line-level behavior. Returning a saved reminder only changes which facts the planner needs. It does not teach a general rule. The worker produces no verified runtime verdict.

**Limits.** 200 KiB per version, 10,000 lines, at most eight hints, 280 characters per reminder, a 6.5-second worker timeout and a 4-second timeout per Git command. Exact line matching can be shortened for large edits. A partial report requires disclosure. The display clears on relevant editor or observed Git changes. Recheck before relying on a snapshot. A user-requested write can finish while focus changes. The message then begins with "Saved." or "Cleared.", so do not repeat it. No automatic rollback of a completed reminder write is promised.

## 3. Reproduce from the project root

Use a trusted Python 3.10+ with SQLite, current Git and Node 22+ for development. These commands require no provider or third-party runtime package.

```sh
python -B scripts/check.py
python -B scripts/orchestration_demo.py --check
python -B scripts/orchestration_demo.py --planner fixed --check
node --test tests/editor/actions.test.cjs
git diff --check
```

The [Node checks](../tests/editor/actions.test.cjs) emulate the editor API with real Git reads, Python subprocesses, SQLite and planner calls. [Review tests](../tests/integration/test_editor_review.py) and [worker tests](../tests/integration/test_editor_worker.py) belong to the normal offline suite. No changes to historical experiments are needed.

To rebuild, use a locally reviewed `@vscode/vsce`, tested with 4.1.1. Only the packager needs this tool. The script never fetches it. Choose a new output path each time. With an existing installation outside PATH, supply `--vsce /absolute/path/to/vsce`.

```sh
python -B scripts/build_vscode.py ../novoxpert-review.vsix
python -B scripts/build_vscode.py ../novoxpert-review.vsix --verify-only
python -B scripts/make_editor_demo.py ../novo-editor-demo
```

The [fixture helper](../scripts/make_editor_demo.py) refuses existing paths. It creates a disposable repository, commits a valid free-order case and introduces an uncommitted `<` to `<=` change. The extension never runs that fixture. The optional [live host test](../tests/editor/host.cjs) requires a desktop. Use a reviewed local fixture, a separate editor profile and a fresh host. On POSIX with the VS Code CLI on PATH, use

```sh
code --new-window --extensionDevelopmentPath="$PWD/applications/vscode" --extensionTestsPath="$PWD/tests/editor/host.cjs" "$PWD/../novo-editor-demo"
```

Trust only the known fixture. This test confirms the real host can invoke the check command. Exercise the dialogs manually as well. A successful CLI installation and simulated API tests alone cannot close that gate.

## 4. Ordered execution for Claude

### E1 · First review, prove the installed experience

**Begin here.** Keep this change focused on live-host compatibility. Reproduce the checks above and record exact desktop build, OS, Python, Git and the installed extension ID. Run the live host test. Install the VSIX into a clean profile and run the following acceptance matrix from the real sidebar. Capture only invented data.

| Scenario | Pass condition |
|---|---|
| Open the fixture and review | Report the equality boundary at line 3. A visible gap says no tests were executed. Source remains unchanged. |
| Add a reminder and restart | Rechecking the same file shows the expectation once and includes `recall_checks`. A second repository with the same filename sees none. |
| Change HEAD or edit during review | No result for a stale view should be accepted as current. Recheck on the newer view. |
| Cancel a note or a handoff | No write or draft. Cancelled deletion leaves the original note. |
| Draft with and without saved checks | The default contains no project marker, relative path, note, source, commit or raw prompt. Including notes requires the explicit alternative. No external request or automatic clipboard write. |
| Restricted mode, inaccessible Git or Python, untracked file | No silent scan, installation, model fallback or test run. Explain the local requirement. |
| Large file, language other than Python, unsupported syntax | Show the appropriate limit, count-only scope or partial review. Never display a green correctness verdict. |

If a real-host failure occurs, add a reproducer under `tests/editor/`, fix the smallest responsible layer and rebuild.

**E1 record, 22 December 2026, Windows Server 2022, VS Code 1.145.2 (x64), Python 3.13.10 with SQLite 3.50.4, Git 2.56.0.windows.4, Node 24.17.0, VSCE 4.1.1.** The real host found two defects that the simulated tests could not see.

| Defect | Effect | Fix and regression test |
|---|---|---|
| Desktop VS Code 1.145 exposes the local profile as `vscode-userdata`, not `file` | Every action refused with "Use a trusted folder in a local VS Code desktop window". The supplied VSIX does nothing on this build | `storageDir` in [local.js](../applications/vscode/local.js) accepts a local `vscode-userdata` or `file` path and still refuses remote, web and relative storage. Node test added |
| `.js`, `.cjs`, `.html` and `.svg` had no line-ending attribute | A Windows checkout used CRLF, so `--verify-only` rejected the reviewed VSIX and a local build differed | `eol=lf` in `.gitattributes`. [Packaging test](../tests/integration/test_editor_packaging.py) added |

The [E1 host test](../tests/editor/host_e1.cjs) answers the real Quick Pick and input box through workbench commands. Each phase ran in a fresh profile against disposable fixtures, first from the checkout and then from the rebuilt VSIX installed with the VS Code CLI. Passed: review with the boundary at line 3 and the visible "No tests were run" gap; a cancelled and a duplicate reminder; recall after a full restart; no recall in another repository with the same filename; private and opt-in drafts without source, path, commit or note leaks; a cancelled draft; edits and a new HEAD during a dialog refuse the result; Markdown gives a line-only review; invalid syntax is `incomplete`; files over the limit and untracked files are refused; restricted mode runs nothing, and the installed extension does not even register its commands there. A window capture confirmed the real sidebar. **Still manual:** the native modal for Forget, which automation cannot answer. Its cancel and confirm paths pass only in the simulated host. macOS and Linux desktops remain untested. Test on each platform before claiming support there. Record failed and skipped checks. No publication or automatic merge.

**E1 rerun for design 3.0, 23 December 2026, same host and versions, VS Code 1.145.2 (VS Code 1.146.0 is not installed here).** The VSIX was rebuilt from the review branch with `@vscode/vsce` 4.1.1, installed offline from the local npm cache, and `--verify-only` passed. Each phase ran in a fresh `--user-data-dir` and `--extensions-dir`, separate from any open editor. Passed from the checkout and from the installed VSIX: the new `v3` phase (defective retry rejected at 783, issuer-scoped fix verified at 883, number-only fix rejected at 900, receipts only `unresolved` with no action; every draft says `provider: fixture` and `external calls 0`; a cancelled Quick Pick opens nothing; a later review in the same profile recalls no reminder; the source file is unchanged) and `restricted`, where the rehearsal command also runs nothing and opens no draft. From the installed VSIX: `first`, `other`, `restart` and `limits`. The CLI gives the same three outcomes. One of four `first` runs failed at the clipboard paste of the reminder note. The other three passed. The test shares the system clipboard with the desktop session, so treat that step as timing-sensitive. **The native Forget modal now passes on Windows.** In extension-test mode VS Code skips modal dialogs and answers them as cancelled, so the new `forget` phase runs through the [E1 driver](../tests/editor/e1_driver/driver.js) in a normal window. [answer_task_dialog.ps1](../tests/editor/answer_task_dialog.ps1) presses the dialog's buttons through Windows UI Automation, only inside the test instance. It read the real dialog text, "Forget all local checks for orders.py?". Cancel kept the reminder and "Forget checks" removed it. A person did not press the buttons. Not covered in a real host: pressing the progress notification's own Cancel button, because the worker finishes in about half a second. That path passes in the simulated host with the real worker process. macOS and Linux remain untested.

To repeat the Forget phase on Windows after a `first` phase in the same fresh profile, start the answerer, then open the fixture with the driver instead of `--extensionTestsPath`:

```powershell
Start-Process powershell -ArgumentList '-NoProfile','-File','tests/editor/answer_task_dialog.ps1','-ProfileDir','<profile>','-Log','<log>','-Plan','Cancel=2;Forget checks=100'
$env:NOVO_E1_PHASE='forget'; $env:NOVO_E1_OUT='<result.json>'
code --new-window --disable-workspace-trust --user-data-dir <profile>/user --extensions-dir <profile>/ext --extensionDevelopmentPath="$PWD/tests/editor/e1_driver" <fixture>
```

**E1 progress Cancel button, 24 December 2026, Windows Server 2022, VS Code 1.145.2, Python 3.13.10.** This closes the Windows gap named in the 23 December record. The new `cancel` phase runs in a normal window through the E1 driver. [make_slow_python.py](../tests/editor/make_slow_python.py) makes a disposable interpreter whose worker waits 4 seconds, and [press_progress_cancel.ps1](../tests/editor/press_progress_cancel.ps1) presses the button through the UI Automation Invoke pattern, only inside the test instance. The shipped extension is unchanged.

| Step in one window | Observed each time the step passed |
|---|---|
| Slowed worker, Cancel pressed | The button named "Cancel" sat in the notification "NovoXpert V3 rehearsal: Planning one local check". The worker process was gone 38 to 468 ms after the press and never passed its wait. The command returned nothing, no draft opened and no reminder store existed |
| Same slowed worker, no press | It finished, the decision was `verified` and one draft opened |
| Normal worker, no press | `verified`, one draft. A review then recalled 0 reminders. The source file was unchanged |

With all three window flags below and the press waiting for the worker to start, 12 full runs were made. All 12 passed the first step. Eight passed the whole phase: four from the checkout and four from the installed VSIX, rebuilt from this branch with `--verify-only` passing. Four failed later. In two, the next Quick Pick closed without starting a worker, and a longer wait did not remove this. In one, the test buffer had gained three characters that the phase did not type. In one, the review was `incomplete`, before the phase recorded buffer changes. A person was using the desktop and the test window takes focus, so stray typing is the likely cause, but it is not proven. Run this phase on an idle desktop. Four earlier full runs shaped the harness: one passed, two never found the button because the covered window did not refresh its accessibility tree, and in one the press landed before the worker had logged its start. A person did not press the button. macOS and Linux remain untested.

To repeat it on Windows from the checkout, with `<dir>` a new absolute folder path outside the repository:

```powershell
New-Item -ItemType Directory '<dir>/profile/user/User' -Force
python -B scripts/make_editor_demo.py '<dir>/fixture'
$py = python -B tests/editor/make_slow_python.py '<dir>/python'
[IO.File]::WriteAllText('<dir>/profile/user/User/settings.json', (@{'editor.accessibilitySupport'='on'; 'novoxpert.pythonPath'=$py} | ConvertTo-Json))
$profileDir = (Resolve-Path '<dir>/profile').Path
Start-Process powershell -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','tests/editor/press_progress_cancel.ps1','-ProfileDir',$profileDir,'-Log','<dir>/python/press.log','-WorkerLog','<dir>/python/workers.log'
$env:NOVO_E1_PHASE='cancel'; $env:NOVO_E1_OUT='<dir>/result.json'
code --new-window --disable-workspace-trust --disable-features=CalculateNativeWinOcclusion --disable-backgrounding-occluded-windows --disable-renderer-backgrounding --user-data-dir "$profileDir\user" --extensions-dir "$profileDir\ext" --extensionDevelopmentPath="$PWD/tests/editor/e1_driver" --extensionDevelopmentPath="$PWD/applications/vscode" '<dir>/fixture'
```

For the VSIX, first install it with `code --user-data-dir "$profileDir\user" --extensions-dir "$profileDir\ext" --install-extension <file.vsix>` and leave out the second `--extensionDevelopmentPath`. The phase passed when `error` is `null` in `result.json`.

### E2 · Make a second use valuable

After E1, ask 12 volunteers already working with coding agents to test one change of their choice. Avoid intake of repositories, trace logs or screenshots. Collect opt-in coarse counts. Record whether each person changed a test or decision, reused a reminder or exported a draft. A proposed gate is six first uses and three voluntary second uses on distinct changes within seven days, including one demonstrable decision change. These are exploratory thresholds. Observe which button gets repeated.

Draft materials for owner review, with nobody contacted: [volunteer instructions](E2_VOLUNTEER_GUIDE.md) and an [opt-in coarse-count sheet](E2_COUNT_SHEET.md). Recruitment and consent stay with the owner.

If handoff dominates, add an optional manually authored goal and next step to the draft with an exact preview. If reminders dominate, implement per-note deletion and local backup before expanding the schema. If review dominates, prioritize E3. Do not combine these experiments into a single large release.

### E3 · Authorize evidence one step at a time

Only if the pilot justifies it, add an owner-selected report reader in `adapters/test-runners/` using the [pinned report references](architecture/VSCODE_REUSE.md). Start with a bounded, data-only synthetic coverage fixture. Use explicit revision, buffer fingerprint, file mapping and test invocation metadata. A standalone report without trustworthy linkage stays unbound. Separate missing, stale, reported, reproduced and contradicted results. Coverage is not a behavioral assertion. Keep project command execution disabled. Importing reports must never load project plugins.

Coordinate with M1 before persisting observations. The journal should own attempts and receipts. Retain reminder statements as distinct local objects. Replay must never dispatch a worker or restore permissions. Add tests for stale reports, renamed files, contradictory observations and mismatched content at the same Git commit. Continue to require owner review for any future sharing.

### E4 · Distribution decision

Before any release, test cold start and p95 latency on declared machines. Compare idle editor overhead with the extension disabled. Require no Novo polling, background task, telemetry or model contact. Keep the original local path operable without a hosted service. Block the affected feature on unexpected disclosure, stale success or unexplained execution. Review publisher credentials, signing, dependency versions and license notices separately. This kit grants no authority to contact users, sign a release, publish a marketplace item or push a branch.

## 5. Rollback and handoff

Disable or uninstall the preview. Use the confirmed forget action before uninstall if requested. The database is separate from Git. Never delete it during a code rollback. For a review-only branch, leave it aside. After integration, revert the editor commit through review while retaining the core unless the owner requests a broader rollback. Preserve any unrelated changes. End each change with the reviewed commit, commands, results, untested host matrix, known false positives and one next gate.
