#!/usr/bin/env node
/**
 * M7 资产管线单测（L1 unit）
 * 直接加载演示层同一份 demo/js/asset-pipeline.js，避免测试与浏览器两份逻辑漂移。
 * 覆盖：提示词规范 → 后处理链 → 机检 → 资产护照 → 入册只增不减 → 既有契约不回退。
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const ROOT = path.join(__dirname, '..', '..');
const P = require(path.join(ROOT, 'demo', 'js', 'asset-pipeline.js'));

let pass = 0;
const failures = [];

function ok(cond, msg) {
  if (cond) pass++;
  else failures.push(msg);
}
function eq(actual, expected, msg) {
  if (Object.is(actual, expected)) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}
function near(actual, expected, msg, eps = 1e-6) {
  if (Math.abs(actual - expected) <= eps) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}
function readJson(file) {
  return JSON.parse(fs.readFileSync(path.join(ROOT, file), 'utf8'));
}

const REGISTRY = readJson('assets.registry.json');
const SCHEMA = readJson('plot.schema.json');
const BASELINE = readJson('test/contract-baseline.json');

/* ── 组 1：提示词规范 ───────────────────────────── */
const p1 = P.buildPrompt('street tree with round canopy', 'prop');
eq(p1.ok, true, '道具提示词可用');
ok(p1.positive.includes('street tree with round canopy'), '正向提示词保留物体描述');
ok(p1.positive.includes('isometric 45 degree top-down view'), '正向提示词带风格锚');
ok(p1.positive.includes('single isolated object'), '正向提示词限定单件');
ok(p1.positive.includes('no text'), '正向提示词禁文字');
ok(p1.negative.includes('watermark'), '负面提示词带水印');
ok(p1.negative.includes('photorealistic'), '负面提示词禁写实');
eq(p1.params.width, 1024, '生成宽度写死 1024');
eq(p1.params.height, 1024, '生成高度写死 1024');
eq(p1.params.steps, 30, '步数 30');
eq(p1.params.cfg, 6.5, 'CFG 6.5');
eq(p1.params.sampler, 'DPM++ 2M Karras', '采样器固定');
eq(p1.params.batch, 4, '单批 4 张');
eq(P.PARAMS.batch, 4, '常量参数与提示词一致');
ok(Object.isFrozen(P.PARAMS), '生成参数常量只读');
ok(p1.seed > 0, '种子为正整数');
eq(P.buildPrompt('street tree with round canopy', 'prop').seed, p1.seed, '同描述同种子（可复现）');
ok(P.buildPrompt('a different tree', 'prop').seed !== p1.seed, '不同描述不同种子');
ok(p1.params !== P.buildPrompt('street tree with round canopy', 'prop').params, '每次返回新的参数对象');

const pBuilding = P.buildPrompt('corner shop', 'building');
ok(pBuilding.positive.includes('building'), '建筑模板带 building');
ok(pBuilding.positive.includes('warm interior light'), '建筑模板带窗光');
const pSurface = P.buildPrompt('asphalt road', 'surface');
ok(pSurface.positive.includes('seamless tiling texture'), '地面模板带无缝平铺');
ok(pSurface.positive.includes('top-down orthographic'), '地面模板带正交俯视');
ok(!pSurface.positive.includes('isometric'), '地面模板不带等距视角');
const pLandmark = P.buildPrompt('city gate', 'landmark');
ok(pLandmark.positive.includes('iconic silhouette'), '地标模板带标志剪影');

eq(P.buildPrompt('', 'prop').code, 'E_DESC', '空描述拒绝');
eq(P.buildPrompt('   ', 'prop').code, 'E_DESC', '纯空白描述拒绝');
eq(P.buildPrompt(null, 'prop').code, 'E_DESC', '非字符串描述拒绝');
eq(P.buildPrompt('x'.repeat(201), 'prop').code, 'E_DESC', '超 200 字拒绝');
eq(P.buildPrompt('tree', 'video').code, 'E_KIND', '未知类别拒绝');
eq(P.buildPrompt('tree').kind, 'prop', '缺省类别回落道具');

