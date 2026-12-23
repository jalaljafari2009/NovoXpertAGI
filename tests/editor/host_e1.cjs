// SPDX-License-Identifier: MIT
// E1 acceptance in a real Extension Development Host. Run only on disposable fixtures
// made by scripts/make_editor_demo.py, in a fresh editor profile. Native dialogs are
// answered by replacing the window functions inside the host. Nothing is sent anywhere.
// NOVO_E1_PHASE selects the scenario. NOVO_E1_OUT receives a JSON result outside the checkout.
'use strict';
const vscode = require('vscode');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const cp = require('node:child_process');

const {window, workspace, commands} = vscode;
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const results = [];
const NOTE = 'Keep zero-price orders valid.';

function record(name, data) { results.push({name, ...data}); }

async function within(promise, ms, label) {
  let timer;
  const limit = new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('timeout: ' + label)), ms); });
  try { return await Promise.race([promise, limit]); } finally { clearTimeout(timer); }
}

// The test cannot replace another extension's dialogs, so it answers the real ones
// through workbench commands. Modal confirmations are native and are checked manually.
async function drive(op, {input, pick, during} = {}) {
  await sleep(900);
  if (during) await during();
  if (op === 'remember') {
    if (input === undefined) return commands.executeCommand('workbench.action.closeQuickOpen');
    await vscode.env.clipboard.writeText(input);
    await commands.executeCommand('editor.action.clipboardPasteAction');
    await sleep(200);
  } else if (op === 'handoff' || op === 'rehearseV3') {
    if (pick === undefined) return commands.executeCommand('workbench.action.closeQuickOpen');
    for (let i = 0; i < pick; i++) await commands.executeCommand('workbench.action.quickOpenSelectNext');
  }
  await commands.executeCommand('workbench.action.acceptSelectedQuickOpenItem');
  await sleep(300);
  // An unaccepted dialog would leave the command waiting. Close it so the run fails visibly.
  await commands.executeCommand('workbench.action.closeQuickOpen');
}

async function open(name) {
  const folder = workspace.workspaceFolders?.[0];
  assert.ok(folder, 'Expected a disposable fixture folder.');
  const uri = vscode.Uri.joinPath(folder.uri, name);
  const doc = await workspace.openTextDocument(uri);
  await window.showTextDocument(doc, {preview: false});
  const api = (await vscode.extensions.getExtension('vscode.git').activate()).getAPI(1);
  for (let i = 0; i < 100 && !api.getRepository(uri)?.state.HEAD?.commit; i++) await sleep(150);
  assert.ok(api.getRepository(uri)?.state.HEAD?.commit, 'Built-in Git did not open the fixture.');
  return doc;
}

async function run(id, options) {
  const before = new Set(workspace.textDocuments.filter(d => d.isUntitled));
  const pending = Promise.resolve(commands.executeCommand('novoxpert.' + id));
  if (options) await drive(id, options);
  const out = await within(pending, 20000, id);
  const drafts = workspace.textDocuments.filter(d => d.isUntitled && !before.has(d)).map(d => d.getText());
  return {out: out ?? null, drafts};
}

function git(root, ...args) {
  return cp.execFileSync('git', ['-c', 'user.name=NovoXpertAGI contributors',
    '-c', 'user.email=contributors@novoxpertagi.invalid', ...args], {cwd: root}).toString().trim();
}

