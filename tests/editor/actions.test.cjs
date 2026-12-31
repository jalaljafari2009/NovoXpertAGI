// SPDX-License-Identifier: MIT
// Emulate the small host surface only. Git, Python, SQLite and the planner are real.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {execFileSync, spawn} = require('node:child_process');
const {once} = require('node:events');
const {test} = require('node:test');
const Module = require('node:module');
const root = path.resolve(__dirname, '../..');
const target = process.env.NOVOXPERT_VSIX_DIR || path.join(root,'applications/vscode');
const {gitClient, scope, relative, worker, storageDir} = require(path.join(target,'local.js'));

// Git writes its objects read-only. On Windows such a file cannot be deleted before the flag is cleared.
const writable = dir => {
  for (const entry of fs.readdirSync(dir,{withFileTypes:true})) {
    const full = path.join(dir,entry.name);
    if (entry.isDirectory()) writable(full); else fs.chmodSync(full,0o666);
  }
};
const fixture = t => {
  const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(),'novo-review-'));
  t.after(()=>{writable(dir);fs.rmSync(dir,{recursive:true,force:true});});
  const repo = path.join(dir,'project');
  fs.mkdirSync(repo);
  const git = (...args) => execFileSync('git',args,{cwd:repo,encoding:'utf8'});
  const name = 'order [0] v1.py';
  const file = path.join(repo,name);
  const text = 'def confidential_name(amount):\n    return amount < 0\n';
  fs.writeFileSync(file,text);
  git('init','--quiet');
  git('add','--',name);
  git('-c','user.name=Fixture','-c','user.email=test@example.invalid','commit','--quiet','-m','Baseline');
  return {dir,repo,git,name,file,text};
};

test('literal Git paths, pinned raw bytes, untracked and oversized files',async t=>{
  const {repo,name,git,file,text} = fixture(t);
  const reader = gitClient('git',repo);
  const rev = await reader.head();
  fs.writeFileSync(file,'changed');
  assert.equal(await reader.baseline(rev,name),text);
  await assert.rejects(reader.baseline(rev,'untracked.py'));
  fs.writeFileSync(file,'x'.repeat(205000));
  git('add','-u');
  git('-c','user.name=Fixture','-c','user.email=test@example.invalid','commit','--quiet','-m','Big');
  await assert.rejects(reader.baseline(await reader.head(),name),/200 KiB/);
  assert.equal(await reader.baseline(rev,name),text);
  assert.equal(relative(repo,file),name);
  assert.throws(()=>relative(repo,path.join(repo,'../other')));
  assert.notEqual(scope(repo,name),scope(repo+'2',name));
});

