#!/usr/bin/env node
/**
 * 复盘器 v2：细颗粒度 + 证据链审查
 *   node tools/retro.mjs [--force]
 *
 * 输出维度：
 *  1. 逐轮明细（时间/模块/结果/耗时/测试增量）
 *  2. 逐模块统计（尝试/失败/耗时/是否有提交）
 *  3. 契约漂移（added 字段是否已确认）
 *  4. 回归（当前全量测试）
 *  5. 证据链（每个 done 模块：有提交？有测试？）
 *  6. 5 Why（带数据提示）
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const LOOP = path.join(ROOT, 'work', 'loop');
const LOG = path.join(LOOP, 'AUTO-LOG.jsonl');
const QUEUE = path.join(LOOP, 'QUEUE.md');
const RETROS = path.join(LOOP, 'retros');
const MARK = path.join(RETROS, '.state.json');

fs.mkdirSync(RETROS, { recursive: true });
const read = (p, d = '') => { try { return fs.readFileSync(p, 'utf8'); } catch { return d; } };
const now = () => new Date();

function loadLog() {
  const out = [];
  for (const line of read(LOG).split('\n')) {
    if (!line.trim()) continue;
    try { out.push(JSON.parse(line)); } catch { }
  }
  return out;
}

function parseQueue() {
  const rows = [];
  for (const line of read(QUEUE).split('\n')) {
    const t = line.trim();
    if (!t.startsWith('|')) continue;
    if (/^\|\s*-+/.test(t)) continue;
    const cells = t.split('|').slice(1, -1).map(s => s.trim());
    if (cells.length < 5 || cells[0] === 'ID') continue;
    rows.push({ id: cells[0], name: cells[1], dep: cells[2], status: cells[3], accept: cells[4] });
  }
  return rows;
}

/** 配对 start/end，算每轮耗时 */
function pairRounds(all) {
  const rounds = [];
  let open = null;
  for (const e of all) {
    if (e.event === 'start') {
      open = { start: e, end: null };
      rounds.push(open);
    } else if ((e.event === 'pass' || e.event === 'reject') && open && !open.end) {
      open.end = e;
      open = null;
    }
  }
  return rounds;
}

function minutes(a, b) {
  if (!a || !b) return null;
  return (new Date(b).getTime() - new Date(a).getTime()) / 60000;
}

/** 该模块是否有 git 提交（按模块名 grep commit message） */
function hasCommit(moduleId) {
  const r = spawnSync('git', ['log', '--all', '--oneline', `--grep=${moduleId}`], { cwd: path.resolve(ROOT, '../..'), encoding: 'utf8', timeout: 20000 });
  const out = (r.stdout || '').trim();
  return out ? out.split('\n')[0] : null;
}

/** 当前全量测试 */
function currentTests() {
  const r = spawnSync('node', ['test/run-all.mjs', '--level', 'unit'], { cwd: ROOT, encoding: 'utf8', timeout: 120000 });
  const out = ((r.stdout || '') + (r.stderr || '')).trim();
  const m = out.match(/\[unit\]\s*(\d+)\s*组\s*·\s*(\d+)\s*通过\s*·\s*(\d+)\s*失败/);
  return m ? { total: +m[1], pass: +m[2], fail: +m[3] } : { total: 0, pass: 0, fail: -1 };
}

/** 该模块是否有测试文件（按模块关键词匹配） */
function testCoverage(moduleId) {
  const dir = path.join(ROOT, 'test', 'unit');
  if (!fs.existsSync(dir)) return false;
  const key = moduleId.toLowerCase().replace(/[^a-z0-9]/g, '');
  const map = { m41: 'room', m51: 'world-tiles', m52: 'world-tiles', m53: 'world-view', m61: 'submit', m71: 'asset', m81: 'history', m82: 'portal', m91: 'plot-store', m92: 'plot-version', m93: 'verify' };
  const hint = map[key];
  const files = fs.readdirSync(dir).filter(f => f.endsWith('.mjs'));
  return files.some(f => (hint && f.includes(hint)) || f.includes(key));
}

const all = loadLog();
const rounds = pairRounds(all);
const queue = parseQueue();
const done = queue.filter(q => q.status === 'done');
const passes = all.filter(e => e.event === 'pass');
const rejects = all.filter(e => e.event === 'reject');
const mark = JSON.parse(read(MARK, '{"last3":0,"last10":0}'));
const FORCE = process.argv.includes('--force');
const n = passes.length;

