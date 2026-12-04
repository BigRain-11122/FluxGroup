#!/usr/bin/env node
/**
 * M25 world.lock 闭包单测（L1 unit）
 * 直接加载演示层同一份 plot-world-lock.js，验证：
 *   1. lock 快照：manifest → lock、digest 自校验、篡改必红、label 与确定性
 *   2. 对账：锁 vs 新清单（漂移 / 缺失 / 多件）、锁 vs 资产注册表（逐件指纹）
 *   3. 闭包：地块 content / rooms.items 引用的资产是否都在锁内
 *   4. 一键复现：只收哈希匹配的内容，重建清单与 manifestHash 对账
 *   5. 契约：schema / 资产注册表 / 页面加载、模块零 DOM
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const DIR = path.join(ROOT, 'demo', 'js');
const D = require(path.join(DIR, 'plot-distribution.js'));
const L = require(path.join(DIR, 'plot-world-lock.js'));

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const readText = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const clone = (v) => JSON.parse(JSON.stringify(v));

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

function deepEq(actual, expected, msg) {
  if (JSON.stringify(actual) === JSON.stringify(expected)) pass++;
  else failures.push(`${msg}（实际 ${JSON.stringify(actual)}，期望 ${JSON.stringify(expected)}）`);
}

/* ── 夹具 ─────────────────────────────────────── */
const ASSET = (id, extra) => Object.assign({
  id: id,
  name: id,
  kind: 'prop',
  tiles: [1, 1],
  license: 'official',
  source: 'handmade'
}, extra || {});

const tree = ASSET('tree-01', { name: '树' });
const lamp = ASSET('lamp-01', { name: '路灯' });
const bench = ASSET('bench-01', { name: '长椅' });
const res = ASSET('res-01', { name: '住宅', kind: 'building', tiles: [2, 2] });
const shop = ASSET('shop-01', { name: '商店', kind: 'building', tiles: [2, 3] });
const ASSETS = [tree, lamp, bench, res];

function plot(n, content, rooms) {
  const out = {
    schema: 'flux.plot/1',
    id: 'city-01/p-' + String(n).padStart(4, '0'),
    author: { id: 'u1', name: '阿澄' },
    version: 1,
    size: { w: 64, h: 64 },
    origin: { x: 0, z: 0 },
    edges: { n: [], e: [], s: [], w: [] },
    palette: 'warm',
    budget: { tris: 0, draws: 0 },
    content: content || []
  };
  if (rooms) out.rooms = rooms;
  return out;
}

const p1 = plot(1, [
  { kind: 'prop', asset: 'tree-01', pos: [0, 0, 0] },
  { kind: 'prop', asset: 'lamp-01', pos: [1, 0, 0] }
], {
  r1: { size: { w: 8, h: 8 }, items: [{ kind: 'prop', asset: 'bench-01', pos: [0, 0, 0] }] }
});
const p2 = plot(2, [{ kind: 'prop', asset: 'tree-01', pos: [2, 0, 0] }]);
const p3 = plot(3, [{ kind: 'prop', asset: 'res-01', pos: [0, 0, 0] }]);

const build = (assets, plots, region, epoch) => D.buildManifest({
  region: region || 'city-01',
  epoch: epoch || 7,
  ruleset: 'flux-rules/1',
  assets: assets,
  plots: plots
}).manifest;

const M1 = build([tree, lamp, bench], [p1, p2]);
const LK = L.buildLock(M1).lock;
const M2 = build(ASSETS, [p1, p2]);
const LK2 = L.buildLock(M2, { label: '世界 A' }).lock;

