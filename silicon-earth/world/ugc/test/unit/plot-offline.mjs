#!/usr/bin/env node
/**
 * M27 离线模式单测（L1 unit）
 * 直接加载演示层同一份 plot-offline.js，验证：
 *   1. 写入与幂等：快照入库、同内容 REPLAY 不动时间戳、内容变了才更新、坏输入返回码
 *   2. 读取与只读：HIT / MISS / 过期 EXPIRED、open 视图模型、写动作 block 拒绝
 *   3. 容量与时效：max 淘汰最旧、prune 清过期、list 排序/筛选/分页、stats、remove/clear
 *   4. 预热与恢复：从 M9-1 store 读块入缓存、warm 跳过缺失、dump / restore 往返与容量夹取
 *   5. 契约：常量同源、页面加载顺序、模块零 DOM、schema / 资产注册表零删除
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
const O = require(path.join(DIR, 'plot-offline.js'));
const S = require(path.join(DIR, 'plot-store.js'));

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

function throws(fn) {
  try { fn(); return false; } catch (e) { return true; }
}

/* ── 夹具 ─────────────────────────────────────── */
const plot = (id, extra) => Object.assign({
  schema: 'flux.plot/1',
  id: id,
  author: { id: 'u1', name: '本地作者' },
  version: 1,
  size: { w: 64, h: 64 },
  origin: { x: 0, z: 0 },
  edges: { n: [], e: [], s: [], w: [] },
  palette: 'warm',
  budget: { tris: 0, draws: 0 },
  content: []
}, extra || {});

/* ── 组 1：写入与幂等 ─────────────────────────── */
let t = 1000;
const cache = O.createCache({ now: () => t });

const first = cache.put(plot('city-01/p-0001'));
eq(first.ok, true, '首块写入成功');
eq(first.code, 'CACHED', '首块返回 CACHED');
eq(first.id, 'city-01/p-0001', '条目带地块编号');
eq(first.entry.at, 1000, '条目记录缓存时刻');
eq(first.entry.revision, 1, '条目带地块修订号');
ok(first.entry.bytes > 0, '条目记录字节数');
eq(first.replaced, false, '首块不是替换');
eq(first.evicted.length, 0, '首块无淘汰');

t = 1500;
const replay = cache.put(plot('city-01/p-0001'));
eq(replay.code, 'REPLAY', '同内容重复写返回 REPLAY');
eq(replay.entry.at, 1000, 'REPLAY 不刷新缓存时刻');
eq(cache.size(), 1, 'REPLAY 不新增条目');

t = 2000;
const updated = cache.put(plot('city-01/p-0001', { version: 2, palette: 'cool' }));
eq(updated.code, 'CACHED', '内容变化返回 CACHED');
eq(updated.replaced, true, '同编号视为替换');
eq(updated.entry.at, 2000, '替换刷新缓存时刻');
eq(updated.entry.revision, 2, '替换更新修订号');
eq(cache.size(), 1, '替换不增条目');

const badId = cache.put(plot('p-0002'));
eq(badId.ok, false, '非法编号写入失败');
eq(badId.code, 'E_ID', '非法编号 → E_ID');
eq(badId.field, 'id', 'E_ID 指名字段');
eq(cache.put(null).code, 'E_PLOT', '非对象地块 → E_PLOT');
eq(cache.put('x').code, 'E_PLOT', '字符串地块 → E_PLOT');
eq(cache.put({}).code, 'E_ID', '缺编号 → E_ID');

const cyc = plot('city-01/p-0005');
cyc.self = cyc;
eq(cache.put(cyc).code, 'E_PLOT', '循环引用 → E_PLOT');

const huge = plot('city-01/p-0006', { note: 'x'.repeat(600 * 1024) });
eq(cache.put(huge).code, 'E_SIZE', '超过 512KB → E_SIZE');
eq(cache.size(), 1, '坏输入不入缓存');

const src = plot('city-01/p-0002');
cache.put(src);
src.author.name = '被改写';
src.content.push({ kind: 'prop', asset: 'tree-01' });
eq(cache.get('city-01/p-0002').entry.plot.author.name, '本地作者', '缓存存副本，不受入参改写影响');
eq(cache.get('city-01/p-0002').entry.plot.content.length, 0, '缓存内容与入参隔离');
eq(cache.size(), 2, '第二块入库');

