#!/usr/bin/env node
/**
 * M37 体素资产 / 图集单测（L1 unit）
 *
 * 覆盖：
 *  1. 注册表 art：8 件齐全、与体素包围盒推导逐件相等、不越占格
 *  2. 图集几何：schema / 格位 / 边界 / 与生成器同源
 *  3. 双向一致：图集 id ↔ 体素表 id ↔ 注册表 tiles/footprint/anchor
 *  4. 渲染器接线：消费 voxel-models、按 id 出件、PPU 与底面锚点
 *  5. 零删除：既有资产 / 字段 / plot schema 不回退
 *
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 * 注意：只读注册表与 atlas.json，不触发任何出图副作用。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  MODELS, PPU, VOXEL_M, PX_PER_M,
  box, ring, buildAll, boundsOf, artOf, artTable, atlasLayout, atlasManifest,
} from '../../tools/voxel-models.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');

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
function deepEq(actual, expected, msg) {
  const a = JSON.stringify(actual), b = JSON.stringify(expected);
  if (a === b) pass++;
  else failures.push(`${msg}（实际 ${a}，期望 ${b}）`);
}
function readJson(file) {
  return JSON.parse(fs.readFileSync(path.join(ROOT, file), 'utf8'));
}

const REGISTRY = readJson('assets.registry.json');
const SCHEMA = readJson('plot.schema.json');
const ATLAS = readJson('assets/voxel/atlas.json');
const BASELINE = readJson('test/contract-baseline.json');

const BUILT = buildAll();
const ART = artTable();
const byId = Object.fromEntries(REGISTRY.assets.map(a => [a.id, a]));

/* 注册表 art 的期望值（体素包围盒推导，手拍值一律不算） */
const EXPECTED = {
  'plaza-01': { w: 192, h: 186, anchor: 'bottom-center' },
  'res-01': { w: 128, h: 204, anchor: 'bottom-center' },
  'shop-01': { w: 128, h: 213, anchor: 'bottom-center' },
  'tower-01': { w: 128, h: 330, anchor: 'bottom-center' },
  'tree-01': { w: 64, h: 125, anchor: 'bottom-center' },
  'lamp-01': { w: 64, h: 89, anchor: 'bottom-center' },
  'bench-01': { w: 64, h: 62, anchor: 'bottom-center' },
  'sign-01': { w: 64, h: 67, anchor: 'bottom-center' },
};
/* 体素包围盒（格数）：改形状必须同时改这里与 EXPECTED */
const SHAPES = {
  'res-01': [8, 11, 8],
  'shop-01': [8, 9, 10],
  'tree-01': [4, 8, 4],
  'tower-01': [8, 25, 8],
  'lamp-01': [2, 7, 2],
  'bench-01': [6, 4, 2],
  'sign-01': [3, 6, 1],
  'plaza-01': [12, 3, 12],
};

/* ── 组 1：体素原语与注册表 art ─────────────────── */
eq(MODELS.length, 8, '体素表 8 件');
eq(BUILT.length, 8, 'buildAll 出 8 件');
eq(BASELINE.assetIds.length >= 8, true, '契约基线至少 8 件资产');
eq(PPU, 64, 'pixelsPerUnit = 64');
eq(VOXEL_M, 0.5, '体素边长 0.5m');
eq(PX_PER_M, 32, '出图密度 32px/m');

const prim = new Map();
box(prim, 0, 0, 0, 2, 3, 4, [1, 2, 3]);
eq(prim.size, 24, 'box 原语写入 24 个体素');
const rim = new Map();
ring(rim, 0, 0, 0, 3, 1, 3, [1, 2, 3]);
eq(rim.size, 8, 'ring 只写外圈 8 个体素');

