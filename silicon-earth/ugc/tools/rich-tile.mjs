/**
 * 富质感对照渲染器：同一模型，左=平涂（现状），右=材质+AO+边缘光+接地影
 *   node tools/rich-tile.mjs --out tmp/rich-compare.png --size 420
 *
 * 目的：证明"体素网格只负责剪影，丰富度来自材质/光照/贴层"，不是靠加体素。
 */
import fs from 'node:fs';
import path from 'node:path';
import { projectPoint, encodePNG } from './voxel-render.mjs';

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i >= 0 ? process.argv[i + 1] : d; };
const SIZE = Number(arg('size', '420'));
const OUT = path.resolve(arg('out', 'tmp/rich-compare.png'));
const PITCH = 56, YAW = 16;

// 材质表：颜色 → {name, 顶/前/侧 乘子, 自发光, 粗糙度(影响颗粒)}
const MAT = [
  { c: [222, 214, 200], name: 'wall', k: [1.00, 0.88, 0.74], glow: 0, grain: 0.035 },
  { c: [198, 189, 174], name: 'wall2', k: [0.98, 0.86, 0.72], glow: 0, grain: 0.035 },
  { c: [170, 162, 148], name: 'wall3', k: [0.95, 0.83, 0.70], glow: 0, grain: 0.030 },
  { c: [116, 126, 136], name: 'roof', k: [1.05, 0.80, 0.62], glow: 0, grain: 0.020 },
  { c: [96, 106, 116], name: 'roof2', k: [1.02, 0.77, 0.60], glow: 0, grain: 0.020 },
  { c: [146, 152, 160], name: 'metal', k: [1.12, 0.82, 0.62], glow: 0, grain: 0.010 },
  { c: [122, 172, 182], name: 'glass', k: [1.00, 0.92, 0.82], glow: 0.10, grain: 0.000 },
  { c: [122, 226, 220], name: 'glow', k: [1.10, 1.05, 1.00], glow: 0.55, grain: 0.000 },
  { c: [164, 132, 96], name: 'wood', k: [1.00, 0.86, 0.70], glow: 0, grain: 0.050 },
  { c: [120, 154, 120], name: 'green', k: [1.02, 0.90, 0.78], glow: 0, grain: 0.060 },
];
const matOf = (c) => MAT.find(m => m.c.every((v, i) => Math.abs(v - c[i]) < 3)) || MAT[0];

const box = (m, x0, y0, z0, w, h, d, col) => {
  for (let x = x0; x < x0 + w; x++) for (let y = y0; y < y0 + h; y++) for (let z = z0; z < z0 + d; z++)
    m.set(`${x},${y},${z}`, col);
};
function repair() {
  const m = new Map();
  box(m, 0, 0, 0, 8, 10, 8, MAT[0].c);
  box(m, 0, 0, 0, 8, 1, 8, MAT[1].c);
  for (let i = 0; i < 4; i++) { const w = 8 - i * 2; if (w < 2) break; box(m, i, 10 + i * 2, 0, w, 2, 8, MAT[4].c); }
  box(m, 0, 4, 0, 8, 1, 8, MAT[2].c);
  box(m, 1, 0, 7, 3, 3, 1, MAT[5].c);
  box(m, 6, 0, 7, 2, 3, 1, MAT[8].c);
  box(m, 1, 6, 7, 2, 1, 1, MAT[6].c);
  box(m, 4, 6, 7, 3, 1, 1, MAT[6].c);
  box(m, 0, 0, 6, 2, 1, 2, MAT[8].c);
  box(m, 2, 0, 6, 1, 1, 1, MAT[9].c);
  return m;
}
const model = repair();

