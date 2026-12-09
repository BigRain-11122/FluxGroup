#!/usr/bin/env node
/**
 * palette.mjs —— style.json 的可机读调色板派生（体素原生主产线 L3）
 *
 * 唯一风格源是 ../style.json（废土轻科幻 / 二次元配色 / 厚重笔触 / 卡通 PBR）。
 * 本模块只读取并派生，不回写风格文件：
 *   - 48 个颜色角色（9 个 paletteRoles 家族 × 5 变体 + 3 个中性/氧化角色），落在 raster.colorRoles 48–64 内
 *   - 每角色 4 档笔触明度（3–5 之间）→ 192 个像素色，正好是 raster.pixelColors.target
 *   - 体素材质键 → 颜色角色的固定映射：材质通道灰度仍是「序号×9」，序号不变
 *   - D18 机位（pitch 55 / yaw 25 / cameraDigest）与 8 通道清单
 *
 * 用法：import { CAMERA, RASTER, COLOR_ROLES, brushColor } from './palette.mjs';
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const STYLE_PATH = path.resolve(HERE, '..', 'style.json');
export const STYLE = JSON.parse(fs.readFileSync(STYLE_PATH, 'utf8'));

/** D18 定版机位：与 style.json / world.units.json / art-world-v1.json 同源。 */
export const CAMERA = Object.freeze({
  projection: STYLE.camera.projection,
  pitchDeg: STYLE.camera.eulerDeg.x,
  yawDeg: STYLE.camera.eulerDeg.y,
  rollDeg: STYLE.camera.eulerDeg.z,
  digest: STYLE.camera.digest,
});

/** 八通道固定顺序：beauty 仅预览；albedo 平色，不带烘焙光。 */
export const CHANNELS = Object.freeze(['beauty', 'albedo', 'normal', 'depth', 'mask', 'material', 'emissive', 'ao']);
export const RASTER = Object.freeze({
  pxPerMeter: STYLE.raster.pxPerM,
  ppu: STYLE.raster.ppu,
  tileM: STYLE.raster.tileM,
  colorRoles: STYLE.raster.colorRoles,
  pixelColors: STYLE.raster.pixelColors,
  channels: CHANNELS,
  albedoBakedLight: false,
});

const hex2rgb = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const rgb2hex = (c) => '#' + c.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('').toUpperCase();
const mix = (a, b, t) => a.map((v, i) => v * (1 - t) + b[i] * t);
const gain = (a, k) => a.map(v => v * k);

const BASE = STYLE.paletteRoles;                         // 9 个权威色板角色

/** 五个家族变体：平涂基色 / 提亮 / 暗部 / 积尘 / 深压。厚笔触由每角色的多档明度承担。 */
const VARIANTS = Object.freeze([
  ['base',  null,                   0.00, 1.00],
  ['lit',   'animeCream',          0.16, 1.10],
  ['shade', 'charcoalOpenings',    0.22, 0.84],
  ['dust',  'dustConcrete',        0.26, 1.02],
  ['deep',  'charcoalOpenings',    0.42, 0.72],
]);
/** 三个跨家族角色：氧化洗、中性米白、中性炭灰（避免暗部一律纯黑）。 */
const EXTRAS = Object.freeze([
  ['oxideWash',       'rustEnamel',       'dustConcrete', 0.40, 0.95],
  ['neutralCream',    'animeCream',       'dustConcrete', 0.45, 1.00],
  ['neutralCharcoal', 'charcoalOpenings', 'oxideTeal',    0.18, 0.95],
]);

/** 每角色 4 档笔触明度（范围 3–5）；不是光照，albedo 里也不带任何 AO/朝向因子。 */
export const BRUSH_LEVELS = Object.freeze([0.84, 0.95, 1.06, 1.17]);

const usedColors = new Set();                            // 全局去重：保证像素色数 = 角色数 × 档数
function makeRole(id, family, variant, rgb) {
  const ramps = BRUSH_LEVELS.map(k => {
    let c = gain(rgb, k).map(Math.round);
    let hex = rgb2hex(c);
    while (usedColors.has(hex)) {                        // 确定性去重：色相内逐通道微移，明度档不变
      c = [(c[0] + 1) % 256, (c[1] + 3) % 256, (c[2] + 5) % 256];
      hex = rgb2hex(c);
    }
    usedColors.add(hex);
    return hex;
  });
  return Object.freeze({ id, family, variant, base: rgb2hex(rgb), ramps: Object.freeze(ramps) });
}