for (const m of BUILT) {
  const a = byId[m.id];
  ok(!!a, m.id + ' 已在资产注册表登记');
  if (!a) continue;
  ok(!!a.art, m.id + ' 有 art');
  if (!a.art) continue;
  eq(Number.isInteger(a.art.w) && a.art.w > 0, true, m.id + ' art.w 为正整数');
  eq(Number.isInteger(a.art.h) && a.art.h > 0, true, m.id + ' art.h 为正整数');
  eq(a.art.anchor, 'bottom-center', m.id + ' 锚点为 bottom-center');
  deepEq(a.art, EXPECTED[m.id], m.id + ' art 与期望值一致');
  deepEq(a.art, artOf(m.model, m.tiles), m.id + ' art 与包围盒推导一致');
  deepEq(ART[m.id], a.art, m.id + ' artTable 与注册表一致');
  ok(a.art.w <= m.tiles[0] * PPU, m.id + ' art.w 不越占格宽');
  ok(a.art.w <= 512 && a.art.h <= 512, m.id + ' art 不超单格 512');

  const b = boundsOf(m.model);
  const shape = SHAPES[m.id];
  eq(b.voxels.x1 - b.voxels.x0 + 1, shape[0], m.id + ' 包围盒宽 = ' + shape[0]);
  eq(b.voxels.y1 - b.voxels.y0 + 1, shape[1], m.id + ' 包围盒高 = ' + shape[1]);
  eq(b.voxels.z1 - b.voxels.z0 + 1, shape[2], m.id + ' 包围盒深 = ' + shape[2]);
  eq(b.w, shape[0] * VOXEL_M, m.id + ' 米制宽');
  eq(b.h, shape[1] * VOXEL_M, m.id + ' 米制高');
  eq(b.d, shape[2] * VOXEL_M, m.id + ' 米制深');
}

const artCount = REGISTRY.assets.filter(a => a.art).length;
eq(artCount, 8, '带 art 的资产恰为 8 件');
ok(artCount >= 8, '带 art 的资产 ≥8 件');
ok(!JSON.stringify(SCHEMA).includes('"art"'), 'art 未混入 plot schema');

/* ── 组 2：图集几何 ─────────────────────────────── */
eq(ATLAS.schema, 'flux.atlas/1', '图集 schema');
eq(ATLAS.cell, 512, '图集单格 512');
eq(ATLAS.width, 2048, '图集宽 2048');
eq(ATLAS.height, 1024, '图集高 1024');
eq(ATLAS.width % ATLAS.cell, 0, '图集宽按格对齐');
eq(ATLAS.height % ATLAS.cell, 0, '图集高按格对齐');
ok(ATLAS.width <= 2048 && ATLAS.height <= 2048, '图集不超 2048 上限');
ok(ATLAS.items.length >= 8, '图集覆盖 ≥8 件');
deepEq(ATLAS, atlasManifest(MODELS, 512), 'atlas.json 与生成器同源');

const cells = new Set();
const ids = new Set();
for (const it of ATLAS.items) {
  eq(it.w, ATLAS.cell, it.id + ' 格宽 = cell');
  eq(it.h, ATLAS.cell, it.id + ' 格高 = cell');
  eq(it.x % ATLAS.cell, 0, it.id + ' x 落在格位原点');
  eq(it.y % ATLAS.cell, 0, it.id + ' y 落在格位原点');
  ok(it.x >= 0 && it.x + it.w <= ATLAS.width, it.id + ' 横向不越画布');
  ok(it.y >= 0 && it.y + it.h <= ATLAS.height, it.id + ' 纵向不越画布');
  eq(it.ox, ATLAS.cell / 2, it.id + ' ox = 格宽/2（底面中心）');
  eq(it.oy, ATLAS.cell, it.id + ' oy = 格高（底面中心）');
  const key = it.x + ',' + it.y;
  ok(!cells.has(key), it.id + ' 格位不重叠');
  cells.add(key);
  ok(!ids.has(it.id), it.id + ' id 不重复');
  ids.add(it.id);
}

