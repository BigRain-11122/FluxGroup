#!/usr/bin/env node
/**
 * M19 我的地块单测（L1 unit）
 * 直接加载演示层同一份 plot-mine.js，验证：
 *   - 列表：仓库读取、行模型（门牌 / 作者 / 状态 / 修订 / 字节 / 计数 / 锁 / at）、默认最近排序
 *   - 筛选排序：状态 / 锁定 / 关键词、门牌 / 状态 / 体积排序、分页与非法参数回默认、空仓库 / 坏输入
 *   - 状态：读 M6 流转表；缺表 / 缺记录 / 坏状态回 draft
 *   - 版本：修订号取地块 version；注入 plot-version 时哈希同源；保存走 commit（内容不变不涨版本）
 *   - 删除：确认闸 / 编辑锁闸 / force / MISSING 幂等 / 坏输入
 *   - 自检 M101..M103 / 页面接线 / 契约字段未删除
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const DIR = path.join(ROOT, 'demo', 'js');

const M = require(path.join(DIR, 'plot-mine.js'));
const S = require(path.join(DIR, 'plot-store.js'));
const V = require(path.join(DIR, 'plot-version.js'));
const F = require(path.join(DIR, 'submit-flow.js'));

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

/** 合法地块（只填存储层需要的字段，不跑 schema 机检）。 */
function plot(id, name, extra) {
  return Object.assign({
    schema: 'flux.plot/1',
    id: id,
    author: { id: 'u-1', name: name },
    version: 1,
    size: { w: 64, h: 64 },
    origin: { x: 0, z: 0 },
    edges: { n: [], e: [], s: [], w: [] },
    palette: 'warm',
    budget: { tris: 0, draws: 0 },
    content: []
  }, extra || {});
}

const p1 = plot('city-01/p-0001', '阿澄', {
  doorplate: { no: 'A12', visits: 3, likes: 2 }
});
const p2 = plot('city-01/p-0002', '阿明');
const p3 = plot('city-01/p-0003', '阿澄', {
  content: [{ kind: 'prop', asset: 'tree-01' }]
});

/* 仓库：时钟可注入，用于 recent 排序（1000 / 2000 / 3000） */
let clock = 1000;
const store = S.createMemoryStore({ now: function () { return clock; } });
clock = 1000; store.save(p1);
clock = 2000; store.save(p2);
clock = 3000; store.save(p3);

/* 流转表：p1 → checking，p2 → live，p3 保持 draft */
const flow = F.createFlow();
F.advance(flow, 'city-01/p-0001', 'checking', { now: 5000 });
F.advance(flow, 'city-01/p-0002', 'checking', { now: 6000 });
F.advance(flow, 'city-01/p-0002', 'reviewing', { now: 6100 });
F.advance(flow, 'city-01/p-0002', 'live', { now: 6200 });

/* 编辑锁：p3 被别人拿着 */
const locks = V.createLockTable({ now: function () { return 7000; }, ttl: 60000 });
locks.acquire('city-01/p-0003', '阿澄', { base: null });

/* ── 组 1：常量 / 编号 / 作者 / 状态 / 版本 ─────── */
eq(M.STATUS.join(','), 'draft,checking,reviewing,live', '四态顺序与 M6 一致');
eq(M.STATUS_LABEL.live, '已入世', '状态中文与 M6 同口径');
eq(M.SORT_LABEL.recent, '最近', '默认排序中文');
eq(M.STATUS_FILTERS.indexOf('locked') >= 0, true, '状态筛选含锁定');

eq(M.normalizeId('city-01/p-0001'), 'city-01/p-0001', '合法编号放行');
eq(M.normalizeId(' city-01/p-0001 '), 'city-01/p-0001', '编号两侧空白被 trim');
eq(M.normalizeId('City-01/p-0001'), '', '编号大小写敏感');
eq(M.normalizeId('city-01/p-001'), '', '编号必须四位');
eq(M.normalizeId('../p-0001'), '', '路径式编号拒绝');
eq(M.normalizeId(42), '', '非字符串编号拒绝');

