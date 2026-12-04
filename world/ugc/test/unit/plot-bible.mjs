#!/usr/bin/env node
/**
 * M31 地块圣经卡单测（L1 unit）
 * 直接加载演示层同一份 plot-bible.js，验证：
 *   - 四张卡（住宅 / 商业 / 市政 / 公园）的允许 / 禁止 / 必带 3 痕迹
 *   - 痕迹缺一条就点名，空地块三条全缺
 *   - 禁止资产、禁止类型、白名单外资产、越界边类型各自报对码
 *   - 能作为校验输入：plugin() 挂进 validatePlot 后按类型判定
 *   - 样本过同一套真实机检，预算 / 占格 / 注册表与资产注册表一致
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

const clone = (v) => JSON.parse(JSON.stringify(v));
const codes = (r) => r.issues.map((i) => i.code);
const hasCode = (r, code) => codes(r).includes(code);
const cardIds = B.CARD_IDS.slice();
const cards = B.cards();
const byId = {};
for (const c of cards) byId[c.id] = c;

/* ── 组 1：卡清单与结构 ─────────────────────────── */
eq(B.CARD_IDS.length, 4, '四类地块四张卡');
eq(B.TRACE_COUNT, 3, '每张卡必带三条痕迹');
eq(cards.length, 4, 'cards() 返回四张');
eq(cardIds.join(','), 'residential,commercial,civic,park', '卡 id 与 M30 四种母题同名');
eq(byId.residential.name, '住宅地块', '住宅卡名称');
eq(byId.commercial.name, '商业地块', '商业卡名称');
eq(byId.civic.name, '市政地块', '市政卡名称');
eq(byId.park.name, '公园地块', '公园卡名称');

for (const c of cards) {
  ok(c.hint.length > 0, c.id + ' 有一句定位');
  ok(c.allow.assets.length >= 8, c.id + ' 允许资产不少于 8 类');
  ok(c.ban.assets.length >= 3, c.id + ' 禁止资产不少于 3 类');
  ok(c.allow.kinds.includes('surface'), c.id + ' 允许地面');
  ok(c.allow.edges.includes('road'), c.id + ' 允许临街');
  ok(!c.allow.edges.includes('water'), c.id + ' 不允许把水边当接口');
  ok(c.sample.length >= 5, c.id + ' 自带样本不少于五件');
  eq(c.traces.length, 3, c.id + ' 必带三条痕迹');
  eq(new Set(c.traces.map((t) => t.id)).size, 3, c.id + ' 三条痕迹 id 互不相同');
  for (const t of c.traces) {
    ok(t.label.length > 0, c.id + '/' + t.id + ' 有中文标签');
    ok(Array.isArray(t.assets) && t.assets.length > 0, c.id + '/' + t.id + ' 有可命中的资产');
  }
}

ok(byId.civic.allow.kinds.includes('landmark'), '市政卡允许地标');
ok(byId.civic.ban.kinds.length === 0, '市政卡不禁任何内容类型');
for (const id of ['residential', 'commercial', 'park']) {
  ok(byId[id].ban.kinds.includes('landmark'), id + ' 禁止地标（地标只属市政）');
}
ok(byId.residential.ban.assets.includes('shop-01'), '住宅卡禁商店');
ok(byId.residential.ban.assets.includes('tower-01'), '住宅卡禁塔楼');
ok(byId.commercial.ban.assets.includes('tower-01'), '商业卡禁塔楼');
ok(byId.park.ban.kinds.includes('building'), '公园卡禁建筑');
ok(byId.park.ban.assets.includes('res-01'), '公园卡禁住宅');

eq(B.cardOf('NOPE'), null, '未知卡返回 null');
eq(B.summary('NOPE'), '', '未知卡摘要为空');
ok(B.summary('park').includes('公园地块'), '公园摘要含卡名');
ok(B.summary('park').includes('必带'), '摘要列出必带痕迹');
eq(B.format, B.summary, 'format 是 summary 别名');

