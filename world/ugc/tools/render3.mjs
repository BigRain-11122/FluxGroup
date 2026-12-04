#!/usr/bin/env node
/**
 * render3.mjs —— 定版机位光线投射渲染（55° / yaw 25° / 正交），带连续表面法线
 *
 * 与 voxel-render2 的差别：
 *   - 真 3D 光线投射，yaw 25 下能看到侧墙（不是顶面/正面两种方向的 2.5D 编码）
 *   - 法线 = 面法线 ⊕ 占据场梯度（边缘连续、倒角处有滑动高光）
 *   - 输出 beauty / normal / depth / mask / material / ao / emissive
 *
 * 用法：node tools/render3.mjs --model shop --pxm 41.54 --out out/shop
 */
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { MATS, VOXEL_M } from './components.mjs';

/* ── PNG ── */
const CRC = (() => { const t = new Int32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c; } return t; })();
function crc32(buf) { let c = -1; for (let i = 0; i < buf.length; i++) c = CRC[(c ^ buf[i]) & 255] ^ (c >>> 8); return (c ^ -1) >>> 0; }
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const t = Buffer.from(type, 'ascii');
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(Buffer.concat([t, data])));
  return Buffer.concat([len, t, data, crc]);
}
export function pngRGBA(w, h, rgba) {
  const raw = Buffer.alloc((w * 4 + 1) * h);
  for (let y = 0; y < h; y++) {
    raw[y * (w * 4 + 1)] = 0;
    rgba.copy ? rgba.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4) : Buffer.from(rgba.buffer, y * w * 4, w * 4).copy(raw, y * (w * 4 + 1) + 1);
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, { level: 6 })), chunk('IEND', Buffer.alloc(0))]);
}

/* ── 向量 ── */
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (a) => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const rad = (d) => d * Math.PI / 180;

export function cameraBasis(pitchDeg = 55, yawDeg = 25) {
  // 团结口径：Euler(x=pitch, y=yaw) 作用在 forward=(0,0,1)
  const f = norm([
    Math.sin(rad(yawDeg)) * Math.cos(rad(pitchDeg)),
    -Math.sin(rad(pitchDeg)),
    Math.cos(rad(yawDeg)) * Math.cos(rad(pitchDeg)),
  ]);
  const right = norm([Math.cos(rad(yawDeg)), 0, -Math.sin(rad(yawDeg))]);
  const up = norm(cross(f, right));
  return { forward: f, right, up };
}

/** 把 Map<'x,y,z',mat> 压成扁网格 */
export function toGrid(model) {
  const keys = [...model.keys()].map(k => k.split(',').map(Number));
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (const [x, y, z] of keys) { min[0] = Math.min(min[0], x); min[1] = Math.min(min[1], y); min[2] = Math.min(min[2], z); max[0] = Math.max(max[0], x); max[1] = Math.max(max[1], y); max[2] = Math.max(max[2], z); }
  const N = [max[0] - min[0] + 1, max[1] - min[1] + 1, max[2] - min[2] + 1];
  const matKeys = Object.keys(MATS);
  const data = new Uint8Array(N[0] * N[1] * N[2]);
  const idx = (x, y, z) => ((z - min[2]) * N[1] + (y - min[1])) * N[0] + (x - min[0]);
  for (const [x, y, z] of keys) data[idx(x, y, z)] = matKeys.indexOf(model.get(`${x},${y},${z}`)) + 1;
  return { data, min, N, matKeys, idx };
}