const layout8 = atlasLayout(8, 512);
eq(layout8.cols, 4, '8 件排 4 列');
eq(layout8.rows, 2, '8 件排 2 行');
eq(layout8.width, 2048, '8 件图集宽');
eq(layout8.height, 1024, '8 件图集高');
eq(atlasLayout(4, 512).cols, 4, '4 件满 4 列');
eq(atlasLayout(5, 512).rows, 2, '5 件涨到 2 行');
eq(atlasLayout(9, 512).rows, 3, '9 件涨到 3 行');
eq(atlasLayout(3, 512).cols, 3, '不足 4 件按件数排');

/* ── 组 3：双向一致 ─────────────────────────────── */
const atlasIds = ATLAS.items.map(i => i.id).sort();
const modelIds = MODELS.map(m => m.id).sort();
deepEq(atlasIds, modelIds, '图集 id 与体素表双向一致');
deepEq(Object.keys(ART).sort(), modelIds, 'artTable id 与体素表一致');

for (const it of ATLAS.items) {
  const a = byId[it.id];
  ok(!!a, it.id + ' 图集条目有注册表资产');
  if (!a) continue;
  deepEq(it.tiles, a.tiles, it.id + ' 图集占格 = 注册表占格');
  deepEq(it.footprint, [a.tiles[0] * 2, a.tiles[1] * 2], it.id + ' footprint = tiles × 2m');
  eq(it.anchor, a.art.anchor, it.id + ' 图集锚点 = 注册表锚点');
}
eq(ATLAS.pixelsPerUnit, PPU, '图集 PPU 与体素表一致');

/* ── 组 4：渲染器接线 ───────────────────────────── */
const SRC = fs.readFileSync(path.join(ROOT, 'tools', 'render-voxel.mjs'), 'utf8');
ok(SRC.includes("from './voxel-models.mjs'"), '渲染器 import 体素表');
ok(SRC.includes('buildAll'), '渲染器用 buildAll 构造模型');
ok(SRC.includes('atlasManifest'), '渲染器用 atlasManifest 写 atlas.json');
ok(SRC.includes('atlasLayout'), '渲染器用 atlasLayout 排布');
ok(SRC.includes("id + '.png'"), '逐件 PNG 按资产 id 命名');
ok(SRC.includes('spritePixelsToUnits: 64'), 'meta 写 PPU 64');
ok(SRC.includes('spritePivot: {x: 0.5, y: 0}'), 'meta 写底面枢轴');
ok(SRC.includes('0.94'), '取景把底面压到 94% 高度线');
ok(SRC.includes("writeFileSync(path.join(dir, 'atlas.json')"), '渲染器落盘 atlas.json');
ok(!/function house\b/.test(SRC), '不再内联旧 house 模型');
ok(SRC.includes('Math.min(4'), '联系表 4 列封顶');

/* ── 组 5：零删除 / 契约不回退 ──────────────────── */
eq(REGISTRY.schema, 'flux.assets/1', '注册表 schema 未变');
const registryIds = new Set(REGISTRY.assets.map(a => a.id));
const missing = (BASELINE.assetIds || []).filter(id => !registryIds.has(id));
eq(missing.length, 0, '既有资产 id 一个未删');
ok(REGISTRY.assets.length >= (BASELINE.assetIds || []).length, '资产注册表只增不减');
for (const a of REGISTRY.assets) {
  for (const k of ['id', 'name', 'kind', 'tiles', 'tris', 'license', 'source']) {
    ok(Object.prototype.hasOwnProperty.call(a, k), a.id + ' 保留字段 ' + k);
  }
}
eq(SCHEMA.$id, 'https://flux.world/schemas/flux.plot/1', 'plot schema $id 未变');
eq(SCHEMA.additionalProperties, false, 'plot schema 仍拒绝未知字段');
eq((SCHEMA.required || []).length, 10, 'plot schema 必填项仍为 10');
eq(SCHEMA.properties.size.properties.w.const, 64, '地块尺寸仍为 64');
ok(!('assets' in SCHEMA), '资产注册表未混入 plot schema');
eq(Object.prototype.hasOwnProperty.call(SCHEMA, 'art'), false, 'plot schema 顶层无 art');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
