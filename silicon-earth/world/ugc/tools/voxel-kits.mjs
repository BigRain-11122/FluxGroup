/**
 * 体素套件 v2：0.25m 体素的参数化高细节资产（几何真相；颜色与自发光只是材质属性）
 *   每个体素的值是材质键；调色板 PALETTE 与自发光集 EMISSIVE 见下（渲染器按它们出通道）。
 *   风格锚：干净的风格化体素（混凝土灰 / 暖米色 / 深板岩 / 青绿点缀），中性光（不带时刻色）。
 *   扩展方式：加一个 build 函数 → 登记进 KITS；参数化即可批量出变体（尺寸 / 门窗 / 配色 / 亮灯）。
 *   约束（test/unit/voxel-kits.mjs 盯着）：每件 ≤12 个材质键；PALETTE ≤29 键且新键只能加在末尾
 *   （材质通道灰度 = 序号×9，动了序号旧图就对不上）。
 *   造型口径：渲染器只画顶面与朝南（-z）的面——屋脊只能沿 x，台阶 / 坡面要朝南才看得见；悬挑会挡住身后的墙。
 *   KITS 条目：voxelM = 细体素件（人物 0.125m，函数名后缀 Fine，坐标按 0.125m 写）；
 *   anchor = 世界原点落在画幅高度的比例（默认 0.8；12m 深的块要 0.985 才不被上沿切掉）。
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
  asphalt: [64, 66, 72], coal: [42, 44, 48], grass: [112, 160, 84],             // v2 追加（地面）
  hazard: [226, 178, 52], skin: [226, 180, 148], brickDark: [140, 80, 62],      // v2 追加（警示漆 / 人物肤色 / 深砖）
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

/* ---------- 通用小工具：全部确定性（同坐标永远同结果，渲染才可复现） ---------- */
const put = (m, x, y, z, mat) => m.set(key(x, y, z), mat);
/** 坐标哈希 → [0,1)：碎石、瓦色差、草斑这类「看着随机」的细节都走它 */
function hash(x, z, s = 0) {
  let h = (x * 374761393 + z * 668265263 + s * 1013904223) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
/** 低频值噪声（粗格哈希 + 平滑插值）→ [0,1)：成片的色块（沥青色差、草斑、砾石） */
function vnoise(x, z, cell, s) {
  const fx = x / cell, fz = z / cell, x0 = Math.floor(fx), z0 = Math.floor(fz);
  const sm = t => t * t * (3 - 2 * t), u = sm(fx - x0), v = sm(fz - z0);
  const a = hash(x0, z0, s) * (1 - u) + hash(x0 + 1, z0, s) * u, b = hash(x0, z0 + 1, s) * (1 - u) + hash(x0 + 1, z0 + 1, s) * u;
  return a * (1 - v) + b * v;
}
/** 地面块底板：12m×12m × 1 体素厚，逐格材质由 fn(x, z) 给出 */
function ground(m, fn, N = 48) { for (let x = 0; x < N; x++) for (let z = 0; z < N; z++) m.set(key(x, 0, z), fn(x, z)); }
/**
 * 人字坡顶（屋脊沿 x）：阶梯式，朝南的立檐自动补实（补不实会漏面）。
 * run = 每 run 格升 1 格；三色瓦垄：(x*3+z*5)%5==0 取深色，其余按行交替。
 * fill = { x0, x1, y0, mat } 把阁楼填实（山墙闭合）。返回屋脊压顶的 y。
 */
function gable(m, x0, x1, z0, z1, yEave, run, mats = ['roof', 'roofAlt', 'roofDark'], fill = null) {
  const half = (z1 - z0 + 1) / 2, zc = (z0 + z1 + 1) / 2;
  const prof = z => yEave + Math.max(0, Math.floor((half - Math.abs(z + 0.5 - zc)) / run));
  let ridge = yEave;
  for (let z = z0; z <= z1; z++) {
    const t = prof(z); if (t > ridge) ridge = t;
    for (let x = x0; x <= x1; x++) for (let y = Math.min(t, prof(z - 1 < z0 ? z0 - 1 : z - 1) + 1); y <= t; y++)
      m.set(key(x, y, z), y < t ? mats[2] : ((x * 3 + z * 5) % 5 === 0 ? mats[2] : (z % 2 ? mats[1] : mats[0])));
    if (fill) for (let x = fill.x0; x <= fill.x1; x++) for (let y = fill.y0; y < t; y++) m.set(key(x, y, z), fill.mat);
  }
  for (let z = z0; z <= z1; z++) if (Math.abs(z + 0.5 - zc) < 1.5) for (let x = x0; x <= x1; x++) m.set(key(x, prof(z) + 1, z), mats[2]);   // 屋脊压顶
  return ridge + 1;
}

/** 两层维修店：占地 8m×8m（32 体素），正面朝南；lit=true 时窗与招牌亮灯（夜景变体）。12 色。 */
export function repairShop({ lit = false } = {}) {
  const m = new Map();
  const glass = lit ? 'glassLit' : 'glass';
  box(m, 0, 0, 0, 34, 1, 34, 'stone');                                  // 台基
  box(m, 1, 1, 6, 32, 22, 28, 'wall');                                 // 主体
  box(m, 1, 1, 5, 32, 2, 1, 'stone');                                  // 墙基
  box(m, 1, 1, 6, 1, 22, 1, 'stone'); box(m, 32, 1, 6, 1, 22, 1, 'stone');   // 两侧压边（石）
  box(m, 1, 11, 5, 32, 1, 1, 'trim');                                  // 层间腰线
  for (let y = 1; y < 10; y++) box(m, 5, y, 5, 14, 1, 1, y % 2 ? 'metal' : 'roofDark');   // 卷帘门
  box(m, 4, 10, 5, 16, 1, 1, 'trim');                                   // 门楣
  box(m, 24, 1, 5, 4, 9, 1, 'wood');                                    // 木门
  box(m, 25, 3, 4, 2, 3, 1, 'trim');                                    // 门上的小窗
  box(m, 26, 11, 5, 1, 1, 1, 'trim');                                   // 门头灯（白色灯罩）
  box(m, 29, 3, 5, 3, 6, 1, glass); box(m, 28, 2, 5, 5, 1, 1, 'trim'); box(m, 28, 9, 5, 5, 1, 1, 'trim');   // 橱窗
  for (let dz = 0; dz < 6; dz++) {                                      // 雨棚：向外伸、向上翘，青绿 / 米白条纹
    const y = 10 + (dz >> 1);
    for (let x = 3; x < 21; x++) m.set(key(x, y, 5 - dz), x % 4 === 0 ? 'trim' : 'teal');
  }
  for (const wx of [6, 15, 24]) {                                       // 二层三窗：框 / 玻璃 / 窗台 / 花箱
    box(m, wx, 14, 5, 5, 7, 1, 'trim');
    box(m, wx + 1, 15, 5, 3, 5, 1, glass);
    box(m, wx, 13, 4, 5, 1, 2, 'stone');
    box(m, wx, 12, 4, 5, 1, 1, 'brick');
    box(m, wx, 13, 4, 5, 1, 1, 'leaf');
  }
  box(m, 9, 21, 5, 14, 3, 1, 'sign'); box(m, 8, 20, 5, 16, 1, 1, 'trim'); box(m, 8, 24, 5, 16, 1, 1, 'trim');   // 招牌
  for (let z = 4; z < 36; z++) {                                        // 人字屋顶：坡度 1:3，屋脊沿 x；深色瓦垄（确定性）
    const t = 23 + Math.floor((14 - Math.abs(z - 20)) / 3);
    for (let x = 0; x < 34; x++) m.set(key(x, t, z), (x * 3 + z * 5) % 5 === 0 ? 'roofDark' : 'roof');
    for (const x of [1, 32]) for (let y = 23; y < t; y++) if (z >= 6 && z < 34) m.set(key(x, y, z), 'stone');
  }
  box(m, 0, 27, 19, 34, 1, 3, 'roofDark');                             // 屋脊压顶
  box(m, 7, 27, 15, 3, 11, 3, 'brick'); box(m, 6, 37, 14, 5, 1, 5, 'stone');      // 烟囱 ×2
  box(m, 24, 25, 25, 3, 10, 3, 'brick'); box(m, 23, 34, 24, 5, 1, 5, 'stone');
  box(m, 27, 1, 1, 5, 5, 5, 'wood'); box(m, 27, 6, 2, 4, 4, 4, 'wood');       // 货箱
  box(m, 2, 1, 1, 3, 3, 3, 'brick'); sphere(m, 3, 6, 2, 3, 'leaf');        // 盆栽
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

/* ---------- 地面块：48×48×1（12m×12m×0.25m），y=0 一层，材质即地表 ---------- */
/** 折线裂缝：主方向每步走 1，横向按哈希抖 1 格（确定性） */
function crack(m, x, z, dx, dz, n, mat, s = 0) {
  for (let i = 0; i < n; i++) {
    const j = hash(i, s, 7) < 0.4 ? 1 : 0;                                                 // 只在直线两侧 ±1 抖动，不越界
    put(m, x + (dx ? 0 : j), 0, z + (dx ? j : 0), mat);
    x += dx; z += dz;
  }
}
/** 路面：沥青 + 值噪声色差、两侧路缘、中线虚线（带磨损）、井盖、雨水口、裂缝、补丁。7 色 */
export function roadGround() {
  const m = new Map();
  ground(m, (x, z) => vnoise(x, z, 9, 3) > 0.63 ? 'roofDark' : 'asphalt');
  crack(m, 8, 42, 1, 0, 14, 'coal', 1); crack(m, 30, 4, 0, 1, 12, 'coal', 2); crack(m, 12, 18, 1, 1, 9, 'coal', 3);
  for (let x = 5; x <= 16; x++) for (let z = 26; z <= 33; z++)                            // 补丁：深色新沥青 + 煤黑描边
    put(m, x, 0, z, x === 5 || x === 16 || z === 26 || z === 33 ? 'coal' : 'roofDark');
  for (let z = 0; z < 48; z++) for (let x = 23; x <= 24; x++)                              // 中线：6 格线 4 格空，哈希磨损
    if (z % 10 < 6 && hash(x, z, 5) > 0.22) put(m, x, 0, z, 'hazard');
  for (let z = 0; z < 48; z++) { put(m, 0, 0, z, 'stoneDark'); put(m, 47, 0, z, 'stoneDark'); }   // 路缘
  for (let x = 33; x <= 39; x++) for (let z = 33; z <= 39; z++) {                          // 井盖：金属外圈 + 深盘 + 提拉槽
    const r = Math.hypot(x - 36, z - 36);
    if (r > 3.3) continue;
    put(m, x, 0, z, r > 2.6 ? 'metalDark' : z === 36 && x >= 34 && x <= 38 ? 'coal' : 'metal');
  }
  for (let x = 1; x <= 5; x++) for (let z = 7; z <= 16; z++)                              // 雨水口：金属框 + 煤黑洞 + 栅条
    put(m, x, 0, z, x === 5 || z === 7 || z === 16 ? 'metalDark' : z % 2 ? 'metalDark' : 'coal');
  return m;
}
/** 人行道：4×4 板块 + 少数浅砖、路缘石、盲道、排水格栅、板缝裂。6 色 */
export function sidewalkGround() {
  const m = new Map();
  ground(m, (x, z) => (x % 4 === 0 || z % 4 === 0) ? 'stoneDark' : hash(x >> 2, z >> 2, 7) > 0.9 ? 'trim' : 'stone');
  for (let z = 0; z < 48; z++) put(m, 47, 0, z, 'trim');                                   // 路缘石
  for (let z = 0; z < 48; z++) for (let x = 36; x <= 37; x++) if (z % 2 === 0) put(m, x, 0, z, 'hazard');   // 盲道（凸点砖）
  for (let x = 4; x <= 10; x++) for (let z = 20; z <= 26; z++)                            // 排水格栅
    put(m, x, 0, z, x === 4 || x === 10 || z === 20 || z === 26 ? 'metalDark' : z % 2 ? 'coal' : 'metalDark');
  crack(m, 14, 8, 1, 0, 9, 'coal', 4); crack(m, 22, 40, 0, 1, 7, 'coal', 5);
  return m;
}
/** 空地：砾石基底 + 成片色差 + 碎石粒 + 杂草丛 + 旧水泥板（带裂缝）+ 车辙。7 色 */
export function lotGround() {
  const m = new Map();
  ground(m, (x, z) => {
    const h = hash(x, z, 0);
    if (h > 0.95) return 'trim';
    if (h > 0.9) return 'coal';
    if (vnoise(x, z, 7, 11) > 0.55) return 'stone';
    if (vnoise(x, z, 5, 21) > 0.7) return hash(x, z, 22) > 0.5 ? 'leaf' : 'leafDark';
    return 'stoneDark';
  });
  for (let x = 6; x <= 19; x++) for (let z = 8; z <= 17; z++)                              // 旧水泥板
    put(m, x, 0, z, x === 12 && z >= 9 ? 'coal' : hash(x, z, 12) > 0.85 ? 'stone' : 'wallDark');
  for (const x of [22, 23, 28, 29]) for (let z = 20; z < 48; z++) if (hash(x, z, 13) > 0.15) put(m, x, 0, z, 'coal');   // 车辙
  return m;
}
/** 草地：三种绿的值噪声色块 + 细碎斑点 + 稀疏小花。5 色 */
export function grassGround() {
  const m = new Map();
  ground(m, (x, z) => {
    const v = vnoise(x, z, 6, 31), h = hash(x, z, 32);
    if (h > 0.985) return h > 0.9925 ? 'hazard' : 'trim';
    if (h > 0.9) return 'leafDark';
    return v > 0.64 ? 'leaf' : v < 0.34 ? 'leafDark' : 'grass';
  });
  return m;
}

/** 老砖砌电站（12×12m）：机房 + 人字顶天窗 + 高烟囱 + 变压器场（围墙 / 格构塔 / 变压器 / 电缆）+ 管线 + 锈桶。12 色 */
export function powerStation() {
  const m = new Map();
  box(m, 0, 0, 0, 48, 1, 48, 'stoneDark');                                               // 场坪
  box(m, 1, 1, 1, 27, 1, 5, 'stone');                                                    // 机房前混凝土坡
  for (let x = 10; x <= 19; x++) for (let z = 2; z <= 3; z++) put(m, x, 1, z, (x + z) % 4 < 2 ? 'hazard' : 'stone');   // 门口警示漆
  const brickMat = (x, y, z) => (x * 7 + z * 13 + y * 5) % 11 === 0 ? 'brickDark' : 'brick', brick = (x, y, z) => put(m, x, y, z, brickMat(x, y, z));
  for (let x = 1; x <= 27; x++) for (let y = 1; y <= 17; y++) for (let z = 6; z <= 31; z++) brick(x, y, z);   // 机房墙体
  box(m, 1, 1, 6, 27, 2, 1, 'stoneDark');                                                // 墙基
  for (const wx of [4, 22]) {                                                           // 拱窗：石框 + 玻璃
    box(m, wx - 1, 4, 6, 5, 1, 1, 'trim'); box(m, wx - 1, 5, 6, 1, 8, 1, 'trim'); box(m, wx + 3, 5, 6, 1, 8, 1, 'trim');
    box(m, wx, 5, 6, 3, 8, 1, 'glass'); put(m, wx + 1, 13, 6, 'glass');
    box(m, wx, 13, 6, 1, 1, 1, 'trim'); box(m, wx + 2, 13, 6, 1, 1, 1, 'trim'); box(m, wx, 14, 6, 3, 1, 1, 'trim');
  }
  for (let x = 10; x <= 19; x++) for (let y = 1; y <= 10; y++) put(m, x, y, 6, y % 2 ? 'metalDark' : 'metal');   // 卷帘门
  box(m, 9, 11, 6, 12, 1, 1, 'trim');
  for (let x = 9; x <= 20; x++) for (let y = 12; y <= 13; y++) put(m, x, y, 6, (x + y) % 6 < 3 ? 'hazard' : 'roofDark');   // 警示带
  gable(m, 0, 28, 5, 32, 18, 2, ['roof', 'metalDark', 'roofDark'], { x0: 1, x1: 27, y0: 18, mat: 'stoneDark' });   // 人字顶（阁楼填实）
  const prof = z => 18 + Math.max(0, Math.floor((14 - Math.abs(z + 0.5 - 19)) / 2));
  for (const sx of [6, 17]) for (let z = 10; z <= 11; z++) for (let x = sx - 1; x <= sx + 5; x++)   // 天窗 ×2（南坡，带石框）
    put(m, x, prof(z), z, x === sx - 1 || x === sx + 5 ? 'trim' : 'glass');
  for (let y = 1; y <= 47; y++) {                                                        // 烟囱：砖身 + 箍带 + 金属顶 + 航空灯
    const b = y <= 6, x0 = b ? 33 : 34, x1 = b ? 39 : 38, z0 = b ? 7 : 8, z1 = b ? 13 : 12;
    for (let x = x0; x <= x1; x++) for (let z = z0; z <= z1; z++)
      put(m, x, y, z, y === 47 ? (x >= 35 && x <= 37 && z >= 9 && z <= 11 ? 'lamp' : 'metalDark') : y >= 45 ? 'metalDark' : y % 8 === 0 ? 'brickDark' : brickMat(x, y, z));
  }
  for (let x = 30; x <= 46; x++) for (let z = 18; z <= 46; z++) if (x === 30 || x === 46 || z === 18 || z === 46) {   // 变压器场砖围墙 + 警示压顶
    if (z === 18 && x >= 40 && x <= 45) continue;                                        // 大门口
    for (let y = 1; y <= 7; y++) brick(x, y, z);
    put(m, x, 8, z, (x + z) % 4 < 2 ? 'hazard' : 'roofDark');
  }
  for (const x of [40, 45]) box(m, x, 1, 18, 1, 9, 1, 'metalDark');                       // 门柱
  for (let x = 41; x <= 44; x++) for (let y = 1; y <= 7; y++) if (y === 7 || x % 2 === 1) put(m, x, y, 18, 'metal');   // 铁门栏杆
  for (const tx of [30, 40]) {                                                           // 格构塔 ×2：4 角柱 + 环梁 + 南面斜撑 + 横担 + 陶瓷绝缘子
    for (const [cx, cz] of [[tx, 20], [tx + 4, 20], [tx, 24], [tx + 4, 24]]) box(m, cx, 1, cz, 1, 30, 1, 'metal');
    for (let y = 6; y <= 26; y += 5) {
      box(m, tx, y, 20, 5, 1, 1, 'metalDark'); box(m, tx, y, 24, 5, 1, 1, 'metalDark');
      box(m, tx, y, 20, 1, 1, 5, 'metalDark'); box(m, tx + 4, y, 20, 1, 1, 5, 'metalDark');
      for (let i = 0; i < 5; i++) { put(m, tx + i, y - 5 + i, 20, 'metalDark'); put(m, tx + 4 - i, y - 5 + i, 20, 'metalDark'); }
    }
    box(m, tx, 31, 22, 5, 1, 1, 'metal');
    for (const ix of [tx + 1, tx + 3]) box(m, ix, 29, 22, 1, 2, 1, 'trim');
  }
  for (const bx of [31, 39]) {                                                           // 变压器 ×2：基座 + 油箱 + 散热片 + 套管
    box(m, bx, 1, 34, 7, 2, 7, 'stoneDark');
    box(m, bx + 1, 3, 35, 5, 8, 5, 'metalDark');
    for (let y = 4; y <= 9; y += 2) { box(m, bx, y, 35, 1, 1, 5, 'metal'); box(m, bx + 6, y, 35, 1, 1, 5, 'metal'); }
    for (const ix of [bx + 2, bx + 4]) box(m, ix, 11, 37, 1, 4, 1, 'trim');
  }
  for (const [ix, dx] of [[31, 0], [33, 2], [41, 0], [43, 0]]) {                           // 电缆：绝缘子下斜线 → 沿 z 架到套管顶
    for (let i = 0; i <= 12; i++) put(m, ix + Math.round(i * dx / 12), 28 - i, 22 + i, 'roofDark');
    for (let z = 34; z <= 37; z++) put(m, ix + dx, 15, z, 'roofDark');
  }
  box(m, 2, 16, 5, 25, 1, 1, 'metal'); box(m, 2, 1, 5, 1, 15, 1, 'metal');                 // 墙面管线 + 立管（贴墙，只挡住上方素墙）
  for (const [bx, bz, mat] of [[24, 1, 'brick'], [27, 2, 'brickDark'], [25, 3, 'brick']]) {   // 锈桶 ×3（箍带 + 金属盖）
    box(m, bx, 1, bz, 2, 4, 2, mat); box(m, bx, 3, bz, 2, 1, 2, 'brickDark'); box(m, bx, 5, bz, 2, 1, 2, 'metalDark');
  }
  return m;
}

/** 街角商铺（8×8m 占地）：平顶 + 女儿墙、条纹雨棚、发光招牌带、屋顶设备、门前 A 字牌与货箱。12 色 */
export function cornerShop() {
  const m = new Map();
  box(m, 0, 0, 0, 32, 1, 32, 'stone');                                                   // 台基
  box(m, 1, 1, 5, 30, 17, 26, 'wall');                                                   // 主体（墙到 y17）
  for (let y = 1; y <= 17; y++) for (let x = 1; x <= 30; x++) if ((x * 5 + y * 3) % 13 === 0) put(m, x, y, 5, 'wallDark');   // 墙面色差砖
  box(m, 1, 1, 5, 30, 1, 1, 'stoneDark');                                               // 踢脚 / 橱窗台
  box(m, 1, 18, 5, 30, 1, 26, 'roofDark');                                              // 平屋面
  box(m, 1, 19, 5, 30, 1, 1, 'trim'); box(m, 1, 19, 30, 30, 1, 1, 'wall'); box(m, 1, 19, 5, 1, 1, 26, 'wall'); box(m, 30, 19, 5, 1, 1, 26, 'wall');   // 女儿墙
  for (const [wx, w, mx] of [[3, 9, 7], [20, 9, 24]]) {                                 // 橱窗：玻璃 + 木框 + 中梃（上沿留在雨棚遮挡线以下）
    box(m, wx, 2, 5, w, 7, 1, 'glass'); box(m, wx - 1, 2, 5, 1, 7, 1, 'wood'); box(m, wx + w, 2, 5, 1, 7, 1, 'wood');
    box(m, mx, 2, 5, 1, 7, 1, 'wood');
  }
  box(m, 14, 2, 5, 4, 7, 1, 'wood'); box(m, 15, 3, 5, 2, 5, 1, 'glass'); put(m, 17, 4, 5, 'roofDark');   // 木门 + 玻璃 + 门把
  for (let x = 1; x <= 30; x++) for (let z = 3; z <= 4; z++) put(m, x, 12, z, x % 4 < 2 ? 'brick' : 'trim');   // 条纹雨棚（2 格深，不遮橱窗）
  box(m, 3, 13, 4, 26, 4, 1, 'sign');                                                    // 招牌带
  box(m, 2, 12, 4, 28, 1, 1, 'trim'); box(m, 2, 17, 4, 28, 1, 1, 'trim'); box(m, 2, 13, 4, 1, 4, 1, 'trim'); box(m, 29, 13, 4, 1, 4, 1, 'trim');
  for (const lx of [5, 8, 11, 15, 18, 22, 25]) for (let dx = 0; dx < 2; dx++) for (let dy = 0; dy < 2; dy++) put(m, lx + dx, 14 + dy, 4, 'roofDark');   // 字
  box(m, 4, 19, 18, 7, 6, 7, 'metal'); box(m, 4, 21, 18, 7, 1, 7, 'roofDark'); box(m, 4, 24, 18, 7, 1, 7, 'roofDark'); box(m, 5, 25, 19, 5, 1, 5, 'roofDark');   // 屋顶水箱
  box(m, 14, 19, 12, 6, 1, 5, 'glass'); box(m, 13, 19, 11, 8, 1, 1, 'trim'); box(m, 13, 19, 17, 8, 1, 1, 'trim'); box(m, 13, 19, 11, 1, 1, 7, 'trim'); box(m, 20, 19, 11, 1, 1, 7, 'trim');   // 天窗
  box(m, 23, 19, 20, 5, 3, 5, 'roofDark'); box(m, 24, 22, 21, 3, 1, 3, 'metal');         // 空调外机
  for (let x = 23; x <= 27; x++) for (let y = 19; y <= 21; y++) if ((x + y) % 2) put(m, x, y, 20, 'metal');
  box(m, 8, 19, 24, 4, 2, 4, 'wood'); box(m, 7, 21, 23, 6, 1, 6, 'trim');                 // 舱口
  box(m, 17, 19, 27, 1, 4, 1, 'metal'); box(m, 16, 23, 26, 3, 1, 3, 'roofDark');         // 排气管
  box(m, 21, 1, 1, 4, 6, 1, 'woodDark'); box(m, 22, 3, 1, 2, 2, 1, 'trim'); box(m, 21, 1, 3, 4, 3, 1, 'woodDark');   // 门前 A 字牌
  for (const [cx, cz, s] of [[26, 0, 3], [29, 1, 2]]) {                                  // 货箱：木板 + 角铁
    box(m, cx, 1, cz, s, s, s, 'wood');
    for (let i = 0; i < s; i++) for (const y of [1, s]) put(m, cx + i, y, cz, i === 0 || i === s - 1 || y === 1 ? 'roofDark' : 'woodDark');
    for (const x of [cx, cx + s - 1]) for (let y = 1; y <= s; y++) put(m, x, y, cz + s - 1, 'roofDark');
  }
  return m;
}

/** 双层人字顶住宅（8×8m 占地）：前院（花坛 / 踏石 / 门柱 / 树篱）、阳台晾衣、老虎窗、烟囱、空调、青绿百叶窗。12 色 */
export function gableHouse() {
  const m = new Map();
  box(m, 0, 0, 0, 32, 1, 32, 'stone');                                                   // 台基（踏石路面）
  for (let x = 1; x <= 30; x++) for (let z = 1; z <= 5; z++) if (x <= 12 || x >= 19) put(m, x, 0, z, 'wallDark');   // 前院土壤
  for (let x = 13; x <= 18; x++) for (let z = 0; z <= 5; z++) if (z % 2 === 0) put(m, x, 0, z, 'trim');   // 踏石
  for (const [fx0, fx1] of [[3, 12], [19, 28]]) {                                        // 花坛：砖边 + 花
    for (let x = fx0; x <= fx1; x++) put(m, x, 0, 0, 'brick');
    for (let x = fx0; x <= fx1; x++) for (let z = 1; z <= 2; z++) if (hash(x, z, 41) > 0.6) put(m, x, 0, z, hash(x, z, 42) > 0.5 ? 'teal' : 'trim');
  }
  for (const px of [12, 19]) { box(m, px, 1, 0, 1, 4, 1, 'brick'); put(m, px, 5, 0, 'trim'); }   // 门柱（砖 + 石帽）
  for (const hx of [1, 29]) for (let x = hx; x <= hx + 1; x++) for (let z = 3; z <= 5; z++) for (let y = 1; y <= 3; y++) put(m, x, y, z, hash(x * 3 + y, z, 43) > 0.6 ? 'leafDark' : 'leaf');   // 树篱 / 灌木
  for (let x = 1; x <= 30; x++) for (let z = 6; z <= 29; z++) for (let y = 1; y <= 17; y++) put(m, x, y, z, y <= 9 ? 'wall' : y === 10 ? 'wallDark' : 'trim');   // 主体：下层墙 + 腰线 + 上层
  for (const [gx, y0] of [[5, 2], [23, 2], [5, 12], [23, 12]]) {                          // 窗 ×4：青绿百叶窗 + 石/米白框 + 玻璃
    box(m, gx, y0, 6, 5, 5, 1, 'glass'); box(m, gx - 1, y0, 6, 1, 5, 1, 'trim'); box(m, gx + 5, y0, 6, 1, 5, 1, 'trim');
    box(m, gx - 1, y0 - 1, 6, 7, 1, 1, y0 === 2 ? 'stone' : 'trim'); box(m, gx - 1, y0 + 5, 6, 7, 1, 1, 'trim');
    box(m, gx - 3, y0, 6, 2, 5, 1, 'teal'); box(m, gx + 6, y0, 6, 2, 5, 1, 'teal');
  }
  box(m, 14, 1, 6, 4, 8, 1, 'wood'); box(m, 15, 4, 6, 2, 3, 1, 'glass'); put(m, 17, 4, 6, 'metalDark');   // 前门
  box(m, 13, 1, 6, 1, 8, 1, 'wood'); box(m, 18, 1, 6, 1, 8, 1, 'wood'); box(m, 13, 9, 6, 6, 1, 1, 'trim');
  box(m, 14, 11, 6, 4, 6, 1, 'glass'); box(m, 13, 11, 6, 1, 6, 1, 'trim'); box(m, 18, 11, 6, 1, 6, 1, 'trim'); box(m, 13, 17, 6, 6, 1, 1, 'trim');   // 阳台玻璃门
  box(m, 10, 10, 4, 12, 1, 2, 'wood');                                                   // 阳台地板
  for (const px of [10, 14, 17, 21]) box(m, px, 11, 4, 1, 1, 1, 'metalDark');               // 栏杆立柱
  box(m, 10, 12, 4, 12, 1, 1, 'metalDark'); box(m, 10, 11, 4, 1, 5, 1, 'metalDark'); box(m, 13, 11, 4, 1, 5, 1, 'metalDark');   // 扶手 + 晾衣杆立柱
  box(m, 10, 16, 4, 4, 1, 1, 'metalDark'); box(m, 11, 14, 4, 2, 2, 1, 'teal'); put(m, 12, 15, 4, 'trim');   // 晾衣线 + 衣物（靠左，不挡门）
  box(m, 19, 11, 4, 2, 1, 1, 'brick'); sphere(m, 20, 13, 4, 1, 'leaf', 'leafDark');        // 阳台盆栽
  box(m, 28, 9, 5, 3, 3, 1, 'metalDark'); for (let x = 28; x <= 30; x++) for (let y = 9; y <= 11; y++) if ((x + y) % 2) put(m, x, y, 5, 'trim');   // 空调外机（带格栅）
  gable(m, 0, 31, 5, 30, 18, 2, ['brick', 'brickDark', 'brickDark'], { x0: 1, x1: 30, y0: 18, mat: 'wall' });   // 人字顶（砖红瓦垄）
  box(m, 13, 21, 9, 5, 4, 4, 'trim'); box(m, 14, 21, 9, 3, 3, 1, 'glass'); box(m, 12, 25, 9, 7, 1, 5, 'brickDark');   // 老虎窗（南坡；平檐齐墙面，不遮窗）
  for (let y = 18; y <= 28; y++) for (let x = 23; x <= 26; x++) for (let z = 15; z <= 18; z++) put(m, x, y, z, y % 4 === 0 ? 'brickDark' : 'brick');   // 烟囱
  box(m, 22, 29, 14, 6, 1, 6, 'stone'); box(m, 23, 30, 16, 1, 1, 1, 'metalDark'); box(m, 25, 30, 16, 1, 1, 1, 'metalDark');
  return m;
}

/* ---------- 道具（0.25m 体素） ---------- */
/** 立式招牌：2.5m 高，石座 + 深木柱 + 留空米白面板 + 顶灯（自发光）。4 色 */
export function standingSign() {
  const m = new Map();
  box(m, 0, 0, 0, 6, 1, 2, 'stone');
  box(m, 0, 1, 0, 1, 7, 2, 'woodDark'); box(m, 5, 1, 0, 1, 7, 2, 'woodDark');
  box(m, 1, 2, 0, 4, 5, 1, 'trim'); box(m, 1, 2, 1, 4, 5, 1, 'woodDark');                  // 面板正面留空，背板深木
  box(m, 0, 8, 0, 6, 1, 2, 'woodDark'); box(m, 0, 7, 0, 6, 1, 1, 'woodDark');
  box(m, 2, 9, 0, 2, 1, 1, 'lamp');
  return m;
}
/** 三层木货箱堆（1m 见方）：木板 + 角铁 + 交叉压条，顶层开盖里面放工具。5 色 */
export function crateStack() {
  const m = new Map();
  const crate = (y0, h) => {
    box(m, 0, y0, 0, 4, h, 4, 'wood');
    for (let i = 0; i < h; i++) for (let x = 0; x < 4; x++) {                              // 正面：横板缝 + X 压条
      const brace = x === i || x === 3 - i || x === i - 1 || x === 4 - i;
      put(m, x, y0 + i, 0, brace ? 'woodDark' : (i === 1 ? 'woodDark' : 'wood'));
    }
    for (let i = 0; i < h; i++) for (const x of [0, 3]) for (const z of [0, 3]) put(m, x, y0 + i, z, 'metalDark');   // 四角角铁
  };
  crate(0, 3); crate(3, 3);
  box(m, 0, 6, 0, 4, 1, 4, 'wood');                                                        // 顶层开盖箱：箱底
  for (let y = 7; y <= 8; y++) for (let x = 0; x < 4; x++) for (let z = 0; z < 4; z++) if (x === 0 || x === 3 || z === 0 || z === 3) put(m, x, y, z, 'wood');
  for (let y = 7; y <= 8; y++) for (let x = 0; x < 4; x++) for (const z of [0, 3]) if (x === 1 || x === 2) put(m, x, y, z, y === 8 ? 'metalDark' : z === 0 ? 'wood' : 'woodDark');   // 口沿包铁（保留木面）
  box(m, 0, 9, 3, 4, 3, 1, 'wood'); box(m, 0, 10, 3, 4, 1, 1, 'woodDark');                   // 掀开的箱盖靠在后沿
  put(m, 1, 7, 1, 'metal'); put(m, 2, 7, 1, 'metal'); put(m, 1, 7, 2, 'brick'); put(m, 2, 7, 2, 'metalDark');   // 工具：扳手 / 手柄 / 铁件
  return m;
}
/** 公园长椅（2m×0.5m）：木条座面 + 靠背 + 金属脚与扶手。3 色 */
export function parkBench() {
  const m = new Map();
  box(m, 1, 0, 0, 1, 2, 2, 'metalDark'); box(m, 6, 0, 0, 1, 2, 2, 'metalDark');           // 脚
  box(m, 0, 2, 0, 8, 1, 1, 'wood'); box(m, 0, 2, 1, 8, 1, 1, 'woodDark');                 // 座面两条板
  box(m, 0, 3, 1, 8, 1, 1, 'wood'); box(m, 0, 4, 1, 8, 1, 1, 'woodDark');                 // 靠背两条板
  for (const x of [0, 7]) { box(m, x, 3, 1, 1, 2, 1, 'metalDark'); box(m, x, 3, 0, 1, 1, 1, 'metalDark'); }   // 靠背立柱 + 扶手
  return m;
}
/** 铁栏围栏段（2m）：混凝土柱 + 石帽 + 上下横杆 + 竖栏杆。4 色 */
export function ironFence() {
  const m = new Map();
  for (const x of [0, 6]) { box(m, x, 0, 0, 2, 5, 2, 'stone'); box(m, x, 5, 0, 2, 1, 2, 'trim'); }   // 柱 + 帽
  box(m, 2, 3, 0, 4, 1, 1, 'metalDark'); box(m, 2, 0, 0, 4, 1, 1, 'metalDark');            // 上横杆 + 下横杆
  for (const x of [2, 3, 4, 5]) if (x % 2 === 0) box(m, x, 1, 0, 1, 2, 1, 'metal');        // 竖栏杆（隔一格一根，留空隙）
  return m;
}

/* ---------- NPC（细体素 0.125m：14 格 = 1.75m；躯干 5 宽，手臂在 x=2 / 8，头 y10..13） ---------- */
/** 居民：工装裤 + 青绿衬衫 + 肤色头手。5 色 */
export function residentFine() {
  const m = new Map();
  for (const lx of [3, 6]) { box(m, lx, 1, 4, 2, 5, 2, 'roofDark'); box(m, lx, 0, 3, 2, 1, 3, 'roof'); }   // 双腿 + 鞋（鞋头朝南）
  box(m, 3, 6, 3, 5, 4, 3, 'teal'); box(m, 3, 9, 3, 5, 1, 1, 'tealDark'); box(m, 4, 6, 3, 3, 1, 1, 'roofDark');   // 躯干 + 领口 + 腰带
  for (const ax of [2, 8]) { box(m, ax, 8, 3, 1, 2, 3, 'teal'); box(m, ax, 6, 3, 1, 2, 3, 'skin'); }   // 手臂：袖 + 小臂手
  box(m, 4, 10, 3, 3, 4, 3, 'skin'); box(m, 4, 13, 3, 3, 1, 3, 'roofDark'); box(m, 4, 12, 5, 3, 1, 1, 'roofDark');   // 头 + 头发 + 后脑勺
  return m;
}
/** 机修工：青绿连体工装 + 蓝灰衬衫 + 工装腰带 + 皮靴 + 帽檐 + 右手持扳手。7 色 */
export function mechanicFine() {
  const m = new Map();
  for (const lx of [3, 6]) { box(m, lx, 1, 4, 2, 6, 2, 'tealDark'); box(m, lx, 0, 3, 2, 1, 3, 'woodDark'); }   // 双腿 + 皮靴（鞋头朝南）
  box(m, 3, 6, 3, 5, 1, 3, 'trim'); box(m, 3, 7, 3, 5, 3, 3, 'roofAlt'); box(m, 4, 7, 3, 3, 3, 1, 'tealDark');   // 腰带 + 衬衫 + 胸前背带兜
  box(m, 2, 8, 3, 1, 2, 3, 'roofAlt'); box(m, 2, 6, 3, 1, 2, 3, 'skin');                   // 左臂
  box(m, 8, 8, 3, 1, 2, 3, 'roofAlt'); box(m, 8, 6, 3, 1, 2, 3, 'skin');                   // 右臂（握手处持扳手）
  box(m, 4, 10, 3, 3, 3, 3, 'skin'); box(m, 4, 13, 3, 3, 1, 3, 'roofDark'); box(m, 4, 12, 5, 3, 1, 1, 'roofDark');   // 头 + 帽 + 帽后沿（不压脸）
  box(m, 9, 6, 4, 1, 1, 1, 'woodDark'); box(m, 10, 6, 4, 2, 1, 1, 'metal'); put(m, 12, 6, 4, 'metal'); put(m, 12, 7, 4, 'metal');   // 扳手：木柄 + 杆 + 开口
  return m;
}

// @@MORE@@

export const KITS = [
  { id: 'shop-repair', kind: 'building', asset: 'bld-repair-01', anchor: 0.95, build: repairShop },   // D18 俯角 55° 下 0.93 会切掉屋脊（实测上余 -1px）；0.95 在 48/96 px/m 均余 ≥11px
  { id: 'lamp-street', kind: 'prop', asset: 'prop-lamp-01', build: streetLamp },
  { id: 'tree-street', kind: 'nature', asset: 'nature-tree-01', build: streetTree },
  { id: 'ground-road', kind: 'ground', asset: 'gnd-road-01', anchor: 0.985, build: roadGround },
  { id: 'ground-sidewalk', kind: 'ground', asset: 'gnd-sidewalk-01', anchor: 0.985, build: sidewalkGround },
  { id: 'ground-lot', kind: 'ground', asset: 'gnd-lot-01', anchor: 0.985, build: lotGround },
  { id: 'ground-grass', kind: 'ground', asset: 'gnd-grass-01', anchor: 0.985, build: grassGround },
  { id: 'station-power', kind: 'building', asset: 'bld-power-01', anchor: 0.985, build: powerStation },
  { id: 'shop-corner', kind: 'building', asset: 'bld-shop-02', anchor: 0.8, build: cornerShop },
  { id: 'house-gable', kind: 'building', asset: 'bld-house-01', anchor: 0.8, build: gableHouse },
  { id: 'sign-standing', kind: 'prop', asset: 'prop-sign-01', build: standingSign },
  { id: 'crate-stack', kind: 'prop', asset: 'prop-crate-01', build: crateStack },
  { id: 'bench-park', kind: 'prop', asset: 'prop-bench-01', build: parkBench },
  { id: 'fence-iron', kind: 'prop', asset: 'prop-fence-01', build: ironFence },
  { id: 'resident-fine', kind: 'npc', asset: 'npc-resident-01', voxelM: 0.125, build: residentFine },
  { id: 'mechanic-fine', kind: 'npc', asset: 'npc-mechanic-01', voxelM: 0.125, build: mechanicFine },
];
/** 全部套件：id ↔ asset.prompts.json 的 16 个资产 id 一一对应；voxelM / anchor 供渲染器逐件取用 */
export function buildKits() {
  return KITS.map(k => ({ id: k.id, kind: k.kind, asset: k.asset, voxelM: k.voxelM ?? VOXEL_M, anchor: k.anchor ?? 0.8, model: k.build() }));
}
