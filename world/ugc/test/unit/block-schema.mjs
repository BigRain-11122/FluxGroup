#!/usr/bin/env node
/**
 * 块契约测试（L1 unit）：flux.block/1 校验器
 *   - 好块通过
 *   - 缺字段 / 错单位 / 错 PPU / 掩码长度不符 / socket 越界 → 各自报对码
 *   - 机位与单位表同源（56° / 16° 偏航 / 透视 报 B021 / B026 / B025）
 *   - 可选扩展字段（anchor / channels / lod / parts / seasons / damage / wind / provenance）：有则类型正确（B027–B034）
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validateBlock } from '../../tools/validate-block.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');

let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };
const has = (r, code) => r.errors.some(e => e.code === code);

const good = JSON.parse(fs.readFileSync(path.join(ROOT, 'assets/blocks/bld-repair-01.block.json'), 'utf8'));

/* 1. 好块 */
const r1 = validateBlock(good);
ok(r1.ok, `好块被拒：${JSON.stringify(r1.errors)}`);

/* 2. 缺字段 */
const noUnit = JSON.parse(JSON.stringify(good)); delete noUnit.unit;
ok(has(validateBlock(noUnit), 'B001'), '缺 unit 没报 B001');
ok(has(validateBlock(noUnit), 'B003'), '缺 unit 没报 B003');

/* 3. 错单位 */
const badUnit = JSON.parse(JSON.stringify(good)); badUnit.unit = 'meters';
ok(has(validateBlock(badUnit), 'B003'), '错单位没报 B003');

/* 4. 错 PPU（1 单位 = 1 米、96px/m → PPU 96；写 192 必红） */
const badPpu = JSON.parse(JSON.stringify(good)); badPpu.render.ppu = 192;
ok(has(validateBlock(badPpu), 'B020'), 'PPU 写 96 没报 B020');

/* 5. 掩码长度不符 */
const badMask = JSON.parse(JSON.stringify(good));
badMask.occupancy.bits = badMask.occupancy.bits.slice(0, 4);
ok(has(validateBlock(badMask), 'B011'), '掩码长度错没报 B011');

/* 6. footprint 与掩码不一致 */
const badFp = JSON.parse(JSON.stringify(good));
badFp.footprint.cells = [99, 99];
ok(has(validateBlock(badFp), 'B013'), 'footprint 与掩码不一致没报 B013');

/* 7. socket 越界 */
const badSock = JSON.parse(JSON.stringify(good));
badSock.sockets = [{ type: 'door', edge: 'S', offsetCells: 6, widthCells: 9 }];
ok(has(validateBlock(badSock), 'B018'), 'socket 越界没报 B018');

/* 8. 非法 socket 类型 */
const badType = JSON.parse(JSON.stringify(good));
badType.sockets = [{ type: 'teleport', edge: 'N', offsetCells: 0, widthCells: 1 }];
ok(has(validateBlock(badType), 'B015'), 'socket 类型非法没报 B015');

/* 9. 体素档位写错 */
const badVox = JSON.parse(JSON.stringify(good));
badVox.voxel.structure = 0.3;
ok(has(validateBlock(badVox), 'B008'), '体素档位错没报 B008');

/* 10. 掩码 cellM 只允许 0.25 / 0.5 */
ok([0.25, 0.5].includes(good.occupancy.cellM), '占位掩码 cellM 必须是 0.25 或 0.5');

/* 11. 机位与单位表同源：旧 56° / 16° 偏航 / 透视 都报码，样本块本身必须合规 */
const units = JSON.parse(fs.readFileSync(path.join(ROOT, 'world.units.json'), 'utf8'));
const mut = (fn) => { const c = JSON.parse(JSON.stringify(good)); fn(c); return validateBlock(c); };
ok(has(mut(c => { c.render.pitch = 56; }), 'B021'), 'pitch 写回 56 没报 B021');
ok(has(mut(c => { c.render.yaw = 16; }), 'B026'), 'yaw 写 16 没报 B026');
ok(has(mut(c => { c.render.projection = 'perspective'; }), 'B025'), 'projection 写 perspective 没报 B025');
ok(has(mut(c => { c.render.projection = 'orthographic'; c.render.pitch = units.camera.pitchDeg + 1; }), 'B021'), 'pitch 偏离单位表没报 B021');
ok(good.render.pitch === units.camera.pitchDeg && good.render.yaw === units.camera.yawDeg && good.render.projection === units.camera.projection,
  '样本块机位与单位表不一致');

