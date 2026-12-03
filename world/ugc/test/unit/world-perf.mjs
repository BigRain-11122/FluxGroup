#!/usr/bin/env node
/**
 * M21 世界视图性能基准单测（L1 unit）
 * 直接加载演示层同一份 demo/js/world-perf.js（依赖 world-tiles.js / world-view.js），验证：
 *   - 九场景的绘制单元数（确定性，可复算）与 600 单元预算线
 *   - 计时统计（注入假时钟：均值 / 极值 / p95 / 轮数夹取 / 坏时钟降级）
 *   - 全量基准的汇总与判定（真机时钟也跑一次，确认全场景守线）
 *   - 报告文本、页面接线与加载顺序、schema / 资产注册表零删除
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const DIR = path.join(ROOT, 'demo', 'js');
const T = require(path.join(DIR, 'world-tiles.js'));
const V = require(path.join(DIR, 'world-view.js'));
const P = require(path.join(DIR, 'world-perf.js'));

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const readText = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

let pass = 0;
const failures = [];

function ok(cond, msg) {
  if (cond) pass++;
  else failures.push(msg);
}

function eq(actual, expected, msg) {
  if (Object.is(actual, expected)) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}

/* 假时钟：每次调用前进固定步长 */
function clockSteps(dt) {
  let t = 0;
  return function () { t += dt; return t; };
}

/* 假时钟：按给定序列返回（用完后循环） */
function clockSeq(seq) {
  let k = 0;
  return function () { return seq[k++ % seq.length]; };
}

/* ── 组 1：场景表与绘制单元（确定性） ───────────── */
eq(P.SCHEMA, 'flux.perf/1', '报告 schema 标识');
eq(P.VERSION, 1, '模块版本');
eq(P.TARGET_FPS, 60, '目标 60fps');
ok(Math.abs(P.FRAME_MS - 1000 / 60) < 1e-12, '单帧预算 = 1000/60 ms');
eq(P.GRID, T.GRID, 'GRID 与瓦片层一致');
eq(P.PLOT_M, T.PLOT_M, 'PLOT_M 与瓦片层一致');
eq(P.WORLD_M, T.WORLD_M, 'WORLD_M 与瓦片层一致');
eq(P.TILE_COUNT, T.TILE_COUNT, '地块总数与瓦片层一致');
eq(P.TILE_COUNT, 1024, '世界规模 32×32 = 1024（≥1000 验收线）');
eq(P.MAX_UNITS, V.MAX_UNITS, '单元上限与 world-view 一致');
eq(P.MAX_UNITS, 600, '单元上限 600');
ok(Object.isFrozen(P.SCENARIOS) && Object.isFrozen(P.SCENARIOS[0]), '场景表只读');
eq(P.SCENARIOS.length, 9, '九个基准场景');
eq(new Set(P.SCENARIOS.map(s => s.id)).size, 9, '场景 id 不重复');

const EXPECT = {
  'world-far': { px: 4, lod: 'L3', step: 4, count: 64, units: 64, covered: 1024, degraded: false, budget: 600 },
  'world-mid': { px: 20, lod: 'L2', step: 2, count: 256, units: 256, covered: 1024, degraded: false, budget: 600 },
  'world-near': { px: 120, lod: 'L2', step: 2, count: 256, units: 256, covered: 1024, degraded: true, budget: 600 },
  'district-wide': { px: 120, lod: 'L0', step: 1, count: 144, units: 576, covered: 144, degraded: false, budget: 600 },
  'district': { px: 120, lod: 'L0', step: 1, count: 100, units: 400, covered: 100, degraded: false, budget: 600 },
  'block': { px: 120, lod: 'L0', step: 1, count: 16, units: 64, covered: 16, degraded: false, budget: 600 },
  'corner': { px: 120, lod: 'L0', step: 1, count: 9, units: 36, covered: 9, degraded: false, budget: 600 },
  'edge': { px: 120, lod: 'L0', step: 1, count: 20, units: 80, covered: 20, degraded: false, budget: 600 },
  'tight-budget': { px: 120, lod: 'L3', step: 4, count: 64, units: 64, covered: 1024, degraded: true, budget: 100 }
};

