#!/usr/bin/env node
/**
 * M16 订单板 UI 单测（L1 unit）
 * 直接加载演示层同一份 plot-order-board.js，验证：
 *   - 缺口列表：默认赏格降序、状态 / 类型 / 我的 / 关键词 / 赏格区间筛选、四种排序、分页
 *   - 读侧归一：坏单丢弃、同号只留第一张
 *   - 赏格汇总：待领 / 在办 / 已付分开算；筛选摘要人话
 *   - 一键领单：只领待领、去空白认领人、按类型 / 赏格收窄、时间可注入、空板不误领
 *   - 自检 B100..B103 / 页面接线 / 契约字段未删除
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

const B = require(path.join(DIR, 'plot-order-board.js'));
const PO = require(path.join(DIR, 'plot-orders.js'));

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

const O = (n, kind, target, reward, status, claimedBy, createdAt) => ({
  id: 'o-' + String(n).padStart(4, '0'),
  kind: kind,
  target: target,
  reward: reward,
  status: status || 'open',
  createdAt: createdAt || 0,
  claimedBy: claimedBy || '',
  claimedAt: claimedBy ? 100 : 0,
  paidAt: status === 'done' ? 200 : 0
});

const orders = [
  O(1, 'deadend', 'city-01/p-0001', 240, 'open', '', 1000),
  O(2, 'vacant', 'city-01/p-0002', 120, 'open', '', 2000),
  O(3, 'deadend', 'city-01/p-0003', 280, 'claimed', '阿明', 3000),
  O(4, 'vacant', 'city-01/p-0004', 160, 'done', '阿澄', 4000),
  O(5, 'deadend', 'city-01/p-0005', 200, 'closed', '', 5000)
];

/* ── 组 1：缺口列表与筛选 ─────────────────────── */
const g = B.gapList(orders, { player: '阿明' });
eq(g.ok, true, '缺口列表返回 ok');
eq(g.code, 'GAPS', '缺口列表返回 GAPS');
eq(g.total, 5, '默认纳入全部订单');
eq(g.shown, 5, '默认一页全部显示');
eq(g.hasMore, false, '全部显示时没有下一页');
eq(g.rows.map((r) => r.id).join(','), 'o-0003,o-0001,o-0005,o-0004,o-0002', '默认赏格降序');
eq(g.reward, 1000, '本页赏格合计');
eq(g.totalReward, 1000, '筛选集赏格合计');
eq(g.filters.status, 'all', '默认状态为全部');
eq(g.filters.sort, 'reward', '默认排序为赏格优先');
eq(g.filters.limit, 10, '默认一页 10 行');
eq(g.filters.offset, 0, '默认偏移为 0');
eq(g.rows[0].target, 'city-01/p-0003', '行模型带目标地块');
eq(g.rows[0].kindLabel, '断头路', '行模型带类型中文');
eq(g.rows[0].mine, true, '自己领的单 mine=true');
eq(g.rows[0].action.code, 'deliver', '自己的在办单主动作为交付');
eq(g.rows[0].action.label, '交付', '交付按钮文案');
eq(g.rows[1].action.code, 'claim', '待领单主动作为领取');
eq(g.rows[1].action.enabled, true, '待领可点');
eq(g.rows[2].action.code, 'closed', '关单不可点');
eq(g.rows[2].action.enabled, false, '关单按钮禁用');
eq(g.rows[3].status, 'done', '已付单状态');
eq(g.rows[3].action.code, 'paid', '已付单主动作为已付');
eq(g.rows[3].mine, false, '别人的单 mine=false');
eq(g.summary.total, 5, '缺口结果附带全表汇总');

const openOnly = B.gapList(orders, { status: 'open' });
eq(openOnly.total, 2, '状态筛选：待领 2 张');
eq(openOnly.rows.map((r) => r.id).join(','), 'o-0001,o-0002', '待领按赏格降序');

const vacant = B.gapList(orders, { kind: 'vacant' });
eq(vacant.total, 2, '类型筛选：空地 2 张');
eq(vacant.rows[0].id, 'o-0004', '空地先出赏格高的');
eq(vacant.rows[1].id, 'o-0002', '空地次高在后');

const mine = B.gapList(orders, { status: 'mine', player: '阿明' });
eq(mine.total, 1, '我的筛选：只有自己认领的');
eq(mine.rows[0].id, 'o-0003', '我的订单编号');
eq(B.gapList(orders, { status: 'mine' }).total, 0, '没有作者时「我的」为空');

eq(B.gapList(orders, { q: 'p-0004' }).rows.map((r) => r.id).join(','), 'o-0004', '关键词命中地块号');
eq(B.gapList(orders, { q: '断头' }).total, 3, '关键词命中类型中文');
eq(B.gapList(orders, { q: '断头' }).rows[0].id, 'o-0003', '类型命中后仍按赏格排序');
eq(B.gapList(orders, { q: '阿澄' }).rows[0].id, 'o-0004', '关键词命中认领人');

