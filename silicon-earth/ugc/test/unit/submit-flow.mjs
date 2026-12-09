#!/usr/bin/env node
/**
 * M6 提交与流转单测（L1 unit）
 * 直接加载演示层同一份 demo/js/submit-flow.js，避免测试与浏览器两份逻辑漂移。
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const F = require(path.join(__dirname, '..', '..', 'demo', 'js', 'submit-flow.js'));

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

const PLOT = 'city-01/p-0001';

/* ── 组 1：四态与逐格推进 ────────────────────────── */
eq(F.VERSION, 1, '载荷版本应为 1');
eq(F.STATES.length, 4, '状态应为四态');
eq(F.STATES.join('>'), 'draft>checking>reviewing>live', '状态顺序固定');
eq(F.MAX_HISTORY, 50, '单记录历史上限 50');
eq(F.nextOf('draft'), 'checking', 'draft 的下一态');
eq(F.nextOf('checking'), 'reviewing', 'checking 的下一态');
eq(F.nextOf('reviewing'), 'live', 'reviewing 的下一态');
eq(F.nextOf('live'), null, 'live 是终点');
eq(F.nextOf('bogus'), null, '未知状态没有下一态');
ok(F.isState('draft') && F.isState('live'), 'isState 接受四态');
ok(!F.isState('published') && !F.isState(null), 'isState 拒绝非法值');
eq(F.label('draft'), '草稿', 'draft 标签');
eq(F.label('reviewing'), '审阅中', 'reviewing 标签');

const f = F.createFlow();
eq(f.version, 1, 'createFlow 版本');
eq(f.seq, 0, 'createFlow 空 seq');
eq(Object.keys(f.plots).length, 0, 'createFlow 无地块');
eq(Object.keys(f.ops).length, 0, 'createFlow 无操作');
eq(F.statusOf(f, PLOT), 'draft', '未登记地块默认草稿');
eq(F.statusOf(f, null), null, '非法编号查询为 null');
eq(F.recordOf(f, PLOT), null, '未登记地块无记录');

const r1 = F.submit(f, PLOT, { now: 1000 });
eq(r1.ok, true, 'submit 成功');
eq(r1.code, 'APPLIED', 'submit 落账');
eq(r1.state, 'checking', 'submit 到机检中');
eq(r1.seq, 1, 'submit 序号 1');
eq(F.statusOf(f, PLOT), 'checking', '状态已推进到 checking');

const rec = F.recordOf(f, PLOT);
ok(!!rec, 'submit 建立记录');
eq(rec.history.length, 1, '首次推进一条历史');
eq(rec.history[0].from, 'draft', '历史起点 draft');
eq(rec.history[0].to, 'checking', '历史终点 checking');
eq(rec.history[0].seq, 1, '历史序号 1');
eq(rec.history[0].at, 1000, '历史时间戳');
eq(rec.updatedAt, 1000, '记录时间戳');

const r2 = F.passCheck(f, PLOT, { now: 2000 });
eq(r2.code, 'APPLIED', 'passCheck 落账');
eq(r2.state, 'reviewing', 'passCheck 到审阅中');
eq(f.seq, 2, 'passCheck 序号 2');

const r3 = F.approve(f, PLOT, { now: 3000 });
eq(r3.code, 'APPLIED', 'approve 落账');
eq(r3.state, 'live', 'approve 到已入世');
eq(f.seq, 3, 'approve 序号 3');
eq(F.statusOf(f, PLOT), 'live', '状态已到 live');
eq(rec.history.length, 3, '三次推进三条历史');
eq(rec.history[2].from, 'reviewing', '末条历史起点 reviewing');
eq(rec.history[2].to, 'live', '末条历史终点 live');
eq(rec.history[2].seq, 3, '末条历史序号 3');
eq(rec.updatedAt, 3000, '记录时间戳已更新');

const sum1 = F.summary(f);
eq(sum1.total, 1, '统计总数 1');
eq(sum1.draft, 0, '统计 draft 0');
eq(sum1.checking, 0, '统计 checking 0');
eq(sum1.reviewing, 0, '统计 reviewing 0');
eq(sum1.live, 1, '统计 live 1');
eq(F.queue(f, 'live').length, 1, 'live 队列 1 条');
eq(F.queue(f, 'draft').length, 0, 'draft 队列空');
eq(F.queue(f, 'bogus').length, 0, '未知状态队列空');

