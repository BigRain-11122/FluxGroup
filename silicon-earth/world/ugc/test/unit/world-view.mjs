#!/usr/bin/env node
/**
 * M5-2 LOD 与视口裁剪单测（L1 unit）
 * 直接加载演示层同一份 demo/js/world-view.js（依赖 world-tiles.js），避免测试与浏览器两份逻辑漂移。
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const DIR = path.join(__dirname, '..', '..', 'demo', 'js');
const T = require(path.join(DIR, 'world-tiles.js'));
const V = require(path.join(DIR, 'world-view.js'));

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

const WORLD_RECT = V.viewRect(V.WORLD_M / 2, V.WORLD_M / 2, V.WORLD_M / 2, V.WORLD_M / 2);

/* ── 组 1：LOD 分档 ─────────────────────────────── */
eq(V.GRID, T.GRID, 'GRID 与瓦片层一致');
eq(V.PLOT_M, T.PLOT_M, 'PLOT_M 与瓦片层一致');
eq(V.WORLD_M, T.WORLD_M, 'WORLD_M 与瓦片层一致');
eq(V.MAX_UNITS, 600, '绘制单元上限为 600');
eq(V.LODS.length, 4, '四级 LOD');
eq(V.LODS.map(l => l.id).join(','), 'L0,L1,L2,L3', '档位 id 顺序 L0..L3');
eq(V.LODS.map(l => l.step).join(','), '1,1,2,4', '采样步长 1/1/2/4');
eq(V.lodFor(120).id, 'L0', '120 px/地块 → L0');
eq(V.lodFor(96).id, 'L0', '96 px/地块（阈值）→ L0');
eq(V.lodFor(95.9).id, 'L1', '95.9 px/地块 → L1');
eq(V.lodFor(60).id, 'L1', '60 px/地块 → L1');
eq(V.lodFor(40).id, 'L1', '40 px/地块（阈值）→ L1');
eq(V.lodFor(39.9).id, 'L2', '39.9 px/地块 → L2');
eq(V.lodFor(20).id, 'L2', '20 px/地块 → L2');
eq(V.lodFor(12).id, 'L2', '12 px/地块（阈值）→ L2');
eq(V.lodFor(11.9).id, 'L3', '11.9 px/地块 → L3');
eq(V.lodFor(0).id, 'L3', '0 px/地块 → L3');
eq(V.lodFor(-5).id, 'L3', '负 px/地块 → L3（保守）');
eq(V.lodFor(NaN).id, 'L3', 'NaN → L3（保守）');
eq(V.lodFor(Infinity).id, 'L3', 'Infinity → L3（保守）');
eq(V.lodFor(undefined).id, 'L3', 'undefined → L3（保守）');
eq(V.lodIndex('L0'), 0, 'lodIndex L0 = 0');
eq(V.lodIndex('L3'), 3, 'lodIndex L3 = 3');
eq(V.lodIndex(2), 2, 'lodIndex 接受下标');
eq(V.lodIndex(V.LODS[1]), 1, 'lodIndex 接受 LOD 对象');
eq(V.lodIndex('L9'), -1, '未知档位 → -1');
ok(Object.isFrozen(V.LODS) && Object.isFrozen(V.LODS[0]), 'LOD 描述对象只读');

/* ── 组 2：视口矩形 → 瓦片区间 ──────────────────── */
eq(WORLD_RECT.i0, 0, '全图裁剪 i0 = 0');
eq(WORLD_RECT.j0, 0, '全图裁剪 j0 = 0');
eq(WORLD_RECT.i1, T.GRID - 1, '全图裁剪 i1 = 31');
eq(WORLD_RECT.j1, T.GRID - 1, '全图裁剪 j1 = 31');
eq(WORLD_RECT.tiles, T.TILE_COUNT, '全图裁剪覆盖 1024 块');
eq(WORLD_RECT.x0, 0, '全图裁剪 x0 夹到 0');
eq(WORLD_RECT.x1, V.WORLD_M, '全图裁剪 x1 夹到世界边长');

