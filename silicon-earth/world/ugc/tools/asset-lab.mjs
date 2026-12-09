/**
 * 单件调优台（Asset Lab）
 *   node tools/asset-lab.mjs --id repair --out tmp/lab-repair.png [--size 320]
 *
 * 一次只做一件：把同一资产的 3 个体量方案并排画出来，先选剪影，再谈细节。
 * 不做批量——批量出图会把"体量错了"的资产复制 40 份。
 */
import fs from 'node:fs';
import path from 'node:path';
import { drawModel, encodePNG } from './voxel-render.mjs';

const arg = (n, d) => {
  const i = process.argv.indexOf('--' + n);
  return i >= 0 ? process.argv[i + 1] : d;
};

const C = {
  wall: [222, 214, 200], wall2: [198, 189, 174], wall3: [170, 162, 148],
  roof: [116, 126, 136], roof2: [96, 106, 116], metal: [146, 152, 160],
  glass: [122, 172, 182], glow: [122, 226, 220], dark: [66, 74, 84],
  wood: [164, 132, 96], green: [120, 154, 120],
};
// 1 体素 = 0.5m；2×2 格（4×4m）= 8×8 体素
const box = (m, x0, y0, z0, w, h, d, col) => {
  for (let x = x0; x < x0 + w; x++)
    for (let y = y0; y < y0 + h; y++)
      for (let z = z0; z < z0 + d; z++) m.set(`${x},${y},${z}`, col);
};
const shell = (m, x0, y0, z0, w, h, d, col) => {
  for (let x = x0; x < x0 + w; x++)
    for (let y = y0; y < y0 + h; y++)
      for (let z = z0; z < z0 + d; z++) {
        if (x === x0 || x === x0 + w - 1 || z === z0 || z === z0 + d - 1) m.set(`${x},${y},${z}`, col);
      }
};

/* 首街主角：维修店。三个体量方案（不是三个配色） */
// v1 单层长条：3m 高、平顶、正面大卷帘
function repairV1() {
  const m = new Map();
  box(m, 0, 0, 0, 8, 6, 8, C.wall);
  box(m, 0, 0, 0, 8, 1, 8, C.wall2);
  box(m, 0, 6, 0, 8, 1, 8, C.roof);
  box(m, 1, 0, 7, 4, 3, 1, C.metal);        // 卷帘门（临街面 z=7）
  box(m, 6, 2, 7, 2, 1, 1, C.glow);         // 小灯箱
  return m;
}
// v2 双层 + 前雨棚：给街面"厚度"，让人能站在檐下
function repairV2() {
  const m = new Map();
  box(m, 0, 0, 0, 8, 10, 8, C.wall);
  box(m, 0, 0, 0, 8, 1, 8, C.wall2);
  box(m, 0, 10, 0, 8, 1, 8, C.roof);
  box(m, 0, 5, 0, 8, 1, 8, C.wall3);        // 腰线
  box(m, 0, 3, 6, 8, 1, 2, C.metal);        // 雨棚挑向街面
  box(m, 1, 0, 7, 4, 3, 1, C.metal);        // 卷帘
  box(m, 1, 7, 7, 2, 1, 1, C.glass);        // 二层窗
  box(m, 5, 7, 7, 2, 1, 1, C.glass);
  box(m, 3, 4, 7, 2, 1, 1, C.glow);         // 招牌
  return m;
}
// v3 双层 + 坡屋顶 + 侧门 + 货箱：更像"有人在干活"的店
function repairV3() {
  const m = new Map();
  box(m, 0, 0, 0, 8, 10, 8, C.wall);
  box(m, 0, 0, 0, 8, 1, 8, C.wall2);
  // 两坡屋顶：中间留脊
  for (let i = 0; i < 4; i++) {
    const w = 8 - i * 2;
    if (w < 2) break;
    box(m, i, 10 + i * 2, 0, w, 2, 8, C.roof2);
  }
  box(m, 0, 4, 0, 8, 1, 8, C.wall3);
  box(m, 1, 0, 7, 3, 3, 1, C.metal);        // 卷帘
  box(m, 6, 0, 7, 2, 3, 1, C.wood);         // 侧门（木）
  box(m, 1, 6, 7, 2, 1, 1, C.glass);
  box(m, 4, 6, 7, 3, 1, 1, C.glass);
  box(m, 0, 0, 8, 2, 1, 2, C.wood);         // 门口货箱（檐外）
  box(m, 2, 0, 8, 1, 1, 1, C.green);
  return m;
}

const VARIANTS = {
  repair: [
    ['v1 单层长条', repairV1()],
    ['v2 双层+雨棚', repairV2()],
    ['v3 双层+坡顶+货箱', repairV3()],
  ],
};

const id = arg('id', 'repair');
const CELL = Number(arg('size', '320'));
const OUT = path.resolve(arg('out', `tmp/lab-${id}.png`));
const list = VARIANTS[id];
if (!list) { console.error('no such asset: ' + id); process.exit(1); }

const W = CELL * list.length, H = CELL;
const sheet = new Uint8ClampedArray(W * H * 4);
list.forEach(([label, model], i) => {
  // 注意 yaw 的符号：这个渲染器只画 +z 面，yaw 为负时相机会落到 -z 侧，
  // 结果就是"看得见屋内、看不见临街墙"。默认走 +16（相机在 +z 侧，正对店面）。
  const { px } = drawModel(model, CELL, CELL, { pitch: 56, yaw: Number(arg('yaw', '16')), bottom: 0.94, name: label });
  for (let y = 0; y < CELL; y++) {
    for (let x = 0; x < CELL; x++) {
      const si = (y * CELL + x) * 4, di = (y * W + (i * CELL + x)) * 4;
      sheet[di] = px[si]; sheet[di + 1] = px[si + 1]; sheet[di + 2] = px[si + 2]; sheet[di + 3] = px[si + 3];
    }
  }
  console.log(`${i + 1}. ${label}`);
});
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, encodePNG(sheet, W, H));
console.log('[lab] ' + list.length + ' 版 → ' + OUT);
