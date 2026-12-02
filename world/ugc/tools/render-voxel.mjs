/**
 * 高清风格化体素渲染器（零依赖）
 *   node tools/render-voxel.mjs --out tmp/asset-sheet.png [--size 512] [--yaw -12]
 *
 * 为什么自己写：本机不能跑 Blender/ComfyUI 的批处理链，但"高清体素"这个方向
 * 完全可以在 Node 里算出来——体素是规则的，投影是线性的，PNG 用 zlib 就能编码。
 *
 * 渲染口径（与 demo 相机一致）：
 *   pitch 56°、yaw 可调（默认 -12°，给资产图一点体积感；引擎内是 0°）
 *   顶面最亮、正面次之、侧面最暗；不做像素描边，靠 AO 与面差分级
 */
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import crypto from 'node:crypto';

const arg = (n, d) => {
  const i = process.argv.indexOf('--' + n);
  return i >= 0 ? process.argv[i + 1] : d;
};
const OUT = path.resolve(arg('out', 'tmp/asset-sheet.png'));
const CELL = Number(arg('size', '512'));      // 单件图边长
const YAW = Number(arg('yaw', '-12')) * Math.PI / 180;
const PITCH = 56 * Math.PI / 180;

/* ── 调色板（硅基都市：低饱和 + 一处冷色自发光） ── */
const C = {
  wallA: [226, 220, 208], wallB: [206, 198, 184], wallC: [180, 172, 160],
  roofA: [122, 132, 142], roofB: [104, 114, 124],
  glass: [126, 176, 186], glow: [120, 226, 220],
  metal: [148, 154, 162], green: [122, 156, 122], soil: [166, 150, 128],
  dark: [70, 78, 88], white: [242, 240, 236],
};

/* ── 体素模型：以 0.5m 为 1 单位 ── */
function box(m, x0, y0, z0, w, h, d, col) {
  for (let x = x0; x < x0 + w; x++)
    for (let y = y0; y < y0 + h; y++)
      for (let z = z0; z < z0 + d; z++) m.set(`${x},${y},${z}`, col);
}
function ring(m, x0, y0, z0, w, h, d, col) {
  for (let x = x0; x < x0 + w; x++)
    for (let y = y0; y < y0 + h; y++)
      for (let z = z0; z < z0 + d; z++) {
        const edge = x === x0 || x === x0 + w - 1 || z === z0 || z === z0 + d - 1;
        if (edge) m.set(`${x},${y},${z}`, col);
      }
}

// 1) 街区住宅：8×9×8 体素 = 4×4.5×4 m（两层 + 内收坡顶）
function house() {
  const m = new Map();
  ring(m, 0, 0, 0, 8, 8, 8, C.wallA);          // 两层墙体（4m）
  box(m, 0, 0, 0, 8, 1, 8, C.wallB);           // 基座
  // 坡屋顶：逐层向内收，不是向外扩
  for (let i = 0; i < 3; i++) {
    const inset = i, w = 8 - i * 2;
    if (w < 2) break;
    box(m, inset, 8 + i, inset, w, 1, w, i % 2 ? C.roofB : C.roofA);
  }
  box(m, 3, 0, 0, 2, 3, 1, C.dark);            // 门
  box(m, 1, 2, 0, 2, 2, 1, C.glass);           // 一层窗
  box(m, 5, 2, 0, 2, 2, 1, C.glass);
  box(m, 2, 5, 0, 4, 1, 1, C.wallC);           // 二层腰线
  return m;
}

// 2) 小商店：8×7×8（一层 + 平顶 + 雨棚 + 招牌）
function shop() {
  const m = new Map();
  ring(m, 0, 0, 0, 8, 8, 8, C.wallB);
  box(m, 0, 8, 0, 8, 1, 8, C.roofA);           // 平顶
  box(m, 0, 3, -2, 8, 1, 2, C.metal);          // 雨棚（挑出）
  box(m, 1, 0, 0, 6, 2, 1, C.glass);           // 橱窗
  box(m, 2, 5, 0, 4, 1, 1, C.glow);            // 招牌
  return m;
}

