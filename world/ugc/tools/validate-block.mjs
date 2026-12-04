/**
 * 块契约校验器（flux.block/1）——零依赖，不用 ajv
 *   node tools/validate-block.mjs assets/blocks/bld-repair-01.block.json [--json]
 *
 * 检查五类：
 *   1) 必填与类型（对照 block.schema.json 的 required）
 *   2) 掩码长度 = ceil(width*depth/4) 个 hex
 *   3) footprint.cells × cellM 与 occupancy/solid 的宽深一致
 *   4) sockets 的 edge/type 合法、且不越界（offset+width ≤ 对应边长）
 *   5) 可选扩展字段（anchor / channels / lod / parts / seasons / damage / wind / provenance）：
 *      有则类型必须正确（B027–B034）；render 的机位 / 密度与 world.units.json 同源（B019–B021、B025–B026）
 *
 * 机位与密度不在本文件写死：pitch / yaw / projection / px/m / PPU 一律读 world.units.json
 * （单一真源；读不到才回退到正交 60° / 0 / 96 / 192）。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

/** world.units.json 的机位 / 密度口径（校验器与 block.schema.json 的 const 都得跟它一致） */
export const canon = (() => {
  const FALLBACK = { pitch: 60, yaw: 0, projection: 'orthographic', pixelsPerMeter: 96, ppu: 192 };
  let u = null;
  try { u = JSON.parse(fs.readFileSync(path.join(ROOT, 'world.units.json'), 'utf8')); } catch { u = null; }
  const cam = (u && u.camera) || {}, den = (u && u.density) || {};
  const num = (v, d) => (Number.isFinite(v) ? v : d);
  return Object.freeze({
    source: u ? 'world.units.json' : 'fallback',
    pitch: num(cam.pitchDeg, FALLBACK.pitch),
    yaw: num(cam.yawDeg, FALLBACK.yaw),
    projection: typeof cam.projection === 'string' ? cam.projection : FALLBACK.projection,
    pixelsPerMeter: num(den.pixelsPerMeter, FALLBACK.pixelsPerMeter),
    ppu: num(den.unityPPU, FALLBACK.ppu),
  });
})();

const LAYERS = ['water', 'terrain', 'road', 'decal', 'foundation', 'building', 'attachment', 'prop', 'nature', 'npc', 'overhead', 'ui', 'post'];
const CHANNELS = ['albedo', 'normal', 'depth', 'mask', 'material', 'emissive'];
const SEASONS = ['spring', 'summer', 'autumn', 'winter'];
const HEX_COLOR = /^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$/;

