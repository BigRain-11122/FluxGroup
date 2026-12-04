#!/usr/bin/env node
/**
 * proj-test.mjs —— 投影参照测试（在出任何美术图之前必须过）
 *
 * 单个 1m × 4m × 1m 箱，正交 55°/yaw25°，40 px/m：
 *   屏幕宽 = 1m
 *   屏幕高 = 4·cos55 + 1·sin55 = 3.113m
 * 判据：剪影高宽比 = 3.113 ±5%，且质心在画面中心 ±3%
 */
import { renderScene } from './render3.mjs';

function silhouette(res) {
  const { width, height, channels } = res;
  const m = channels.mask;
  let x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1, sx = 0, sy = 0, n = 0;
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    if (m[(y * width + x) * 4 + 3] > 0) {
      if (x < x0) x0 = x; if (x > x1) x1 = x;
      if (y < y0) y0 = y; if (y > y1) y1 = y;
      sx += x; sy += y; n++;
    }
  }
  return { w: x1 - x0 + 1, h: y1 - y0 + 1, cx: sx / n, cy: sy / n, n };
}

const model = new Map();
for (let x = 0; x < 4; x++) for (let y = 0; y < 16; y++) for (let z = 0; z < 4; z++) model.set(`${x},${y},${z}`, 'ceramic');

const W = 400, H = 400, PXM = 40;
const res = renderScene(model, { pxm: PXM, width: W, height: H, target: [0.5, 2.0, 0.5] });
const s = silhouette(res);

const exp = 4 * Math.cos(Math.PI * 55 / 180) + 1 * Math.sin(Math.PI * 55 / 180);
const got = s.h / s.w;
const err = Math.abs(got - exp) / exp;
const offCenter = Math.max(Math.abs(s.cx - W / 2) / W, Math.abs(s.cy - H / 2) / H);

console.log(JSON.stringify({
  schema: 'flux.proj-test/1',
  expectedAspect: +exp.toFixed(3),
  gotAspect: +got.toFixed(3),
  aspectErrPct: +(err * 100).toFixed(2),
  centroid: [+s.cx.toFixed(1), +s.cy.toFixed(1)],
  offCenterPct: +(offCenter * 100).toFixed(2),
  pixels: s.n,
  pass: err <= 0.05 && offCenter <= 0.03,
}, null, 1));
process.exitCode = (err <= 0.05 && offCenter <= 0.03) ? 0 : 1;
