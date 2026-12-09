/**
 * 体素资产模型表（M37）
 *
 * 约定：
 *  - 体素边长 0.5m（与渲染器 / demo 相机同一尺度）
 *  - 每件模型的 id 必须等于 assets.registry.json 里的资产 id（UGC-ASSET-SPEC-v1 §6）
 *  - 每件模型只提供几何（Map<"x,y,z", [r,g,b]>），投影 / 光栅 / 编码留在 tools/voxel-render.mjs
 *  - art 尺寸不手填：由体素包围盒现算（artOf），注册表与图集都从同一处推导
 *
 * 为什么单独成表：出图、注册表元数据、atlas.json 三处必须同源，落在同一个模块里才不会漂移。
 */

/** 资产模型的 mass 体素档（0.5m）；D18 结构格 0.25m/挂点 0.125m 属写入网格，由 block.schema 另约束。 */
export const VOXEL_M = 0.5;
/** 旧资产注册表/图集的 32px/m 口径。2026-12-05 群审判定：D18 定版是 96px/m/PPU96，
 *  但本文件产出的 assets.registry.json 与 atlas.json 是已落盘资产，必须与 test/unit/asset-atlas.mjs 自洽。
 *  在新基线重烘（群审 R5，待 CEO 裁决 D17/D18 口径）之前，这里保持旧值，不改者不能声称已定版。 */
export const PX_PER_M = 32;
export const PPU = 64;

/* ── 调色板（硅基都市：低饱和 + 一处冷色自发光） ── */
export const PALETTE = {
  wallA: [226, 220, 208], wallB: [206, 198, 184], wallC: [180, 172, 160],
  roofA: [122, 132, 142], roofB: [104, 114, 124],
  glass: [126, 176, 186], glow: [120, 226, 220],
  metal: [148, 154, 162], green: [122, 156, 122], soil: [166, 150, 128],
  dark: [70, 78, 88], white: [242, 240, 236],
};
const C = PALETTE;

/* ── 体素原语（map 在前，模型代码读起来与旧渲染器一致） ── */
export function box(m, x0, y0, z0, w, h, d, col) {
  for (let x = x0; x < x0 + w; x++)
    for (let y = y0; y < y0 + h; y++)
      for (let z = z0; z < z0 + d; z++) m.set(`${x},${y},${z}`, col);
}

export function ring(m, x0, y0, z0, w, h, d, col) {
  for (let x = x0; x < x0 + w; x++)
    for (let y = y0; y < y0 + h; y++)
      for (let z = z0; z < z0 + d; z++) {
        const edge = x === x0 || x === x0 + w - 1 || z === z0 || z === z0 + d - 1;
        if (edge) m.set(`${x},${y},${z}`, col);
      }
}

/* ── 8 件模型 ───────────────────────────────────────
   包围盒（体素）：res 8×11×8 · shop 8×9×10 · tree 4×8×4 · tower 8×25×8
   lamp 2×7×2 · bench 6×4×2 · sign 3×6×1 · plaza 12×3×12
   这些尺寸直接决定 art.h（见 artOf），改形状前先看注册表 art 断言。 */

// 街区住宅：两层墙体 + 内收坡顶（8×11×8）
export function res() {
  const m = new Map();
  ring(m, 0, 0, 0, 8, 8, 8, C.wallA);
  box(m, 0, 0, 0, 8, 1, 8, C.wallB);
  for (let i = 0; i < 3; i++) {
    const inset = i, w = 8 - i * 2;
    if (w < 2) break;
    box(m, inset, 8 + i, inset, w, 1, w, i % 2 ? C.roofB : C.roofA);
  }
  box(m, 3, 0, 0, 2, 3, 1, C.dark);            // 门
  box(m, 1, 2, 0, 2, 2, 1, C.glass);           // 一层窗
  box(m, 5, 2, 0, 2, 2, 1, C.glass);
  box(m, 2, 5, 0, 4, 1, 1, C.wallC);           // 二层腰线
  return m;
}

