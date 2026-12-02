#!/usr/bin/env node
/**
 * 复盘器：每 3 轮轻复盘，每 10 轮全复盘
 *   node tools/retro.mjs          自动判断是否该复盘
 *   node tools/retro.mjs --force  强制生成（调试用）
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const LOOP = path.join(ROOT, 'work', 'loop');
const LOG = path.join(LOOP, 'AUTO-LOG.jsonl');
const RETROS = path.join(LOOP, 'retros');
const MARK = path.join(RETROS, '.state.json');

fs.mkdirSync(RETROS, { recursive: true });

const read = (p, d = '') => { try { return fs.readFileSync(p, 'utf8'); } catch { return d; } };
const now = () => new Date();

function loadLog() {
  const raw = read(LOG);
  const out = [];
  for (const line of raw.split('\n')) {
    if (!line.trim()) continue;
    try { out.push(JSON.parse(line)); } catch { }
  }
  return out;
}

const all = loadLog();
const passes = all.filter(e => e.event === 'pass');
const rejects = all.filter(e => e.event === 'reject');
const round = passes.length;

const mark = JSON.parse(read(MARK, '{"last3":0,"last10":0}'));
const FORCE = process.argv.includes('--force');

function stats(since) {
  const slice = all.filter(e => new Date(e.ts).getTime() > since);
  const p = slice.filter(e => e.event === 'pass');
  const r = slice.filter(e => e.event === 'reject');
  return { p, r };
}

function buildReport(kind, n) {
  const recent = n === 3 ? passes.slice(-3) : passes.slice(-10);
  const recentRejects = n === 3 ? rejects.slice(-5) : rejects.slice(-15);
  const since = recent.length ? new Date(recent[0].ts).getTime() : 0;
  const s = stats(since);

  const moduleCount = {};
  for (const p of recent) moduleCount[p.module] = (moduleCount[p.module] || 0) + 1;
  const modList = Object.entries(moduleCount).map(([m, c]) => `${m}×${c}`).join('、') || '无';

  const reasonCount = {};
  for (const r of recentRejects) reasonCount[r.reason || 'unknown'] = (reasonCount[r.reason || 'unknown'] || 0) + 1;
  const reasonList = Object.entries(reasonCount).map(([k, v]) => `${k}:${v}`).join('、') || '无';

  // 重复失败检测（根因线索）
  const failByModule = {};
  for (const r of recentRejects) failByModule[r.module] = (failByModule[r.module] || 0) + 1;
  const repeat = Object.entries(failByModule).filter(([, c]) => c >= 2);

  const lines = [];
  lines.push(`# ${kind === 3 ? '轻复盘' : '全员反思复盘'} · 第 ${round} 轮次`);
  lines.push('');
  lines.push(`- 时间：${now().toISOString()}`);
  lines.push(`- 累计完成模块：${round} 个`);
  lines.push(`- 本周期完成：${recent.map(p => p.module).join('、') || '无'}`);
  lines.push(`- 本周期失败：${recentRejects.length} 次（${reasonList}）`);
  lines.push('');
  lines.push('## 一、事实');
  lines.push('');
  lines.push(`| 项 | 值 |`);
  lines.push(`|---|---|`);
  lines.push(`| 完成模块 | ${modList} |`);
  lines.push(`| 失败次数 | ${recentRejects.length} |`);
  lines.push(`| 失败原因分布 | ${reasonList} |`);
  lines.push(`| 通过率 | ${recent.length + recentRejects.length ? Math.round(recent.length / (recent.length + recentRejects.length) * 100) : 0}% |`);
  lines.push('');
  if (repeat.length) {
    lines.push('## 二、重复失败（根因线索）');
    lines.push('');
    lines.push('| 模块 | 失败次数 | 判断 |');
    lines.push('|---|---|---|');
    for (const [m, c] of repeat) lines.push(`| ${m} | ${c} | ${c >= 3 ? '**模块过大或定义不清**' : '偶发'} |`);
    lines.push('');
  }
  lines.push('## 三、根因（5 Why）');
  lines.push('');
  lines.push('```');
  lines.push('现象：');
  lines.push('Why1：');
  lines.push('Why2：');
  lines.push('Why3：');
  lines.push('根本原因：');
  lines.push('机制修复（改哪条规则/流程）：');
  lines.push('```');
  lines.push('');
  lines.push('## 四、本周期暴露的机制缺陷');
  lines.push('');
  lines.push('- （待填）');
  lines.push('');
  lines.push('## 五、下周期调整');
  lines.push('');
  lines.push('- （待填）');
  lines.push('');
  if (kind === 10) {
    lines.push('## 六、全员席位意见（架构/前端/后端/UX/QA/红队）');
    lines.push('');
    lines.push('| 席 | 看到的问题 | 建议 | P0/P1 |');
    lines.push('|---|---|---|---|');
    lines.push('| 架构 | | | |');
    lines.push('| 前端 | | | |');
    lines.push('| 后端 | | | |');
    lines.push('| UX | | | |');
    lines.push('| QA | | | |');
    lines.push('| 红队 | | | |');
    lines.push('');
    lines.push('## 七、战略层反思（10 轮专属）');
    lines.push('');
    lines.push('- 三个方向性问题：');
    lines.push('  1. 这 10 轮做的事，是否在推进价值闭环？（对比 `UGC-VALUE-LOOPS-v1.md`）');
    lines.push('  2. 有没有反复修的"假问题"？');
    lines.push('  3. 有没有该停但还在做的模块？');
    lines.push('');
  }
  return lines.join('\n');
}

let generated = [];

if (FORCE || round - mark.last3 >= 3) {
  const f = path.join(RETROS, `R3-${now().toISOString().slice(0, 10)}-r${round}.md`);
  fs.writeFileSync(f, buildReport(3, 3), 'utf8');
  mark.last3 = round;
  generated.push(path.basename(f));
}

if (FORCE || round - mark.last10 >= 10) {
  const f = path.join(RETROS, `R10-${now().toISOString().slice(0, 10)}-r${round}.md`);
  fs.writeFileSync(f, buildReport(10, 10), 'utf8');
  mark.last10 = round;
  generated.push(path.basename(f));
}

fs.writeFileSync(MARK, JSON.stringify(mark, null, 2));
if (generated.length) console.log('复盘已生成：' + generated.join(', '));
else console.log(`暂无复盘（当前 ${round} 轮，距上次 R3 已 ${round - mark.last3} 轮）`);