/* ── 组 1：lock 快照与自校验 ──────────────────── */
const built = L.buildLock(M1);
eq(built.ok, true, '建锁成功');
eq(built.code, 'OK', '建锁返回 OK');
eq(built.lock.schema, 'flux.worldlock/1', '锁 schema');
eq(built.lock.version, 1, '锁版本 1');
eq(built.lock.label, 'city-01', 'label 缺省取区域名');
eq(built.lock.region, 'city-01', '区域写入');
eq(built.lock.epoch, 7, 'epoch 写入');
eq(built.lock.ruleset, 'flux-rules/1', '规则集写入');
eq(built.lock.manifestHash, M1.hash, '锁内 manifestHash = 清单哈希');
eq(built.lock.counts.assets, 3, '资产计数');
eq(built.lock.counts.plots, 2, '地块计数');
deepEq(Object.keys(built.lock.assets), ['bench-01', 'lamp-01', 'tree-01'], '资产表按键排序');
deepEq(Object.keys(built.lock.plots), ['city-01/p-0001', 'city-01/p-0002'], '地块表按键排序');
eq(built.lock.assets['tree-01'], D.assetHash(tree), '资产条目 = 指纹哈希');
eq(built.lock.plots['city-01/p-0001'], D.plotHash(p1), '地块条目 = 内容哈希');
ok(/^v1-[0-9a-f]{16}$/.test(built.lock.digest), '锁 digest 为 v1-<16hex>');
eq(L.lockDigest(built.lock), built.lock.digest, 'digest 可由锁体复算');
eq(L.verifyLock(built.lock).ok, true, '自建锁自洽');
eq(L.verifyLock(built.lock).errors.length, 0, '自建锁零错误');
eq(L.buildLock(M1).lock.digest, built.lock.digest, '同清单两次建锁 digest 一致');
ok(L.buildLock(M1, { label: '世界 A' }).lock.digest !== built.lock.digest, 'label 参与 digest');
eq(L.buildLock(M1, { label: '   ' }).lock.label, 'city-01', '空白 label 回退区域名');
eq(L.buildLock(M1, { label: 'x'.repeat(80) }).lock.label.length, L.MAX_LABEL, 'label 截到上限');

eq(L.buildLock(null).ok, false, '空 manifest 建锁失败');
eq(L.buildLock(null).code, 'E_MANIFEST', '空 manifest 返回 E_MANIFEST');
eq(L.buildLock({ schema: 'flux.manifest/1' }).code, 'E_MANIFEST', '坏 manifest 返回 E_MANIFEST');

eq(L.verifyLock(null).ok, false, '空锁校验失败');
deepEq(L.verifyLock(null).errors, ['schema'], '空锁错误 = schema');
const badSchema = clone(LK);
badSchema.schema = 'flux.worldlock/2';
eq(L.verifyLock(badSchema).ok, false, '错 schema 校验失败');
ok(L.verifyLock(badSchema).errors.includes('schema'), '错 schema 被点名');
const badLabel = clone(LK);
badLabel.label = '';
ok(L.verifyLock(badLabel).errors.includes('label'), '空 label 被点名');
const badHash = clone(LK);
badHash.manifestHash = 'v1-xyz';
ok(L.verifyLock(badHash).errors.includes('manifestHash'), '坏 manifestHash 被点名');
const tampered = clone(LK);
tampered.assets['tree-01'] = 'v1-0000000000000000';
ok(L.verifyLock(tampered).errors.includes('digest'), '改资产表后 digest 必红');
const badCounts = clone(LK);
badCounts.counts.assets = 9;
ok(L.verifyLock(badCounts).errors.includes('counts'), '改 counts 被点名');
ok(L.verifyLock(badCounts).errors.includes('digest'), '改 counts 后 digest 也红');
const badDigest = clone(LK);
badDigest.digest = 'v1-1111111111111111';
ok(L.verifyLock(badDigest).errors.includes('digest'), '手改 digest 被点名');

eq(L.pinOf(LK, 'tree-01').ok, true, 'pinOf 命中资产');
eq(L.pinOf(LK, 'tree-01').kind, 'asset', 'pinOf 资产类型');
eq(L.pinOf(LK, 'tree-01').hash, M1.assets['tree-01'], 'pinOf 返回资产哈希');
eq(L.pinOf(LK, 'city-01/p-0001').kind, 'plot', 'pinOf 命中地块');
eq(L.pinOf(LK, 'city-01/p-0001').hash, M1.plots['city-01/p-0001'], 'pinOf 返回地块哈希');
eq(L.pinOf(LK, 'city-01/p-9999').code, 'E_MISSING', 'pinOf 未登记返回 E_MISSING');
eq(L.pinOf(LK, 5).code, 'E_ID', 'pinOf 非字符串返回 E_ID');
eq(L.pinOf(null, 'tree-01').code, 'E_ID', 'pinOf 空锁返回 E_ID');

