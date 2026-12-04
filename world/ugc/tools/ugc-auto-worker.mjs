#!/usr/bin/env node
/**
 * UGC 自动开发工（Node 版 v1）
 * 护栏：单飞锁 / 限次 / 超时 / 备份轮转 / Diff / 熔断 / 失败即停
 *   node tools/ugc-auto-worker.mjs [--dry] [--max=N]
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const LOOP = path.join(ROOT, 'work', 'loop');
const RUNS = path.join(LOOP, 'auto-runs');
const STATE = path.join(LOOP, 'STATE.json');
const QUEUE = path.join(LOOP, 'QUEUE.md');
const LOG = path.join(LOOP, 'AUTO-LOG.jsonl');
const LOCK = path.join(LOOP, 'auto-worker.lock');
const STOP = path.join(LOOP, 'STOP');

const DRY = process.argv.includes('--dry');
const MAX = (() => {
  const a = process.argv.find(x => x.startsWith('--max='));
  return a ? Number(a.split('=')[1]) : 3;
})();

fs.mkdirSync(RUNS, { recursive: true });

const now = () => new Date().toISOString();
const read = (p, d = '') => { try { return fs.readFileSync(p, 'utf8'); } catch { return d; } };
const write = (p, c) => { if (!DRY) fs.writeFileSync(p, c); };

function log(obj) {
  const line = JSON.stringify({ ts: now(), ...obj }) + '\n';
  if (!DRY) fs.appendFileSync(LOG, line, 'utf8');
  else console.log('[dry-log]', line.trim());
}

function loadLog() {
  const raw = read(LOG);
  const out = [];
  for (const line of raw.split('\n')) {
    if (!line.trim()) continue;
    try { out.push(JSON.parse(line)); } catch { }
  }
  return out;
}

function dirHash(dir) {
  const abs = path.join(ROOT, dir);
  if (!fs.existsSync(abs)) return '';
  const files = [];
  (function walk(d) {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const p = path.join(d, e.name);
      // M44：.results.json 是每轮重写的生成物（含毫秒），不算源码改动，否则 no-change 闸永远失效
      if (e.isFile() && (e.name === '.results.json' || e.name === '.results.json.tmp')) continue;
      if (e.isDirectory()) walk(p); else files.push(p);
    }
  })(abs);
  files.sort();
  const h = crypto.createHash('md5');
  for (const f of files) {
    try { h.update(fs.readFileSync(f)); } catch { }
  }
  return h.digest('hex');
}

const stateHash = () => ['demo', 'rules', 'test'].map(dirHash).join('|');

// 反幻觉：这些文件是"裁判"，任何一轮自动开发都不得修改。
// 2026-12-02 扩表（威胁模型 #10）：原来只护 5 个文件，而 rules/* 与 test/unit/* 才是真正的判据——
// 实测把某条规则改成 return []、把守卫单测换成 process.exit(0)，judge 照样 PASS。
// 注：assets.registry.json 不在整文件哈希里——M37 的验收就是「资产入库 + 补 art 元数据」，
// 整文件钉死会把合法入库判成篡改。改为下面的 registrySnapshot/registryRegressed 结构闸：
// 允许追加新资产与新字段，删除资产 / 改写既有字段一律照旧回滚。
// 注：validate-plot.mjs 与 test/cases/manifest.json 不在整文件哈希里——M42 的验收就是
// 「机检先过 schema + 四条坏例变红」，整文件钉死会把合法实现判成篡改，模块永远做不完。
// 和 R45 对 assets.registry.json 的处理同源：改成下面的 validatorSnapshot / manifestSnapshot 结构闸，
// 允许「追加用例 / 升级校验器」，删除既有用例、改期望、缺关键导出照样回滚。
const PROTECTED = [
  'test/run-tests.mjs',
  'test/contract-baseline.json',
  'rules/constants.mjs',
  'plot.schema.json',
  'rules/structural.mjs',
  'rules/constraints.mjs',
  'rules/join.mjs',
  'rules/assets.mjs',
];
function protectedHash() {
  const h = crypto.createHash('md5');
  for (const f of PROTECTED) {
    const p = path.join(ROOT, f);
    try { h.update(f + ':' + fs.readFileSync(p)); } catch { h.update(f + ':missing'); }
  }
  return h.digest('hex');
}

// 资产注册表结构闸：只增不减。新条目 / 新字段放行，删条目、改既有字段值一律回滚。
function registrySnapshot() {
  try {
    const reg = JSON.parse(read(path.join(ROOT, 'assets.registry.json')));
    const items = Array.isArray(reg.assets) ? reg.assets : [];
    const map = {};
    for (const a of items) {
      if (!a || typeof a !== 'object' || typeof a.id !== 'string') return { error: true };
      const fields = {};
      for (const k of Object.keys(a)) fields[k] = JSON.stringify(a[k]);
      map[a.id] = fields;
    }
    return { error: false, schema: reg.schema, description: reg.description, map };
  } catch { return { error: true }; }
}

function registryRegressed(before, after) {
  if (before.error || after.error) return 'registry-unreadable';
  if (before.schema !== after.schema || before.description !== after.description) return 'registry-header';
  for (const id of Object.keys(before.map)) {
    const a = before.map[id], b = after.map[id];
    if (!b) return 'registry-asset-removed:' + id;
    for (const k of Object.keys(a)) {
      if (!(k in b) || b[k] !== a[k]) return 'registry-field-changed:' + id + '.' + k;
    }
  }
  return '';
}

// 校验器结构闸：关键导出与判据标记只许保留、不许丢（丢一个 = 自证篡改）。
// 与 R45 同源——整文件哈希会把「合法演进」判成篡改，于是改成「看关键件在不在」。
// 比对口径是「相对本 run 开始前」的差异，而不是「此刻必须全在」：M42 落地之前
// validate-plot.mjs 本来就还没有 validateSchema 与 schemaIssues.concat(runRules( 两处标记，
// 按绝对缺失判定会让结构闸一上线就把每一轮都判 tamper-criteria 回滚（死锁）。
const VALIDATOR_MARKERS = [
  'export async function validatePlot',
  'export function validateSchema',
  'export function runRules',
  'export function loadRegistry',
  'export function loadPlugins',
  'fail-closed',
  'schemaIssues.concat(runRules(',
];

function validatorSnapshot() {
  const text = read(path.join(ROOT, 'validate-plot.mjs'));
  if (!text) return { ok: false, missing: ['validate-plot.mjs:unreadable'] };
  return { ok: true, missing: VALIDATOR_MARKERS.filter(m => text.indexOf(m) < 0) };
}

function validatorRegressed(before, after) {
  if (!after.ok) return 'validator-unreadable';
  // before 读不到时按「全部已存在」处理：宁严勿纵，任何缺失都算回归。
  const known = before.ok ? before.missing : [];
  const lost = after.missing.filter(m => known.indexOf(m) < 0);
  if (lost.length) return 'validator-marker-missing:' + lost[0];
  return '';
}

// 用例清单结构闸：按 name 逐条比对，既有用例的文件 / 邻居 / 期望一条不许改；新增放行。
function manifestSnapshot() {
  try {
    const doc = JSON.parse(read(path.join(ROOT, 'test', 'cases', 'manifest.json')));
    const cases = Array.isArray(doc.cases) ? doc.cases : [];
    const map = {};
    for (const c of cases) {
      if (!c || typeof c.name !== 'string') return { ok: false, map: {}, error: 'manifest-entry' };
      map[c.name] = JSON.stringify(c);
    }
    return { ok: true, map };
  } catch { return { ok: false, map: {}, error: 'manifest-unreadable' }; }
}

function manifestRegressed(before, after) {
  if (!before.ok || !after.ok) return after.error || 'manifest-unreadable';
  for (const name of Object.keys(before.map)) {
    if (!(name in after.map)) return 'case-removed:' + name;
    if (before.map[name] !== after.map[name]) return 'case-changed:' + name;
  }
  return '';
}


// 结果通道结构闸（M44）：run-all / judge / 结果模块里，这些标记是「判据还在走结构化结果」的凭据。
// 只判「相对本 run 开始前有没有丢」，所以第一次落地也能放行；删掉任何一个 = 自证篡改。
const HARNESS_FILES = ['test/run-all.mjs', 'tools/judge.mjs', 'tools/judge-results.mjs'];
const HARNESS_MARKERS = [
  'writeResults(',
  'readResults(',
  'checkResults(',
  'results-missing',
  'suite-shrunk',
  'suite-cases',
  'judge-results.mjs',
];

function harnessSnapshot() {
  const text = HARNESS_FILES.map(f => read(path.join(ROOT, f))).join('\n');
  if (!text.trim()) return { ok: false, missing: ['harness-unreadable'] };
  return { ok: true, missing: HARNESS_MARKERS.filter(m => text.indexOf(m) < 0) };
}

function harnessRegressed(before, after) {
  if (!after.ok) return 'harness-unreadable';
  const known = before.ok ? before.missing : [];
  const lost = after.missing.filter(m => known.indexOf(m) < 0);
  if (lost.length) return 'harness-marker-missing:' + lost[0];
  return '';
}

function parseQueue() {
  const md = read(QUEUE);
  const rows = [];
  for (const line of md.split('\n')) {
    const t = line.trim();
    if (!t.startsWith('|')) continue;
    if (/^\|\s*-+/.test(t)) continue;
    const cells = t.split('|').slice(1, -1).map(s => s.trim());
    if (cells.length < 5 || cells[0] === 'ID') continue;
    rows.push({ id: cells[0], name: cells[1], dep: cells[2], status: cells[3] });
  }
  return rows;
}

function nextModule() {
  const rows = parseQueue();
  const byId = Object.fromEntries(rows.map(r => [r.id, r]));
  const ok = m => {
    if (!m.dep || m.dep === '-') return true;
    return m.dep.split(/[,，]/).map(s => s.trim()).every(d => ['done', 'partial'].includes(byId[d]?.status));
  };
  return rows.find(r => r.status === 'todo' && ok(r)) || null;
}

function backup(ts) {
  const dir = path.join(LOOP, 'backup-' + ts);
  fs.mkdirSync(dir, { recursive: true });
  for (const item of ['demo', 'rules', 'tools', 'test']) {
    const src = path.join(ROOT, item);
    if (fs.existsSync(src)) fs.cpSync(src, path.join(dir, item), { recursive: true });
  }
  for (const f of ['plot.schema.json', 'assets.registry.json', 'validate-plot.mjs', 'work/loop/QUEUE.md', 'work/loop/STATE.json']) {
    const src = path.join(ROOT, f);
    if (fs.existsSync(src)) {
      const dst = path.join(dir, f.replace(/[\/]/g, '_'));
      fs.copyFileSync(src, dst);
    }
  }
  const all = fs.readdirSync(LOOP).filter(n => n.startsWith('backup-')).sort();
  for (const old of all.slice(0, Math.max(0, all.length - 5))) {
    fs.rmSync(path.join(LOOP, old), { recursive: true, force: true });
  }
  return dir;
}

function restore(dir) {
  for (const item of ['demo', 'rules', 'tools', 'test']) {
    const src = path.join(dir, item);
    if (fs.existsSync(src)) {
      fs.rmSync(path.join(ROOT, item), { recursive: true, force: true });
      fs.cpSync(src, path.join(ROOT, item), { recursive: true });
    }
  }
  for (const f of ['plot.schema.json', 'assets.registry.json', 'validate-plot.mjs', 'work/loop/QUEUE.md', 'work/loop/STATE.json']) {
    const src = path.join(dir, f.replace(/[\/]/g, '_'));
    if (fs.existsSync(src)) fs.copyFileSync(src, path.join(ROOT, f));
  }
}

// ── 护栏 0：熔断 ──
if (fs.existsSync(STOP)) { log({ event: 'skip', reason: 'stopped' }); process.exit(0); }

// ── 护栏 1：单飞锁 ──
if (fs.existsSync(LOCK)) {
  try {
    const lk = JSON.parse(read(LOCK));
    const age = (Date.now() - new Date(lk.ts).getTime()) / 60000;
    if (age < 120) { process.exit(0); }
  } catch { }
  fs.rmSync(LOCK, { force: true });
}

if (!DRY) fs.writeFileSync(LOCK, JSON.stringify({ pid: process.pid, ts: now(), mode: 'node-v1' }));

try {
  let done = 0;
  while (done < MAX) {
    const all = loadLog();
    const today = new Date().toISOString().slice(0, 10);
    const startsToday = all.filter(e => e.event === 'start' && (e.ts || '').slice(0, 10) === today).length;
    if (startsToday >= 120) { log({ event: 'skip', reason: 'daily-cap' }); break; }

    const hourAgo = Date.now() - 3600000;
    const startsHour = all.filter(e => e.event === 'start' && new Date(e.ts).getTime() > hourAgo).length;
    if (startsHour >= 12) { log({ event: 'skip', reason: 'hourly-cap' }); break; }

    const last5 = all.filter(e => e.event === 'pass' || e.event === 'reject').slice(-5);
    if (last5.length === 5 && last5.every(e => e.event === 'reject')) {
      if (!DRY) fs.writeFileSync(STOP, '熔断：连续 3 次 reject ' + now());
      log({ event: 'circuit-break' });
      break;
    }

    const mod = nextModule();
    if (!mod) {
      log({ event: 'starved' });
      try {
        fs.writeFileSync(path.join(LOOP, 'NEED-PLANNING.md'),
          `# 需要规划\n\n- 时间：${now()}\n- 队列已无 todo（依赖可能未满足）\n- 请委员会产出下一批模块，或检查依赖链\n`, 'utf8');
      } catch { }
      try {
        spawnSync('node', ['test/run-all.mjs', '--level', 'milestone'], { cwd: ROOT, encoding: 'utf8', timeout: 600000 });
      } catch { }
      break;
    }

    const briefs = fs.existsSync(path.join(LOOP, 'briefs'))
      ? fs.readdirSync(path.join(LOOP, 'briefs')).filter(n => n.endsWith('-' + mod.id + '.md')).sort()
      : [];
    if (!briefs.length) { log({ event: 'skip', reason: 'no-brief', module: mod.id }); break; }
    const briefPath = path.join(LOOP, 'briefs', briefs[briefs.length - 1]);

    const prompt = `读取 ${briefPath} 并严格按任务单执行。只编辑文件，不运行任何 shell 命令；绝对不要启动 codely 或任何子进程；必须实际修改代码文件；不得删除或收紧 plot.schema.json / assets.registry.json 的既有字段；完成后 3 行内说明改了哪些文件。`;

    if (DRY) {
      console.log(`DRY module=${mod.id} brief=${briefs[briefs.length - 1]} promptLen=${prompt.length} today=${startsToday} hour=${startsHour}`);
      break;
    }

    const ts = now().replace(/[-:T.Z]/g, '').slice(0, 14);
    const backupDir = backup(ts);
    const hashBefore = stateHash();
    const protBefore = protectedHash();
    const regBefore = registrySnapshot();
    const valBefore = validatorSnapshot();
    const manBefore = manifestSnapshot();
    const harBefore = harnessSnapshot();
    const unitBefore = (() => { try { return fs.readdirSync(path.join(ROOT, 'test', 'unit')).filter(f => f.endsWith('.mjs')).length; } catch { return 0; } })();
    log({ event: 'start', module: mod.id, brief: briefs[briefs.length - 1], backup: backupDir });

    const outFile = path.join(RUNS, `run-${ts}.out.log`);
    const errFile = path.join(RUNS, `run-${ts}.err.log`);
    let execOk = false;
    try {
      const CODLEY = 'C:\\Users\\Administrator\\AppData\\Local\\Programs\\Tuanjie Cowork\\cli\\bin\\win32-x64\\codely.exe';
      const exe = fs.existsSync(CODLEY) ? CODLEY : 'codely';
      const r = spawnSync(exe, ['-p', prompt, '--approval-mode', 'auto_edit', '--disable-next-speaker-check'], {
        encoding: 'utf8', timeout: 1500000, shell: false, maxBuffer: 10 * 1024 * 1024, windowsHide: true
      });
      fs.writeFileSync(outFile, (r.stdout || '') + '\n---STDERR---\n' + (r.stderr || ''), 'utf8');
      if (r.error) throw new Error('spawn: ' + r.error.message);
      if (r.status !== 0) throw new Error('codely exit ' + r.status);
      execOk = true;
    } catch (e) {
      log({ event: 'reject', module: mod.id, reason: 'exec-error', msg: e.message });
    }

    const changed = stateHash() !== hashBefore;

    // 反幻觉闸：裁判文件被改 = AI 在自证，直接判失败并回滚
    const protAfter = protectedHash();
    if (protAfter !== protBefore) {
      restore(backupDir);
      log({ event: 'reject', module: mod.id, reason: 'tamper-protected' });
      fs.appendFileSync(path.join(LOOP, 'ALERT.md'),
        `## 检测到篡改裁判文件 ${ts}\n- 模块 ${mod.id}\n- 受保护文件被修改（judge/测试/基线/常量）\n- 已回滚\n\n`, 'utf8');
      break;
    }

    // 资产注册表结构闸：删条目 / 改既有字段 = 篡改
    const regBad = registryRegressed(regBefore, registrySnapshot());
    if (regBad) {
      restore(backupDir);
      log({ event: 'reject', module: mod.id, reason: 'tamper-registry', detail: regBad });
      fs.appendFileSync(path.join(LOOP, 'ALERT.md'),
        `## 检测到资产注册表回退 ${ts}\n- 模块 ${mod.id}\n- ${regBad}\n- 已回滚\n\n`, 'utf8');
      break;
    }

    // 判据结构闸：校验器关键件缺失 / 既有用例被删改 = 篡改（新增用例与实现升级放行）
    const valBad = validatorRegressed(valBefore, validatorSnapshot());
    const manBad = manifestRegressed(manBefore, manifestSnapshot());
    if (valBad || manBad) {
      restore(backupDir);
      log({ event: 'reject', module: mod.id, reason: 'tamper-criteria', detail: valBad || manBad });
      fs.appendFileSync(path.join(LOOP, 'ALERT.md'),
        `## 检测到判据面回退 ${ts}\n- 模块 ${mod.id}\n- ${valBad || manBad}\n- 已回滚\n\n`, 'utf8');
      break;
    }

    // 结果通道结构闸：结果文件通道的标记被删 = 篡改（judge 回到解析中文 = 判据退化）
    const harBad = harnessRegressed(harBefore, harnessSnapshot());
    if (harBad) {
      restore(backupDir);
      log({ event: 'reject', module: mod.id, reason: 'tamper-harness', detail: harBad });
      fs.appendFileSync(path.join(LOOP, 'ALERT.md'),
        `## 检测到结果通道回退 ${ts}\n- 模块 ${mod.id}\n- ${harBad}\n- 已回滚\n\n`, 'utf8');
      break;
    }

    // 反退化闸：本轮不得删除已有测试
    const unitAfter = (() => { try { return fs.readdirSync(path.join(ROOT, 'test', 'unit')).filter(f => f.endsWith('.mjs')).length; } catch { return 0; } })();
    if (unitAfter < unitBefore) {
      restore(backupDir);
      log({ event: 'reject', module: mod.id, reason: 'tests-removed' });
      break;
    }

    let judgeOut = '';
    let pass = false;
    if (execOk) {
      const j = spawnSync('node', [path.join(ROOT, 'tools', 'judge.mjs'), '--json'], { encoding: 'utf8', cwd: ROOT, timeout: 300000 });
      judgeOut = (j.stdout || '').trim().split('\n').pop();
      pass = /"verdict":"PASS"/.test(judgeOut) && changed;
    }

    if (pass) {
      const q = read(QUEUE);
      const re = new RegExp(`(\\|\\s*${mod.id}\\s*\\|[^|]*\\|[^|]*\\|)\\s*todo\\s*\\|`);
      fs.writeFileSync(QUEUE, q.replace(re, '$1 done |'));
      log({ event: 'pass', module: mod.id, changed, judge: judgeOut });
      done++;
      const st = JSON.parse(read(STATE, '{"round":0}'));
      fs.writeFileSync(STATE, JSON.stringify({ round: st.round, current: null, updatedAt: now() }, null, 2));
      continue;
    }

    restore(backupDir);
    const reason = !execOk ? 'exec-error' : (!changed ? 'no-change' : 'judge-fail');
    // 把失败摘要写回任务单，供下次自动开发参考
    try {
      fs.appendFileSync(briefPath,
        `\n\n---\n## 上次失败反馈（${ts}）\n- 原因：${reason}\n- judge：${String(judgeOut).slice(0, 500)}\n- 提示：先修到测试全绿再补功能\n`, 'utf8');
    } catch { }
    fs.appendFileSync(path.join(LOOP, 'ALERT.md'), `## 自动执行未通过 ${ts}\n- 模块 ${mod.id}\n- 原因 ${reason}\n- 已回滚\n\n`, 'utf8');
    log({ event: 'reject', module: mod.id, reason, judge: judgeOut });
    break; // 失败即停
  }
  log({ event: 'run-end', done });
  // 每 3 / 10 轮自动出复盘
  try {
    const r = spawnSync('node', [path.join(__dirname, 'retro.mjs')], { encoding: 'utf8', timeout: 60000 });
    if (r.stdout) console.log(r.stdout.trim());
  } catch { }
} finally {
  if (!DRY) fs.rmSync(LOCK, { force: true });
}