const banned = P.buildPrompt('neon logo street tree', 'prop');
ok(banned.ok && banned.warnings.length >= 2, '违禁词被清洗并留告警');
ok(!banned.positive.includes('logo'), '正向提示词不含 logo');
ok(banned.positive.includes('street tree'), '清洗后保留有效描述');
const cnBanned = P.buildPrompt('会发光的招牌 水印', 'prop');
ok(cnBanned.warnings.some(w => w.includes('水印')), '中文违禁词留告警');

/* ── 组 2：色彩 / 缓冲 / 后处理 ──────────────────── */
const white = P.rgbToLab(255, 255, 255);
const black = P.rgbToLab(0, 0, 0);
ok(white.L > 99, '白色 L* ≈ 100');
ok(black.L < 1, '黑色 L* ≈ 0');
ok(P.deltaE(white, white) === 0, '同色 ΔE = 0');
ok(P.hexToRgb('#ffffff').join(',') === '255,255,255', 'hex 解析');
eq(P.rgbToHex(255, 0, 16), '#ff0010', 'rgb 组 hex');
eq(P.hexToRgb('bad').join(','), '0,0,0', '坏 hex 回落黑色');

const labs = P.paletteLabs(P.PALETTE_16);
const exact = P.nearestPalette(P.hexToRgb(P.PALETTE_16[3]), labs);
eq(exact.index, 3, '色板精确匹配回自身');
near(exact.deltaE, 0, '精确匹配 ΔE ≈ 0');
const far = P.nearestPalette([255, 0, 255], labs);
ok(P.PALETTE_16.includes(far.hex), '任意色最近邻落在 16 色板');

const solid = P.createSprite(4, 4, [10, 20, 30, 255]);
eq(solid.w, 4, 'createSprite 宽');
eq(solid.h, 4, 'createSprite 高');
eq(solid.data.length, 64, 'RGBA 缓冲长度');
eq(P.alphaCoverage(solid), 1, '全不透明覆盖率 1');
eq(P.alphaCoverage(P.createSprite(4, 4)), 0, '全透明覆盖率 0');
const half = P.createSprite(4, 4);
for (let y = 0; y < 4; y++) for (let x = 0; x < 2; x++) P.setPixel(half, x, y, [0, 0, 0, 255]);
eq(P.alphaCoverage(half), 0.5, '左半不透明覆盖率 0.5');
const hb = P.alphaBounds(half);
eq(hb.x0, 0, 'alphaBounds x0');
eq(hb.x1, 1, 'alphaBounds x1');
eq(hb.h, 4, 'alphaBounds 高');
eq(P.alphaBounds(P.createSprite(4, 4)), null, '全透明无边界');

const rs = P.resize(solid, 2, 2, 'lanczos');
eq(rs.w, 2, '缩放输出宽');
eq(rs.h, 2, '缩放输出高');
const rsp = P.getPixel(rs, 0, 0);
near(rsp[0], 10, '缩放保持颜色 R', 2);
near(rsp[1], 20, '缩放保持颜色 G', 2);
near(rsp[2], 30, '缩放保持颜色 B', 2);
eq(rsp[3], 255, '缩放保持 alpha');
const twoTone = P.createSprite(4, 4);
for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) P.setPixel(twoTone, x, y, x < 2 ? [255, 0, 0, 255] : [0, 0, 255, 255]);
const nn = P.resize(twoTone, 2, 2, 'nearest');
eq(P.getPixel(nn, 0, 0)[0], 255, '最近邻保留左半红色');
eq(P.getPixel(nn, 1, 0)[2], 255, '最近邻保留右半蓝色');

const block = P.createSprite(64, 64);
for (let y = 0; y < 8; y++) for (let x = 0; x < 16; x++) P.setPixel(block, x, y, [200, 100, 50, 255]);
const fitted = P.fitToCanvas(block, 128, 0.08);
eq(fitted.w, 128, '入画布输出 128');
eq(fitted.h, 128, '入画布输出高 128');
const fb = P.alphaBounds(fitted);
ok(fb && fb.x0 >= 9 && fb.x1 <= 118, '8% 透明边（左/右）');
ok(fb && fb.y0 >= 9 && fb.y1 <= 118, '8% 透明边（上/下）');
near(fb.w, 108, '内框宽 = 128×84%', 2);

