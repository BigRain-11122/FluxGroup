#!/usr/bin/env node
/**
 * 稳定性测试（L1 unit）：同一输入必须给同一结果，且不能随时间/次数退化
 *
 * 三条硬指标：
 *   1. 确定性——同一地块连续机检 3 次，错误码序列必须完全一致（这是"可复现"的地基）
 *   2. 幂等/无状态泄漏——批量重复调用不抛、不越算越慢
 *   3. 性能预算——200 件的地块机检要在预算内（抓 O(n²) 回归）
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);

let pass = 0;
const failures = [];
const ok = (cond, msg) => { if (cond) pass++; else failures.push(msg); };

const plugins = await loadPlugins();
const registry = loadRegistry();
const check = (plot) => validatePlot(plot, { registry, plugins });

const codesOf = (r) => {
  const list = Array.isArray(r.issues) ? r.issues : (Array.isArray(r.errors) ? r.errors : []);
  return list.map(i => `${i.code || i.level}:${i.path || ''}`).join('|');
};

/* ── 1. 确定性：同输入同输出 ────────────────────── */
const fixture = JSON.parse(fs.readFileSync(path.join(ROOT, 'test/cases/good/good-room.json'), 'utf8'));
const runs = [];
for (let i = 0; i < 3; i++) runs.push(await check(JSON.parse(JSON.stringify(fixture))));
ok(new Set(runs.map(r => codesOf(r))).size === 1, '同一地块连续机检 3 次，错误码序列不一致（有隐藏状态）');
ok(new Set(runs.map(r => r.ok)).size === 1, '同一地块连续机检，通过与否不一致');

/* ── 2. 世界瓦片边：同坐标同结果 ─────────────────── */
const T = require(path.join(ROOT, 'demo/js/world-tiles.js'));
const edgeSamples = [];
for (let i = 0; i < 40; i++) {
  const e = T.edgeAt('h', i % 9, (i * 3) % 9);
  edgeSamples.push(e ? `${e.kind}:${e.offset}:${e.width ?? ''}` : 'null');
}
T.resetCache && T.resetCache();
const edgeAgain = [];
for (let i = 0; i < 40; i++) {
  const e = T.edgeAt('h', i % 9, (i * 3) % 9);
  edgeAgain.push(e ? `${e.kind}:${e.offset}:${e.width ?? ''}` : 'null');
}
ok(edgeSamples.join(',') === edgeAgain.join(','), '清缓存前后 edgeAt 结果不一致（世界拼缝会漂移）');

/* ── 3. 分发清单哈希：同内容同 hash ─────────────── */
const D = require(path.join(ROOT, 'demo/js/plot-distribution.js'));
const h1 = D.plotHash(fixture);
const h2 = D.plotHash(JSON.parse(JSON.stringify(fixture)));
ok(h1 === h2 && typeof h1 === 'string' && h1.length > 0, 'plotHash 对同内容给了不同值（分发/版本会失效）');
const shuffled = JSON.parse(JSON.stringify(fixture));
shuffled.author = shuffled.author || {};
ok(D.plotHash(shuffled) === h1, 'plotHash 受非内容字段影响（作者不应进内容哈希）');

/* ── 4. 性能预算：200 件的机检 ──────────────────── */
const big = {
  schema: 'flux.plot/1', id: 'city-01/p-0001', version: 1,
  size: { w: 64, h: 64 }, origin: { x: 0, z: 0 },
  terrain: { type: 'flat', elevation: 0 },
  edges: { n: [{ kind: 'road', offset: 32, width: 8 }], e: [{ kind: 'road', offset: 32, width: 8 }], s: [], w: [] },
  render: { mode: 'isometric2d', pxPerMeter: 8 },
  palette: 'warm', budget: { tris: 20000, draws: 8 },
  content: Array.from({ length: 200 }, (_, i) => ({
    kind: 'prop', asset: 'tree-01', sprite: 'tree-01', tiles: [1, 1],
    pos: [(i % 30) * 2 + 1, 0, (Math.floor(i / 30) % 30) * 2 + 1]
  }))
};
const t0 = process.hrtime.bigint();
const bigRes = await check(big);
const ms = Number(process.hrtime.bigint() - t0) / 1e6;
ok(!!bigRes, '200 件地块机检没返回结果');
ok(ms < 1500, `200 件地块机检耗时 ${ms.toFixed(0)}ms（预算 1500ms，超了说明有 O(n²)）`);

/* ── 5. 批量重复：不抛、不越算越慢 ──────────────── */
let threw = null;
const t1 = process.hrtime.bigint();
for (let i = 0; i < 50; i++) {
  try { await check(fixture); } catch (e) { threw = e; break; }
}
const batchMs = Number(process.hrtime.bigint() - t1) / 1e6;
ok(!threw, `连续 50 次机检中途抛错：${threw && threw.message}`);
ok(batchMs < 5000, `连续 50 次机检耗时 ${batchMs.toFixed(0)}ms（>5s 说明有泄漏或累计状态）`);

/* ── 6. 空/最小地块也能稳定出结论（不要求通过） ──── */
let minimal = null, minErr = null;
try { minimal = await check({ schema: 'flux.plot/1', id: 'city-01/p-0001', content: [] }); } catch (e) { minErr = e; }
ok(!minErr, `最小地块让机检抛错：${minErr && minErr.message}`);
ok(minimal && typeof minimal.ok === 'boolean', '最小地块没给出明确结论');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
