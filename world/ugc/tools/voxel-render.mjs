/**
 * 体素渲染共用件（M38 从 tools/render-voxel.mjs 抽出）
 *
 * 为什么抽出：俯角对照图（tools/camera-sheet.mjs）必须与图集出图共用同一套投影、
 * 光栅与 PNG 编码——两张 sheet 之间只允许"pitch 不同"这一个变量，否则对照结论会掺进
 * "渲染器不一样"的噪声。
 *
 * 本文件只放纯函数（投影 → 面片光栅 → PNG 编码），不做参数解析、不落盘：
 *   drawModel(model, W, H, { pitch, yaw, bottom, name }) → { px, W, H, name }
 *   encodePNG(px, W, H) → Buffer
 *
 * 渲染口径（与 demo 相机一致）：
 *   顶面最亮 1.0、正面 +z 0.86、右面 +x 0.72；不做描边，靠面差分级
 *   取景按 bottom-center：投影包围盒底边压到 bottom×H 高度线（默认 0.94）
 */
import zlib from 'node:zlib';

/** 单个点：先水平旋转（yaw），再按俯角压深、按高度抬升 */
export function projectPoint(x, y, z, pitch, yaw, cx, cy, scale) {
  const rx = x * Math.cos(yaw) - z * Math.sin(yaw);
  const rz = x * Math.sin(yaw) + z * Math.cos(yaw);
  return {
    x: cx + rx * scale,
    y: cy + (rz * Math.sin(pitch) - y * Math.cos(pitch)) * scale,
  };
}

function shade(col, k) {
  return [col[0] * k, col[1] * k, col[2] * k];
}

function inside(p, poly) {
  let hit = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i], b = poly[j];
    if ((a.y > p[1]) !== (b.y > p[1]) && p[0] < (b.x - a.x) * (p[1] - a.y) / (b.y - a.y) + a.x) hit = !hit;
  }
  return hit;
}

function fillQuad(px, W, H, pts, col) {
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

/**
 * 把一件体素模型画进 W×H 的透明画布
 * @param {Map<string, number[]>} model 体素表 "x,y,z" → rgb
 * @param {number} W @param {number} H
 * @param {{pitch:number, yaw?:number, bottom?:number, name?:string}} opts pitch/yaw 单位弧度
 * @returns {{ px: Uint8ClampedArray, W: number, H: number, name: string }}
 */
export function drawModel(model, W, H, { pitch, yaw = 0, bottom = 0.94, name = '' } = {}) {
  const px = new Uint8ClampedArray(W * H * 4);
  const voxels = [...model.entries()].map(([k, col]) => {
    const [x, y, z] = k.split(',').map(Number);
    return { x, y, z, col };
  });
  if (!voxels.length) return { px, W, H, name };

  /* 取景：先算"单位尺度下的投影包围盒"，再把底边压到 bottom 高度线、水平居中 */
  const xs = voxels.map(v => v.x), ys = voxels.map(v => v.y), zs = voxels.map(v => v.z);
  const bx0 = Math.min(...xs), bx1 = Math.max(...xs) + 1;
  const by0 = Math.min(...ys), by1 = Math.max(...ys) + 1;
  const bz0 = Math.min(...zs), bz1 = Math.max(...zs) + 1;

  const projUnit = (x, y, z) => {
    const rx = x * Math.cos(yaw) - z * Math.sin(yaw);
    const rz = x * Math.sin(yaw) + z * Math.cos(yaw);
    return { x: rx, y: rz * Math.sin(pitch) - y * Math.cos(pitch) };
  };
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const x of [bx0, bx1]) for (const y of [by0, by1]) for (const z of [bz0, bz1]) {
    const p = projUnit(x, y, z);
    minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x);
    minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y);
  }
  const padX = W * 0.08;
  const scale = Math.min(
    (W - 2 * padX) / Math.max(0.001, maxX - minX),
    (H * 0.88) / Math.max(0.001, maxY - minY),
  );
  const cx = W / 2 - ((minX + maxX) / 2) * scale;
  const cy = H * bottom - maxY * scale;   // 投影底边贴 height 线（bottom-center 枢轴不落半空）

  // 画家算法：按旋转后深度（rz）从小到大画，远的先画
  const rz = (v) => v.x * Math.sin(yaw) + v.z * Math.cos(yaw);
  voxels.sort((a, b) => rz(a) - rz(b));

  const has = (x, y, z) => model.has(`${x},${y},${z}`);

  for (const v of voxels) {
    if (!has(v.x, v.y + 1, v.z)) {                 // 顶面
      fillQuad(px, W, H, [
        projectPoint(v.x, v.y + 1, v.z, pitch, yaw, cx, cy, scale),
        projectPoint(v.x + 1, v.y + 1, v.z, pitch, yaw, cx, cy, scale),
        projectPoint(v.x + 1, v.y + 1, v.z + 1, pitch, yaw, cx, cy, scale),
        projectPoint(v.x, v.y + 1, v.z + 1, pitch, yaw, cx, cy, scale),
      ], shade(v.col, 1.0));
    }
    if (!has(v.x, v.y, v.z + 1)) {                 // 正面 +z
      fillQuad(px, W, H, [
        projectPoint(v.x, v.y, v.z + 1, pitch, yaw, cx, cy, scale),
        projectPoint(v.x + 1, v.y, v.z + 1, pitch, yaw, cx, cy, scale),
        projectPoint(v.x + 1, v.y + 1, v.z + 1, pitch, yaw, cx, cy, scale),
        projectPoint(v.x, v.y + 1, v.z + 1, pitch, yaw, cx, cy, scale),
      ], shade(v.col, 0.86));
    }
    if (!has(v.x + 1, v.y, v.z)) {                 // 右面 +x
      fillQuad(px, W, H, [
        projectPoint(v.x + 1, v.y, v.z, pitch, yaw, cx, cy, scale),
        projectPoint(v.x + 1, v.y, v.z + 1, pitch, yaw, cx, cy, scale),
        projectPoint(v.x + 1, v.y + 1, v.z + 1, pitch, yaw, cx, cy, scale),
        projectPoint(v.x + 1, v.y + 1, v.z, pitch, yaw, cx, cy, scale),
      ], shade(v.col, 0.72));
    }
  }
  return { px, W, H, name };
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

export function crc32(buf) {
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

/** RGBA 像素 → PNG 缓冲（8bit / color type 6 / 无交错） */
export function encodePNG(px, W, H) {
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