const feathered = P.createSprite(8, 8);
for (let y = 2; y < 6; y++) for (let x = 2; x < 6; x++) P.setPixel(feathered, x, y, [10, 20, 30, 255]);
const fa = P.featherAlpha(feathered, 1);
eq(P.getPixel(fa, 2, 2)[3], 113, '边缘 alpha 被羽化到中间值');
eq(P.getPixel(fa, 0, 0)[3], 0, '远离边缘的透明像素不变');
eq(P.getPixel(feathered, 2, 2)[3], 255, '羽化返回新缓冲，不改输入');

const outlined = P.outlineSprite(feathered, { alpha: 120 });
eq(P.getPixel(outlined, 1, 3)[3], 120, '描边落在轮廓外侧 1px');
eq(P.getPixel(outlined, 3, 3)[3], 255, '描边不覆盖原主体');

const noise = P.createSprite(16, 16);
for (let i = 0; i < noise.data.length; i += 4) {
  noise.data[i] = (i * 7) & 255; noise.data[i + 1] = (i * 13) & 255;
  noise.data[i + 2] = (i * 29) & 255; noise.data[i + 3] = 255;
}
const q = P.quantize(noise, P.PALETTE_16, 12);
eq(q.stats.total, 256, '量化统计覆盖全部不透明像素');
ok(q.stats.ratioWithin >= 0 && q.stats.ratioWithin <= 1, '色板命中率在 [0,1]');
eq(q.stats.paletteSize, 16, '量化目标为 16 色板');
let allPalette = true;
for (let i = 0; i < q.sprite.data.length; i += 4) {
  if (q.sprite.data[i + 3] === 0) continue;
  if (!P.PALETTE_16.includes(P.rgbToHex(q.sprite.data[i], q.sprite.data[i + 1], q.sprite.data[i + 2]))) allPalette = false;
}
ok(allPalette, '量化输出全部落在世界色板');

const promptProp = P.buildPrompt('street tree', 'prop');
const gen = P.proceduralSprite(promptProp);
ok(P.isSprite(gen), '占位生成器返回合法 sprite');
ok(P.alphaCoverage(gen) > 0.2 && P.alphaCoverage(gen) < 0.8, '占位生成器覆盖率在机检窗口内');
const postP = P.postprocess(gen, { kind: 'prop' });
eq(postP.sprite.w, P.TARGET.prop, '道具后处理到 128');
eq(postP.sprite.h, P.TARGET.prop, '道具后处理高 128');
eq(postP.report.target.w, P.TARGET.prop, '报告目标尺寸');
ok(postP.report.steps.includes('palette-quantize'), '后处理含色板量化');
ok(postP.report.steps.includes('palette-snap'), '后处理末段重新贴色板');
ok(postP.report.quantize.ratioWithin >= 0.95, '占位图色板命中率 ≥95%');
const postB = P.postprocess(P.proceduralSprite(P.buildPrompt('corner shop', 'building')), { kind: 'building' });
eq(postB.sprite.w, P.TARGET.building, '建筑后处理到 256');

/* ── 组 3：机检 ─────────────────────────────────── */
function goodInspect(extra) {
  const o = Object.assign({
    target: postP.report.target,
    report: postP.report,
    bytes: P.estimatePngSize(postP.sprite),
    png: P.encodePNG(postP.sprite)
  }, extra || {});
  return P.inspect(postP.sprite, o);
}
const good = goodInspect();
eq(good.ok, true, '后处理件机检通过');
eq(good.errors.length, 0, '机检通过时无 error');
ok(good.items.some(i => i.code === 'AS01' && i.ok), '尺寸项通过');
ok(good.items.some(i => i.code === 'AS02' && i.ok), '透明覆盖率项通过');
ok(good.items.some(i => i.code === 'AS03' && i.ok), '剪影连通项通过');
ok(good.items.some(i => i.code === 'AS04' && i.ok), '世界色板项通过');
ok(good.items.some(i => i.code === 'AS05' && i.level === 'skip'), '未接 OCR 时跳过并留痕');
ok(good.items.some(i => i.code === 'AS06' && i.level === 'skip'), '未接合规过滤时跳过并留痕');
ok(good.items.some(i => i.code === 'AS07' && i.ok), '文件体积项通过');
ok(good.items.some(i => i.code === 'AS08' && i.ok), 'PNG 签名项通过');

