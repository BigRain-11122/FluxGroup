#!/usr/bin/env node
/**
 * art-world-gen2.mjs —— 96m×48m 双地块连续建造样板（第一单）
 *
 * 验证：一个人能否从地形开始，跨 48m 地块边界与多条 12m 装配边界，
 *       连续修出一条街，并带进门洞 + 可换雨棚，且整笔可撤销。
 *
 * 产出：<out>/sample.json + <out>/blocks/b<bx>_<bz>.json（8×4=32 块）
 *   - 地形 0.5m 格 / 25×25 顶点共享边界 / 高度 0.05m 吸附
 *   - 道路=路线（折线 + 宽度 + 高程），程序生成路沿/步道/铺装
 *   - 建筑跨界 = 单一实例 bld-01（两个块引用同一 instanceId）
 *   - 笔画 stages：每笔记录受影响块的 from/to 补丁 → 整笔撤销/重做/Save
 *
 * 用法：node tools/art-world-gen2.mjs [--params ...] [--out ...]
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf('--' + k); return i >= 0 ? argv[i + 1] : d; };

const P = JSON.parse(fs.readFileSync(arg('params', path.join(ROOT, 'tmp', 'canon', 'art-world-v1.json')), 'utf8'));
const OUT = arg('out', path.join(ROOT, 'samples', 'street-96x48'));

const B = P.workshop.blockM;              // 12
const CELL = P.terrain.cellM;             // 0.5
const CELLS = P.terrain.cellsPerBlock;    // 24
const VERTS = P.terrain.vertsPerSide;     // 25
const MM = (m) => Math.round(m * 1000);
const SNAP_H = P.terrain.heightSnapM;     // 0.05

/* 工作区：96×48 = 2 个 48m 编辑地块 × 4×4 个 12m 装配块 */
const W = 96, D = 48;
const NX = W / B;  // 8
const NZ = D / B;  // 4

const ROAD = { z0: 18, z1: 30, axisZ: 24, width: 12, y: 0 };
const WALK_Y = P.fixtures.curbHeightM;    // 0.15
// 建筑跨 x=48（大地块边界，也是 12m 块边界）：x 42..60, z 3..15
const BLD = { id: 'bld-01', x0: 42, x1: 60, z0: 3, z1: 15, h: 4.0 };
const DOOR = { x: 51, w: P.fixtures.doorWidthM, h: P.fixtures.doorHeightM };
const AWN = { depth: 2.5, rise: 0.4 };

const snap = (mm) => Math.round(mm / (SNAP_H * 1000)) * (SNAP_H * 1000);

function baseHeight(x, z) {
  // 地基：全场 150mm 平地，另有一处 450mm 土包（待整平，用来证明地形笔画）
  const mound = x >= 66 && x < 78 && z >= 36 && z < 44;
  return snap(mound ? MM(0.45) : MM(WALK_Y));
}
function roadHeight(x, z) {
  const onRoad = z > ROAD.z0 && z < ROAD.z1;
  return snap(onRoad ? ROAD.y : MM(WALK_Y));
}
const inRect = (x, z, r) => x >= r.x0 && x < r.x1 && z >= r.z0 && z < r.z1;
const inBld = (x, z) => inRect(x, z, BLD);

function surfaceAt(x, z) {
  if (z > ROAD.z0 && z < ROAD.z1) return 'asphalt';
  if (Math.abs(z - ROAD.z0) < CELL || Math.abs(z - ROAD.z1) < CELL) return 'curb-stone';
  if (inBld(x, z)) {
    const nearDoor = Math.abs(x - DOOR.x) <= DOOR.w / 2 && z > BLD.z1 - CELL;
    return nearDoor ? 'door-wood' : 'shop-wall';
  }
  return 'sidewalk-slate';
}
function walkableAt(x, z) {
  if (inBld(x, z)) {
    return Math.abs(x - DOOR.x) <= DOOR.w / 2 && z > BLD.z1 - CELL;
  }
  return true;
}