const sm = L.summary(LK);
eq(sm.ok, true, 'summary 自洽');
eq(sm.assets, 3, 'summary 资产数');
eq(sm.plots, 2, 'summary 地块数');
eq(sm.digest, LK.digest, 'summary 带 digest');
eq(L.format(LK), 'city-01 · city-01 · e7 · A3/P2 · ' + LK.digest, 'format 一行摘要');
eq(L.format(null), '', 'format 空锁返回空串');

/* ── 组 2：锁 vs 新清单 / 资产注册表 ────────────── */
const same = L.diffLock(LK, M1);
eq(same.ok, true, '同清单对账无漂移');
eq(same.code, 'OK', '同清单返回 OK');
eq(same.drift, false, '同清单 drift=false');
eq(same.assets.counts.exact, 3, '资产全部一致');
eq(same.plots.counts.exact, 2, '地块全部一致');
eq(same.assets.changed.length, 0, '资产无变更');
eq(same.plots.missing.length, 0, '地块无缺失');

const p1cool = clone(p1);
p1cool.palette = 'cool';
const MC = build([tree, lamp, bench], [p1cool, p2]);
const driftPlot = L.diffLock(LK, MC);
eq(driftPlot.ok, false, '地块内容变化 = 漂移');
eq(driftPlot.code, 'DRIFT', '地块变化返回 DRIFT');
eq(driftPlot.drift, true, '地块变化 drift=true');
deepEq(driftPlot.plots.changed, ['city-01/p-0001'], '变更地块被点名');
eq(driftPlot.assets.counts.exact, 3, '资产仍全部一致');

const MM = build([tree, lamp], [p1, p2]);
deepEq(L.diffLock(LK, MM).assets.missing, ['bench-01'], '少一件资产被点名');
const ME = build(ASSETS, [p1, p2]);
deepEq(L.diffLock(LK, ME).assets.extra, ['res-01'], '多一件资产被点名');
eq(L.diffLock(LK, ME).ok, false, '多件也算漂移');
const MExtraPlot = build([tree, lamp, bench], [p1, p2, p3]);
deepEq(L.diffLock(LK, MExtraPlot).plots.extra, ['city-01/p-0003'], '多一块地被点名');

const otherRegion = build([], [], 'city-02', 1);
eq(L.diffLock(LK, otherRegion).code, 'E_REGION', '跨区域拒绝对账');
eq(L.diffLock(LK, {}).code, 'E_MANIFEST', '坏清单拒绝对账');
eq(L.diffLock(null, M1).code, 'E_LOCK', '空锁拒绝对账');

const pins = L.checkAssetPins(LK, [tree, lamp, bench]);
eq(pins.ok, true, '注册表与锁一致');
eq(pins.code, 'OK', '全部钉住返回 OK');
eq(pins.rows.length, 3, '逐件一行');
ok(pins.rows.every((r) => r.state === 'pinned'), '三件全部 pinned');
eq(pins.counts.pinned, 3, 'pinned 计数');
eq(pins.missing.length, 0, '无缺失');
deepEq(pins.rows.map((r) => r.id), ['bench-01', 'lamp-01', 'tree-01'], '行按编号排序');
eq(pins.rows[2].expected, D.assetHash(tree), '行内期望 = 锁内指纹');

const renamed = L.checkAssetPins(LK, [Object.assign({}, tree, { name: '大树' }), lamp, bench]);
eq(renamed.ok, true, '资产改名不破坏指纹');
eq(renamed.changed.length, 0, '改名不算变更');

