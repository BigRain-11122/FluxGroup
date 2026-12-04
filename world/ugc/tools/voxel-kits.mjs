/**
 * 体素套件 v1：0.25m 体素的参数化高细节资产（几何真相；颜色与自发光只是材质属性）
 *   每个体素的值是材质键；调色板 PALETTE 与自发光集 EMISSIVE 见下（渲染器按它们出通道）。
 *   风格锚：干净的风格化体素（混凝土灰 / 暖米色 / 深板岩 / 青绿点缀），中性光（不带时刻色）。
 *   扩展方式：加一个 build 函数 → 登记进 buildKits()；参数化即可批量出变体（尺寸 / 门窗 / 配色 / 亮灯）。
 */
export const VOXEL_M = 0.25;

export const PALETTE = {
  wall: [212, 198, 174], wallDark: [188, 172, 148], trim: [236, 230, 216],
  stone: [166, 164, 156], stoneDark: [138, 136, 130],
  roof: [74, 86, 104], roofAlt: [86, 99, 118], roofDark: [60, 70, 86],
  teal: [40, 170, 162], tealDark: [30, 136, 130],
  wood: [152, 106, 64], woodDark: [118, 80, 48],
  metal: [128, 134, 142], metalDark: [100, 106, 114],
  brick: [170, 98, 76], glass: [150, 206, 216], glassLit: [255, 214, 140],
  sign: [64, 224, 210], lamp: [255, 228, 160],
  leaf: [96, 160, 100], leafDark: [72, 132, 80], trunk: [112, 82, 56],
};
export const EMISSIVE = new Set(['glassLit', 'sign', 'lamp']);

const key = (x, y, z) => `${x},${y},${z}`;
export function box(m, x0, y0, z0, w, h, d, mat) {
  for (let x = x0; x < x0 + w; x++) for (let y = y0; y < y0 + h; y++) for (let z = z0; z < z0 + d; z++) m.set(key(x, y, z), mat);
}
function sphere(m, cx, cy, cz, r, mat, matLow) {
  for (let x = -r; x <= r; x++) for (let y = -r; y <= r; y++) for (let z = -r; z <= r; z++) {
    if (x * x + y * y + z * z > r * r) continue;
    if ((x + y * 2 + z) % 7 === 0 && r > 3) continue;            // 留零星空隙，树冠不呆板
    m.set(key(cx + x, cy + y, cz + z), y < 0 && matLow ? matLow : mat);
  }
}