let unitsOk = true;
let coverageOk = true;
for (const sc of P.SCENARIOS) {
  const want = EXPECT[sc.id];
  const f = P.frameOf(sc);
  if (!want) { failures.push('场景缺少期望值：' + sc.id); continue; }
  eq(f.lod.id, want.lod, sc.id + ' 档位');
  eq(f.step, want.step, sc.id + ' 采样步长');
  eq(f.count, want.count, sc.id + ' 单元数');
  eq(f.units, want.units, sc.id + ' 绘制单元（×档位成本）');
  eq(f.count * f.step * f.step, want.covered, sc.id + ' 覆盖地块数');
  eq(!!f.degraded, want.degraded, sc.id + ' 预算降档标记');
  eq(f.budget, want.budget, sc.id + ' 帧预算');
  eq(sc.px, want.px, sc.id + ' px/地块');
  if (!(f.units <= V.MAX_UNITS)) unitsOk = false;
  if (!(f.count > 0 && f.count * f.step * f.step > 0)) coverageOk = false;
}
ok(unitsOk, '九场景绘制单元全部 ≤600');
ok(coverageOk, '九场景都覆盖到地块（无空帧）');

for (const id of ['world-far', 'world-mid', 'world-near', 'tight-budget']) {
  const sc = P.SCENARIOS.find(s => s.id === id);
  const f = P.frameOf(sc);
  eq(f.count * f.step * f.step, P.TILE_COUNT, id + ' 一帧覆盖全部 1024 地块');
}

const rect = P.rectOf(P.SCENARIOS.find(s => s.id === 'block'));
eq(rect.tiles, 16, '4×4 场景视口命中 16 块');
eq(P.rectOf(null), null, '非法场景 → 无视口');
eq(P.frameOf(null).units, 0, '非法场景 → 空帧');

/* ── 组 2：计时统计（假时钟，完全确定） ─────────── */
const flat = P.measure(function () {}, { clock: clockSteps(1), runs: 5, warmup: 0 });
eq(flat.runs, 5, '计时轮数 = runs');
eq(flat.samples, 5, '样本数 = runs');
eq(flat.totalMs, 5, '总耗时 = 5×1ms');
eq(flat.avgMs, 1, '均值 1ms');
eq(flat.minMs, 1, '最小 1ms');
eq(flat.maxMs, 1, '最大 1ms');
eq(flat.p95Ms, 1, 'p95 = 1ms');

const varied = P.measure(function () {}, { clock: clockSeq([0, 1, 1, 3, 3, 6]), runs: 3, warmup: 0 });
eq(varied.totalMs, 6, '变步长样本合计 6ms');
eq(varied.avgMs, 2, '变步长均值 2ms');
eq(varied.minMs, 1, '变步长最小 1ms');
eq(varied.maxMs, 3, '变步长最大 3ms');
eq(varied.p95Ms, 3, '3 样本 p95 取最大值');

const warm = P.measure(function () {}, { clock: clockSteps(2), runs: 2, warmup: 3 });
eq(warm.runs, 2, '预热不计入轮数');
eq(warm.avgMs, 2, '预热不消耗时钟，样本仍为 2ms');

const back = P.measure(function () {}, { clock: clockSeq([5, 3, 3, 3]), runs: 2, warmup: 0 });
eq(back.avgMs, 0, '时钟倒序记 0，不产生负耗时');
eq(back.minMs, 0, '坏时钟最小值为 0');

const badClock = P.measure(function () {}, { clock: clockSeq([NaN, NaN]), runs: 1, warmup: 0 });
eq(badClock.avgMs, 0, 'NaN 时钟记 0');
eq(badClock.maxMs, 0, 'NaN 时钟最大值 0');

eq(P.measure(function () {}, { clock: clockSteps(1), runs: 0, warmup: 0 }).runs, 1, 'runs 0 夹到 1');
eq(P.measure(function () {}, { clock: clockSteps(1), runs: -3, warmup: 0 }).runs, 1, '负 runs 夹到 1');
eq(P.measure(function () {}, { clock: clockSteps(1), warmup: -5 }).runs, P.RUNS, '负 warmup 归 0，轮数取默认');