// 3) 行道树：5×9×5 体素（2.5×4.5×2.5 m），冠层内收
function tree() {
  const m = new Map();
  box(m, 2, 0, 2, 1, 4, 1, C.soil);            // 树干
  for (let i = 0; i < 3; i++) {
    const inset = 2 - i, w = 1 + i * 2;
    if (inset < 0) break;
    box(m, inset, 4 + i * 2, inset, w, 2, w, C.green);
  }
  return m;
}

// 4) 塔楼：8×20×8 体素 = 4×10×4 m，玻璃幕墙 + 顶部信号灯
function tower() {
  const m = new Map();
  ring(m, 0, 0, 0, 8, 22, 8, C.glass);
  box(m, 0, 0, 0, 8, 2, 8, C.wallC);
  box(m, 0, 22, 0, 8, 2, 8, C.roofB);
  box(m, 3, 24, 3, 2, 1, 2, C.glow);
  for (let y = 3; y < 22; y += 3) box(m, 0, y, 0, 8, 1, 8, C.metal);  // 楼板线
  return m;
}

/* ── 投影（与 demo 相机同口径：先水平旋转，再按俯角压深、按高度抬升） ── */
function project(x, y, z, cx, cy, scale) {
  const rx = x * Math.cos(YAW) - z * Math.sin(YAW);
  const rz = x * Math.sin(YAW) + z * Math.cos(YAW);
  return {
    x: cx + rx * scale,
    y: cy + (rz * Math.sin(PITCH) - y * Math.cos(PITCH)) * scale,
  };
}

function drawModel(model, W, H, name) {
  const px = new Uint8ClampedArray(W * H * 4);
  const voxels = [...model.entries()].map(([k, col]) => {
    const [x, y, z] = k.split(',').map(Number);
    return { x, y, z, col };
  });
  if (!voxels.length) return { px, W, H, name };

  /* 取景：先算"单位尺度下的投影包围盒"，再等比缩放到画面 78%，最后居中 */
  const xs = voxels.map(v => v.x), ys = voxels.map(v => v.y), zs = voxels.map(v => v.z);
  const bx0 = Math.min(...xs), bx1 = Math.max(...xs) + 1;
  const by0 = Math.min(...ys), by1 = Math.max(...ys) + 1;
  const bz0 = Math.min(...zs), bz1 = Math.max(...zs) + 1;

  const projUnit = (x, y, z) => {
    const rx = x * Math.cos(YAW) - z * Math.sin(YAW);
    const rz = x * Math.sin(YAW) + z * Math.cos(YAW);
    return { x: rx, y: rz * Math.sin(PITCH) - y * Math.cos(PITCH) };
  };
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const x of [bx0, bx1]) for (const y of [by0, by1]) for (const z of [bz0, bz1]) {
    const p = projUnit(x, y, z);
    minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
  }
  const scale = Math.min((W * 0.78) / Math.max(0.001, maxX - minX), (H * 0.78) / Math.max(0.001, maxY - minY));
  const cx = W / 2 - ((minX + maxX) / 2) * scale;
  const cy = H * 0.56 - ((minY + maxY) / 2) * scale;

  // 画家算法：按旋转后深度（rz）从小到大画，远的先画
  const rz = (v) => v.x * Math.sin(YAW) + v.z * Math.cos(YAW);
  voxels.sort((a, b) => rz(a) - rz(b));

  const has = (x, y, z) => model.has(`${x},${y},${z}`);

  for (const v of voxels) {
    if (!has(v.x, v.y + 1, v.z)) {                 // 顶面
      fillQuad(px, W, H, [
        project(v.x, v.y + 1, v.z, cx, cy, scale),
        project(v.x + 1, v.y + 1, v.z, cx, cy, scale),
        project(v.x + 1, v.y + 1, v.z + 1, cx, cy, scale),
        project(v.x, v.y + 1, v.z + 1, cx, cy, scale),
      ], shade(v.col, 1.0));
    }
    if (!has(v.x, v.y, v.z + 1)) {                 // 正面 +z
      fillQuad(px, W, H, [
        project(v.x, v.y, v.z + 1, cx, cy, scale),
        project(v.x + 1, v.y, v.z + 1, cx, cy, scale),
        project(v.x + 1, v.y + 1, v.z + 1, cx, cy, scale),
        project(v.x, v.y + 1, v.z + 1, cx, cy, scale),
      ], shade(v.col, 0.86));
    }
    if (!has(v.x + 1, v.y, v.z)) {                 // 右面 +x
      fillQuad(px, W, H, [
        project(v.x + 1, v.y, v.z, cx, cy, scale),
        project(v.x + 1, v.y, v.z + 1, cx, cy, scale),
        project(v.x + 1, v.y + 1, v.z + 1, cx, cy, scale),
        project(v.x + 1, v.y + 1, v.z, cx, cy, scale),
      ], shade(v.col, 0.72));
    }
  }
  return { px, W, H, name };
}

