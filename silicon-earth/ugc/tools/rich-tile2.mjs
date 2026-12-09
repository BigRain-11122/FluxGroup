/**
 * 三联对比：①平涂（现状） ②+光照(AO/边缘光/接地影) ③+表面细节(每面 3×3 明暗块)
 *   node tools/rich-tile2.mjs --out tmp/compare3.png --size 480
 */
import fs from 'node:fs';
import path from 'node:path';
import { projectPoint, encodePNG } from './voxel-render.mjs';

const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i >= 0 ? process.argv[i + 1] : d; };
const SIZE = Number(arg('size', '480'));
const OUT = path.resolve(arg('out', 'tmp/compare3.png'));
const PITCH = 56, YAW = 16;

const C = {
  wall: [226, 218, 204], wall2: [200, 191, 176], wall3: [172, 164, 150],
  roof: [112, 122, 132], roof2: [92, 102, 112], metal: [150, 156, 164],
  glass: [120, 172, 182], glow: [120, 226, 220], wood: [166, 134, 98], green: [122, 156, 122],
};
// 材质：顶/前/侧 乘子 + 颗粒幅度 + 自发光
const MAT = {
  wall: { k: [1.00, 0.88, 0.74], g: 0.05, e: 0 },
  wall2: { k: [0.98, 0.86, 0.72], g: 0.05, e: 0 },
  wall3: { k: [0.94, 0.82, 0.68], g: 0.04, e: 0 },
  roof: { k: [1.06, 0.80, 0.60], g: 0.03, e: 0 },
  roof2: { k: [1.02, 0.77, 0.58], g: 0.03, e: 0 },
  metal: { k: [1.14, 0.84, 0.62], g: 0.02, e: 0 },
  glass: { k: [1.00, 0.94, 0.84], g: 0, e: 0.10 },
  glow: { k: [1.10, 1.06, 1.00], g: 0, e: 0.55 },
  wood: { k: [1.00, 0.86, 0.70], g: 0.07, e: 0 },
  green: { k: [1.03, 0.92, 0.80], g: 0.09, e: 0 },
};
const NAME = {}; // 颜色 → 材质名
for (const k of Object.keys(C)) NAME[C[k].join(',')] = k;
const matOf = (c) => MAT[NAME[c.join(',')]] || MAT.wall;

const box = (m, x0, y0, z0, w, h, d, col) => {
  for (let x = x0; x < x0 + w; x++) for (let y = y0; y < y0 + h; y++) for (let z = z0; z < z0 + d; z++)
    m.set(`${x},${y},${z}`, col);
};
function build() {
  const m = new Map();
  box(m, 0, 0, 0, 8, 10, 8, C.wall);
  box(m, 0, 0, 0, 8, 1, 8, C.wall2);
  for (let i = 0; i < 4; i++) { const w = 8 - i * 2; if (w < 2) break; box(m, i, 10 + i * 2, 0, w, 2, 8, i % 2 ? C.roof2 : C.roof); }
  box(m, 0, 4, 0, 8, 1, 8, C.wall3);
  box(m, 1, 0, 7, 3, 3, 1, C.metal);
  box(m, 6, 0, 7, 2, 3, 1, C.wood);
  box(m, 1, 6, 7, 2, 1, 1, C.glass);
  box(m, 4, 6, 7, 3, 1, 1, C.glass);
  box(m, 0, 0, 6, 2, 1, 2, C.wood);
  box(m, 2, 0, 6, 1, 1, 1, C.green);
  box(m, 3, 3, 7, 2, 1, 1, C.glow);     // 招牌灯（自发光）
  return m;
}
const model = build();