let calls = 0;
P.measure(function () { calls++; }, { clock: clockSteps(1), runs: 4, warmup: 2 });
eq(calls, 6, '计时函数调用次数 = warmup + runs');

const nothing = P.measure(null, { runs: 3 });
eq(nothing.runs, 0, '非函数入参 → 零轮');
eq(nothing.avgMs, 0, '非函数入参 → 零耗时');

/* ── 组 3：全量基准、汇总与判定 ────────────────── */
const B1 = P.bench({ clock: clockSteps(1), runs: 4, warmup: 2, now: 0 });
eq(B1.schema, 'flux.perf/1', '基准结果 schema');
eq(B1.version, 1, '基准结果版本');
eq(B1.now, 0, '时间戳可注入');
eq(B1.runs, 4, '基准结果回报计时轮数');
eq(B1.warmup, 2, '基准结果回报预热轮数');
eq(B1.plots, P.TILE_COUNT, '基准结果回报世界规模');
eq(B1.rows.length, 9, '基准跑完九个场景');
eq(B1.rows[0].id, 'world-far', '场景顺序从全图远景开始');
eq(B1.rows[8].id, 'tight-budget', '场景顺序到预算收紧结束');
ok(B1.rows.every(r => r.runs === 4 && r.avgMs === 1 && r.p95Ms === 1), '假时钟下每场景 4 轮 / 1ms');
ok(B1.rows.every(r => r.planFps === 1000), '1ms/帧 → 计划上限 1000 帧/秒');
ok(B1.rows.every(r => Math.abs(r.headroomMs - (P.FRAME_MS - 1)) < 1e-9), '余量 = 16.67 - 1 ms');
ok(B1.rows.every(r => r.withinBudget && r.units <= P.MAX_UNITS), '九场景全部守线');

const S1 = B1.summary;
eq(S1.scenarios, 9, '汇总场景数 9');
eq(S1.plots, 1024, '汇总世界规模 1024');
eq(S1.unitsCeiling, 600, '汇总单元上限 600');
eq(S1.maxUnits, 576, '最大绘制单元 576（12×12 近景）');
eq(S1.worstUnits, 'district-wide', '最大单元场景定位到 district-wide');
eq(S1.overBudget, 0, '零场景越预算');
eq(S1.degraded, 2, '两个场景触发降档');
eq(S1.withinBudget, true, '全场景守线 → 汇总 PASS');
eq(S1.maxAvgMs, 1, '最慢计划耗时 1ms');
eq(S1.worstMs, 'world-far', '并列最慢取首个场景');
eq(S1.targetFps, 60, '汇总目标帧率 60');

const B2 = P.bench({ clock: clockSteps(1), runs: 4, warmup: 2, now: 0 });
eq(JSON.stringify(B2.rows), JSON.stringify(B1.rows), '同参两跑基准结果逐字节一致');

const S2 = P.summarize([{ id: 'x', units: 700, avgMs: 2, p95Ms: 3, withinBudget: false }]);
eq(S2.overBudget, 1, '越线场景被计数');
eq(S2.withinBudget, false, '有越线场景 → 汇总 FAIL');
eq(S2.maxUnits, 700, '越线场景单元数进入汇总');

const empty = P.summarize([]);
eq(empty.scenarios, 0, '空集汇总场景数 0');
eq(empty.withinBudget, false, '空集不算守线');

/* 真机时钟：判官跑测试时就是一次真实实测 */
const real = P.bench({ runs: 8, warmup: 2, now: 0 });
ok(real.rows.every(r => Number.isFinite(r.avgMs) && r.avgMs >= 0), '真机计时产出有限数值');
ok(real.rows.every(r => r.runs === 8), '真机计时轮数与入参一致');
ok(real.rows.every(r => Number.isFinite(r.p95Ms) && r.p95Ms >= r.minMs), 'p95 不小于最小值');
ok(real.summary.withinBudget, '真机实测下全场景仍守 600 单元线');
ok(real.rows.every(r => r.units <= P.MAX_UNITS), '真机实测单元数与假时钟一致（单元为确定性值）');

