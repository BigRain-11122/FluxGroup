#!/usr/bin/env node
/**
 * 判据面结构闸回归（L1 unit）· M42 + M44
 *
 * 背景：worker 原先把 `validate-plot.mjs` / `test/cases/manifest.json` / `tools/judge.mjs` /
 * `test/run-all.mjs` 也放进 `PROTECTED` 整文件 md5 里。M42 / M44 的验收恰好就是「改校验器 +
 * 追加用例」与「run-all 写结果文件、judge 只读它」，整文件哈希会把合法实现判成
 * `tamper-protected`（第 50 轮 tamper ×1；第 54 轮 tamper 一次）。
 *
 * 这条测试只锁「放开了什么、还护着什么」，不锁实现细节：
 *   1. 四条被放开的判据面不再整文件钉死；
 *   2. 其余判据（run-tests / 契约基线 / 四条规则 / 常量 / schema）仍在整文件哈希里；
 *   3. 两个结构闸函数齐备，方向都是「只许加、不许减」；
 *   4. 校验器标记含「schema → 规则」的顺序判据；结果通道标记含「写 / 读 / 判 / 地板」四类凭据；
 *   5. 比对都是相对本 run 的差异（绝对缺失判定会在模块落地前把每一轮都判回退，等于把模块永久锁死）。
 *
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const WORKER = fs.readFileSync(path.join(ROOT, 'tools', 'ugc-auto-worker.mjs'), 'utf8');

let pass = 0;
const failures = [];
function ok(cond, msg) { if (cond) pass++; else failures.push(msg); }

const pick = (re) => (WORKER.match(re) || [])[1] || '';

/* ── 组 1：PROTECTED 的边界 ─────────────────────── */
const block = pick(/const PROTECTED = \[([\s\S]*?)\];/);
const entries = [...block.matchAll(/'([^']+)'/g)].map(m => m[1]);

ok(entries.length > 0, 'PROTECTED 列表可解析');
ok(!entries.includes('validate-plot.mjs'), 'validate-plot.mjs 已从整文件哈希放开（M42 要改它）');
ok(!entries.includes('test/cases/manifest.json'), 'test/cases/manifest.json 已从整文件哈希放开（只许追加用例）');
ok(!entries.includes('tools/judge.mjs'), 'tools/judge.mjs 已放开（M44 要改判据来源）');
ok(!entries.includes('test/run-all.mjs'), 'test/run-all.mjs 已放开（M44 要写结果文件）');

const stillPinned = [
  'test/run-tests.mjs',
  'test/contract-baseline.json',
  'rules/constants.mjs',
  'rules/structural.mjs',
  'rules/constraints.mjs',
  'rules/join.mjs',
  'rules/assets.mjs',
  'plot.schema.json',
];
for (const f of stillPinned) ok(entries.includes(f), `判据仍整文件钉死：${f}`);
ok(entries.length === stillPinned.length, `PROTECTED 只放开四条（实际 ${entries.length} 条，期望 ${stillPinned.length}）`);

/* ── 组 2：结构闸函数与判据标记 ─────────────────── */
for (const fn of ['validatorSnapshot', 'validatorRegressed', 'manifestSnapshot', 'manifestRegressed',
  'harnessSnapshot', 'harnessRegressed']) {
  ok(new RegExp('function ' + fn + '\\(').test(WORKER), `结构闸函数在：${fn}`);
}

const markers = pick(/const VALIDATOR_MARKERS = \[([\s\S]*?)\];/);
for (const m of [
  'export async function validatePlot',
  'export function validateSchema',
  'export function runRules',
  'export function loadRegistry',
  'export function loadPlugins',
  'fail-closed',
  'schemaIssues.concat(runRules(',
]) {
  ok(markers.includes(m), `校验器标记含：${m}`);
}

const harnessFiles = pick(/const HARNESS_FILES = \[([\s\S]*?)\];/);
for (const f of ['test/run-all.mjs', 'tools/judge.mjs', 'tools/judge-results.mjs']) {
  ok(harnessFiles.includes(f), `结果通道覆盖：${f}`);
}

const harnessMarkers = pick(/const HARNESS_MARKERS = \[([\s\S]*?)\];/);
for (const m of ['writeResults(', 'readResults(', 'checkResults(',
  'results-missing', 'suite-shrunk', 'suite-cases', 'judge-results.mjs']) {
  ok(harnessMarkers.includes(m), `结果通道标记含：${m}`);
}

ok(WORKER.includes('tamper-criteria'), '判据面回退有独立 reject 原因（不与 tamper-protected 混报）');
ok(WORKER.includes('tamper-harness'), '结果通道回退有独立 reject 原因（tamper-harness）');
ok(/known\.indexOf\(m\) < 0/.test(WORKER), '两个结构闸都按「相对本 run 的差异」判定（落地前不误判回退）');
ok(WORKER.includes("'case-removed:'") && WORKER.includes("'case-changed:'"),
  '用例清单按 name 逐条比对：删用例 / 改期望都点名回滚');
ok(WORKER.includes('registrySnapshot') && WORKER.includes('registryRegressed'),
  'R45 资产注册表结构闸未回退');
ok(WORKER.includes("=== '.results.json'"), '结果文件不进源码改动哈希（no-change 闸不被生成物污染）');

/* ── 汇总 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