const retiled = L.checkAssetPins(LK, [Object.assign({}, tree, { tiles: [2, 2] }), lamp, bench]);
eq(retiled.ok, false, '资产换规格 = 变更');
eq(retiled.code, 'DRIFT', '资产变更返回 DRIFT');
deepEq(retiled.changed, ['tree-01'], '变更资产被点名');
eq(retiled.rows[2].state, 'changed', '行状态 = changed');
ok(retiled.rows[2].actual !== retiled.rows[2].expected, '变更行给出新旧指纹');

const dropped = L.checkAssetPins(LK, [tree, lamp]);
eq(dropped.ok, false, '注册表缺件失败');
deepEq(dropped.missing, ['bench-01'], '缺件被点名');
const extraAsset = L.checkAssetPins(LK, [tree, lamp, bench, res]);
eq(extraAsset.ok, true, '注册表多件不影响钉住');
deepEq(extraAsset.extra, ['res-01'], '多件记 extra');
eq(extraAsset.counts.extra, 1, 'extra 计数');

const REAL = readJson('assets.registry.json');
const realManifest = D.buildManifest({
  region: 'city-01', epoch: 1, ruleset: 'flux-rules/1', assets: REAL, plots: []
}).manifest;
const realLock = L.buildLock(realManifest, { label: '官方资产' }).lock;
eq(realLock.counts.assets, (REAL.assets || []).length, '整表钉住：资产数一致');
eq(L.checkAssetPins(realLock, REAL).ok, true, '官方注册表整表逐件一致');
eq(L.verifyLock(realLock).ok, true, '整表锁自洽');

eq(L.checkAssetPins(LK, null).code, 'E_INPUT', '空注册表拒绝检查');
eq(L.checkAssetPins(null, []).code, 'E_LOCK', '空锁拒绝检查');

/* ── 组 3：资产闭包 ───────────────────────────── */
const full = L.closure(LK2, [p1, p2]);
eq(full.ok, true, '引用资产全在锁内');
eq(full.closed, true, '闭包成立');
eq(full.code, 'OK', '闭包返回 OK');
deepEq(full.refs, ['bench-01', 'lamp-01', 'tree-01'], '引用去重并排序');
eq(full.counts.refs, 3, '引用计数');
deepEq(full.unused, ['res-01'], '未被引用的锁内资产记 unused');
eq(full.counts.unused, 1, 'unused 计数');
deepEq(full.open, [], '无锁外引用');
eq(full.counts.plots, 2, '闭包统计地块数');

const p4 = plot(4, [{ kind: 'prop', asset: 'shop-01', pos: [0, 0, 0] }]);
const open = L.closure(LK2, [p4]);
eq(open.ok, false, '锁外引用使闭包失败');
eq(open.code, 'OPEN', '锁外引用返回 OPEN');
deepEq(open.open, ['shop-01'], '锁外引用被点名');
eq(open.foreign.length, 0, '未给注册表时不判外来件');
const withKnown = L.closure(LK2, [p4], { known: [shop] });
deepEq(withKnown.foreign, ['shop-01'], '注册表里存在 = 外来件');
eq(withKnown.open.length, 1, '外来件仍是锁外引用');

const p5 = plot(5, [{ kind: 'prop', asset: 'Bad Id', pos: [0, 0, 0] }]);
const badRef = L.closure(LK2, [p5]);
deepEq(badRef.badRefs, ['Bad Id'], '非法资产编号被点名');
eq(badRef.assetsClosed, false, '非法引用使资产闭包失败');

const otherPlot = plot(1, [], null);
otherPlot.id = 'city-02/p-0001';
const unpinned = L.closure(LK2, [otherPlot]);
deepEq(unpinned.unpinnedPlots, ['city-02/p-0001'], '锁外地块被点名');
eq(unpinned.plotsPinned, false, '锁外地块使闭包失败');
eq(unpinned.assetsClosed, true, '无引用时资产闭包仍成立');

const empty = L.closure(LK2, []);
eq(empty.closed, true, '空地块表闭包成立');
eq(empty.counts.unused, 4, '空地块表全部解锁资产未用');
const noInput = L.closure(LK2, null);
eq(noInput.closed, true, '空输入按空表处理');
eq(L.closure(null, []).code, 'E_LOCK', '空锁拒绝闭包检查');

