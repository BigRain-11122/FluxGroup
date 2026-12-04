#!/usr/bin/env node
/**
 * M32 视觉公理表单测（L1 unit）
 * 直接加载演示层同一份 plot-axiom.js，验证：
 *   - 五种色板与 schema 的 palette 枚举同源，相容清单自洽
 *   - 四档磨损按年轮年龄推算，显式档位 / 比例 / 非法值各有落点
 *   - 光源白名单只放行三件，招牌在暖阳 / 单色世界熄灯
 *   - 越界资产降级 exact → palette → light-off → placeholder → hidden
 *   - 与 M31 样本、真实机检、资产注册表、schema 契约、页面加载顺序对齐
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const A = require(path.join(ROOT, 'demo', 'js', 'plot-axiom.js'));
const B = require(path.join(ROOT, 'demo', 'js', 'plot-bible.js'));

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const readText = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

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

const hasCode = (r, code) => r.issues.some((i) => i.code === code);
const hexOk = (v) => typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v);
const sumHex = (h) => parseInt(h.slice(1, 3), 16) + parseInt(h.slice(3, 5), 16) + parseInt(h.slice(5, 7), 16);

const DAY = 24 * 60 * 60 * 1000;
const NOW = 1800000000000;
const agedPlot = (age) => ({ history: [{ author: '测试', at: NOW - age, action: 'create' }] });
const allIds = Object.keys(A.ASSET_VISUAL).sort();

/* ── 组 1：色板表 ─────────────────────────────── */
eq(A.PALETTE_IDS.length, 5, '五种色板');
eq(A.PALETTE_IDS.join(','), 'warm,cool,neutral,neon,mono', '色板 id 与 schema 枚举同序');
eq(A.palettes().length, 5, 'palettes() 返回五张');
eq(A.paletteOf('warm').name, '暖阳', '暖阳色板名称');
eq(A.paletteOf('cool').name, '冷雾', '冷雾色板名称');
eq(A.paletteOf('neutral').name, '中性', '中性色板名称');
eq(A.paletteOf('neon').name, '霓虹', '霓虹色板名称');
eq(A.paletteOf('mono').name, '单色', '单色色板名称');

for (const p of A.palettes()) {
  ok(hexOk(p.base) && hexOk(p.light) && hexOk(p.shade) && hexOk(p.wash) && hexOk(p.accent),
    p.id + ' 五个颜色都是六位十六进制');
  ok(Array.isArray(p.accept) && p.accept.length >= 2, p.id + ' 有相容色板清单');
  ok(p.accept.includes(p.id), p.id + ' 相容清单包含自身');
  for (const other of p.accept) ok(A.PALETTE_IDS.includes(other), p.id + ' 相容色板已登记：' + other);
}

eq(A.paletteOf('warm').accept.join(','), 'warm,neutral', '暖阳只容暖阳与中性');
eq(A.paletteOf('cool').accept.join(','), 'cool,neutral', '冷雾只容冷雾与中性');
eq(A.paletteOf('mono').accept.join(','), 'mono,neutral', '单色只容单色与中性');
for (const id of A.PALETTE_IDS) {
  ok(A.paletteAccepts('neutral', id), '中性色板容得下 ' + id);
  ok(A.paletteAccepts('neon', id), '霓虹色板容得下 ' + id);
}
ok(A.paletteAccepts('warm', 'warm'), '暖阳容暖阳');
ok(!A.paletteAccepts('warm', 'cool'), '暖阳不容冷雾');
ok(!A.paletteAccepts('mono', 'neon'), '单色不容霓虹');

eq(A.paletteOf('NOPE'), null, '未知色板返回 null');
eq(A.summary('NOPE'), '', '未知色板摘要为空');
ok(A.summary('neon').includes('霓虹'), '霓虹摘要含色板名');
ok(A.summary('neon').includes('光源'), '摘要列出光源');
eq(A.format, A.summary, 'format 是 summary 别名');

const mutPal = A.palettes();
mutPal[0].name = '被改坏的色板';
eq(A.paletteOf('warm').name, '暖阳', 'palettes() 返回副本，改不坏内置表');