const range = B.gapList(orders, { minReward: 150, maxReward: 250 });
eq(range.total, 3, '赏格区间筛选');
eq(range.rows.map((r) => r.id).join(','), 'o-0001,o-0005,o-0004', '区间内按赏格降序');
const reversed = B.gapList(orders, { minReward: 250, maxReward: 150 });
eq(reversed.filters.minReward, 150, '赏格区间写反自动交换下限');
eq(reversed.filters.maxReward, 250, '赏格区间写反自动交换上限');
eq(reversed.total, 3, '写反区间结果一致');

const page1 = B.gapList(orders, { limit: 2 });
eq(page1.shown, 2, 'limit 截断一页');
eq(page1.rows.map((r) => r.id).join(','), 'o-0003,o-0001', 'limit=2 取前两张');
eq(page1.hasMore, true, '还有更多');
eq(page1.reward, 520, '本页赏格只算当页');
const page2 = B.gapList(orders, { limit: 2, offset: 4 });
eq(page2.shown, 1, 'offset 跳过前四张');
eq(page2.rows[0].id, 'o-0002', 'offset 后最后一张');
eq(page2.hasMore, false, '越界后没有下一页');

const invalid = B.gapList(orders, {
  status: 'bogus', kind: 'nope', sort: 'nope', minReward: -5, limit: -1, offset: -1
});
eq(invalid.total, 5, '非法筛选回默认（全表）');
eq(invalid.filters.status, 'all', '非法状态回 all');
eq(invalid.filters.kind, 'all', '非法类型回 all');
eq(invalid.filters.sort, 'reward', '非法排序回赏格优先');
eq(invalid.filters.minReward, null, '负赏格下限丢弃');
eq(invalid.filters.limit, 10, '负 limit 回默认');
eq(invalid.filters.offset, 0, '负 offset 回默认');

eq(B.gapList(orders, { sort: 'id' }).rows.map((r) => r.id).join(','),
  'o-0001,o-0002,o-0003,o-0004,o-0005', '编号升序');
eq(B.gapList(orders, { sort: 'newest' }).rows.map((r) => r.id).join(','),
  'o-0005,o-0004,o-0003,o-0002,o-0001', '最新优先（同刻编号倒序）');
eq(B.gapList(orders, { sort: 'kind' }).rows.map((r) => r.id).join(','),
  'o-0003,o-0001,o-0005,o-0004,o-0002', '按类型后再比赏格');

const dirty = B.gapList([orders[0], { id: 'bad' }, Object.assign({}, orders[0], { reward: 999 })]);
eq(dirty.total, 1, '坏单丢弃、同号只留第一张');
eq(dirty.rows[0].reward, 240, '同号保留第一张的赏格');
eq(B.gapList(null).total, 0, '空输入不报错');
eq(B.gapList(null).rows.length, 0, '空输入没有行');
eq(B.rows(orders, { limit: 2 }).length, 2, 'rows() 只返回一页行');

/* ── 组 2：赏格汇总、筛选摘要与自检 ───────────── */
const s = B.summary(orders, { player: '阿明' });
eq(s.total, 5, '汇总：订单总数');
eq(s.open, 2, '汇总：待领');
eq(s.claimed, 1, '汇总：在办');
eq(s.done, 1, '汇总：已付');
eq(s.closed, 1, '汇总：关单');
eq(s.gaps, 3, '汇总：缺口 = 待领 + 在办');
eq(s.mine, 1, '汇总：我的订单');
eq(s.byKind.deadend, 3, '汇总：断头路');
eq(s.byKind.vacant, 2, '汇总：空地');
eq(s.rewards.open, 360, '汇总：待领赏格池');
eq(s.rewards.claimed, 280, '汇总：在办赏格');
eq(s.rewards.paid, 160, '汇总：已付赏格');
eq(s.topReward, 280, '汇总：最高赏格');

const empty = B.summary([]);
eq(empty.total, 0, '空表汇总总数 0');
eq(empty.gaps, 0, '空表没有缺口');
eq(empty.topReward, 0, '空表最高赏 0');
eq(empty.rewards.open, 0, '空表待领赏格 0');

eq(B.filterText({}), '全部状态 · 赏格优先', '默认筛选摘要');
const ft = B.filterText({ status: 'open', kind: 'deadend', sort: 'id' });
ok(ft.includes('待领'), '筛选摘要含状态');
ok(ft.includes('断头路'), '筛选摘要含类型');
ok(ft.includes('编号升序'), '筛选摘要含排序');
const fq = B.filterText({ q: '阿明', minReward: 100 });
ok(fq.includes('关键词 阿明'), '筛选摘要含关键词');
ok(fq.includes('赏 100'), '筛选摘要含赏格下限');
ok(fq.includes('不限'), '筛选摘要含赏格上限不限');