const snap = O.snapshotOf(plot('city-01/p-0007'), 42);
eq(snap.ok, true, '快照函数可用');
eq(snap.at, 42, '快照尊重注入时刻');
eq(snap.id, 'city-01/p-0007', '快照带编号');
ok(snap.bytes > 0, '快照带字节数');
eq(O.snapshotOf(null).code, 'E_PLOT', '空快照 → E_PLOT');
eq(O.snapshotOf({}).code, 'E_ID', '无编号快照 → E_ID');

/* ── 组 2：读取与只读 ─────────────────────────── */
let u = 0;
const c2 = O.createCache({ now: () => u, ttl: 1000 });
c2.put(plot('city-01/p-0010'));

u = 1000;
const fresh = c2.get('city-01/p-0010');
eq(fresh.ok, true, 'TTL 内可读');
eq(fresh.code, 'HIT', 'TTL 内返回 HIT');
eq(fresh.stale, false, 'TTL 内不标过期');
eq(fresh.readOnly, true, '读取恒为只读');

u = 1001;
const stale = c2.get('city-01/p-0010');
eq(stale.ok, true, '过期仍可离线读');
eq(stale.stale, true, '过期标记 stale');
eq(c2.get('city-01/p-0010', { allowStale: false }).ok, false, '禁用过期读取时失败');
eq(c2.get('city-01/p-0010', { allowStale: false }).code, 'EXPIRED', '禁用过期 → EXPIRED');

eq(c2.get('city-01/p-9999').code, 'MISS', '未缓存 → MISS');
eq(c2.get('city-01/p-9999').readOnly, true, 'MISS 也标只读');
eq(c2.get('bad').code, 'E_ID', '非法编号查询 → E_ID');
eq(c2.get(null).code, 'E_ID', '空编号查询 → E_ID');

const opened = c2.open('city-01/p-0010');
eq(opened.ok, true, '离线页可打开');
eq(opened.code, 'HIT', '离线页返回 HIT');
eq(opened.readOnly, true, '离线页只读');
eq(opened.stale, true, '离线页带过期标记');
eq(opened.id, 'city-01/p-0010', '离线页带编号');
eq(opened.author, '本地作者', '离线页带作者');
ok(opened.title.indexOf('本地作者') >= 0, '离线页标题含作者');
eq(opened.lines.length, 5, '离线页固定五行');
eq(opened.lines[0].v, 'city-01/p-0010', '首行是编号');
eq(opened.lines[1].v, '本地作者', '次行是作者');
eq(opened.lines[2].v, '0 件 · 房间 0', '第三行是内容计数');
eq(opened.lines[3].v, '1970-01-01 00:00', '第四行是缓存时刻');
eq(opened.lines[4].v, '过期缓存 · 只读', '第五行是只读状态');

opened.plot.author.name = '篡改';
eq(c2.get('city-01/p-0010').entry.plot.author.name, '本地作者', '离线页返回副本，不回写缓存');
eq(c2.open('city-01/p-9999').code, 'MISS', '未缓存打不开');
eq(c2.open('city-01/p-9999').readOnly, true, '打不开也标只读');

const denied = c2.block('save');
eq(denied.ok, false, '离线写被拒');
eq(denied.code, 'E_READONLY', '离线写 → E_READONLY');
eq(denied.action, 'save', '拒绝时回显动作');
eq(denied.readOnly, true, '拒绝结果标只读');
ok(denied.text.indexOf('只读') >= 0, '拒绝文案点明只读');
eq(c2.block('').code, 'E_READONLY', '空动作也拒绝');
eq(c2.block('  like  ').action, 'like', '动作名去空白');

/* ── 组 3：容量与时效 ─────────────────────────── */
let v = 1;
const c3 = O.createCache({ now: () => v, max: 3, ttl: 0 });
c3.put(plot('city-01/p-0001'));
v = 2; c3.put(plot('city-01/p-0002'));
v = 3; c3.put(plot('city-01/p-0003'));
v = 4;
const fourth = c3.put(plot('city-01/p-0004'));
eq(fourth.code, 'CACHED', '第四块写入');
deepEq(fourth.evicted, ['city-01/p-0001'], '超上限淘汰最旧');
eq(c3.size(), 3, '容量保持上限');
eq(c3.has('city-01/p-0001'), false, '被淘汰件不可见');
eq(c3.has('city-01/p-0004'), true, '新件可见');
eq(c3.has('bad'), false, '非法编号 has 为假');

const rows = c3.list();
eq(rows.total, 3, '列表总数');
eq(rows.limit, O.DEFAULT_LIMIT, '默认分页大小');
eq(rows.offset, 0, '默认偏移为 0');
eq(rows.stale, 0, 'ttl=0 无过期');
deepEq(rows.rows.map((r) => r.id), ['city-01/p-0004', 'city-01/p-0003', 'city-01/p-0002'], '按缓存时间新→旧');