eq(A.WEAR_IDS.join(','), 'fresh,used,weathered,ruin', '四档磨损顺序');
eq(A.wearLevels().length, 4, 'wearLevels() 返回四档');
const mutWear = A.wearLevels();
mutWear[0].darken = 9;
eq(A.wearLevels()[0].darken, 0, 'wearLevels() 返回副本，改不坏内置表');
for (const w of A.wearLevels()) {
  ok(w.label.length > 0, w.id + ' 有中文标签');
  ok(w.darken >= 0 && w.darken <= 1, w.id + ' 压暗系数在 0~1');
  ok(w.desaturate >= 0 && w.desaturate <= 1, w.id + ' 降饱和系数在 0~1');
  ok(['smooth', 'worn', 'rough', 'broken'].includes(w.roughness), w.id + ' 有粗糙度档');
}

/* ── 组 2：磨损 ───────────────────────────────── */
eq(A.wearOf(agedPlot(1000), { now: NOW }).id, 'fresh', '一小时前新建 → 新成');
eq(A.wearOf(agedPlot(2 * DAY), { now: NOW }).id, 'used', '两天前 → 常用');
eq(A.wearOf(agedPlot(10 * DAY), { now: NOW }).id, 'weathered', '十天前 → 风雨');
eq(A.wearOf(agedPlot(40 * DAY), { now: NOW }).id, 'ruin', '四十天前 → 残迹');
eq(A.wearOf({}, { now: NOW }).id, 'fresh', '没有年轮按新成算');
eq(A.wearOf({ history: [{ at: NOW + 999999, action: 'create' }] }, { now: NOW }).id, 'fresh', '未来时间不产生负年龄');
eq(A.wearOf(agedPlot(10 * DAY), { now: NOW }).age, 10 * DAY, '年龄按毫秒回显');
eq(A.wearOf({ extensions: { wear: 'weathered' } }, { now: NOW }).id, 'weathered', 'extensions.wear 直接指定');
eq(A.wearOf(agedPlot(0), { now: NOW, wear: 2 }).id, 'weathered', '整数 2 = 第三档');
eq(A.wearOf(agedPlot(0), { now: NOW, wear: 0.9 }).id, 'ruin', '比例 0.9 = 残迹');
eq(A.wearOf(agedPlot(0), { now: NOW, wear: 0.1 }).id, 'fresh', '比例 0.1 = 新成');
eq(A.wearOf(agedPlot(0), { now: NOW, wear: 0.6 }).id, 'weathered', '比例 0.6 = 风雨');

const badWear = A.wearOf({ extensions: { wear: 'rusty' } }, { now: NOW });
ok(!badWear.ok, '未知磨损档判负');
eq(badWear.code, 'E_WEAR', '未知磨损档返回 E_WEAR');
const badWearCheck = A.check({ palette: 'neutral', extensions: { wear: 'rusty' } }, { now: NOW });
ok(hasCode(badWearCheck, 'V405'), '未知磨损档报 V405');
ok(!badWearCheck.ok, '未知磨损档让公理校验判负');

const freshView = A.resolve({ kind: 'prop', asset: 'bench-01' }, { palette: 'warm', wear: 'fresh' });
const ruinView = A.resolve({ kind: 'prop', asset: 'bench-01' }, { palette: 'warm', wear: 'ruin' });
eq(freshView.wear.id, 'fresh', '降级结果回显新成');
eq(ruinView.wear.id, 'ruin', '降级结果回显残迹');
ok(freshView.colors.top !== ruinView.colors.top, '不同磨损画出不同颜色');
ok(sumHex(ruinView.colors.top) < sumHex(freshView.colors.top), '残迹比新成更暗');
ok(ruinView.wear.roughness === 'broken', '残迹粗糙度为 broken');

/* ── 组 3：光源白名单 ─────────────────────────── */
eq(A.lightSources().map((s) => s.id).join(','), 'lamp-01,lamp-02,sign-01', '光源白名单三件');
const mutLight = A.lightSources();
mutLight[0].radius = 999;
eq(A.lightFor('lamp-01', 'warm').radius, 4, 'lightSources() 返回副本，改不坏内置表');

const lampWarm = A.lightFor('lamp-01', 'warm');
ok(!!lampWarm && lampWarm.ok, '路灯在暖阳世界可亮');
eq(lampWarm.color, '#f4e6a8', '路灯发光色');
ok(lampWarm.radius > 0 && lampWarm.intensity > 0, '路灯有半径与强度');
ok(A.lightFor('lamp-01', 'mono').ok, '路灯在单色世界也可亮');