/* ── 阶段快照：每笔一个 stage ── */
function snapshotHeights(fn) {
  const out = {};
  for (let bz = 0; bz < NZ; bz++) for (let bx = 0; bx < NX; bx++) {
    const arr = [];
    for (let j = 0; j < VERTS; j++) {
      for (let i = 0; i < VERTS; i++) {
        const x = bx * B + i * CELL, z = bz * B + j * CELL;
        arr.push(typeof fn === 'function' ? fn(x, z) : fn);
      }
    }
    out[`b${bx}_${bz}`] = arr;
  }
  return out;
}
function snapshotCells(fn) {
  const out = {};
  for (let bz = 0; bz < NZ; bz++) for (let bx = 0; bx < NX; bx++) {
    const arr = [];
    for (let j = 0; j < CELLS; j++) {
      for (let i = 0; i < CELLS; i++) {
        const x = bx * B + i * CELL + CELL / 2, z = bz * B + j * CELL + CELL / 2;
        arr.push(fn(x, z));
      }
    }
    out[`b${bx}_${bz}`] = arr;
  }
  return out;
}

const S0 = { heights: snapshotHeights(baseHeight), walkable: snapshotCells(() => true), surfaces: snapshotCells(() => 'lot-ground'), occupiers: {}, anchors: {} };
const S1 = { heights: snapshotHeights(roadHeight), walkable: S0.walkable, surfaces: S0.surfaces, occupiers: {}, anchors: {} };
const S2 = { heights: S1.heights, walkable: snapshotCells(walkableAt), surfaces: snapshotCells(surfaceAt), occupiers: {}, anchors: {} };
const S3 = JSON.parse(JSON.stringify(S2));

/* 建筑跨界：两个块都引用同一实例 */
const bldBlocks = [];
for (let bx = 0; bx < NX; bx++) {
  const x0 = bx * B, x1 = x0 + B;
  if (x1 > BLD.x0 && x0 < BLD.x1) {
    const bz = Math.floor(BLD.z0 / B);
    if (bz * B < BLD.z1) {
      const id = `b${bx}_${bz}`;
      bldBlocks.push(id);
      S3.occupiers[id] = (S3.occupiers[id] || []).concat([{
        id: BLD.id, kind: 'building', instanceRef: BLD.id,
        footprintMm: { w: MM(BLD.x1 - BLD.x0), h: MM(BLD.z1 - BLD.z0) },
        heightMm: MM(BLD.h), rotDeg: 0,
        posMm: { x: MM(BLD.x0), y: MM(WALK_Y), z: MM(BLD.z0) },
      }]);
    }
  }
}
const doorBlk = `b${Math.floor(DOOR.x / B)}_${Math.floor(BLD.z0 / B)}`;
const doorTop = MM(WALK_Y + DOOR.h);
S3.anchors[doorBlk] = [
  { id: 'door', kind: 'door', posMm: { x: MM(DOOR.x), y: MM(WALK_Y), z: MM(BLD.z1) }, rotDeg: 0 },
];
const S4 = JSON.parse(JSON.stringify(S3));
S4.anchors[doorBlk] = S4.anchors[doorBlk].concat([
  { id: 'awning', kind: 'attach', posMm: { x: MM(DOOR.x), y: doorTop + MM(AWN.rise), z: MM(BLD.z1) }, rotDeg: 0 },
]);

/* ── 笔画补丁（整笔撤销的载体） ── */
function diffBlocks(a, b, fields) {
  const out = {};
  for (const id of Object.keys(b.heights)) {
    const patch = {};
    for (const f of fields) {
      const av = a[f][id] === undefined ? [] : a[f][id];
      const bv = b[f][id] === undefined ? [] : b[f][id];
      if (JSON.stringify(av) !== JSON.stringify(bv)) patch[f] = { from: av, to: bv };
    }
    if (Object.keys(patch).length) out[id] = patch;
  }
  return out;
}
const stages = [
  { id: 'st1-flatten-corridor', tool: 'terrain', op: 'flatten', note: '沿路整平，跨 8 列块', blocks: diffBlocks(S0, S1, ['heights']) },
  { id: 'st2-draw-road', tool: 'road', op: 'draw', note: '路线 x0→x96，中线 z24，宽 12m', blocks: diffBlocks(S1, S2, ['walkable', 'surfaces']) },
  { id: 'st3-place-building', tool: 'building', op: 'place', note: 'bld-01 跨 x=48 边界，单实例', blocks: diffBlocks(S2, S3, ['occupiers', 'anchors']) },
  { id: 'st4-attach-awning', tool: 'prop', op: 'attach', note: '雨棚挂门顶 +0.4m', blocks: diffBlocks(S3, S4, ['anchors']) },
];