const wrongSize = goodInspect({ target: { w: 256, h: 256 } });
eq(wrongSize.ok, false, '目标尺寸不符判负');
ok(wrongSize.errors.some(e => e.code === 'AS01'), '尺寸错误码 AS01');

const empty = P.createSprite(32, 32);
const emptyChk = P.inspect(empty, { target: 32, bytes: 100 });
eq(emptyChk.ok, false, '全透明图判负');
ok(emptyChk.errors.some(e => e.code === 'AS02'), 'alpha 过低 AS02');
ok(emptyChk.errors.some(e => e.code === 'AS03'), '无剪影 AS03');

const opaqueChk = P.inspect(P.createSprite(32, 32, [1, 2, 3, 255]), { target: 32, bytes: 100 });
eq(opaqueChk.ok, false, '满屏不透明判负');
ok(opaqueChk.errors.some(e => e.code === 'AS02'), 'alpha 过高 AS02');

const split = P.createSprite(64, 64);
for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) P.setPixel(split, x, y, [1, 2, 3, 255]);
for (let y = 56; y < 64; y++) for (let x = 56; x < 64; x++) P.setPixel(split, x, y, [1, 2, 3, 255]);
const splitChk = P.inspect(split, { target: 64, bytes: 100 });
near(splitChk.silhouette.largestRatio, 0.5, '两块分离主体最大连通占比 0.5');
ok(splitChk.errors.some(e => e.code === 'AS03'), '剪影不连通 AS03');

const palChk = goodInspect({ report: { quantize: { total: 100, ratioWithin: 0.5, maxAllowedDE: 12 } } });
ok(palChk.errors.some(e => e.code === 'AS04'), '色板命中率不足 AS04');

const ocrChk = goodInspect({ ocr: () => ({ text: 'ACME' }) });
ok(ocrChk.errors.some(e => e.code === 'AS05'), '检出文字 AS05');
ok(goodInspect({ ocr: () => ({ text: '' }) }).ok, 'OCR 无文字放行');

const riskChk = goodInspect({ compliance: () => ({ hits: ['real-logo'] }) });
ok(riskChk.errors.some(e => e.code === 'AS06'), '合规命中 AS06');
ok(goodInspect({ compliance: () => ({ hits: [] }) }).ok, '合规零命中放行');

const bigChk = goodInspect({ bytes: P.MAX_BYTES + 1 });
ok(bigChk.errors.some(e => e.code === 'AS07'), '超 256KB AS07');
const badPng = goodInspect({ png: Uint8Array.from([1, 2, 3]) });
ok(badPng.errors.some(e => e.code === 'AS08'), '坏 PNG 签名 AS08');

const flatSize = P.estimatePngSize(postP.sprite);
ok(flatSize > 0 && flatSize < P.MAX_BYTES, '低熵图估计体积远小于 256KB');
const noise256 = P.createSprite(256, 256);
for (let i = 0; i < noise256.data.length; i++) noise256.data[i] = (i * 2654435761) & 255;
ok(P.estimatePngSize(noise256) > P.MAX_BYTES, '高熵 256×256 估计体积超 256KB');

const png = P.encodePNG(postP.sprite);
const sig = [137, 80, 78, 71, 13, 10, 26, 10];
ok(sig.every((b, i) => png[i] === b), 'PNG 签名正确');
eq((png[16] << 24 | png[17] << 16 | png[18] << 8 | png[19]) >>> 0, postP.sprite.w, 'PNG IHDR 宽度');
eq((png[20] << 24 | png[21] << 16 | png[22] << 8 | png[23]) >>> 0, postP.sprite.h, 'PNG IHDR 高度');