const signNeon = A.lightFor('sign-01', 'neon');
ok(!!signNeon && signNeon.ok, '招牌在霓虹世界可亮');
const signWarm = A.lightFor('sign-01', 'warm');
ok(!!signWarm && !signWarm.ok, '招牌在暖阳世界不可亮');
eq(signWarm.reason, 'palette', '招牌越界原因是色板');
const signMono = A.lightFor('sign-01', 'mono');
ok(!!signMono && !signMono.ok, '招牌在单色世界不可亮');

eq(A.lightFor('res-01', 'warm'), null, '非发光件没有光源对象');
eq(A.lightFor('ghost-01', 'warm'), null, '未登记资产没有光源对象');
ok(A.isEmissiveId('lamp-99'), 'lamp-99 看起来像灯');
ok(A.isEmissiveId('neon-bar'), 'neon-bar 看起来像灯');
ok(!A.isEmissiveId('shop-01'), 'shop-01 不像灯');

const lightFlags = allIds.filter((id) => A.ASSET_VISUAL[id].light);
eq(lightFlags.sort().join(','), 'lamp-01,lamp-02,sign-01', '只有三件资产标记发光');

const warmSignPlot = A.check({ palette: 'warm', content: [{ kind: 'prop', asset: 'sign-01' }] });
ok(warmSignPlot.ok, '暖阳世界的招牌只是降级，不是结构错误');
ok(warmSignPlot.warns.some((i) => i.code === 'V404'), '暖阳世界的招牌报 V404 警告');
ok(warmSignPlot.warns.some((i) => i.code === 'V404' && i.msg.includes('白名单')),
  'V404 点名光源白名单');

const neutralSignPlot = A.check({ palette: 'neutral', content: [{ kind: 'prop', asset: 'sign-01' }] });
eq(neutralSignPlot.issues.filter((i) => i.code === 'V404').length, 0, '中性世界的招牌不报 V404');

const ghostLamp = A.check({ palette: 'neutral', content: [{ kind: 'prop', asset: 'lamp-99' }] });
ok(ghostLamp.warns.some((i) => i.code === 'V404' && i.msg.includes('lamp-99')),
  '未登记光源点名为 V404');
ok(ghostLamp.warns.some((i) => i.code === 'V406'), '未登记资产同时报 V406');

const warmSignView = A.resolve({ kind: 'prop', asset: 'sign-01' }, { palette: 'warm' });
eq(warmSignView.level, 'light-off', '暖阳世界招牌降级为熄灯');
eq(warmSignView.code, 'AX_LIGHT_OFF', '熄灯档代码');
eq(warmSignView.glow, null, '熄灯后没有 glow');
const neonSignView = A.resolve({ kind: 'prop', asset: 'sign-01' }, { palette: 'neon' });
eq(neonSignView.level, 'exact', '霓虹世界招牌原样');
ok(!!neonSignView.glow && neonSignView.glow.color === '#efcf3f', '霓虹世界招牌有 glow');
const monoLampView = A.resolve({ kind: 'prop', asset: 'lamp-01' }, { palette: 'mono' });
ok(!!monoLampView.glow, '单色世界的路灯仍可亮');

/* ── 组 4：越界资产降级 ───────────────────────── */
const ghost = A.resolve({ kind: 'building', asset: 'ghost-01' }, { palette: 'neutral' });
eq(ghost.level, 'placeholder', '未登记资产降级为灰盒');
eq(ghost.code, 'AX_PLACEHOLDER', '灰盒档代码');
ok(ghost.placeholder && ghost.degraded, '灰盒标记与降级标记');
eq(ghost.colors.top, '#7a7470', '建筑灰盒顶面颜色与 M23 一致');

const hidden = A.resolve({ kind: 'building', asset: 'ghost-01' }, { palette: 'neutral', allowPlaceholder: false });
eq(hidden.level, 'hidden', '禁止占位时降级为不画');
ok(!hidden.ok, '不画档 ok=false');
eq(hidden.colors, null, '不画档没有颜色');

const noAsset = A.resolve({ kind: 'prop' }, { palette: 'neutral' });
eq(noAsset.level, 'hidden', '没有 asset 的项不画');

const shopWarm = A.resolve({ kind: 'building', asset: 'shop-01' }, { palette: 'warm' });
eq(shopWarm.level, 'palette', '冷雾商店进暖阳世界降级为重着色');
eq(shopWarm.code, 'AX_PALETTE', '重着色档代码');
ok(shopWarm.colors.top !== '#cdd8e4', '重着色后顶面颜色改变');
ok(hexOk(shopWarm.colors.top), '重着色仍输出合法颜色');

