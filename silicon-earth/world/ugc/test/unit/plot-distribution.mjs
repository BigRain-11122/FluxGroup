#!/usr/bin/env node
/**
 * M10 分发与版本协商单测（L1 unit）
 * 直接加载演示层同一份 demo/js/plot-distribution.js：
 *   1. manifest：清单自洽、键序/顺序无关、version 不进哈希、坏条目跳过、分片
 *   2. 自洽与协商：verify / pointer / epoch 前进、同态、同 epoch 异哈希、远端更旧、回滚
 *   3. 五级降级：exact / stale / official-alias / placeholder / hidden 与容错门槛
 *   4. 增量包：差异、分块、have/need、应用、墓碑守卫、全量包、边界
 *   5. 契约：schema / 资产注册表 / 页面加载顺序 / 常量
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const D = require(path.join(ROOT, 'demo', 'js', 'plot-distribution.js'));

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

const readJson = rel => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const clone = v => JSON.parse(JSON.stringify(v));

/** 最小合法地块：只用于分发层，不代替机检用例。 */
function plot(id, tag) {
  return {
    schema: 'flux.plot/1',
    id: id,
    author: { id: 'local-player', name: '本地作者' },
    version: 1,
    size: { w: 64, h: 64 },
    origin: { x: 0, z: 0 },
    edges: { n: [{ kind: 'road' }], e: [], s: [], w: [] },
    palette: 'warm',
    budget: { tris: 120, draws: 2 },
    content: tag ? [{ kind: 'prop', asset: 'tree-01', pos: [1, 0, 2], rot: tag.length * 15 }] : []
  };
}

const plotA = plot('city-01/p-0001', 'a');
const plotB = plot('city-01/p-0002', 'b');
const plotC = plot('city-01/p-0003', 'c');
const plotD = plot('city-02/p-0001', 'd');

const tree = { id: 'tree-01', name: '树', kind: 'prop', tiles: [1, 1], license: 'official', source: 'handmade' };
const res = { id: 'res-01', name: '住宅', kind: 'building', tiles: [2, 2], license: 'official', source: 'handmade' };
const ASSETS = [tree, res];

/* ── 组 1：manifest ─────────────────────────────── */
const m1 = D.buildManifest({
  region: 'city-01', epoch: 3, ruleset: 'flux-rules/1',
  plots: [plotA, plotB], assets: ASSETS
});
eq(m1.ok, true, '建清单成功');
eq(m1.skipped.length, 0, '合法输入零跳过');
eq(m1.manifest.schema, 'flux.manifest/1', '清单 schema');
eq(m1.manifest.version, 1, '清单版本 1');
eq(m1.manifest.region, 'city-01', '区域写入');
eq(m1.manifest.epoch, 3, 'epoch 写入');
eq(m1.manifest.ruleset, 'flux-rules/1', '规则集写入');
eq(m1.manifest.counts.plots, 2, '地块计数');
eq(m1.manifest.counts.assets, 2, '资产计数');
eq(m1.manifest.plots[plotA.id], D.plotHash(plotA), '地块条目即内容哈希');
eq(m1.manifest.assets['tree-01'], D.assetHash(tree), '资产条目即指纹哈希');
ok(/^v1-[0-9a-f]{16}$/.test(m1.manifest.hash), '清单哈希 v1-<16hex>');
ok(m1.manifest.bytes > 0, '清单字节为正');
eq(D.verifyManifest(m1.manifest).ok, true, '自建清单自洽');

const m2 = D.buildManifest({
  region: 'city-01', epoch: 3, ruleset: 'flux-rules/1',
  plots: [plotB, plotA], assets: [res, tree]
});
eq(m2.manifest.hash, m1.manifest.hash, '条目顺序不影响清单哈希');

const pv = clone(plotA);
pv.version = 9;
eq(D.plotHash(pv), D.plotHash(plotA), '顶层 version 不进内容哈希');

const renamed = Object.assign({}, tree, { name: '别的名字' });
eq(D.assetHash(renamed), D.assetHash(tree), '资产名称不进指纹');

