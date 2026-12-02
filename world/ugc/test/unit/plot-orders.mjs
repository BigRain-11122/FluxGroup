#!/usr/bin/env node
/**
 * M12 订单板单测（L1 unit）
 * 直接加载演示层同一份 plot-orders.js，验证：
 *   - 断头路 / 空地分类与确定性扫描
 *   - 自动开单（订单号、赏格、按目标去重、容量与幂等）
 *   - 领单 / 同人重领 / 被抢 / 放弃
 *   - 交付闭环（编号、内容、认领人）与赏格结算
 *   - 订单板服务 + 真实 32×32 瓦片 + schema / 契约 / 页面接线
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

const O = require(path.join(DIR, 'plot-orders.js'));
const T = require(path.join(DIR, 'world-tiles.js'));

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

const E = (n, e, s, w) => ({
  n: [{ kind: n }], e: [{ kind: e }], s: [{ kind: s }], w: [{ kind: w }]
});

const tVacant = {
  id: 'city-01/p-0001', density: 0, blocks: [],
  edges: E('road', 'road', 'open', 'road')
};
const tDeadBoth = {
  id: 'city-01/p-0033', density: 0, blocks: [],
  edges: E('wall', 'wall', 'road', 'open')
};
const tDeadOnly = {
  id: 'city-01/p-0005', density: 0.5, blocks: [{ x: 1, z: 1, w: 4, d: 4, h: 8 }],
  edges: E('wall', 'wall', 'open', 'open')
};
const tNone = {
  id: 'city-01/p-0002', density: 0.5, blocks: [{ x: 1, z: 1, w: 4, d: 4, h: 8 }],
  edges: E('road', 'road', 'open', 'open')
};

/* ── 组 1：分类与扫描 ───────────────────────────── */
const c1 = O.classify(tDeadBoth);
eq(c1.ok, true, '断头路 + 空地分类成功');
eq(c1.kind, 'deadend', '两类都命中时按断头路开单');
ok(c1.deadEnd && c1.vacant, '断头路与空地标记同时为真');
eq(c1.roads, 1, '断头路只有 1 条 road 边');
eq(c1.walls, 2, '断头路至少 2 条 wall 边');
eq(c1.reasons.join(','), 'deadend,vacant', '原因按断头路优先');

const c2 = O.classify(tVacant);
eq(c2.kind, 'vacant', '无体块 → 空地');
eq(c2.deadEnd, false, '三条 road 边不算断头路');

const c3 = O.classify(tDeadOnly);
eq(c3.kind, 'deadend', '有体块但路走到头也算断头路');
eq(c3.vacant, false, '有体块不是空地');

const c4 = O.classify(tNone);
eq(c4.kind, null, '普通地块不开单');
eq(c4.code, 'NONE', '普通地块返回 NONE');

eq(O.classify(null).code, 'E_TILE', '非对象瓦片返回 E_TILE');
eq(O.classify({ blocks: [], edges: { n: 'road', e: 'wall', s: 'wall', w: 'wall' } }).kind, 'deadend',
  '边数据允许字符串写法');
eq(O.classify({ blocks: 'oops', edges: {} }).kind, 'vacant', '坏 blocks 按空地读');

const map2 = {
  '0,0': tVacant,
  '1,0': tNone,
  '0,1': tDeadBoth,
  '1,1': null
};
const provider2 = (i, j) => map2[i + ',' + j] || null;

const s2 = O.scan(provider2, { grid: 2 });
eq(s2.ok, true, '扫描成功');
eq(s2.code, 'SCANNED', '扫描结果码');
eq(s2.grid, 2, '扫描网格回显');
eq(s2.total, 2, '两块候选地');
eq(s2.candidates.length, 2, '候选未截断');
eq(s2.candidates[0].id, 'city-01/p-0001', '默认按地块号升序');
eq(s2.candidates[1].id, 'city-01/p-0033', '第二块候选');
eq(s2.candidates[0].reward, 120, '空地基础赏 120');
eq(s2.candidates[1].reward, 200, '断头路基础赏 200');

const sLimit = O.scan(provider2, { grid: 2, limit: 1 });
eq(sLimit.total, 2, 'total 保留全部候选数');
eq(sLimit.candidates.length, 1, 'limit 截断候选');

