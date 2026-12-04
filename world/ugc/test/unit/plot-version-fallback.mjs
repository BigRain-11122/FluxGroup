#!/usr/bin/env node
/**
 * M26 版本降级单测（L1 unit）
 * 直接加载演示层同一份 plot-version-fallback.js，验证：
 *   1. 版本回退：锁钉住旧版时优先取锁定版本（exact + rolledBack），取不到才 stale
 *   2. 五级降级：exact → stale → alias → placeholder → hidden 的逐级落点
 *   3. 批量口径：五级计数、回退数、缺失率与 20% / 60% 门槛
 *   4. 锁内对账：pinReport 的 exact / rollback / stale / missing 与地块引用提取
 *   5. 契约：常量、页面加载顺序、模块零 DOM、schema / 资产注册表零删除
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
const V = require(path.join(DIR, 'plot-version-fallback.js'));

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

function deepEq(actual, expected, msg) {
  if (JSON.stringify(actual) === JSON.stringify(expected)) pass++;
  else failures.push(`${msg}（实际 ${JSON.stringify(actual)}，期望 ${JSON.stringify(expected)}）`);
}

/* ── 夹具 ─────────────────────────────────────── */
const A = (id, extra) => Object.assign({
  id: id,
  name: id,
  kind: 'prop',
  tiles: [1, 1],
  license: 'official',
  source: 'handmade'
}, extra || {});

const tree1 = A('tree-01', { name: '树 v1' });
const tree2 = A('tree-01', { name: '树 v2', license: 'official-v2' });
const res1 = A('res-01', { name: '住宅 v1', kind: 'building', tiles: [2, 2] });
const res2 = A('res-01', { name: '住宅 v2', kind: 'building', tiles: [2, 2], license: 'official-v2' });
const bench = A('bench-01', { name: '长椅' });
const lamp = A('lamp-01', { name: '路灯' });

const H = {
  tree1: D.assetHash(tree1),
  tree2: D.assetHash(tree2),
  res1: D.assetHash(res1),
  res2: D.assetHash(res2),
  bench: D.assetHash(bench)
};

const MANIFEST = D.buildManifest({
  region: 'city-01',
  epoch: 7,
  ruleset: 'flux-rules/1',
  assets: [tree1, res1, bench],
  plots: []
});
const LOCK = L.buildLock(MANIFEST.manifest, { label: '版本锁' }).lock;

/* ── 组 1：版本回退（exact + rolledBack）与 stale ── */
const exactPin = V.resolve({ id: 'tree-01', kind: 'prop' }, { lock: LOCK, history: [tree1, tree2] });
eq(exactPin.ok, true, '锁定版本可回退');
eq(exactPin.level, 'exact', '历史池命中锁定版本走 exact');
eq(exactPin.code, 'EXACT', 'exact 返回 EXACT');
eq(exactPin.hash, H.tree1, '使用锁定版本哈希');
eq(exactPin.target, H.tree1, 'target = 锁内哈希');
eq(exactPin.latest, H.tree2, 'latest = 池内最新版本');
eq(exactPin.rolledBack, true, '已从新版回退到锁定版');
eq(exactPin.downgraded, false, '回退到锁定版本不算降级');
eq(exactPin.missing, false, '锁定版本不算缺失');
eq(exactPin.asset.license, 'official', '返回的资产是锁定版本');
ok(exactPin.steps.indexOf('exact') >= 0, '步骤含 exact');

const onlyVersion = V.resolve({ id: 'tree-01' }, { lock: LOCK, history: [tree1] });
eq(onlyVersion.level, 'exact', '池内只有锁定版本仍走 exact');
eq(onlyVersion.rolledBack, false, '唯一版本无需回退');
eq(onlyVersion.latest, H.tree1, 'latest = 锁定版本');

const liveNewer = V.resolve({ id: 'tree-01' }, { lock: LOCK, assets: [tree2], history: [tree1] });
eq(liveNewer.level, 'exact', '已加载新版 + 历史池有旧版走 exact');
eq(liveNewer.hash, H.tree1, '渲染取锁定旧版');
eq(liveNewer.latest, H.tree2, 'latest 指向已加载新版');
eq(liveNewer.rolledBack, true, '已加载内容被回退');
eq(liveNewer.asset.license, 'official', '回退后的资产是旧版');