function build(kind) {
  const L = [];
  const recent = passes.slice(-kind);
  const since = recent.length ? new Date(recent[0].ts).getTime() : 0;
  const recentRounds = rounds.filter(r => r.start && new Date(r.start.ts).getTime() >= since);

  L.push(`# ${kind === 3 ? '轻复盘' : '全员反思复盘'} · 第 ${n} 轮`);
  L.push('');
  L.push(`- 时间：${now().toISOString()}`);
  L.push(`- 累计完成：${n} 个模块 · 队列 done ${done.length}/${queue.length}`);
  L.push('');

  // ① 逐轮明细
  L.push('## ① 逐轮明细');
  L.push('');
  L.push('| # | 开始 | 模块 | 结果 | 耗时 | 测试增量 | 说明 |');
  L.push('|---|---|---|---|---|---|---|');
  recentRounds.forEach((r, i) => {
    const res = r.end ? (r.end.event === 'pass' ? '✅ pass' : `❌ ${r.end.reason || 'reject'}`) : '⚠️ 未结束';
    const dur = r.end ? minutes(r.start.ts, r.end.ts) : null;
    L.push(`| ${i + 1} | ${r.start.ts.slice(11, 16)} | ${r.start.module} | ${res} | ${dur ? dur.toFixed(1) + 'm' : '-'} | - | ${r.end && r.end.reason ? r.end.reason : ''} |`);
  });
  L.push('');

  // ② 逐模块统计
  L.push('## ② 逐模块统计');
  L.push('');
  L.push('| 模块 | 尝试 | 失败 | 总耗时 | 提交 | 测试文件 |');
  L.push('|---|---|---|---|---|---|');
  const byMod = {};
  for (const r of recentRounds) {
    const m = r.start.module;
    if (!byMod[m]) byMod[m] = { n: 0, fail: 0, dur: 0 };
    byMod[m].n++;
    if (r.end && r.end.event === 'reject') byMod[m].fail++;
    if (r.end) byMod[m].dur += minutes(r.start.ts, r.end.ts) || 0;
  }
  for (const [m, s] of Object.entries(byMod)) {
    const commit = hasCommit(m);
    const cov = testCoverage(m);
    L.push(`| ${m} | ${s.n} | ${s.fail} | ${s.dur.toFixed(1)}m | ${commit ? '✅' : '❌'} | ${cov ? '✅' : '❌'} |`);
  }
  L.push('');

  // ③ 契约漂移
  L.push('## ③ 契约漂移');
  L.push('');
  const added = new Set();
  for (const p of recent) {
    try {
      const j = JSON.parse(p.judge || '{}');
      (j.added || []).forEach(a => added.add(a));
    } catch { }
  }
  if (added.size) {
    L.push('| 新增字段 | 是否已确认（重建基线） |');
    L.push('|---|---|');
    [...added].slice(0, 12).forEach(a => L.push(`| ${a} | 需人工确认 |`));
  } else {
    L.push('无新增契约字段。');
  }
  L.push('');

  // ④ 回归
  L.push('## ④ 回归现状');
  L.push('');
  const t = currentTests();
  L.push(`- run-all：${t.total} 组 · ${t.pass} 通过 · ${t.fail} 失败`);
  L.push(`- 判定：${t.fail === 0 ? '✅ 全绿' : '❌ 有失败'}`);
  L.push('');

  // ⑤ 证据链
  L.push('## ⑤ 证据链（done 模块）');
  L.push('');
  L.push('| 模块 | 有提交 | 有测试 | 判定 |');
  L.push('|---|---|---|---|');
  let gaps = 0;
  for (const d of done.slice(-12)) {
    const c = hasCommit(d.id);
    const cov = testCoverage(d.id);
    const ok = c && cov;
    if (!ok) gaps++;
    L.push(`| ${d.id} ${d.name} | ${c ? '✅' : '❌'} | ${cov ? '✅' : '❌'} | ${ok ? 'OK' : '⚠️ 缺证据'} |`);
  }
  L.push('');
  if (gaps) L.push(`> ⚠️ ${gaps} 个模块证据不全，需人工核查是否"假完成"。`);
  L.push('');

  // ⑥ 5 Why（带数据提示）
  L.push('## ⑥ 根因（5 Why）');
  L.push('');
  const repeat = Object.entries(byMod).filter(([, s]) => s.fail >= 2).map(([m]) => m);
  L.push('```');
  L.push(`现象：本期失败 ${recentRounds.filter(r => r.end && r.end.event === 'reject').length} 次`);
  if (repeat.length) L.push(`重复失败模块：${repeat.join('、')}（提示：检查模块粒度/定义清晰度）`);
  L.push('Why1：');
  L.push('Why2：');
  L.push('Why3：');
  L.push('根本原因：');
  L.push('机制修复：');
  L.push('```');
  L.push('');

  if (kind === 10) {
    L.push('## ⑦ 六席意见（架构/前端/后端/UX/QA/红队）');
    L.push('');
    L.push('| 席 | 问题 | 证据 | 建议 | P0/P1 |');
    L.push('|---|---|---|---|---|');
    ['架构', '前端', '后端', 'UX', 'QA', '红队'].forEach(s => L.push(`| ${s} | | | | |`));
    L.push('');
    L.push('## ⑧ 战略三问');
    L.push('');
    L.push('1. 这 10 轮是否推进价值闭环？（对照 UGC-VALUE-LOOPS-v1）');
    L.push('2. 有没有反复修的"假问题"？');
    L.push('3. 有没有该停但还在做的模块？');
    L.push('');
  }
  return L.join('\n');
}

const generated = [];
if (FORCE || n - mark.last3 >= 3) {
  const f = path.join(RETROS, `R3-${now().toISOString().slice(0, 10)}-r${n}.md`);
  fs.writeFileSync(f, build(3), 'utf8');
  mark.last3 = n;
  generated.push(path.basename(f));
}
if (FORCE || n - mark.last10 >= 10) {
  const f = path.join(RETROS, `R10-${now().toISOString().slice(0, 10)}-r${n}.md`);
  fs.writeFileSync(f, build(10), 'utf8');
  mark.last10 = n;
  generated.push(path.basename(f));
}
fs.writeFileSync(MARK, JSON.stringify(mark, null, 2));
console.log(generated.length ? '复盘已生成：' + generated.join(', ') : `暂无复盘（${n} 轮，距 R3 差 ${n - mark.last3}）`);