const roles = [];
for (const [family, baseHex] of Object.entries(BASE)) {
  for (const [variant, mixKey, amt, k] of VARIANTS) {
    const rgb = mixKey ? mix(hex2rgb(baseHex), hex2rgb(BASE[mixKey]), amt) : hex2rgb(baseHex);
    roles.push(makeRole(`${family}-${variant}`, family, variant, gain(rgb, k)));
  }
}
for (const [id, a, b, amt, k] of EXTRAS) {
  roles.push(makeRole(id, a, id === 'oxideWash' ? 'oxide' : 'neutral', gain(mix(hex2rgb(BASE[a]), hex2rgb(BASE[b]), amt), k)));
}

/** 48 个颜色角色；像素色 = 48×4 = 192（style.json 的 target）。 */
export const COLOR_ROLES = Object.freeze(roles);
export const PIXEL_COLORS = Object.freeze([...new Set(COLOR_ROLES.flatMap(r => r.ramps))]);
export const ROLE_OF = Object.freeze(Object.fromEntries(COLOR_ROLES.map(r => [r.id, r])));

// 自校验：派生值必须落在 style.json 的预算内，配置漂移时直接抛错而不是静默出图。
if (COLOR_ROLES.length < RASTER.colorRoles.min || COLOR_ROLES.length > RASTER.colorRoles.max) {
  throw new Error(`颜色角色 ${COLOR_ROLES.length} 越界 ${RASTER.colorRoles.min}-${RASTER.colorRoles.max}`);
}
if (PIXEL_COLORS.length < RASTER.pixelColors.min || PIXEL_COLORS.length > RASTER.pixelColors.max) {
  throw new Error(`像素色数 ${PIXEL_COLORS.length} 越界 ${RASTER.pixelColors.min}-${RASTER.pixelColors.max}`);
}
if (BRUSH_LEVELS.length < 3 || BRUSH_LEVELS.length > 5) throw new Error('每角色笔触档数必须 3–5');

/** 28 个体素材质键的固定角色映射。新增材质必须在 tools/voxel-kits.mjs 登记，并在这里给一个角色。 */
export const MATERIAL_ROLE = Object.freeze({
  wall: 'animeCream-base', wallDark: 'animeCream-deep', trim: 'animeCream-lit',
  stone: 'dustConcrete-base', stoneDark: 'dustConcrete-deep',
  roof: 'oxideTeal-shade', roofAlt: 'oxideTeal-base', roofDark: 'neutralCharcoal',
  teal: 'oxideTeal-lit', tealDark: 'oxideTeal-deep',
  wood: 'rustEnamel-dust', woodDark: 'rustEnamel-deep',
  metal: 'dustConcrete-dust', metalDark: 'charcoalOpenings-shade',
  brick: 'rustEnamel-base', brickDark: 'rustEnamel-deep',
  glass: 'signalCyan-lit', glassLit: 'signalCyan-base', sign: 'signalCyan-base', lamp: 'animeCream-lit',
  leaf: 'sageWeeds-base', leafDark: 'sageWeeds-deep', trunk: 'rustEnamel-shade', grass: 'sageWeeds-lit',
  asphalt: 'charcoalOpenings-base', coal: 'charcoalOpenings-deep',
  hazard: 'hazardOchre-base', skin: 'skinWarm-base',
});

const materialEntries = Object.entries(MATERIAL_ROLE);
for (const [material, role] of materialEntries) {
  if (!ROLE_OF[role]) throw new Error(`材质 ${material} 映射到不存在的颜色角色 ${role}`);
}

export const roleOf = (material) => ROLE_OF[MATERIAL_ROLE[material]] || null;
export const brushColor = (material, level = 0) => {
  const role = roleOf(material);
  if (!role) return [128, 128, 128];
  return hex2rgb(role.ramps[((level % role.ramps.length) + role.ramps.length) % role.ramps.length]);
};

/** 派生调色板摘要：换风格文件 / 换派生规则都会变，可写进 meta 做来源追踪。 */
export const PALETTE_DIGEST = 'sha256:' + crypto.createHash('sha256')
  .update(JSON.stringify({ roles: COLOR_ROLES.map(r => [r.id, r.base, r.ramps]), materialRole: MATERIAL_ROLE }))
  .digest('hex');

export const PALETTE_SUMMARY = Object.freeze({
  source: 'style.json',
  roles: COLOR_ROLES.length,
  rampsPerRole: BRUSH_LEVELS.length,
  pixelColors: PIXEL_COLORS.length,
  digest: PALETTE_DIGEST,
});
