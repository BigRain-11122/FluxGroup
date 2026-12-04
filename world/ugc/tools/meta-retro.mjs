#!/usr/bin/env node
/**
 * 流程复盘（Meta Retrospective）
 *   node tools/meta-retro.mjs            输出 work/loop/META-RETRO-<轮次>.md 并打印摘要
 *
 * 和 tools/retro.mjs 的分工：
 *   retro.mjs      —— 复盘**模块**（哪个模块反复失败、为什么）
 *   meta-retro.mjs —— 复盘**流程与规则**（节奏对不对、判据有没有用、开销值不值）
 *
 * 只从磁盘事实算：AUTO-LOG.jsonl / git log / test 目录。不猜、不编。
 * 目标是每 5 轮回答三个问题：
 *   1. 产能有没有被浪费（空转率）
 *   2. 判据（judge/PROTECTED/测试）有没有抓住真正的问题
 *   3. 下一轮该改哪一条流程规则（≤3 条，带数据依据）
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');
const LOOP = path.join(ROOT, 'work/loop');
const readIf = (p) => (fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : '');
const readJson = (p, d) => { try { return JSON.parse(readIf(p)); } catch { return d; } };
const git = (args) => { try { return execFileSync('git', args, { cwd: ROOT, encoding: 'utf8' }).trim(); } catch { return ''; } };

const state = readJson(path.join(LOOP, 'STATE.json'), {});
const events = readIf(path.join(LOOP, 'AUTO-LOG.jsonl')).trim().split('\n').filter(Boolean)
  .map(l => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean);

const count = (list, fn) => list.reduce((m, x) => { const k = fn(x); m[k] = (m[k] || 0) + 1; return m; }, {});
const top = (obj, n = 5) => Object.entries(obj).sort((a, b) => b[1] - a[1]).slice(0, n);

/* ── 1. 产能：启动 / 通过 / 拒绝 / 空转 ───────────── */
const byEvent = count(events, e => e.event);
const starts = byEvent.start || 0;
const passes = byEvent.pass || 0;
const rejects = byEvent.reject || 0;
const idle = (byEvent.starved || 0) + (byEvent.skip || 0);
const ticks = Object.values(byEvent).reduce((a, b) => a + b, 0);
const passRate = starts ? (passes / starts * 100) : 0;
const attemptsPerPass = passes ? (starts / passes) : 0;
const idleRate = ticks ? (idle / ticks * 100) : 0;

/* ── 2. 失败聚类：拒绝原因 + 连续同因 ─────────────── */
const rejectReasons = count(events.filter(e => e.event === 'reject'), e => e.reason || 'unknown');
let streak = 0, maxStreak = 0, streakReason = '';
let prev = null;
for (const e of events.filter(x => x.event === 'reject')) {
  if (e.reason === prev) { streak++; } else { streak = 1; prev = e.reason; }
  if (streak > maxStreak) { maxStreak = streak; streakReason = e.reason || ''; }
}
const moduleAttempts = count(events.filter(e => e.event === 'start'), e => e.module || '?');
const repeated = top(moduleAttempts, 6).filter(([, n]) => n >= 3);

/* ── 3. 判据与测试规模 ───────────────────────────── */
const unitDir = path.join(ROOT, 'test/unit');
const unitFiles = fs.existsSync(unitDir) ? fs.readdirSync(unitDir).filter(f => f.endsWith('.mjs')) : [];
const manifest = readJson(path.join(ROOT, 'test/cases/manifest.json'), { cases: [] });
const caseCount = Array.isArray(manifest.cases) ? manifest.cases.length : (Array.isArray(manifest) ? manifest.length : 0);
const pinExists = fs.existsSync(path.join(ROOT, 'tools/pin.json'));
const resultsExists = fs.existsSync(path.join(ROOT, 'test/.results.json'));

/* ── 4. 提交节奏 ─────────────────────────────────── */
const commits = git(['log', '--pretty=%h %ad %s', '--date=format:%m-%d %H:%M', '-12']).split('\n').filter(Boolean);
const docCommits = commits.filter(l => /docs|chore\(ugc\)|canon/i.test(l)).length;

const round = state.round ?? '?';
const stamp = new Date().toISOString().replace('T', ' ').slice(0, 16) + 'Z';