/* ── 组 4：护照 / 入册 ──────────────────────────── */
const run = P.runPipeline({ desc: 'street tree with round canopy', kind: 'prop' }, {
  ocr: () => ({ text: '' }),
  compliance: () => ({ hits: [] })
});
eq(run.ok, true, '端到端管线通过');
eq(run.code, 'PASS', '端到端返回 PASS');
ok(P.isSprite(run.sprite), '端到端返回 sprite');
ok(!!run.passport, '端到端产出护照');
ok(!!run.entry, '端到端产出注册表条目');
eq(run.passport.schema, P.PASSPORT_SCHEMA, '护照 schema');
eq(run.passport.version, 1, '护照版本 1');
eq(run.passport.size.w, P.TARGET.prop, '护照记录尺寸');
eq(run.passport.checks.ok, true, '护照记录机检结论');
eq(run.passport.checks.items.length, run.checks.items.length, '护照保留逐项机检');
eq(run.passport.prompt.seed, run.prompt.seed, '护照记录种子');
eq(run.passport.prompt.params.steps, 30, '护照记录生成参数');
eq(run.passport.post.target.w, P.TARGET.prop, '护照记录后处理目标');
eq(run.passport.post.palette.length, 16, '护照记录 16 色板');
ok(/^[0-9a-f]{16}$/.test(run.passport.hash), '护照内容哈希 16 位');
ok(run.passport.id.startsWith('ugc-'), '护照 id 前缀');
eq(run.passport.bytes, P.estimatePngSize(run.sprite), '护照记录体积口径一致');

const vp = P.verifyPassport(run.passport);
eq(vp.ok, true, '护照自校验通过');
ok(P.passportSummary(run.passport).includes('机检通过'), '护照摘要含机检结论');
ok(P.passportSummary(run.passport).includes(run.passport.id), '护照摘要含 id');
P.freezePassport(run.passport);
ok(Object.isFrozen(run.passport) && Object.isFrozen(run.passport.prompt) && Object.isFrozen(run.passport.checks.items), '护照深度冻结');

const broken = JSON.parse(JSON.stringify(run.passport));
delete broken.hash;
eq(P.verifyPassport(broken).ok, false, '缺哈希的护照判负');
ok(P.verifyPassport(broken).invalid.includes('hash'), '缺哈希错误位');
eq(P.verifyPassport(null).ok, false, '空护照判负');

const run2 = P.runPipeline({ desc: 'street tree with round canopy', kind: 'prop' }, {});
eq(run2.passport.hash, run.passport.hash, '同输入同内容哈希（确定）');
eq(run2.passport.id, run.passport.id, '同输入同 id（确定）');
eq(P.runPipeline({ desc: '', kind: 'prop' }).code, 'E_DESC', '空描述在管线入口被拦');
eq(P.runPipeline({ desc: 'tree', kind: 'prop' }, { generate: () => null }).code, 'E_GEN', '生成器失败返回 E_GEN');
eq(P.runPipeline({ desc: 'tree', kind: 'prop' }, { generate: () => { throw new Error('boom'); } }).code, 'E_GEN', '生成器异常返回 E_GEN');

const e1 = run.entry;
eq(e1.id, run.passport.id, '条目 id 来自护照');
eq(e1.kind, 'prop', '条目类别');
eq(e1.tiles.join('x'), '1x1', '条目默认占格');
eq(e1.license, 'ugc', '生成资产默认 ugc 授权');
eq(e1.source, 'generated', '条目标记 generated');
eq(P.validateEntry(e1).ok, true, '合法条目通过校验');
eq(P.validateEntry(Object.assign({}, e1, { id: 'Bad ID' })).code, 'E_ENTRY', '坏 id E_ENTRY');
eq(P.validateEntry(Object.assign({}, e1, { kind: 'npc' })).code, 'E_ENTRY', '坏类别 E_ENTRY');
eq(P.validateEntry(Object.assign({}, e1, { tiles: [0, 1] })).code, 'E_ENTRY', '坏占格 E_ENTRY');
eq(P.validateEntry(Object.assign({}, e1, { license: '' })).code, 'E_LICENSE', '缺授权 E_LICENSE');
eq(P.validateEntry(Object.assign({}, e1, { place: ['sky'] })).code, 'E_ENTRY', '坏放置域 E_ENTRY');