const inner = V.viewRect(320, 320, 32, 32);
eq(inner.i0, 4, '视口 i0 = floor(288/64) = 4');
eq(inner.i1, 5, '视口 i1 = ceil(352/64)-1 = 5');
eq(inner.j0, 4, '视口 j0 = 4');
eq(inner.j1, 5, '视口 j1 = 5');
eq(inner.tiles, 4, '2×2 瓦片视口 = 4 块');
eq(inner.x0, 288, '视口 x0 保留米制边界');
eq(inner.x1, 352, '视口 x1 保留米制边界');

const corner = V.viewRect(0, 0, 100, 100);
eq(corner.x0, 0, '贴西边界 x0 夹到 0');
eq(corner.i0, 0, '贴西边界 i0 = 0');
eq(corner.i1, 1, '100m 视口 i1 = 1');
eq(corner.tiles, 4, '贴角视口夹取后 2×2 块');

const thin = V.viewRect(384, 320, 0, 0);
eq(thin.i0, 6, '零宽视口落在第 6 列');
eq(thin.i1, 6, '零宽视口只含一列');
eq(thin.j0, 5, '零高视口落在第 5 行');
eq(thin.j1, 5, '零高视口只含一行');
eq(thin.tiles, 1, '零面积视口 = 1 块');

eq(V.viewRect(-5000, 0, 10, 10).tiles, 0, '世界西侧外 → 空区间');
eq(V.viewRect(3000, 3000, 10, 10).tiles, 0, '世界东北侧外 → 空区间');
eq(V.viewRect(V.WORLD_M, 0, 0, 10).tiles, 0, '贴世界东边界（半开）→ 空区间');
eq(V.viewRect(NaN, 0, 10, 10).tiles, 0, 'NaN 中心 → 空区间');
eq(V.viewRect(100, 100, Infinity, 10).tiles, 0, '非有限半宽 → 空区间');
ok(V.viewRect(100, 100, -10, -10).tiles === 1, '负半宽取绝对值 → 覆盖 100m 所在 1 块');
eq(V.viewRect(100.5, 100.5, 0.5, 0.5).tiles, 1, '小块视口只命中 1 块');

/* ── 组 3：可见瓦片 / 聚合块 ────────────────────── */
const all1 = V.visibleTiles(WORLD_RECT, 'L0');
eq(all1.length, T.TILE_COUNT, 'L0 全图 = 1024 个单元');
const all2 = V.visibleTiles(WORLD_RECT, 'L2');
eq(all2.length, 256, 'L2 全图 = 16×16 = 256 个单元');
const all3 = V.visibleTiles(WORLD_RECT, 'L3');
eq(all3.length, 64, 'L3 全图 = 8×8 = 64 个单元');
eq(all2[0].i, 0, 'L2 聚合块从 0 开始对齐');
eq(all2[0].j, 0, 'L2 聚合块行从 0 开始对齐');
eq(all2[1].i, 2, 'L2 聚合块列步长 2');
eq(all2[16].j, 2, 'L2 聚合块行步长 2');
ok(all2.every(c => c.i % 2 === 0 && c.j % 2 === 0 && c.step === 2), 'L2 单元全部 2 对齐');
ok(all3.every(c => c.i % 4 === 0 && c.j % 4 === 0 && c.step === 4), 'L3 单元全部 4 对齐');
ok(all1.every(c => c.i >= 0 && c.i < T.GRID && c.j >= 0 && c.j < T.GRID), '可见单元全部在世界内');
ok(all2.every(c => c.id && T.tileId(c.i, c.j) === c.id), '聚合单元 id 取左上瓦片编号');

const innerRect = { i0: 5, j0: 5, i1: 7, j1: 7, tiles: 9 };
eq(V.visibleTiles(innerRect, 'L0').length, 9, '3×3 视口 L0 = 9');
const inner2 = V.visibleTiles(innerRect, 'L2');
eq(inner2.length, 4, '3×3 视口 L2 = 4 个聚合块');
eq(inner2[0].i, 4, 'L2 聚合块向前对齐到 4');
eq(inner2[0].j, 4, 'L2 聚合块向前对齐到 4（行）');
eq(V.visibleTiles(innerRect, 'L3').length, 1, '3×3 视口 L3 = 1 个聚合块');
eq(V.visibleTiles(innerRect, 1).length, 9, '可见单元接受 LOD 下标');
eq(V.visibleTiles(innerRect, V.LODS[0]).length, 9, '可见单元接受 LOD 对象');
eq(V.visibleTiles(innerRect, 'L9').length, 1, '未知档位按最粗档（L3）');
eq(V.visibleTiles({ i0: 0, j0: 0, i1: -1, j1: -1, tiles: 0 }, 'L0').length, 0, '空矩形 → 零单元');
eq(V.visibleTiles(null, 'L0').length, 0, 'null 矩形 → 零单元');
eq(V.visibleTiles({ i0: NaN, j0: 0, i1: 1, j1: 1 }, 'L0').length, 0, '非法索引 → 零单元');
eq(V.visibleTiles({ i0: 40, j0: 0, i1: 45, j1: 1 }, 'L0').length, 0, '越界区间 → 零单元（夹取后为空）');