/* ── 组 4：一键复现 ───────────────────────────── */
const rep = L.reproduce(LK2, { assets: ASSETS, plots: [p1, p2] });
eq(rep.ok, true, '复现执行成功');
eq(rep.matched, true, '完整内容复现一致');
eq(rep.complete, true, '无缺失无过期');
eq(rep.code, 'OK', '复现返回 OK');
eq(rep.digest, LK2.manifestHash, '复现清单哈希 = 锁内 manifestHash');
eq(rep.manifest.hash, LK2.manifestHash, '复现清单哈希与 digest 一致');
eq(rep.manifest.epoch, 7, '复现清单沿用锁内 epoch');
eq(rep.manifest.region, 'city-01', '复现清单沿用锁内区域');
eq(rep.manifest.ruleset, 'flux-rules/1', '复现清单沿用锁内规则集');
eq(rep.missing.assets.length, 0, '无缺失资产');
eq(rep.missing.plots.length, 0, '无缺失地块');
eq(rep.stale.assets.length, 0, '无过期资产');
eq(rep.stale.plots.length, 0, '无过期地块');
eq(rep.extra.assets.length, 0, '无多余资产');
eq(rep.extra.plots.length, 0, '无多余地块');
eq(rep.counts.assets, 4, '复现资产数');
eq(rep.counts.plots, 2, '复现地块数');
eq(rep.closure.closed, true, '复现结果闭包成立');

const repExtra = L.reproduce(LK2, { assets: [tree, lamp, bench, res, shop], plots: [p1, p2, p3] });
eq(repExtra.matched, true, '多余内容不影响复现');
deepEq(repExtra.extra.assets, ['shop-01'], '多余资产记 extra');
deepEq(repExtra.extra.plots, ['city-01/p-0003'], '多余地块记 extra');

const repMissing = L.reproduce(LK2, { assets: [tree, lamp, res], plots: [p1, p2] });
eq(repMissing.matched, false, '缺件无法复现');
eq(repMissing.complete, false, '缺件 complete=false');
eq(repMissing.code, 'DRIFT', '缺件返回 DRIFT');
deepEq(repMissing.missing.assets, ['bench-01'], '缺件被点名');
ok(repMissing.digest !== LK2.manifestHash, '缺件时哈希不同');
eq(repMissing.counts.assets, 3, '缺件时只收 3 件');

const repStale = L.reproduce(LK2, {
  assets: [Object.assign({}, tree, { tiles: [2, 2] }), lamp, bench, res],
  plots: [p1, p2]
});
eq(repStale.matched, false, '过期资产无法复现');
deepEq(repStale.stale.assets, ['tree-01'], '过期资产被点名');
eq(repStale.counts.assets, 3, '过期资产不收入清单');

const p1cool2 = clone(p1);
p1cool2.palette = 'cool';
const repPlotStale = L.reproduce(LK2, { assets: ASSETS, plots: [p1cool2, p2] });
deepEq(repPlotStale.stale.plots, ['city-01/p-0001'], '过期地块被点名');
eq(repPlotStale.matched, false, '过期地块无法复现');

const repA = L.reproduce(LK2, { assets: ASSETS, plots: [p1, p2] });
const repB = L.reproduce(LK2, { assets: ASSETS.slice().reverse(), plots: [p2, p1] });
eq(repA.digest, repB.digest, '输入顺序不影响复现哈希');
eq(JSON.stringify(repA.manifest), JSON.stringify(repB.manifest), '输入顺序不影响复现清单');

const beforeAssets = JSON.stringify(ASSETS);
const beforePlots = JSON.stringify([p1, p2]);
L.reproduce(LK2, { assets: ASSETS, plots: [p1, p2] });
eq(JSON.stringify(ASSETS), beforeAssets, '复现不改写资产入参');
eq(JSON.stringify([p1, p2]), beforePlots, '复现不改写地块入参');

