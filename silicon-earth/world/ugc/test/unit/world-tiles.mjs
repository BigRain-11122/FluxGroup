#!/usr/bin/env node
/**
 * M5-1 瓦片数据层单测（L1 unit）
 * 直接加载演示层同一份 demo/js/world-tiles.js，避免测试与浏览器两份逻辑漂移。
 * 输出形如 “54 passed · 0 failed · 54 total”，供 test/run-all.mjs 汇总。
 */
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const T = require(path.join(__dirname, '..', '..', 'demo', 'js', 'world-tiles.js'));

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

function snapshot() {
  const rows = [];
  for (let j = 0; j < T.GRID; j++) {
    for (let i = 0; i < T.GRID; i++) rows.push(JSON.stringify(T.tileAt(i, j)));
  }
  return rows.join('|');
}

/* ── 组 1：规模与编号 ───────────────────────────── */
eq(T.GRID, 32, 'GRID 应为 32');
eq(T.PLOT_M, 64, 'PLOT_M 应为 64');
eq(T.WORLD_M, 2048, 'WORLD_M 应为 2048');
eq(T.TILE_COUNT, 1024, 'TILE_COUNT 应为 1024');
ok(T.TILE_COUNT >= 1000, '地块数达到 1000 验收线');
eq(T.tileIndex(0, 0), 0, 'tileIndex 左上角应为 0');
eq(T.tileIndex(1, 0), 1, 'x 方向步长为 1');
eq(T.tileIndex(0, 1), 32, 'z 方向步长为 32');
eq(T.tileIndex(31, 31), 1023, 'tileIndex 右下角应为 1023');
eq(T.tileIndex(-1, 0), -1, '越界负索引应为 -1');
eq(T.tileIndex(0, 32), -1, '越界行索引应为 -1');
eq(T.tileIndex(1.5, 2), -1, '非整数索引应为 -1');
eq(T.tileIndex('1', 2), -1, '字符串索引应为 -1');
eq(T.tileId(0, 0), 'city-01/p-0001', 'tileId 首块编号');
eq(T.tileId(31, 31), 'city-01/p-1024', 'tileId 末块编号');
eq(T.tileId(-1, 0), null, '越界 tileId 应为 null');
eq(T.tileAt(-1, 0), null, '越界 tileAt 应为 null');
eq(T.tileAt(32, 32), null, '网格外 tileAt 应为 null');

const ID_RE = /^[a-z0-9-]+\/p-\d{4}$/;
const ids = new Set();
let idPatternOk = true;
for (let j = 0; j < T.GRID; j++) {
  for (let i = 0; i < T.GRID; i++) {
    const id = T.tileId(i, j);
    if (!ID_RE.test(id)) idPatternOk = false;
    ids.add(id);
  }
}
ok(idPatternOk, '1024 个 id 全部匹配 schema 编号正则');
eq(ids.size, T.TILE_COUNT, '1024 个 id 互不重复');

/* ── 组 2：瓦片数据形状 ─────────────────────────── */
T.resetCache();
const t = T.tileAt(5, 7);
ok(t && t.id === T.tileId(5, 7), 'tileAt.id 与 tileId 一致');
eq(t.origin.x, 320, 'origin.x = i × 64');
eq(t.origin.z, 448, 'origin.z = j × 64');
ok(t.origin.x % 64 === 0 && t.origin.z % 64 === 0, 'origin 是 64 的整数倍');
ok(T.KINDS.includes(t.kind), 'kind 落在枚举内');
ok(T.PALETTES.includes(t.palette), 'palette 落在枚举内');
ok(t.density >= 0 && t.density <= 1, 'density 落在 0..1');
ok(Math.abs(t.density * 1000 - Math.round(t.density * 1000)) < 1e-9, 'density 为三位小数');