function render(mode) {
  const px = new Uint8ClampedArray(SIZE * SIZE * 4);
  const keys = [...model.keys()].map(k => k.split(',').map(Number));
  const xs = keys.map(k => k[0]), ys = keys.map(k => k[1]), zs = keys.map(k => k[2]);
  const b = { x0: Math.min(...xs), x1: Math.max(...xs) + 1, y1: Math.max(...ys) + 1, z0: Math.min(...zs), z1: Math.max(...zs) + 1 };

  const pr = (x, y, z) => projectPoint(x, y, z, PITCH, YAW, 0, 0, 1);
  let mnx = 1e9, mxx = -1e9, mny = 1e9, mxy = -1e9;
  for (const x of [b.x0, b.x1]) for (const y of [0, b.y1]) for (const z of [b.z0, b.z1]) {
    const p = pr(x, y, z); mnx = Math.min(mnx, p.x); mxx = Math.max(mxx, p.x);
    mny = Math.min(mny, p.y); mxy = Math.max(mxy, p.y);
  }
  const scale = Math.min((SIZE * 0.74) / (mxx - mnx), (SIZE * 0.74) / (mxy - mny));
  const cx = SIZE / 2 - ((mnx + mxx) / 2) * scale;
  const cy = SIZE * 0.52 - ((mny + mxy) / 2) * scale;
  const P = (x, y, z) => projectPoint(x, y, z, PITCH, YAW, cx, cy, scale);

  const has = (x, y, z) => model.has(`${x},${y},${z}`);
  const hash = (...a) => {
    let h = 2166136261 >>> 0;
    for (const v of a) { h ^= v; h = Math.imul(h, 16777619) >>> 0; }
    return ((h >>> 8) & 0xFF) / 255;
  };

  if (mode !== 'flat') {
    const c = P((b.x0 + b.x1) / 2, 0, (b.z0 + b.z1) / 2);
    const rx = (b.x1 - b.x0) * scale * 0.70, ry = rx * 0.40;
    for (let y = -ry; y <= ry; y++) for (let x = -rx; x <= rx; x++) {
      const d = (x * x) / (rx * rx) + (y * y) / (ry * ry);
      if (d > 1) continue;
      const a = (1 - d) * 0.34;
      const ix = Math.round(c.x + x), iy = Math.round(c.y + y);
      if (ix < 0 || ix >= SIZE || iy < 0 || iy >= SIZE) continue;
      const i = (iy * SIZE + ix) * 4;
      px[i] = px[i] * (1 - a); px[i + 1] = px[i + 1] * (1 - a); px[i + 2] = px[i + 2] * (1 - a);
      px[i + 3] = Math.max(px[i + 3], 255 * a);
    }
  }

  const fill = (pts, col) => {
    const x0 = Math.max(0, Math.floor(Math.min(...pts.map(p => p.x))));
    const x1 = Math.min(SIZE - 1, Math.ceil(Math.max(...pts.map(p => p.x))));
    const y0 = Math.max(0, Math.floor(Math.min(...pts.map(p => p.y))));
    const y1 = Math.min(SIZE - 1, Math.ceil(Math.max(...pts.map(p => p.y))));
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      let hit = false;
      for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
        const a = pts[i], bq = pts[j];
        if ((a.y > y + .5) !== (bq.y > y + .5) && x + .5 < (bq.x - a.x) * (y + .5 - a.y) / (bq.y - a.y) + a.x) hit = !hit;
      }
      if (!hit) continue;
      const i = (y * SIZE + x) * 4;
      px[i] = col[0]; px[i + 1] = col[1]; px[i + 2] = col[2]; px[i + 3] = 255;
    }
  };

  const lerp = (a, bq, t) => ({ x: a.x + (bq.x - a.x) * t, y: a.y + (bq.y - a.y) * t });
  const subQuad = (p0, p1, p2, p3, i, j, n) => {
    const u0 = i / n, u1 = (i + 1) / n, v0 = j / n, v1 = (j + 1) / n;
    const top = (u) => lerp(p0, p1, u), bot = (u) => lerp(p3, p2, u);
    const a = lerp(top(u0), bot(u0), v0), bq2 = lerp(top(u1), bot(u1), v0);
    const c2 = lerp(top(u1), bot(u1), v1), d2 = lerp(top(u0), bot(u0), v1);
    return [a, bq2, c2, d2];
  };

  const rad = YAW * Math.PI / 180;
  const vox = keys.map(([x, y, z]) => ({ x, y, z, d: x * Math.sin(rad) + z * Math.cos(rad) })).sort((a, b2) => a.d - b2.d);

  const ao = (x, y, z, dx, dy, dz) => {
    if (mode === 'flat') return 1;
    let n = 0;
    if (has(x + dx, y + dy, z + dz)) n++;
    if (has(x + dx, y + dy, z)) n++;
    if (has(x, y + dy, z + dz)) n++;
    return 1 - n * 0.17;
  };
  const shade = (mat, faceIdx, v, aoK, si, sj, n) => {
    let f = mat.k[faceIdx] * aoK;
    if (mode !== 'flat') f *= 1 + (hash(v.x, v.y, v.z) - 0.5) * 2 * mat.g;
    if (mode === 'texture') f *= 1 + (hash(v.x, v.y, v.z, faceIdx, si, sj) - 0.5) * 0.22;  // 表面细节
    const e = mat.e * 255;
    return [Math.min(255, mat.c ? 0 : 0)];
  };

  for (const v of vox) {
    const c = model.get(`${v.x},${v.y},${v.z}`);
    const mat = matOf(c);
    const paint = (pts, faceIdx, aoK, tag) => {
      const n = mode === 'texture' ? 3 : 1;
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
        const q = n === 1 ? pts : subQuad(pts[0], pts[1], pts[2], pts[3], i, j, n);
        let f = mat.k[faceIdx] * aoK;
        if (mode !== 'flat') f *= 1 + (hash(v.x, v.y, v.z) - 0.5) * 2 * mat.g;
        if (mode === 'texture') f *= 1 + (hash(v.x, v.y, v.z, faceIdx, i, j) - 0.5) * 0.22;
        const e = mat.e * 255;
        fill(q, [
          Math.min(255, c[0] * f + e), Math.min(255, c[1] * f + e), Math.min(255, c[2] * f + e)
        ]);
      }
    };

    if (!has(v.x, v.y + 1, v.z)) paint([P(v.x, v.y + 1, v.z), P(v.x + 1, v.y + 1, v.z), P(v.x + 1, v.y + 1, v.z + 1), P(v.x, v.y + 1, v.z + 1)], 0, ao(v.x, v.y + 1, v.z, 0, 1, 0), 'top');
    if (!has(v.x, v.y, v.z + 1)) paint([P(v.x, v.y, v.z + 1), P(v.x + 1, v.y, v.z + 1), P(v.x + 1, v.y + 1, v.z + 1), P(v.x, v.y + 1, v.z + 1)], 1, ao(v.x, v.y, v.z + 1, 0, 0, 1), 'front');
    if (!has(v.x + 1, v.y, v.z)) paint([P(v.x + 1, v.y, v.z), P(v.x + 1, v.y, v.z + 1), P(v.x + 1, v.y + 1, v.z + 1), P(v.x + 1, v.y + 1, v.z)], 2, ao(v.x + 1, v.y, v.z, 1, 0, 0), 'side');
  }

  if (mode !== 'flat') {
    const copy = Uint8ClampedArray.from(px);
    for (let y = 1; y < SIZE - 1; y++) for (let x = 1; x < SIZE - 1; x++) {
      const i = (y * SIZE + x) * 4;
      if (copy[i + 3] < 250) continue;
      const up = ((y - 1) * SIZE + x) * 4;
      if (copy[up + 3] < 10) {
        px[i] = Math.min(255, copy[i] * 1.16 + 16);
        px[i + 1] = Math.min(255, copy[i + 1] * 1.14 + 18);
        px[i + 2] = Math.min(255, copy[i + 2] * 1.12 + 20);
      }
    }
  }
  return px;
}

const W = SIZE * 3, H = SIZE;
const sheet = new Uint8ClampedArray(W * H * 4);
['flat', 'rich', 'texture'].forEach((mode, k) => {
  const px = render(mode);
  for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) {
    const s = (y * SIZE + x) * 4, d = (y * W + k * SIZE + x) * 4;
    for (let c = 0; c < 4; c++) sheet[d + c] = px[s + c];
  }
});
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, encodePNG(sheet, W, H));
console.log('[compare] ①平涂 ②+光照 ③+表面细节 → ' + OUT + ' (' + W + 'x' + H + ')');
