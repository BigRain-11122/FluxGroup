#!/usr/bin/env node
/**
 * M5-3 世界相机 / 场景接入单测（L1 unit）
 * 直接加载演示层同一份 world-scene.js 与 world.js，验证：
 *   - 相机缩放 / 平移 / 居中的纯几何契约
 *   - world.js 通过 world-tiles + world-view 把 1024 地块接进画面
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const DIR = path.join(__dirname, '..', '..', 'demo', 'js');
const T = require(path.join(DIR, 'world-tiles.js'));
const S = require(path.join(DIR, 'world-scene.js'));
const WR = require(path.join(DIR, 'world.js'));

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

function near(actual, expected, msg, eps = 1e-9) {
  if (Math.abs(actual - expected) <= eps) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}

const W = 800, H = 600;
const FIT = S.fitWorld(null, W, H);
const FIT_SCALE = S.fitScale(W, H);

/* ── 组 1：相机基础与居中 ───────────────────────── */
eq(S.GRID, T.GRID, 'GRID 与瓦片层一致');
eq(S.PLOT_M, T.PLOT_M, 'PLOT_M 与瓦片层一致');
eq(S.WORLD_M, T.WORLD_M, 'WORLD_M 与瓦片层一致');
eq(S.WORLD_M, 2048, '世界边长 2048m');
near(FIT_SCALE, 504 / 2048, '800×600 适应缩放（留白 48）');
near(FIT.pxPerM, FIT_SCALE, '适应相机使用 fitScale');
eq(FIT.x, 1024, '适应相机居中 x');
eq(FIT.z, 1024, '适应相机居中 z');

const tl = S.worldToScreen(FIT, 0, 0, W, H);
near(tl.x, 148, '世界西北角屏幕 x');
near(tl.y, 48, '世界西北角屏幕 y');
const br = S.worldToScreen(FIT, S.WORLD_M, S.WORLD_M, W, H);
near(br.x, 652, '世界东南角屏幕 x');
near(br.y, 552, '世界东南角屏幕 y');

const centered = S.centerOnTile(FIT, 5, 7);
eq(centered.x, 352, '居中到瓦片 (5,7) 的 x');
eq(centered.z, 480, '居中到瓦片 (5,7) 的 z');
eq(centered.pxPerM, FIT.pxPerM, '居中不改缩放');

const p1 = S.centerOnPlot(FIT, 'city-01/p-0001');
eq(p1.x, 32, 'p-0001 居中 x = 32');
eq(p1.z, 32, 'p-0001 居中 z = 32');
const p1024 = S.centerOnPlot(FIT, 'city-01/p-1024');
eq(p1024.x, 2016, 'p-1024 居中 x = 2016');
eq(p1024.z, 2016, 'p-1024 居中 z = 2016');
const p33 = S.centerOnPlot(FIT, 'city-01/p-0033');
eq(p33.x, 32, 'p-0033 落第 0 列');
eq(p33.z, 96, 'p-0033 落第 1 行');
const badPlot = S.centerOnPlot(FIT, 'not-a-plot');
eq(badPlot.x, FIT.x, '非法地块编号保持相机 x');
eq(badPlot.z, FIT.z, '非法地块编号保持相机 z');

eq(S.plotIndexFromId('city-01/p-0001'), 0, 'p-0001 → 0');
eq(S.plotIndexFromId('city-01/p-0032'), 31, 'p-0032 → 31');
eq(S.plotIndexFromId('city-01/p-1024'), 1023, 'p-1024 → 1023');
eq(S.plotIndexFromId('p-0000'), -1, 'p-0000 越界');
eq(S.plotIndexFromId('p-1025'), -1, 'p-1025 越界');
eq(S.plotIndexFromId(''), -1, '空编号非法');
eq(S.plotIndexFromId(null), -1, 'null 编号非法');
eq(S.plotIndexFromId('city-01/p-0001') + 1, T.tileIndex(0, 0) + 1, '编号与瓦片索引同序');

/* ── 组 2：缩放（锚点 / 夹取 / 非法输入） ────────── */
const s0 = FIT.pxPerM;
const zoomed = S.zoomAt(FIT, 2, 600, 300, W, H);
eq(zoomed.pxPerM, s0 * 2, '倍率 2 → 缩放翻倍');
const anchorBefore = S.screenToWorld(FIT, 600, 300, W, H);
const anchorAfter = S.screenToWorld(zoomed, 600, 300, W, H);
near(anchorAfter.x, anchorBefore.x, '缩放后光标下世界点 x 不变');
near(anchorAfter.z, anchorBefore.z, '缩放后光标下世界点 z 不变');

