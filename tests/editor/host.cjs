// SPDX-License-Identifier: MIT
// Optional desktop Extension Development Host test, run only on the disposable example.
'use strict';
const vscode = require('vscode');
const assert = require('node:assert/strict');

exports.run = async function () {
  const folder = vscode.workspace.workspaceFolders?.[0];
  assert.ok(folder && vscode.workspace.isTrusted, 'Expected a trusted disposable example.');
  const uri = vscode.Uri.joinPath(folder.uri, 'orders.py');
  const doc = await vscode.workspace.openTextDocument(uri);
  assert.match(doc.getText(), /amount <= 0/);
  await vscode.window.showTextDocument(doc);
  const api = (await vscode.extensions.getExtension('vscode.git').activate()).getAPI(1);
  for (let i=0; i<100 && !api.getRepository(uri)?.state.HEAD; i++) {
    await new Promise(resolve=>setTimeout(resolve,150));
  }
  assert.ok(api.getRepository(uri)?.state.HEAD,'Built-in Git did not open example.');
  const result=await vscode.commands.executeCommand('novoxpert.check');
  assert.equal(result?.status,'reviewed');
  assert.ok(result.route.includes('inspect_python'));
  assert.equal(doc.isDirty,false);
  console.log('NovoXpert host check completed.');
};