const mut = B.cards();
mut[0].name = '被改坏的卡';
eq(B.cardOf('residential').name, '住宅地块', 'cards() 返回副本，改不坏内置卡');
const mut2 = B.cardOf('park');
mut2.traces[0].assets.push('tower-01');
ok(!B.cardOf('park').traces[0].assets.includes('tower-01'), 'cardOf 返回深副本');

/* ── 组 2：必带三痕迹 ───────────────────────────── */
for (const id of cardIds) {
  const plot = B.samplePlot(id);
  ok(!!plot, id + ' 样本是完整地块');
  eq(plot.schema, 'flux.plot/1', id + ' 样本带 schema');
  eq(plot.size.w, 64, id + ' 样本地块宽');
  ok(Number.isInteger(plot.budget.tris) && plot.budget.tris > 0, id + ' 样本三角预算为正整数');
  ok(Number.isInteger(plot.budget.draws) && plot.budget.draws > 0, id + ' 样本批次预算为正整数');
  const r = B.check(plot, id);
  ok(r.ok, id + ' 样本过本卡');
  eq(r.code, 'OK', id + ' 样本返回 OK');
  eq(r.issues.length, 0, id + ' 样本零问题');
  eq(r.traces.total, 3, id + ' 痕迹总数三条');
  eq(r.traces.hit.length, 3, id + ' 三条痕迹全命中');
  eq(r.traces.missing.length, 0, id + ' 没有缺失痕迹');
}

// 逐条抽掉痕迹资产：必须点名缺哪一条
for (const id of cardIds) {
  const card = B.cardOf(id);
  for (const trace of card.traces) {
    const plot = clone(B.samplePlot(id));
    plot.content = plot.content.filter((c) => !trace.assets.includes(c.asset));
    const r = B.check(plot, id);
    ok(!r.ok, id + ' 缺 ' + trace.label + ' 判负');
    ok(r.traces.missing.includes(trace.id), id + ' 缺失清单点名 ' + trace.id);
    ok(r.issues.some((i) => i.code === 'P305' && i.msg.includes(trace.label)),
      id + ' 报 P305 且带痕迹标签 ' + trace.label);
  }
}

const empty = B.check({ content: [] }, 'residential');
ok(!empty.ok, '空地块判负');
eq(empty.traces.missing.length, 3, '空地块三条痕迹全缺');
eq(empty.issues.filter((i) => i.code === 'P305').length, 3, '空地块三条 P305');

const noContent = B.check({}, 'commercial');
ok(!noContent.ok, '缺 content 判负');
ok(hasCode(noContent, 'P301'), '缺 content 报 P301');
eq(noContent.traces.missing.length, 3, '缺 content 三条痕迹全缺');

/* ── 组 3：允许 / 禁止 ─────────────────────────── */
let res = clone(B.samplePlot('residential'));
res.content.push({ kind: 'prop', asset: 'shop-01', tiles: [2, 3], pos: [50, 0, 50] });
let r = B.check(res, 'residential');
ok(!r.ok, '住宅摆商店判负');
ok(r.issues.some((i) => i.code === 'P303' && i.msg.includes('shop-01')), '禁资产报 P303 并点名 shop-01');
ok(!r.issues.some((i) => i.code === 'P302' && i.path && i.path.endsWith('.asset')),
  '禁资产不再重复报 P302（禁止优先）');

res = clone(B.samplePlot('residential'));
res.content.push({ kind: 'landmark', tiles: [2, 2], pos: [50, 0, 50] });
r = B.check(res, 'residential');
ok(hasCode(r, 'P303'), '住宅摆地标报 P303');
ok(r.issues.some((i) => i.code === 'P303' && i.msg.includes('landmark')), '禁止类型点名 landmark');

