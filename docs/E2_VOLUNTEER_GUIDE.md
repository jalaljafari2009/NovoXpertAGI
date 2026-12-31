# E2 pilot · volunteer instructions

[Editor plan, E2](CLAUDE_VSCODE_PLAN.md) · [User guide](../applications/vscode/README.md) · [Coarse-count sheet](E2_COUNT_SHEET.md) · [Privacy](../PRIVACY.md)

**Draft (task T17), pending owner approval.** Nobody has been contacted. The project owner alone recruits volunteers, records consent and decides when the pilot starts (task T18). Until then this page is a draft for review.

## What the pilot asks

Use the NovoXpert Local Review preview in VS Code on **one real change of your own choice**, then decide freely whether to use it again within seven days. The question is whether a second use is worth your time. There is no wrong answer. Not coming back is a useful result.

You are asked for nothing except, if you choose, a few hand-copied counts on the [coarse-count sheet](E2_COUNT_SHEET.md). Do not send repositories, files, code, screenshots, logs, notes or drafts. The project will not ask for them.

## Before you start

- **Platform.** Windows with desktop VS Code is the only platform verified in a real host (E1, VS Code 1.145.2). macOS and Linux are untested. If you use them, you are testing them for the first time. Note failures on the count sheet only as a count.
- **Requirements.** Desktop VS Code 1.95 or newer with the built-in Git extension enabled, a trusted local Git folder with at least one commit, and Python 3.10 or newer with SQLite. No account, model, API key, network access or npm install is needed.
- **Use a trusted folder.** In restricted mode the extension runs nothing.
- **Avoid secrets.** Reminders are stored as plain text. Do not type passwords, keys or personal data into them.

## Install the VSIX locally

1. Obtain the `.vsix` file from the project owner. It is a development build and is not on the Marketplace. Check the file name and size the owner gives you before installing.
2. In VS Code choose **Extensions**, then the **…** menu, then **Install from VSIX…**, and select the file. Alternatively run `code --install-extension <path-to-file>.vsix`.
3. A NovoXpert icon appears in the activity bar. If the extension cannot find Python, set the user setting **NovoXpert: Python Path** to the absolute path of `python.exe`.

Optional: use a separate VS Code profile for the pilot so it stays apart from your normal setup.

## The three actions

Open a Git-tracked file you have changed, then open the NovoXpert view.

| Action | What it does | What it does not do |
|---|---|---|
| **Check My Fix** | Compares the current editor buffer, including unsaved edits, with the same file at Git HEAD. Flags simple Python boundary edits such as `<` to `<=`, deleted or skipped tests, weakened assertions and parsing problems. Other languages get a line-level summary | Runs no tests. Never gives a correctness verdict. Reads no other file, no Git history and no agent conversation |
| **Remember This** | Saves a one-line expectation you type (at most 280 characters, 20 per file). Later checks of the same file show it and add a recall step | Does not turn your note into a verified fact. Does not share it |
| **Continue Elsewhere** | Opens an unsaved plain-text draft summarising the check, for you to paste into another tool if you wish. The first choice leaves saved reminders out | Sends nothing, writes nothing to the clipboard and includes no path, source or commit ID. Saved notes are added only if you choose the second option |

The Command Palette also lists **Check My Fix (V3 rehearsal, invented data)**. It demonstrates a design on made-up orders and says nothing about your code. Do not count it as a check.

## What is stored on your machine

Only when you choose **Remember This**, the extension creates `checks-v1.sqlite3` in the VS Code profile's global storage for `novoxpert-lab.novoxpert-local`. It holds your plain-text reminders and hashed file-scope IDs. It is not encrypted, not synced and not uploaded. There is no telemetry and no network client. Other extensions, editor backups and clipboard tools have their own data paths.

## How to Forget

- **One file.** Open the file and run **NovoXpert: Forget Checks for Active File** from the Command Palette. Confirm in the dialog. Cancel keeps the reminders. If the text may still be in the store file afterwards, a message says so. Free disk space and backups are not covered. Your project files are never changed.
- **Everything.** Close VS Code and delete `checks-v1.sqlite3` and any accompanying SQLite files from that extension's global storage folder. Uninstalling alone is not a deletion guarantee.

## How to stop

You can stop at any time without giving a reason.

1. Optionally run Forget for any file with reminders, or delete the database as above.
2. Uninstall the extension from the Extensions view.
3. If you filled in the count sheet and want it withdrawn, tell the owner as described on the [sheet](E2_COUNT_SHEET.md#withdrawing). The owner also holds your consent record and the private link between you and your sheet. Ask for both to be deleted at the same time. The project holds nothing else about you.

## If something goes wrong

Stop using the preview on that project. Do not send logs or files. If you want to report the problem, describe it in your own words without code, paths or names, through the channel the owner gives you.
