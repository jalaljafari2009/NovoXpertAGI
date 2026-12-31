// SPDX-License-Identifier: MIT
'use strict';
const cp = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { promisify } = require('node:util');
const run = promisify(cp.execFile);
const MAX = 200 * 1024;
const BIN = process.platform === 'win32';

class Notice extends Error {}
const LEFT = 'The reminders for this file are off the list, but their text may still be in the store file. ' +
  'Close other VS Code windows, then run Forget Checks for Active File once more.';
const STOPPED = 'Forget stopped at the time limit. The text of the reminders may still be in the store file. Run it once more.';

function env() {
  const clean = {};
  for (const name of ['HOME', 'USERPROFILE', 'SystemRoot', 'WINDIR', 'TEMP', 'TMP',
    'LANG', 'LC_ALL', 'LOCALAPPDATA', 'APPDATA', 'PATH']) {
    if (process.env[name]) clean[name] = process.env[name];
  }
  return clean;
}
function resolveBin(configured, defaults) {
  if (configured && !path.isAbsolute(configured)) throw new Notice('Use an absolute path to a trusted executable.');
  const dirs = (process.env.PATH || '').split(path.delimiter).filter(p => path.isAbsolute(p));
  const names = configured ? [configured] : defaults.flatMap(name => dirs.map(d => path.join(d, name + (BIN ? '.exe' : ''))));
  for (const candidate of names) {
    if (BIN && !/\.exe$/i.test(candidate)) continue;
    try {
      fs.accessSync(candidate, fs.constants.X_OK);
      if (fs.statSync(candidate).isFile()) return candidate;
    } catch { /* Try the next absolute location. */ }
  }
  throw new Notice('Executable missing. Check Git and set NovoXpert: Python Path in User Settings.');
}
function storageDir(uri, remoteName) {
  // Desktop VS Code 1.145 exposes the local profile as vscode-userdata. Remote and web storage are refused.
  if (remoteName || !uri || !['file', 'vscode-userdata'].includes(uri.scheme)) return undefined;
  return typeof uri.fsPath === 'string' && path.isAbsolute(uri.fsPath) ? uri.fsPath : undefined;
}
function scope(root, rel) {
  return crypto.createHash('sha256').update(JSON.stringify([root, rel])).digest('hex');
}
function relative(root, file) {
  const rel = path.relative(root, file).split(path.sep).join('/');
  if (rel === '..' || rel.startsWith('../') || path.isAbsolute(rel) || !rel ||
      /[\x00-\x1f\x7f]/.test(rel) || rel.split('/').includes('.git')) {
    throw new Notice('Choose a regular tracked file inside the current repository.');
  }
  return rel;
}

function gitClient(executable, root) {
  const exe = resolveBin(path.isAbsolute(executable) ? executable : '', ['git']);
  const options = { cwd: root, windowsHide: true, shell: false, timeout: 4000,
    maxBuffer: MAX + 4096, encoding: 'buffer', env: { ...env(), GIT_NO_LAZY_FETCH: '1',
      GIT_TERMINAL_PROMPT: '0', GIT_ALLOW_PROTOCOL: '', GIT_OPTIONAL_LOCKS: '0',
      GIT_CONFIG_NOSYSTEM: '1', GIT_CONFIG_GLOBAL: BIN ? 'NUL' : '/dev/null' } };
  async function git(...args) {
    try {
      const res = await run(exe, ['--no-pager', '--no-replace-objects', '--literal-pathspecs', ...args], options);
      return res.stdout;
    } catch { throw new Notice('Cannot read the local Git baseline. Check the repository and its first commit.'); }
  }
  async function head() {
    const rev = (await git('rev-parse', '--verify', 'HEAD^{commit}')).toString().trim();
    if (!/^(?:[a-f0-9]{40}|[a-f0-9]{64})$/.test(rev)) throw new Notice('A local Git commit is required.');
    return rev;
  }
  async function baseline(rev, rel) {
    // Never request a text conversion or run a project diff command.
    const entry = (await git('ls-tree', '-z', '-l', rev, '--', rel)).toString('utf8');
    const row = /^(100644|100755) blob ([a-f0-9]{40,64}) +(\d+)\t([^\0]+)\0$/.exec(entry);
    if (!row || row[4] !== rel) throw new Notice('This file needs a regular tracked version at HEAD. New files and renames have no baseline here.');
    if (Number(row[3]) > MAX) throw new Notice('The baseline exceeds the 200 KiB limit.');
    const blob = await git('cat-file', 'blob', row[2]);
    if (blob.length !== Number(row[3]) || blob.includes(0)) throw new Notice('Select a UTF-8 text file.');
    try { return new TextDecoder('utf-8', {fatal:true}).decode(blob).replace(/\r\n/g, '\n'); }
    catch { throw new Notice('The baseline must be UTF-8 text.'); }
  }
  return {head, baseline};
}

function worker(root, db, request, configured, signal) {
  const executable = resolveBin(configured, BIN ? ['python', 'python3'] : ['python3', 'python']);
  const script = path.join(root, 'applications', 'cli', 'editor_worker.py');
  const bad = 'Worker unavailable. Select a trusted Python 3.10+ with SQLite in User Settings.';
  return new Promise((resolve, reject) => {
    const child = cp.execFile(executable, ['-I', '-S', '-B', script, db],
      {cwd: root, shell: false, env: env(), timeout: 6500, maxBuffer: 256 * 1024,
       windowsHide: true, encoding: 'utf8', signal}, (error, stdout) => {
        if (error?.killed && request.op === 'forget') return reject(new Notice(STOPPED));
        if (error) return reject(new Notice(error.killed ? 'Review stopped at the worker limit. Try a smaller change.' : bad));
        let response;
        try { response = JSON.parse(stdout); } catch { return reject(new Notice(bad)); }
        if (response.error === 'storage') return reject(new Notice('Local checks store unavailable. Check your VS Code profile permissions.'));
        if (response.error === 'capacity') return reject(new Notice('Twenty checks already saved. Use Forget Checks for Active File to clear them.'));
        if (response.v !== 1 || response.op !== request.op) return reject(new Notice('Review could not finish. Check the input and Python version.'));
        resolve(response);
      });
    child.stdin.on('error', () => {}); // Exit and pipe errors share the completion handler.
    child.stdin.end(JSON.stringify(request), 'utf8');
  });
}
module.exports = {LEFT, MAX, Notice, scope, relative, worker, gitClient, storageDir};