res = clone(B.samplePlot('residential'));
res.content.push({ kind: 'prop', asset: 'lamp-02', tiles: [1, 1], pos: [52, 0, 52] });
r = B.check(res, 'residential');
ok(hasCode(r, 'P302'), '白名单外资产报 P302');
ok(r.issues.some((i) => i.code === 'P302' && i.msg.includes('lamp-02')), 'P302 点名 lamp-02');

res = clone(B.samplePlot('residential'));
res.edges.w = [{ kind: 'water', offset: 10, width: 2 }];
r = B.check(res, 'residential');
ok(hasCode(r, 'P304'), '住宅用水边报 P304');
ok(r.issues.some((i) => i.code === 'P304' && i.msg.includes('water')), 'P304 点名 water');

const park = clone(B.samplePlot('park'));
park.content.push({ kind: 'building', asset: 'res-01', tiles: [2, 2], pos: [50, 0, 50] });
r = B.check(park, 'park');
ok(!r.ok, '公园摆建筑判负');
ok(r.issues.some((i) => i.code === 'P303' && i.msg.includes('building')), '公园禁建筑点名 building');
ok(r.issues.some((i) => i.code === 'P303' && i.msg.includes('res-01')), '公园禁住宅资产点名 res-01');

const civicAgainstRes = B.check(B.samplePlot('residential'), 'civic');
ok(!civicAgainstRes.ok, '住宅样本过市政卡判负');
ok(civicAgainstRes.issues.some((i) => i.code === 'P305'), '错卡会缺该卡必带痕迹');

ok(hasCode(B.check(null, 'residential'), 'P301'), '空地块报 P301');
ok(hasCode(B.check({ content: 'x' }, 'residential'), 'P301'), 'content 非数组报 P301');
ok(hasCode(B.check(B.samplePlot('residential'), 'NOPE'), 'P301'), '未知卡报 P301');
eq(B.check(B.samplePlot('residential'), 'NOPE').plotId, 'bible-residential/p-0001', '报告回显地块号');

/* ── 组 4：作为校验输入（plugin / classify） ─────── */
const plug = B.plugin();
eq(plug.id, 'bible', '插件 id');
eq(plug.rules.length, 1, '插件一条规则');
eq(plug.rules[0].code, 'P300', '规则码 P300');
eq(typeof plug.rules[0].check, 'function', '规则可执行');

for (const id of cardIds) {
  eq(B.classify(B.samplePlot(id)), id, id + ' 样本能被反推回本卡');
}
eq(B.classify({ content: [] }), null, '空内容反推不出类型');
eq(B.classify({ content: [{ kind: 'prop', asset: 'npc-walker' }] }), null, '只有人影时反推不出类型');
eq(B.classify({ content: [{ kind: 'prop', asset: 'water-01' }] }), 'park', '水面反推公园');
eq(B.classify({ content: [{ kind: 'landmark', asset: 'tower-01' }] }), 'civic', '地标反推市政');
eq(B.classify({ content: [{ kind: 'building', asset: 'shop-01' }] }), 'commercial', '商店反推商业');

// 卡对象（不只是 id）也能当校验输入
for (const id of cardIds) {
  ok(B.check(B.samplePlot(id), B.cardOf(id)).ok, id + ' 用卡对象校验样本也过');
}

let self = B.selfCheck();
ok(self.ok, '卡自检全绿');
eq(self.code, 'OK', '自检返回 OK');
eq(self.cards, 4, '自检回显四张卡');
eq(self.issues.filter((i) => i.level === 'error').length, 0, '自检没有错误项');

const badSelf = B.selfCheck(['tree-01']);
ok(!badSelf.ok, '缺资产的自检判负');
ok(badSelf.issues.some((i) => i.code === 'P306' && i.msg.includes('plaza-01')),
  '自检点名未登记资产 plaza-01');

/* ── 组 5：真实机检 / 预算 / 契约与接线 ─────────── */
const plugins = await loadPlugins();
const registry = loadRegistry();