const bad = D.buildManifest({
  region: 'city-01', epoch: 1, ruleset: 'r',
  plots: [{ id: 'BAD/p-1' }, plotA, clone(plotA)],
  assets: [clone(tree), clone(tree)]
});
eq(bad.ok, true, '坏条目只跳过不整体失败');
eq(bad.manifest.counts.plots, 1, '坏编号与重复编号被跳过');
eq(bad.manifest.counts.assets, 1, '重复资产只留一份');
ok(bad.skipped.some(s => s.code === 'E_ID'), '记录坏编号');
ok(bad.skipped.some(s => s.code === 'E_DUP'), '记录重复编号');

const mapped = D.buildManifest({
  region: 'city-01', epoch: 1, ruleset: 'r',
  plots: { 'city-01/p-0009': plot('city-01/p-0009', 'x') }
});
eq(mapped.manifest.counts.plots, 1, '支持 id→地块 映射');
const keyed = D.buildManifest({
  region: 'city-01', epoch: 1, ruleset: 'r',
  plots: { 'city-01/p-0001': plotB }
});
eq(keyed.manifest.counts.plots, 0, '键与内部编号冲突被跳过');
ok(keyed.skipped.some(s => s.code === 'E_KEY'), '记录键冲突');

eq(D.buildManifest({ region: 'Bad', epoch: 1, ruleset: 'r' }).code, 'E_OPTS', '坏区域被拒');
eq(D.buildManifest({ region: 'city-01', epoch: 0, ruleset: 'r' }).code, 'E_OPTS', 'epoch 必须正整数');
eq(D.buildManifest({ region: 'city-01', epoch: 1, ruleset: '  ' }).code, 'E_OPTS', '空规则集被拒');
eq(D.buildManifest(null).code, 'E_OPTS', '空参数被拒');

const registry = readJson('assets.registry.json');
const mr = D.buildManifest({
  region: 'city-01', epoch: 1, ruleset: 'flux-rules/1',
  plots: [plotA], assets: registry
});
eq(mr.ok, true, '整份资产注册表可直接入清单');
eq(mr.skipped.length, 0, '注册表资产零跳过');
eq(mr.manifest.counts.assets, registry.assets.length, '注册表资产全部入册');

const sh = D.buildShards({ epoch: 2, ruleset: 'r', plots: [plotA, plotB, plotD], assets: ASSETS });
eq(sh.ok, true, '分片成功');
eq(sh.count, 2, '两个域名两片');
eq(sh.shards[0].region, 'city-01', '分片按域名排序');
eq(sh.shards[0].manifest.counts.plots, 2, '第一片两块地');
eq(sh.shards[1].region, 'city-02', '第二片域名');
eq(sh.shards[1].manifest.counts.plots, 1, '第二片一块地');
eq(sh.shards[0].manifest.counts.assets, 2, '资产表在分片共享');

/* ── 组 2：自洽与协商 ───────────────────────────── */
const vm = D.verifyManifest(m1.manifest);
eq(vm.ok, true, '六面自洽');
eq(vm.errors.length, 0, '无自洽错误');

const tampered = clone(m1.manifest);
tampered.assets['tree-01'] = 'v1-0000000000000000';
const tv = D.verifyManifest(tampered);
eq(tv.ok, false, '篡改资产哈希被识别');
ok(tv.errors.indexOf('hash') >= 0, '篡改后清单哈希不符');

const malformed = clone(m1.manifest);
malformed.assets['tree-01'] = 'nope';
const mv = D.verifyManifest(malformed);
eq(mv.ok, false, '坏哈希格式被识别');
ok(mv.errors.indexOf('assets:tree-01') >= 0, '指出坏条目');

const cnt = clone(m1.manifest);
cnt.counts.plots = 99;
ok(D.verifyManifest(cnt).errors.indexOf('counts') >= 0, '计数不符被识别');

const sch = clone(m1.manifest);
sch.schema = 'flux.manifest/2';
ok(D.verifyManifest(sch).errors.indexOf('schema') >= 0, 'schema 不符被识别');
eq(D.verifyManifest(null).ok, false, '非对象清单不自洽');