const repEmpty = L.reproduce(LK2, {});
eq(repEmpty.ok, true, '空内容仍返回结果');
eq(repEmpty.matched, false, '空内容无法复现');
eq(repEmpty.complete, false, '空内容 complete=false');
eq(repEmpty.missing.assets.length, 4, '空内容缺 4 件资产');
eq(repEmpty.missing.plots.length, 2, '空内容缺 2 块地');

eq(L.reproduce(null, {}).code, 'E_LOCK', '空锁拒绝复现');
eq(L.reproduce(LK2, { assets: 'bad', plots: [] }).code, 'E_INPUT', '坏资产池返回 E_INPUT');
eq(L.reproduce(LK2, { assets: [], plots: 'bad' }).code, 'E_INPUT', '坏地块池返回 E_INPUT');

/* ── 组 5：契约与接线 ─────────────────────────── */
eq(L.SCHEMA, 'flux.worldlock/1', '锁 schema 常量');
eq(L.VERSION, 1, '锁版本常量');
eq(L.MAX_LABEL, 48, 'label 上限 48');
eq(L.CODE.OK, 'OK', 'OK 常量');
eq(L.CODE.DRIFT, 'DRIFT', 'DRIFT 常量');
eq(L.CODE.OPEN, 'OPEN', 'OPEN 常量');
eq(L.CODE.E_LOCK, 'E_LOCK', 'E_LOCK 常量');
eq(L.ID_SOURCE, D.ID_SOURCE, '地块编号规则与分发层同源');
eq(L.ASSET_ID_SOURCE, D.ASSET_ID_SOURCE, '资产编号规则与分发层同源');
eq(L.entriesOf(null).ok, true, 'entriesOf 空输入可读');
eq(L.entriesOf(null).list.length, 0, 'entriesOf 空输入零条');
eq(L.entriesOf({ schema: 'flux.assets/1', assets: [tree] }).list.length, 1, 'entriesOf 认注册表');
eq(L.entriesOf('bad').ok, false, 'entriesOf 坏输入失败');

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-world-lock.js');
ok(tag > 0, '页面加载 plot-world-lock.js');
ok(tag > html.indexOf('js/plot-distribution.js'), 'world.lock 在分发层之后加载');
ok(tag < html.indexOf('js/plot-resilience.js'), 'world.lock 在降级层之前加载');
ok(tag < html.indexOf('js/ui.js'), 'world.lock 先于 ui.js 加载');

const modSrc = readText('demo/js/plot-world-lock.js');
ok(!/document\./.test(modSrc), '模块不碰 DOM');
ok(!/getElementById/.test(modSrc), '模块不查页面元素');
ok(!/window\./.test(modSrc), '模块不读全局 window');
ok(modSrc.includes("require('./plot-distribution.js')"), 'Node 侧复用分发层哈希');

function signature(obj, prefix = '') {
  const out = [];
  if (Array.isArray(obj)) {
    if (obj.length <= 20 && obj.every((x) => typeof x !== 'object')) out.push(prefix + '=' + JSON.stringify(obj));
    else out.push(prefix + '[*]');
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

const BASELINE = readJson('test/contract-baseline.json');
for (const file of ['plot.schema.json', 'assets.registry.json']) {
  const current = new Set(signature(readJson(file)));
  const missing = (BASELINE.files[file] || []).filter((k) => !current.has(k));
  eq(missing.length, 0, file + ' 契约字段未删除');
}
const REG = readJson('assets.registry.json');
const regIds = new Set((REG.assets || []).map((a) => a.id));
const lostIds = (BASELINE.assetIds || []).filter((id) => !regIds.has(id));
eq(lostIds.length, 0, '资产注册表 id 未删除');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
eq(schema.additionalProperties, false, 'schema 仍拒绝未知字段');
eq(schema.properties.history.maxItems, 200, 'history 上限未变');
ok(!!schema.properties.content, 'content 字段仍在');
ok(!!schema.properties.rooms, 'rooms 字段仍在');
eq(schema.definitions.contentItem.properties.asset.type, 'string', 'content 资产引用仍是字符串');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
