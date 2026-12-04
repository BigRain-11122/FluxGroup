#!/usr/bin/env node
/**
 * 契约对齐测试（L1 unit）：world.units.json ↔ block.schema.json ↔ world.layers.json ↔ tools/validate-block.mjs
 *   - 机位一致：正交 / 俯角 55° / yaw 25° —— 单位表 = schema const = 校验器实际口径
 *   - 分层裁决：npc 不投影（只做接触阴影）、overhead 投影（树冠由植被件整体承担）
 *   - schema 只增不减：channels / anchor / provenance 等已定义且可选；根 required 与 render.required 未减少
 *   - 仓内每个 flux.block/1 实例都过校验器（样本块不许和契约打架）
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validateBlock, canon } from '../../tools/validate-block.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));

let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };

const U = readJson('world.units.json');
const S = readJson('block.schema.json');
const L = readJson('world.layers.json');
const cam = U.camera, den = U.density;
const R = S.properties.render;

/* 1. 三份契约机位一致：单位表 → schema const → 校验器 */
ok(cam.pitchDeg === 55 && cam.yawDeg === 25 && cam.projection === 'orthographic', '单位表机位必须 正交/55/25');
ok(R.properties.pitch.const === cam.pitchDeg, `schema render.pitch (${R.properties.pitch.const}) ≠ 单位表 pitchDeg (${cam.pitchDeg})`);
ok(R.properties.yaw.const === cam.yawDeg, `schema render.yaw (${R.properties.yaw.const}) ≠ 单位表 yawDeg (${cam.yawDeg})`);
ok(R.properties.projection.const === cam.projection, `schema render.projection (${R.properties.projection && R.properties.projection.const}) ≠ 单位表 projection (${cam.projection})`);
ok(R.properties.pixelsPerMeter.const === den.pixelsPerMeter, 'schema render.pixelsPerMeter ≠ 单位表 density.pixelsPerMeter');
ok(R.properties.ppu.const === den.unityPPU, 'schema render.ppu ≠ 单位表 density.unityPPU');
ok(S.properties.tileMeters.const === U.world.tileMeters, 'schema tileMeters ≠ 单位表 world.tileMeters');
ok(['structure', 'detail', 'mass'].every(k => S.properties.voxel.properties[k].const === U.world.voxel[k]), 'schema voxel 档位 ≠ 单位表 world.voxel');

ok(canon.source === 'world.units.json', '校验器没有读单位表（回退到了内置常量）');
ok(canon.pitch === cam.pitchDeg && canon.yaw === cam.yawDeg && canon.projection === cam.projection
  && canon.pixelsPerMeter === den.pixelsPerMeter && canon.ppu === den.unityPPU, '校验器口径 ≠ 单位表');

/* 2. schema ↔ layers：层与 kind 双向覆盖 */
const layerSet = L.render.order.map(o => o.layer);
for (const layer of layerSet) ok(S.properties.layer.enum.includes(layer), `layers 的层 ${layer} 不在 schema.layer 枚举里`);
for (const layer of S.properties.layer.enum) ok(layerSet.includes(layer), `schema.layer 枚举的 ${layer} 不是 world.layers.json 的层`);
const kinds = Object.keys(L.kindToLayer);
for (const k of kinds) ok(S.properties.kind.enum.includes(k), `kindToLayer 的 kind ${k} 不在 schema.kind 枚举里`);
for (const k of S.properties.kind.enum) ok(kinds.includes(k), `schema.kind 枚举的 ${k} 在 kindToLayer 里没有归属层`);
for (const [k, layer] of Object.entries(L.kindToLayer)) ok(S.properties.kind.enum.includes(k) && layerSet.includes(layer), `kind=${k} 的归属层 ${layer} 不存在`);

/* 3. 分层裁决 */
const byLayer = Object.fromEntries(L.render.order.map(o => [o.layer, o]));
ok(byLayer.npc.castShadow === false, 'npc 层不得投影（人物只做接触阴影）');
ok((L.assetRules.contactShadowOnly || []).includes('npc'), 'npc 必须列在 contactShadowOnly');
ok(byLayer.overhead.castShadow === true, 'overhead 层必须投影（树冠投影由植被件整体承担）');
ok(L.assetRules.shadowBorneBy && L.assetRules.shadowBorneBy.overhead === 'nature' && byLayer.nature.castShadow === true, '树冠投影必须由投影中的 nature 层承担');

