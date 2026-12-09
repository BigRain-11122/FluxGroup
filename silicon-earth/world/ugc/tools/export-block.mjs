/**
 * 单件导出器：把一个体素模型导成"可进团结"的块包
 *   node tools/export-block.mjs --id bld-repair-01 --out assets/blocks --size 384
 *
 * 产物（一个目录）：
 *   <id>.png        精灵（本例 384px = 4m × 96px/m）
 *   <id>.png.meta   团结贴图导入设置（PPU 96 = 96px/m × 1m 单位）
 *   block.json      flux.block/1 契约：unit / footprint / facing / sockets / occupancy / solid / rotations / weight
 *   atlas.json      单件图集清单（含 facing/edges/unit 三字段，供拼装器直接消费）
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { drawModel, encodePNG } from './voxel-render.mjs';

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i >= 0 ? process.argv[i + 1] : d; };
const ID = arg('id', 'bld-repair-01');
const OUT = path.resolve(arg('out', 'assets/blocks'));
const SIZE = Number(arg('size', '1152')); // 12m 块 @96px/m = 1152px
const PX_PER_M = 96;                 // D18 定版密度
const VOXEL_M = 0.5;                 // 本模型的 mass 体素档（0.5m）；结构格 0.25m 由 block.schema 约束
const TILE_M = 12;

const C = {
  wall: [222, 214, 200], wall2: [198, 189, 174], wall3: [170, 162, 148],
  roof: [116, 126, 136], roof2: [96, 106, 116], metal: [146, 152, 160],
  glass: [122, 172, 182], glow: [122, 226, 220], wood: [164, 132, 96], green: [120, 154, 120],
};
const box = (m, x0, y0, z0, w, h, d, col) => {
  for (let x = x0; x < x0 + w; x++) for (let y = y0; y < y0 + h; y++) for (let z = z0; z < z0 + d; z++)
    m.set(`${x},${y},${z}`, col);
};

/* 维修店 v3（定版候选）：双层 + 坡顶 + 侧门 + 檐外货箱 */
function repairV3() {
  const m = new Map();
  box(m, 0, 0, 0, 8, 10, 8, C.wall);
  box(m, 0, 0, 0, 8, 1, 8, C.wall2);
  for (let i = 0; i < 4; i++) { const w = 8 - i * 2; if (w < 2) break; box(m, i, 10 + i * 2, 0, w, 2, 8, C.roof2); }
  box(m, 0, 4, 0, 8, 1, 8, C.wall3);
  box(m, 1, 0, 7, 3, 3, 1, C.metal);        // 卷帘（临街 +z）
  box(m, 6, 0, 7, 2, 3, 1, C.wood);         // 侧门
  box(m, 1, 6, 7, 2, 1, 1, C.glass);
  box(m, 4, 6, 7, 3, 1, 1, C.glass);
  box(m, 0, 0, 6, 2, 1, 2, C.wood);         // 门口货箱（收进 4×4 占地内）
  box(m, 2, 0, 6, 1, 1, 1, C.green);
  return m;
}

const model = repairV3();

/* ── 占位/碰撞掩码（按模型自身 0.5m 分辨率） ── */
const cells = new Map();   // "x,z" -> { occ:boolean, solid:boolean, maxY:number }
for (const key of model.keys()) {
  const [x, y, z] = key.split(',').map(Number);
  const k = `${x},${z}`;
  const c = cells.get(k) || { occ: false, solid: false, maxY: -1 };
  c.occ = true;
  c.maxY = Math.max(c.maxY, y);
  // 屋顶/货箱不算实体碰撞：只有"从地面起连续"的柱才算 solid
  cells.set(k, c);
}
for (const [k, c] of cells) {
  const [x, z] = k.split(',').map(Number);
  // 从 y=0 起连续有体素 → solid
  let y = 0; while (model.has(`${x},${y},${z}`)) y++;
  c.solid = y > 0;
  c.heightM = y * VOXEL_M;
}
const xs = [...cells.keys()].map(k => +k.split(',')[0]);
const zs = [...cells.keys()].map(k => +k.split(',')[1]);
const minX = Math.min(...xs), maxX = Math.max(...xs), minZ = Math.min(...zs), maxZ = Math.max(...zs);
const wCells = maxX - minX + 1, dCells = maxZ - minZ + 1;

const mask = (pick) => {
  let bits = '';
  for (let z = minZ; z <= maxZ; z++) for (let x = minX; x <= maxX; x++) {
    const c = cells.get(`${x},${z}`);
    bits += (c && pick(c)) ? '1' : '0';
  }
  // 转 hex（4 bit 一组）
  let hex = '';
  for (let i = 0; i < bits.length; i += 4) hex += parseInt(bits.slice(i, i + 4).padEnd(4, '0'), 2).toString(16);
  return hex;
};