/* ── 组 4：帧预算（≤600 绘制单元） ──────────────── */
const f1 = V.buildFrame(WORLD_RECT, 200);
eq(f1.degraded, true, '全图 L0 自然档超预算 → 已降档');
eq(f1.lod.id, 'L2', '全图自然档 L0 降到 L2');
eq(f1.units, 256, '全图降档后 256 绘制单元');
eq(f1.count, 256, '全图降档后 256 个单元');
ok(f1.units <= V.MAX_UNITS, '全图帧 ≤600 单元');

const f2 = V.buildFrame(WORLD_RECT, 60);
eq(f2.lod.id, 'L2', '全图自然档 L1 仍降到 L2');
eq(f2.units, 256, 'L1 降档后 256 单元');
eq(f2.degraded, true, 'L1 → L2 记为降档');

const f3 = V.buildFrame(WORLD_RECT, 20);
eq(f3.lod.id, 'L2', '全图自然档 L2 不降');
eq(f3.degraded, false, '全图 L2 在预算内不降档');
eq(f3.units, 256, '全图 L2 = 256 单元');

const f4 = V.buildFrame(WORLD_RECT, 4);
eq(f4.lod.id, 'L3', '全图自然档 L3');
eq(f4.units, 64, '全图 L3 = 64 单元');
eq(f4.degraded, false, '全图 L3 不降档');

const near = V.buildFrame(V.viewRect(320, 320, 32, 32), 120);
eq(near.lod.id, 'L0', '近景小视口保留 L0');
eq(near.units, 16, '近景 2×2 × 4 = 16 单元');
eq(near.degraded, false, '近景在预算内不降档');

const edgeNear = V.buildFrame(V.viewRect(1024, 1024, 384, 384), 120);
eq(edgeNear.count, 144, '12×12 视口 = 144 块');
eq(edgeNear.units, 576, '12×12 L0 = 576 单元（贴近 600 上限）');
eq(edgeNear.degraded, false, '576 ≤ 600 不降档');

const edgeOver = V.buildFrame(V.viewRect(1024, 1024, 400, 400), 120);
eq(edgeOver.count, 196, '14×14 视口 = 196 块');
eq(edgeOver.units, 196, '14×14 L0 超预算 → 降 L1 = 196 单元');
eq(edgeOver.lod.id, 'L1', '超 600 的视口降一级到 L1');
eq(edgeOver.degraded, true, '超预算记为降档');

const tight = V.buildFrame(WORLD_RECT, 20, 100);
eq(tight.lod.id, 'L3', '预算 100 时全图降到 L3');
eq(tight.units, 64, '预算 100 时 64 ≤ 100');
eq(tight.budget, 100, '帧回报实际预算');
eq(tight.degraded, true, '预算收紧记为降档');

const zero = V.buildFrame(WORLD_RECT, 120, 0);
eq(zero.units, 0, '预算 0 → 空帧 0 单元');
eq(zero.count, 0, '预算 0 → 不返回单元');
eq(zero.lod.id, 'L3', '预算 0 档位仍报最粗');
eq(zero.tiles.length, 0, '预算 0 帧的单元数组为空');

const clamped = V.buildFrame(WORLD_RECT, 120, 5000);
eq(clamped.budget, V.MAX_UNITS, '超额预算夹到 600');

const nanBudget = V.buildFrame(WORLD_RECT, 120, NaN);
eq(nanBudget.budget, V.MAX_UNITS, '非法预算回落到 600');
eq(nanBudget.units, 256, '非法预算帧仍 ≤600');