const r4 = F.approve(f, PLOT, { now: 4000 });
eq(r4.ok, false, 'live 再 approve 不成功');
eq(r4.code, 'IDEMPOTENT', '重复推进为幂等');
eq(f.seq, 3, '幂等不推进 seq');
eq(rec.updatedAt, 3000, '幂等不改时间戳');
eq(rec.history.length, 3, '幂等不追加历史');

/* ── 组 2：禁跳级、回退与非法输入 ───────────────── */
const g = F.createFlow();
const P2 = 'city-01/p-0002';
eq(F.advance(g, P2, 'live').code, 'E_SKIP', 'draft 直跳 live 被拒');
eq(F.statusOf(g, P2), 'draft', '跳级后仍是草稿');
eq(g.seq, 0, '跳级不推进 seq');
eq(F.recordOf(g, P2), null, '跳级不建记录');
eq(F.advance(g, P2, 'reviewing').code, 'E_SKIP', 'draft 跨到 reviewing 被拒');

F.submit(g, P2, { now: 10 });
eq(F.advance(g, P2, 'live').code, 'E_SKIP', 'checking 直跳 live 被拒');
eq(F.statusOf(g, P2), 'checking', '跳级后仍是机检中');
eq(g.seq, 1, '跳级不推进 seq（第二次）');
eq(F.advance(g, P2, 'draft').code, 'E_BACK', '未打回的退回被拒');

F.passCheck(g, P2, { now: 20 });
eq(F.statusOf(g, P2), 'reviewing', '已进入审阅中');
eq(F.advance(g, P2, 'draft').code, 'E_BACK', '审阅中未打回不能退回');

const rv = F.revise(g, P2, { now: 30, by: 'qa', note: '重做' });
eq(rv.ok, true, 'revise 打回成功');
eq(rv.state, 'draft', 'revise 回到草稿');
eq(F.statusOf(g, P2), 'draft', '状态已回到草稿');
eq(g.seq, 3, 'revise 推进 seq');
const hist2 = F.historyOf(g, P2);
eq(hist2[hist2.length - 1].from, 'reviewing', '打回历史起点');
eq(hist2[hist2.length - 1].to, 'draft', '打回历史终点');
eq(hist2[hist2.length - 1].note, '重做', '打回原因落账');
eq(hist2[hist2.length - 1].by, 'qa', '打回操作人落账');
eq(F.advance(g, P2, 'checking').code, 'APPLIED', '打回后可重新提交');

const g2 = F.createFlow();
const P3 = 'city-01/p-0003';
F.submit(g2, P3);
F.passCheck(g2, P3);
F.approve(g2, P3);
eq(F.advance(g2, P3, 'checking').code, 'E_BACK', 'live 不能回退');
eq(F.revise(g2, P3).code, 'E_BACK', 'live 不能打回');
eq(F.statusOf(g2, P3), 'live', '回退被拒后仍是 live');

const snapshot = JSON.stringify(g);
for (const bad of ['', '   ', null, 123, 'x'.repeat(65)]) {
  eq(F.advance(g, bad, 'checking').code, 'E_ID', '坏编号被拒：' + String(bad));
}
eq(JSON.stringify(g), snapshot, '坏编号零副作用');
eq(F.advance(g, P2, 'published').code, 'E_STATE', '未知目标状态被拒');
eq(F.advance(g, P2, null).code, 'E_STATE', '空目标状态被拒');
eq(F.advance(null, P2, 'reviewing').code, 'E_STATE', '空流转表被拒');
eq(F.advance({}, P2, 'reviewing').code, 'E_STATE', '缺 plots 的流转表被拒');

const cf = F.createFlow();
const c1 = F.canAdvance(cf, 'city-01/p-0004', 'checking');
eq(c1.ok, true, 'canAdvance 放行一格');
eq(c1.code, 'OK', 'canAdvance 合法码');
eq(cf.seq, 0, 'canAdvance 不写 seq');
eq(F.recordOf(cf, 'city-01/p-0004'), null, 'canAdvance 不建记录');
eq(F.canAdvance(cf, 'city-01/p-0004', 'draft').code, 'IDEMPOTENT', 'canAdvance 同态幂等');
eq(F.canAdvance(cf, 'city-01/p-0004', 'live').code, 'E_SKIP', 'canAdvance 识别跳级');
F.submit(cf, 'city-01/p-0004');
eq(F.canAdvance(cf, 'city-01/p-0004', 'draft').code, 'E_BACK', 'canAdvance 识别回退');
eq(F.canAdvance(cf, null, 'reviewing').code, 'E_ID', 'canAdvance 识别坏编号');
eq(F.canAdvance(cf, 'city-01/p-0004', 'x').code, 'E_STATE', 'canAdvance 识别坏状态');