function mock(t, storageScheme='file') {
  const {dir,repo,git,name,file,text} = fixture(t);
  const noop = ()=>({dispose(){}});
  const host = {commands:{},input:'Zero is allowed.',include:false,confirm:false,sent:[],warnings:[]};
  const doc = {uri:{scheme:'file',fsPath:file},version:2,isDirty:true,isClosed:false,
    getText:()=>text.replace('< 0','<= 0'),languageId:'python',lineCount:3,
    lineAt:()=>({range:{end:0}}),offsetAt:()=>text.length+1};
  const state = {HEAD:{commit:git('rev-parse','HEAD').trim()},onDidChange(fn){host.changed=fn;return noop();}};
  const api = {git:{path:'git'},getRepository:()=>({rootUri:{scheme:'file',fsPath:repo},state})};
  const vscode = {
    env:{},ViewColumn:{Beside:2},ExtensionMode:{Production:1,Development:2,Test:3},
    extensions:{getExtension:()=>({activate:async()=>({getAPI:()=>api})})},
    workspace:{isTrusted:true,getWorkspaceFolder:()=>({}),getConfiguration:()=>{host.duringWork?.();return {inspect:()=>({})};},
      onDidCloseTextDocument:noop,onDidChangeTextDocument(fn){host.edited=fn;return noop();},
      openTextDocument:async options=>options},
    commands:{registerCommand(id,fn){host.commands[id]=fn;return noop();},
      executeCommand:id=>host.commands[id]?.()},
    window:{activeTextEditor:{document:doc},onDidChangeActiveTextEditor:noop,
      registerWebviewViewProvider(id,provider){host.provider=provider;return noop();},
      showInputBox:async()=>{host.beforeSave?.();return host.input;},
      showQuickPick:async list=>host.cancel?undefined:list[Number(host.include)],
      showTextDocument:async options=>{host.draft=options;},
      showWarningMessage:async text=>{host.warnings.push(text);return host.confirm?'Forget checks':undefined;}}
  };
  const loader=Module._load;
  const entry=path.join(target,'extension.js');
  delete require.cache[require.resolve(entry)];
  Module._load=function(name,...args){return name==='vscode'?vscode:loader.call(this,name,...args);};
  let extension;
  try {extension=require(entry);} finally {Module._load=loader;}
  const context={extensionPath:target,extensionMode:process.env.NOVOXPERT_VSIX_DIR?1:2,
    globalStorageUri:{scheme:storageScheme,fsPath:path.join(dir,'profile')},subscriptions:[]};
  extension.activate(context);
  t.after(()=>context.subscriptions.forEach(x=>x.dispose()));
  const webview={onDidReceiveMessage(fn){host.send=fn;return noop();},postMessage(val){host.sent.push(val);}};
  host.provider.resolveWebviewView({webview,visible:true,onDidDispose:noop});
  const last=()=>host.sent.at(-1);
  const go=id=>host.commands['novoxpert.'+id]();
  return {host,doc,last,go,webview,state,vscode,dir,file,text};
}

test('three buttons use real planner, recall a note and keep export opt-in',async t=>{
  const {host,doc,last,go,webview,state,file,text} = mock(t);
  assert.equal((webview.html.match(/<button /g)||[]).length,3);
  assert.ok(!webview.html.includes('__NONCE__'));
  assert.ok(webview.html.includes("default-src 'none'"));
  assert.deepEqual(webview.options.localResourceRoots,[]);
  host.send('ready');
  host.send('unrecognized');
  assert.equal(host.sent.length,1);
  const first=await go('check');
  assert.deepEqual(first.route,['compare_lines','inspect_python']);
  assert.equal(last().report.findings[0].kind,'boundary');
  assert.equal(last().dirty,true);
  assert.equal((await go('remember')).count,1);
  assert.deepEqual((await go('check')).route,['recall_checks','compare_lines','inspect_python']);
  assert.equal(last().notes[0],host.input);
  host.cancel=true;
  await go('handoff');
  assert.equal(host.draft,undefined);
  host.cancel=false;
  await go('handoff');
  assert.equal(host.draft.language,'plaintext');
  for (const secret of [host.input,'confidential_name',file,state.HEAD.commit]) {
    assert.equal(host.draft.content.includes(secret),false);
  }
  host.include=true;
  await go('handoff');
  assert.ok(host.draft.content.includes(host.input));
  await go('forget');
  assert.equal((await go('check')).count,1);
  host.confirm=true;
  assert.equal((await go('forget')).count,0);
  assert.equal((await go('check')).count,0);
  assert.equal(fs.readFileSync(file,'utf8'),text);
  host.edited({document:doc,contentChanges:[{}]});
  assert.equal(last().report,undefined);
  await go('check');
  state.HEAD.commit='f'.repeat(40);
  host.changed();
  assert.equal(last().report,undefined);
});