const sNear = O.scan(provider2, { grid: 2, center: { i: 0, j: 1 } });
eq(sNear.candidates[0].id, 'city-01/p-0033', 'center 就近优先');

const sFail = O.scan(null);
eq(sFail.code, 'E_PROVIDER', '缺 provider 返回 E_PROVIDER');
eq(sFail.total, 0, '缺 provider 时没有候选');

const sThrow = O.scan(function () { throw new Error('boom'); }, { grid: 2 });
eq(sThrow.ok, true, 'provider 抛错按空块跳过');
eq(sThrow.total, 0, 'provider 抛错不产生候选');

const sId = O.scan((i, j) => (i === 2 && j === 1 ? { blocks: [], edges: {} } : null), { grid: 4 });
eq(sId.candidates[0].id, 'city-01/p-0007', '缺 id 时按行列回算地块号');

const dup = O.scan(() => tVacant, { grid: 2 });
eq(dup.total, 1, '同编号只保留一块（按 target 去重）');

/* ── 组 2：自动开单 ─────────────────────────────── */
const cand = s2.candidates;
const op = O.openOrders(cand, { now: 1000, maxOpen: 2 });
eq(op.ok, true, '自动开单成功');
eq(op.code, 'OPENED', '开出新单');
eq(op.opened.length, 2, '开出 2 单');
eq(op.orders.length, 2, '订单表 2 单');
eq(op.orders[0].id, 'o-0001', '首单号 o-0001');
eq(op.orders[0].status, 'open', '新单待领');
eq(op.orders[0].target, 'city-01/p-0001', '首单目标地块');
eq(op.orders[0].reward, 120, '首单赏格来自候选');
eq(op.orders[0].createdAt, 1000, '开单时间可注入');
eq(op.orders[0].claimedBy, null, '新单无认领人');
eq(op.orders[1].id, 'o-0002', '第二单号递增');
eq(op.orders[1].target, 'city-01/p-0033', '第二单目标地块');
ok(op.orders !== cand, '订单表是新数组');

const again = O.openOrders(cand, { existing: op.orders, now: 2000 });
eq(again.opened.length, 0, '同目标不重复开单');
eq(again.code, 'NOTHING', '无新单返回 NOTHING');
eq(again.orders.length, 2, '订单表不膨胀');
eq(again.orders[0].createdAt, 1000, '既有订单时间不被改写');

const more = O.openOrders([{ id: 'city-01/p-0009', kind: 'vacant', reward: 150 }], {
  existing: op.orders, now: 3000
});
eq(more.opened.length, 1, '新目标补开一单');
eq(more.opened[0].id, 'o-0003', '补单号继续递增');
eq(more.opened[0].reward, 150, '候选赏格原样保留');

const capped = O.openOrders(cand, { maxOpen: 1 });
eq(capped.opened.length, 1, 'maxOpen 限制本批开单数');

const fallback = O.openOrders([{ id: 'city-01/p-0100', kind: 'vacant' }]);
eq(fallback.opened[0].reward, 120, '缺赏格时按类型补基础赏');

eq(O.openOrders(null).code, 'E_CANDIDATES', '缺候选返回 E_CANDIDATES');
eq(O.openOrders([{ id: 'bad', kind: 'vacant' }]).opened.length, 0, '坏目标不开单');
eq(O.openOrders([{ id: 'city-01/p-0001', kind: 'nope' }]).opened.length, 0, '未知类型不开单');

const kept = JSON.parse(JSON.stringify(cand));
O.openOrders(cand, { now: 9 });
eq(cand[0].kind, kept[0].kind, '开单不改候选输入');
eq(cand[0].id, kept[0].id, '开单不改候选编号');

/* ── 组 3：领单 / 放弃 ──────────────────────────── */
const o1 = op.orders[0];
const c = O.claim(o1, '小明', { now: 5 });
eq(c.ok, true, '领单成功');
eq(c.code, 'CLAIMED', '领单结果码');
eq(c.order.status, 'claimed', '领单后状态 claimed');
eq(c.order.claimedBy, '小明', '认领人写入');
eq(c.order.claimedAt, 5, '领单时间可注入');
eq(o1.status, 'open', '领单不改输入订单');
eq(o1.claimedBy, null, '输入订单仍无认领人');

