// SPDX-License-Identifier: MIT
// In extension-test mode (--extensionTestsPath) VS Code skips modal dialogs and answers
// them as cancelled. This development extension runs one host_e1 phase in a normal window
// instead, so the native Forget modal is really shown, then quits that window.
// Use only with a fresh --user-data-dir and a disposable fixture.
'use strict';
const vscode = require('vscode');
const path = require('node:path');

exports.activate = () => {
  setTimeout(async () => {
    try { await require(process.env.NOVO_E1_TEST || path.join(__dirname, '..', 'host_e1.cjs')).run(); }
    catch { /* host_e1 writes the error to NOVO_E1_OUT */ }
    await vscode.commands.executeCommand('workbench.action.quit');
  }, 3000);
};