export function renderScene(model, opts = {}) {
  const {
    pxm = 41.54, width = 1920, height = 1080,
    pitchDeg = 55, yawDeg = 25,
    target = null, // 世界米坐标
    sun = [0.35, 0.78, -0.5],
    exposure = 1.0,
    grey = false,
    tint = [1, 1, 1],
    skyBase = 0.18,
    specGain = 1.0,
  } = opts;
  const g = toGrid(model);
  const { forward, right, up } = cameraBasis(pitchDeg, yawDeg);
  const V = VOXEL_M;
  const c = target || [
    (g.min[0] + g.N[0] / 2) * V,
    (g.min[1] + g.N[1] / 2) * V,
    (g.min[2] + g.N[2] / 2) * V,
  ];
  const su = norm(sun);

  const beauty = Buffer.alloc(width * height * 4);
  const normalB = Buffer.alloc(width * height * 4);
  const depthB = Buffer.alloc(width * height * 4);
  const maskB = Buffer.alloc(width * height * 4);
  const matB = Buffer.alloc(width * height * 4);
  const aoB = Buffer.alloc(width * height * 4);
  const emiB = Buffer.alloc(width * height * 4);

  const occ = (ix, iy, iz) => (ix < 0 || iy < 0 || iz < 0 || ix >= g.N[0] || iy >= g.N[1] || iz >= g.N[2]) ? 0 : g.data[g.idx(ix + g.min[0], iy + g.min[1], iz + g.min[2])];
  // 世界坐标（米）→ 占据（最近邻，够用于边缘梯度）
  const occAt = (p) => occ(Math.floor(p[0] / V) - g.min[0], Math.floor(p[1] / V) - g.min[1], Math.floor(p[2] / V) - g.min[2]) ? 1 : 0;

  const tA = 0, tB = 400;
  const eps = 0.055;

  for (let py = 0; py < height; py++) {
    const v = (height / 2 - py - 0.5) / pxm;
    for (let px = 0; px < width; px++) {
      const u = (px - width / 2 + 0.5) / pxm;
      const o = add(add(c, mul(right, u)), mul(up, v));
      const d = forward;
      // 网格 AABB
      const lo = [g.min[0] * V, g.min[1] * V, g.min[2] * V];
      const hi = [(g.min[0] + g.N[0]) * V, (g.min[1] + g.N[1]) * V, (g.min[2] + g.N[2]) * V];
      let tmin = -Infinity, tmax = Infinity, axis = -1, sign = 0;
      for (let a = 0; a < 3; a++) {
        if (Math.abs(d[a]) < 1e-9) { if (o[a] < lo[a] || o[a] > hi[a]) { tmin = 1; tmax = 0; break; } continue; }
        let t1 = (lo[a] - o[a]) / d[a], t2 = (hi[a] - o[a]) / d[a];
        let s = -1;
        if (t1 > t2) { const tt = t1; t1 = t2; t2 = tt; s = 1; }
        if (t1 > tmin) { tmin = t1; axis = a; sign = s; }
        if (t2 < tmax) tmax = t2;
      }
      let hit = null, tHit = 0;
      if (tmax > Math.max(tmin, 0)) {
        let t = Math.max(tmin, 0);
        const step = V * 0.4;
        let prev = null, hitRel = null;
        for (; t < tmax; t += step) {
          const p = add(o, mul(d, t));
          const ix = Math.floor(p[0] / V) - g.min[0];
          const iy = Math.floor(p[1] / V) - g.min[1];
          const iz = Math.floor(p[2] / V) - g.min[2];
          if (occ(ix, iy, iz)) { hit = [ix + g.min[0], iy + g.min[1], iz + g.min[2]]; hitRel = [ix, iy, iz]; tHit = t; break; }
          prev = [ix, iy, iz];
        }
      }

      const i = (py * width + px) * 4;
      if (!hit) { beauty[i + 3] = 0; maskB[i + 3] = 0; continue; }
      const p = add(o, mul(d, tHit));
      // 面法线（用进入轴的符号）
      const face = [0, 0, 0];
      if (axis >= 0) {
        face[axis] = sign < 0 ? 1 : -1;
      } else if (prev && hitRel) {
        const dlt = [hitRel[0] - prev[0], hitRel[1] - prev[1], hitRel[2] - prev[2]];
        let a = 0; for (let k = 1; k < 3; k++) if (Math.abs(dlt[k]) > Math.abs(dlt[a])) a = k;
        const sg = dlt[a] > 0 ? -1 : 1;
        face[a] = sg;
      } else { face[1] = 1; }
      // 连续法线：占据场梯度
      let grad = [
        occAt([p[0] + eps, p[1], p[2]]) - occAt([p[0] - eps, p[1], p[2]]),
        occAt([p[0], p[1] + eps, p[2]]) - occAt([p[0], p[1] - eps, p[2]]),
        occAt([p[0], p[1], p[2] + eps]) - occAt([p[0], p[1], p[2] - eps]),
      ];
      const gl = Math.hypot(...grad);
      let n = face;
      if (gl > 1e-4) {
        const gs = norm(mul(grad, -1)); // 指向外
        n = norm(add(mul(face, 0.45), mul(gs, 0.55)));
      }
      // AO
      let ao = 0;
      const dirs = [[0.6, 0.6, 0], [-0.6, 0.6, 0], [0, 0.8, 0.4], [0, 0.8, -0.4]];
      for (const dd of dirs) {
        const q = add(add(p, mul(n, 0.06)), mul(norm(dd), 0.35));
        ao += occAt(q) ? 1 : 0;
      }
      ao = 1 - (ao / dirs.length) * 0.45;

      const matId = occ(hit[0] - g.min[0], hit[1] - g.min[1], hit[2] - g.min[2]);
      const key = g.matKeys[matId - 1] || 'ceramic';
      const M = MATS[key] || MATS.ceramic;
      const alb = grey ? [0.62, 0.62, 0.60] : M.albedo.map(x => x / 255);
      const lam = Math.max(0, dot(n, su)); const fill = Math.max(0, dot(n, mul(d, -1)));
      const hvec = norm(add(su, mul(d, -1)));
      const spec = Math.pow(Math.max(0, dot(n, hvec)), 2 + 40 * (1 - M.rough)) * (1 - M.rough) * 0.9 * specGain;
      const sky = skyBase + 0.22 * Math.max(0, n[1]);
      const emis = grey ? 0 : (M.emissive ? 0.9 : 0);
      for (let k = 0; k < 3; k++) {
        let col = alb[k] * (0.30 * sky + 0.75 * lam * ao + 0.22 * fill) + spec * 0.7 + emis * alb[k] * 0.6;
        col = Math.pow(Math.min(1, col * exposure), 0.9) * tint[k];
        beauty[i + k] = Math.round(255 * col);
      }
      beauty[i + 3] = 255;
      normalB[i] = Math.round((n[0] * 0.5 + 0.5) * 255);
      normalB[i + 1] = Math.round((n[1] * 0.5 + 0.5) * 255);
      normalB[i + 2] = Math.round((n[2] * 0.5 + 0.5) * 255);
      normalB[i + 3] = 255;
      const dv = Math.max(0, Math.min(1, 1 - tHit / 120));
      depthB[i] = depthB[i + 1] = depthB[i + 2] = Math.round(dv * 255); depthB[i + 3] = 255;
      maskB[i] = maskB[i + 1] = maskB[i + 2] = 255; maskB[i + 3] = 255;
      const mid = Math.min(255, matId * 9);
      matB[i] = matB[i + 1] = matB[i + 2] = mid; matB[i + 3] = 255;
      const a = Math.round(ao * 255); aoB[i] = aoB[i + 1] = aoB[i + 2] = a; aoB[i + 3] = 255;
      const e = Math.round(emis * 255); emiB[i] = emiB[i + 1] = emiB[i + 2] = e; emiB[i + 3] = 255;
    }
  }

  return { width, height, channels: { beauty, normal: normalB, depth: depthB, mask: maskB, material: matB, ao: aoB, emissive: emiB }, camera: { pitchDeg, yawDeg, pxm, forward, right, up } };
}

export function writeChannels(res, dir, stem) {
  fs.mkdirSync(dir, { recursive: true });
  for (const [k, buf] of Object.entries(res.channels)) {
    fs.writeFileSync(path.join(dir, `${stem}.${k}.png`), pngRGBA(res.width, res.height, buf));
  }
}

/* ── CLI：--model 由调用方注入（避免循环依赖） ── */
const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  console.log('[render3] 作为库使用：import { renderScene, writeChannels } from "./render3.mjs"');
}