const shopNeutral = A.resolve({ kind: 'building', asset: 'shop-01' }, { palette: 'neutral' });
eq(shopNeutral.level, 'exact', '中性世界商店原样');
eq(shopNeutral.colors.top, '#cdd8e4', '原样顶面颜色不变');

const resWarm = A.resolve({ asset: 'res-01' }, { palette: 'warm' });
eq(resWarm.level, 'exact', '暖阳住宅在暖阳世界原样');
const resCool = A.resolve({ asset: 'res-01' }, { palette: 'cool' });
eq(resCool.level, 'palette', '暖阳住宅进冷雾世界重着色');

const warmPlot = {
  palette: 'warm',
  content: [
    { kind: 'building', asset: 'res-01' },
    { kind: 'building', asset: 'shop-01' },
    { kind: 'prop', asset: 'sign-01' },
    { kind: 'prop', asset: 'ghost-01' }
  ],
  rooms: { 'r-main': { size: { w: 8, h: 8 }, items: [{ kind: 'prop', asset: 'lamp-02' }] } }
};
const before = JSON.stringify(warmPlot);
const all = A.resolveAll(warmPlot, {});
eq(JSON.stringify(warmPlot), before, 'resolveAll 不改入参');
eq(all.total, 5, '地块 + 房间共五件');
eq(all.counts.exact, 2, '原样两件（住宅 / 落地灯）');
eq(all.counts.palette, 1, '重着色一件（商店）');
eq(all.counts.lightOff, 1, '熄灯一件（招牌）');
eq(all.counts.placeholder, 1, '灰盒一件（未登记件）');
eq(all.counts.hidden, 0, '没有被隐藏的件');
eq(all.degraded, 3, '降级三件');
ok(all.ok, '没有隐藏件时整块地可画');
ok(all.items.some((i) => i.path === 'rooms.r-main.items[0]'), '房间内件也走降级');
ok(all.items.some((i) => i.where === 'room'), '结果标记房间来源');

const emptyAll = A.resolveAll(null, {});
eq(emptyAll.total, 0, '空输入零件');
eq(emptyAll.degraded, 0, '空输入零降级');
ok(emptyAll.ok, '空输入 ok');

const hiddenAll = A.resolveAll({ palette: 'neutral', content: [{ kind: 'prop', asset: 'ghost-01' }] },
  { allowPlaceholder: false });
eq(hiddenAll.counts.hidden, 1, '禁止占位时计数为 hidden');
ok(!hiddenAll.ok, '有隐藏件时整块地 ok=false');

const item = { kind: 'prop', asset: 'sign-01' };
const itemBefore = JSON.stringify(item);
A.resolve(item, { palette: 'warm' });
eq(JSON.stringify(item), itemBefore, 'resolve 不改入参');

/* ── 组 5：真实机检 / 契约 / 接线 ───────────────── */
const plugins = await loadPlugins();
const registry = loadRegistry();

for (const id of B.CARD_IDS) {
  const sample = B.samplePlot(id);
  const ax = A.check(sample);
  ok(ax.ok, id + ' 圣经卡样本过视觉公理');
  eq(ax.errors.length, 0, id + ' 样本零公理错误');
  eq(ax.issues.filter((i) => /^V4/.test(i.code)).length, 0, id + ' 样本零 V4 问题');

  const withAxiom = await validatePlot(sample, { registry, plugins: plugins.concat([A.plugin()]) });
  ok(withAxiom.ok, id + ' 挂上视觉公理插件后仍然全绿');
  eq(withAxiom.issues.filter((i) => /^V4/.test(i.code)).length, 0,
    id + ' 中性样本不产 V4 问题');
}

const warmRes = B.samplePlot('residential');
warmRes.palette = 'warm';
warmRes.content.push({ kind: 'building', asset: 'shop-01', tiles: [2, 3], pos: [52, 0, 52] });
const warmCheck = A.check(warmRes);
ok(warmCheck.ok, '暖阳住宅 + 冷雾商店只是风格警告');
ok(warmCheck.warns.some((i) => i.code === 'V403'), '色板越界报 V403 警告');
const warmValidate = await validatePlot(warmRes, { registry, plugins: plugins.concat([A.plugin()]) });
ok(warmValidate.ok, '带 V403 警告的地块仍过真实机检');