// 小商店：一层 + 平顶 + 雨棚 + 招牌（8×9×10，雨棚向 -z 挑出 2 格）
export function shop() {
  const m = new Map();
  ring(m, 0, 0, 0, 8, 8, 8, C.wallB);
  box(m, 0, 8, 0, 8, 1, 8, C.roofA);
  box(m, 0, 3, -2, 8, 1, 2, C.metal);          // 雨棚（挑出）
  box(m, 1, 0, 0, 6, 2, 1, C.glass);           // 橱窗
  box(m, 2, 5, 0, 4, 1, 1, C.glow);            // 招牌
  return m;
}

// 行道树：4×8×4（2×4×2 m），冠层收在 1×1 占格内
export function tree() {
  const m = new Map();
  box(m, 1, 0, 1, 2, 3, 2, C.soil);            // 树干
  box(m, 0, 3, 0, 4, 2, 4, C.green);           // 冠层下段
  box(m, 1, 5, 1, 2, 2, 2, C.green);           // 冠层中段
  box(m, 1, 7, 1, 2, 1, 2, C.green);           // 冠层顶
  return m;
}

// 塔楼：8×25×8 = 4×12.5×4 m，玻璃幕墙 + 顶部信号灯
export function tower() {
  const m = new Map();
  ring(m, 0, 0, 0, 8, 22, 8, C.glass);
  box(m, 0, 0, 0, 8, 2, 8, C.wallC);
  box(m, 0, 22, 0, 8, 2, 8, C.roofB);
  box(m, 3, 24, 3, 2, 1, 2, C.glow);
  for (let y = 3; y < 22; y += 3) box(m, 0, y, 0, 8, 1, 8, C.metal);  // 楼板线
  return m;
}

// 路灯：2×7×2，灯罩压顶、灯芯在罩下
export function lamp() {
  const m = new Map();
  box(m, 0, 0, 0, 2, 1, 2, C.dark);            // 基座
  box(m, 0, 1, 0, 1, 4, 1, C.metal);           // 灯杆
  box(m, 1, 5, 0, 1, 1, 2, C.glow);            // 灯芯
  box(m, 0, 6, 0, 2, 1, 2, C.metal);           // 灯罩
  return m;
}

// 长椅：6×4×2，座面 + 两条腿 + 靠背
export function bench() {
  const m = new Map();
  box(m, 0, 1, 0, 6, 1, 2, C.soil);            // 座面
  box(m, 0, 0, 0, 1, 1, 2, C.dark);            // 腿
  box(m, 5, 0, 0, 1, 1, 2, C.dark);
  box(m, 0, 2, 0, 6, 2, 1, C.wallC);           // 靠背
  return m;
}

// 招牌：3×6×1，只有灯带没有文字（不引入需审核的文案）
export function sign() {
  const m = new Map();
  box(m, 1, 0, 0, 1, 4, 1, C.metal);           // 立柱
  box(m, 0, 4, 0, 3, 2, 1, C.dark);            // 板面
  box(m, 0, 4, 0, 3, 1, 1, C.glow);            // 灯带
  return m;
}

// 广场：12×3×12，铺面 + 边石 + 中央冷色自发光水池
export function plaza() {
  const m = new Map();
  box(m, 0, 0, 0, 12, 1, 12, C.wallC);         // 铺面
  ring(m, 0, 1, 0, 12, 1, 12, C.wallB);        // 边石
  box(m, 5, 1, 5, 2, 1, 2, C.glass);           // 水面
  box(m, 5, 2, 5, 2, 1, 2, C.glow);            // 冷光
  return m;
}

/* ── 模型表：id 必须与资产注册表一致 ── */
export const MODELS = [
  { id: 'res-01', kind: 'building', tiles: [2, 2], build: res },
  { id: 'shop-01', kind: 'building', tiles: [2, 3], build: shop },
  { id: 'tree-01', kind: 'prop', tiles: [1, 1], build: tree },
  { id: 'tower-01', kind: 'building', tiles: [2, 2], build: tower },
  { id: 'lamp-01', kind: 'prop', tiles: [1, 1], build: lamp },
  { id: 'bench-01', kind: 'prop', tiles: [1, 1], build: bench },
  { id: 'sign-01', kind: 'prop', tiles: [1, 1], build: sign },
  { id: 'plaza-01', kind: 'surface', tiles: [3, 3], build: plaza },
];