eq(M.plateNo('city-01/p-0007'), '0007', '门牌号取地块号后四位');
eq(M.plateNo('city-01/p-7'), '', '不合契约的编号没有门牌');
eq(M.domainOf('city-01/p-0001'), 'city-01', '城域切分');

eq(M.authorOf(p1), '阿澄', '作者取名字');
eq(M.authorOf({ author: '阿澄' }), '阿澄', '作者字符串形态也认');
eq(M.authorOf({ author: { id: 'u-9' } }), 'u-9', '缺名字退回作者 id');
eq(M.authorOf(null), '', '坏记录没有作者');
eq(M.noOf(p1), 'A12', '门牌优先 doorplate.no');
eq(M.noOf(p2), '0002', '缺门牌回退地块号后四位');

eq(M.statusOf('city-01/p-0002', flow), 'live', '状态读流转表');
eq(M.statusOf('city-01/p-0001', flow), 'checking', '机检中状态');
eq(M.statusOf('city-01/p-0003', flow), 'draft', '无流转记录回草稿');
eq(M.statusOf('city-01/p-0001', null), 'draft', '缺流转表回草稿');
eq(M.statusOf({ id: 'city-01/p-0001' }, flow), 'checking', '地块对象也能判状态');
eq(M.statusOf('bad', flow), 'draft', '坏编号回草稿');
eq(M.statusOf('city-01/p-0001', { plots: { 'city-01/p-0001': { status: 'bogus' } } }), 'draft', '坏状态回草稿');

eq(M.versionOf(p1).revision, 1, '版本修订号取 plot.version');
eq(M.versionOf(p1).hash, null, '不注入版本模块时没有哈希');
eq(M.versionOf(p1).version, 'v1', '无哈希时版本标签为 v1');
eq(M.versionOf({ id: 'city-01/p-0001', version: 3 }).tag, 'v3', '修订号标签');
eq(M.versionOf(null).revision, 0, '非对象没有修订号');
const hv = V.hash(p1);
eq(M.versionOf(p1, V).hash, hv.hash, '注入版本模块后哈希与 plot-version 同源');
eq(M.versionOf(p1, V).version, hv.version, '版本字符串与 plot-version 一致');

/* ── 组 2：列表 / 筛选 / 排序 / 分页 ─────────────── */
const ra = M.readAll(store);
eq(ra.ok, true, '仓库读取成功');
eq(ra.total, 3, '仓库三块地');
eq(ra.bad, 0, '仓库没有坏件');
eq(ra.entries.length, 3, '条目数');
ok(ra.entries[0].bytes > 0, '条目带文件字节');
eq(M.readAll(null).code, 'E_STORE', '缺仓库给 E_STORE');

const all = M.list(store, {});
eq(all.ok, true, '列表 ok');
eq(all.code, 'LIST', '列表返回 LIST');
eq(all.schema, 'flux.mine/1', '列表带模块 schema');
eq(all.total, 3, '默认全量');
eq(all.shown, 3, '默认一页全部');
eq(all.hasMore, false, '全量时没有下一页');
eq(all.empty, false, '有地块时 empty=false');
eq(all.rows.map((r) => r.id).join(','), 'city-01/p-0003,city-01/p-0002,city-01/p-0001', '默认最近优先（新→旧）');
eq(all.rows[0].no, '0003', '行模型带门牌');
eq(all.rows[0].author, '阿澄', '行模型带作者');
eq(all.rows[0].authorId, 'u-1', '行模型带作者 id');
eq(all.rows[0].status, 'draft', '未传流转表时全是草稿');
eq(all.rows[0].statusLabel, '草稿', '行模型带状态中文');
eq(all.rows[0].revision, 1, '行模型带修订号');
eq(all.rows[0].hash, null, '未注入版本模块时行哈希为空');
eq(all.rows[0].locked, false, '未注入锁表时未锁定');
eq(all.rows[0].content, 1, '行模型带内容件数');
eq(all.rows[1].visits, 0, '行模型带访客数');
eq(all.rows[2].visits, 3, '门牌访客数');
eq(all.rows[2].likes, 2, '门牌点赞数');
eq(all.summary.total, 3, '汇总总数');
eq(all.summary.draft, 3, '汇总草稿');
eq(all.summary.locked, 0, '汇总锁定');
ok(all.summary.bytes > 0, '汇总字节');