/* ── 组 3：幂等（状态幂等 + opId 重放） ─────────── */
const h = F.createFlow();
const P10 = 'city-01/p-0010';
const a1 = F.advance(h, P10, 'checking', { opId: 'op-1', now: 100 });
eq(a1.code, 'APPLIED', 'opId 首执落账');
eq(h.seq, 1, 'opId 首执序号 1');
const a2 = F.advance(h, P10, 'checking', { opId: 'op-1', now: 200 });
eq(a2.code, 'REPLAY', '同 opId 同目标重放');
eq(a2.state, 'checking', '重放返回首次结果');
eq(a2.seq, 1, '重放返回首次序号');
eq(h.seq, 1, '重放不推进 seq');
eq(F.recordOf(h, P10).updatedAt, 100, '重放不改时间戳');
eq(F.recordOf(h, P10).history.length, 1, '重放不追加历史');

eq(F.advance(h, P10, 'reviewing', { opId: 'op-1' }).code, 'E_OP_CONFLICT', '同 opId 换目标被拒');
eq(F.statusOf(h, P10), 'checking', '冲突后状态不变');
eq(h.seq, 1, '冲突不推进 seq');
eq(F.advance(h, 'city-01/p-0011', 'checking', { opId: 'op-1' }).code, 'E_OP_CONFLICT', '同 opId 换地块被拒');

const noop = F.advance(h, P10, 'checking', { opId: 'op-2' });
eq(noop.code, 'IDEMPOTENT', '同态推进为幂等');
const a5 = F.advance(h, P10, 'reviewing', { opId: 'op-2' });
eq(a5.code, 'APPLIED', '幂等请求未占用 opId');
eq(h.seq, 2, '合法推进序号 2');
const a6 = F.advance(h, P10, 'live', { opId: 'op-3', now: 300 });
eq(a6.code, 'APPLIED', '推进到 live');
eq(h.seq, 3, 'live 序号 3');
const a7 = F.advance(h, P10, 'checking', { opId: 'op-1' });
eq(a7.code, 'REPLAY', 'live 后重放首执操作');
eq(a7.state, 'checking', '重放仍返回首次状态');
eq(F.statusOf(h, P10), 'live', '重放不回退当前状态');
eq(h.seq, 3, '重放不推进 live 后的 seq');

const h2 = F.createFlow();
const P12 = 'city-01/p-0012';
F.submit(h2, P12, { now: 5000 });
F.submit(h2, P12, { now: 9000 });
eq(h2.seq, 1, '连点只推进一次');
eq(F.recordOf(h2, P12).updatedAt, 5000, '连点不改首次时间戳');

const h3 = F.createFlow();
const P13 = 'city-01/p-0013';
eq(F.stepForward(h3, P13).state, 'checking', 'stepForward 第一格');
eq(F.stepForward(h3, P13).state, 'reviewing', 'stepForward 第二格');
eq(F.stepForward(h3, P13).state, 'live', 'stepForward 第三格');
const sl = F.stepForward(h3, P13);
eq(sl.ok, false, 'stepForward 到终点不再推进');
eq(sl.code, 'IDEMPOTENT', '终点 stepForward 幂等');
eq(h3.seq, 3, 'stepForward 总序号 3');

/* ── 组 4：机检门 ───────────────────────────────── */
const q = F.createFlow();
const Q = 'city-01/p-0020';
const q1 = F.advance(q, Q, 'checking', { errors: [{ code: 'E015', msg: '压线' }] });
eq(q1.ok, false, '机检错误拦提交');
eq(q1.code, 'E_GATE', '机检错误码');
eq(q1.errors.length, 1, '带回机检错误');
eq(F.statusOf(q, Q), 'draft', '判负后仍是草稿');
eq(q.seq, 0, '判负不推进 seq');
eq(F.recordOf(q, Q), null, '判负不建记录');

