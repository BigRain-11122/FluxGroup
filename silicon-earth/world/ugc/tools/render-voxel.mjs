/**
 * 高清风格化体素渲染器（零依赖）
 *   node tools/render-voxel.mjs --out tmp/asset-sheet.png [--size 512] [--yaw 25]
 *   node tools/render-voxel.mjs --atlas assets/voxel   # 逐件 PNG/meta + atlas.png + atlas.json
 *
 * 为什么自己写：本机不能跑 Blender/ComfyUI 的批处理链，但"高清体素"这个方向
 * 完全可以在 Node 里算出来——体素是规则的，投影是线性的，PNG 用 zlib 就能编码。
 *
 * 几何来自 tools/voxel-models.mjs（模型表 / art 推导 / 图集排布同源）；
 * 投影、光栅与 PNG 编码来自 tools/voxel-render.mjs（M38 抽出，俯角对照图共用同一套）；
 * 本文件只负责参数解析与落盘。
 *
 * 渲染口径（2026-12-05 群审重构后与 D18 定版一致）：
 *   pitch 55°、yaw 25°（25° 只作投影，世界朝向仍限 0/90/180/270）
 *   96 px/m、12m 块 = 1152px、PPU 96（1 引擎单位 = 1 米）
 *   顶面最亮、正面次之、侧面最暗；不做像素描边，靠 AO 与面差分级
 *   取景按 bottom-center：把投影包围盒的底边压到 94% 高度线
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { MODELS, buildAll, atlasLayout, atlasManifest } from './voxel-models.mjs';
import { drawModel, encodePNG } from './voxel-render.mjs';

const arg = (n, d) => {
  const i = process.argv.indexOf('--' + n);
  return i >= 0 ? process.argv[i + 1] : d;
};
const OUT = path.resolve(arg('out', 'tmp/asset-sheet.png'));
const CELL = Number(arg('size', '512'));      // 旧资产图集口径；96px/m 重烘属群审 R5
const YAW = Number(arg('yaw', '25')) * Math.PI / 180;
const PITCH = 55 * Math.PI / 180;

const BUILT = buildAll();

/* ── 团结（Unity 2022.3 系）可导入的资产包 ──
   产出：<id>.png + <id>.png.meta + atlas.png + atlas.json
   机位已按 D18（55/25）修；像素/PPU 元数据仍沿用已落盘资产的旧口径，
   待群审 R5「新基线重烘」统一到 96px/m / PPU96，届时同步改这里与 test/unit/asset-atlas.mjs。 */
function withUnits(manifest, cell, tileM = 12) {
  const pxPerMeter = Math.round(cell / tileM);
  return Object.assign({}, manifest, {
    unit: 'tile-meters',
    tileMeters: tileM,
    pixelsPerMeter: pxPerMeter,
    pixelsPerUnit: pxPerMeter * 2,
    unitNote: 'pixelsPerUnit = pixelsPerMeter × 2（旧资产口径；R5 重烘后改为 ×1）'
  });
}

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
    '    enableMipMap: 1',
    '    sRGBTexture: 1',
    '  textureFormat: -1',
    '  maxTextureSize: 4096',
    '  textureSettings:',
    '    serializedVersion: 2',
    '    filterMode: 2',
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
  const CELLP = Number(arg('atlas-size', String(CELL)));
  const layout = atlasLayout(BUILT.length, CELLP);
  const sheetW = layout.width, sheetH = layout.height;
  const sheet = new Uint8ClampedArray(sheetW * sheetH * 4);

  BUILT.forEach(({ id, model }, i) => {
    const { px } = drawModel(model, CELLP, CELLP, { pitch: PITCH, yaw: YAW, bottom: 0.94, name: id });
    fs.writeFileSync(path.join(dir, id + '.png'), encodePNG(px, CELLP, CELLP));
    fs.writeFileSync(path.join(dir, id + '.png.meta'), unityMeta(id), 'utf8');
    const ox = (i % layout.cols) * CELLP;
    const oy = Math.floor(i / layout.cols) * CELLP;
    for (let y = 0; y < CELLP; y++) {
      for (let x = 0; x < CELLP; x++) {
        const si = (y * CELLP + x) * 4, di = ((oy + y) * sheetW + (ox + x)) * 4;
        sheet[di] = px[si]; sheet[di + 1] = px[si + 1]; sheet[di + 2] = px[si + 2]; sheet[di + 3] = px[si + 3];
      }
    }
  });

  fs.writeFileSync(path.join(dir, 'atlas.png'), encodePNG(sheet, sheetW, sheetH));
  fs.writeFileSync(path.join(dir, 'atlas.json'),
    JSON.stringify(withUnits(atlasManifest(MODELS, CELLP), CELLP), null, 2) + '\n', 'utf8');
  console.log('[atlas] ' + BUILT.length + ' 件 → ' + dir + '（.png / .png.meta / atlas.png / atlas.json）');
}

/* ── 拼联系表 ── */
const cols = Math.min(4, Math.max(1, BUILT.length));
const rows = Math.max(1, Math.ceil(BUILT.length / cols));
const W = CELL * cols, H = CELL * rows;
const sheet = new Uint8ClampedArray(W * H * 4);

BUILT.forEach(({ id, model }, i) => {
  const { px } = drawModel(model, CELL, CELL, { pitch: PITCH, yaw: YAW, bottom: 0.94, name: id });
  const ox = (i % cols) * CELL;
  const oy = Math.floor(i / cols) * CELL;
  for (let y = 0; y < CELL; y++) {
    for (let x = 0; x < CELL; x++) {
      const si = (y * CELL + x) * 4, di = ((oy + y) * W + (ox + x)) * 4;
      sheet[di] = px[si]; sheet[di + 1] = px[si + 1]; sheet[di + 2] = px[si + 2]; sheet[di + 3] = px[si + 3];
    }
  }
});

fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, encodePNG(sheet, W, H));
console.log(`[voxel] ${BUILT.length} 件 · ${W}×${H} → ${OUT}`);