const row1 = M.rowOf(p1, { bytes: 128, at: 42 });
eq(row1.id, 'city-01/p-0001', '行模型编号');
eq(row1.no, 'A12', '行模型门牌');
eq(row1.bytes, 128, '行模型字节可注入');
eq(row1.at, 42, '行模型时间可注入');
ok(row1.text.includes('A12'), '行文案含门牌');
eq(M.rowOf({ id: 'bad' }), null, '坏记录不出行');

const withFlow = M.list(store, { flow: flow });
const byId = (m, id) => m.rows.filter((r) => r.id === id)[0];
eq(byId(withFlow, 'city-01/p-0001').status, 'checking', '列表状态：机检中');
eq(byId(withFlow, 'city-01/p-0002').status, 'live', '列表状态：已入世');
eq(byId(withFlow, 'city-01/p-0003').status, 'draft', '列表状态：草稿');
eq(withFlow.summary.draft, 1, '汇总草稿 1');
eq(withFlow.summary.checking, 1, '汇总机检中 1');
eq(withFlow.summary.live, 1, '汇总已入世 1');

const live = M.list(store, { flow: flow, status: 'live' });
eq(live.total, 1, '状态筛选：已入世 1');
eq(live.rows[0].id, 'city-01/p-0002', '状态筛选取到正确地块');

const lockedRows = M.list(store, { flow: flow, locks: locks, status: 'locked' });
eq(lockedRows.total, 1, '锁定筛选 1');
eq(lockedRows.rows[0].id, 'city-01/p-0003', '锁定地块编号');
eq(lockedRows.rows[0].locked, true, '行模型锁定为真');
eq(M.list(store, { locks: locks }).summary.locked, 1, '汇总锁定 1');

eq(M.list(store, { q: 'A12' }).rows[0].id, 'city-01/p-0001', '关键词命中门牌');
eq(M.list(store, { q: '阿明' }).total, 1, '关键词命中作者');
eq(M.list(store, { q: 'city-01' }).total, 3, '关键词命中城域');
eq(M.list(store, { q: '没有这块' }).total, 0, '无命中给空');

eq(M.list(store, { sort: 'name' }).rows.map((r) => r.id).join(','),
  'city-01/p-0002,city-01/p-0003,city-01/p-0001', '门牌升序');
eq(M.list(store, { flow: flow, sort: 'status' }).rows.map((r) => r.id).join(','),
  'city-01/p-0003,city-01/p-0001,city-01/p-0002', '状态升序（草稿→机检中→已入世）');
const bySize = M.list(store, { sort: 'size' });
ok(bySize.rows.length === 3, '体积排序仍返回三行');
ok(bySize.rows[0].bytes >= bySize.rows[1].bytes, '体积降序：1≥2');
ok(bySize.rows[1].bytes >= bySize.rows[2].bytes, '体积降序：2≥3');

const page1 = M.list(store, { limit: 2 });
eq(page1.shown, 2, 'limit 截断一页');
eq(page1.total, 3, 'total 仍是筛选集');
eq(page1.hasMore, true, '还有下一页');
eq(page1.rows.map((r) => r.id).join(','), 'city-01/p-0003,city-01/p-0002', 'limit=2 取最新两块');
const page2 = M.list(store, { limit: 2, offset: 2 });
eq(page2.shown, 1, 'offset 后只剩一块');
eq(page2.rows[0].id, 'city-01/p-0001', 'offset 后是旧地块');
eq(page2.hasMore, false, '越界后没有下一页');

const invalid = M.list(store, { status: 'bogus', sort: 'bogus', limit: 0, offset: -1 });
eq(invalid.filters.status, 'all', '非法状态回 all');
eq(invalid.filters.sort, 'recent', '非法排序回最近');
eq(invalid.filters.limit, M.DEFAULT_LIMIT, '非法 limit 回默认');
eq(invalid.filters.offset, 0, '负 offset 归零');
eq(M.list(store, { limit: 999 }).filters.limit, M.MAX_LIMIT, 'limit 上限夹到 50');
eq(M.list(store, { q: '   ' }).filters.q, '', '空白关键词归零');

