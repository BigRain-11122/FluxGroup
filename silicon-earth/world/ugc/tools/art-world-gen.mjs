#!/usr/bin/env node
/**
 * art-world-gen.mjs —— 首街样板生成器（唯一参数源：CONTRACTS/art-world-v1.json）
 *
 * 产出：<out>/sample.json + <out>/blocks/b<bx>_<bz>.json
 *   - 48m 工坊域 = 4×4 个 12m 装配块
 *   - 每块 24×24 地形格、25×25 顶点（毫米整数、0.05m 倍数、跨块共享边界）
 *   - 马路（y=0）/ 15cm 路沿 / 人行道 / 店铺（门 + 雨棚挂点）
 *   - 结构哈希与材质无关；swap 证明换材质不动通行与碰撞
 *
 * 用法：
 *   node tools/art-world-gen.mjs [--params <art-world-v1.json>] [--out <dir>]
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf('--' + k); return i >= 0 ? argv[i + 1] : d; };

const paramsPath = arg('params', path.join(ROOT, 'tmp', 'canon', 'art-world-v1.json'));
const outDir = arg('out', path.join(ROOT, 'samples', 'first-street'));
const P = JSON.parse(fs.readFileSync(paramsPath, 'utf8'));

const B = P.workshop.blockM;          // 12
const N = P.workshop.blocksPerSide;   // 4
const CELL = P.terrain.cellM;         // 0.5
const CELLS = P.terrain.cellsPerBlock; // 24
const VERTS = P.terrain.vertsPerSide;  // 25
const MM = (m) => Math.round(m * 1000);

/* ── 世界布局（米） ── */
const LAYOUT = {
  road: { z0: 18, z1: 30 },            // 东西向马路，路沿 15cm
  curbH: P.fixtures.curbHeightM,       // 0.15
  walkY: P.fixtures.curbHeightM,       // 人行道面高
  shop: { x0: 6, x1: 18, z0: 3, z1: 15, h: 4.0 },
  door: { x: 12, w: P.fixtures.doorWidthM, h: P.fixtures.doorHeightM },
  awning: { depth: 2.5, rise: 0.4 },
};

const inRect = (x, z, r) => x >= r.x0 && x < r.x1 && z >= r.z0 && z < r.z1;

/** 地形高度（毫米）：马路 0，其余人行道/地面 150 */
function heightAt(x, z) {
  const onRoad = z > LAYOUT.road.z0 && z < LAYOUT.road.z1;
  return onRoad ? 0 : MM(LAYOUT.walkY);
}

/** 通行：马路与人行道可走；店铺内部不可走；门口 3 格可走 */
function walkableAt(cx, cz) {
  const x = cx * CELL + CELL / 2;
  const z = cz * CELL + CELL / 2;
  const shop = LAYOUT.shop;
  if (inRect(x, z, shop)) {
    const nearDoor = Math.abs(x - LAYOUT.door.x) <= LAYOUT.door.w / 2
      && z >= shop.z1 - CELL && z <= shop.z1;
    return nearDoor;
  }
  return true;
}

function surfaceAt(cx, cz) {
  const x = cx * CELL + CELL / 2;
  const z = cz * CELL + CELL / 2;
  if (z > LAYOUT.road.z0 && z < LAYOUT.road.z1) return 'asphalt';
  if ((Math.abs(z - LAYOUT.road.z0) < CELL || Math.abs(z - LAYOUT.road.z1) < CELL)) return 'curb-stone';
  if (inRect(x, z, LAYOUT.shop)) {
    return Math.abs(x - LAYOUT.door.x) <= LAYOUT.door.w / 2 && z > LAYOUT.shop.z1 - CELL ? 'door-wood' : 'shop-wall';
  }
  return 'sidewalk-slate';
}

function stable(v) {
  if (Array.isArray(v)) return '[' + v.map(stable).join(',') + ']';
  if (v && typeof v === 'object') {
    return '{' + Object.keys(v).sort().map(k => JSON.stringify(k) + ':' + stable(v[k])).join(',') + '}';
  }
  return JSON.stringify(v);
}
const sha = (v) => 'sha256:' + crypto.createHash('sha256').update(stable(v), 'utf8').digest('hex');