eq(B.validate(orders).ok, true, '正常订单表通过自检');
eq(B.validate([]).ok, true, '空订单表不报错');
ok(B.validate('x').issues.some((x) => x.code === 'B100'), '非表 → B100');
ok(B.validate([orders[0], orders[1], orders[1]]).issues.some((x) => x.code === 'B101'), '重号 → B101');
ok(B.validate([{
  id: 'o-0009', kind: 'vacant', target: 'city-01/p-0009', reward: 10,
  status: 'open', claimedBy: '阿明'
}]).issues.some((x) => x.code === 'B102'), '待领带认领人 → B102');
ok(B.validate([{
  id: 'o-0009', kind: 'vacant', target: 'city-01/p-0009', reward: 10,
  status: 'claimed', claimedBy: ''
}]).issues.some((x) => x.code === 'B103'), '在办无认领人 → B103');

/* ── 组 3：一键领单 ───────────────────────────── */
const board = PO.createBoard({ orders: [orders[0], orders[1]] });
const c1 = B.claimNext(board, ' 阿明 ');
eq(c1.ok, true, '一键领单成功');
eq(c1.code, 'CLAIMED', '一键领单返回 CLAIMED');
eq(c1.id, 'o-0001', '默认领赏格最高的一张');
eq(c1.order.target, 'city-01/p-0001', '返回订单带目标地块');
eq(board.get('o-0001').status, 'claimed', '订单一键转在办');
eq(board.get('o-0001').claimedBy, '阿明', '认领人去空白后落账');
const c2 = B.claimNext(board, '阿明');
eq(c2.id, 'o-0002', '再领下一张待领');
eq(B.claimNext(board, '阿明').code, 'E_EMPTY', '待领领完给 E_EMPTY');

const boardKind = PO.createBoard({ orders: [orders[0], orders[1]] });
eq(B.claimNext(boardKind, '阿澄', { kind: 'vacant' }).id, 'o-0002', '按类型一键领单');

const boardMin = PO.createBoard({ orders: [orders[0], orders[1]] });
eq(B.claimNext(boardMin, '阿澄', { minReward: 200 }).id, 'o-0001', '按赏格收窄一键领单');

const boardNone = PO.createBoard({ orders: [orders[0], orders[1]] });
const none = B.claimNext(boardNone, '阿澄', { minReward: 999 });
eq(none.code, 'E_EMPTY', '赏格收窄后无货给 E_EMPTY');
eq(boardNone.stats().claimed, 0, '无货时不会误领别的单');

eq(B.claimNext(board, '').code, 'E_PLAYER', '空认领人拒绝');
eq(B.claimNext(null, '阿明').code, 'E_BOARD', '缺订单板拒绝');
eq(B.claimNext([], '阿明').code, 'E_BOARD', '数组不是订单板');

const boardNow = PO.createBoard({ orders: [orders[0], orders[1]] });
B.claimNext(boardNow, '阿明', { now: 1234 });
eq(boardNow.get('o-0001').claimedAt, 1234, '领单时间可注入');

/* ── 组 4：页面接线与契约 ─────────────────────── */
const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-order-board.js');
ok(tag > 0, '页面加载 plot-order-board.js');
ok(tag > html.indexOf('js/plot-orders.js'), '订单板 UI 在订单数据层之后加载');
ok(tag < html.indexOf('js/ui.js'), '订单板 UI 先于 ui.js 加载');
for (const id of ['orderFilters', 'orderKind', 'orderSort', 'orderGaps']) {
  ok(html.includes('id="' + id + '"'), '页面含订单筛选元素 #' + id);
}
ok(html.includes('一键领单'), '页面按钮文案为一键领单');
ok(html.includes('data-order-status="mine"'), '页面含「我的」筛选 chip');

const uiSrc = readText('demo/js/ui.js');
for (const name of ['UI.orderFilters', 'UI.orderBoardModel', 'UI.syncOrderFilters', 'UI.setOrderFilter']) {
  ok(uiSrc.includes(name), 'UI 有订单板入口 ' + name);
}
ok(uiSrc.includes('plotOrderBoard'), 'UI 调用 plotOrderBoard 模块');
ok(uiSrc.includes('gapList('), 'UI 渲染走 gapList');
ok(uiSrc.includes('claimNext('), 'UI 一键领单走 claimNext');

const css = readText('demo/css/app.css');
for (const hook of ['.order-filters', '.order-chip', '.order-gaps', '.order-row.mine',
  '.order-act.primary', '.order-more']) {
  ok(css.includes(hook), '样式含订单板钩子 ' + hook);
}

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
eq(schema.properties.doorplate.properties.book.maxItems, 50, '既有留言上限保留');
eq(schema.properties.doorplate.properties.book.items.required.length, 4, '既有留言必填项保留');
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
