#!/usr/bin/env node
/**
 * M20 端到端走查单测（L1 unit）
 * 直接加载演示层同一份 plot-e2e.js，串真实模块跑「建地 → 进屋 → 领单 → 门牌 → 年轮」：
 *   - 全链路：六步全绿、订单结案拿赏、门牌访客/留言、年轮三笔、回读一致
 *   - 失败路径：空内容交付红 / 依赖缺失红 / 地块号非法红 / 订单目标不匹配红
 *   - 确定性：同参两跑字节一致、同库重跑可收敛、年轮同 op 幂等
 *   - 契约与接线：schema/registry 字段不删、index.html 加载顺序、模块零依赖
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

const E2E = require(path.join(DIR, 'plot-e2e.js'));
const STORE = require(path.join(DIR, 'plot-store.js'));
const ORDERS = require(path.join(DIR, 'plot-orders.js'));
const HISTORY = require(path.join(DIR, 'plot-history.js'));
const DOORPLATE = require(path.join(DIR, 'plot-doorplate.js'));

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const readText = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

const NOW = 1764000000000;
const PLAYER = '阿澄';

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

function deps(store) {
  return {
    store: store,
    orders: ORDERS,
    history: HISTORY,
    doorplate: DOORPLATE
  };
}

function walk(store, extra = {}) {
  return E2E.run(Object.assign(deps(store), {
    now: NOW,
    player: PLAYER,
    plotId: 'city-01/p-0001',
    message: '走查留言：一路留痕。'
  }, extra));
}

/* ── 组 1：全链路走通 ─────────────────────────── */
const store1 = STORE.createMemoryStore({ now: () => NOW });
const r1 = walk(store1);

ok(r1.ok, '全链路 ok');
eq(r1.verdict, 'PASS', '全链路 verdict=PASS');
eq(r1.code, 'PASS', '全链路 code=PASS');
eq(r1.steps.length, 6, '走查六步齐全');
eq(r1.steps.map((s) => s.id).join(','), 'create,room,claim,doorplate,history,verify', '步骤顺序=建地/进屋/领单/门牌/年轮/回查');
ok(r1.steps.every((s) => s.ok), '六步全绿');
eq(r1.steps[0].code, 'SAVED', '建地落盘=SAVED');
eq(r1.steps[1].code, 'UPDATED', '进屋落盘=UPDATED');
eq(r1.steps[2].code, 'PAID', '领单交付=PAID');
eq(r1.steps[3].code, 'ADDED', '门牌留言=ADDED');
eq(r1.steps[4].code, 'OK', '年轮回看=OK');
eq(r1.steps[5].code, 'PASS', '回查=PASS');
eq(r1.steps[0].label, '建地', '步骤中文标签');
eq(r1.plotId, 'city-01/p-0001', '走查地块号');
eq(r1.roomId, 'l0', '走查小屋号');

eq(r1.order.status, 'done', '订单已结案');
eq(r1.order.target, 'city-01/p-0001', '订单目标=走查地块');
eq(r1.order.claimedBy, PLAYER, '订单认领人');
eq(r1.order.reward, 240, '赏格 240');
eq(r1.order.paidAt, NOW + 3, '赏格落账时间');

eq(r1.doorplate.no, '0001', '门牌号取地块后四位');
eq(r1.doorplate.visits, 1, '访客计数 1');
eq(r1.doorplate.messages, 1, '留言 1 条');
eq(r1.doorplate.author, PLAYER, '门牌作者');
eq(r1.history.length, 3, '年轮 3 笔');
eq(r1.history.map((e) => e.action).join(','), 'create,place,edit', '年轮动作顺序');
eq(r1.history.map((e) => e.at).join(','), `${NOW},${NOW + 1},${NOW + 5}`, '年轮时间单调');
ok(r1.history.every((e) => e.author === PLAYER), '年轮作者一致');

eq(r1.summary.steps, 6, '摘要步数');
eq(r1.summary.passed, 6, '摘要通过数');
eq(r1.summary.failed, 0, '摘要失败数');
eq(r1.summary.orderId, 'o-0001', '摘要订单号');
eq(r1.summary.reward, 240, '摘要赏格');
eq(r1.summary.visits, 1, '摘要访客');
eq(r1.summary.messages, 1, '摘要留言');
eq(r1.summary.history, 3, '摘要年轮');
eq(r1.summary.actions.join(','), 'create,place,edit', '摘要动作');

const back1 = store1.load('city-01/p-0001');
ok(back1.ok, '回读地块成功');
eq(back1.code, 'OK', '回读 code=OK');
ok(back1.plot.content.length >= 3, '回读内容 ≥3 件');
ok(!!back1.plot.rooms && !!back1.plot.rooms.l0, '回读小屋存在');
eq(back1.plot.rooms.l0.doors[0].to, 'city-01/p-0001#l0', '小屋门回本地块');
eq(back1.plot.doorplate.no, '0001', '回读门牌号');
eq(back1.plot.doorplate.visits, 1, '回读访客');
eq(back1.plot.doorplate.book.length, 1, '回读留言');
eq(HISTORY.read(back1.plot).length, 3, '回读年轮三笔');
const persisted = STORE.stableStringify(back1.plot);
ok(persisted === STORE.stableStringify(r1.plot), '回读地块与走查结果逐字节一致');
ok(E2E.format(r1).startsWith('PASS'), '一行结论以 PASS 开头');
ok(E2E.format(r1).includes('年轮 3'), '一行结论带年轮笔数');

