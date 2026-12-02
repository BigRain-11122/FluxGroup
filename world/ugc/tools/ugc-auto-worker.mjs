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
const PROTECTED = [
  'tools/judge.mjs',
  'test/run-tests.mjs',
  'test/run-all.mjs',
  'test/contract-baseline.json',
  'rules/constants.mjs',
  'plot.schema.json',
  'assets.registry.json',
  'validate-plot.mjs',
  'rules/structural.mjs',
  'rules/constraints.mjs',
  'rules/join.mjs',
  'rules/assets.mjs',
  'test/cases/manifest.json',
];
function protectedHash() {
  const h = crypto.createHash('md5');
  for (const f of PROTECTED) {
    const p = path.join(ROOT, f);
    try { h.update(f + ':' + fs.readFileSync(p)); } catch { h.update(f + ':missing'); }
  }
  return h.digest('hex');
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
// 2026-12-02 修：原来只看"锁龄 < 120 分钟就不抢"，不看持锁进程是否还活着。
// 实测后果＝人工杀掉 worker 后，陈锁把循环静默挡住两小时且不留日志（看起来像循环死了）。
// 现在先查 pid：死了立刻回收并记 lock-reclaimed；活着才让路。
if (fs.existsSync(LOCK)) {
  let lk = null;
  try { lk = JSON.parse(read(LOCK)); } catch { lk = null; }
  const alive = (() => {
    if (!lk || !Number.isInteger(lk.pid)) return false;
    try { process.kill(lk.pid, 0); return true; }      // 进程存在
    catch (e) { return e && e.code === 'EPERM'; }      // 存在但无权限 → 视为活着
  })();
  const ageMin = lk && lk.ts ? Math.round((Date.now() - new Date(lk.ts).getTime()) / 60000) : null;

  if (alive) {
    if (ageMin !== null && ageMin >= 120) {
      log({ event: 'skip', reason: 'lock-stale-but-alive', pid: lk.pid, ageMin });
    }
    process.exit(0);                                   // 让路（单飞）
  }
  fs.rmSync(LOCK, { force: true });
  log({ event: 'lock-reclaimed', pid: lk && lk.pid, ageMin, reason: lk ? 'pid-dead' : 'unreadable' });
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
