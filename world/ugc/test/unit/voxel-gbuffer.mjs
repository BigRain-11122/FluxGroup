#!/usr/bin/env node
/**
 * 体素 G-buffer 渲染器单测（L1 unit）
 *   - 几何口径：投影尺寸 = cos/sin(俯角) × px/m ——机位与距离必须是算出来的，不是「看起来像」
 *   - 四个通道同尺寸；同参数两次渲染逐字节一致（可复现）
 *   - 深度方向正确、前面的高物体确实挡住后面的矮物体（z-buffer）
 *   - 世界原点落在哪个像素可由 meta 精确反推（贴片按真实尺寸入引擎的前提）
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { renderGB } from '../../tools/voxel-gbuffer.mjs';
import { box, buildAll } from '../../tools/voxel-models.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const TOOL = path.join(ROOT, 'tools', 'voxel-gbuffer.mjs');

let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };
const near = (a, e, m, eps = 1e-6) => { if (Math.abs(a - e) <= eps) pass++; else failures.push(`${m}（实际 ${a}，期望 ${e}）`); };

const alphaBox = (gb, ch) => {
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity, n = 0;
  for (let y = 0; y < gb.H; y++) for (let x = 0; x < gb.W; x++) {
    if (ch[(y * gb.W + x) * 4 + 3] > 127) { n++; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  }
  return { w: x1 - x0 + 1, h: y1 - y0 + 1, x0, x1, y0, y1, n };
};
const countNormal = (gb, pred) => {
  let n = 0;
  for (let i = 0; i < gb.W * gb.H; i++) if (gb.normal[i * 4 + 3] > 127 && pred(gb.normal[i * 4], gb.normal[i * 4 + 1], gb.normal[i * 4 + 2])) n++;
  return n;
};

/* 1. 几何口径：单个体素（0.5m）在 96px/m 下的投影 */
const one = new Map();
box(one, 0, 0, 0, 1, 1, 1, [255, 0, 0]);
for (const pitch of [60, 56, 35]) {
  const gb = renderGB(one, { pitch, pxm: 96, pad: 0, ss: 3 });
  const bb = alphaBox(gb, gb.albedo);
  const th = pitch * Math.PI / 180;
  near(bb.w, 48, `${pitch}° 宽 = 0.5m × 96px/m`, 1.01);
  near(bb.h, 48 * (Math.cos(th) + Math.sin(th)), `${pitch}° 高 = 0.5m × 96 × (cos+sin)`, 1.51);
  near(gb.meta.footprintM[0], 0.5, `${pitch}° 占地宽 0.5m`);
  near(gb.meta.heightM, 0.5, `${pitch}° 高 0.5m`);
}
const steep = renderGB(one, { pitch: 70, pxm: 96, pad: 0 }), flat = renderGB(one, { pitch: 30, pxm: 96, pad: 0 });
const isTop = (r, g, b) => g > 250 && r > 120 && r < 136;
const isFront = (r, g, b) => b < 16 && r > 120 && r < 136;
ok(countNormal(steep, isTop) > countNormal(flat, isTop), '俯角越陡，屋顶在屏幕上占的像素越多（屋顶展开）');
ok(countNormal(steep, isFront) < countNormal(flat, isFront), '俯角越陡，正面在屏幕上占的像素越少（立面压缩）');
const far = renderGB(one, { pitch: 60, pxm: 20, pad: 0 }), nearPx = renderGB(one, { pitch: 60, pxm: 96, pad: 0 });
near(alphaBox(far, far.albedo).w / alphaBox(nearPx, nearPx.albedo).w, 20 / 96, '距离 = 密度：20px/m 的宽度是 96px/m 的 20/96', 0.06);

/* 2. 四通道同尺寸 + 确定性 */
const cube = new Map();
box(cube, 0, 0, 0, 2, 2, 3, [40, 120, 200]);
box(cube, 2, 0, 1, 1, 4, 1, [200, 60, 40]);
const g1 = renderGB(cube, { pitch: 60, pxm: 96 }), g2 = renderGB(cube, { pitch: 60, pxm: 96 });
ok(g1.W === g2.W && g1.H === g2.H, '两次渲染画布同尺寸');
for (const k of ['albedo', 'preview', 'depth', 'normal', 'mask']) {
  ok(g1[k].length === g1.W * g1.H * 4, `${k} 通道长度 = W×H×4`);
  ok(Buffer.compare(Buffer.from(g1[k]), Buffer.from(g2[k])) === 0, `${k} 通道两次渲染逐字节一致`);
}
ok(JSON.stringify(g1.meta) === JSON.stringify(g2.meta), 'meta 两次渲染一致');

