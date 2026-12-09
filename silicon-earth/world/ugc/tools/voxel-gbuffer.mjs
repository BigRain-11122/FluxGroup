#!/usr/bin/env node
/**
 * 体素 G-buffer 渲染器（零依赖）：体素草模 →「精确机位 + 精确密度」的一组通道图
 *
 *   node tools/voxel-gbuffer.mjs --out tmp/sd/gb --pitch 60 --pxm 96
 *   node tools/voxel-gbuffer.mjs --out tmp/sd/gb --pitch 56,60 --pxm 48 --passes preview,depth,normal,mask
 *   node tools/voxel-gbuffer.mjs --out tmp/sd/gb --pitch 60 --pxm 96,64,48,32,20 --tile 12 --passes preview
 *
 * 为什么要有它：文生图「猜」机位和大小，同一件资产每次角度、占画面比例都不一样，固定机位的游戏用不了。
 * 体素是规则的、正交投影是线性的，所以草模可以按任意俯角 / 任意 px/m 精确渲染：
 *   - 机位、距离都是参数：CEO 要 56° 还是 60°、要看街景还是看全城，改一个数全量重出
 *   - 深度图交给 ControlNet 当条件，图像模型只负责「在草模上画皮肤」，出来就和草模像素级对齐
 *   - 深度 / 法线 / 遮罩同时是昼夜重打光、实时投影、积雪、雾的底图（见 UGC-DYNAMIC-LIGHT-WEATHER）
 *
 * 相机口径（与 demo 相机一致）：yaw 0 正北在上、正交、俯角 pitch；X 右、Y 上、Z 向北。
 *   屏幕 x = X；屏幕 y = −(Y·cosθ + Z·sinθ)   （北在上：Z 越大越靠上；屋顶在正面之上）
 *   深度   d = Z·cosθ − Y·sinθ               （越小离相机越近）
 * yaw 0 下只有「顶面」和「朝南的正面」有投影面积，侧面是一条线，不画。
 *
 * 每个模型 × 每组 (pitch, pxm) 输出：
 *   <id>-p<pitch>-x<pxm>.albedo.png  平色 RGBA（alpha = 遮罩覆盖率）
 *   <id>-p<pitch>-x<pxm>.preview.png 明暗分面的预览 RGBA（给人看的）
 *   <id>-p<pitch>-x<pxm>.depth.png   深度：近白远黑（ControlNet depth 的约定）
 *   <id>-p<pitch>-x<pxm>.normal.png  法线：RGB = N·0.5+0.5
 *   <id>-p<pitch>-x<pxm>.mask.png    遮罩
 *   <id>-p<pitch>-x<pxm>.gb.json     pxPerMeter / pitch / 世界原点落在哪个像素 / 深度范围
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildAll, VOXEL_M } from './voxel-models.mjs';
import { encodePNG } from './voxel-render.mjs';

const rad = (deg) => deg * Math.PI / 180;

/** 体素坐标 → 屏幕（单位：每体素像素 s）。z 越大越靠上，y 越大越靠上；深度越小越近。 */
export function project(x, y, z, pitch, s) {
  const c = Math.cos(pitch), n = Math.sin(pitch);
  return { x: x * s, y: -(y * c + z * n) * s, d: z * c - y * n };
}

function visibleFaces(model) {
  const faces = [];
  const b = { x0: Infinity, x1: -Infinity, y0: Infinity, y1: -Infinity, z0: Infinity, z1: -Infinity };
  for (const key of [...model.keys()].sort()) {
    const [x, y, z] = key.split(',').map(Number);
    const col = model.get(key);
    if (x < b.x0) b.x0 = x; if (x > b.x1) b.x1 = x;
    if (y < b.y0) b.y0 = y; if (y > b.y1) b.y1 = y;
    if (z < b.z0) b.z0 = z; if (z > b.z1) b.z1 = z;
    if (!model.has(`${x},${y + 1},${z}`)) {
      faces.push({ n: [0, 1, 0], col, c: [[x, y + 1, z], [x + 1, y + 1, z], [x + 1, y + 1, z + 1], [x, y + 1, z + 1]] });
    }
    if (!model.has(`${x},${y},${z - 1}`)) {
      faces.push({ n: [0, 0, -1], col, c: [[x, y, z], [x + 1, y, z], [x + 1, y + 1, z], [x, y + 1, z]] });
    }
  }
  return { faces, b };
}

/**
 * 渲染一个体素模型的 G-buffer。
 * @returns {{W:number,H:number, albedo:Uint8ClampedArray, preview:Uint8ClampedArray, depth:Uint8ClampedArray,
 *            normal:Uint8ClampedArray, mask:Uint8ClampedArray, meta:object}}
 */