const p1 = D.makePointer(m1.manifest);
eq(p1.schema, 'flux.manifestpointer/1', '指针 schema');
eq(p1.epoch, 3, '指针记录 epoch');
eq(p1.manifestHash, m1.manifest.hash, '指针记录清单哈希');
eq(D.checkPointer(p1, m1.manifest).code, 'MATCH', '指针匹配');
const p2 = clone(p1);
p2.epoch = 99;
eq(D.checkPointer(p2, m1.manifest).code, 'MISMATCH', 'epoch 不符');
eq(D.checkPointer(null, m1.manifest).code, 'E_POINTER', '空指针被拒');
eq(D.checkPointer({ schema: 'x' }, m1.manifest).code, 'E_POINTER', '坏指针被拒');

const local = m1.manifest;
const newer = D.buildManifest({
  region: 'city-01', epoch: 4, ruleset: 'flux-rules/1',
  plots: [plotA], assets: ASSETS
}).manifest;
eq(D.negotiate(local, newer).action, 'accept', 'epoch 前进接受');
eq(D.negotiate(local, newer).manifest.hash, newer.hash, '接受远端清单');
eq(D.negotiate(local, clone(local)).action, 'none', '同 epoch 同哈希不动');
const sameEpochDiff = D.buildManifest({
  region: 'city-01', epoch: 3, ruleset: 'flux-rules/1',
  plots: [plotA], assets: ASSETS
}).manifest;
eq(D.negotiate(local, sameEpochDiff).action, 'refresh', '同 epoch 异哈希刷新');
const older = D.buildManifest({
  region: 'city-01', epoch: 2, ruleset: 'flux-rules/1',
  plots: [plotA], assets: ASSETS
}).manifest;
eq(D.negotiate(local, older).action, 'keep', '远端更旧保持本地');
eq(D.negotiate(local, older).manifest.hash, local.hash, '保持本地清单');

const rb = D.negotiate(local, { schema: 'bad' }, { previous: local });
eq(rb.ok, true, '坏远端可回滚');
eq(rb.action, 'rollback', '回滚动作');
eq(rb.manifest.hash, local.hash, '回滚到上一版');
eq(D.negotiate(local, { schema: 'bad' }).ok, false, '无上一版则拒绝');
eq(D.negotiate(local, { schema: 'bad' }).action, 'reject', '拒绝动作');

const otherRegion = D.buildManifest({
  region: 'city-02', epoch: 5, ruleset: 'flux-rules/1',
  plots: [plotD], assets: ASSETS
}).manifest;
eq(D.negotiate(local, otherRegion).code, 'E_REGION', '跨区域拒绝');
eq(D.negotiate(null, newer).action, 'accept', '无本地直接接受');

/* ── 组 3：五级降级 ─────────────────────────────── */
const asTree = D.assetHash(tree);
const ctx = { local: { 'tree-01': asTree, 'city-01/p-0001': D.plotHash(plotA) }, registry: ASSETS };

const r1 = D.resolve({ id: 'tree-01', hash: asTree }, ctx);
eq(r1.level, 'exact', '精确命中');
eq(r1.hash, asTree, '精确命中带本地哈希');

eq(D.resolve({ id: 'tree-01' }, ctx).level, 'exact', '无期望哈希也算精确');

const r2 = D.resolve({ id: 'tree-01', hash: 'v1-1111111111111111' }, ctx);
eq(r2.level, 'stale', '哈希漂移降为 stale');
eq(r2.stale, true, '标记 stale');
eq(r2.expected, 'v1-1111111111111111', '保留期望哈希值');

eq(D.resolve({ id: 'city-01/p-0001', kind: 'plot' }, ctx).level, 'exact', '地块引用同判');

const r3 = D.resolve({ id: 'tree-99', kind: 'prop', tiles: [1, 1] }, ctx);
eq(r3.level, 'official-alias', '缺资产降为官方别名');
eq(r3.alias, 'tree-01', '按 kind+tiles 选中官方资产');