const page = c3.list({ limit: 2, offset: 1 });
eq(page.total, 3, '分页总数仍是全量');
eq(page.rows.length, 2, '分页大小生效');
deepEq(page.rows.map((r) => r.id), ['city-01/p-0003', 'city-01/p-0002'], '分页偏移生效');
eq(c3.list({ limit: 9999 }).limit, O.MAX_LIMIT, '分页大小夹到上限');
eq(c3.list({ limit: 0 }).limit, O.DEFAULT_LIMIT, '非法分页回默认');
eq(c3.list({ offset: -5 }).offset, 0, '负偏移归零');
eq(c3.list({ query: '0003' }).total, 1, '关键词筛选');
eq(c3.list({ query: 'CITY-01' }).total, 3, '关键词大小写不敏感');
eq(c3.list({ query: 'nope' }).total, 0, '关键词无命中');

const st = c3.stats();
eq(st.total, 3, '统计总数');
eq(st.max, 3, '统计上报容量');
eq(st.ttl, 0, '统计上报 TTL');
ok(st.bytes > 0, '统计上报字节');
eq(st.stale, 0, '统计过期数');
eq(st.newest.id, 'city-01/p-0004', '统计最新件');
eq(st.oldest.id, 'city-01/p-0002', '统计最旧件');
eq(st.readOnly, true, '统计标只读');

eq(c3.remove('bad').code, 'E_ID', '删除非法编号 → E_ID');
eq(c3.remove('city-01/p-9999').code, 'MISS', '删除未缓存 → MISS');
const removed = c3.remove('city-01/p-0003');
eq(removed.code, 'REMOVED', '删除已缓存 → REMOVED');
eq(removed.size, 2, '删除后条目数');
const cleared = c3.clear();
eq(cleared.code, 'CLEARED', '清空返回 CLEARED');
eq(cleared.removed, 2, '清空计数');
eq(c3.size(), 0, '清空后为空');
eq(c3.ids().length, 0, '清空后编号为空');

let w = 0;
const c4 = O.createCache({ now: () => w, ttl: 10, max: 2 });
c4.put(plot('city-01/p-0001'));
w = 100; c4.put(plot('city-01/p-0002'));
w = 101;
const pruned = c4.prune();
eq(pruned.code, 'PRUNED', '清理返回 PRUNED');
deepEq(pruned.removed, ['city-01/p-0001'], '清理只丢过期件');
eq(pruned.kept, 1, '清理后保留数');
eq(c4.get('city-01/p-0001').code, 'MISS', '过期件被清理');
eq(c4.get('city-01/p-0002').stale, false, '未过期件保留且新鲜');

let x5 = 0;
const c5 = O.createCache({ now: () => x5, ttl: 10 });
c5.put(plot('city-01/p-0001'));
x5 = 11;
eq(c5.list({ stale: true }).total, 1, '只列过期件');
eq(c5.list({ stale: false }).total, 0, '只列新鲜件');
eq(c5.stats().stale, 1, '统计过期件');

ok(throws(() => O.createCache({ max: 0 })), 'max=0 拒绝');
ok(throws(() => O.createCache({ max: O.MAX_ENTRIES + 1 })), 'max 超上限拒绝');
ok(throws(() => O.createCache({ ttl: -1 })), '负 TTL 拒绝');
ok(throws(() => O.createCache({ ttl: O.MAX_TTL + 1 })), 'TTL 超上限拒绝');
eq(O.createCache({ max: 3, ttl: 0 }).stats().ttl, 0, '边界 TTL=0 合法');

/* ── 组 4：预热与恢复 ─────────────────────────── */
const store = S.createMemoryStore({ now: () => 1 });
eq(store.save(plot('city-01/p-0100')).ok, true, '夹具写入存储 A');
eq(store.save(plot('city-01/p-0101')).ok, true, '夹具写入存储 B');

let y = 500;
const c6 = O.createCache({ now: () => y, ttl: 0 });
const warmed = c6.warm(store);
eq(warmed.ok, true, '预热成功');
eq(warmed.code, 'WARMED', '全量预热返回 WARMED');
deepEq(warmed.loaded.slice().sort(), ['city-01/p-0100', 'city-01/p-0101'], '两块都入缓存');
eq(warmed.skipped.length, 0, '无跳过');
eq(warmed.failed.length, 0, '无失败');
eq(c6.size(), 2, '预热后缓存数');
eq(c6.get('city-01/p-0100').entry.at, 500, '预热使用注入时刻');