/** 一次性构造全部模型（渲染入口用，避免逐件重复 build） */
export function buildAll() {
  return MODELS.map(m => ({ id: m.id, kind: m.kind, tiles: m.tiles, model: m.build() }));
}

/**
 * 体素包围盒 → 米制尺寸
 * @returns {{ w:number, h:number, d:number, voxels:{x0:number,x1:number,y0:number,y1:number,z0:number,z1:number} }}
 */
export function boundsOf(model) {
  let x0 = Infinity, x1 = -Infinity;
  let y0 = Infinity, y1 = -Infinity;
  let z0 = Infinity, z1 = -Infinity;
  for (const key of model.keys()) {
    const [x, y, z] = key.split(',').map(Number);
    if (x < x0) x0 = x; if (x > x1) x1 = x;
    if (y < y0) y0 = y; if (y > y1) y1 = y;
    if (z < z0) z0 = z; if (z > z1) z1 = z;
  }
  if (x0 === Infinity) return { w: 0, h: 0, d: 0, voxels: { x0: 0, x1: -1, y0: 0, y1: -1, z0: 0, z1: -1 } };
  return {
    w: (x1 - x0 + 1) * VOXEL_M,
    h: (y1 - y0 + 1) * VOXEL_M,
    d: (z1 - z0 + 1) * VOXEL_M,
    voxels: { x0, x1, y0, y1, z0, z1 },
  };
}

/**
 * 资产 art 元数据（唯一推导入口）
 *   w = 占格宽 × 64；h = (深 × 0.829 + 高 × 0.559) × 32（旧 56° 口径，待 R5 重烘）
 */
export function artOf(model, tiles) {
  const b = boundsOf(model);
  const w = tiles[0] * PPU;
  const h = Math.round((b.d * 0.829 + b.h * 0.559) * PX_PER_M);
  return { w, h, anchor: 'bottom-center' };
}

/** 注册表 art 期望值表：id → { w, h, anchor } */
export function artTable(models = MODELS) {
  const out = {};
  for (const m of models) out[m.id] = artOf(m.build(), m.tiles);
  return out;
}

/**
 * 图集排布：4 列封顶，行数随件数上涨（加模型只涨行，不改坐标公式）
 * @returns {{ cols:number, rows:number, cell:number, width:number, height:number }}
 */
export function atlasLayout(count, cell = 512, maxSize = 4096) {
  // 列数同时受"正方形倾向"和"单边 ≤ maxSize"约束：cell=1152 时最多 3 列（3456），
  // 否则会生成 4608 宽图集，Unity 的 maxTextureSize(4096) 会把它压回去 —— 4K 上直接变糊。
  const maxCols = Math.max(1, Math.floor(maxSize / cell));
  // 原规则「最多 4 列」保留；再按单边 ≤ maxSize 收口（cell=1152 时最多 3 列）
  const cols = Math.max(1, Math.min(4, count, maxCols));
  const rows = Math.max(1, Math.ceil(count / cols));
  return { cols, rows, cell, width: cols * cell, height: rows * cell };
}

/**
 * atlas.json 全量清单（生成器与单测的唯一来源）
 * @returns {{ schema:string, cell:number, width:number, height:number, pixelsPerUnit:number, note:string, items:Array }}
 */
export function atlasManifest(models = MODELS, cell = 512, pixelsPerUnit = PPU) {
  const layout = atlasLayout(models.length, cell);
  const items = models.map((m, i) => ({
    id: m.id,
    x: (i % layout.cols) * cell,
    y: Math.floor(i / layout.cols) * cell,
    w: cell,
    h: cell,
    ox: Math.floor(cell / 2),
    oy: cell,
    footprint: [m.tiles[0] * 2, m.tiles[1] * 2],
    tiles: [m.tiles[0], m.tiles[1]],
    anchor: 'bottom-center',
  }));
  return {
    schema: 'flux.atlas/1',
    cell,
    width: layout.width,
    height: layout.height,
    pixelsPerUnit,
    note: `spritePixelsToUnits=${pixelsPerUnit}（96 = 96px/m，4K 街区档 1.52× 过采样）`,
    items,
  };
}