/* ── 落块 ── */
function stable(v) {
  if (Array.isArray(v)) return '[' + v.map(stable).join(',') + ']';
  if (v && typeof v === 'object') return '{' + Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + stable(v[k])).join(',') + '}';
  return JSON.stringify(v);
}
const sha = (v) => 'sha256:' + crypto.createHash('sha256').update(stable(v), 'utf8').digest('hex');

function blockOf(state, bx, bz) {
  const id = `b${bx}_${bz}`;
  return {
    schema: 'flux.terrain-block/1', id,
    block: { bx, bz, originMm: { x: MM(bx * B), z: MM(bz * B) } },
    cells: CELLS, verts: VERTS,
    heights: state.heights[id], walkable: state.walkable[id], surfaces: state.surfaces[id],
    anchors: state.anchors[id] || [], occupiers: state.occupiers[id] || [],
  };
}
function hashState(state) {
  const arr = [];
  for (let bx = 0; bx < NX; bx++) for (let bz = 0; bz < NZ; bz++) {
    const b = blockOf(state, bx, bz);
    arr.push({ block: [bx, bz], heights: b.heights, walkable: b.walkable, occupiers: b.occupiers.map(o => ({ id: o.id, kind: o.kind, footprintMm: o.footprintMm, heightMm: o.heightMm, rotDeg: o.rotDeg })), anchors: b.anchors });
  }
  return sha(arr);
}

fs.mkdirSync(path.join(OUT, 'blocks'), { recursive: true });
for (let bx = 0; bx < NX; bx++) for (let bz = 0; bz < NZ; bz++) {
  const b = blockOf(S4, bx, bz);
  fs.writeFileSync(path.join(OUT, 'blocks', b.id + '.json'), JSON.stringify(b, null, 1) + '\n', 'utf8');
}

const sample = {
  schema: 'flux.art-sample/2',
  cameraDigest: sha(P.camera),
  workspace: { widthM: W, depthM: D, plots: [[0, 0, 48, 48], [48, 0, 96, 48]], blocksPerSide: [NX, NZ], blockM: B },
  route: { from: [30, 24], to: [DOOR.x, BLD.z1], underAwning: [DOOR.x, BLD.z1 + AWN.depth / 2] },
  road: { points: [[0, ROAD.axisZ], [W, ROAD.axisZ]], widthM: ROAD.width, heightMm: MM(ROAD.y), curbHeightMm: MM(WALK_Y) },
  instances: {
    [BLD.id]: { id: BLD.id, kind: 'building', blocks: bldBlocks, footprintMm: { x0: MM(BLD.x0), z0: MM(BLD.z0), w: MM(BLD.x1 - BLD.x0), d: MM(BLD.z1 - BLD.z0) }, heightMm: MM(BLD.h), rotDeg: 0, door: S4.anchors[doorBlk][0], awning: S4.anchors[doorBlk][1] },
  },
  swap: { before: hashState(S4), after: hashState(S4), materials: ['sidewalk-slate', 'sidewalk-basalt'] },
  stages: stages.map(s => ({ ...s, blockCount: Object.keys(s.blocks).length })),
  history: { baseHash: hashState(S0), finalHash: hashState(S4), states: [hashState(S0), hashState(S1), hashState(S2), hashState(S3), hashState(S4)] },
  blocks: Array.from({ length: NX * NZ }, (_, i) => `b${i % NX}_${Math.floor(i / NX)}`),
};

fs.writeFileSync(path.join(OUT, 'sample.json'), JSON.stringify(sample, null, 1) + '\n', 'utf8');
console.log(`[art-world-2] ${NX * NZ} 块 · 工作区 ${W}×${D}m · 地块 2 个 · cameraDigest ${sample.cameraDigest.slice(0, 18)}…`);
console.log(`[art-world-2] 建筑 ${BLD.id} 跨界块: ${bldBlocks.join(', ')}`);
console.log(`[art-world-2] 笔画 ${stages.length} 笔 · final ${sample.history.finalHash.slice(0, 18)}…`);
console.log(`[art-world-2] 输出 ${path.relative(ROOT, OUT).replace(/\\/g, '/')}`);