const staleNoPool = V.resolve({ id: 'tree-01' }, { lock: LOCK, assets: [tree2] });
eq(staleNoPool.level, 'stale', '只有别的版本时走 stale');
eq(staleNoPool.code, 'STALE', 'stale 返回 STALE');
eq(staleNoPool.hash, H.tree2, 'stale 返回本地版本哈希');
eq(staleNoPool.target, H.tree1, 'stale 带期望哈希');
eq(staleNoPool.stale, true, 'stale 标记');
eq(staleNoPool.downgraded, true, 'stale 记降级');
eq(staleNoPool.missing, false, 'stale 不算缺失');
ok(staleNoPool.steps.indexOf('stale') >= 0, '步骤含 stale');

const noLockPool = V.resolve({ id: 'tree-01' }, { history: [tree1, tree2] });
eq(noLockPool.level, 'exact', '无锁时版本池直接命中最新的 exact');
eq(noLockPool.hash, H.tree2, '无锁取最新版本');
eq(noLockPool.target, null, '无锁无期望哈希');
eq(noLockPool.rolledBack, false, '无锁不回退');

const noLockLive = V.resolve({ id: 'tree-01' }, { assets: [tree2] });
eq(noLockLive.level, 'exact', '无锁时已加载内容走 exact');
eq(noLockLive.hash, H.tree2, '已加载内容哈希');

const refHashPin = V.resolve({ id: 'tree-01', hash: H.tree1 }, { history: [tree1, tree2] });
eq(refHashPin.level, 'exact', 'ref.hash 等同锁定版本');
eq(refHashPin.hash, H.tree1, '按 ref.hash 取旧版');
eq(refHashPin.target, H.tree1, 'ref.hash 写入 target');
eq(refHashPin.rolledBack, true, 'ref.hash 触发回退');

const liveExact = V.resolve({ id: 'bench-01' }, { lock: LOCK, assets: [bench] });
eq(liveExact.level, 'exact', '已加载内容与锁一致');
eq(liveExact.hash, H.bench, '锁定内容哈希');
eq(liveExact.rolledBack, false, '版本一致无需回退');

/* ── 组 2：alias / placeholder / hidden ────────── */
const alias = V.resolve({ id: 'ghost-01', kind: 'prop', tiles: [1, 1] }, { registry: [bench], assets: [bench] });
eq(alias.level, 'alias', '同 kind 同 tiles 走 alias');
eq(alias.code, 'ALIAS', 'alias 返回 ALIAS');
eq(alias.alias, 'bench-01', '别名命中官方件');
eq(alias.asset.id, 'bench-01', '别名件已加载时直接复用');
eq(alias.hash, H.bench, '别名件带指纹');
eq(alias.target, null, '无锁时 target 为空');
eq(alias.downgraded, true, 'alias 记降级');
eq(alias.missing, false, 'alias 不算缺失');
ok(alias.steps.indexOf('alias') >= 0, '步骤含 alias');

const aliasBare = V.resolve({ id: 'ghost-01', kind: 'prop', tiles: [1, 1] }, { registry: [bench] });
eq(aliasBare.level, 'alias', '别名件未加载仍走 alias');
eq(aliasBare.alias, 'bench-01', '别名编号仍可见');
eq(aliasBare.asset, null, '未加载的别名件不伪造资产');
eq(aliasBare.hash, null, '未加载的别名件无指纹');

const aliasMap = V.resolve({ id: 'ghost-02', kind: 'prop', tiles: [1, 1] }, {
  aliases: { 'prop:1x1': 'lamp-01' }
});
eq(aliasMap.alias, 'lamp-01', '显式别名表优先');
eq(aliasMap.asset, null, '显式别名未加载时无资产');

const aliasPlot = V.resolve({ id: 'city-02/p-0002', kind: 'plot', tiles: [1, 1] }, { registry: [bench] });
eq(aliasPlot.level, 'placeholder', '地块引用不参与资产别名');
eq(aliasPlot.code, 'PLACEHOLDER', '地块引用缺件走占位');

