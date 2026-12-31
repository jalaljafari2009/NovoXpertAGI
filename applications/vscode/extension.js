// SPDX-License-Identifier: MIT
'use strict';
const vscode = require('vscode');
const path = require('node:path');
const fs = require('node:fs');
const { randomBytes } = require('node:crypto');
const { LEFT, MAX, Notice, gitClient, relative, scope, storageDir, worker } = require('./local');
const ids = {check:'review', remember:'remember', handoff:'handoff', forget:'forget'};
const DONE = {remember:'Saved. ', forget:'Cleared. '};

function activate(context) {
  const {window, workspace, commands} = vscode;
  const isDev = context.extensionMode === vscode.ExtensionMode.Development ||
    context.extensionMode === vscode.ExtensionMode.Test;
  const runtime = isDev ? path.resolve(context.extensionPath, '..', '..') :
    path.join(context.extensionPath, 'runtime');
  let panel, busy = false, result = {}, watched, watchGit, controller;
  const post = () => panel?.webview.postMessage({busy, ...result});
  const clear = () => { watchGit?.dispose(); watchGit = undefined; result = {}; watched = undefined; post(); };
  const provider = {
    resolveWebviewView(view) {
      panel = view;
      view.webview.options = {enableScripts: true, localResourceRoots: []};
      view.webview.onDidReceiveMessage(message => {
        if (message === 'ready') post();
        else if (typeof message === 'string' && Object.hasOwn(ids, message)) {
          void commands.executeCommand('novoxpert.' + message);
        }
      }, undefined, context.subscriptions);
      const html = fs.readFileSync(path.join(context.extensionPath, 'media', 'view.html'), 'utf8');
      view.webview.html = html.replaceAll('__NONCE__', randomBytes(18).toString('base64'));
      view.onDidDispose(() => { if (panel === view) panel = undefined; });
    }
  };
  context.subscriptions.push(window.registerWebviewViewProvider('novoxpert.review', provider),
    window.onDidChangeActiveTextEditor(editor => {
      if (watched && editor && editor.document !== watched) clear();
    }),
    workspace.onDidChangeTextDocument(e => { if (e.document === watched && e.contentChanges.length) clear(); }),
    workspace.onDidCloseTextDocument(doc => { if (doc === watched) clear(); }),
    {dispose: () => { watchGit?.dispose(); controller?.abort(); }});

  async function capture() {
    const store = storageDir(context.globalStorageUri, vscode.env.remoteName);
    if (!workspace.isTrusted || !store) {
      throw new Notice('Use a trusted folder in a local VS Code desktop window.');
    }
    const doc = window.activeTextEditor?.document;
    if (!doc || doc.uri.scheme !== 'file' || !workspace.getWorkspaceFolder(doc.uri)) {
      throw new Notice('Open a tracked text file in a local Git folder first.');
    }
    const version = doc.version;
    const ext = vscode.extensions.getExtension('vscode.git');
    const api = ext && (await ext.activate()).getAPI(1);
    const repo = api?.getRepository(doc.uri);
    if (!repo || repo.rootUri.scheme !== 'file') {
      throw new Notice('Wait for Git to open the repository, or enable the built-in Git extension.');
    }
    const root = repo.rootUri.fsPath;
    const rel = relative(root, doc.uri.fsPath);
    const git = gitClient(api.git.path, root);
    const revision = await git.head();
    const current = async () => {
      const liveHead = await git.head();
      if (!workspace.isTrusted || window.activeTextEditor?.document !== doc ||
          doc.isClosed || doc.version !== version || liveHead !== revision) {
        throw new Notice('The editor or Git revision changed. Rerun Check My Fix to see the current state.');
      }
    };
    const read = async () => {
      if (doc.lineCount > 10001 || doc.offsetAt(doc.lineAt(doc.lineCount - 1).range.end) > MAX) {
        throw new Notice('Choose a file under 200 KiB and 10,000 lines.');
      }
      const after = doc.getText().replace(/\r\n/g, '\n');
      if (Buffer.byteLength(after, 'utf8') > MAX || after.includes('\0')) {
        throw new Notice('Choose a text file under 200 KiB.');
      }
      return {before: await git.baseline(revision, rel), after, language: doc.languageId};
    };
    return {doc, repo, revision, key: scope(root, rel), file: path.basename(rel), read, current,
      db: path.join(store, 'checks-v1.sqlite3')};
  }

  async function perform(op) {
    if (busy) return;
    busy = true;
    controller = new AbortController();
    post();
    let done = '';  // What a later problem must not hide.
    try {
      const selection = await capture();
      const {doc, file, revision, read, key, current, db} = selection;
      const req = {v: 1, op, scope:key};
      if (op === 'remember') {
        const note = await window.showInputBox({
          title: 'Remember a check for ' + file,
          prompt: 'Save one expectation in local, unencrypted profile storage. Exclude secrets.',
          placeHolder: 'A retry must leave the same balance as the first order.',
          ignoreFocusOut:true,
          validateInput: text => !text.trim() || text.length > 280 || /[\x00-\x1f\x7f]/.test(text)
            ? 'Enter a single line of 1 to 280 characters.' : undefined
        });
        if (!note?.trim()) return;
        req.note = note.trim();
      } else if (op === 'forget') {
        const choice = await window.showWarningMessage('Forget all local checks for ' + file + '?',
          {modal:true, detail:'This clears reminders for this file in this repository.'}, 'Forget checks');
        if (choice !== 'Forget checks') return;
      } else {
        if (op === 'handoff') {
          const choice = await window.showQuickPick([
            {label:'Draft without saved checks', description:'Private by default', include:false},
            {label:'Include saved checks', description:'Inspect for private details before sharing', include:true}
          ], {title:'Open an unsent, editable text draft', ignoreFocusOut:true});
          if (!choice) return;
          req.includeNotes = choice.include;
        }
        Object.assign(req, await read());
      }
      await current();
      const py = workspace.getConfiguration('novoxpert').inspect('pythonPath')?.globalValue;
      const out = await worker(runtime, db, req, py, controller.signal);
      // First, because a person who edits meanwhile has to hear it too.
      if (op === 'forget' && out.erased !== true) throw new Notice(LEFT);
      done = DONE[op] ?? '';
      await current();
      if (op === 'handoff') {
        const draft = await workspace.openTextDocument({language:'plaintext', content:out.draft});
        await window.showTextDocument(draft, {preview:false, viewColumn:vscode.ViewColumn.Beside});
        return;
      }
      watchGit?.dispose();
      watched = doc;
      watchGit = selection.repo.state.onDidChange(() => {
        if (selection.repo.state.HEAD?.commit !== revision) clear();
      });
      result = {file, rev:revision.slice(0,9), dirty:doc.isDirty, op, notes:out.notes, report:out.report};
      if (!panel?.visible) await commands.executeCommand('novoxpert.review.focus');
      post();
      return {op, status:out.report?.status, route:out.report?.route, count:out.notes.length};
    } catch (e) {
      result = {error:done + (e instanceof Notice ? e.message : 'Local action unavailable. Check your trusted workspace, Git and Python settings.')};
      if (!panel?.visible) void window.showWarningMessage(result.error);
      post();
    } finally {
      busy = false;
      controller = undefined;
      post();
    }
  }
  // Design 3.0 rehearsal on invented receipts. Nothing in the project is read or run.
  const cases = [
    {label:'Defective retry debits twice', description:'Inspect an invented shop', implementation:'none', execute:true},
    {label:'Correct issuer-scoped fix', description:'Inspect an invented shop', implementation:'issuer_and_number', execute:true},
    {label:'Plausible number-only fix', description:'Inspect an invented shop', implementation:'number_only', execute:true},
    {label:'Receipts only', description:'Preview the next check, run nothing', execute:false}
  ];
  async function rehearse() {
    if (busy) return;
    const store = storageDir(context.globalStorageUri, vscode.env.remoteName);
    if (!workspace.isTrusted || !store) {
      void window.showWarningMessage('Use a trusted folder in a local VS Code desktop window.');
      return;
    }
    const choice = await window.showQuickPick(cases, {ignoreFocusOut:true,
      title:'Check My Fix · V3 rehearsal. Invented receipts, fixture reader, nothing in your project is read'});
    if (!choice) return;
    busy = true;
    controller = new AbortController();
    const signal = controller.signal;
    post();
    try {
      const request = {v:1, op:'check', initial:1000, execute:choice.execute,
        orders:[['shop-a',27,100,'api'], ['shop-a',27,100,'api'], ['shop-b',27,17,'api']]};
      if (choice.execute) request.implementation = choice.implementation;
      const py = workspace.getConfiguration('novoxpert').inspect('pythonPath')?.globalValue;
      const out = await window.withProgress({location:vscode.ProgressLocation.Notification,
        title:'NovoXpert V3 rehearsal', cancellable:true}, (progress, token) => {
        token.onCancellationRequested(() => controller?.abort());
        progress.report({message:'Planning one local check'});
        return worker(runtime, path.join(store, 'checks-v1.sqlite3'),
          {v:1, op:'v3', scope:'0'.repeat(64), request}, py, signal);
      });
      if (signal.aborted || !out.result) return;
      const r = out.result;
      const lines = ['NovoXpert V3 rehearsal (provider: ' + r.provider + ', invented data, offline)', '',
        'Decision      ' + r.decision + (r.reason ? ' (' + r.reason + ')' : ''),
        'Next check    ' + (r.next ?? '-'),
        'Expected      ' + (r.expected ?? '-'),
        'Observed      ' + (r.observed ?? 'not observed'),
        'Hypotheses    ' + Object.entries(r.hypotheses).map(([k, v]) => k + '=' + v).join(', '),
        'Planned       ' + (r.planned.join(' -> ') || '-') + ' (cost ' + r.planned_cost + ')',
        'Actions run   ' + r.actions_executed + ' · external calls ' + r.external_calls, ''];
      const doc = await workspace.openTextDocument({language:'plaintext', content:lines.join('\n')});
      await window.showTextDocument(doc, {preview:false, viewColumn:vscode.ViewColumn.Beside});
      return {decision:r.decision, provider:r.provider, actions:r.actions_executed};
    } catch (e) {
      if (!signal.aborted) {
        void window.showWarningMessage(e instanceof Notice ? e.message : 'V3 rehearsal unavailable. Check your Python setting.');
      }
    } finally {
      busy = false;
      controller = undefined;
      post();
    }
  }
  for (const [id, op] of Object.entries(ids)) {
    context.subscriptions.push(commands.registerCommand('novoxpert.' + id, () => perform(op)));
  }
  context.subscriptions.push(commands.registerCommand('novoxpert.rehearseV3', rehearse));
}
module.exports = {activate};