near(S.zoomAt(FIT, 1e-9, 400, 300, W, H).pxPerM, S.MIN_SCALE, '缩到下限夹到 MIN_SCALE');
near(S.zoomAt(FIT, 1e9, 400, 300, W, H).pxPerM, S.MAX_SCALE, '放到上限夹到 MAX_SCALE');
const same = S.zoomAt(FIT, 0, 400, 300, W, H);
eq(same.pxPerM, s0, '非法倍率 0 不改缩放');
ok(same !== FIT, '相机函数返回新对象');
eq(S.zoomAt(FIT, NaN, 400, 300, W, H).pxPerM, s0, 'NaN 倍率不改缩放');
near(S.setScale(FIT, 999, W, H).pxPerM, S.MAX_SCALE, 'setScale 上限夹取');
near(S.setScale(FIT, 0.0001, W, H).pxPerM, S.MIN_SCALE, 'setScale 下限夹取');

const cornerZoom = S.zoomAt(FIT, 4, 0, 0, W, H);
ok(cornerZoom.x >= 0 && cornerZoom.x <= S.WORLD_M, '角落缩放后相机 x 仍在世界内');
ok(cornerZoom.z >= 0 && cornerZoom.z <= S.WORLD_M, '角落缩放后相机 z 仍在世界内');

/* ── 组 3：平移 / 屏幕反投影 ────────────────────── */
const z8 = S.zoomAt(FIT, 8, 400, 300, W, H);
near(z8.pxPerM, s0 * 8, '8 倍缩放');
near(z8.x, 1024, '中心缩放不改相机 x');
near(z8.z, 1024, '中心缩放不改相机 z');

const panned = S.panBy(z8, 100, -40, W, H);
near(panned.x, 1024 - 100 / z8.pxPerM, '拖拽平移相机 x 反向移动');
near(panned.z, 1024 + 40 / z8.pxPerM, '拖拽平移相机 z 反向移动');
eq(panned.pxPerM, z8.pxPerM, '平移不改缩放');
near(S.panBy(z8, 0, 0, W, H).x, z8.x, '零位移不漂移');

const west = S.panBy(z8, 1e9, 0, W, H);
eq(west.x, 0, '平移撞西边界夹到 0');
const east = S.panBy(z8, -1e9, 0, W, H);
eq(east.x, S.WORLD_M, '平移撞东边界夹到 2048');
eq(S.panBy(z8, 0, 1e9, W, H).z, 0, '平移撞北边界夹到 0');
eq(S.panBy(z8, 0, -1e9, W, H).z, S.WORLD_M, '平移撞南边界夹到 2048');

for (const [wx, wz] of [[0, 0], [2048, 2048], [1234.5, 567.8]]) {
  const sp = S.worldToScreen(z8, wx, wz, W, H);
  const back = S.screenToWorld(z8, sp.x, sp.y, W, H);
  near(back.x, wx, 'worldToScreen/screenToWorld 往返 x ' + wx, 1e-9);
  near(back.z, wz, 'worldToScreen/screenToWorld 往返 z ' + wz, 1e-9);
}

const hitCenter = S.tileAtScreen(z8, 400, 300, W, H);
eq(hitCenter.i, 16, '屏幕中心命中第 16 列');
eq(hitCenter.j, 16, '屏幕中心命中第 16 行');
eq(hitCenter.inside, true, '屏幕中心在世界内');
const hitOut = S.tileAtScreen(z8, -10000, 300, W, H);
eq(hitOut.inside, false, '屏幕外反投影 inside=false');
eq(S.tileAtScreen(z8, 10000, 10000, W, H).inside, false, '右下屏幕外 inside=false');

/* ── 组 4：一帧场景与 1024 地块覆盖 ─────────────── */
const scene = S.buildScene(FIT, W, H);
eq(scene.view.i0, 0, '全图视口 i0 = 0');
eq(scene.view.j0, 0, '全图视口 j0 = 0');
eq(scene.view.i1, 31, '全图视口 i1 = 31');
eq(scene.view.j1, 31, '全图视口 j1 = 31');
eq(scene.view.tiles, T.TILE_COUNT, '全图视口覆盖 1024 地块');
near(scene.pxPerTile, 15.75, '适应缩放 = 15.75 px/地块');
eq(scene.frame.lod.id, 'L2', '15.75 px/地块 → L2');
eq(scene.tiles.length, 256, 'L2 全图 = 256 个聚合单元');
eq(scene.drawnPlots, T.TILE_COUNT, '聚合单元合计覆盖 1024 地块');
ok(scene.frame.units <= 600, '全图帧 ≤600 绘制单元');
near(scene.tiles[0].x, 148, '首个聚合单元屏幕 x');
near(scene.tiles[0].y, 48, '首个聚合单元屏幕 y');
near(scene.tiles[0].w, 128 * FIT_SCALE, '聚合单元屏宽 = 128m × 缩放');
ok(scene.tiles.every(t => t.step === 2 && t.plots === 4), 'L2 单元均为 2×2');
ok(scene.tiles.every(t => t.tile && t.id === T.tileId(t.i, t.j)), '单元 id 取左上瓦片编号');
ok(scene.tiles.every(t => t.tile && t.tile.id === t.id), '单元 tile 来自 world-tiles 同源数据');