const ctxAlias = { local: {}, registry: ASSETS, aliases: { 'building:2x2': 'res-01' } };
eq(D.resolve({ id: 'x-01', kind: 'building', tiles: [2, 2] }, ctxAlias).alias, 'res-01', '别名表优先');

const r4 = D.resolve({ id: 'tree-99', kind: 'prop', tiles: [2, 3] }, { local: {}, registry: ASSETS });
eq(r4.level, 'placeholder', '无别名降为占位');
eq(r4.placeholder.w, 4, '占位宽 = 格数 × 2m');
eq(r4.placeholder.h, 6, '占位高 = 格数 × 2m');
deepEq(r4.placeholder.tiles, [2, 3], '占位保留格数');
eq(typeof r4.placeholder.color, 'string', '占位带配色');

const r5 = D.resolve({ id: 'city-03/p-0001', kind: 'plot', tiles: [1, 1] }, ctx);
eq(r5.level, 'placeholder', '地块缺本地不报错');
eq(r5.placeholder.kind, 'plot', '地块占位保留 kind');

const r6 = D.resolve({ id: 'tree-99', kind: 'prop', tiles: [2, 3] },
  { local: {}, registry: ASSETS, allowPlaceholder: false });
eq(r6.level, 'hidden', '关闭占位后隐藏');
eq(r6.missing, true, '标记缺失');

eq(D.resolve(null, ctx).code, 'E_REF', '空引用被拒');
eq(D.resolve({ id: 'Bad Id' }, ctx).code, 'E_ID', '坏资产编号被拒');
eq(D.resolve({ id: 'city-01/xx', kind: 'plot' }, ctx).code, 'E_ID', '坏地块编号被拒');

const all = D.resolveAll([
  { id: 'tree-01', hash: asTree },
  { id: 'tree-01', hash: 'v1-1111111111111111' },
  { id: 'tree-98', kind: 'prop', tiles: [1, 1] },
  { id: 'tree-97', kind: 'prop', tiles: [2, 3] }
], ctx);
eq(all.total, 4, '批量总数');
eq(all.counts.exact, 1, '批量精确 1');
eq(all.counts.stale, 1, '批量 stale 1');
eq(all.counts['official-alias'], 1, '批量别名 1');
eq(all.counts.alias, 1, '别名计数同义');
eq(all.counts.placeholder, 1, '批量占位 1');
eq(all.missingRatio, 0.25, '缺失率 = 占位/总数');

const all2 = D.resolveAll([
  { id: 'tree-97', kind: 'prop', tiles: [2, 3] },
  { id: 'tree-98', kind: 'prop', tiles: [1, 1] }
], { local: {}, registry: ASSETS, allowPlaceholder: false });
eq(all2.counts.hidden, 1, '关闭占位后计隐藏');
eq(all2.counts['official-alias'], 1, '关闭占位不影响别名');
eq(all2.missingRatio, 0.5, '隐藏计入缺失率');

eq(D.tolerance(0.2).watermark, false, '恰好 20% 不打水印');
eq(D.tolerance(0.2001).watermark, true, '超过 20% 打水印');
eq(D.tolerance(0.6).lod, 'full', '恰好 60% 不降 LOD');
eq(D.tolerance(0.61).lod, 'coarse', '超过 60% 降 LOD');
deepEq(D.tolerance(undefined), { watermark: false, lod: 'full' }, '非法输入按零处理');

/* ── 组 4：增量包 ───────────────────────────────── */
const tree2 = Object.assign({}, tree, { tiles: [2, 2] });
const shop = { id: 'shop-01', name: '商店', kind: 'building', tiles: [2, 3], license: 'official', source: 'handmade' };
const plotA2 = plot('city-01/p-0001', 'a2');
const next = D.buildManifest({
  region: 'city-01', epoch: 4, ruleset: 'flux-rules/1',
  plots: [plotA2, plotC], assets: [tree2, shop]
}).manifest;