const before = JSON.stringify(REGISTRY);
const app = P.appendAsset(REGISTRY, e1);
eq(app.ok, true, '入册成功');
eq(app.code, 'ADDED', '入册返回 ADDED');
eq(app.registry.assets.length, REGISTRY.assets.length + 1, '注册表长度 +1');
eq(JSON.stringify(REGISTRY), before, '入册不改写输入注册表');
ok(REGISTRY.assets.every(b => app.registry.assets.some(a => a.id === b.id)), '入册保留既有资产');
eq(app.registry.schema, P.REGISTRY_SCHEMA, '注册表 schema 不变');
eq(app.registry.description, REGISTRY.description, '注册表说明不变');
const dup = P.appendAsset(app.registry, e1);
eq(dup.ok, false, '重复 id 拒绝');
eq(dup.code, 'E_DUP', '重复 id E_DUP');
eq(P.appendAsset({ assets: [] }, e1).ok, true, '无 schema 字段的注册表也可追加');
eq(P.appendAsset({}, e1).code, 'E_SCHEMA', '缺 assets[] E_SCHEMA');
eq(P.appendAsset({ schema: 'other/1', assets: [] }, e1).code, 'E_SCHEMA', 'schema 不符 E_SCHEMA');

const diff = P.diffRegistry(REGISTRY, app.registry);
eq(diff.ok, true, '纯追加的差异检查通过');
eq(diff.removedIds.length, 0, '没有删除既有 id');
eq(diff.addedIds.length, 1, '新增 1 条');
eq(diff.addedIds[0], e1.id, '新增条目 id 正确');
eq(diff.changedIds.length, 0, '既有条目未被改写');
eq(diff.removedKeys.length, 0, '既有字段未被删除');

const cut = JSON.parse(JSON.stringify(REGISTRY));
cut.assets.pop();
const cutDiff = P.diffRegistry(REGISTRY, cut);
eq(cutDiff.ok, false, '删除资产被识别');
eq(cutDiff.removedIds.length, 1, '删除 id 计数');
const changed = JSON.parse(JSON.stringify(REGISTRY));
changed.assets[0].name = '改名';
ok(P.diffRegistry(REGISTRY, changed).changedIds.length === 1, '改写既有条目被识别');
const tightened = JSON.parse(JSON.stringify(REGISTRY));
delete tightened.assets[0].license;
ok(P.diffRegistry(REGISTRY, tightened).removedKeys.length === 1, '删除既有字段被识别');

/* ── 组 5：既有契约不回退（与 judge 同口径的只读预检） ── */
function signature(obj, prefix = '') {
  const out = [];
  if (Array.isArray(obj)) {
    if (obj.length <= 20 && obj.every(x => typeof x !== 'object')) {
      out.push(prefix + '=' + JSON.stringify(obj));
    } else {
      out.push(prefix + '[*]');
    }
    return out;
  }
  if (obj && typeof obj === 'object') {
    for (const k of Object.keys(obj)) {
      out.push(prefix + k);
      out.push(...signature(obj[k], prefix + k + '.'));
    }
  }
  return out;
}
for (const file of ['plot.schema.json', 'assets.registry.json']) {
  const current = new Set(signature(readJson(file)));
  const missing = (BASELINE.files[file] || []).filter(k => !current.has(k));
  eq(missing.length, 0, file + ' 契约基线字段未删除');
}
const currentIds = new Set((readJson('assets.registry.json').assets || []).map(a => a.id));
const missingIds = (BASELINE.assetIds || []).filter(id => !currentIds.has(id));
eq(missingIds.length, 0, '资产注册表 id 未删除');
ok(REGISTRY.assets.length >= (BASELINE.assetIds || []).length, '资产注册表只增不减');
eq(SCHEMA.$id, 'https://flux.world/schemas/flux.plot/1', 'plot schema $id 未变');
eq(SCHEMA.additionalProperties, false, 'plot schema 仍拒绝未知字段');
eq((SCHEMA.required || []).length, 10, 'plot schema 必填项仍为 10');
eq(SCHEMA.properties.size.properties.w.const, 64, '地块尺寸仍为 64');
ok(!('assets' in SCHEMA), '资产注册表未混入 plot schema');
eq(P.appendAsset(REGISTRY, e1).registry.assets.length, REGISTRY.assets.length + 1, '入册是纯追加');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