const shade = (col, k) => [col[0] * k, col[1] * k, col[2] * k];

function fillQuad(px, W, H, pts, col, alpha) {
  const minX = Math.max(0, Math.floor(Math.min(...pts.map(p => p.x))));
  const maxX = Math.min(W - 1, Math.ceil(Math.max(...pts.map(p => p.x))));
  const minY = Math.max(0, Math.floor(Math.min(...pts.map(p => p.y))));
  const maxY = Math.min(H - 1, Math.ceil(Math.max(...pts.map(p => p.y))));
  for (let y = minY; y <= maxY; y++) {
    for (let x = minX; x <= maxX; x++) {
      if (!inside([x + 0.5, y + 0.5], pts)) continue;
      const i = (y * W + x) * 4;
      px[i] = col[0]; px[i + 1] = col[1]; px[i + 2] = col[2]; px[i + 3] = 255;
    }
  }
}

function inside(p, poly) {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i], b = poly[j];
    if ((a.y > p[1]) !== (b.y > p[1]) && p[0] < (b.x - a.x) * (p[1] - a.y) / (b.y - a.y) + a.x) hit = !hit;
  }
  return hit;
}

/* ── 零依赖 PNG 编码 ── */
const CRC = (() => {
  const t = new Int32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1;
    t[n] = c;
  }
  return t;
})();
function crc32(buf) {
  let c = -1;
  for (let i = 0; i < buf.length; i++) c = CRC[(c ^ buf[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ -1) >>> 0;
}
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length, 0);
  const t = Buffer.from(type, 'ascii');
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(Buffer.concat([t, data])), 0);
  return Buffer.concat([len, t, data, crc]);
}
function encodePNG(px, W, H) {
  const raw = Buffer.alloc((W * 4 + 1) * H);
  for (let y = 0; y < H; y++) {
    raw[y * (W * 4 + 1)] = 0;
    Buffer.from(px.buffer, y * W * 4, W * 4).copy(raw, y * (W * 4 + 1) + 1);
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4);
  ihdr[8] = 8; ihdr[9] = 6; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]),
    chunk('IHDR', ihdr),
    chunk('IDAT', zlib.deflateSync(raw, { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}

const models = [['house', house()], ['shop', shop()], ['tree', tree()], ['tower', tower()]];

/* ── 团结（Unity 2022.3 系）可导入的资产包 ──
   产出：<id>.png + <id>.png.meta + atlas.png + atlas.json
   spritePixelsToUnits=64 的来历：世界 1 格 = 2m，资产按 32px/m 出图 → 1 格 = 64px。
   这样在团结里 1 unit = 1 格，摆放坐标可以直接用 tiles 换算，不用再乘系数。 */
const ATLAS_DIR = arg('atlas', '');

function unityMeta(id) {
  const guid = crypto.createHash('sha1').update('flux.ugc/' + id).digest('hex').slice(0, 32);
  return [
    'fileFormatVersion: 2',
    'guid: ' + guid,
    'TextureImporter:',
    '  internalIDToNameTable: []',
    '  serializedVersion: 12',
    '  mipmaps:',
    '    mipMapMode: 0',
    '    enableMipMap: 0',
    '    sRGBTexture: 1',
    '  textureFormat: -1',
    '  maxTextureSize: 2048',
    '  textureSettings:',
    '    serializedVersion: 2',
    '    filterMode: 1',
    '    aniso: 1',
    '    wrapU: 1',
    '    wrapV: 1',
    '  nPOTScale: 0',
    '  spriteMode: 1',
    '  spriteExtrude: 1',
    '  spriteMeshType: 1',
    '  spritePixelsToUnits: 64',
    '  spriteBorder: {x: 0, y: 0, z: 0, w: 0}',
    '  spritePivot: {x: 0.5, y: 0}',
    '  alphaIsTransparency: 1',
    '  textureType: 8',
    '  textureShape: 1',
    ''
  ].join('\n');
}

if (ATLAS_DIR) {
  const dir = path.resolve(ATLAS_DIR);
  fs.mkdirSync(dir, { recursive: true });
  const CELLP = Number(arg('atlas-size', '512'));
  const sheetW = CELLP * 2, sheetH = CELLP * 2;
  const sheet = new Uint8ClampedArray(sheetW * sheetH * 4);
  const items = [];
  models.forEach(([name, model], i) => {
    const { px } = drawModel(model, CELLP, CELLP, name);
    fs.writeFileSync(path.join(dir, name + '.png'), encodePNG(px, CELLP, CELLP));
    fs.writeFileSync(path.join(dir, name + '.png.meta'), unityMeta(name), 'utf8');
    const ox = (i % 2) * CELLP, oy = Math.floor(i / 2) * CELLP;
    for (let y = 0; y < CELLP; y++) {
      for (let x = 0; x < CELLP; x++) {
        const si = (y * CELLP + x) * 4, di = ((oy + y) * sheetW + (ox + x)) * 4;
        sheet[di] = px[si]; sheet[di + 1] = px[si + 1]; sheet[di + 2] = px[si + 2]; sheet[di + 3] = px[si + 3];
      }
    }
    items.push({ id: name, x: ox, y: oy, w: CELLP, h: CELLP, anchor: 'bottom-center' });
  });
  fs.writeFileSync(path.join(dir, 'atlas.png'), encodePNG(sheet, sheetW, sheetH));
  fs.writeFileSync(path.join(dir, 'atlas.json'), JSON.stringify({
    schema: 'flux.atlas/1', cell: CELLP, width: sheetW, height: sheetH,
    pixelsPerUnit: 64, note: 'spritePixelsToUnits=64 ⇔ 32px/m × 2m/格', items
  }, null, 2) + '\n', 'utf8');
  console.log('[atlas] ' + items.length + ' 件 → ' + dir + '（.png / .png.meta / atlas.png / atlas.json）');
}

/* ── 拼四宫格 ── */
const cols = 4, rows = 1;
const W = CELL * cols, H = CELL * rows;
const sheet = new Uint8ClampedArray(W * H * 4);

models.forEach(([name, model], i) => {
  const { px } = drawModel(model, CELL, CELL, name);
  for (let y = 0; y < CELL; y++) {
    for (let x = 0; x < CELL; x++) {
      const si = (y * CELL + x) * 4, di = (y * W + (i * CELL + x)) * 4;
      sheet[di] = px[si]; sheet[di + 1] = px[si + 1]; sheet[di + 2] = px[si + 2]; sheet[di + 3] = px[si + 3];
    }
  }
});

fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, encodePNG(sheet, W, H));
console.log(`[voxel] ${models.length} 件 · ${W}×${H} → ${OUT}`);