test('trust, remotes, changed document and cancelled saves do not write',async t=>{
  const {host,doc,vscode,dir,go,last} = mock(t);
  vscode.workspace.isTrusted=false;
  await go('check'); assert.match(last().error,/trusted/);
  vscode.workspace.isTrusted=true;
  vscode.env.remoteName='remote';
  await go('remember');assert.match(last().error,/local/);
  delete vscode.env.remoteName;
  host.input=undefined;
  await go('remember');
  host.input='Do not save this';
  host.beforeSave=()=>doc.version++;
  await go('remember'); assert.match(last().error,/revision changed/);
  assert.equal(fs.existsSync(path.join(dir,'profile')),false);
});

// T59: "cleared" is only said when the text is out of the store file as well.
test('Forget says when the text may still be in the file, and then clears it',async t=>{
  const {host,doc,last,go,dir} = mock(t);
  const db = path.join(dir,'profile','checks-v1.sqlite3');
  assert.equal((await go('remember')).count,1);
  // Another program keeps the store open and still reads the old state.
  const hold = "import sqlite3,sys\ndb=sqlite3.connect(sys.argv[1])\ndb.execute('PRAGMA journal_mode=WAL')\n" +
    "db.execute('BEGIN')\ndb.execute('SELECT note FROM checks').fetchall()\nprint('open',flush=True)\nsys.stdin.read()";
  const other = spawn(process.platform==='win32'?'python':'python3',['-I','-S','-c',hold,db]);
  const ended = once(other,'close');
  try {
    await Promise.race([once(other.stdout,'data'),ended.then(()=>assert.fail('The other program did not start'))]);
    host.confirm=true;
    for (const change of [()=>{}, ()=>doc.version++]) {
      host.duringWork=change;
      assert.equal(await go('forget'),undefined);
      assert.match(last().error,/may still be in the store file/);
      assert.equal(last().op,undefined);
      host.duringWork=undefined;
    }
    assert.ok(fs.readFileSync(db).includes(host.input));
  } finally { other.stdin.end(); await ended; }
  assert.equal((await go('forget')).count,0);
  assert.equal(last().op,'forget');
  assert.equal(last().error,undefined);
  assert.equal(fs.readFileSync(db).includes(host.input),false);
});

test('a Forget that was stopped at the time limit does not advise a smaller change',async t=>{
  const cp = require('node:child_process'), real = cp.execFile;
  t.after(()=>{cp.execFile=real;});
  cp.execFile=(file,args,options,done)=>{setImmediate(done,Object.assign(new Error('stopped'),{killed:true}));
    return {stdin:{on(){},end(){}}};};
  const stopped = op => worker(root,path.join(root,'unused'),{op},process.execPath);
  await assert.rejects(stopped('forget'),/may still be in the store file/);
  await assert.rejects(stopped('review'),/Try a smaller change/);
});

test('a change during the write does not hide that it was done',async t=>{
  const {host,doc,last,go} = mock(t);
  const change = ()=>doc.version++;
  host.duringWork=change;
  assert.equal(await go('remember'),undefined);
  assert.match(last().error,/^Saved\. The editor or Git revision changed/);
  assert.equal(await go('check'),undefined);
  assert.match(last().error,/^The editor or Git revision changed/);
  host.duringWork=undefined;
  assert.equal((await go('check')).count,1);
  host.confirm=true;
  host.duringWork=change;
  assert.equal(await go('forget'),undefined);
  assert.match(last().error,/^Cleared\. The editor or Git revision changed/);
  host.duringWork=undefined;
  assert.equal((await go('check')).count,0);
  // The worker refuses this line: nothing may call it saved.
  host.input='x'.repeat(281);
  assert.equal(await go('remember'),undefined);
  assert.doesNotMatch(last().error,/Saved/);
});

test('an explicit relative interpreter is refused',async()=>{
  assert.throws(()=>worker(root,'unused',{},'./python'),/absolute/);
});

