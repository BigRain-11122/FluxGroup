#!/usr/bin/env node
/**
 * 区域生成器（命令行）
 *   node cli/gen-region.mjs --seed 42 --cols 8 --rows 8 --out tmp/r42 [--domain city-01] [--check]
 *
 * 三条自检（不过就退出码 1）：
 *   1. 相邻边零冲突：（cols-1)*rows + cols*(rows-1) 对，A.e == B.w、A.s == B.n
 *   2. 每块过机检：validate-plot（与玩家提交同一套规则，官方不享受特权）
 *   3. 同 seed 可复现：--check 时对同参数再生成一次，逐字节比对
 *
 * 输出：<out>/<domain>__p-XXXX.json + <out>/manifest.json
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { buildEdgeNet, edgeSet } from '../gen/edgenet.mjs';
import { genRegion } from '../gen/plot.mjs';
import { validatePlot, loadRegistry, loadPlugins } from '../validate-plot.mjs';

const require = createRequire(import.meta.url);
const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');

const arg = (name, dflt) => {
  const i = process.argv.indexOf('--' + name);
  if (i >= 0 && process.argv[i + 1] && !process.argv[i + 1].startsWith('--')) return process.argv[i + 1];
  const kv = process.argv.find(a => a.startsWith('--' + name + '='));
  return kv ? kv.split('=')[1] : dflt;
};
const flag = (name) => process.argv.includes('--' + name);

const seed = Number(arg('seed', '42')) >>> 0;
const cols = Number(arg('cols', '8'));
const rows = Number(arg('rows', '8'));
const domain = arg('domain', 'city-01');
const outDir = path.resolve(ROOT, arg('out', 'tmp/gen'));

const registry = loadRegistry();
const plugins = await loadPlugins();
const net = buildEdgeNet(seed, cols, rows);
const plots = genRegion({ seed, domain, cols, rows, net, registry });

/* ── 自检 1：相邻边 ─────────────────────────────── */
let pairs = 0;
const conflicts = [];
for (let y = 0; y < rows; y++) {
  for (let x = 0; x < cols; x++) {
    const a = plots[y * cols + x];
    if (x + 1 < cols) {
      const b = plots[y * cols + x + 1];
      pairs++;
      if (edgeSet(a.edges.e) !== edgeSet(b.edges.w)) conflicts.push(`${a.id} E ≠ ${b.id} W`);
    }
    if (y + 1 < rows) {
      const b = plots[(y + 1) * cols + x];
      pairs++;
      if (edgeSet(a.edges.s) !== edgeSet(b.edges.n)) conflicts.push(`${a.id} S ≠ ${b.id} N`);
    }
  }
}

/* ── 自检 2：每块过机检 ─────────────────────────── */
const bad = [];
for (const p of plots) {
  const ra = await validatePlot(p, { registry, plugins });
  if (!ra.ok) bad.push(`${p.id}: ${(ra.errors || []).map(e => e.code).join(',')}`);
}

/* ── 自检 3：同 seed 可复现 ─────────────────────── */
const digest = (list) => crypto.createHash('sha256').update(JSON.stringify(list)).digest('hex');
let reproducible = true;
if (flag('check')) {
  const net2 = buildEdgeNet(seed, cols, rows);
  const plots2 = genRegion({ seed, domain, cols, rows, net: net2, registry });
  reproducible = digest(plots) === digest(plots2);
}

/* ── 落盘 ───────────────────────────────────────── */
fs.mkdirSync(outDir, { recursive: true });
for (const p of plots) {
  fs.writeFileSync(path.join(outDir, `${domain}__${p.id.split('/')[1]}.json`), JSON.stringify(p, null, 2) + '\n', 'utf8');
}
const manifest = {
  schema: 'flux.region/1',
  seed, domain, cols, rows,
  count: plots.length,
  edges: { pairs, conflicts: conflicts.length },
  validate: { ok: plots.length - bad.length, bad: bad.length },
  hash: digest(plots),
  generatedAt: new Date().toISOString(),
  // 本区输出的文件名清单：下游（事件投影/参观面投影）据此只读本次生成的文件，
  // 避免目录里残留的旧批次把计数算重（实测踩过：4×4 目录里还剩上次 8×8 的 64 块）
  files: plots.map(p => `${domain}__${p.id.split('/')[1]}.json`),
};
fs.writeFileSync(path.join(outDir, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n', 'utf8');

/* ── 报告 ───────────────────────────────────────── */
console.log(`[gen] seed=${seed} ${cols}×${rows} = ${plots.length} 块 → ${outDir}`);
console.log(`[gen] 相邻边 ${pairs} 对 · 冲突 ${conflicts.length}`);
if (conflicts.length) conflicts.slice(0, 5).forEach(c => console.log('  ✗ ' + c));
console.log(`[gen] 机检 ${plots.length - bad.length}/${plots.length} 通过`);
if (bad.length) bad.slice(0, 5).forEach(b => console.log('  ✗ ' + b));
if (flag('check')) console.log(`[gen] 同 seed 复现：${reproducible ? '一致' : '不一致'}`);
console.log(`[gen] content hash = ${manifest.hash.slice(0, 16)}`);

process.exitCode = (conflicts.length || bad.length || (flag('check') && !reproducible)) ? 1 : 0;