const badPalette = { palette: 'ultraviolet', content: [] };
const badCheck = A.check(badPalette);
ok(!badCheck.ok, '未知地块色板判负');
ok(badCheck.errors.some((i) => i.code === 'V401'), '未知地块色板报 V401');
ok(badCheck.errors.some((i) => i.code === 'V401' && i.msg.includes('ultraviolet')), 'V401 点名越界值');

const badItem = B.samplePlot('park');
badItem.content.push({ kind: 'prop', asset: 'tree-01', palette: 'ultraviolet', pos: [50, 0, 50] });
const badItemCheck = A.check(badItem);
ok(!badItemCheck.ok, '未知内容色板判负');
ok(badItemCheck.errors.some((i) => i.code === 'V402'), '未知内容色板报 V402');

const plug = A.plugin();
eq(plug.id, 'axiom', '插件 id');
eq(plug.rules.length, 1, '插件一条规则');
eq(plug.rules[0].code, 'V400', '规则码 V400');
eq(typeof plug.rules[0].check, 'function', '规则可执行');
const plugOut = plug.rules[0].check(badPalette, {});
ok(Array.isArray(plugOut), '插件规则返回数组');
ok(plugOut.some((i) => i.code === 'V401'), '插件规则透传 V401');

const regMap = new Map((readJson('assets.registry.json').assets || []).map((a) => [a.id, a]));
const self = A.selfCheck(regMap);
ok(self.ok, '视觉表与资产注册表对账全绿');
eq(self.code, 'OK', '自检返回 OK');
ok(self.assets >= 23, '视觉表至少覆盖二十三种资产');
eq(self.palettes, 5, '自检回显五种色板');
eq(self.lights, 3, '自检回显三件光源');
eq(self.issues.filter((i) => i.level === 'error').length, 0, '自检没有错误项');
ok(A.selfCheck().ok, '不传注册表时表内自检也全绿');

for (const id of regMap.keys()) {
  ok(!!A.ASSET_VISUAL[id], '注册表资产有视觉规格：' + id);
  if (A.ASSET_VISUAL[id]) eq(A.ASSET_VISUAL[id].kind, regMap.get(id).kind, id + ' kind 与注册表一致');
}
for (const id of allIds) ok(regMap.has(id), '视觉表资产已入册：' + id);

const missingVisual = A.selfCheck(allIds.concat(['ghost-01']));
ok(!missingVisual.ok, '注册表多出未登记视觉的资产时自检判负');
ok(missingVisual.issues.some((i) => i.code === 'X401' && i.msg.includes('ghost-01')),
  '自检点名缺少视觉规格的 ghost-01');

const orphanVisual = A.selfCheck(allIds.filter((id) => id !== 'plaza-01'));
ok(!orphanVisual.ok, '视觉表多出未入册资产时自检判负');
ok(orphanVisual.issues.some((i) => i.code === 'X402' && i.msg.includes('plaza-01')),
  '自检点名未入册的 plaza-01');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!Object.prototype.hasOwnProperty.call(schema.properties, 'axiom'), 'schema 没有新增 axiom 字段');
ok(!!schema.properties.extensions, 'extensions 扩展位仍在');
eq(schema.properties.palette.enum.join(','), 'warm,cool,neutral,neon,mono', 'schema 色板枚举未变');
const regFile = readJson('assets.registry.json');
ok((regFile.assets || []).length >= 23, '资产注册表条目未被删减');

const html = readText('demo/index.html');
const axiomTag = html.indexOf('js/plot-axiom.js');
ok(axiomTag > 0, '页面加载 plot-axiom.js');
ok(axiomTag > html.indexOf('js/core.js'), '视觉公理晚于 core.js 加载');
ok(axiomTag > html.indexOf('js/plot-bible.js'), '视觉公理晚于圣经卡加载');
ok(axiomTag < html.indexOf('js/ui.js'), '视觉公理先于 ui.js 加载');

const src = readText('demo/js/plot-axiom.js');
ok(!src.includes('getElementById'), '视觉公理模块零 DOM');
ok(!src.includes('require('), '视觉公理模块零 require 依赖');
ok(src.includes('root.UGC.plotAxiom'), '浏览器侧挂到 UGC.plotAxiom');
ok(src.includes('flux.axiom/1'), '模块声明 flux.axiom/1');

/* ── 汇总 ───────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