/* 4. schema 只增不减：既有 required 一条不少，新字段已定义且可选 */
const REQ_BASE = ['schema', 'id', 'version', 'kind', 'unit', 'tileMeters', 'voxel', 'footprint',
  'facing', 'rotations', 'sockets', 'occupancy', 'solid', 'weight', 'zones', 'palette', 'render', 'layer'];
for (const k of REQ_BASE) ok(S.required.includes(k), `schema 根 required 少了 ${k}`);
for (const k of ['pixelsPerMeter', 'spritePixels', 'ppu', 'pitch', 'yaw']) ok(R.required.includes(k), `schema render.required 少了 ${k}`);
ok(S.additionalProperties === false && R.additionalProperties === false, 'schema 仍须拒绝未知字段');
const P = S.properties;
for (const k of ['anchor', 'channels', 'lod', 'parts', 'seasons', 'damage', 'wind', 'provenance', 'modelVoxelM', 'notes']) {
  ok(!!P[k], `schema 没有定义 ${k}`);
  ok(!S.required.includes(k), `新字段 ${k} 必须可选（不破坏既有件）`);
}
ok('projection' in R.properties && !R.required.includes('projection'), 'render.projection 已定义且可选');

ok(P.anchor && P.anchor.properties.groundRowPx && P.anchor.properties.groundRowPx.type === 'integer', 'anchor.groundRowPx 未定义为 integer');
for (const ch of ['albedo', 'normal', 'depth', 'mask', 'material', 'emissive']) ok(!!(P.channels && P.channels.properties[ch]), `channels 缺 ${ch}`);
const CH = S.definitions.channel;
ok(CH && ['path', 'res', 'format', 'colorSpace'].every(k => !!CH.properties[k]) && CH.required.includes('path'), 'definitions.channel 须含 path/res/format/colorSpace 且 path 必填');
const PV = P.provenance;
ok(PV && ['source', 'recipeHash', 'seed', 'generatorVersion', 'contentHash'].every(k => !!PV.properties[k] && PV.required.includes(k)), 'provenance 五项（source/recipeHash/seed/generatorVersion/contentHash）须齐全且必填');
for (const d of ['lodLevel', 'part', 'seasonVariant', 'damageState']) ok(!!S.definitions[d], `schema 缺 definitions.${d}`);
ok(P.lod.items.$ref === '#/definitions/lodLevel' && P.parts.items.$ref === '#/definitions/part', 'lod / parts 须引用 definitions');

/* 5. 校验器行为：单位表口径能过、旧口径必红；仓内每个块实例都合规 */
const good = readJson('assets/blocks/bld-repair-01.block.json');
ok(validateBlock(good).ok, '样本块按新契约必须通过校验器');
const clone = () => JSON.parse(JSON.stringify(good));
const bad = (fn) => { const c = clone(); fn(c); return validateBlock(c); };
const has = (r, code) => r.errors.some(e => e.code === code);
ok(has(bad(c => { c.render.pitch = 56; }), 'B021'), 'pitch 56 必须 B021');
ok(has(bad(c => { c.render.yaw = 16; }), 'B026'), 'yaw 16 必须 B026');
ok(has(bad(c => { c.render.projection = 'perspective'; }), 'B025'), 'projection perspective 必须 B025');

const blocksDir = path.join(ROOT, 'assets', 'blocks');
const blockFiles = fs.readdirSync(blocksDir).filter(f => f.endsWith('.block.json'));
ok(blockFiles.length >= 1, 'assets/blocks 下没有块实例');
for (const f of blockFiles) {
  const b = readJson('assets/blocks/' + f);
  const r = validateBlock(b);
  ok(r.ok, `${f} 不符合契约：${JSON.stringify(r.errors)}`);
  const ext = ['anchor', 'channels', 'lod', 'parts', 'seasons', 'damage', 'wind', 'provenance'].filter(k => k in b);
  ok(ext.every(k => !!P[k]), `${f} 用了 schema 未定义的扩展字段：${ext.join(',')}`);
}

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
