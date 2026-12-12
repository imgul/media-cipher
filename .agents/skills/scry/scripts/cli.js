#!/usr/bin/env node
/**
 * scry-skill — install the scry Agent Skill into the agents on this machine.
 *
 * stdlib only. No dependencies. No network calls. Writes files and does nothing else.
 *
 *   npx scry-skill                 detect agents, ask, install
 *   npx scry-skill --list          show what would be installed and where
 *   npx scry-skill -g              install to ~ instead of the current project
 *   npx scry-skill -a cursor       target one agent (repeatable)
 *   npx scry-skill -y              no prompts
 *   npx scry-skill --copy          copy instead of symlink
 *   npx scry-skill --uninstall     remove what this installed
 *   npx scry-skill --where         print the package root
 */

'use strict';

const fs = require('fs');
const path = require('path');
const os = require('os');
const readline = require('readline');

const ROOT = path.resolve(__dirname, '..');
const SKILL_NAME = 'scry';

// Everything the skill needs to run, and nothing else. assets/ and the repo
// docs are for humans reading GitHub and are deliberately not installed.
const INCLUDE = ['SKILL.md', 'LICENSE', 'references', 'scripts', 'eval'];

// Where each agent looks. Project scope is relative to cwd; global to home.
const AGENTS = {
  'claude-code': { label: 'Claude Code', project: '.claude/skills', global: '.claude/skills' },
  'codex':       { label: 'Codex',       project: '.agents/skills', global: '.agents/skills' },
  'cursor':      { label: 'Cursor',      project: '.agents/skills', global: '.agents/skills' },
  'gemini-cli':  { label: 'Gemini CLI',  project: '.agents/skills', global: '.agents/skills' },
  'opencode':    { label: 'OpenCode',    project: '.agents/skills', global: '.agents/skills' },
  'copilot':     { label: 'GitHub Copilot', project: '.github/skills', global: '.github/skills' },
  'windsurf':    { label: 'Windsurf',    project: '.windsurf/skills', global: '.windsurf/skills' },
  'cline':       { label: 'Cline',       project: '.agents/skills', global: '.agents/skills' },
  'zed':         { label: 'Zed',         project: '.agents/skills', global: '.agents/skills' },
};

const C = process.stdout.isTTY
  ? {
      dim: (s) => `\x1b[2m${s}\x1b[0m`,
      bold: (s) => `\x1b[1m${s}\x1b[0m`,
      green: (s) => `\x1b[32m${s}\x1b[0m`,
      yellow: (s) => `\x1b[33m${s}\x1b[0m`,
      red: (s) => `\x1b[31m${s}\x1b[0m`,
      cyan: (s) => `\x1b[36m${s}\x1b[0m`,
    }
  : new Proxy({}, { get: () => (s) => s });

function parseArgs(argv) {
  const opts = {
    list: false, global: false, yes: false, copy: false,
    uninstall: false, where: false, agents: [], help: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--list' || a === '-l') opts.list = true;
    else if (a === '--global' || a === '-g') opts.global = true;
    else if (a === '--yes' || a === '-y') opts.yes = true;
    else if (a === '--copy') opts.copy = true;
    else if (a === '--uninstall') opts.uninstall = true;
    else if (a === '--where') opts.where = true;
    else if (a === '--help' || a === '-h') opts.help = true;
    else if (a === '--agent' || a === '-a') opts.agents.push(argv[++i]);
    else if (a.startsWith('-a=')) opts.agents.push(a.slice(3));
    else if (!a.startsWith('-')) opts.agents.push(a);
    else { console.error(C.red(`unknown flag: ${a}`)); process.exit(2); }
  }
  return opts;
}

function usage() {
  console.log(`
${C.bold('scry-skill')} — install the scry Agent Skill

  npx scry-skill                 detect agents, ask, install
  npx scry-skill --list          show what would go where, install nothing
  npx scry-skill -g              install to ~ instead of the current project
  npx scry-skill -a cursor       target one agent (repeatable)
  npx scry-skill -y              no prompts
  npx scry-skill --copy          copy instead of symlink
  npx scry-skill --uninstall     remove what this installed
  npx scry-skill --where         print the package root

Agents: ${Object.keys(AGENTS).join(', ')}

The skill is Markdown plus one standard-library Python file.
No dependencies, no network calls, no install scripts.
`);
}

function detect(opts) {
  // An agent is "present" if its config directory exists in the project or home.
  const base = opts.global ? os.homedir() : process.cwd();
  const home = os.homedir();
  const found = [];
  const markers = {
    'claude-code': ['.claude'],
    'codex': ['.codex', '.agents'],
    'cursor': ['.cursor', '.agents'],
    'gemini-cli': ['.gemini', '.agents'],
    'opencode': ['.opencode', '.agents'],
    'copilot': ['.github'],
    'windsurf': ['.windsurf'],
    'cline': ['.agents'],
    'zed': ['.agents'],
  };
  for (const [key, dirs] of Object.entries(markers)) {
    for (const d of dirs) {
      if (fs.existsSync(path.join(base, d)) || fs.existsSync(path.join(home, d))) {
        found.push(key);
        break;
      }
    }
  }
  return found;
}