function render(mode) {
  const px = new Uint8ClampedArray(SIZE * SIZE * 4);
  const keys = [...model.keys()].map(k => k.split(',').map(Number));
  const xs = keys.map(k => k[0]), ys = keys.map(k => k[1]), zs = keys.map(k => k[2]);
  const b = { x0: Math.min(...xs), x1: Math.max(...xs) + 1, y0: 0, y1: Math.max(...ys) + 1, z0: Math.min(...zs), z1: Math.max(...zs) + 1 };

  // 取景：按投影包围盒缩放
  const pr = (x, y, z) => projectPoint(x, y, z, PITCH, YAW, 0, 0, 1);
  let mnx = 1e9, mxx = -1e9, mny = 1e9, mxy = -1e9;
  for (const x of [b.x0, b.x1]) for (const y of [b.y0, b.y1]) for (const z of [b.z0, b.z1]) {
    const p = pr(x, y, z); mnx = Math.min(mnx, p.x); mxx = Math.max(mxx, p.x);
    mny = Math.min(mny, p.y); mxy = Math.max(mxy, p.y);
  }
  const scale = Math.min((SIZE * 0.80) / (mxx - mnx), (SIZE * 0.80) / (mxy - mny));
  const cx = SIZE / 2 - ((mnx + mxx) / 2) * scale;
  const cy = SIZE * 0.50 - ((mny + mxy) / 2) * scale;
  const P = (x, y, z) => projectPoint(x, y, z, PITCH, YAW, cx, cy, scale);

  const has = (x, y, z) => model.has(`${x},${y},${z}`);
  const hash = (x, y, z) => {
    let h = (x * 374761393 + y * 668265263 + z * 2147483647) >>> 0;
    h = (h ^ (h >>> 13)) * 1274126177 >>> 0;
    return ((h >>> 8) & 0xFF) / 255;
  };

  // 接地影（富质感模式）
  if (mode === 'rich') {
    const c = P((b.x0 + b.x1) / 2, 0, (b.z0 + b.z1) / 2);
    const rx = (b.x1 - b.x0) * scale * 0.62, ry = rx * 0.42;
    for (let y = -ry; y <= ry; y++) for (let x = -rx; x <= rx; x++) {
      const d = (x * x) / (rx * rx) + (y * y) / (ry * ry);
      if (d > 1) continue;
      const a = (1 - d) * 0.30;
      const ix = Math.round(c.x + x), iy = Math.round(c.y + y);
      if (ix < 0 || ix >= SIZE || iy < 0 || iy >= SIZE) continue;
      const i = (iy * SIZE + ix) * 4;
      px[i] = px[i] * (1 - a); px[i + 1] = px[i + 1] * (1 - a); px[i + 2] = px[i + 2] * (1 - a);
      px[i + 3] = Math.max(px[i + 3], 255 * a);
    }
  }

  const quad = (pts, col) => {
    const mnx2 = Math.max(0, Math.floor(Math.min(...pts.map(p => p.x))));
    const mxx2 = Math.min(SIZE - 1, Math.ceil(Math.max(...pts.map(p => p.x))));
    const mny2 = Math.max(0, Math.floor(Math.min(...pts.map(p => p.y))));
    const mxy2 = Math.min(SIZE - 1, Math.ceil(Math.max(...pts.map(p => p.y))));
    for (let y = mny2; y <= mxy2; y++) for (let x = mnx2; x <= mxx2; x++) {
      // 点在四边形内（射线法）
      let hit = false; const poly = pts;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const a = poly[i], bq = poly[j];
        if ((a.y > y + .5) !== (bq.y > y + .5) && x + .5 < (bq.x - a.x) * (y + .5 - a.y) / (bq.y - a.y) + a.x) hit = !hit;
      }
      if (!hit) continue;
      const i = (y * SIZE + x) * 4;
      px[i] = col[0]; px[i + 1] = col[1]; px[i + 2] = col[2]; px[i + 3] = 255;
    }
  };

  // 画家算法：按旋转后深度排序
  const rad = YAW * Math.PI / 180;
  const vox = keys.map(([x, y, z]) => ({ x, y, z, d: x * Math.sin(rad) + z * Math.cos(rad) }))
    .sort((a, b2) => a.d - b2.d);

  // AO：一个面被几个邻居挡住
  const ao = (x, y, z, dx, dy, dz) => {
    let n = 0;
    if (has(x + dx, y + dy, z + dz)) n++;
    if (has(x + dx, y + dy, z)) n++;
    if (has(x, y + dy, z + dz)) n++;
    return 1 - n * (mode === 'rich' ? 0.18 : 0);
  };

  for (const v of vox) {
    const mat = matOf(model.get(`${v.x},${v.y},${v.z}`));
    const g = mode === 'rich' ? 1 + (hash(v.x, v.y, v.z) - 0.5) * 2 * mat.grain : 1;
    const col = (k, aoK) => {
      const f = k * aoK * g;
      return [Math.min(255, mat.c[0] * f), Math.min(255, mat.c[1] * f), Math.min(255, mat.c[2] * f)];
    };
    const glowUp = (c) => mat.glow ? [Math.min(255, c[0] + 255 * mat.glow), Math.min(255, c[1] + 255 * mat.glow), Math.min(255, c[2] + 255 * mat.glow)] : c;

    if (!has(v.x, v.y + 1, v.z)) {
      const k = mode === 'rich' ? 1 : 1;
      quad([P(v.x, v.y + 1, v.z), P(v.x + 1, v.y + 1, v.z), P(v.x + 1, v.y + 1, v.z + 1), P(v.x, v.y + 1, v.z + 1)],
        glowUp(col(mat.k[0] * k, ao(v.x, v.y + 1, v.z, 0, 1, 0))));
    }
    if (!has(v.x, v.y, v.z + 1)) {
      quad([P(v.x, v.y, v.z + 1), P(v.x + 1, v.y, v.z + 1), P(v.x + 1, v.y + 1, v.z + 1), P(v.x, v.y + 1, v.z + 1)],
        glowUp(col(mat.k[1], ao(v.x, v.y, v.z + 1, 0, 0, 1))));
    }
    if (!has(v.x + 1, v.y, v.z)) {
      quad([P(v.x + 1, v.y, v.z), P(v.x + 1, v.y, v.z + 1), P(v.x + 1, v.y + 1, v.z + 1), P(v.x + 1, v.y + 1, v.z)],
        glowUp(col(mat.k[2], ao(v.x + 1, v.y, v.z, 1, 0, 0))));
    }
  }

  // 富质感：顶部边缘光（沿天际线提亮 1px）
  if (mode === 'rich') {
    const copy = Uint8ClampedArray.from(px);
    for (let y = 1; y < SIZE - 1; y++) for (let x = 1; x < SIZE - 1; x++) {
      const i = (y * SIZE + x) * 4;
      if (copy[i + 3] < 250) continue;
      const up = ((y - 1) * SIZE + x) * 4;
      if (copy[up + 3] < 10) {   // 上方是天空 → 天际线
        px[i] = Math.min(255, copy[i] * 1.18 + 18);
        px[i + 1] = Math.min(255, copy[i + 1] * 1.16 + 20);
        px[i + 2] = Math.min(255, copy[i + 2] * 1.14 + 22);
      }
    }
  }
  return px;
}

const W = SIZE * 2, H = SIZE;
const sheet = new Uint8ClampedArray(W * H * 4);
const flat = render('flat');
const rich = render('rich');
for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) {
  const s = (y * SIZE + x) * 4;
  const d1 = (y * W + x) * 4, d2 = (y * W + SIZE + x) * 4;
  for (let k = 0; k < 4; k++) { sheet[d1 + k] = flat[s + k]; sheet[d2 + k] = rich[s + k]; }
}
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, encodePNG(sheet, W, H));
console.log('[rich] 左=平涂 右=材质+AO+边缘光+接地影 → ' + OUT);