const emptyFrame = V.buildFrame(V.viewRect(-5000, 0, 10, 10), 120);
eq(emptyFrame.units, 0, '空视口 → 0 单元');
eq(emptyFrame.count, 0, '空视口 → 0 个单元');
eq(emptyFrame.lod.id, 'L0', '空视口保留自然档');
eq(emptyFrame.degraded, false, '空视口不触发降档');

const m1 = V.buildFrame(WORLD_RECT, 120);
const m2 = V.buildFrame(WORLD_RECT, 120);
ok(m1.tiles !== m2.tiles, '每帧返回新的单元数组');
m1.tiles.push({ i: 0, j: 0, step: 1, lod: 'L0', id: null });
eq(m2.count, 256, '修改上一帧不影响下一帧');

let sweepOk = true;
let neverFiner = true;
for (const px of [400, 200, 120, 96, 60, 40, 20, 12, 8, 4, 0.5]) {
  const fr = V.buildFrame(WORLD_RECT, px);
  if (!(fr.units <= V.MAX_UNITS)) sweepOk = false;
  if (V.lodIndex(fr.lod) < V.lodIndex(V.lodFor(px))) neverFiner = false;
}
ok(sweepOk, '全缩放下每帧绘制单元 ≤600');
ok(neverFiner, '预算降档只降不升');

/* ── 组 5：相机 → 地面视口 ──────────────────────── */
function makeCam(target, dist) {
  const pitch = 56 * Math.PI / 180, yaw = 45 * Math.PI / 180;
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const eye = {
    x: target.x + dist * cp * Math.sin(yaw),
    y: dist * sp,
    z: target.z + dist * cp * Math.cos(yaw),
  };
  const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
  const norm = v => { const l = Math.hypot(v.x, v.y, v.z) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };
  const cross = (a, b) => ({
    x: a.y * b.z - a.z * b.y,
    y: a.z * b.x - a.x * b.z,
    z: a.x * b.y - a.y * b.x,
  });
  const forward = norm(sub({ x: target.x, y: 0, z: target.z }, eye));
  const right = norm(cross(forward, { x: 0, y: 1, z: 0 }));
  const upv = cross(right, forward);
  return { eye, forward, right, upv, fov: 30, aspect: 16 / 9, padX: 0, padY: 0 };
}

const cam = makeCam({ x: 1024, z: 1024 }, 300);
const camRect = V.rectFromCam(cam, 1280, 720);
ok(camRect.tiles > 0, '相机视口有可见瓦片');
ok(camRect.tiles < T.TILE_COUNT, '中距离相机只看到世界一部分');
ok(camRect.i0 <= 16 && 16 <= camRect.i1, '目标列 16 在裁剪框内');
ok(camRect.j0 <= 16 && 16 <= camRect.j1, '目标行 16 在裁剪框内');
ok(camRect.i0 >= 0 && camRect.i1 < T.GRID, '相机裁剪框不越界（列）');
ok(camRect.j0 >= 0 && camRect.j1 < T.GRID, '相机裁剪框不越界（行）');

const camFar = makeCam({ x: 1024, z: 1024 }, 2400);
const farRect = V.rectFromCam(camFar, 1280, 720);
ok(farRect.tiles >= camRect.tiles, '相机拉远可见瓦片数不减少');
ok(farRect.tiles <= T.TILE_COUNT, '远景裁剪不超过全图');

const flatCam = {
  eye: { x: 0, y: 0, z: 0 },
  forward: { x: 0, y: -1, z: 0 },
  right: { x: 1, y: 0, z: 0 },
  upv: { x: 0, y: 0, z: -1 },
  fov: 30, aspect: 1.5, padX: 0, padY: 0,
};
eq(V.rectFromCam(flatCam, 800, 600).tiles, T.TILE_COUNT, '相机贴地/地平线 → 回落到全图');
eq(V.rectFromCam(null, 800, 600).tiles, T.TILE_COUNT, '无相机 → 回落到全图');
eq(V.rectFromCam(cam, 0, 0).tiles, T.TILE_COUNT, '非法视口尺寸 → 回落到全图');
ok(V.rectFromCam(makeCam({ x: 0, z: 0 }, 300), 1280, 720).x0 >= 0, '相机在世界角上时视口夹到世界内');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