const held = O.claim(c.order, '小明');
eq(held.ok, true, '同人重领幂等');
eq(held.code, 'HELD', '同人重领 = HELD');

const taken = O.claim(c.order, '小红');
eq(taken.ok, false, '他人抢单失败');
eq(taken.code, 'TAKEN', '他人抢单 = TAKEN');

const trimmed = O.claim(o1, '  阿明  ', { now: 1 });
eq(trimmed.order.claimedBy, '阿明', '认领人去空白');

const longName = O.claim(o1, 'x'.repeat(40), { now: 1 });
eq(longName.order.claimedBy.length, O.MAX_PLAYER, '认领人截到上限');

eq(O.claim(o1, '   ').code, 'E_PLAYER', '空认领人 = E_PLAYER');
eq(O.claim(null, '小明').code, 'E_ORDER', '坏订单 = E_ORDER');

const done = Object.assign({}, c.order, { status: 'done' });
eq(O.claim(done, '小红').code, 'CLOSED', '已结案订单不能再领');

const notMine = O.release(c.order, '小红');
eq(notMine.ok, false, '非认领人不能放弃');
eq(notMine.code, 'E_OWNER', '非认领人放弃 = E_OWNER');

const released = O.release(c.order, '小明');
eq(released.ok, true, '认领人可放弃');
eq(released.code, 'RELEASED', '放弃结果码');
eq(released.order.status, 'open', '放弃后回到待领');
eq(released.order.claimedBy, null, '放弃后清空认领人');
eq(released.order.claimedAt, 0, '放弃后清空领单时间');
eq(released.order.reward, 120, '放弃不扣赏格');
eq(c.order.status, 'claimed', '放弃不改输入订单');

eq(O.release(o1, '小明').code, 'E_STATE', '待领订单不能放弃');
eq(O.release(null, '小明').code, 'E_ORDER', '坏订单不能放弃');

/* ── 组 4：交付与赏格 ───────────────────────────── */
const claimed = O.claim(o1, '小明', { now: 10 }).order;
eq(O.deliver(claimed, { by: '小明' }).code, 'E_PROOF', '缺地块证明 = E_PROOF');
eq(O.deliver(claimed, { by: '小明', plot: { id: 'city-01/p-0001', content: [] } }).code,
  'E_EMPTY', '空地块 = E_EMPTY');
eq(O.deliver(claimed, { by: '小明', plot: { id: 'city-01/p-0002', content: [{}] } }).code,
  'E_TARGET', '地块编号不符 = E_TARGET');
eq(O.deliver(claimed, { by: '小红', plot: { id: 'city-01/p-0001', content: [{}] } }).code,
  'E_OWNER', '非认领人交付 = E_OWNER');
eq(O.deliver(o1, { by: '小明', plot: { id: 'city-01/p-0001', content: [{}] } }).code,
  'E_CLAIM', '未领单不能交付');

const paid = O.deliver(claimed, {
  by: '小明', at: 20,
  plot: { id: 'city-01/p-0001', content: [{ kind: 'building', asset: 'res-01' }] }
});
eq(paid.ok, true, '交付成功');
eq(paid.code, 'PAID', '交付结果码');
eq(paid.order.status, 'done', '交付后状态 done');
eq(paid.order.paidAt, 20, '交付时间落账');
eq(paid.reward, 120, '赏格随结果返回');
eq(claimed.status, 'claimed', '交付不改输入订单');
eq(claimed.paidAt, 0, '输入订单不落账');

const byObjects = O.deliver(claimed, {
  by: '小明', at: 21,
  plot: { id: 'city-01/p-0001', objects: [{ id: 'res-01', gx: 1, gz: 1 }] }
});
eq(byObjects.ok, true, 'objects 形态的地块也可交付');

const byOpts = O.deliver(claimed, {
  at: 22, plot: { id: 'city-01/p-0001', content: [{ asset: 'x' }] }
}, { by: '小明' });
eq(byOpts.ok, true, '认领人也可从 opts 取');