/* 12. 可选扩展字段：有则类型必须正确（B027–B034）；不带则不误伤 */
const withExt = (patch) => mut(c => Object.assign(c, patch));
const extGood = withExt({
  anchor: { groundRowPx: 900 },
  channels: {
    albedo: { path: 'a.albedo.png', res: [1152, 1152], format: 'png', colorSpace: 'sRGB' },
    normal: { path: 'a.normal.png', colorSpace: 'Linear' },
    depth: { path: 'a.depth.png', res: [1152, 1152] },
    mask: { path: 'a.mask.png' }, material: { path: 'a.material.png' }, emissive: { path: 'a.emissive.png', colorSpace: 'sRGB' }
  },
  lod: [{ pxPerMeter: 48, spritePixels: 192, path: 'a-x48.png' }, { pxPerMeter: 20, path: 'a-x20.png' }],
  parts: [{ id: 'canopy', layer: 'overhead', castShadow: true, path: 'canopy.png' }, { id: 'trunk', layer: 'nature' }],
  seasons: { winter: { path: 'a-winter.png', tint: '#cfe3ff', note: '积雪' }, autumn: { path: 'a-autumn.png' } },
  damage: { states: [{ id: 'crack', path: 'a-crack.png', threshold: 0.5 }, { id: 'ruin', path: 'a-ruin.png' }] },
  wind: { amplitudePx: 6, frequencyHz: 0.4, phaseSeed: 7 },
  provenance: { source: 'voxel:assets/voxel/models/shop-repair.json', recipeHash: 'd6d4c844', seed: 1, generatorVersion: 'voxel-render2@1', contentHash: '0123456789abcdef0123456789abcdef' }
});
ok(extGood.ok, `带全部扩展字段的好块被拒：${JSON.stringify(extGood.errors)}`);
const badExt = (code, patch, msg) => ok(has(withExt(patch), code), msg);
badExt('B027', { anchor: { groundRowPx: -1 } }, 'anchor.groundRowPx 负数没报 B027');
badExt('B027', { anchor: 12 }, 'anchor 不是对象没报 B027');
badExt('B027', { anchor: { colPx: 4 } }, 'anchor 缺 groundRowPx 没报 B027');
badExt('B028', { channels: { depth: { path: 'd.png' } } }, 'channels 缺 albedo 没报 B028');
badExt('B028', { channels: { albedo: { colorSpace: 'sRGB' } } }, 'channels 项缺 path 没报 B028');
badExt('B028', { channels: { albedo: { path: 'a.png', colorSpace: 'CMYK' } } }, 'channels.colorSpace 非法没报 B028');
badExt('B028', { channels: { albedo: { path: 'a.png', res: [1152] } } }, 'channels.res 不是 [宽,高] 没报 B028');
badExt('B028', { channels: { albedo: { path: 'a.png', format: 'jpg' } } }, 'channels.format 非法没报 B028');
badExt('B028', { channels: { albedo: { path: 'a.png' }, beauty: { path: 'b.png' } } }, 'channels 含未知通道没报 B028');
badExt('B029', { lod: [] }, 'lod 空数组没报 B029');
badExt('B029', { lod: [{ path: 'a.png' }] }, 'lod 缺 pxPerMeter 没报 B029');
badExt('B029', { lod: [{ pxPerMeter: 0, path: 'a.png' }] }, 'lod.pxPerMeter 为 0 没报 B029');
badExt('B030', { parts: [{ id: 'canopy', layer: 'sky' }] }, 'parts.layer 不在层枚举没报 B030');
badExt('B030', { parts: [{ id: 'Canopy', layer: 'overhead' }] }, 'parts.id 不合命名没报 B030');
badExt('B030', { parts: [{ id: 'canopy', layer: 'overhead', castShadow: 'yes' }] }, 'parts.castShadow 非布尔没报 B030');
badExt('B031', { seasons: {} }, 'seasons 空对象没报 B031');
badExt('B031', { seasons: { rainy: { path: 'a.png' } } }, 'seasons 含未知季节没报 B031');
badExt('B031', { seasons: { winter: { tint: '#ffffff' } } }, 'seasons 项缺 path 没报 B031');
badExt('B031', { seasons: { winter: { path: 'a.png', tint: 'blue' } } }, 'seasons.tint 不是颜色没报 B031');
badExt('B032', { damage: { states: [] } }, 'damage.states 空没报 B032');
badExt('B032', { damage: { states: [{ id: 'crack', threshold: 0.5 }] } }, 'damage 态缺 path 没报 B032');
badExt('B032', { damage: { states: [{ id: 'crack', path: 'a.png', threshold: 1.5 }] } }, 'damage.threshold 越界没报 B032');
badExt('B033', { wind: { amplitudePx: 6 } }, 'wind 缺 frequencyHz 没报 B033');
badExt('B033', { wind: { amplitudePx: -1, frequencyHz: 0.4 } }, 'wind 振幅为负没报 B033');
badExt('B033', { wind: { amplitudePx: 6, frequencyHz: 0 } }, 'wind 频率为 0 没报 B033');
badExt('B033', { wind: { amplitudePx: 6, frequencyHz: 0.4, phaseSeed: 1.5 } }, 'wind.phaseSeed 非整数没报 B033');
badExt('B034', { provenance: { source: 'voxel', seed: 1 } }, 'provenance 缺项没报 B034');
badExt('B034', { provenance: { source: 'voxel', recipeHash: 'zz', seed: 1, generatorVersion: 'v1', contentHash: 'abcdef0123456789' } }, 'provenance.recipeHash 非 hex 没报 B034');
badExt('B034', { provenance: { source: 'voxel', recipeHash: 'd6d4c844', seed: -1, generatorVersion: 'v1', contentHash: 'abcdef0123456789' } }, 'provenance.seed 负数没报 B034');
badExt('B034', { provenance: { source: 'voxel', recipeHash: 'd6d4c844', seed: 1, generatorVersion: 'v1', contentHash: 'abcdef0123456789', extra: 1 } }, 'provenance 含未知键没报 B034');
ok(!r1.errors.some(e => /^B02[5-9]$|^B03[0-4]$/.test(e.code)), '不带扩展字段的既有块被扩展校验误伤（新字段必须可选）');

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
