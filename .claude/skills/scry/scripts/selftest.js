#!/usr/bin/env node
/**
 * Smoke test for the packaged skill and CLI. stdlib only, no network.
 *   npm test
 */
'use strict';
const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
let failed = 0;
function check(name, fn) {
  try {
    const detail = fn();
    console.log(`ok    ${name}${detail ? '  — ' + detail : ''}`);
  } catch (e) {
    failed++;
    console.log(`FAIL  ${name}  — ${e.message}`);
  }
}

check('SKILL.md exists', () => {
  if (!fs.existsSync(path.join(ROOT, 'SKILL.md'))) throw new Error('missing');
});

check('frontmatter has name and description', () => {
  const t = fs.readFileSync(path.join(ROOT, 'SKILL.md'), 'utf8');
  const m = t.match(/^---\n([\s\S]*?)\n---\n/);
  if (!m) throw new Error('no frontmatter');
  const name = (m[1].match(/^name:\s*(\S+)/m) || [])[1];
  const desc = (m[1].match(/^description:\s*(.+)$/m) || [])[1] || '';
  if (!name) throw new Error('no name');
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(name)) throw new Error(`bad name: ${name}`);
  if (name.length > 64) throw new Error('name too long');
  const dlen = desc.replace(/^"|"$/g, '').length;
  if (dlen < 1 || dlen > 1024) throw new Error(`description ${dlen} chars`);
  return `name=${name}, description=${dlen}/1024`;
});

check('every reference the skill cites exists', () => {
  const t = fs.readFileSync(path.join(ROOT, 'SKILL.md'), 'utf8');
  const refs = [...t.matchAll(/`((?:references|scripts|eval)\/[A-Za-z0-9_.-]+)`/g)]
    .map((m) => m[1]);
  const missing = refs.filter((r) => !fs.existsSync(path.join(ROOT, r)));
  if (missing.length) throw new Error(`missing: ${missing.join(', ')}`);
  return `${new Set(refs).size} referenced`;
});

check('eval items are well formed', () => {
  const data = JSON.parse(fs.readFileSync(path.join(ROOT, 'eval/items.json'), 'utf8'));
  const S = new Set(['confirmed','corrected','limited','conflicted','inference','not verified','rejected']);
  if (data.items.length !== 30) throw new Error(`${data.items.length} items, expected 30`);
  const ids = new Set();
  for (const i of data.items) {
    if (ids.has(i.id)) throw new Error(`duplicate id ${i.id}`);
    ids.add(i.id);
    if (!S.has(i.expected_status)) throw new Error(`${i.id}: bad status`);
  }
  const cats = {};
  for (const i of data.items) cats[i.category] = (cats[i.category] || 0) + 1;
  return JSON.stringify(cats);
});

check('no install scripts in package.json', () => {
  const p = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
  const bad = ['preinstall','install','postinstall','prepare']
    .filter((s) => p.scripts && p.scripts[s]);
  if (bad.length) throw new Error(`found ${bad.join(', ')}`);
  return 'none';
});

check('package name is not the taken one', () => {
  const p = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
  if (p.name === 'scry') throw new Error('"scry" is taken on npm');
  return p.name;
});

check('CLI runs and reports its root', () => {
  const out = execFileSync(process.execPath, [path.join(ROOT, 'scripts/cli.js'), '--where'])
    .toString().trim();
  if (out !== ROOT) throw new Error(`unexpected root: ${out}`);
  return out;
});

check('CLI installs a clean folder', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'scry-'));
  execFileSync(process.execPath,
    [path.join(ROOT, 'scripts/cli.js'), '-a', 'claude-code', '-y'],
    { cwd: tmp });
  const dest = path.join(tmp, '.claude/skills/scry');
  if (!fs.existsSync(path.join(dest, 'SKILL.md'))) throw new Error('no SKILL.md');
  if (fs.existsSync(path.join(dest, 'assets'))) throw new Error('assets leaked in');
  if (fs.existsSync(path.join(dest, 'README.md'))) throw new Error('repo README leaked in');
  const n = fs.readdirSync(path.join(dest, 'references')).length;
  if (n !== 6) throw new Error(`${n} references, expected 6`);
  fs.rmSync(tmp, { recursive: true, force: true });
  return `6 references, no assets`;
});

console.log(failed ? `\n${failed} failure(s)` : '\nall passed');
process.exit(failed ? 1 : 0);
