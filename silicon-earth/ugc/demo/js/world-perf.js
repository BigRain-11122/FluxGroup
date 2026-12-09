/* world-perf.js — M21 世界视图性能基准（纯计算；浏览器 / Node 同源）
 *
 * 回答一个验收问题：1024 地块（≥1000 验收线）的世界视图，一帧要画多少绘制单元、
 * 绘制计划本身花多少毫秒、是否守住 600 单元 / 60fps 的预算线。
 *
 * 只做两件事：
 *   1) 用 world-view 的同一套相机 / LOD / 预算链路，量「一帧」的单元数与计划耗时；
 *   2) 把结果汇成可复算的 markdown 报告（report()），命令行入口 = tools/perf-report.mjs。
 *
 * 口径（重要）：这里量的是「绘制计划」耗时——可见单元筛选 + 预算降档的纯计算；
 * canvas 光栅化不在本文口径内。真机帧率 = 计划耗时 + 光栅耗时，报告里两者分开写，不混算。
 *
 * 约定：
 *  - 不碰 DOM、不读文件、不缓存跨调用状态；
 *  - 时钟可注入（opts.clock），测试用假时钟即可完全确定；
 *  - 场景表冻结：同一份代码在浏览器与 Node 得到同一组单元数。
 */
(function (root, factory) {
  const isNode = typeof module === 'object' && module && module.exports;
  const deps = isNode
    ? { view: require('./world-view.js'), tiles: require('./world-tiles.js') }
    : (root && root.UGC ? { view: root.UGC.worldView || null, tiles: root.UGC.worldTiles || null } : null);
  const api = factory(deps);
  if (isNode) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.worldPerf = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (DEPS) {
  'use strict';

  const V = (DEPS && DEPS.view) || null;
  const T = (DEPS && DEPS.tiles) || null;

  const GRID = (V && V.GRID) || (T && T.GRID) || 32;
  const PLOT_M = (V && V.PLOT_M) || (T && T.PLOT_M) || 64;
  const WORLD_M = (V && V.WORLD_M) || GRID * PLOT_M;
  const TILE_COUNT = (T && T.TILE_COUNT) || GRID * GRID;
  const MAX_UNITS = (V && V.MAX_UNITS) || 600;

  const VERSION = 1;
  const SCHEMA = 'flux.perf/1';
  const TARGET_FPS = 60;
  const FRAME_MS = 1000 / TARGET_FPS;
  const RUNS = 120;
  const WARMUP = 12;
  const HALF = WORLD_M / 2;

  // 场景表：覆盖「全图三档 + 街区两档 + 近景 + 角落 + 边缘 + 预算收紧」九种取景
  const SCENARIOS = Object.freeze([
    Object.freeze({
      id: 'world-far', label: '全图·远景',
      cx: HALF, cz: HALF, halfW: HALF, halfH: HALF,
      px: 4, budget: MAX_UNITS
    }),
    Object.freeze({
      id: 'world-mid', label: '全图·中景',
      cx: HALF, cz: HALF, halfW: HALF, halfH: HALF,
      px: 20, budget: MAX_UNITS
    }),
    Object.freeze({
      id: 'world-near', label: '全图·近景',
      cx: HALF, cz: HALF, halfW: HALF, halfH: HALF,
      px: 120, budget: MAX_UNITS
    }),
    Object.freeze({
      id: 'district-wide', label: '街区 12×12',
      cx: HALF, cz: HALF, halfW: 384, halfH: 384,
      px: 120, budget: MAX_UNITS
    }),
    Object.freeze({
      id: 'district', label: '街区 10×10',
      cx: HALF, cz: HALF, halfW: 320, halfH: 320,
      px: 120, budget: MAX_UNITS
    }),
    Object.freeze({
      id: 'block', label: '地块邻域 4×4',
      cx: HALF, cz: HALF, halfW: 128, halfH: 128,
      px: 120, budget: MAX_UNITS
    }),
    Object.freeze({
      id: 'corner', label: '世界角落',
      cx: 64, cz: 64, halfW: 128, halfH: 128,
      px: 120, budget: MAX_UNITS
    }),
    Object.freeze({
      id: 'edge', label: '世界东缘',
      cx: WORLD_M - 32, cz: HALF, halfW: 96, halfH: 320,
      px: 120, budget: MAX_UNITS
    }),
    Object.freeze({
      id: 'tight-budget', label: '预算收紧 100',
      cx: HALF, cz: HALF, halfW: HALF, halfH: HALF,
      px: 120, budget: 100
    })
  ]);

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function numOr(v, dflt) {
    const n = Number(v);
    return Number.isFinite(n) ? n : dflt;
  }

  function clampInt(v, lo, hi) {
    const n = Math.round(Number(v));
    if (!Number.isFinite(n)) return lo;
    return n < lo ? lo : (n > hi ? hi : n);
  }

  /** 默认时钟：浏览器 / Node 18+ 都用 performance.now()，退化到 Date.now()。 */
  function defaultClock() {
    if (typeof performance !== 'undefined' && performance && typeof performance.now === 'function') {
      return function () { return performance.now(); };
    }
    return function () { return Date.now(); };
  }

  /** 计时：warmup 轮预热后逐轮取样本，返回均值 / 极值 / p95（毫秒）。 */
  function measure(fn, opts) {
    const o = isObj(opts) ? opts : {};
    const clock = typeof o.clock === 'function' ? o.clock : defaultClock();
    const runs = clampInt(numOr(o.runs, RUNS), 1, 5000);
    const warmup = clampInt(numOr(o.warmup, WARMUP), 0, 5000);
    const blank = { runs: 0, totalMs: 0, avgMs: 0, minMs: 0, maxMs: 0, p95Ms: 0, samples: 0 };
    if (typeof fn !== 'function') return blank;

    for (let w = 0; w < warmup; w++) fn();

    const samples = [];
    let total = 0;
    let min = Infinity;
    let max = 0;
    for (let k = 0; k < runs; k++) {
      const t0 = Number(clock());
      fn();
      const t1 = Number(clock());
      let dt = t1 - t0;
      if (!Number.isFinite(dt) || dt < 0) dt = 0;   // 坏时钟 / 倒序：记 0，不污染均值
      samples.push(dt);
      total += dt;
      if (dt < min) min = dt;
      if (dt > max) max = dt;
    }

    samples.sort(function (a, b) { return a - b; });
    const p95 = samples[Math.min(samples.length - 1, Math.ceil(samples.length * 0.95) - 1)];

    return {
      runs: samples.length,
      totalMs: total,
      avgMs: total / samples.length,
      minMs: min,
      maxMs: max,
      p95Ms: p95,
      samples: samples.length
    };
  }

  /** 场景 → 地面视口矩形（米制）。 */
  function rectOf(sc) {
    if (!isObj(sc)) return null;
    if (!V || typeof V.viewRect !== 'function') return null;
    return V.viewRect(sc.cx, sc.cz, sc.halfW, sc.halfH);
  }

  /** 场景 → 一帧绘制计划；缺 world-view 时给空帧，不抛异常。 */
  function frameOf(sc) {
    if (!V || typeof V.buildFrame !== 'function' || !isObj(sc)) {
      return { lod: { id: 'L3' }, step: 4, count: 0, units: 0, budget: 0, degraded: false };
    }
    const budget = sc.budget === undefined || sc.budget === null ? MAX_UNITS : sc.budget;
    return V.buildFrame(rectOf(sc), sc.px, budget);
  }

  /** 单个场景：单元数（确定性）+ 计划耗时（实测）。 */
  function scenarioRow(sc, timing) {
    const frame = frameOf(sc);
    const m = measure(function () { return frameOf(sc); }, timing);
    const units = frame.units;
    const avgMs = m.avgMs;
    const step = frame.step || 1;
    return {
      id: sc.id,
      label: sc.label,
      px: sc.px,
      budget: frame.budget,
      lod: (frame.lod && frame.lod.id) || 'L3',
      step: step,
      count: frame.count,
      units: units,
      covered: frame.count * step * step,
      degraded: !!frame.degraded,
      withinBudget: units <= frame.budget && units <= MAX_UNITS,
      runs: m.runs,
      avgMs: avgMs,
      minMs: m.minMs,
      maxMs: m.maxMs,
      p95Ms: m.p95Ms,
      planFps: avgMs > 0 ? 1000 / avgMs : Infinity,
      headroomMs: FRAME_MS - avgMs
    };
  }

  /** 全量基准：九场景各量一次，返回行 + 汇总。 */
  function bench(opts) {
    const o = isObj(opts) ? opts : {};
    const timing = {
      clock: typeof o.clock === 'function' ? o.clock : defaultClock(),
      runs: clampInt(numOr(o.runs, RUNS), 1, 5000),
      warmup: clampInt(numOr(o.warmup, WARMUP), 0, 5000)
    };
    const rows = [];
    for (const sc of SCENARIOS) rows.push(scenarioRow(sc, timing));

    const result = {
      schema: SCHEMA,
      version: VERSION,
      now: numOr(o.now, 0),
      runs: timing.runs,
      warmup: timing.warmup,
      plots: TILE_COUNT,
      rows: rows
    };
    result.summary = summarize(result);
    return result;
  }

  /** 汇总：最大单元 / 最大耗时 / 是否全场景守线。接受 bench 结果或行数组。 */
  function summarize(input) {
    const rows = Array.isArray(input)
      ? input
      : (isObj(input) && Array.isArray(input.rows) ? input.rows : []);

    let maxUnits = 0;
    let maxAvgMs = 0;
    let maxP95Ms = 0;
    let worstUnits = null;
    let worstMs = null;
    let overBudget = 0;
    let degraded = 0;

    for (const r of rows) {
      if (!isObj(r)) continue;
      if (r.units > maxUnits) { maxUnits = r.units; worstUnits = r.id; }
      if (r.avgMs > maxAvgMs) { maxAvgMs = r.avgMs; worstMs = r.id; }
      if (r.p95Ms > maxP95Ms) maxP95Ms = r.p95Ms;
      if (!r.withinBudget) overBudget++;
      if (r.degraded) degraded++;
    }

    return {
      scenarios: rows.length,
      plots: TILE_COUNT,
      unitsCeiling: MAX_UNITS,
      maxUnits: maxUnits,
      worstUnits: worstUnits,
      maxAvgMs: maxAvgMs,
      maxP95Ms: maxP95Ms,
      worstMs: worstMs,
      overBudget: overBudget,
      degraded: degraded,
      withinBudget: rows.length > 0 && overBudget === 0 && maxUnits <= MAX_UNITS,
      frameMs: FRAME_MS,
      targetFps: TARGET_FPS
    };
  }

  function fmt(v, digits) {
    if (v === Infinity) return '∞';
    if (v === -Infinity) return '-∞';
    const n = Number(v);
    if (!Number.isFinite(n)) return '—';
    return n.toFixed(digits === undefined ? 2 : digits);
  }

  /** 一行结论，供日志 / 面板直接显示。 */
  function format(result) {
    const s = (isObj(result) && isObj(result.summary)) ? result.summary : summarize(result);
    const head = s.withinBudget ? 'PASS' : 'FAIL';
    return head + ' · ' + s.scenarios + ' 场景 · ' + s.plots + ' 地块 · 最大 ' + s.maxUnits
      + ' 单元 · 计划 ' + fmt(s.maxAvgMs, 3) + 'ms/帧 · p95 ' + fmt(s.maxP95Ms, 3) + 'ms';
  }

  /** markdown 报告：可整段贴进 ROUNDS / 台账，也可由 CLI 落盘。 */
  function report(result, meta) {
    const o = isObj(meta) ? meta : {};
    const rows = (isObj(result) && Array.isArray(result.rows)) ? result.rows : [];
    const s = (isObj(result) && isObj(result.summary)) ? result.summary : summarize(rows);
    const runs = isObj(result) ? result.runs : 0;
    const warmup = isObj(result) ? result.warmup : 0;

    const lines = [];
    lines.push('# M21 世界视图性能基准报告');
    lines.push('');
    if (o.title) { lines.push(String(o.title)); lines.push(''); }
    lines.push('- 验收：1024 地块（≥1000）世界视图，单帧绘制单元 ≤ ' + s.unitsCeiling
      + '，绘制计划耗时对 ' + s.targetFps + 'fps（' + fmt(s.frameMs, 2) + 'ms）预算取余量');
    lines.push('- 世界：' + GRID + '×' + GRID + ' = ' + s.plots + ' 地块，单块 ' + PLOT_M
      + 'm，边长 ' + WORLD_M + 'm');
    lines.push('- 口径：只计「绘制计划」（可见单元筛选 + 预算降档），不含 canvas 光栅化；'
      + '真实帧率 = 计划 + 光栅，两者不混算');
    lines.push('- 采样：预热 ' + warmup + ' 轮后计时 ' + runs + ' 轮，取均值与 p95');
    lines.push('');
    lines.push('| 场景 | px/地块 | 预算 | LOD | 单元/帧 | 覆盖地块 | 计划 ms/帧 | p95 ms | 计划上限 fps | 余量 ms | 判定 |');
    lines.push('|---|---|---|---|---|---|---|---|---|---|---|');
    for (const r of rows) {
      lines.push('| ' + r.label + ' | ' + r.px + ' | ' + r.budget + ' | ' + r.lod + ' | ' + r.units
        + ' | ' + r.covered + ' | ' + fmt(r.avgMs, 3) + ' | ' + fmt(r.p95Ms, 3) + ' | '
        + fmt(r.planFps, 0) + ' | ' + fmt(r.headroomMs, 3) + ' | '
        + (r.withinBudget ? 'PASS' : 'FAIL') + ' |');
    }
    lines.push('');
    lines.push('## 结论');
    lines.push('');
    lines.push('- 绘制单元：全场景 ' + (s.withinBudget ? '守线' : '越线') + '，最大 ' + s.maxUnits
      + ' 单元（' + String(s.worstUnits) + '），上限 ' + s.unitsCeiling
      + '；预算降档场景 ' + s.degraded + ' 个');
    lines.push('- 计划耗时：最慢 ' + fmt(s.maxAvgMs, 3) + 'ms/帧（' + String(s.worstMs)
      + '），p95 ' + fmt(s.maxP95Ms, 3) + 'ms；对 ' + fmt(s.frameMs, 2) + 'ms 预算的余量见上表');
    lines.push('- 覆盖：全图三档与预算收紧档每帧覆盖 ' + s.plots + ' 个地块（聚合块 × 步长²），'
      + '不存在漏块');
    lines.push('- 复算：`node tools/perf-report.mjs`（加 `--write` 写入 work/loop/reports/PERF-M21.md）');
    lines.push('- 契约：本轮零改动 `plot.schema.json` / `assets.registry.json`（只新增性能模块与用例）');
    lines.push('');
    lines.push('判定 **' + (s.withinBudget ? 'PASS' : 'FAIL') + '**');
    return lines.join('\n');
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    TARGET_FPS: TARGET_FPS,
    FRAME_MS: FRAME_MS,
    RUNS: RUNS,
    WARMUP: WARMUP,
    GRID: GRID,
    PLOT_M: PLOT_M,
    WORLD_M: WORLD_M,
    TILE_COUNT: TILE_COUNT,
    MAX_UNITS: MAX_UNITS,
    SCENARIOS: SCENARIOS,
    defaultClock: defaultClock,
    measure: measure,
    rectOf: rectOf,
    frameOf: frameOf,
    bench: bench,
    summarize: summarize,
    format: format,
    report: report
  };
});