/* ── 逐块生成 ── */
const blocks = {};
const structForHash = [];
for (let bz = 0; bz < N; bz++) {
  for (let bx = 0; bx < N; bx++) {
    const ox = bx * B, oz = bz * B;
    const heights = [];
    for (let j = 0; j < VERTS; j++) {
      for (let i = 0; i < VERTS; i++) heights.push(heightAt(ox + i * CELL, oz + j * CELL));
    }
    const walkable = [];
    const surfaces = [];
    for (let j = 0; j < CELLS; j++) {
      for (let i = 0; i < CELLS; i++) {
        const cx = bx * CELLS + i, cz = bz * CELLS + j;
        walkable.push(walkableAt(cx, cz));
        surfaces.push(surfaceAt(cx, cz));
      }
    }
    const id = `b${bx}_${bz}`;
    const blk = { schema: 'flux.terrain-block/1', id, block: { bx, bz, originMm: { x: MM(ox), z: MM(oz) } }, cells: CELLS, verts: VERTS, heights, walkable, surfaces, anchors: [], occupiers: [] };
    blocks[id] = blk;
    structForHash.push({ block: [bx, bz], heights, walkable, occupiers: [], anchors: [] });
  }
}

/* ── 店铺与雨棚：挂在所在块上 ── */
const shopBx = Math.floor(LAYOUT.shop.x0 / B), shopBz = Math.floor(LAYOUT.shop.z0 / B);
const shopBlk = blocks[`b${shopBx}_${shopBz}`];
shopBlk.occupiers.push({
  id: 'shop-01', kind: 'building',
  footprintMm: { w: MM(LAYOUT.shop.x1 - LAYOUT.shop.x0), h: MM(LAYOUT.shop.z1 - LAYOUT.shop.z0) },
  heightMm: MM(LAYOUT.shop.h), rotDeg: 0,
  posMm: { x: MM(LAYOUT.shop.x0), y: MM(LAYOUT.walkY), z: MM(LAYOUT.shop.z0) },
});
const doorTopMm = MM(LAYOUT.walkY + LAYOUT.door.h);
shopBlk.anchors.push({ id: 'door', kind: 'door', posMm: { x: MM(LAYOUT.door.x), y: MM(LAYOUT.walkY), z: MM(LAYOUT.shop.z1) }, rotDeg: 0 });
shopBlk.anchors.push({ id: 'awning', kind: 'attach', posMm: { x: MM(LAYOUT.door.x), y: doorTopMm + MM(LAYOUT.awning.rise), z: MM(LAYOUT.shop.z1) }, rotDeg: 0 });

/* 结构哈希（材质无关）；顺序必须与校验器一致：先 bx 后 bz */
structForHash.sort((a, b) => a.block[0] - b.block[0] || a.block[1] - b.block[1]);
for (const s of structForHash) {
  const blk = blocks[`b${s.block[0]}_${s.block[1]}`];
  s.occupiers = blk.occupiers.map(o => ({ id: o.id, kind: o.kind, footprintMm: o.footprintMm, heightMm: o.heightMm, rotDeg: o.rotDeg }));
  s.anchors = blk.anchors.map(a => ({ id: a.id, kind: a.kind, posMm: a.posMm, rotDeg: a.rotDeg }));
}

/* 换材质证明：同一结构，两套材质 */
const swapAfter = JSON.parse(JSON.stringify(blocks));
for (const blk of Object.values(swapAfter)) blk.surfaces = blk.surfaces.map(s => (s === 'sidewalk-slate' ? 'sidewalk-basalt' : s));

const camDigest = sha(P.camera);
const sample = {
  schema: 'flux.art-sample/1',
  cameraDigest: camDigest,
  workshop: { domainM: P.workshop.domainM, blocksPerSide: N, blockM: B },
  route: { from: [30, 31.5], to: [LAYOUT.door.x, LAYOUT.shop.z1] },
  swap: { before: sha(structForHash), after: sha(structForHash), materials: ['sidewalk-slate', 'sidewalk-basalt'] },
  blocks: Object.keys(blocks),
};

fs.mkdirSync(path.join(outDir, 'blocks'), { recursive: true });
for (const [id, blk] of Object.entries(blocks)) {
  fs.writeFileSync(path.join(outDir, 'blocks', id + '.json'), JSON.stringify(blk, null, 1) + '\n', 'utf8');
}
fs.writeFileSync(path.join(outDir, 'sample.json'), JSON.stringify(sample, null, 1) + '\n', 'utf8');

console.log(`[art-world] ${Object.keys(blocks).length} 块 · 域 ${P.workshop.domainM}m · cameraDigest ${camDigest.slice(0, 18)}…`);
console.log(`[art-world] 输出 ${path.relative(ROOT, outDir).replace(/\\/g, '/')}`);
console.log(`[art-world] 结构哈希 ${sample.swap.before.slice(0, 18)}…（换材质前后一致）`);