const warm2 = c6.warm(store, ['city-01/p-0101', 'city-01/p-0199']);
eq(warm2.ok, true, '带缺失件的预热不算失败');
eq(warm2.code, 'PARTIAL', '有跳过时返回 PARTIAL');
deepEq(warm2.loaded, ['city-01/p-0101'], '只入存在件');
eq(warm2.skipped.length, 1, '缺失件计入跳过');
eq(warm2.skipped[0].id, 'city-01/p-0199', '跳过件编号');
eq(warm2.skipped[0].code, 'E_NOT_FOUND', '跳过原因来自存储层');
eq(c6.warm(null).code, 'E_STORE', '缺 store → E_STORE');
eq(c6.warm(store, 'bad').code, 'E_ID', 'ids 非数组 → E_ID');
eq(c6.warm(store, ['bad']).skipped[0].code, 'E_ID', '预热遇坏编号跳过');

y = 900;
const dump = c6.dump();
eq(dump.schema, 'flux.offline/1', '快照 schema');
eq(dump.version, 1, '快照版本');
eq(dump.savedAt, 900, '快照保存时刻');
eq(dump.max, O.DEFAULT_MAX, '快照带容量');
eq(dump.ttl, 0, '快照带 TTL');
eq(dump.entries.length, 2, '快照条目数');
deepEq(dump.entries.map((e) => e.id), ['city-01/p-0100', 'city-01/p-0101'], '快照按编号排序');

const c7 = O.createCache({ now: () => 9999, ttl: 0 });
const restored = c7.restore(JSON.parse(JSON.stringify(dump)));
eq(restored.ok, true, '恢复成功');
eq(restored.code, 'OK', '完整恢复返回 OK');
eq(restored.restored.length, 2, '恢复两条');
eq(restored.skipped.length, 0, '恢复无跳过');
eq(restored.evicted.length, 0, '恢复无淘汰');
eq(restored.size, 2, '恢复后条目数');
eq(c7.get('city-01/p-0100').entry.at, 500, '恢复沿用快照时刻');

const partial = c7.restore({
  entries: [
    { id: 'city-01/p-0200', at: 5, plot: plot('city-01/p-0200') },
    { id: 'bad', at: 6, plot: { id: 'bad' } },
    null
  ]
});
eq(partial.ok, true, '部分恢复不算失败');
eq(partial.code, 'PARTIAL', '有跳过返回 PARTIAL');
deepEq(partial.restored, ['city-01/p-0200'], '只恢复合法条目');
eq(partial.skipped.length, 2, '两条坏条目跳过');
eq(partial.skipped[0].code, 'E_ID', '坏编号条目原因');
eq(partial.skipped[1].code, 'E_DUMP', '非对象条目原因');

const mismatch = c7.restore({ entries: [{ id: 'city-01/p-0300', at: 1, plot: plot('city-01/p-0301') }] });
eq(mismatch.skipped.length, 1, '编号不一致被跳过');
eq(mismatch.skipped[0].code, 'E_ID', '编号不一致 → E_ID');
eq(c7.restore({}).code, 'E_DUMP', '缺 entries → E_DUMP');
eq(c7.restore(null).code, 'E_DUMP', '空快照 → E_DUMP');
eq(c7.restore({ entries: 'x' }).code, 'E_DUMP', 'entries 非数组 → E_DUMP');

const c8 = O.createCache({ now: () => 0, max: 1, ttl: 0 });
const capped = c8.restore({
  entries: [
    { id: 'city-01/p-0300', at: 10, plot: plot('city-01/p-0300') },
    { id: 'city-01/p-0301', at: 20, plot: plot('city-01/p-0301') }
  ]
});
eq(capped.size, 1, '恢复按容量夹取');
eq(c8.has('city-01/p-0301'), true, '保留较新件');
eq(c8.has('city-01/p-0300'), false, '淘汰较旧件');
deepEq(capped.evicted, ['city-01/p-0300'], '夹取淘汰顺序');