// E1 regression: VS Code 1.145 desktop exposes the local profile as vscode-userdata.
test('a local vscode-userdata profile is accepted, remote and web storage are not',async t=>{
  const local = path.join(root,'profile');
  assert.equal(storageDir({scheme:'vscode-userdata',fsPath:local}),local);
  assert.equal(storageDir({scheme:'file',fsPath:local}),local);
  assert.equal(storageDir({scheme:'vscode-userdata',fsPath:local},'ssh-remote'),undefined);
  assert.equal(storageDir({scheme:'vscode-remote',fsPath:local}),undefined);
  assert.equal(storageDir({scheme:'vscode-userdata',fsPath:'relative/profile'}),undefined);
  const {go,last,dir} = mock(t,'vscode-userdata');
  assert.deepEqual((await go('check')).route,['compare_lines','inspect_python']);
  assert.equal((await go('remember')).count,1);
  assert.ok(fs.existsSync(path.join(dir,'profile','checks-v1.sqlite3')));
  assert.equal(last().error,undefined);
});

// Design 3.0: the rehearsal command reaches the same service as the CLI.
test('V3 rehearsal is labelled, cancellable and never writes reminders',async t=>{
  const {host,go,vscode,dir} = mock(t);
  vscode.ProgressLocation={Notification:15};
  vscode.window.withProgress=async(options,task)=>{host.progress=options;
    return task({report(){}},{onCancellationRequested(){}});};
  assert.deepEqual(await go('rehearseV3'),{decision:'rejected',provider:'fixture',actions:1});
  assert.equal(host.progress.cancellable,true);
  assert.ok(host.draft.content.includes('provider: fixture'));
  assert.ok(host.draft.content.includes('Observed      783'));
  host.include=true;
  assert.deepEqual(await go('rehearseV3'),{decision:'verified',provider:'fixture',actions:1});
  assert.ok(host.draft.content.includes('Observed      883'));
  host.draft=undefined;
  vscode.window.withProgress=async(options,task)=>{let stop;
    const run=task({report(){}},{onCancellationRequested(fn){stop=fn;}});stop();return run;};
  const warnings=host.warnings.length;
  assert.equal(await go('rehearseV3'),undefined);
  assert.equal(host.draft,undefined);
  assert.equal(host.warnings.length,warnings);
  host.cancel=true;
  assert.equal(await go('rehearseV3'),undefined);
  host.cancel=false;
  vscode.workspace.isTrusted=false;
  assert.equal(await go('rehearseV3'),undefined);
  assert.match(host.warnings.at(-1),/trusted/);
  assert.equal(fs.existsSync(path.join(dir,'profile')),false);
});

// T27: the editor worker forwards a v3 handoff. Its approval binds bytes and destination.
test('a forwarded handoff approval is void for other bytes or another destination',async t=>{
  const crypto = require('node:crypto');
  const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(),'novo-approval-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const db = path.join(dir,'checks-v1.sqlite3');
  const hex = value => crypto.createHash('sha256').update(value).digest('hex');
  // Python side: digest(canonical([destination, sha256(bytes)])).
  const approval = (bytes, destination) => hex(JSON.stringify([destination, hex(bytes)]));
  const ask = initial => worker(root, db, {v:1, op:'v3', scope:'0'.repeat(64), request:{v:1,
    op:'handoff', initial, execute:true, implementation:'issuer_and_number',
    orders:[['shop-a',27,100,'api'],['shop-a',27,100,'api']]}}).then(out=>out.result);
  const first = await ask(1000), second = await ask(999);
  assert.equal(first.transmitted,false);
  assert.equal(first.approval_destination,'local-file');
  const bytes = Buffer.from(first.preview,'utf8');
  assert.equal(first.approval_digest, approval(bytes,'local-file'));
  assert.notEqual(first.approval_digest, approval(bytes,'usb-drive'));
  assert.notEqual(first.approval_digest, approval(Buffer.concat([bytes,Buffer.from('\n')]),'local-file'));
  assert.notEqual(first.approval_digest, hex(bytes));
  assert.notEqual(second.preview, first.preview);
  assert.notEqual(second.approval_digest, first.approval_digest);
  assert.equal(fs.existsSync(db),false);
});
