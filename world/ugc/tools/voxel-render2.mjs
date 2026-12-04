#!/usr/bin/env node
/**
 * 高清体素渲染器 v2（零依赖）：体素套件 → 一套像素对齐的通道图 + 带环境光遮蔽与描线的成片预览
 *   node tools/voxel-render2.mjs --out tmp/sd/vox2 [--pxm 96] [--tile 12] [--pitch 60] [--ss 2] [--models shop-repair]
 *
 * 与 voxel-gbuffer 的关系：机位与画幅口径完全相同（正交 / 正北 / 俯角 / 每米像素 / 地块画幅 / 世界原点像素），
 * 这里多了体素渲染质量的三件套：
 *   环境光遮蔽（经典体素 AO：每个面四角看两侧与对角的遮挡，面内双线性插值 → 柔和转角）
 *   面分级（顶面亮 / 正面略暗，是造型分级不是时刻光；颜色图本身不带）
 *   描线（轮廓与深度突变处 1 像素暗线）
 *   逐件参数来自套件登记（KITS）：voxelM = 细体素件的体素尺寸，anchor = 世界原点落在画幅高度的比例（12m 深的地面块要 0.985）。
 * 每个模型输出：<id>-p<pitch>-x<pxm>.{beauty,albedo,normal,depth,mask,material,emissive,ao}.png + .gb.json
 *   beauty = 给人看的成片预览；albedo = 平色（引擎重打光用）；其余为隐藏底图。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildKits, PALETTE, EMISSIVE, VOXEL_M } from './voxel-kits.mjs';
import { encodePNG } from './voxel-render.mjs';

const AO_SHADE = [1.0, 0.78, 0.60, 0.46];
const FACE_SHADE = { top: 1.0, front: 0.80 };

/** 渲染一个体素模型。返回各通道（Uint8ClampedArray RGBA，尺寸 W×H）与 meta。 */
export function renderVoxel(model, { pitch = 60, pxm = 96, tileM = 12, voxelM = VOXEL_M, ss = 2, anchor = 0.8 } = {}) {
  if (!model || model.size === 0) throw new Error('空模型');
  const th = pitch * Math.PI / 180, c = Math.cos(th), n = Math.sin(th), s = pxm * voxelM;
  const occ = (x, y, z) => model.has(`${x},${y},${z}`);
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (const k of model.keys()) {
    const [x, y, z] = k.split(',').map(Number);
    if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
    if (z < z0) z0 = z; if (z > z1) z1 = z;
  }
  const W = Math.round(tileM * pxm), H = W;
  const ox = W / 2 - ((x0 + x1 + 1) / 2) * s;
  const oy = H * anchor + (y0 * c + z0 * n) * s;
  const P = (x, y, z) => ({ x: (x * s + ox) * ss, y: (-(y * c + z * n) * s + oy) * ss, d: z * c - y * n });

  const Ws = W * ss, Hs = H * ss, N = Ws * Hs;
  const depth = new Float32Array(N).fill(Infinity);
  const ao = new Float32Array(N), shade = new Float32Array(N), jit = new Float32Array(N);
  const mat = new Uint8Array(N), face = new Uint8Array(N);
  const mats = Object.keys(PALETTE);
  const matId = Object.fromEntries(mats.map((k, i) => [k, i]));
  const aoOf = (s1, s2, cn) => (s1 && s2) ? 3 : (s1 ? 1 : 0) + (s2 ? 1 : 0) + (cn ? 1 : 0);

  const faces = [];
  for (const k of [...model.keys()].sort()) {
    const [x, y, z] = k.split(',').map(Number);
    const m = matId[model.get(k)];
    if (!occ(x, y + 1, z)) faces.push({ m, f: 0, x, y: y + 1, z });
    if (!occ(x, y, z - 1)) faces.push({ m, f: 1, x, y, z });
  }
  for (const F of faces) {
    const { x, y, z, m, f } = F;
    const p0 = P(x, y, z), p1 = P(x + 1, y, z), p3 = f === 0 ? P(x, y, z + 1) : P(x, y + 1, z);
    // 四角环境光遮蔽
    const a = [0, 0, 0, 0];
    for (let u = 0; u < 2; u++) for (let v = 0; v < 2; v++) {
      if (f === 0) a[u * 2 + v] = aoOf(occ(x + (u ? 1 : -1), y, z), occ(x, y, z + (v ? 1 : -1)), occ(x + (u ? 1 : -1), y, z + (v ? 1 : -1)));
      else a[u * 2 + v] = aoOf(occ(x + (u ? 1 : -1), y, z - 1), occ(x, y + (v ? 1 : -1), z - 1), occ(x + (u ? 1 : -1), y + (v ? 1 : -1), z - 1));
    }
    const ex = p1.x - p0.x, ey = p1.y - p0.y, fx = p3.x - p0.x, fy = p3.y - p0.y;
    const det = ex * fy - ey * fx;
    if (Math.abs(det) < 1e-9) continue;
    const bx0 = Math.max(0, Math.floor(Math.min(p0.x, p1.x, p3.x))), bx1 = Math.min(Ws - 1, Math.ceil(Math.max(p0.x, p1.x, p3.x)));
    const by0 = Math.max(0, Math.floor(Math.min(p0.y, p1.y, p3.y))), by1 = Math.min(Hs - 1, Math.ceil(Math.max(p0.y, p1.y, p3.y)));
    const fs = FACE_SHADE[f === 0 ? 'top' : 'front'];
    for (let py = by0; py <= by1; py++) {
      const dy = py + 0.5 - p0.y;
      for (let px = bx0; px <= bx1; px++) {
        const dx = px + 0.5 - p0.x;
        const u = (dx * fy - dy * fx) / det, v = (ex * dy - ey * dx) / det;
        if (u < 0 || u >= 1 || v < 0 || v >= 1) continue;
        const d = p0.d + u * (p1.d - p0.d) + v * (p3.d - p0.d);
        const i = py * Ws + px;
        if (d < depth[i] - 1e-9) {
          depth[i] = d;
          const au = a[0] * (1 - u) + a[2] * u, av = a[1] * (1 - u) + a[3] * u;
          const lvl = Math.round(au * (1 - v) + av * v);
          ao[i] = lvl; mat[i] = m; face[i] = f; shade[i] = fs * AO_SHADE[lvl];
          jit[i] = 1 + ((((x * 73856093) ^ (y * 19349663) ^ (z * 83492791)) >>> 0) % 7 - 3) * 0.012;   // 逐体素色差：去塑料感，确定性
        }
      }
    }
  }

  // 降采样：取最近样本的材质与面；深度 / 遮蔽取平均
  const nOut = W * H;
  const mk = () => new Uint8ClampedArray(nOut * 4);
  const beauty = mk(), albedo = mk(), normal = mk(), depthPx = mk(), mask = mk(), material = mk(), emissive = mk(), aoPx = mk();
  const dOf = new Float32Array(nOut).fill(NaN), aOf = new Float32Array(nOut), cover = new Float32Array(nOut), fOf = new Uint8Array(nOut);
  let dmin = Infinity, dmax = -Infinity;
  for (let Y = 0; Y < H; Y++) for (let X = 0; X < W; X++) {
    let cnt = 0, ds = 0, as = 0, best = Infinity, bm = 0, bf = 0, jt = 1;
    for (let v = 0; v < ss; v++) for (let u = 0; u < ss; u++) {
      const i = (Y * ss + v) * Ws + X * ss + u;
      if (depth[i] === Infinity) continue;
      cnt++; ds += depth[i]; as += ao[i];
      if (depth[i] < best) { best = depth[i]; bm = mat[i]; bf = face[i]; jt = jit[i]; }
    }
    const o = (Y * W + X) * 4;
    if (!cnt) continue;
    const d = ds / cnt, a = Math.round(as / cnt);
    dOf[Y * W + X] = d; aOf[Y * W + X] = a; cover[Y * W + X] = cnt / (ss * ss); fOf[Y * W + X] = bf;
    if (d < dmin) dmin = d; if (d > dmax) dmax = d;
    const name = mats[bm], col = PALETTE[name], em = EMISSIVE.has(name);
    const sh = FACE_SHADE[bf === 0 ? 'top' : 'front'] * AO_SHADE[a];
    albedo.set([col[0] * jt, col[1] * jt, col[2] * jt, cover[Y * W + X] * 255], o);
    beauty.set([col[0] * sh * jt, col[1] * sh * jt, col[2] * sh * jt, cover[Y * W + X] * 255], o);
    normal.set([bf === 0 ? 128 : 128, bf === 0 ? 255 : 128, bf === 0 ? 128 : 0, cover[Y * W + X] * 255], o);
    material.set([bm * 9, bm * 9, bm * 9, cover[Y * W + X] * 255], o);
    emissive.set([em ? col[0] : 0, em ? col[1] : 0, em ? col[2] : 0, cover[Y * W + X] * 255], o);
    mask.set([255, 255, 255, cover[Y * W + X] * 255], o);
    aoPx.set([AO_SHADE[a] * 255, AO_SHADE[a] * 255, AO_SHADE[a] * 255, cover[Y * W + X] * 255], o);
  }
  // 接触阴影（只进预览）：地面上的软椭圆，按离中心的距离衰减，只压在没有物体的像素上
  {
    const cx = W / 2, cy = oy, rx = ((x1 - x0 + 1) / 2 + 1.2) * s, ry = ((z1 - z0 + 1) / 2 + 1.2) * s * n;
    for (let Y = Math.max(0, Math.floor(cy - ry)); Y < Math.min(H, Math.ceil(cy + ry)); Y++) for (let X = Math.max(0, Math.floor(cx - rx)); X < Math.min(W, Math.ceil(cx + rx)); X++) {
      const q = Y * W + X;
      if (cover[q] >= 0.5) continue;
      const r = Math.hypot((X - cx) / rx, (Y - cy) / ry);
      if (r >= 1) continue;
      const k = 1 - 0.42 * (1 - r) * (1 - r);
      beauty[q * 4] *= k; beauty[q * 4 + 1] *= k; beauty[q * 4 + 2] *= k; beauty[q * 4 + 3] = 255 * Math.max(beauty[q * 4 + 3] / 255, (1 - r) * 0.9);
    }
  }
  // 描线：轮廓或深度突变处压暗 1 像素（阈值 1.25 体素：既分出层次，又不把树冠画成线框）
  for (let Y = 0; Y < H; Y++) for (let X = 0; X < W; X++) {
    const q = Y * W + X;
    if (cover[q] < 0.5) continue;
    let edge = false;
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const X2 = X + dx, Y2 = Y + dy;
      if (X2 < 0 || Y2 < 0 || X2 >= W || Y2 >= H) continue;
      const q2 = Y2 * W + X2;
      if (cover[q2] < 0.5 || Math.abs(dOf[q2] - dOf[q]) > 1.25) { edge = true; break; }
    }
    if (edge) { beauty[q * 4] *= 0.5; beauty[q * 4 + 1] *= 0.5; beauty[q * 4 + 2] *= 0.5; }
  }
  // 亮边：顶面紧邻立面的 1 像素提亮（玩具质感的来源；只进预览）
  for (let Y = 1; Y < H - 1; Y++) for (let X = 1; X < W - 1; X++) {
    const q = Y * W + X;
    if (cover[q] < 0.5 || fOf[q] !== 0) continue;
    if (fOf[q + 1] === 1 || fOf[q - 1] === 1 || fOf[q + W] === 1 || fOf[q - W] === 1) {
      beauty[q * 4] = Math.min(255, beauty[q * 4] * 1.14); beauty[q * 4 + 1] = Math.min(255, beauty[q * 4 + 1] * 1.14); beauty[q * 4 + 2] = Math.min(255, beauty[q * 4 + 2] * 1.14);
    }
  }
  // 自发光溢光（只进预览）
  const glow = new Float32Array(nOut * 3);
  for (let q = 0; q < nOut; q++) for (let k = 0; k < 3; k++) glow[q * 3 + k] = emissive[q * 4 + k] / 255 * cover[q];
  const blur = (src, r) => {
    const out = new Float32Array(src.length);
    for (let q = 0; q < nOut; q++) {
      let sum = 0, cnt = 0;
      for (let dy = -r; dy <= r; dy += 2) for (let dx = -r; dx <= r; dx += 2) {
        const X2 = (q % W) + dx, Y2 = ((q / W) | 0) + dy;
        if (X2 < 0 || Y2 < 0 || X2 >= W || Y2 >= H) continue;
        sum += src[(Y2 * W + X2) * 3 + (q % 3 === 0 ? 0 : 0)] ; cnt++;
      }
      out[q] = cnt ? sum / cnt : 0;
    }
    return out;
  };
  void blur; void glow;
  for (let i = 0; i < nOut; i++) {
    if (Number.isNaN(dOf[i])) continue;
    const v = dmax > dmin ? Math.round(255 * (dmax - dOf[i]) / (dmax - dmin)) : 255;
    depthPx.set([v, v, v, cover[i] * 255], i * 4);
  }
  return {
    W, H, beauty, albedo, normal, depth: depthPx, mask, material, emissive, ao: aoPx,
    meta: { schema: 'flux.gbuffer/2', renderer: 'voxel-render2', pxPerMeter: pxm, pitchDeg: pitch, yawDeg: 0, projection: 'orthographic',
      voxelMeters: voxelM, width: W, height: H, supersample: ss, originPx: [+(ox).toFixed(3), +(oy).toFixed(3)],
      footprintM: [(x1 - x0 + 1) * voxelM, (z1 - z0 + 1) * voxelM], heightM: (y1 - y0 + 1) * voxelM,
      depthNearM: +(dmin * voxelM).toFixed(4), depthFarM: +(dmax * voxelM).toFixed(4),
      materials: mats, emissive: [...EMISSIVE], voxels: model.size,
      note: 'albedo 为平色（不带光）；beauty 仅预览；法线：顶面=(0,1,0) 正面=(0,0,-1)；材质图灰度 = 材质序号×9' }
  };
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i >= 0 ? process.argv[i + 1] : d; };
  const OUT = path.resolve(arg('out', 'tmp/sd/vox2'));
  const PITCH = Number(arg('pitch', '60')), PXM = Number(arg('pxm', '96')), TILE = Number(arg('tile', '12')), SS = Number(arg('ss', '2'));
  const PASSES = new Set(arg('passes', 'beauty,albedo,normal,depth,mask,material,emissive,ao').split(','));
  const only = new Set((arg('models', '') ).split(',').filter(Boolean));
  fs.mkdirSync(OUT, { recursive: true });
  let n = 0;
  for (const { id, model, voxelM, anchor } of buildKits()) {
    if (only.size && !only.has(id)) continue;
    const t0 = Date.now();
    const r = renderVoxel(model, { pitch: PITCH, pxm: PXM, tileM: TILE, ss: SS, voxelM, anchor });
    const stem = path.join(OUT, `${id}-p${PITCH}-x${PXM}`);
    for (const k of ['beauty', 'albedo', 'normal', 'depth', 'mask', 'material', 'emissive', 'ao']) {
      if (!PASSES.has(k)) continue;
      fs.writeFileSync(`${stem}.${k}.png`, encodePNG(r[k], r.W, r.H)); n++;
    }
    fs.writeFileSync(`${stem}.gb.json`, JSON.stringify(r.meta, null, 1) + '\n');
    console.log(`[vox2] ${id}  ${r.W}x${r.H}  体素 ${model.size}  占地 ${r.meta.footprintM.join('×')}m 高 ${r.meta.heightM}m  ${Date.now() - t0}ms`);
  }
  console.log(`[vox2] ${n} 张 PNG -> ${OUT}（机位 ${PITCH}° · ${PXM} px/m · ${TILE}m 地块画幅）`);
}