/* 3. 深度方向：顶面上靠前（屏幕下方）的像素比靠后的更近（更白） */
const slab = new Map();
box(slab, 0, 0, 0, 1, 1, 4, [90, 90, 90]);
const g3 = renderGB(slab, { pitch: 60, pxm: 48, pad: 0 });
let frontY = -1, backY = -1;
for (let y = 0; y < g3.H; y++) for (let x = 0; x < g3.W; x++) {
  const i = (y * g3.W + x) * 4;
  if (g3.normal[i + 3] > 200 && g3.normal[i + 1] > 250) { frontY = y; if (backY < 0) backY = y; }
}
ok(frontY > backY && backY >= 0, '能找到顶面像素（法线朝上）');
if (frontY > backY) {
  const cx = Math.floor(g3.W / 2);
  const dFront = g3.depth[(frontY * g3.W + cx) * 4], dBack = g3.depth[(backY * g3.W + cx) * 4];
  ok(dFront > dBack + 40, `顶面前沿应明显比后沿近（深度 ${dFront} vs ${dBack}）`);
}
near(g3.meta.depthFarM - g3.meta.depthNearM, 1.0, '深度范围 = （进深 4 + 高 1）体素 × cos/sin60° × 0.5m = 1m（边缘像素混面，留 3% 容差）', 0.03);

/* 4. 遮挡：前面立一根高柱，后面矮楼的顶面必须被挡掉一部分 */
const back = new Map();
box(back, 0, 0, 2, 2, 1, 2, [60, 200, 90]);
const withPillar = new Map(back);
box(withPillar, 0, 0, 0, 2, 5, 1, [220, 80, 60]);
const gBack = renderGB(back, { pitch: 60, pxm: 48 }), gBoth = renderGB(withPillar, { pitch: 60, pxm: 48, tileM: 6 });
const gBackTile = renderGB(back, { pitch: 60, pxm: 48, tileM: 6 });
ok(countNormal(gBoth, isTop) < countNormal(gBackTile, isTop), '高柱立在前面的那组，后方矮楼的顶面像素更少（被挡住）');
ok(countNormal(gBoth, isFront) > 0, '朝南正面有像素');
ok(gBoth.W === gBackTile.W && gBoth.H === gBackTile.H && gBoth.W === 288, '--tile 固定画布：6m × 48px/m = 288px');

/* 5. 世界原点可反推：pad=0 的单体素，原点落在画布左下角外沿 */
{
  const gb = renderGB(one, { pitch: 60, pxm: 96, pad: 0 });
  near(gb.meta.originPx[0], 0, '原点 x = 0');
  near(gb.meta.originPx[1], 48 * (Math.cos(Math.PI / 3) + Math.sin(Math.PI / 3)), '原点 y = 正面底边所在行', 0.01);
  ok(gb.meta.pxPerMeter === 96 && gb.meta.pitchDeg === 60 && gb.meta.yawDeg === 0 && gb.meta.projection === 'orthographic', 'meta 记录了机位与密度');
}

/* 6. 自带模型全部可渲染，且登记的尺寸非零 */
for (const { id, model } of buildAll()) {
  try {
    const gb = renderGB(model, { pitch: 60, pxm: 48 });
    ok(alphaBox(gb, gb.mask).n > 0, `${id} 有可见像素`);
    ok(gb.meta.footprintM[0] > 0 && gb.meta.footprintM[1] > 0 && gb.meta.heightM > 0, `${id} 的占地/高度非零`);
  } catch (e) {
    failures.push(`${id} 渲染抛异常：${e.message}`);
  }
}

/* 7. 命令行：能落盘；非法机位退出码 2 */
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'gb-'));
  const r = spawnSync(process.execPath, [TOOL, '--out', dir, '--pitch', '56,60', '--pxm', '20', '--passes', 'preview,depth', '--models', 'tree-01'], { encoding: 'utf8' });
  ok(r.status === 0, '命令行渲染退出码 0' + (r.status ? '：' + String(r.stderr).trim() : ''));
  for (const p of [56, 60]) {
    ok(fs.existsSync(path.join(dir, `tree-01-p${p}-x20.preview.png`)) && fs.existsSync(path.join(dir, `tree-01-p${p}-x20.depth.png`)), `落盘 tree-01 p${p} 的 preview 与 depth`);
  }
  ok(!fs.existsSync(path.join(dir, 'tree-01-p60-x20.albedo.png')), '--passes 没选的通道不落盘');
  const meta = JSON.parse(fs.readFileSync(path.join(dir, 'tree-01-p60-x20.gb.json'), 'utf8'));
  ok(meta.schema === 'flux.gbuffer/1' && meta.pxPerMeter === 20 && meta.pitchDeg === 60, 'gb.json 记录密度与机位');
  const bad = spawnSync(process.execPath, [TOOL, '--out', dir, '--pitch', '100'], { encoding: 'utf8' });
  ok(bad.status === 2, '俯角 100° 被拒绝（退出码 2）');
  try { execFileSync('rmdir', ['/s', '/q', dir]); } catch { /* 临时目录清理失败不影响判据 */ }
}

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