const pp = D.planPack(local, next, { chunkBytes: 200 });
eq(pp.ok, true, '增量包规划成功');
eq(pp.pack.schema, 'flux.pack/1', '增量包 schema');
eq(pp.pack.fromEpoch, 3, '记录起始 epoch');
eq(pp.pack.toEpoch, 4, '记录目标 epoch');
eq(pp.pack.hash, next.hash, '包目标 = 目标清单哈希');
eq(pp.pack.counts.added, 2, '新增 2 项');
eq(pp.pack.counts.changed, 2, '变更 2 项');
eq(pp.pack.counts.unchanged, 0, '无未变项');
eq(pp.pack.counts.removed, 2, '墓碑 2 项');
eq(pp.pack.items.length, 4, '包内 4 项');
eq(pp.pack.need.length, 4, 'need 与条目对齐');
ok(pp.pack.need.indexOf('plots:city-01/p-0003') >= 0, 'need 含新增地块');
ok(pp.pack.need.indexOf('assets:shop-01') >= 0, 'need 含新增资产');
ok(pp.pack.chunks.length >= 2, '200B 分块切成多块');
let chunked = 0;
for (const c of pp.pack.chunks) chunked += c.items.length;
eq(chunked, 4, '分块覆盖全部条目');
ok(pp.pack.counts.totalBytes > 0, '包体字节为正');

eq(D.planPack(local, next).pack.chunks.length, 1, '默认分块装得下');
eq(D.planPack(local, next).pack.chunkBytes, D.DEFAULT_CHUNK, '默认分块 8MB');

const full = D.planPack(null, next);
eq(full.ok, true, '无基线 = 全量包');
eq(full.pack.fromEpoch, 0, '全量包 fromEpoch=0');
eq(full.pack.items.length, 4, '全量包带全部条目');
eq(full.pack.removed.length, 0, '全量包无墓碑');

const sy = D.sync(pp.pack, { have: ['plots:city-01/p-0001', 'assets:shop-01'] });
eq(sy.ok, true, '同步计算成功');
eq(sy.counts.need, 2, '已有项不再要');
eq(sy.counts.skipped, 2, '跳过已有项');
eq(sy.need.length, 2, 'need 表长度');
eq(D.sync(pp.pack, { have: ['tree-01'] }).counts.need, 3, '裸 id 也认作已有');
eq(D.sync(null).code, 'E_PACK', '空包被拒');
eq(D.sync({ schema: 'x' }).code, 'E_PACK', '坏包被拒');

const ap = D.applyPack(local, pp.pack);
eq(ap.ok, true, '应用增量包');
eq(ap.matched, true, '应用后哈希与目标一致');
eq(ap.manifest.hash, next.hash, '应用后清单等于目标');
eq(D.verifyManifest(ap.manifest).ok, true, '应用后清单自洽');
eq(ap.applied.added, 2, '应用新增 2');
eq(ap.applied.updated, 2, '应用更新 2');
eq(ap.applied.removed, 2, '应用删除 2');
eq(ap.applied.kept, 0, '无墓碑被保护');
eq(ap.manifest.plots['city-01/p-0003'], next.plots['city-01/p-0003'], '新增地块落地');
eq(ap.manifest.plots['city-01/p-0002'], undefined, '删除地块已移除');
eq(ap.manifest.assets['res-01'], undefined, '删除资产已移除');

const guarded = clone(pp.pack);
const tomb = guarded.removed.filter(t => t.id === 'res-01')[0];
tomb.hash = 'v1-1111111111111111';
const gap = D.applyPack(local, guarded);
eq(gap.applied.removed, 1, '哈希不符的墓碑不删');
ok(gap.applied.kept >= 1, '记下被保护墓碑');
eq(gap.manifest.assets['res-01'], local.assets['res-01'], '资产被保留');

const empty = D.planPack(local, local);
eq(empty.pack.items.length, 0, '无差异零条目');
eq(empty.pack.chunks.length, 0, '无差异零分块');
const noop = D.applyPack(local, empty.pack);
eq(noop.matched, true, '空包应用后哈希不变');
eq(noop.manifest.hash, local.hash, '空包不改清单');