const advice = [];
if (idleRate > 50) {
  advice.push(`**空转率 ${idleRate.toFixed(0)}%**（starved ${byEvent.starved || 0} + skip ${byEvent.skip || 0} / ${ticks} 条事件）：派单节奏快于队列深度。建议把没有可做 todo 时的 tick 退避到 10 分钟，并在 QUEUE 常备 3 个"永远可做"的维护件（文档一致性、测试补齐、性能预算），让机器不空转也不空烧。`);
}
if (attemptsPerPass > 1.5) {
  advice.push(`**每通过 1 个模块要 ${attemptsPerPass.toFixed(1)} 次启动**（${starts} 启动 / ${passes} 通过）：说明切片仍偏大或验收标准不够可观测。建议把验收改成"一条命令 + 一个断言"，并在 brief 里写死"≤3 文件 / ≤5 断言"。`);
}
if ((rejectReasons['no-change'] || 0) > 0) {
  advice.push(`**no-change 拒绝 ${rejectReasons['no-change']} 次**：模块被判定"改了等于没改"，多数是验收标准与改动面不匹配。建议这类模块重排为"先补测试（红）再实现"，让改动必然可见。`);
}
if (maxStreak >= 3) {
  advice.push(`**同一原因连续被拒 ${maxStreak} 次（${streakReason}）**：这不是偶然，是判据或任务定义有结构性缺口。建议熔断后先人工改 brief，而不是让 worker 重试。`);
}
if (!pinExists) {
  advice.push(`**判据未钉死**（缺 \`tools/pin.json\`）：judge 读的是被测方 stdout，测试文件被换空壳也判 PASS。建议把 judge/run-all/validate-plot/rules/*/manifest/schema/registry 的 sha256 固化，启动前后各校验一次。`);
}
if (!resultsExists) {
  advice.push(`**测试结果仍是文本通道**（缺 \`test/.results.json\`）：建议 run-all 输出结构化结果（groups/cases/pass/fail），judge 只认它，不再正则解析中文输出。`);
}
if (advice.length === 0) advice.push('本轮没有达到阈值的流程问题；保持当前节奏，下一个观察点是"每通过 1 个模块的启动次数"是否继续下降。');

const md = `# 流程复盘 R${round}（自动生成）

> ${stamp} ｜ 数据源：AUTO-LOG.jsonl（${events.length} 条）/ git log / test 目录
> 复盘对象是**流程与规则**，不是单个模块（模块级见 work/loop/retros/）。

## 一、产能

| 指标 | 值 | 说明 |
|---|---|---|
| 启动 / 通过 / 拒绝 | ${starts} / ${passes} / ${rejects} | 通过率 ${passRate.toFixed(0)}% |
| 每次通过需要启动 | ${attemptsPerPass.toFixed(1)} 次 | 越低越好，>1.5 说明切片偏大 |
| 空转率 | ${idleRate.toFixed(0)}% | starved ${byEvent.starved || 0} · skip ${byEvent.skip || 0} · 事件总数 ${ticks} |
| 跳过原因 | ${top(count(events.filter(e => e.event === 'skip'), e => e.reason || '?'), 3).map(([k, v]) => `${k}×${v}`).join(' / ') || '—'} | locked 多＝节奏快于单飞锁 |

## 二、失败画像

| 拒绝原因 | 次数 |
|---|---|
${top(rejectReasons, 6).map(([k, v]) => `| ${k} | ${v} |`).join('\n') || '| — | 0 |'}

- 最长同因连续拒绝：**${maxStreak} 次**（${streakReason || '—'}）
- 反复启动的模块（≥3 次）：${repeated.length ? repeated.map(([k, v]) => `${k}×${v}`).join('、') : '无'}

## 三、判据与测试规模

- 单测文件：**${unitFiles.length}** 个 ｜ 契约用例：**${caseCount}** 条
- 判据钉死（pin.json）：**${pinExists ? '有' : '缺'}** ｜ 结构化结果（.results.json）：**${resultsExists ? '有' : '缺'}**
- 最近 12 次提交里文档/流程类：**${docCommits}** 次（>6 说明这段时间在治理而不是产线）

## 四、下一轮改哪条流程（≤3 条，带数据依据）

${advice.slice(0, 3).map((a, i) => `${i + 1}. ${a}`).join('\n\n')}

## 五、这条结论怎么用

- 每 5 轮跑一次本脚本；连续两轮出现同一建议 → 直接改进规则（写进 QUEUE 顶部或 \`tools/\`），
  并在 \`work/loop/PROCESS-LEDGER.md\` 记一行「改了什么 / 指标前后」。
- 指标只认磁盘事实；不要用"感觉变好了"作为保留依据。
`;

fs.writeFileSync(path.join(LOOP, `META-RETRO-R${round}.md`), md, 'utf8');
console.log(`[meta-retro] 已写入 work/loop/META-RETRO-R${round}.md`);
console.log(`[meta-retro] 启动 ${starts} · 通过 ${passes}（${passRate.toFixed(0)}%）· 空转 ${idleRate.toFixed(0)}% · 每次通过需 ${attemptsPerPass.toFixed(1)} 次启动`);
console.log(`[meta-retro] 建议 ${Math.min(advice.length, 3)} 条，首条：${advice[0].split('：')[0]}`);