let blockShapeOk = true;
let parkEmptyOk = true;
let blockCountOk = true;
for (let j = 0; j < T.GRID; j++) {
  for (let i = 0; i < T.GRID; i++) {
    const tile = T.tileAt(i, j);
    if (tile.kind === 'park') {
      if (tile.blocks.length !== 0) parkEmptyOk = false;
    } else if (tile.blocks.length < 2 || tile.blocks.length > 4) {
      blockCountOk = false;
    }
    for (const b of tile.blocks) {
      if (![b.x, b.z, b.w, b.d, b.h].every(Number.isInteger)) blockShapeOk = false;
      if (b.w < 6 || b.w > 20 || b.d < 6 || b.d > 20 || b.h < 6 || b.h > 52) blockShapeOk = false;
      if (b.x < 0 || b.z < 0 || b.x + b.w > T.PLOT_M || b.z + b.d > T.PLOT_M) blockShapeOk = false;
    }
  }
}
ok(blockShapeOk, '体块尺寸与位置落在 64m 地块内');
ok(blockCountOk, '非公园瓦片含 2..4 个体块');
ok(parkEmptyOk, '公园瓦片不含体块');

let edgeShapeOk = true;
for (const k of ['n', 'e', 's', 'w']) {
  const list = t.edges[k];
  if (!Array.isArray(list) || list.length !== 1) { edgeShapeOk = false; continue; }
  const e = list[0];
  if (!T.EDGE_KINDS.includes(e.kind)) edgeShapeOk = false;
  if (!(e.offset >= 8 && e.offset <= 56)) edgeShapeOk = false;
  if (!(e.width >= 4 && e.width <= 10)) edgeShapeOk = false;
}
ok(edgeShapeOk, '四边接口为合法 edgeList（kind/offset/width）');
eq(T.OPP.n, 's', 'OPP 映射 n→s');

/* ── 组 3：确定性、缓存与重建 ───────────────────── */
T.resetCache();
const a1 = T.tileAt(3, 4);
eq(T.cacheSize().tiles, 1, '单次 tileAt 只缓存 1 块');
ok(T.tileAt(3, 4) === a1, '同坐标重复读取返回同一引用');
eq(T.hash32(1, 2, 0), T.hash32(1, 2, 0), 'hash32 对同输入稳定');
ok(T.hash32(1, 2, 0) !== T.hash32(2, 1, 0), 'hash32 对坐标顺序敏感');
const r1 = T.tileRandom(9, 9);
const r2 = T.tileRandom(9, 9);
ok(r1() === r2() && r1() === r2() && r1() === r2(), 'tileRandom 同坐标同序列');
const snap1 = snapshot();
const cleared = T.resetCache();
ok(cleared > 0, 'resetCache 返回清理条目数');
eq(T.cacheSize().tiles, 0, 'resetCache 后瓦片缓存为空');
eq(T.cacheSize().edges, 0, 'resetCache 后边界缓存为空');
const snap2 = snapshot();
eq(snap2, snap1, '清空重建后全图快照逐字节一致');
eq(T.cacheSize().tiles, T.TILE_COUNT, '全图快照后缓存 1024 块');

/* ── 组 4：邻接边界共享 ─────────────────────────── */
T.resetCache();
let sharedEw = true;
let sharedNs = true;
for (let j = 0; j < T.GRID; j++) {
  for (let i = 0; i < T.GRID; i++) {
    const c = T.tileAt(i, j);
    if (i + 1 < T.GRID && c.edges.e !== T.tileAt(i + 1, j).edges.w) sharedEw = false;
    if (j + 1 < T.GRID && c.edges.s !== T.tileAt(i, j + 1).edges.n) sharedNs = false;
  }
}
ok(sharedEw, '东西相邻瓦片共享同一条边对象');
ok(sharedNs, '南北相邻瓦片共享同一条边对象');
ok(T.tileAt(0, 0).edges.w === T.edgeAt('v', 0, 0), 'tile.edges.w 与 edgeAt 同源');
ok(T.tileAt(0, 0).edges.n === T.edgeAt('h', 0, 0), 'tile.edges.n 与 edgeAt 同源');
ok(Array.isArray(T.edgeAt('v', 0, 0)), '世界西边界有边数据');
ok(Array.isArray(T.edgeAt('h', 0, T.GRID)), '世界南边界有边数据');
ok(Array.isArray(T.edgeAt('v', T.GRID, 0)), '世界东边界有边数据');
eq(T.edgeAt('x', 0, 0), null, '非法方向应返回 null');
eq(T.edgeAt('h', 0, T.GRID + 1), null, '越界边界行应返回 null');
eq(T.edgeAt('v', T.GRID + 1, 0), null, '越界边界列应返回 null');
eq(T.edgeAt('h', 0.5, 0), null, '非整数边界索引应返回 null');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