const placeholder = V.resolve({ id: 'ghost-03', kind: 'prop' }, {});
eq(placeholder.ok, true, '缺资产仍返回可绘制占位');
eq(placeholder.level, 'placeholder', '未知资产走 placeholder');
eq(placeholder.missing, true, '占位记缺失');
eq(placeholder.asset.w, 1, '道具占位默认宽 1');
eq(placeholder.asset.d, 1, '道具占位默认深 1');
eq(placeholder.asset.h, 1, '道具占位默认高 1');
ok(typeof placeholder.asset.top === 'string' && placeholder.asset.top[0] === '#', '占位带顶面颜色');
ok(typeof placeholder.asset.left === 'string' && placeholder.asset.left[0] === '#', '占位带左面颜色');
ok(typeof placeholder.asset.right === 'string' && placeholder.asset.right[0] === '#', '占位带右面颜色');

const bigPlaceholder = V.resolve({ id: 'ghost-04', kind: 'building', tiles: [3, 4] }, {});
eq(bigPlaceholder.asset.w, 3, '占位按 ref.tiles 取宽');
eq(bigPlaceholder.asset.d, 4, '占位按 ref.tiles 取深');
eq(bigPlaceholder.asset.h, 2, '建筑占位默认高 2');

const capped = V.resolve({ id: 'ghost-05', kind: 'surface', tiles: [99, 99] }, {});
eq(capped.asset.w, 8, '占位宽度夹到 8');
eq(capped.asset.d, 8, '占位深度夹到 8');
eq(capped.asset.h, 0, '地面占位高度为 0');

const forcedHidden = V.resolve({ id: 'ghost-06', kind: 'prop' }, { allowPlaceholder: false });
eq(forcedHidden.ok, false, '禁用占位时返回失败');
eq(forcedHidden.level, 'hidden', '禁用占位时走 hidden');
eq(forcedHidden.missing, true, 'hidden 记缺失');
eq(forcedHidden.asset, null, 'hidden 不带绘制资产');

const badId = V.resolve({ id: 'city-01/p-0001' }, {});
eq(badId.ok, false, '地块编号不是资产编号');
eq(badId.code, 'E_ID', '非法资产编号 → E_ID');
eq(badId.level, 'hidden', '非法编号直接隐藏');
eq(V.resolve(null, {}).code, 'E_REF', '非对象引用 → E_REF');
eq(V.resolve(null, {}).level, 'hidden', '非对象引用走 hidden');
eq(V.resolve({}, {}).code, 'E_ID', '空编号 → E_ID');

/* ── 组 3：批量口径与门槛 ─────────────────────── */
const MIX_CTX = { lock: LOCK, assets: [tree1, res2, bench], registry: [bench] };
const mix = V.resolveAll([
  { id: 'tree-01', kind: 'prop' },
  { id: 'res-01', kind: 'building', tiles: [2, 2] },
  { id: 'ghost-01', kind: 'prop', tiles: [1, 1] },
  { id: 'ghost-02', kind: 'prop' },
  { id: 'Bad Id' }
], MIX_CTX);
eq(mix.ok, true, '批量解析成功');
eq(mix.total, 5, '批量总数');
deepEq(mix.counts, { exact: 1, stale: 1, alias: 1, placeholder: 1, hidden: 1 }, '五级计数各一');
eq(mix.downgraded, 4, '降级件数 = 4');
eq(mix.missing, 2, '缺失 = 占位 + 隐藏');
eq(mix.rolledBack, 0, '无历史池时零回退');
eq(mix.pinned, 1, '与锁一致的 exact 计数');
eq(mix.missingRatio, 0.4, '缺失率 2/5');
eq(mix.watermark, true, '缺失率 >20% 打水印');
eq(mix.lod, 'full', '缺失率 40% 不降 LOD');

const six = V.resolveAll([
  { id: 'tree-01', kind: 'prop' },
  { id: 'bench-01', kind: 'prop' },
  { id: 'm1', kind: 'prop' },
  { id: 'm2', kind: 'prop' },
  { id: 'm3', kind: 'prop' }
], { lock: LOCK, assets: [tree1, bench] });
eq(six.total, 5, '边界批总数');
eq(six.counts.placeholder, 3, '边界批三件占位');
eq(six.missingRatio, 0.6, '缺失率正好 60%');
eq(six.watermark, true, '60% 仍打水印');
eq(six.lod, 'full', '60% 不降 LOD（须 >60%）');

const coarse = V.resolveAll([
  { id: 'tree-01', kind: 'prop' },
  { id: 'm1' }, { id: 'm2' }, { id: 'm3' }, { id: 'm4' }
], { lock: LOCK, assets: [tree1] });
eq(coarse.missingRatio, 0.8, '缺失率 80%');
eq(coarse.lod, 'coarse', '缺失率 >60% 降 LOD');
eq(coarse.downgraded, 4, '四件占位全部记降级');