const q2 = F.submit(q, Q, { gate: { ok: false, errors: [{ code: 'C120' }] } });
eq(q2.code, 'E_GATE', 'gate 对象判负');
eq(q.seq, 0, 'gate 对象判负不推进');
const q3 = F.submit(q, Q, { gate: function () { return false; } });
eq(q3.code, 'E_GATE', 'gate 函数返回 false 判负');
eq(q.seq, 0, 'gate false 不推进');
const q4 = F.submit(q, Q, { gate: function () { return { ok: false, errors: [{ code: 'C122' }] }; } });
eq(q4.code, 'E_GATE', 'gate 函数返回对象判负');
eq(q4.errors[0].code, 'C122', 'gate 对象错误透传');
eq(q.seq, 0, 'gate 对象错误不推进');
const q5 = F.submit(q, Q, { gate: function () { throw new Error('boom'); } });
eq(q5.code, 'E_GATE', 'gate 抛异常按判负');
eq(q5.errors.length, 1, '异常生成一条错误');
eq(q5.errors[0].code, 'GATE_EXCEPTION', '异常错误码');
eq(q.seq, 0, '异常不推进');

let called = 0;
const q6 = F.submit(q, Q, { gate: function () { called++; return true; }, now: 42 });
eq(q6.code, 'APPLIED', '机检全绿放行');
eq(called, 1, 'gate 恰好调用一次');
eq(q.seq, 1, '放行推进 seq');
const q7 = F.passCheck(q, Q, { errors: [{ code: 'C999' }] });
eq(q7.code, 'E_GATE', '机检门也拦审阅推进');
eq(F.statusOf(q, Q), 'checking', '判负停在机检中');
eq(q.seq, 1, '判负不推进（第二格）');

F.passCheck(q, Q, { now: 50 });
const q8 = F.revise(q, Q, { errors: [{ code: 'C999' }], now: 60 });
eq(q8.ok, true, '打回不受机检门限制');
eq(q8.state, 'draft', '带错误也能打回草稿');
eq(F.statusOf(q, Q), 'draft', '打回后状态为草稿');
eq(q.seq, 3, '打回计入 seq');

/* ── 组 5：队列、统计与历史 ─────────────────────── */
const m = F.createFlow();
const P31 = 'city-01/p-0031';
const P32 = 'city-01/p-0032';
const P33 = 'city-01/p-0033';
eq(F.submit(m, P31, { now: 1 }).seq, 1, '序号 1');
eq(F.submit(m, P32, { now: 2 }).seq, 2, '序号 2');
eq(F.passCheck(m, P32, { now: 3 }).seq, 3, '序号 3');
eq(F.submit(m, P33, { now: 4 }).seq, 4, '序号 4');
eq(F.passCheck(m, P33, { now: 5 }).seq, 5, '序号 5');
eq(F.approve(m, P33, { now: 6 }).seq, 6, '序号 6');

const sm = F.summary(m);
eq(sm.total, 3, '统计三块地');
eq(sm.draft, 0, '统计 draft 0');
eq(sm.checking, 1, '统计 checking 1');
eq(sm.reviewing, 1, '统计 reviewing 1');
eq(sm.live, 1, '统计 live 1');
const ql = F.queue(m, 'live');
eq(ql.length, 1, 'live 队列 1 条');
eq(ql[0].id, P33, 'live 队列指向 P33');
eq(F.queue(m, 'draft').length, 0, 'draft 队列空');
eq(F.queue(m, 'nope').length, 0, '未知状态队列空');
eq(F.queue(null, 'live').length, 0, '空表队列空');

eq(F.historyOf(m, P32).length, 2, 'P32 两条历史');
eq(F.historyOf(m, 'city-01/p-0099').length, 0, '未登记地块历史空');
const hp = F.historyOf(m, P32);
hp.push({ seq: 999 });
eq(F.historyOf(m, P32).length, 2, 'historyOf 返回副本');
eq(F.historyOf(m, P33)[2].seq, 6, 'seq 全局单调');
eq(F.recordOf(m, P33).history.length, 3, 'P33 三条历史');

F.passCheck(m, P31, { now: 7, by: 'tester', note: 'hello' });
const h1 = F.historyOf(m, P31);
eq(h1.length, 2, 'P31 两条历史');
eq(h1[1].by, 'tester', '操作人落账');
eq(h1[1].note, 'hello', '备注落账');
eq(h1[1].at, 7, '时间戳落账');

