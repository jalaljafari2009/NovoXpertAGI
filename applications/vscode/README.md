# NovoXpert · Local Review

A three-action VS Code desktop preview for one local, Git-tracked text file. The installed extension includes the NovoXpertAGI planner. No account, model, GPU, GitHub login or npm install is required to use the VSIX.

## Start

1. Use desktop VS Code 1.95 or newer, a current Git with the built-in Git extension enabled and a trusted Python 3.10+ installation with SQLite. Open a trusted local Git folder with at least one commit. Remote and virtual workspaces are outside this preview.
2. Choose **Extensions → … → Install from VSIX…** and select the supplied local package. This is a development build outside the Marketplace.
3. Open a tracked Python file and change `amount < 0` to `amount <= 0` in a simple comparison. Unsaved edits are included. Choose the NovoXpert icon in the activity bar or run **NovoXpert: Check My Fix** from the Command Palette.
4. Choose **Remember This**. Enter an expectation such as “A free order should still be accepted.” Repeat the check and expand **Local plan**. A recall step now precedes comparison.
5. Choose **Continue Elsewhere**. The first choice leaves saved checks out. The second includes them. Fill the goal and the observed result into the unsaved plain-text draft. Review before copying or saving. This action sends nothing to a provider.

## What the actions mean

- **Check My Fix** compares one active buffer with its regular UTF-8 blob at Git HEAD. It can flag simple Python equality-boundary edits, deleted or skipped tests, weakened assertions and parsing problems. Other languages get line counts and a generic manual check. New or renamed paths without a baseline are unsupported. No tests are executed. A partial or unchanged result does not establish correct behavior.
- **Remember This** keeps up to 20 one-line reminders of at most 280 characters per repository path and relative file. They are owner statements. They do not become verified facts. Use **NovoXpert: Forget Checks for Active File** to [erase that file's reminders](#erasing-reminders). The same path across branches shares reminders. Moving a checkout or renaming a file creates a different scope.
- **Continue Elsewhere** recomputes an editable summary for the current buffer. The default draft omits paths, source, commit IDs, prompts and private notes. Even an abstract summary may reveal business information. No previous agent conversation is read.

## Design 3.0 rehearsal (invented data)

**NovoXpert: Check My Fix (V3 rehearsal, invented data)** runs the design 3.0 service on invented shop receipts. It reads nothing from your project and writes no reminder. Pick a scenario, watch the cancellable progress notification and read the result in an unsaved text document. Every result names its provider, which is `fixture` in this preview. A real ERGT reader is not part of the extension.

## Local boundaries

Python runs as a short-lived isolated-mode interpreter. The worker is trusted local code with normal OS permissions. This is not a sandbox. There is no workspace scan, background test run, built-in telemetry, network client or model call. Existing Git and VS Code services, other extensions, editor backups, clipboard software and external agents have their own data paths. Only use trusted local folders and tools.

When you explicitly save a reminder, the extension creates `checks-v1.sqlite3` in the VS Code profile's global storage for `novoxpert-lab.novoxpert-local`. The file contains plaintext notes and hashed scope IDs. It is unencrypted. Avoid secrets. To retire the full store, close the editor, back up any reminders you want to keep and remove the dedicated database and any accompanying SQLite files from that extension's profile directory. Uninstalling alone is not a deletion guarantee.

## Erasing reminders

**Forget Checks for Active File** removes the reminders of one file and then writes the store anew, so that their text is not left in the store file. If that is not possible, for example because another window has the store open, a message says that the text may still be there and what to do. If VS Code closes while Forget works, run it once more. Free disk space and backups are not covered.

**Versions before 0.1.1 did not do this.** Their Forget emptied the list, but the text of some erased reminders could stay in the store file, where somebody who can read your VS Code profile could find it. If you have ever used Forget with such a version, install 0.1.1 or newer and run Forget once more. One run cleans the whole store, whichever file is open. It erases the reminders of the open file, so choose one whose reminders you do not need.

## Troubleshooting

Use the **NovoXpert: Python Path** user setting to select an absolute trusted interpreter path if the editor cannot find Python. Only a user-level value is honored. On Windows choose an actual `python.exe`. The Git extension must have discovered the repository. The worker reads at most 200 KiB per text version with a 10,000-line analysis limit and a 6.5 second worker timeout. Save or discard any unsaved handoff draft before closing. Run the check again after switching revisions. A summary is a snapshot of one buffer and one baseline.

[Repository](https://github.com/jalaljafari2009/NovoXpertAGI) · MIT