const otherManifest = D.buildManifest({
  region: 'city-02', epoch: 4, ruleset: 'flux-rules/1',
  plots: [plotD], assets: ASSETS
}).manifest;
eq(D.planPack(local, otherManifest).code, 'E_SCOPE', '跨区域拒绝打包');
eq(D.planPack(local, older).code, 'E_EPOCH', 'epoch 倒退拒绝');
eq(D.planPack(local, next, { chunkBytes: 8 }).code, 'E_OPTS', '过小分块被拒');
eq(D.planPack(local, { schema: 'bad' }).code, 'E_MANIFEST', '坏目标清单被拒');
eq(D.applyPack(local, { schema: 'bad' }).code, 'E_PACK', '坏包不能应用');

const dm = D.diffManifests(local, next);
eq(dm.ok, true, '差异计算成功');
eq(dm.counts.assets.added, 1, '资产新增 1');
eq(dm.counts.assets.changed, 1, '资产变更 1');
eq(dm.counts.assets.removed, 1, '资产删除 1');
eq(dm.counts.plots.added, 1, '地块新增 1');
eq(dm.counts.plots.changed, 1, '地块变更 1');
eq(dm.counts.plots.removed, 1, '地块删除 1');
eq(dm.counts.plots.unchanged, 0, '地块未变 0');
eq(D.diffManifests(local, otherManifest).code, 'E_REGION', '跨区域不比较');

/* ── 组 5：契约 ─────────────────────────────────── */
eq(D.VERSION, 1, '分发层版本 1');
eq(D.MANIFEST_SCHEMA, 'flux.manifest/1', '清单 schema 常量');
eq(D.PACK_SCHEMA, 'flux.pack/1', '增量包 schema 常量');
eq(D.POINTER_SCHEMA, 'flux.manifestpointer/1', '指针 schema 常量');
deepEq(D.LEVELS, ['exact', 'stale', 'official-alias', 'placeholder', 'hidden'], '五级顺序');
eq(D.MIN_CHUNK, 64, '最小分块 64B');
eq(D.MAX_CHUNK, 64 * 1024 * 1024, '最大分块 64MB');
eq(D.hashValue('').length, 19, '哈希串长度 3+16');
eq(D.plotHash(null), null, '非对象地块哈希为 null');
eq(D.assetHash(null), null, '非对象资产指纹为 null');
eq(D.canonical({ b: 1, a: [1, undefined, 3] }), '{"a":[1,null,3],"b":1}', '稳定 JSON 键序');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 10 个必填项未变');
eq(schema.additionalProperties, false, 'schema 仍拒绝未知字段');
eq(schema.properties.id.pattern, D.ID_SOURCE, '编号规则与 schema 同源');
eq(schema.properties.version.minimum, 1, 'schema version 未收紧');
eq(schema.properties.history.maxItems, 200, 'schema history 上限未变');

const idRe = new RegExp(schema.properties.id.pattern);
for (const pid of ['city-01/p-0001', 'a/p-9999', 'City-01/p-0001', '../p-0001', 'city-01/p-001']) {
  eq(idRe.test(pid), new RegExp(D.ID_SOURCE).test(pid), '编号判定同源：' + pid);
}

ok(Array.isArray(registry.assets) && registry.assets.length > 0, '资产注册表仍可读且非空');
ok(registry.assets.every(a => typeof a.id === 'string' && typeof a.kind === 'string' && Array.isArray(a.tiles)),
  '注册表字段完整');
ok(D.buildManifest({ region: 'city-01', epoch: 1, ruleset: 'r', assets: registry }).skipped.length === 0,
  '注册表全部资产可入清单');

const html = fs.readFileSync(path.join(ROOT, 'demo', 'index.html'), 'utf8');
ok(html.indexOf('js/plot-distribution.js') > 0, '页面加载分发层');
ok(html.indexOf('js/plot-version.js') < html.indexOf('js/plot-distribution.js'), '分发层在版本层之后');
ok(html.indexOf('js/plot-distribution.js') < html.indexOf('js/assets.js'), '分发层在资产层之前');
ok(html.indexOf('js/plot-check-service.js') < html.indexOf('js/ui.js'), '既有加载顺序未破坏');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