/** 两层维修店：占地 8m×8m（32 体素），正面朝南；lit=true 时窗与招牌亮灯（夜景变体） */
export function repairShop({ lit = false } = {}) {
  const m = new Map();
  const glass = lit ? 'glassLit' : 'glass';
  box(m, 0, 0, 0, 34, 1, 34, 'stone');                                  // 台基
  box(m, 1, 1, 6, 32, 22, 28, 'wall');                                 // 主体
  box(m, 1, 1, 5, 32, 2, 1, 'stone');                                  // 墙基
  box(m, 1, 1, 6, 1, 22, 1, 'wallDark'); box(m, 32, 1, 6, 1, 22, 1, 'wallDark');   // 两侧压边
  box(m, 1, 11, 5, 32, 1, 1, 'trim');                                  // 层间腰线
  for (let y = 1; y < 10; y++) box(m, 5, y, 5, 14, 1, 1, y % 2 ? 'metal' : 'metalDark');   // 卷帘门
  box(m, 4, 10, 5, 16, 1, 1, 'trim');                                   // 门楣
  box(m, 24, 1, 5, 4, 9, 1, 'wood');                                    // 木门
  box(m, 25, 3, 4, 2, 3, 1, 'trim');                                    // 门上的小窗
  box(m, 26, 11, 5, 1, 1, 1, 'lamp');                                   // 门头灯
  box(m, 29, 3, 5, 3, 6, 1, glass); box(m, 28, 2, 5, 5, 1, 1, 'trim'); box(m, 28, 9, 5, 5, 1, 1, 'trim');   // 橱窗
  for (let dz = 0; dz < 6; dz++) {                                      // 雨棚：向外伸、向上翘，青绿条纹
    const y = 10 + (dz >> 1);
    for (let x = 3; x < 21; x++) m.set(key(x, y, 5 - dz), x % 4 === 0 ? 'tealDark' : 'teal');
  }
  for (const wx of [6, 15, 24]) {                                       // 二层三窗：框 / 玻璃 / 窗台 / 花箱
    box(m, wx, 14, 5, 5, 7, 1, 'trim');
    box(m, wx + 1, 15, 5, 3, 5, 1, glass);
    box(m, wx, 13, 4, 5, 1, 2, 'stone');
    box(m, wx, 12, 4, 5, 1, 1, 'brick');
    box(m, wx, 13, 4, 5, 1, 1, 'leaf');
  }
  box(m, 9, 21, 5, 14, 3, 1, 'sign'); box(m, 8, 20, 5, 16, 1, 1, 'trim'); box(m, 8, 24, 5, 16, 1, 1, 'trim');   // 招牌
  for (let z = 4; z < 36; z++) {                                        // 人字屋顶：坡度 1:3，屋脊沿 x；三色瓦垄（确定性）
    const t = 23 + Math.floor((14 - Math.abs(z - 20)) / 3);
    for (let x = 0; x < 34; x++) m.set(key(x, t, z), (x * 3 + z * 5) % 5 === 0 ? 'roofDark' : (z % 2 ? 'roofAlt' : 'roof'));
    for (const x of [1, 32]) for (let y = 23; y < t; y++) if (z >= 6 && z < 34) m.set(key(x, y, z), 'wallDark');
  }
  box(m, 0, 27, 19, 34, 1, 3, 'roofDark');                             // 屋脊压顶
  box(m, 7, 27, 15, 3, 11, 3, 'brick'); box(m, 6, 37, 14, 5, 1, 5, 'stone');      // 烟囱 ×2
  box(m, 24, 25, 25, 3, 10, 3, 'brick'); box(m, 23, 34, 24, 5, 1, 5, 'stone');
  box(m, 27, 1, 1, 5, 5, 5, 'wood'); box(m, 27, 6, 2, 4, 4, 4, 'woodDark');       // 货箱
  box(m, 2, 1, 1, 3, 3, 3, 'brick'); sphere(m, 3, 6, 2, 3, 'leaf', 'leafDark');  // 盆栽
  box(m, 23, 1, 2, 4, 1, 2, 'stone'); box(m, 22, 1, 0, 5, 1, 1, 'stone');        // 门前踏石
  return m;
}

/** 复古路灯：约 6m 高，灯头自发光 */
export function streetLamp() {
  const m = new Map();
  box(m, 0, 0, 0, 3, 1, 3, 'stone');
  box(m, 1, 1, 1, 1, 22, 1, 'metal');
  box(m, 0, 23, 0, 3, 1, 3, 'metal');
  box(m, 0, 24, 0, 3, 4, 3, 'lamp');
  for (const [x, z] of [[0, 0], [2, 0], [0, 2], [2, 2]]) box(m, x, 24, z, 1, 4, 1, 'metal');
  box(m, 0, 28, 0, 3, 1, 3, 'metal');
  box(m, 1, 29, 1, 1, 1, 1, 'metal');
  return m;
}

/** 街树：约 5m 高，树冠留零星空隙 */
export function streetTree() {
  const m = new Map();
  box(m, 3, 0, 3, 2, 9, 2, 'trunk');
  sphere(m, 4, 13, 4, 6, 'leaf', 'leafDark');
  return m;
}

export const KITS = [
  { id: 'shop-repair', kind: 'building', build: repairShop },
  { id: 'lamp-street', kind: 'prop', build: streetLamp },
  { id: 'tree-street', kind: 'nature', build: streetTree },
];
export function buildKits() { return KITS.map(k => ({ id: k.id, kind: k.kind, model: k.build() })); }