const phases = {
  // Fixture A: review, reminders, cancellations, drafts, stale document and HEAD.
  async first() {
    const doc = await open('orders.py');
    const root = workspace.workspaceFolders[0].uri.fsPath;
    const disk = fs.readFileSync(doc.uri.fsPath);
    const head = git(root, 'rev-parse', 'HEAD');
    // The sidebar opens itself after a successful review. Errors surface as warnings until then.
    await commands.executeCommand('workbench.action.closeSidebar');
    const check = await run('check');
    record('review', check);
    assert.equal(check.out.status, 'reviewed');
    assert.deepEqual(check.out.route, ['compare_lines', 'inspect_python']);
    assert.equal(check.out.count, 0);

    const cancelled = await run('remember', {input: undefined});
    record('remember-cancelled', cancelled);
    assert.equal(cancelled.out, null);
    for (const label of ['remember', 'remember-again']) {
      const saved = await run('remember', {input: NOTE});
      record(label, saved);
      assert.equal(saved.out.count, 1);
    }
    const recall = await run('check');
    record('review-with-reminder', recall);
    assert.deepEqual(recall.out.route, ['recall_checks', 'compare_lines', 'inspect_python']);


    const privateDraft = await run('handoff', {pick: 0});
    record('draft-private', {drafts: privateDraft.drafts.length});
    assert.equal(privateDraft.drafts.length, 1);
    const text = privateDraft.drafts[0];
    assert.match(text, /^Local review handoff/);
    assert.match(text, /No tests were run/);
    for (const secret of [NOTE, 'orders.py', 'eligible', 'amount', root, head, head.slice(0, 9)]) {
      assert.ok(!text.includes(secret), 'private draft leaked ' + secret);
    }
    await window.showTextDocument(doc, {preview: false});
    const withNotes = await run('handoff', {pick: 1});
    record('draft-with-notes', {drafts: withNotes.drafts.length});
    assert.ok(withNotes.drafts[0].includes(NOTE));
    assert.ok(!withNotes.drafts[0].includes('eligible'));
    await window.showTextDocument(doc, {preview: false});
    const noDraft = await run('handoff', {pick: undefined});
    record('draft-cancelled', noDraft);
    assert.equal(noDraft.drafts.length, 0);

    await commands.executeCommand('workbench.action.closeSidebar');
    const edited = await run('handoff', {pick: 0, during: async () => {
      const edit = new vscode.WorkspaceEdit();
      edit.insert(doc.uri, doc.lineAt(doc.lineCount - 1).range.end, '\n# draft');
      await workspace.applyEdit(edit);
    }});
    record('changed-document', edited);
    assert.equal(edited.drafts.length, 0);
    const undo = new vscode.WorkspaceEdit();
    undo.delete(doc.uri, new vscode.Range(doc.lineCount - 2, doc.lineAt(doc.lineCount - 2).range.end.character,
      doc.lineCount - 1, doc.lineAt(doc.lineCount - 1).range.end.character));
    await workspace.applyEdit(undo);
    await doc.save();
    assert.deepEqual(fs.readFileSync(doc.uri.fsPath), disk);

    const moved = await run('handoff', {pick: 0, during: async () => {
      git(root, 'commit', '--allow-empty', '-qm', 'Move HEAD during review');
    }});
    record('changed-head', moved);
    assert.equal(moved.drafts.length, 0);
    const fresh = await run('check');
    record('review-after-head-change', fresh);
    assert.equal(fresh.out.status, 'reviewed');
    assert.deepEqual(fs.readFileSync(doc.uri.fsPath), disk, 'source must stay unchanged');
  },

  // Fixture B: a different repository with the same relative filename.
  async other() {
    await open('orders.py');
    const check = await run('check');
    record('same-name-other-repo', check);
    assert.equal(check.out.count, 0);
    assert.ok(!check.out.route.includes('recall_checks'));
  },

  // Fixture A after a full editor restart with the same profile.
  async restart() {
    await open('orders.py');
    const recall = await run('check');
    record('reminder-after-restart', recall);
    assert.equal(recall.out.count, 1);
    assert.ok(recall.out.route.includes('recall_checks'));
  },

  // Fixture A with the profile from the first phase. The native modal is answered outside
  // the host, first with Cancel and then with "Forget checks", by an operator or an
  // accessibility tool restricted to this disposable editor instance.
  async forget() {
    await open('orders.py');
    await commands.executeCommand('workbench.action.closeSidebar');
    const before = await run('check');
    record('forget-before', before);
    assert.equal(before.out.count, 1);
    record('forget-cancelled', await run('forget'));
    const kept = await run('check');
    record('forget-kept', kept);
    assert.equal(kept.out.count, 1, 'Cancel must keep the reminder');
    record('forget-confirmed', await run('forget'));
    const gone = await run('check');
    record('forget-gone', gone);
    assert.equal(gone.out.count, 0, 'Confirm must clear the reminder');
    assert.ok(!gone.out.route.includes('recall_checks'));
  },

  // Fixture C: limits, another language, invalid syntax and an untracked file.
  async limits() {
    await commands.executeCommand('workbench.action.closeSidebar');
    for (const [name, expectWarning] of [['notes.md', null], ['bad.py', null],
      ['big.py', /200 KiB/], ['untracked.py', /tracked version/]]) {
      await open(name);
      const res = await run('check');
      record('limits:' + name, res);
      if (expectWarning) {
        assert.equal(res.out, null, name + ' must be refused');
      } else {
        assert.ok(res.out && res.out.status !== 'verified', name + ' must not claim verification');
      }
    }
  },

  // Design 3.0 rehearsal on invented receipts, in a fresh profile on fixture A.
  async v3() {
    const doc = await open('orders.py');
    const disk = fs.readFileSync(doc.uri.fsPath);
    await commands.executeCommand('workbench.action.closeSidebar');
    const expected = [
      ['v3-defective', 0, 'rejected', 1, /Observed {6}783/],
      ['v3-issuer-fix', 1, 'verified', 1, /Observed {6}883/],
      ['v3-number-only', 2, 'rejected', 1, /Observed {6}900/],
      ['v3-receipts-only', 3, 'unresolved', 0, /Observed {6}not observed/],
    ];
    for (const [label, pick, decision, actions, observed] of expected) {
      await window.showTextDocument(doc, {preview: false});
      const res = await run('rehearseV3', {pick});
      record(label, res);
      assert.equal(res.out.provider, 'fixture');
      assert.equal(res.out.actions, actions);
      assert.equal(res.out.decision, decision);
      assert.equal(res.drafts.length, 1);
      assert.match(res.drafts[0], /provider: fixture, invented data, offline/);
      assert.match(res.drafts[0], /external calls 0/);
      assert.match(res.drafts[0], observed);
      assert.ok(!res.drafts[0].includes('orders.py'), 'rehearsal must not mention project files');
    }
    await window.showTextDocument(doc, {preview: false});
    const cancelled = await run('rehearseV3', {pick: undefined});
    record('v3-cancelled', cancelled);
    assert.equal(cancelled.out, null);
    assert.equal(cancelled.drafts.length, 0);
    // The rehearsal never writes reminders: a review in the same profile recalls nothing.
    await window.showTextDocument(doc, {preview: false});
    const check = await run('check');
    record('v3-then-review', check);
    assert.equal(check.out.status, 'reviewed');
    assert.equal(check.out.count, 0);
    assert.ok(!check.out.route.includes('recall_checks'));
    assert.deepEqual(fs.readFileSync(doc.uri.fsPath), disk, 'source must stay unchanged');
  },

  // Windows, normal window through e1_driver, fresh profile on fixture A. novoxpert.pythonPath
  // points to a folder made by make_slow_python.py. press_progress_cancel.ps1 presses the real
  // Cancel button from outside and writes press.log into that folder. Nothing here cancels.
  async cancel() {
    const doc = await open('orders.py');
    const disk = fs.readFileSync(doc.uri.fsPath);
    await commands.executeCommand('workbench.action.closeSidebar');
    const text = doc.getText();
    const python = workspace.getConfiguration('novoxpert').inspect('pythonPath')?.globalValue;
    assert.ok(python, 'Expected the slowable test interpreter.');
    const home = path.dirname(python);
    const lines = name => {
      try { return fs.readFileSync(path.join(home, name), 'utf8').trim().split('\n').map(line => JSON.parse(line)); }
      catch { return []; }
    };
    const alive = pid => { try { process.kill(pid, 0); return true; } catch { return false; } };
    // Runs one rehearsal and watches its worker process while the command is pending.
    const watch = async label => {
      await window.showTextDocument(doc, {preview: false});
      const seen = lines('workers.log').length;
      let done = false, running = false, endedMs = null;
      // A busy desktop can need more than the usual 900 ms before the Quick Pick accepts.
      const pending = run('rehearseV3', {pick: 1, during: () => sleep(1500)}).finally(() => { done = true; });
      pending.catch(() => {}); // Awaited below, after the watch loop.
      let start;
      while (!done || (start && endedMs === null && Date.now() - start.ms < 15000)) {
        start ??= lines('workers.log').slice(seen).find(e => e.event === 'start');
        if (start && endedMs === null) {
          if (alive(start.pid)) running = true; else endedMs = Date.now();
        }
        await sleep(25);
      }
      const res = await pending;
      const returnedMs = Date.now();
      await sleep(1500); // A late draft or a surviving worker would show up here.
      const events = lines('workers.log').slice(seen);
      const drafts = workspace.textDocuments.filter(d => d.isUntitled).length;
      const row = {out: res.out, drafts: res.drafts.length, openDrafts: drafts, running, endedMs, returnedMs,
        slow: start?.slow, pid: start?.pid, startMs: start?.ms, workers: events.filter(e => e.event === 'start').length,
        continued: events.some(e => e.event === 'continue'), aliveAfter: start ? alive(start.pid) : null,
        db: start?.argv.at(-1)};
      record(label, row);
      assert.equal(row.workers, 1, label + ' must start one worker');
      assert.ok(row.running && row.endedMs && !row.aliveAfter, label + ' worker must run and then end');
      return row;
    };
    const slow = path.join(home, 'slow');
    fs.writeFileSync(slow, '');

    const cancelled = await watch('cancel-pressed');
    const press = lines('press.log').find(e => e.event === 'press');
    record('cancel-press-log', {press: press ?? null});
    assert.ok(press, 'The real Cancel button was not pressed.');
    assert.equal(press.button, 'Cancel');
    assert.match(press.notification, /NovoXpert V3 rehearsal/);
    assert.ok(cancelled.slow && cancelled.startMs < press.ms, 'the press must hit a running worker');
    assert.ok(press.ms <= cancelled.endedMs, 'the worker must outlive the press');
    assert.ok(cancelled.endedMs - press.ms < 2000, 'the press must end the worker promptly');
    assert.equal(cancelled.continued, false, 'the worker must end before doing any work');
    assert.equal(cancelled.out, null);
    assert.equal(cancelled.openDrafts, 0, 'no draft may open');
    assert.equal(fs.existsSync(cancelled.db), false, 'no reminder store may exist');

    // Control: the same slowed worker without a press finishes and opens its draft.
    const control = await watch('slow-not-cancelled');
    assert.ok(control.slow && control.continued);
    assert.equal(control.out.decision, 'verified');
    assert.equal(control.drafts, 1);

    fs.unlinkSync(slow);
    const later = await watch('later-normal-run');
    assert.equal(later.slow, false);
    assert.equal(later.out.decision, 'verified');
    assert.equal(later.drafts, 1);
    await window.showTextDocument(doc, {preview: false});
    const check = await run('check');
    // The window can take focus and stray typing. Report a changed buffer by size only.
    const typed = doc.getText().length - text.length;
    record('cancel-then-review', {out: check.out, dirty: doc.isDirty, bufferDelta: typed});
    assert.equal(doc.getText(), text, 'the test buffer changed during the phase');
    assert.equal(check.out.status, 'reviewed');
    assert.equal(check.out.count, 0);
    assert.equal(fs.existsSync(cancelled.db), false, 'no reminder store may exist');
    assert.equal(lines('press.log').filter(e => e.event === 'press').length, 1);
    assert.deepEqual(fs.readFileSync(doc.uri.fsPath), disk, 'source must stay unchanged');
  },

  // Restricted mode: the extension must not scan, write or run anything.
  async restricted() {
    assert.equal(workspace.isTrusted, false, 'Expected restricted mode.');
    // Built-in Git is itself unavailable here, so open the file without waiting for it.
    const uri = vscode.Uri.joinPath(workspace.workspaceFolders[0].uri, 'orders.py');
    await window.showTextDocument(await workspace.openTextDocument(uri));
    let outcome;
    try { outcome = {out: await within(Promise.resolve(commands.executeCommand('novoxpert.check')), 8000, 'restricted') ?? null}; }
    catch (e) { outcome = {error: String(e.message || e).slice(0, 120)}; }
    record('restricted', {...outcome, active: vscode.extensions.getExtension('novoxpert-lab.novoxpert-local')?.isActive ?? null});
    assert.ok(!outcome.out, 'No review may run in restricted mode.');
    let v3;
    try { v3 = {out: await within(Promise.resolve(commands.executeCommand('novoxpert.rehearseV3')), 8000, 'restricted-v3') ?? null}; }
    catch (e) { v3 = {error: String(e.message || e).slice(0, 120)}; }
    const drafts = workspace.textDocuments.filter(d => d.isUntitled).length;
    record('restricted-v3', {...v3, drafts});
    assert.ok(!v3.out, 'No rehearsal may run in restricted mode.');
    assert.equal(drafts, 0);
  },
};

exports.run = async function () {
  const phase = process.env.NOVO_E1_PHASE || 'first';
  let error = null;
  const clipboard = await vscode.env.clipboard.readText();
  try { await phases[phase](); } catch (e) { error = String(e.stack || e); }
  finally { await vscode.env.clipboard.writeText(clipboard); }
  if (process.env.NOVO_E1_OUT) {
    fs.writeFileSync(process.env.NOVO_E1_OUT, JSON.stringify({phase, error, results,
      editor: vscode.version, platform: process.platform}, null, 2));
  }
  if (error) throw new Error(error);
  console.log('NovoXpert E1 phase ' + phase + ' completed.');
};