const empty = V.resolveAll([], {});
eq(empty.total, 0, '空批总数 0');
eq(empty.missingRatio, 0, '空批缺失率 0');
eq(empty.watermark, false, '空批不打水印');
eq(empty.lod, 'full', '空批不降 LOD');
eq(empty.downgraded, 0, '空批零降级');
eq(V.resolveAll('bad', {}).total, 0, '非数组按空批处理');

/* ── 组 4：锁内对账与地块引用 ─────────────────── */
const report = V.pinReport(LOCK, { assets: [tree2, res1, bench], history: [tree1] });
eq(report.ok, false, '有可回退件时对账不通过');
eq(report.code, 'DRIFT', '可回退件返回 DRIFT');
eq(report.total, 3, '锁内资产逐件一行');
eq(report.counts.exact, 2, '两件与锁一致');
eq(report.counts.rollback, 1, '一件可从历史池回退');
eq(report.counts.stale, 0, '无不可回退的过期件');
eq(report.counts.missing, 0, '无缺失件');
deepEq(report.rows.map((r) => r.id), ['bench-01', 'res-01', 'tree-01'], '行按编号排序');
const treeRow = report.rows[2];
eq(treeRow.state, 'rollback', '可回退行状态');
eq(treeRow.pin, H.tree1, '行内锁定哈希');
eq(treeRow.live, H.tree2, '行内本地哈希');
eq(treeRow.hasPinned, true, '历史池含锁定版本');

const reportOk = V.pinReport(LOCK, { assets: [tree1, res1, bench] });
eq(reportOk.ok, true, '全部一致时对账通过');
eq(reportOk.code, 'OK', '全部一致返回 OK');
eq(reportOk.exact, 3, '三件全部精确');

const reportStale = V.pinReport(LOCK, { assets: [tree2, res1, bench] });
eq(reportStale.counts.stale, 1, '无历史池时记过期');
eq(reportStale.counts.rollback, 0, '无历史池零回退');
eq(reportStale.rows[2].state, 'stale', '过期行状态');

const reportMissing = V.pinReport(LOCK, {});
eq(reportMissing.ok, false, '空内容池对账不通过');
eq(reportMissing.counts.missing, 3, '三件全部缺失');
eq(reportMissing.missing, 3, '缺失计数');
eq(V.pinReport(null, {}).code, 'E_LOCK', '空锁拒绝对账');
eq(V.pinReport({}, {}).code, 'E_LOCK', '无资产表的锁拒绝对账');

const PLOT = {
  content: [
    { kind: 'prop', asset: 'tree-01', pos: [0, 0, 0] },
    { kind: 'building', asset: 'res-01', tiles: [2, 2], pos: [0, 0, 0] },
    { kind: 'prop' },
    'bad'
  ],
  rooms: { r1: { items: [{ kind: 'prop', asset: 'bench-01', pos: [0, 0, 0] }] } }
};
const refs = V.refsOf(PLOT);
eq(refs.length, 3, '只收合法 asset 引用');
deepEq(refs.map((r) => r.id), ['tree-01', 'res-01', 'bench-01'], '引用按内容顺序排列');
deepEq(refs.map((r) => r.where), ['content[0]', 'content[1]', 'rooms.r1[0]'], '引用带位置标签');
eq(V.refsOf(null).length, 0, '空地块零引用');
eq(V.refsOf('bad').length, 0, '非法地块零引用');

const resolvedPlot = V.resolvePlot(PLOT, { lock: LOCK, assets: [tree1] });
eq(resolvedPlot.total, 3, '地块解析总数');
eq(resolvedPlot.refs.length, 3, '结果带引用清单');
eq(resolvedPlot.counts.exact, 1, '锁定件走 exact');
eq(resolvedPlot.counts.placeholder, 2, '缺件走占位');
eq(V.resolvePlot(null, {}).total, 0, '空地块解析零条');