const A = Object.assign({}, op.orders[0], { id: 'o-0001', status: 'open', reward: 120 });
const B = Object.assign({}, op.orders[1], { id: 'o-0002', status: 'claimed', claimedBy: '小明', reward: 200 });
const C = Object.assign({}, op.orders[1], {
  id: 'o-0003', target: 'city-01/p-0009', status: 'done', claimedBy: '小红', reward: 150, paidAt: 1
});
const st = O.stats([A, B, C]);
eq(st.total, 3, '统计总数');
eq(st.open, 1, '统计待领');
eq(st.claimed, 1, '统计在办');
eq(st.done, 1, '统计已付');
eq(st.rewards.open, 120, '待领赏格合计');
eq(st.rewards.claimed, 200, '在办赏格合计');
eq(st.rewards.paid, 150, '已付赏格合计');
eq(st.byKind.deadend, 2, '按类型统计断头路');
eq(st.byKind.vacant, 1, '按类型统计空地');

eq(O.list([A, B, C], { status: 'open' }).length, 1, '按状态过滤');
eq(O.list([A, B, C], { status: ['open', 'done'] }).length, 2, '状态数组过滤');
eq(O.list([A, B, C], { kind: 'deadend' }).length, 2, '按类型过滤');
eq(O.list([A, B, C], { player: '小明' }).length, 1, '按认领人过滤');
eq(O.list([A, B, C], { target: 'city-01/p-0009' }).length, 1, '按目标过滤');
eq(O.list([A, B, C], { limit: 2 }).length, 2, 'limit 截断');
eq(O.list([A, B, C])[0].id, 'o-0001', '列表按订单号升序');

ok(O.format(A).includes('空地') && O.format(A).includes('赏 120'), '格式化包含类型与赏格');
ok(O.format(B).includes('@小明'), '格式化包含认领人');
eq(O.format(null), '', '坏订单格式化为空');

const badOrder = { id: 'x', kind: 'x', target: 'x', reward: 0, status: 'x' };
const badCodes = O.validate(badOrder).issues.map((i) => i.code);
ok(badCodes.includes('O101'), '坏订单号 → O101');
ok(badCodes.includes('O102'), '坏类型 → O102');
ok(badCodes.includes('O103'), '坏目标 → O103');
ok(badCodes.includes('O104'), '坏赏格 → O104');
ok(badCodes.includes('O105'), '坏状态 → O105');
ok(O.validate({ id: 'o-0001', kind: 'vacant', target: 'city-01/p-0001', reward: 120, status: 'claimed' })
  .issues.some((i) => i.code === 'O106'), '在办无认领人 → O106');
ok(O.validate({ id: 'o-0001', kind: 'vacant', target: 'city-01/p-0001', reward: 120, status: 'done', claimedBy: 'a', paidAt: 'x' })
  .issues.some((i) => i.code === 'O107'), '已付无 paidAt → O107');
eq(O.validate(A).ok, true, '合法订单自检通过');
eq(O.validate(null).issues[0].code, 'O100', '非对象订单 → O100');

/* ── 组 5：订单板服务 + 真实世界 + 契约 ─────────── */
const map3 = {
  '0,0': tVacant,
  '1,0': tNone,
  '0,1': tDeadBoth
};
const provider3 = (i, j) => map3[i + ',' + j] || null;

const board = O.createBoard({ provider: provider3, orders: [] });
eq(board.stats().total, 0, '新订单板为空');
eq(board.size(), 0, 'size 为 0');

const ref = board.refresh({ now: 100, maxOpen: 2 });
eq(ref.ok, true, '订单板重扫成功');
eq(ref.opened.length, 2, '订单板开出 2 单');
eq(board.stats().total, 2, '订单板累计 2 单');
eq(board.get('o-0001').target, 'city-01/p-0001', 'o-0001 指向空地');

const ref2 = board.refresh({ now: 200, maxOpen: 2 });
eq(ref2.opened.length, 0, '重复重扫不开重复单');
eq(board.stats().total, 2, '订单板不膨胀');

const nxt = board.claimNext('阿明', { now: 1 });
eq(nxt.ok, true, '领下一单成功');
eq(nxt.order.id, 'o-0001', '领到最早待领单');
eq(nxt.order.claimedBy, '阿明', '认领人落账');
eq(board.stats().claimed, 1, '订单板统计在办');