/* ── 出图 ── */
const { px } = drawModel(model, SIZE, SIZE, { pitch: 55, yaw: 25, bottom: 0.94, name: ID });
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(path.join(OUT, ID + '.png'), encodePNG(px, SIZE, SIZE));

const guid = crypto.createHash('sha1').update('flux.block/' + ID).digest('hex').slice(0, 32);
const meta = [
  'fileFormatVersion: 2',
  'guid: ' + guid,
  'TextureImporter:',
  '  internalIDToNameTable: []',
  '  serializedVersion: 12',
  '  mipmaps:',
  '    mipMapMode: 0',
  '    enableMipMap: 1',
  '    sRGBTexture: 1',
  '  textureFormat: -1',
  '  maxTextureSize: 4096',
  '  textureSettings:',
  '    serializedVersion: 2',
  '    filterMode: 2',
  '    aniso: 1',
  '    wrapU: 1',
  '    wrapV: 1',
  '  nPOTScale: 0',
  '  spriteMode: 1',
  '  spriteExtrude: 1',
  '  spriteMeshType: 1',
  '  spritePixelsToUnits: 96',
  '  spriteBorder: {x: 0, y: 0, z: 0, w: 0}',
  '  spritePivot: {x: 0.5, y: 0}',
  '  alphaIsTransparency: 1',
  '  textureType: 8',
  '  textureShape: 1',
  ''
].join('\n');
fs.writeFileSync(path.join(OUT, ID + '.png.meta'), meta, 'utf8');

const block = {
  schema: 'flux.block/1',
  id: ID,
  version: 1,
  kind: 'building',
  unit: 'tile-meters',
  tileMeters: TILE_M,
  voxel: { structure: 0.25, detail: 0.125, mass: 0.5 },
  modelVoxelM: VOXEL_M,
  footprint: { cells: [wCells, dCells], meters: [wCells * VOXEL_M, dCells * VOXEL_M] },
  facing: 0,                                  // 0=+z 为正面（本模型门脸朝 +z）
  rotations: [0, 90, 180, 270],
  sockets: [
    { type: 'door', edge: 'S', offsetCells: 2, widthCells: 3, y0: 0, y1: 1.5 },
    { type: 'power', edge: 'N', offsetCells: 6, widthCells: 1, y0: 0.5, y1: 1 }
  ],
  occupancy: { cellM: VOXEL_M, width: wCells, depth: dCells, bits: mask(c => c.occ) },
  solid: { cellM: VOXEL_M, width: wCells, depth: dCells, bits: mask(c => c.solid) },
  weight: 1,
  zones: ['gaming'],
  palette: 'city-01@v1',
  render: { pixelsPerMeter: PX_PER_M, spritePixels: SIZE, ppu: PX_PER_M, pitch: 55, yaw: 25 },
  notes: 'PPU = px/m = 96（1 单位 = 1 米）；yaw25 仅投影；facing 0 = 门脸朝 +z；sockets 供拼装器互补校验'
};
fs.writeFileSync(path.join(OUT, ID + '.block.json'), JSON.stringify(block, null, 2) + '\n', 'utf8');

const atlas = {
  schema: 'flux.atlas/1',
  unit: 'world-meters',
  tileMeters: TILE_M,
  pixelsPerMeter: PX_PER_M,
  pixelsPerUnit: PX_PER_M,
  items: [{
    id: ID, x: 0, y: 0, w: SIZE, h: SIZE,
    ox: Math.floor(SIZE / 2), oy: SIZE,
    footprint: [wCells * VOXEL_M, dCells * VOXEL_M],
    facing: 0,
    edges: { N: 'wall', E: 'wall', S: 'door', W: 'wall' },
    anchor: 'bottom-center'
  }]
};
fs.writeFileSync(path.join(OUT, ID + '.atlas.json'), JSON.stringify(atlas, null, 2) + '\n', 'utf8');

console.log(`[block] ${ID} → ${OUT}`);
console.log(`[block] 精灵 ${SIZE}px = ${SIZE / PX_PER_M}m @${PX_PER_M}px/m；PPU ${PX_PER_M}`);
console.log(`[block] 占位 ${wCells}×${dCells} 格（${(wCells * VOXEL_M).toFixed(1)}×${(dCells * VOXEL_M).toFixed(1)}m）；facing=0；sockets=${block.sockets.length}`);