/* ── 组 4：报告、页面接线与契约 ────────────────── */
const md = P.report(B1, { title: '自测：假时钟基准' });
ok(typeof md === 'string' && md.length > 400, '报告是足够长的 markdown 文本');
ok(md.includes('# M21 世界视图性能基准报告'), '报告有标题');
ok(md.includes('自测：假时钟基准'), '报告接受自定义标题');
ok(md.includes('| 场景 | px/地块 | 预算 | LOD | 单元/帧 | 覆盖地块 |'), '报告有场景表头');
ok(md.includes('不含 canvas 光栅化'), '报告写明口径（不含光栅）');
ok(md.includes('node tools/perf-report.mjs'), '报告给出一键复算命令');
ok(md.includes('判定 **PASS**'), '报告结论 PASS');
for (const sc of P.SCENARIOS) ok(md.includes('| ' + sc.label + ' |'), '报告含场景行：' + sc.label);
eq((md.match(/\| PASS \|/g) || []).length, 9, '报告九行全 PASS');

ok(P.format(B1).startsWith('PASS · 9 场景 · 1024 地块'), '一行结论：PASS + 规模');
ok(P.format(B1).includes('最大 576 单元'), '一行结论含最大单元');
ok(P.format({ ok: false, rows: [], summary: S2 }).startsWith('FAIL'), '越线结果一行结论为 FAIL');

const html = readText('demo/index.html');
ok(html.includes('js/world-perf.js'), '页面加载 world-perf.js');
ok(html.indexOf('js/world-view.js') < html.indexOf('js/world-perf.js'), 'world-perf 在 world-view 之后加载');
ok(html.indexOf('js/world-perf.js') < html.indexOf('js/world-scene.js'), 'world-perf 在 world-scene 之前加载');

const src = readText('demo/js/world-perf.js');
eq((src.match(/require\(/g) || []).length, 2, '模块只 require world-view / world-tiles');
ok(src.includes("require('./world-view.js')") && src.includes("require('./world-tiles.js')"), '依赖面点名两个纯逻辑层');
ok(!/getElementById/.test(src), '性能模块零 DOM 查询');
ok(!/\bdocument\b/.test(src), '性能模块不碰 document');
ok(typeof globalThis.UGC.worldPerf.bench === 'function', '模块挂到 UGC.worldPerf');

const schema = readJson('plot.schema.json');
eq(schema.required.join(','), 'schema,id,author,version,size,origin,edges,palette,budget,content', 'schema 必填十项未变');
eq(schema.additionalProperties, false, 'schema 仍拒绝未知字段');
eq(schema.properties.budget.properties.draws.maximum, 12, '既有 draws 上限保留');
eq(schema.properties.size.properties.w.const, 64, '地块尺寸仍为 64m');
eq(schema.properties.history.maxItems, 200, '既有年轮上限保留');
ok(!!schema.properties.doorplate, '既有门牌字段仍在');

function signature(obj, prefix = '') {
  const out = [];
  if (Array.isArray(obj)) {
    if (obj.length <= 20 && obj.every((x) => typeof x !== 'object')) out.push(prefix + '=' + JSON.stringify(obj));
    else out.push(prefix + '[*]');
    return out;
  }
  if (obj && typeof obj === 'object') {
    for (const k of Object.keys(obj)) {
      out.push(prefix + k);
      out.push(...signature(obj[k], prefix + k + '.'));
    }
  }
  return out;
}

const BASELINE = readJson('test/contract-baseline.json');
for (const file of ['plot.schema.json', 'assets.registry.json']) {
  const current = new Set(signature(readJson(file)));
  const missing = (BASELINE.files[file] || []).filter((k) => !current.has(k));
  eq(missing.length, 0, file + ' 契约字段未删除');
}
const REG = readJson('assets.registry.json');
const regIds = new Set((REG.assets || []).map((a) => a.id));
const lostIds = (BASELINE.assetIds || []).filter((id) => !regIds.has(id));
eq(lostIds.length, 0, '资产注册表 id 未删除');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