export function validateBlock(b) {
  const errors = [];
  const push = (code, msg) => errors.push({ code, msg });

  if (!b || typeof b !== 'object') return { ok: false, errors: [{ code: 'B000', msg: '不是对象' }] };

  const REQ = ['schema', 'id', 'version', 'kind', 'unit', 'tileMeters', 'voxel', 'footprint',
    'facing', 'rotations', 'sockets', 'occupancy', 'solid', 'weight', 'zones', 'palette', 'render'];
  for (const k of REQ) if (!(k in b)) push('B001', `缺字段 ${k}`);

  if (b.schema !== 'flux.block/1') push('B002', `schema 必须是 flux.block/1，实际 ${b.schema}`);
  if (b.unit !== 'tile-meters') push('B003', `unit 必须是 tile-meters，实际 ${b.unit}`);
  if (b.tileMeters !== 12) push('B004', `tileMeters 必须是 12，实际 ${b.tileMeters}`);
  if (!Number.isInteger(b.facing) || b.facing < 0 || b.facing > 3) push('B005', `facing 必须 0..3，实际 ${b.facing}`);
  if (!Array.isArray(b.rotations) || !b.rotations.length) push('B006', 'rotations 不能为空');
  else if (b.rotations.some(r => ![0, 90, 180, 270].includes(r))) push('B007', 'rotations 只能含 0/90/180/270');

  // 层：必须声明，且与 kind 的归属一致（world.layers.json）
  const KIND2LAYER = {
    water: 'water', terrain: 'terrain', road: 'road', ground: 'road',
    decal: 'decal', foundation: 'foundation', building: 'building',
    attachment: 'attachment', prop: 'prop', nature: 'nature', npc: 'npc'
  };
  if (!LAYERS.includes(b.layer)) push('B023', `layer 非法：${b.layer}（必须在 ${LAYERS.join('/')} 内）`);
  else if (KIND2LAYER[b.kind] && b.layer !== KIND2LAYER[b.kind])
    push('B024', `layer 与 kind 不匹配：kind=${b.kind} 应为 ${KIND2LAYER[b.kind]}，实际 ${b.layer}`);

  // 体素档位
  const v = b.voxel || {};
  if (v.structure !== 0.25 || v.detail !== 0.125 || v.mass !== 0.5)
    push('B008', 'voxel 档位必须 0.25/0.125/0.5');

  // 掩码
  const maskOk = (m, name) => {
    if (!m) { push('B009', `${name} 缺失`); return 0; }
    const need = Math.ceil((m.width * m.depth) / 4);
    if (typeof m.bits !== 'string' || !/^[0-9a-f]+$/.test(m.bits)) { push('B010', `${name}.bits 非 hex`); return 0; }
    if (m.bits.length !== need) push('B011', `${name}.bits 长度 ${m.bits.length} ≠ ${need}（${m.width}×${m.depth}）`);
    if (m.cellM !== 0.25 && m.cellM !== 0.5) push('B012', `${name}.cellM 必须 0.25 或 0.5`);
    return need;
  };
  const cells = b.footprint && b.footprint.cells;
  maskOk(b.occupancy, 'occupancy');
  maskOk(b.solid, 'solid');

  if (Array.isArray(cells) && b.occupancy) {
    if (cells[0] !== b.occupancy.width || cells[1] !== b.occupancy.depth)
      push('B013', `footprint.cells ${cells.join('×')} 与 occupancy ${b.occupancy.width}×${b.occupancy.depth} 不一致`);
  }

  // sockets
  const EDGES = { N: 1, E: 0, S: 1, W: 0 };   // 1=沿 X（宽），0=沿 Z（深）
  const TYPES = ['road', 'sidewalk', 'door', 'power', 'pipe', 'wall', 'open'];
  if (!Array.isArray(b.sockets)) push('B014', 'sockets 必须是数组');
  else b.sockets.forEach((s, i) => {
    if (!TYPES.includes(s.type)) push('B015', `sockets[${i}].type 非法：${s.type}`);
    if (!(s.edge in EDGES)) push('B016', `sockets[${i}].edge 非法：${s.edge}`);
    const span = (EDGES[s.edge] && cells) ? cells[0] : (cells ? cells[1] : 0);
    if (s.offsetCells < 0 || s.widthCells < 1) push('B017', `sockets[${i}] offset/width 非法`);
    else if (span && s.offsetCells + s.widthCells > span)
      push('B018', `sockets[${i}] 越界：${s.offsetCells}+${s.widthCells} > ${span}`);
  });

  // 渲染：机位 / 密度读单位表（world.units.json），不写死
  const r = b.render || {};
  if (r.pixelsPerMeter !== canon.pixelsPerMeter) push('B019', `render.pixelsPerMeter 必须 ${canon.pixelsPerMeter}（${canon.source} density.pixelsPerMeter），实际 ${r.pixelsPerMeter}`);
  if (r.ppu !== canon.ppu) push('B020', `render.ppu 必须 ${canon.ppu}（= px/m × 2m 格），实际 ${r.ppu}`);
  if (r.pitch !== canon.pitch) push('B021', `render.pitch 必须 ${canon.pitch}（${canon.source} camera.pitchDeg），实际 ${r.pitch}`);
  if (typeof r.spritePixels !== 'number' || r.spritePixels < 256) push('B022', 'render.spritePixels 非法');
  if ('projection' in r && r.projection !== canon.projection) push('B025', `render.projection 必须 ${canon.projection}（${canon.source} camera.projection），实际 ${r.projection}`);
  if ('yaw' in r && r.yaw !== canon.yaw) push('B026', `render.yaw 必须 ${canon.yaw}（${canon.source} camera.yawDeg，正北朝上），实际 ${r.yaw}`);

  /* ── 可选扩展字段：有则类型必须正确（B027–B034） ── */
  const isObj = (x) => !!x && typeof x === 'object' && !Array.isArray(x);
  const isInt = (x) => Number.isInteger(x);
  const isNum = (x) => typeof x === 'number' && Number.isFinite(x);
  const isStr = (x) => typeof x === 'string' && x.length > 0;
  const isName = (x) => typeof x === 'string' && /^[a-z]+(-[a-z0-9]+)*$/.test(x);
  const isHex = (x) => typeof x === 'string' && /^[0-9a-f]{8,64}$/.test(x);
  const isRes = (x) => Array.isArray(x) && x.length === 2 && x.every(n => isInt(n) && n >= 1);
  const only = (o, keys) => Object.keys(o).every(k => keys.includes(k));
  const opt = (o, k, ok) => !(k in o) || ok(o[k]);

  if ('anchor' in b) {
    const a = b.anchor;
    if (!isObj(a) || !only(a, ['groundRowPx']) || !isInt(a.groundRowPx) || a.groundRowPx < 0)
      push('B027', 'anchor 必须是 { groundRowPx: 非负整数 }（地块原点在贴片的行）');
  }

  if ('channels' in b) {
    const c = b.channels;
    const channelOk = (ch) => isObj(ch) && only(ch, ['path', 'res', 'format', 'colorSpace']) && isStr(ch.path)
      && opt(ch, 'res', isRes)
      && opt(ch, 'format', f => ['png', 'exr', 'tga'].includes(f))
      && opt(ch, 'colorSpace', s => ['sRGB', 'Linear'].includes(s));
    const bad = !isObj(c) ? '不是对象'
      : !only(c, CHANNELS) ? `含未知通道（只许 ${CHANNELS.join('/')}）`
      : !c.albedo ? '缺 albedo'
      : Object.entries(c).filter(([, ch]) => !channelOk(ch)).map(([k]) => k).join(',');
    if (bad) push('B028', `channels 非法：${bad}（每项 path 必填；res=[宽,高]；format png/exr/tga；colorSpace sRGB/Linear）`);
  }

  if ('lod' in b) {
    const lvOk = (l) => isObj(l) && only(l, ['pxPerMeter', 'spritePixels', 'path']) && isInt(l.pxPerMeter) && l.pxPerMeter >= 1
      && isStr(l.path) && opt(l, 'spritePixels', n => isInt(n) && n >= 1);
    if (!Array.isArray(b.lod) || !b.lod.length || !b.lod.every(lvOk))
      push('B029', 'lod 必须是非空数组，每项 { pxPerMeter≥1, path, spritePixels?≥1 }');
  }

  if ('parts' in b) {
    const pOk = (p) => isObj(p) && only(p, ['id', 'layer', 'castShadow', 'path']) && isName(p.id) && LAYERS.includes(p.layer)
      && opt(p, 'castShadow', x => typeof x === 'boolean') && opt(p, 'path', isStr);
    if (!Array.isArray(b.parts) || !b.parts.length || !b.parts.every(pOk))
      push('B030', `parts 必须是非空数组，每项 { id, layer∈${LAYERS.join('/')}, castShadow?, path? }`);
  }

  if ('seasons' in b) {
    const S = b.seasons;
    const vOk = (x) => isObj(x) && only(x, ['path', 'tint', 'note']) && isStr(x.path)
      && opt(x, 'tint', t => typeof t === 'string' && HEX_COLOR.test(t)) && opt(x, 'note', n => typeof n === 'string');
    const keys = isObj(S) ? Object.keys(S) : [];
    if (!isObj(S) || !keys.length || !keys.every(k => SEASONS.includes(k)) || !keys.every(k => vOk(S[k])))
      push('B031', `seasons 必须是 { ${SEASONS.join('|')}: { path, tint?(#rrggbb), note? } }，至少一季`);
  }

  if ('damage' in b) {
    const D = b.damage;
    const sOk = (s) => isObj(s) && only(s, ['id', 'path', 'threshold']) && isName(s.id) && isStr(s.path)
      && opt(s, 'threshold', t => isNum(t) && t >= 0 && t <= 1);
    if (!isObj(D) || !only(D, ['states']) || !Array.isArray(D.states) || !D.states.length || !D.states.every(sOk))
      push('B032', 'damage 必须是 { states: [{ id, path, threshold? 0–1 }] }，至少一态');
  }

  if ('wind' in b) {
    const W = b.wind;
    if (!isObj(W) || !only(W, ['amplitudePx', 'frequencyHz', 'phaseSeed'])
      || !isNum(W.amplitudePx) || W.amplitudePx < 0 || !isNum(W.frequencyHz) || W.frequencyHz <= 0
      || !opt(W, 'phaseSeed', n => isInt(n) && n >= 0))
      push('B033', 'wind 必须是 { amplitudePx≥0, frequencyHz>0, phaseSeed?≥0 }');
  }

  if ('provenance' in b) {
    const P = b.provenance;
    const KEYS = ['source', 'recipeHash', 'seed', 'generatorVersion', 'contentHash'];
    if (!isObj(P) || !only(P, KEYS) || KEYS.some(k => !(k in P)) || !isStr(P.source) || !isHex(P.recipeHash)
      || !isInt(P.seed) || P.seed < 0 || !isStr(P.generatorVersion) || !isHex(P.contentHash))
      push('B034', 'provenance 必须是 { source, recipeHash(hex 8–64), seed≥0, generatorVersion, contentHash(hex 8–64) }，五项齐全');
  }

  return { ok: errors.length === 0, errors };
}

/* ── CLI ── */
const IS_CLI = (() => {
  try {
    const self = fileURLToPath(import.meta.url).toLowerCase();
    const arg0 = (process.argv[1] || '').toLowerCase();
    return arg0 === self || path.resolve(arg0) === path.resolve(self);
  } catch { return false; }
})();
if (IS_CLI) {
  const file = process.argv[2];
  if (!file) { console.error('用法：node tools/validate-block.mjs <block.json>'); process.exit(2); }
  try {
    const b = JSON.parse(fs.readFileSync(path.resolve(file), 'utf8'));
    const r = validateBlock(b);
    if (process.argv.includes('--json')) console.log(JSON.stringify(r, null, 2));
    else {
      console.log(r.ok ? `PASS ${b.id}` : `FAIL ${b.id}`);
      r.errors.forEach(e => console.log(`  ${e.code} ${e.msg}`));
    }
    process.exitCode = r.ok ? 0 : 1;
  } catch (e) {
    console.error('读不到/不是 JSON：' + e.message);
    process.exit(2);
  }
}
