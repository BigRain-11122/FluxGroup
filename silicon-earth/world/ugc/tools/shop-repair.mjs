#!/usr/bin/env node
/**
 * shop-repair.mjs —— 第一块门面：「雨后刚恢复营业的硅基居民维修铺」
 * 同一实例输出四态：灰模（结构）/ 正午 / 夜间 / 雨后；外加 4K 局部。
 *
 * 只用三种材料（陶瓷外壳 / 金属内衬 / 检修罩）+ 状态光；地面留安静区。
 * 用法：node tools/shop-repair.mjs [--quick]
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { facadeWall, awningSpan, serviceBracket, sidewalk, resident, merge, MATS } from './components.mjs';
import { renderScene, writeChannels } from './render3.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'assets', 'ai', 'shop-repair');
fs.mkdirSync(OUT, { recursive: true });

const wall = facadeWall({
  widthM: 12, heightM: 4.2, thickM: 0.75, corner: true,
  recess: { xM: 4.5, widthM: 3.0, heightM: 2.6, depthM: 0.75 },
});
const awning = awningSpan({ x0M: 3.0, lengthM: 6.0, depthM: 2.5, riseM: 2.6 });
const bracket = serviceBracket({ xM: 7.7, yM: 0.95, widthM: 0.75, depthM: 0.5 });
const walk = sidewalk({ widthM: 12, depthM: 3, curbM: 0.15 });
const who = resident({ xM: 5.6, zM: 1.7 });

const scene = merge(wall, awning, bracket, walk, who);

/* ── 相邻关系自检（不是六个一米盒子） ── */
const kinds = scene.parts.reduce((m, p) => (m[p.kind] = (m[p.kind] || 0) + 1, m), {});
const awn = awning.parts;
const endcaps = awn.filter(p => p.kind === 'endcap').length;
const cornice = awn.filter(p => p.kind === 'cornice').length;
// 跨中是否出现竖向支撑（y 低于檐口、位于跨度内部、且从地到顶的柱）
const midPosts = [];
for (let x = 4; x <= 44; x++) { // 1..11m，排除两端
  let column = true;
  for (let y = 0; y < 10; y++) if (!awning.model.has(`${x},${y},0`)) { column = false; break; }
  if (column) midPosts.push(x);
}
console.log(`[shop] parts=${JSON.stringify(kinds)}`);
console.log(`[shop] 雨棚 endcaps=${endcaps} cornice=${cornice} 跨中竖柱=${midPosts.length}`);
if (endcaps !== 2 || cornice !== 1 || midPosts.length !== 0) {
  console.error('[shop] 相邻关系不成立：端盖必须 2、檐口连续 1 段、跨中不得有竖柱');
  process.exit(1);
}

/* ── 四态渲染 ── */
const quick = process.argv.includes('--quick');
const W = quick ? 960 : 1920;
const H = quick ? 540 : 1080;
const PXM = W / 46.2222; // 定版视宽 46.22m → 1080p 时 41.54 px/m

const shots = [
  { name: 'GREY', o: { grey: true, sun: [-0.35, 0.85, 0.4], exposure: 1.0 } },
  { name: 'NOON', o: { sun: [-0.35, 0.88, 0.42], exposure: 1.05, skyBase: 0.24 } },
  { name: 'NIGHT', o: { sun: [0.25, 0.35, -0.5], exposure: 1.5, skyBase: 0.05, tint: [0.82, 0.92, 1.15], specGain: 1.4 } },
  { name: 'RAIN', o: { sun: [-0.55, 0.45, 0.55], exposure: 1.1, skyBase: 0.12, tint: [0.86, 0.94, 1.05], specGain: 2.2 } },
];

let bevelPixels = 0, hitPixels = 0;
for (const s of shots) {
  const t0 = Date.now();
  const res = renderScene(scene.model, { pxm: PXM, width: W, height: H, target: [6.0, 1.15, -3.2], ...s.o });
  writeChannels(res, OUT, `SHOP-${s.name}-1080p`);
  // 法线连续性：统计“非轴对齐”像素（倒角/侧墙处的连续法线）
  if (s.name === 'NOON') {
    const nb = res.channels.normal;
    for (let i = 0; i < nb.length; i += 4) {
      if (nb[i + 3] === 0) continue;
      hitPixels++;
      const nx = nb[i] / 255 * 2 - 1, ny = nb[i + 1] / 255 * 2 - 1, nz = nb[i + 2] / 255 * 2 - 1;
      const maxAxis = Math.max(Math.abs(nx), Math.abs(ny), Math.abs(nz));
      if (maxAxis < 0.96) bevelPixels++;
    }
  }
  console.log(`[shop] ${s.name} ${W}×${H} pxm=${PXM.toFixed(2)} ${(Date.now() - t0) / 1000}s`);
}
console.log(`[shop] 连续法线像素占比 ${(100 * bevelPixels / Math.max(1, hitPixels)).toFixed(1)}%（>0 才证明倒角/侧墙有方向采样）`);

/* 4K 局部：门洞 + 托架 */
if (!quick) {
  const crop = renderScene(scene.model, {
    pxm: 96, width: 1200, height: 800,
    target: [6.2, 1.25, 1.0], sun: [-0.35, 0.88, 0.42], skyBase: 0.24, exposure: 1.05,
  });
  writeChannels(crop, OUT, 'SHOP-NOON-4K-crop');
  console.log('[shop] 4K 局部 1200×800 @96px/m 完成');
}

console.log(`[shop] 输出 ${path.relative(ROOT, OUT).replace(/\\/g, '/')}`);
console.log(`[shop] 设计约束：门洞 1.6×2.2m → 1080p 约 ${Math.round(1.6 * PXM)}×${Math.round(2.2 * Math.cos(Math.PI * 55 / 180) * PXM)} px（高按 cos55 压缩）；招牌字高 ≥0.6m → ${Math.round(0.6 * PXM)} px`);