for (const id of cardIds) {
  const plot = B.samplePlot(id);
  const ra = await validatePlot(plot, { registry, plugins });
  ok(ra.ok, id + ' 样本过真实机检');
  eq(ra.errors.length, 0, id + ' 样本零错误');
  eq(ra.warns.length, 0, id + ' 样本零警告');

  const withBible = await validatePlot(plot, { registry, plugins: plugins.concat([B.plugin()]) });
  ok(withBible.ok, id + ' 挂上圣经卡插件后仍然全绿');
  eq(withBible.issues.filter((i) => /^P3/.test(i.code)).length, 0,
    id + ' 自动判定命中本卡，不产 P3 问题');
}

const wrong = await validatePlot(B.samplePlot('residential'), {
  registry,
  plugins: plugins.concat([B.plugin('civic')])
});
ok(!wrong.ok, '住宅样本挂市政卡判负');
ok(wrong.issues.some((i) => i.code === 'P305'), '错卡报 P305（缺服务 / 地标痕迹）');
ok(wrong.issues.some((i) => i.code === 'P302'), '错卡报 P302（住宅里的人影不在市政白名单）');

const regMap = new Map((readJson('assets.registry.json').assets || []).map((a) => [a.id, a]));
ok(B.selfCheck(regMap).ok, '带注册表的卡自检全绿');
eq(B.selfCheck(regMap).issues.filter((i) => i.level === 'error').length, 0, '带注册表自检零错误');
for (const card of cards) {
  const plot = B.samplePlot(card.id);
  let tris = 0;
  const draws = new Set();
  for (const c of plot.content) {
    const meta = regMap.get(c.asset);
    ok(!!meta, card.id + ' 样本资产已登记 ' + c.asset);
    if (!meta) continue;
    tris += meta.tris;
    draws.add(c.asset);
    if (Array.isArray(c.tiles)) eq(c.tiles.join('×'), meta.tiles.join('×'), card.id + ' ' + c.asset + ' 占格与注册表一致');
  }
  eq(plot.budget.tris, tris, card.id + ' 样本三角预算与注册表一致');
  eq(plot.budget.draws, draws.size, card.id + ' 样本批次预算与去重资产数一致');

  const refs = card.allow.assets.concat(card.ban.assets);
  for (const t of card.traces) refs.push(...t.assets);
  for (const c of card.sample) if (c.asset) refs.push(c.asset);
  for (const ref of refs) ok(regMap.has(ref), card.id + ' 卡引用的资产已登记：' + ref);
}

for (const id of Object.keys(B.ASSET_TRIS)) {
  const meta = regMap.get(id);
  ok(!!meta, '预算查找表资产已入册：' + id);
  if (meta) eq(B.ASSET_TRIS[id], meta.tris, id + ' 预算三角数与注册表一致');
}

const html = readText('demo/index.html');
const bibleTag = html.indexOf('js/plot-bible.js');
ok(bibleTag > 0, '页面加载 plot-bible.js');
ok(bibleTag < html.indexOf('js/ui.js'), '圣经卡先于 ui.js 加载');
ok(bibleTag > html.indexOf('js/core.js'), '圣经卡晚于 core.js 加载');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!Object.prototype.hasOwnProperty.call(schema.properties, 'bible'), 'schema 没有新增 bible 字段');
ok(!!schema.properties.extensions, 'extensions 扩展位仍在');
const regFile = readJson('assets.registry.json');
ok((regFile.assets || []).length >= 23, '资产注册表条目未被删减');

const src = readText('demo/js/plot-bible.js');
ok(!src.includes('getElementById'), '圣经卡模块零 DOM');
ok(!src.includes('require('), '圣经卡模块零 require 依赖');
ok(src.includes('root.UGC.plotBible'), '浏览器侧挂到 UGC.plotBible');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
