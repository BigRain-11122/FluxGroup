#!/usr/bin/env node
/**
 * M21 性能基准报告生成器
 *   node tools/perf-report.mjs                报告打印到 stdout
 *   node tools/perf-report.mjs --write        写入 work/loop/reports/PERF-M21.md
 *   node tools/perf-report.mjs --runs 300     指定计时轮数（默认 120）
 *   node tools/perf-report.mjs --warmup 20    指定预热轮数（默认 12）
 *
 * 走的是页面同一份 demo/js/world-perf.js：单元数是确定性的，耗时是本机实测。
 * 口径只含「绘制计划」（可见单元筛选 + 预算降档），不含 canvas 光栅。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');
const require = createRequire(import.meta.url);
const P = require(path.join(ROOT, 'demo', 'js', 'world-perf.js'));

const argOf = (name) => {
  const i = process.argv.indexOf('--' + name);
  if (i >= 0 && i + 1 < process.argv.length) return Number(process.argv[i + 1]);
  const hit = process.argv.find((a) => a.startsWith('--' + name + '='));
  return hit ? Number(hit.split('=')[1]) : NaN;
};

const positive = (v, dflt) => (Number.isFinite(v) && v > 0 ? Math.round(v) : dflt);
const runs = positive(argOf('runs'), P.RUNS);
const warmup = positive(argOf('warmup'), P.WARMUP);

const result = P.bench({ runs, warmup, now: Date.now() });
const markdown = P.report(result, {
  title: '本机实测 · ' + new Date().toISOString() + ' · ' + JSON.stringify({ runs, warmup })
});

if (process.argv.includes('--write')) {
  const dir = path.join(ROOT, 'work', 'loop', 'reports');
  fs.mkdirSync(dir, { recursive: true });
  const out = path.join(dir, 'PERF-M21.md');
  fs.writeFileSync(out, markdown + '\n', 'utf8');
  console.log('[perf] 已写入 ' + path.relative(ROOT, out).split(path.sep).join('/'));
} else {
  console.log(markdown);
}
console.log('[perf] ' + P.format(result));