const bound = V.createResolver({ lock: LOCK, assets: [tree1, res2], history: [tree1] });
eq(bound.resolve({ id: 'tree-01' }).level, 'exact', '绑定解析器 exact');
eq(bound.resolve({ id: 'tree-01' }).rolledBack, false, '绑定解析器不回退');
eq(bound.resolve({ id: 'res-01' }).level, 'stale', '绑定解析器 stale');
eq(bound.resolveAll([{ id: 'tree-01' }]).total, 1, '绑定解析器批量');
eq(bound.pinReport(LOCK).counts.exact, 1, '绑定解析器对账 exact');
eq(bound.pinReport(LOCK).counts.stale, 1, '绑定解析器对账 stale');
eq(bound.resolvePlot({ content: [{ asset: 'tree-01' }] }).total, 1, '绑定解析器解析地块');

ok(V.summary(mix).indexOf('降级 4') >= 0, '摘要含降级件数');
ok(V.summary(mix).indexOf('占位 1') >= 0, '摘要含占位件数');
ok(V.summary(report).indexOf('可回退 1') >= 0, '摘要含可回退件数');
eq(V.summary(null), '', '空输入摘要为空串');
eq(V.summary({}), '', '未知形状摘要为空串');

/* ── 组 5：自检、常量、接线与契约 ─────────────── */
const vOk = V.validate({ refs: [{ id: 'tree-01', kind: 'prop' }], lock: LOCK, assets: [tree1] });
eq(vOk.ok, true, '自检通过');
eq(vOk.code, 'OK', '自检返回 OK');
eq(vOk.issues.length, 0, '自检零问题');
eq(vOk.resolved.total, 1, '自检带解析结果');

const vRefs = V.validate({ refs: 'bad' });
eq(vRefs.ok, false, 'refs 非数组自检失败');
eq(vRefs.issues[0].code, 'V201', 'refs 非数组报 V201');
const vHidden = V.validate({ refs: [{ id: 'Bad Id' }] });
ok(vHidden.issues.some((i) => i.code === 'V202'), '隐藏引用报 V202');
const vLock = V.validate({ refs: [], lock: {} });
ok(vLock.issues.some((i) => i.code === 'V203'), '坏锁报 V203');
const vLod = V.validate({
  refs: [{ id: 'tree-01' }, { id: 'm1' }, { id: 'm2' }, { id: 'm3' }, { id: 'm4' }],
  assets: [tree1]
});
ok(vLod.issues.some((i) => i.code === 'V204'), '缺件率 >60% 报 V204');
eq(V.validate(null).ok, false, '非对象自检失败');

deepEq(V.LEVELS, ['exact', 'stale', 'alias', 'placeholder', 'hidden'], '五级顺序');
eq(V.SCHEMA, 'flux.versionfallback/1', '模块 schema 常量');
eq(V.VERSION, 1, '模块版本常量');
eq(V.MAX_TILES, 8, '占位尺寸上限');
eq(V.WARN_RATIO, 0.2, '水印门槛 20%');
eq(V.COARSE_RATIO, 0.6, 'LOD 门槛 60%');
eq(V.ASSET_ID_SOURCE, D.ASSET_ID_SOURCE, '资产编号规则与分发层同源');
eq(V.CODE.EXACT, 'EXACT', 'EXACT 常量');
eq(V.CODE.STALE, 'STALE', 'STALE 常量');
eq(V.CODE.ALIAS, 'ALIAS', 'ALIAS 常量');
eq(V.CODE.PLACEHOLDER, 'PLACEHOLDER', 'PLACEHOLDER 常量');
eq(V.CODE.HIDDEN, 'HIDDEN', 'HIDDEN 常量');
ok(V.VERSION_RE.test('v1-0123456789abcdef'), '版本哈希正则可读');
eq(D.assetHash(tree1), H.tree1, '资产指纹可复算');
ok(H.tree1 !== H.tree2, '两版资产指纹不同');

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-version-fallback.js');
ok(tag > 0, '页面加载 plot-version-fallback.js');
ok(tag > html.indexOf('js/plot-distribution.js'), '版本降级在分发层之后加载');
ok(tag > html.indexOf('js/plot-world-lock.js'), '版本降级在 world.lock 之后加载');
ok(tag > html.indexOf('js/plot-resilience.js'), '版本降级在运行时降级层之后加载');
ok(tag < html.indexOf('js/assets.js'), '版本降级先于资产层加载');
ok(tag < html.indexOf('js/ui.js'), '版本降级先于 ui.js 加载');

const modSrc = readText('demo/js/plot-version-fallback.js');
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
