#!/usr/bin/env node
/**
 * 三层测试闭环统一入口
 *   node test/run-all.mjs --level unit       每轮（规则回归 + unit/）
 *   node test/run-all.mjs --level block      每大块（unit + integration/ + e2e/）
 *   node test/run-all.mjs --level milestone  每里程碑（全部 + load/ + chaos/）
 * 参数：
 *   --quiet   只输出结论
 * 输出：
 *   test/.results.json（schema ugc.results/1）——judge 只读它，不解析 stdout
 *   末行人读汇总（保留给终端，不作为判据）
 * 退出码：0 全绿；1 有失败；2 参数错
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { buildResults, writeResults, caseCount, caseNames, RESULTS_REL } from '../tools/judge-results.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const RESULTS = path.join(ROOT, RESULTS_REL);
const QUIET = process.argv.includes('--quiet');
const levelArg = (process.argv.find(a => a.startsWith('--level=')) || '').split('=')[1]
  || (() => { const i = process.argv.indexOf('--level'); return i >= 0 ? process.argv[i + 1] : 'unit'; })();

const LEVELS = ['unit', 'block', 'milestone'];
if (!LEVELS.includes(levelArg)) { console.error('level 必须是 unit|block|milestone'); process.exit(2); }

const say = (...a) => { if (!QUIET) console.log(...a); };
const results = [];

function rel(file) { return path.relative(ROOT, file).replace(/\\/g, '/'); }

function runFile(file, label, kind) {
  const started = Date.now();
  try {
    execFileSync('node', [file], { cwd: ROOT, encoding: 'utf8', timeout: 300000 });
    results.push({ kind, label, file: rel(file), ok: true, code: 0, ms: Date.now() - started });
  } catch (e) {
    const code = Number.isInteger(e && e.status) ? e.status : 1;
    results.push({
      kind, label, file: rel(file), ok: false, code, ms: Date.now() - started,
      out: String((e.stdout || '') + (e.stderr || '') || e.message),
    });
  }
}

function scan(dir, filter) {
  const abs = path.join(__dirname, dir);
  if (!fs.existsSync(abs)) return [];
  return fs.readdirSync(abs)
    .filter(f => f.endsWith('.mjs') && !(filter && !filter(f)))
    .map(f => path.join(abs, f));   // 绝对路径：runFile 的 cwd 是项目根，相对路径会解析到根下同名目录
}

// L1：规则回归 + unit/
runFile(path.join(__dirname, 'run-tests.mjs'), 'L1 规则回归', 'rules');
for (const f of scan('unit')) runFile(f, 'L1 ' + path.basename(f, '.mjs'), 'unit');

// L2
if (levelArg === 'block' || levelArg === 'milestone') {
  for (const f of scan('integration')) runFile(f, 'L2 ' + path.basename(f, '.mjs'), 'integration');
  for (const f of scan('e2e')) runFile(f, 'L2 ' + path.basename(f, '.mjs'), 'e2e');
}

// L3
if (levelArg === 'milestone') {
  for (const f of scan('load')) runFile(f, 'L3 ' + path.basename(f, '.mjs'), 'load');
  for (const f of scan('chaos')) runFile(f, 'L3 ' + path.basename(f, '.mjs'), 'chaos');
}

const fail = results.filter(r => !r.ok);
if (!QUIET) {
  for (const r of results) say(`${r.ok ? '✓' : '✗'} ${r.label}`);
}

// 规则回归的用例数与用例名取自用例清单本身（不解析 run-tests 的 stdout）
let manifestDoc = null;
try { manifestDoc = JSON.parse(fs.readFileSync(path.join(__dirname, 'cases', 'manifest.json'), 'utf8')); }
catch { manifestDoc = null; }

writeResults(RESULTS, buildResults({
  level: levelArg,
  groups: results,
  cases: { manifest: caseCount(manifestDoc), names: caseNames(manifestDoc) },
}));

// 人读汇总（不是判据；judge 只认 .results.json）
console.log(`[${levelArg}] ${results.length} 组 · ${results.length - fail.length} 通过 · ${fail.length} 失败`);
console.log(`[results] ${RESULTS_REL} 已写（${results.length} 组 / 规则用例 ${caseCount(manifestDoc)}）`);
if (fail.length) {
  for (const r of fail) console.log(`  ✗ ${r.label}\n${String(r.out || '').split('\n').slice(-8).join('\n')}`);
}
process.exitCode = fail.length ? 1 : 0;