const emptyStore = S.createMemoryStore();
const none = M.list(emptyStore, {});
eq(none.ok, true, '空仓库仍 ok');
eq(none.total, 0, '空仓库 0 块');
eq(none.empty, true, '空仓库 empty=true');
eq(none.summary.draft, 0, '空仓库草稿 0');
eq(M.list(null, {}).code, 'E_STORE', '缺仓库列表给 E_STORE');
eq(M.list(null, {}).empty, true, '缺仓库为空视图');
eq(M.list([p1, { id: 'bad' }, p1], {}).total, 1, '数组输入：坏记录丢弃、同号留第一张');
eq(M.rows(store, { limit: 1 }).length, 1, 'rows() 只返回一页');
eq(M.summary(store, {}).total, 3, 'summary() 走同一筛选口径');

/* ── 组 3：版本与保存 ───────────────────────────── */
const sst = S.createMemoryStore();
const sp = plot('city-02/p-0001', '阿澄');
const sv1 = M.save(sst, sp, { version: V });
eq(sv1.ok, true, '保存 ok');
eq(sv1.code, 'SAVED', '首次保存为 SAVED');
eq(sv1.revision, 1, '首次保存修订 1');
eq(sv1.version, V.hash(sp).version, '保存返回内容哈希版本');

const sv2 = M.save(sst, sp, { version: V });
eq(sv2.ok, true, '同内容再存 ok');
eq(sv2.code, 'UNCHANGED', '同内容零写盘');
eq(sv2.revision, 1, '同内容不涨修订号');

const sp2 = plot('city-02/p-0001', '阿澄');
sp2.palette = 'cool';
const sv3 = M.save(sst, sp2, { version: V });
eq(sv3.code, 'UPDATED', '改内容后 UPDATED');
eq(sv3.revision, 2, '改内容后修订 +1');

const plain = S.createMemoryStore();
eq(M.save(plain, plot('city-02/p-0002', '阿明')).code, 'SAVED', '不注入版本模块也能存');
eq(M.save(null, sp).code, 'E_STORE', '缺仓库保存给 E_STORE');
eq(M.save(sst, null).code, 'E_PLOT', '坏地块保存给 E_PLOT');
eq(M.save(sst, { id: 'bad' }).code, 'E_ID', '坏编号保存给 E_ID');

/* ── 组 4：删除 ─────────────────────────────────── */
const rst = S.createMemoryStore();
rst.save(plot('city-02/p-0001', '阿澄'));
rst.save(plot('city-02/p-0002', '阿明'));
const rlocks = V.createLockTable({ now: function () { return 1000; }, ttl: 60000 });
rlocks.acquire('city-02/p-0002', '阿明', { base: null });

eq(M.remove(rst, '').code, 'E_ID', '空编号删除给 E_ID');
eq(M.remove(rst, 'city-02/p-0001').code, 'E_CONFIRM', '未确认删除给 E_CONFIRM');
eq(rst.has('city-02/p-0001'), true, '未确认时文件还在');
const lockedDel = M.remove(rst, 'city-02/p-0002', { confirm: true, locks: rlocks });
eq(lockedDel.code, 'E_LOCKED', '有锁时拒绝删除');
eq(lockedDel.holder, '阿明', 'E_LOCKED 带回持有人');
eq(rst.has('city-02/p-0002'), true, '有锁时文件还在');
eq(M.remove(rst, 'city-02/p-0002', { confirm: true, locks: rlocks, force: true }).code, 'DELETED', 'force 越过编辑锁');
eq(rst.has('city-02/p-0002'), false, 'forced 删除后文件没了');
eq(M.remove(rst, 'city-02/p-0002', { confirm: true }).code, 'MISSING', '删不存在的编号给 MISSING');
eq(M.remove(rst, 'city-02/p-0002', { confirm: true }).ok, true, 'MISSING 按幂等成功');
eq(M.remove(rst, 'city-02/p-0001', { confirm: true }).code, 'DELETED', '确认后删除成功');
eq(rst.has('city-02/p-0001'), false, '删除后文件没了');
eq(M.remove(null, 'city-02/p-0001', { confirm: true }).code, 'E_STORE', '缺仓库删除给 E_STORE');