/* ── 组 2：失败路径 ───────────────────────────── */
const emptyRun = walk(STORE.createMemoryStore(), { furnish: false });
eq(emptyRun.ok, false, '空内容走查失败');
eq(emptyRun.verdict, 'FAIL', '空内容 verdict=FAIL');
eq(emptyRun.steps.length, 3, '空内容在建地/进屋后停在领单');
eq(emptyRun.steps[2].id, 'claim', '空内容停在领单步');
eq(emptyRun.steps[2].ok, false, '领单步标红');
eq(emptyRun.steps[2].code, 'E_EMPTY', '交付空内容=E_EMPTY');
eq(emptyRun.issues[0].code, 'E_EMPTY', '问题清单带 E_EMPTY');
eq(emptyRun.summary.failed, 1, '摘要失败 1');
ok(E2E.format(emptyRun).startsWith('FAIL'), '失败结论以 FAIL 开头');

const noOrders = walk(STORE.createMemoryStore(), { orders: {} });
eq(noOrders.ok, false, '缺依赖走查失败');
eq(noOrders.code, 'E_DEP', '缺依赖=E_DEP');
ok(noOrders.missing.indexOf('orders.openOrders') >= 0, '问题清单点名缺失方法');
eq(noOrders.steps.length, 0, '缺依赖不进入任何步骤');

const badId = walk(STORE.createMemoryStore(), { plotId: 'not-a-plot' });
eq(badId.ok, false, '非法地块号失败');
eq(badId.steps.length, 1, '非法地块号停在建地步');
eq(badId.steps[0].code, 'E_ID', '非法地块号=E_ID');

const mismatch = walk(STORE.createMemoryStore(), {
  order: {
    id: 'o-0007',
    kind: 'vacant',
    target: 'city-01/p-0002',
    reward: 120,
    status: 'open',
    createdAt: 0,
    claimedBy: null,
    claimedAt: 0,
    paidAt: 0
  }
});
eq(mismatch.ok, false, '订单目标不匹配失败');
eq(mismatch.steps[2].code, 'E_TARGET', '目标不匹配=E_TARGET');
eq(mismatch.order.target, 'city-01/p-0002', '失败时保留订单原目标');

/* ── 组 3：确定性与幂等 ───────────────────────── */
const a = walk(STORE.createMemoryStore());
const b = walk(STORE.createMemoryStore());
ok(a.ok && b.ok, '同参两跑都通过');
eq(JSON.stringify(a.plot), JSON.stringify(b.plot), '同参两跑地块逐字节一致');
eq(JSON.stringify(a.steps), JSON.stringify(b.steps), '同参两跑步骤逐字节一致');
eq(E2E.format(a), E2E.format(b), '同参两跑结论一致');

const store3 = STORE.createMemoryStore();
const first = walk(store3);
const second = walk(store3);
ok(first.ok && second.ok, '同库重跑都通过');
eq(JSON.stringify(first.plot), JSON.stringify(second.plot), '同库重跑结果收敛');
eq(store3.load('city-01/p-0001').plot.doorplate.visits, 1, '重跑不累加访客');

const replayPlot = JSON.parse(JSON.stringify(first.plot));
const replay = HISTORY.record(replayPlot, {
  author: PLAYER,
  at: NOW + 99,
  action: 'create',
  op: 'e2e-create',
  note: '重复落笔'
});
eq(replay.code, 'REPLAY', '同 op 重放=REPLAY');
eq(replayPlot.history.length, 3, '重放不新增年轮');
eq(replayPlot.history[2].at, NOW + 5, '重放不改已有笔迹');

eq(E2E.VERSION, 1, '模块版本 1');
eq(E2E.SCHEMA, 'flux.walkthrough/1', '走查 schema 固定');
eq(E2E.STEPS.join(','), 'create,room,claim,doorplate,history,verify', '导出步骤表');
eq(E2E.makeRoom('r1', 'city-01/p-0009').doors[0].to, 'city-01/p-0009#r1', 'makeRoom 门回地块');
eq(E2E.makePlot({ id: 'city-01/p-0009' }).content.length, 0, 'makePlot 空白起步');

/* ── 组 4：契约与页面接线 ─────────────────────── */
const html = readText('demo/index.html');
const atMine = html.indexOf('js/plot-mine.js');
const atE2E = html.indexOf('js/plot-e2e.js');
const atEdit = html.indexOf('js/edit.js');
ok(atE2E > 0, 'index.html 加载 plot-e2e.js');
ok(atE2E > atMine, 'plot-e2e.js 在我页之后加载');
ok(atE2E < atEdit, 'plot-e2e.js 在 edit.js 之前加载');

const src = readText('demo/js/plot-e2e.js');
ok(!/\brequire\s*\(/.test(src), '走查模块零 require 依赖');
ok(src.includes('root.UGC.plotE2E = api'), '模块挂 UGC.plotE2E');
ok(src.includes('不碰 DOM、不读文件'), '模块自述零副作用');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
eq(schema.properties.size.properties.w.const, 64, '地块尺寸契约保留');
ok(!schema.required.includes('rooms'), 'rooms 仍是可选字段');
ok(!schema.required.includes('history'), 'history 仍是可选字段');
ok(!schema.required.includes('doorplate'), 'doorplate 仍是可选字段');
eq(schema.properties.rooms.additionalProperties.properties.items.maxItems, 100, '房间家具上限保留');
eq(schema.properties.history.maxItems, 200, '年轮上限保留');
eq(schema.properties.doorplate.properties.book.maxItems, 50, '留言上限保留');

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
const regIds = new Set((REG.assets || []).map((a2) => a2.id));
const lostIds = (BASELINE.assetIds || []).filter((id) => !regIds.has(id));
eq(lostIds.length, 0, '资产注册表 id 未删除');

/* ── 汇总 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