function resolveTargets(opts) {
  const chosen = opts.agents.length ? opts.agents : detect(opts);
  const unknown = chosen.filter((a) => !AGENTS[a]);
  if (unknown.length) {
    console.error(C.red(`unknown agent(s): ${unknown.join(', ')}`));
    console.error(C.dim(`known: ${Object.keys(AGENTS).join(', ')}`));
    process.exit(2);
  }

  // Collapse to unique destination directories.
  const base = opts.global ? os.homedir() : process.cwd();
  const dests = new Map();
  for (const a of chosen) {
    const rel = opts.global ? AGENTS[a].global : AGENTS[a].project;
    const dest = path.join(base, rel, SKILL_NAME);
    if (!dests.has(dest)) dests.set(dest, []);
    dests.get(dest).push(AGENTS[a].label);
  }
  return { chosen, dests };
}

function copyTree(src, dest) {
  const st = fs.statSync(src);
  if (st.isDirectory()) {
    fs.mkdirSync(dest, { recursive: true });
    for (const entry of fs.readdirSync(src)) {
      copyTree(path.join(src, entry), path.join(dest, entry));
    }
  } else {
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(src, dest);
  }
}

function install(opts) {
  const { chosen, dests } = resolveTargets(opts);

  if (opts.list) {
    console.log(`\n${C.bold('scry')} ${C.dim('— would install')}\n`);
    if (!dests.size) {
      console.log(C.yellow('  no agents detected.'));
      console.log(C.dim('  pick one explicitly: ') + 'npx scry-skill -a claude-code\n');
      return 0;
    }
    for (const [dest, labels] of dests) {
      console.log(`  ${C.cyan(path.relative(process.cwd(), dest) || dest)}`);
      console.log(`    ${C.dim(labels.join(', '))}`);
    }
    console.log(`\n${C.dim('  files: ' + INCLUDE.join(', '))}\n`);
    return 0;
  }

  if (!dests.size) {
    console.error(C.yellow('no agents detected.'));
    console.error(C.dim('pick one explicitly: npx scry-skill -a claude-code -y'));
    return 1;
  }

  for (const [dest] of dests) {
    if (fs.existsSync(dest)) {
      console.log(C.yellow(`  already exists, replacing: ${dest}`));
      fs.rmSync(dest, { recursive: true, force: true });
    }
    fs.mkdirSync(dest, { recursive: true });
    for (const entry of INCLUDE) {
      const src = path.join(ROOT, entry);
      if (!fs.existsSync(src)) continue;
      copyTree(src, path.join(dest, entry));
    }
    console.log(C.green('  ✓ ') + dest);
  }

  console.log(`\n${C.dim('installed ' + chosen.length + ' agent target(s). Review before use.')}`);
  console.log(C.dim('the skill runs with whatever permissions your agent has.\n'));
  return 0;
}

function uninstall(opts) {
  const base = opts.global ? os.homedir() : process.cwd();
  let removed = 0;
  const seen = new Set();
  for (const a of Object.keys(AGENTS)) {
    const rel = opts.global ? AGENTS[a].global : AGENTS[a].project;
    const dest = path.join(base, rel, SKILL_NAME);
    if (seen.has(dest)) continue;
    seen.add(dest);
    if (fs.existsSync(dest)) {
      fs.rmSync(dest, { recursive: true, force: true });
      console.log(C.dim('  removed ') + dest);
      removed++;
    }
  }
  if (!removed) console.log(C.dim('  nothing installed here.'));
  return 0;
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) { usage(); return 0; }
  if (opts.where) { console.log(ROOT); return 0; }
  if (!fs.existsSync(path.join(ROOT, 'SKILL.md'))) {
    console.error(C.red('SKILL.md not found next to this CLI — the package is malformed.'));
    return 1;
  }
  if (opts.uninstall) return uninstall(opts);
  if (opts.list || opts.yes || opts.agents.length) return install(opts);

  // Interactive: show the plan, ask once.
  const { dests } = resolveTargets(opts);
  if (!dests.size) {
    console.error(C.yellow('\nno agents detected.'));
    console.error(C.dim('pick one: npx scry-skill -a claude-code -y\n'));
    return 1;
  }
  console.log(`\n${C.bold('scry')} ${C.dim('→ ' + path.relative(process.cwd(), [...dests.keys()][0]))}`);
  for (const [dest, labels] of dests) {
    console.log(C.dim(`  ${labels.join(', ')}`));
  }
  console.log(C.dim(`  files: ${INCLUDE.join(', ')}`));

  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  const answer = await new Promise((res) =>
    rl.question(`\n${C.bold('Install?')} ${C.dim('[Y/n]')} `, res)
  );
  rl.close();
  if (/^n/i.test(answer.trim())) { console.log(C.dim('cancelled.')); return 0; }
  return install({ ...opts, list: false });
}

main().then((code) => process.exit(code)).catch((err) => {
  console.error(C.red(err && err.message ? err.message : String(err)));
  process.exit(1);
});