/* ── 组 5：绑定 / 自检 / 文案 / 接线 / 契约 ──────── */
const mine = M.createMine({ store: store, version: V, flow: flow, locks: locks });
eq(mine.list({}).total, 3, 'createMine 绑仓库后可列表');
eq(mine.statusOf('city-01/p-0002'), 'live', 'createMine 绑流转表');
eq(mine.rows({ status: 'live' }).length, 1, 'createMine 行查询走同一筛选');
eq(mine.versionOf(p1).hash, V.hash(p1).hash, 'createMine 绑版本模块');
eq(mine.readAll().total, 3, 'createMine 可读仓库');
eq(mine.save(plot('city-03/p-0001', '阿澄')).code, 'SAVED', 'createMine 保存走 commit');
eq(M.createMine({}).list({}).code, 'E_STORE', '空绑定给 E_STORE 不抛异常');

eq(M.validate([]).ok, true, '空清单通过自检');
eq(M.validate([p1, p2]).ok, true, '正常清单通过自检');
eq(M.validate('x').issues[0].code, 'M101', '非数组 → M101');
ok(M.validate([{ id: 'bad' }, p1]).issues.some((x) => x.code === 'M102'), '坏记录 → M102');
ok(M.validate([p1, p1]).issues.some((x) => x.code === 'M103'), '重号 → M103');

eq(M.format({ id: 'city-01/p-0001', author: '阿澄', status: 'draft', revision: 2 }),
  '地块 city-01/p-0001 · 阿澄 · 草稿 · 修订 2', '单行文案');
eq(M.format({ id: 'city-01/p-0001', no: 'A12' }), '门牌 A12', '有门牌只显示门牌');
eq(M.format({}), '未命名', '空行文案');

/* 页面接线 */
const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-mine.js');
ok(tag > 0, '页面加载 plot-mine.js');
ok(tag > html.indexOf('js/plot-store.js'), '我的地块在存储层之后加载');
ok(tag > html.indexOf('js/plot-discover.js'), '我的地块在发现页之后加载');
ok(tag < html.indexOf('js/edit.js'), '我的地块先于 edit.js 加载');
ok(tag < html.indexOf('js/ui.js'), '我的地块先于 ui.js 加载');
ok(html.includes('data-tab="mine"'), '左栏有我的 tab');
ok(html.includes('data-page="mine"'), '存在我的地块面板');
for (const id of ['mineSummary', 'mineStatus', 'mineSort', 'mineList', 'btnMineSave', 'btnMineRefresh']) {
  ok(html.includes('id="' + id + '"'), '页面含 #' + id);
}

const uiSrc = readText('demo/js/ui.js');
for (const name of ['UI.mineSvc', 'UI.mineModel', 'UI.renderMine', 'UI.saveMine', 'UI.openMine', 'UI.removeMine']) {
  ok(uiSrc.includes(name), 'UI 有我的地块入口 ' + name);
}
ok(uiSrc.includes('plotMine'), 'UI 调用 plotMine 模块');
ok(uiSrc.includes("if (name === 'mine') UI.renderMine();"), '切到我的 tab 自动重绘');
ok(uiSrc.includes('UI.renderMine();'), '首屏初始化重绘我的地块');

const css = readText('demo/css/app.css');
for (const hook of ['.mine-summary', '.mine-list', '.mine-row', '.mine-tag', '.mine-del', '.mine-empty']) {
  ok(css.includes(hook), '样式含我的地块钩子 ' + hook);
}

/* 契约：既有字段零删除、零收紧 */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
eq(schema.properties.doorplate.properties.likes.minimum, 0, '既有 doorplate.likes 保留');
eq(schema.properties.doorplate.additionalProperties, false, '门牌仍拒绝未知字段');
ok(!schema.required.includes('doorplate'), 'doorplate 仍是可选字段');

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

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