const t = F.createFlow();
const TP = 'city-01/p-0040';
F.submit(t, TP, { now: 0 });
for (let i = 0; i < 25; i++) {
  F.revise(t, TP, { now: 100 + i * 2 });
  F.submit(t, TP, { now: 101 + i * 2 });
}
const th = F.historyOf(t, TP);
eq(th.length, 50, '历史裁剪到 50 条');
eq(t.seq, 51, 'seq 不受裁剪影响');
eq(th[th.length - 1].seq, 51, '末条历史序号等于全局 seq');
eq(th[th.length - 1].to, 'checking', '末条历史终点 checking');
let rising = true;
for (let i = 1; i < th.length; i++) if (th[i].seq <= th[i - 1].seq) rising = false;
ok(rising, '历史 seq 严格递增');

/* ── 组 6：持久化边界（encode / decode） ─────────── */
const e2 = F.createFlow();
const EP1 = 'city-01/p-0051';
const EP2 = 'city-01/p-0052';
F.submit(e2, EP1, { now: 10, opId: 'seed-op' });
F.passCheck(e2, EP1, { now: 20 });
F.submit(e2, EP2, { now: 30 });
const str = F.encode(e2);
ok(typeof str === 'string' && str.length > 0, 'encode 输出字符串');
const d2 = F.decode(str);
ok(!!d2, 'decode 成功');
eq(d2.version, 1, 'decode 版本');
eq(d2.seq, 3, 'decode seq');
eq(F.statusOf(d2, EP1), 'reviewing', 'decode 恢复状态');
eq(F.statusOf(d2, EP2), 'checking', 'decode 恢复第二块地');
eq(F.historyOf(d2, EP1).length, 2, 'decode 恢复历史');
eq(F.recordOf(d2, EP1).history[1].at, 20, 'decode 恢复历史时间戳');
eq(d2.ops['seed-op'].plotId, EP1, 'decode 恢复操作台账');
eq(F.advance(d2, EP1, 'checking', { opId: 'seed-op' }).code, 'REPLAY', 'decode 后重放仍幂等');

eq(F.decode(''), null, '空串解码为 null');
eq(F.decode('{'), null, '坏 JSON 解码为 null');
eq(F.decode('null'), null, 'null 解码为 null');
eq(F.decode('[]'), null, '数组解码为 null');
eq(F.decode(JSON.stringify({ version: 2, plots: {} })), null, '版本不符解码为 null');
eq(F.decode(JSON.stringify({ version: 1, plots: [] })), null, 'plots 非对象解码为 null');

const dirty = F.decode(JSON.stringify({
  version: 1,
  seq: 5,
  plots: {
    'city-01/p-0061': { status: 'weird' },
    'city-01/p-0062': { status: 'live' }
  },
  ops: {
    bad: { plotId: 'city-01/p-0062' },
    good: { plotId: 'city-01/p-0062', to: 'live', state: 'live', seq: 5 }
  }
}));
ok(!!dirty, '脏数据整体可解码');
eq(F.statusOf(dirty, 'city-01/p-0061'), 'draft', '坏状态记录被丢弃');
eq(F.recordOf(dirty, 'city-01/p-0061'), null, '坏状态记录不保留');
eq(F.statusOf(dirty, 'city-01/p-0062'), 'live', '好记录保留');
eq(F.historyOf(dirty, 'city-01/p-0062').length, 0, '缺历史补空数组');
eq(F.recordOf(dirty, 'city-01/p-0062').updatedAt, 0, '缺时间补 0');
eq(Object.keys(dirty.ops).length, 1, '坏操作被丢弃');
ok(!!dirty.ops.good, '好操作保留');
eq(dirty.seq, 5, '顶层 seq 恢复');

const cyc = {};
cyc.self = cyc;
eq(F.encode(cyc), null, '循环引用编码为 null');
const seeded = F.createFlow(e2);
eq(F.statusOf(seeded, EP1), 'reviewing', 'createFlow 接受合法种子');
eq(seeded.seq, 3, '种子 seq 恢复');
eq(F.createFlow('nope').seq, 0, '非对象种子被忽略');
eq(F.createFlow(null).seq, 0, 'null 种子被忽略');
eq(Object.keys(F.createFlow({})).length, 4, '空种子回到空表');

/* ── 汇总 ───────────────────────────────────────── */
for (const f2 of failures) console.log('✗ ' + f2);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