const dlv = board.deliver(nxt.order.id, {
  by: '阿明', at: 2,
  plot: { id: 'city-01/p-0001', content: [{ asset: 'res-01' }] }
});
eq(dlv.ok, true, '订单板交付成功');
eq(dlv.code, 'PAID', '订单板交付 = PAID');
eq(dlv.reward, 120, '订单板赏格');
eq(board.stats().done, 1, '订单板统计已付');
eq(board.stats().rewards.paid, 120, '已付赏格入账');
eq(board.list({ status: 'done' }).length, 1, '订单板按状态查已付');
eq(board.get(nxt.order.id).status, 'done', '订单板查询已结案');

const claim2 = board.claim('o-0002', '阿明', { now: 3 });
eq(claim2.ok, true, '领第二单');
eq(board.release('o-0002', '阿明').order.status, 'open', '放弃第二单回到待领');
eq(board.claim('o-9999', 'x').code, 'E_ORDER', '订单板拒绝不存在的单');
eq(board.get('o-9999'), null, '查询不存在的单返回 null');

const loaded = board.load([]);
eq(loaded.count, 0, 'load 空表');
eq(board.dump().length, 0, 'dump 与 load 一致');
eq(board.claimNext('阿明').code, 'E_EMPTY', '空订单板无单可领');

const noProvider = O.createBoard({});
eq(noProvider.refresh().code, 'E_PROVIDER', '无 provider 重扫报错');
eq(noProvider.setProvider(provider3), true, '可后置 provider');
eq(noProvider.refresh({ maxOpen: 1 }).opened.length, 1, '后置 provider 可开单');

const real = O.scan(T.tileAt, { grid: 32, limit: 1024 });
eq(real.ok, true, '真实 32×32 世界可扫描');
eq(real.grid, 32, '真实世界网格 32');
ok(real.total > 0, '真实世界能扫出断头路 / 空地');
ok(real.candidates.length <= 1024, '候选不超过地块总数');
const realIds = new Set(real.candidates.map((x) => x.id));
eq(realIds.size, real.candidates.length, '真实候选编号不重复');
ok(real.candidates.every((x) => O.PLOT_RE.test(x.id)), '真实候选编号合法');
ok(real.candidates.every((x) => x.kind === 'deadend' || x.kind === 'vacant'), '真实候选类型合法');
ok(real.candidates.every((x) => x.reward > 0), '真实候选赏格为正');

const realOp = O.openOrders(real.candidates, { maxOpen: 5 });
eq(realOp.opened.length, Math.min(5, real.candidates.length), '真实世界可批量开单');
ok(realOp.opened.length >= 3, '真实世界至少有 3 张可开订单');
eq(new Set(realOp.orders.map((x) => x.target)).size, realOp.opened.length, '真实订单目标唯一');
eq(realOp.orders[0].id, 'o-0001', '真实订单号从 o-0001 起');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!!schema.properties.content, 'content 字段仍在');
ok(!!schema.properties.history, 'history 字段仍在');
ok(!!schema.properties.doorplate, 'doorplate 字段仍在');
eq(schema.properties.doorplate.properties.book.maxItems, 50, '门牌留言上限未被收紧');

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

const html = readText('demo/index.html');
const jsTag = html.indexOf('js/plot-orders.js');
ok(jsTag > 0, '页面加载 plot-orders.js');
ok(jsTag < html.indexOf('js/ui.js'), '订单模块先于 ui.js 加载');
ok(jsTag < html.indexOf('js/world.js'), '订单模块先于 world.js 加载');
for (const id of ['orderList', 'orderStats', 'btnOrderScan', 'btnOrderClaim']) {
  ok(html.includes('id="' + id + '"'), '页面含订单板元素 #' + id);
}

const uiSrc = readText('demo/js/ui.js');
for (const fn of ['UI.loadOrders', 'UI.refreshOrders', 'UI.renderOrders', 'UI.claimOrder', 'UI.claimNextOrder', 'UI.deliverOrder']) {
  ok(uiSrc.includes(fn), 'ui.js 含 ' + fn);
}
ok(uiSrc.includes("localStorage.setItem(UI.ordersKey"), '订单表独立落 localStorage');
ok(!readText('demo/js/io.js').includes('orders'), '订单板不写进地块 JSON（io.js 零改动）');

const css = readText('demo/css/app.css');
ok(css.includes('.order-row'), '样式含订单行');
ok(css.includes('.order-act'), '样式含订单动作按钮');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