/* ── 组 5：常量、接线与契约 ───────────────────── */
eq(O.SCHEMA, 'flux.offline/1', '模块 schema 常量');
eq(O.VERSION, 1, '模块版本常量');
eq(O.PLOT_ID_SOURCE, S.ID_SOURCE, '编号规则与存储层同源');
eq(O.MAX_BYTES, S.MAX_BYTES, '单块上限与存储层同源');
eq(O.DEFAULT_MAX, 64, '默认容量 64');
eq(O.MAX_ENTRIES, 512, '容量上限 512');
eq(O.DEFAULT_TTL, 7 * 24 * 60 * 60 * 1000, '默认 TTL 7 天');
eq(O.MAX_TTL, 90 * 24 * 60 * 60 * 1000, 'TTL 上限 90 天');
eq(O.DEFAULT_LIMIT, 50, '默认分页 50');
eq(O.MAX_LIMIT, 200, '分页上限 200');
eq(O.MAX_WARM, 512, '预热上限 512');
deepEq(O.READONLY_ACTIONS.slice(0, 4), ['save', 'delete', 'move', 'submit'], '只读动作表');
eq(O.CODE.REPLAY, 'REPLAY', 'REPLAY 常量');
eq(O.CODE.E_READONLY, 'E_READONLY', 'E_READONLY 常量');
eq(O.CODE.E_SIZE, 'E_SIZE', 'E_SIZE 常量');
eq(O.validateId('city-01/p-0001').ok, true, '契约编号可识别');
eq(O.validateId('city-01/p-1').ok, false, '短编号拒绝');
eq(O.validateId(' City-01/p-0001').ok, false, '带空白编号拒绝');
eq(O.validateId(null).ok, false, '空编号拒绝');

ok(O.format({ total: 2, bytes: 2048, stale: 1 }).indexOf('2 块') >= 0, '摘要含块数');
ok(O.format({ total: 2, bytes: 2048, stale: 1 }).indexOf('过期 1') >= 0, '摘要含过期数');
eq(O.format(null), '', '空摘要');
eq(O.format({ ok: true }), '', '无统计字段摘要为空');

const vOk = O.validate({ entries: [{ id: 'city-01/p-0001', at: 1, plot: plot('city-01/p-0001') }] });
eq(vOk.ok, true, '自检通过');
eq(vOk.code, 'OK', '自检返回 OK');
eq(vOk.total, 1, '自检统计条目');
eq(vOk.issues.length, 0, '自检零问题');
const vShape = O.validate({ entries: 'bad' });
eq(vShape.ok, false, 'entries 非数组自检失败');
eq(vShape.issues[0].code, 'C101', 'entries 非数组报 C101');
const vEntry = O.validate({ entries: [{ id: 'bad', at: 1, plot: { id: 'bad' } }] });
ok(vEntry.issues.some((i) => i.code === 'C102'), '坏编号报 C102');
const vTime = O.validate({ entries: [{ id: 'city-01/p-0001', at: NaN, plot: plot('city-01/p-0001') }] });
ok(vTime.issues.some((i) => i.code === 'C102'), '坏时间报 C102');
const vHuge = O.validate({
  entries: [{ id: 'city-01/p-0001', at: 1, plot: plot('city-01/p-0001', { note: 'x'.repeat(600 * 1024) }) }]
});
ok(vHuge.issues.some((i) => i.code === 'C103'), '超体积报 C103');
const many = [];
for (let i = 0; i < 5; i++) {
  const id = 'city-01/p-000' + (i + 1);
  many.push({ id: id, at: i, plot: plot(id) });
}
ok(O.validate({ entries: many, max: 3 }).issues.some((i) => i.code === 'C104'), '超上限报 C104');
eq(O.validate(null).ok, false, '非对象自检失败');
eq(O.validate(null).issues[0].code, 'C101', '非对象报 C101');

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-offline.js');
ok(tag > 0, '页面加载 plot-offline.js');
ok(tag > html.indexOf('js/plot-store.js'), '离线缓存层在存储层之后加载');
ok(tag < html.indexOf('js/ui.js'), '离线缓存层先于 ui.js 加载');
ok(tag < html.indexOf('js/assets.js'), '离线缓存层先于资产层加载');

const modSrc = readText('demo/js/plot-offline.js');
ok(!/document\./.test(modSrc), '模块不碰 DOM');
ok(!/getElementById/.test(modSrc), '模块不查页面元素');
ok(!/window\./.test(modSrc), '模块不读全局 window');
ok(modSrc.indexOf('UGC.plotOffline') > 0, '浏览器入口挂到 UGC.plotOffline');
ok(modSrc.indexOf('require(') < 0, '模块零 require 依赖');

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
eq(schema.properties.id.pattern, O.PLOT_ID_SOURCE, '编号规则与 schema 同源');
ok(!!schema.properties.content, 'content 字段仍在');
ok(!!schema.properties.rooms, 'rooms 字段仍在');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