export function renderGB(model, { pitch = 60, pxm = 96, voxelM = VOXEL_M, ss = 3, pad = 8, tileM = 0 } = {}) {
  if (!model || model.size === 0) throw new Error('空模型');
  const th = rad(pitch);
  const s = pxm * voxelM;                       // 每体素像素
  const { faces, b } = visibleFaces(model);
  if (!faces.length) throw new Error('模型没有可见面');

  // 画布：--tile 给定就按「地块米数 × px/m」固定画布（同一密度下所有资产取景一致），否则按包围盒自适应
  let W, H, ox, oy;
  if (tileM > 0) {
    W = H = Math.round(tileM * pxm);
    ox = W / 2 - ((b.x0 + b.x1 + 1) / 2) * s;                 // 占地横向居中
    oy = H * 0.8 - (-(b.y0 * Math.cos(th) + b.z0 * Math.sin(th)) * s);   // 正面底边压在 80% 高度线
  } else {
    let mnx = Infinity, mxx = -Infinity, mny = Infinity, mxy = -Infinity;
    for (const x of [b.x0, b.x1 + 1]) for (const y of [b.y0, b.y1 + 1]) for (const z of [b.z0, b.z1 + 1]) {
      const p = project(x, y, z, th, s);
      mnx = Math.min(mnx, p.x); mxx = Math.max(mxx, p.x);
      mny = Math.min(mny, p.y); mxy = Math.max(mxy, p.y);
    }
    W = Math.ceil(mxx - mnx) + pad * 2;
    H = Math.ceil(mxy - mny) + pad * 2;
    ox = pad - mnx;
    oy = pad - mny;
  }
  W = Math.max(1, W | 0); H = Math.max(1, H | 0);

  // 超采样缓冲
  const Ws = W * ss, Hs = H * ss, N = Ws * Hs;
  const depth = new Float32Array(N).fill(Infinity);
  const nrm = new Float32Array(N * 3);
  const col = new Uint8Array(N * 3);

  const tri = (a, p, q, f) => {
    const area = (p.x - a.x) * (q.y - a.y) - (p.y - a.y) * (q.x - a.x);
    if (Math.abs(area) < 1e-9) return;
    const x0 = Math.max(0, Math.floor(Math.min(a.x, p.x, q.x)));
    const x1 = Math.min(Ws - 1, Math.ceil(Math.max(a.x, p.x, q.x)));
    const y0 = Math.max(0, Math.floor(Math.min(a.y, p.y, q.y)));
    const y1 = Math.min(Hs - 1, Math.ceil(Math.max(a.y, p.y, q.y)));
    for (let j = y0; j <= y1; j++) {
      const py = j + 0.5;
      for (let i = x0; i <= x1; i++) {
        const px = i + 0.5;
        const wc = ((p.x - a.x) * (py - a.y) - (p.y - a.y) * (px - a.x)) / area;   // 顶点 q 的权重
        const wa = ((q.x - p.x) * (py - p.y) - (q.y - p.y) * (px - p.x)) / area;   // 顶点 a 的权重
        const wp = 1 - wc - wa;                                                     // 顶点 p 的权重
        if (wc < -1e-7 || wa < -1e-7 || wp < -1e-7) continue;
        const d = wa * a.d + wp * p.d + wc * q.d;
        const k = j * Ws + i;
        if (d < depth[k] - 1e-9) {
          depth[k] = d;
          nrm[k * 3] = f.n[0]; nrm[k * 3 + 1] = f.n[1]; nrm[k * 3 + 2] = f.n[2];
          col[k * 3] = f.col[0]; col[k * 3 + 1] = f.col[1]; col[k * 3 + 2] = f.col[2];
        }
      }
    }
  };

  for (const f of faces) {
    const pts = f.c.map(([x, y, z]) => {
      const p = project(x, y, z, th, s);
      return { x: (p.x + ox) * ss, y: (p.y + oy) * ss, d: p.d };
    });
    tri(pts[0], pts[1], pts[2], f);
    tri(pts[0], pts[2], pts[3], f);
  }

  // 降采样：按覆盖率合成
  const nOut = W * H;
  const albedo = new Uint8ClampedArray(nOut * 4), preview = new Uint8ClampedArray(nOut * 4);
  const depthPx = new Uint8ClampedArray(nOut * 4), normalPx = new Uint8ClampedArray(nOut * 4);
  const maskPx = new Uint8ClampedArray(nOut * 4);
  const dOf = new Float32Array(nOut).fill(NaN);
  let dmin = Infinity, dmax = -Infinity;
  for (let Y = 0; Y < H; Y++) for (let X = 0; X < W; X++) {
    let cnt = 0, ds = 0, nx = 0, ny = 0, nz = 0, r = 0, g = 0, bl = 0;
    for (let v = 0; v < ss; v++) for (let u = 0; u < ss; u++) {
      const k = (Y * ss + v) * Ws + X * ss + u;
      if (depth[k] === Infinity) continue;
      cnt++; ds += depth[k];
      nx += nrm[k * 3]; ny += nrm[k * 3 + 1]; nz += nrm[k * 3 + 2];
      r += col[k * 3]; g += col[k * 3 + 1]; bl += col[k * 3 + 2];
    }
    const o = (Y * W + X) * 4;
    if (!cnt) continue;
    const a = cnt / (ss * ss);
    const d = ds / cnt;
    dOf[Y * W + X] = d;
    if (d < dmin) dmin = d; if (d > dmax) dmax = d;
    const L = Math.hypot(nx, ny, nz) || 1;
    const nn = [nx / L, ny / L, nz / L];
    const cr = r / cnt, cg = g / cnt, cb = bl / cnt;
    albedo.set([cr, cg, cb, a * 255], o);
    const shade = 0.58 + 0.42 * Math.max(0, nn[1] * 0.75 + nn[2] * -0.25 + 0.42);  // 顶面亮、正面略暗
    preview.set([cr * shade, cg * shade, cb * shade, a * 255], o);
    normalPx.set([(nn[0] * 0.5 + 0.5) * 255, (nn[1] * 0.5 + 0.5) * 255, (nn[2] * 0.5 + 0.5) * 255, a * 255], o);
    maskPx.set([255, 255, 255, a * 255], o);
  }
  for (let i = 0; i < nOut; i++) {
    if (Number.isNaN(dOf[i])) continue;
    const v = dmax > dmin ? Math.round(255 * (dmax - dOf[i]) / (dmax - dmin)) : 255;   // 近白远黑
    depthPx.set([v, v, v, albedo[i * 4 + 3]], i * 4);
  }

  return {
    W, H, albedo, preview, depth: depthPx, normal: normalPx, mask: maskPx,
    meta: {
      schema: 'flux.gbuffer/1', pxPerMeter: pxm, pitchDeg: pitch, yawDeg: 0, projection: 'orthographic',
      voxelMeters: voxelM, width: W, height: H, supersample: ss,
      originPx: [+(ox).toFixed(3), +(oy).toFixed(3)],          // 世界原点 (0,0,0) 落在哪个像素（像素左上角系）
      footprintM: [(b.x1 - b.x0 + 1) * voxelM, (b.z1 - b.z0 + 1) * voxelM], heightM: (b.y1 - b.y0 + 1) * voxelM,
      depthNearM: +(dmin * voxelM).toFixed(4), depthFarM: +(dmax * voxelM).toFixed(4),   // 相机平面深度，负值=在原点之前
      depthNote: '深度图近白远黑，仅在被遮罩覆盖的像素上有意义；alpha = 超采样覆盖率'
    }
  };
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i >= 0 ? process.argv[i + 1] : d; };
  const OUT = path.resolve(arg('out', 'tmp/sd/gb'));
  const PITCHES = arg('pitch', '60').split(',').map(Number);
  const PXMS = arg('pxm', '96').split(',').map(Number);
  const PASSES = new Set((arg('passes', 'albedo,preview,depth,normal,mask')).split(','));
  const MODELS_ARG = arg('models', '');
  const SS = Number(arg('ss', '3'));
  const PAD = Number(arg('pad', '8'));
  const TILE = Number(arg('tile', '0'));
  const only = MODELS_ARG ? new Set(MODELS_ARG.split(',')) : null;
  if (PITCHES.some(p => !(p >= 0 && p < 90)) || PXMS.some(x => !(x > 0))) {
    console.error('[gbuffer] --pitch 要在 0–90 之间，--pxm 要大于 0');
    process.exit(2);
  }
  fs.mkdirSync(OUT, { recursive: true });
  let n = 0;
  for (const { id, model } of buildAll()) {
    if (only && !only.has(id)) continue;
    for (const pitch of PITCHES) for (const pxm of PXMS) {
      const gb = renderGB(model, { pitch, pxm, ss: SS, pad: PAD, tileM: TILE });
      const stem = path.join(OUT, `${id}-p${pitch}-x${pxm}`);
      if (PASSES.has('albedo')) { fs.writeFileSync(stem + '.albedo.png', encodePNG(gb.albedo, gb.W, gb.H)); n++; }
      if (PASSES.has('preview')) { fs.writeFileSync(stem + '.preview.png', encodePNG(gb.preview, gb.W, gb.H)); n++; }
      if (PASSES.has('depth')) { fs.writeFileSync(stem + '.depth.png', encodePNG(gb.depth, gb.W, gb.H)); n++; }
      if (PASSES.has('normal')) { fs.writeFileSync(stem + '.normal.png', encodePNG(gb.normal, gb.W, gb.H)); n++; }
      if (PASSES.has('mask')) { fs.writeFileSync(stem + '.mask.png', encodePNG(gb.mask, gb.W, gb.H)); n++; }
      fs.writeFileSync(stem + '.gb.json', JSON.stringify(gb.meta, null, 1) + '\n');
    }
  }
  console.log(`[gbuffer] ${n} 张 PNG -> ${OUT}  （机位 ${PITCHES.join('/')}° · 密度 ${PXMS.join('/')} px/m · yaw 0 正交）`);
}