const ids = new Set(scene.tiles.map(t => t.id));
eq(ids.size, 256, 'L2 聚合单元编号互不重复');
let covered = 0;
for (const t of scene.tiles) covered += t.plots;
eq(covered, T.TILE_COUNT, '场景覆盖计数 = 1024');

const close = S.setScale(S.centerOnTile(FIT, 16, 16, W, H), 4, W, H);
const nearScene = S.buildScene(close, W, H);
eq(nearScene.frame.lod.id, 'L0', '4 px/m → 256 px/地块 → L0');
eq(nearScene.pxPerTile, 256, '近景 256 px/地块');
ok(nearScene.tiles.length >= 12, '近景可见瓦片数合理');
ok(nearScene.tiles.every(t => t.step === 1), 'L0 单元逐块');
ok(nearScene.tiles.every(t => t.tile && t.tile.blocks), '近景单元带 world-tiles 体块数据');
ok(nearScene.tiles.some(t => t.i === 16 && t.j === 16), '近景包含居中的第 16 瓦片');
near(nearScene.tiles[0].w, 64 * 4, '近景单元屏宽 = 64m × 4 px/m');
eq(nearScene.frame.units, nearScene.tiles.length * 4, 'L0 每块计 4 个绘制单元');

const empty = S.buildScene(FIT, W, H, { budget: 0 });
eq(empty.tiles.length, 0, '预算 0 → 空场景');
eq(empty.drawnPlots, 0, '预算 0 → 覆盖 0 地块');
eq(empty.frame.units, 0, '预算 0 → 0 绘制单元');
eq(empty.frame.lod.id, 'L3', '预算 0 档位仍报最粗');

/* ── 组 5：world.js 接线（world-tiles → 渲染计划） ─ */
const overview = WR.planOverview(W, H);
eq(overview.camera.x, 1024, 'world.js 默认相机居中 x');
eq(overview.camera.z, 1024, 'world.js 默认相机居中 z');
eq(overview.scene.drawnPlots, T.TILE_COUNT, 'world.js 画面覆盖 1024 地块');
eq(overview.scene.tiles.length, 256, 'world.js 全图 256 聚合单元');
ok(overview.scene.frame.units <= 600, 'world.js 全图帧 ≤600 单元');
ok(overview.scene.tiles.every(t => t.tile && t.tile.id === t.id), 'world.js 单元数据来自 world-tiles');

const plan = WR.planScene(null, W, H);
eq(plan.drawnPlots, T.TILE_COUNT, 'planScene 自动适应后覆盖 1024 地块');
eq(plan.tiles.length, 256, 'planScene 自动适应后 256 单元');
eq(WR.pxPerTile(overview.camera), 15.75, 'world.js 导出 pxPerTile');
eq(WR.plotIndexFromId('city-01/p-1024'), 1023, 'world.js 导出编号解析');
eq(WR.centerOnPlot(overview.camera, 'city-01/p-0033', W, H).z, 96, 'world.js 居中原语');

ok(WR.joinEdges('road', 'road'), '同类边可拼');
ok(WR.joinEdges('open', 'wall'), '任一侧 open 可拼');
ok(!WR.joinEdges('road', 'wall'), '道路 vs 墙不可拼');
ok(!WR.joinEdges('wall', 'road'), '墙 vs 道路不可拼');

eq(WR.currentPlotId(), 'city-01/p-0001', 'Node 下默认当前地块');
eq(WR.currentIndex(), 0, 'Node 下当前索引 0');
eq(WR.neighborEdge('n'), 'open', '世界北边界视为 open');
eq(WR.neighborEdge('w'), 'open', '世界西边界视为 open');
ok(T.EDGE_KINDS.includes(WR.neighborEdge('e')), '东邻边数据来自 world-tiles');
ok(T.EDGE_KINDS.includes(WR.neighborEdge('s')), '南邻边数据来自 world-tiles');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
