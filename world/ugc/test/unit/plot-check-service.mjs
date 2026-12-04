#!/usr/bin/env node
/**
 * M9-3 校验服务单测（L1 unit）
 * 直接加载演示层同一份 demo/js/plot-check-service.js：
 *   1. 提交：入队字段、内容哈希、同内容复用、opId 重放、坏输入
 *   2. 机检结果：布尔 / 问题数组 / {issues} / rules.check 的 {list} / 抛错 / 坏输出 / 快照隔离
 *   3. 超时转人工：队列超时、执行中超时、迟到结果、人工放行 / 判负
 *   4. 队列与台账：容量只裁已结案、统计、过滤、dump / format / clear
 *   5. 契约：schema / 资产注册表 / 页面加载顺序 / 服务常量
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const S = require(path.join(ROOT, 'demo', 'js', 'plot-check-service.js'));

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

const readJson = rel => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const clone = v => JSON.parse(JSON.stringify(v));

const ID = 'city-01/p-0101';

/** 最小合法地块：只用于校验服务，不代替机检用例。 */
function plot(tag) {
  return {
    schema: 'flux.plot/1',
    id: ID,
    author: { id: 'local-player', name: '本地作者' },
    version: 1,
    size: { w: 64, h: 64 },
    origin: { x: 0, z: 0 },
    edges: { n: [], e: [], s: [], w: [] },
    palette: 'warm',
    budget: { tris: 0, draws: 0 },
    content: tag ? [{ kind: 'prop', asset: 'tree-' + tag, pos: [1, 0, 2] }] : []
  };
}

/* ── 组 1：提交与幂等 ───────────────────────────── */
const t = 1700000000000;
const svc = S.createService({ now: () => t, validator: () => true });

eq(S.VERSION, 1, '服务版本 1');
eq(S.JOB_SCHEMA, 'flux.checkservice/1', '台账 schema');
eq(S.DEFAULT_TIMEOUT, 90000, '默认超时 90 秒');
eq(S.MAX_ISSUES, 500, '问题条上限 500');
eq(S.STATES.length, 6, '六态');
ok(S.STATES.indexOf('manual') >= 0, '含人工态');

const s1 = svc.submit(plot('a'));
eq(s1.ok, true, '提交成功');
eq(s1.code, 'QUEUED', '提交入队');
eq(s1.job.id, 'ck-0001', '工单号从 ck-0001 起');
eq(s1.job.state, 'queued', '初态 queued');
eq(s1.job.plotId, ID, '记录地块编号');
eq(s1.job.at, t, '记录提交时刻');
eq(s1.job.deadline, t + S.DEFAULT_TIMEOUT, '截止时刻 = 提交 + 默认超时');
ok(/^v1-[0-9a-f]{16}$/.test(s1.job.hash), '内容哈希 v1-<16hex>');
eq(s1.job.counts.error, 0, '初值无错误');
eq(s1.job.counts.warn, 0, '初值无提醒');
eq(s1.job.attempts, 0, '初值未执行');
eq(s1.job.late, false, '初值非迟到');
eq(svc.size(), 1, '工单表 1 张');
eq(svc.get('ck-0001').state, 'queued', 'get 读回工单');
eq(svc.has('ck-0001'), true, 'has 命中');

const s1b = svc.submit(plot('a'));
eq(s1b.code, 'REUSE', '同内容复用');
eq(s1b.job.id, 'ck-0001', '复用同一工单');

const s1c = svc.submit(clone(plot('a')), { reuse: false });
eq(s1c.code, 'QUEUED', 'reuse:false 强制新单');
eq(s1c.job.id, 'ck-0002', '工单号递增');

const o1 = svc.submit(plot('b'), { opId: 'op-1' });
eq(o1.code, 'QUEUED', 'opId 首次入队');
const o2 = svc.submit(plot('b'), { opId: 'op-1' });
eq(o2.code, 'REPLAY', 'opId 重放');
eq(o2.job.id, o1.job.id, '重放同一工单');
eq(svc.submit(plot('c'), { opId: 'op-1' }).code, 'E_OP', 'opId 跨内容冲突被拒');

eq(svc.submit(null).code, 'E_PLOT', '空地块被拒');
eq(svc.submit([]).code, 'E_PLOT', '数组被拒');
const cyc = { id: ID };
cyc.self = cyc;
eq(svc.submit(cyc).code, 'E_CYCLE', '循环引用被拒');
eq(svc.submit({ id: 'bad' }).code, 'E_ID', '坏编号被拒');
eq(svc.submit(plot('d'), { timeout: 0 }).code, 'E_TIMEOUT', '过小超时被拒');
eq(svc.submit(plot('d'), { timeout: S.MAX_TIMEOUT + 1 }).code, 'E_TIMEOUT', '过大超时被拒');
ok(S.hashPlot(plot('a')).version !== S.hashPlot(plot('b')).version, '内容变化换哈希');
eq(S.hashPlot(plot('a')).version, S.hashPlot(clone(plot('a'))).version, '同内容哈希确定');
eq(S.hashPlot(null).code, 'E_PLOT', '非对象哈希被拒');
eq(svc.get('ck-9999'), null, '未知工单读回 null');

/* ── 组 2：机检结果归一 ─────────────────────────── */
const svc2 = S.createService({ now: () => t, validator: () => true });

const a2 = svc2.submit(plot('v1'));
const ra = svc2.run(a2.job.id);
eq(ra.code, 'PASSED', '同步通过');
eq(ra.ok, true, '通过 ok=true');
eq(svc2.get(a2.job.id).state, 'passed', '工单 passed');
eq(svc2.get(a2.job.id).finishedAt, t, '记录完成时刻');
eq(svc2.gate(a2.job.id).code, 'PASS', '机检门放行');

const b2 = svc2.submit(plot('v2'));
const rb = svc2.run(b2.job.id, { validator: () => false });
eq(rb.code, 'FAILED', '布尔判负');
eq(rb.ok, false, '判负 ok=false');
eq(rb.counts.error, 1, '判负至少 1 个 error');
ok(rb.issues.some(i => i.code === 'E_GATE'), '判负补 E_GATE');
eq(svc2.gate(b2.job.id).code, 'BLOCK', '判负拦门');

const c2 = svc2.submit(plot('v3'));
const rc = svc2.run(c2.job.id, {
  validator: () => [{ level: 'warn', code: 'W1', msg: '提醒' }]
});
eq(rc.code, 'PASSED', '只有 warn 仍通过');
eq(rc.counts.warn, 1, '统计 warn');
eq(rc.counts.error, 0, '统计 error=0');

const d2 = svc2.submit(plot('v4'));
const rd = svc2.run(d2.job.id, {
  validator: () => ({ issues: [{ level: 'error', code: 'S005', msg: '尺寸' }] })
});
eq(rd.code, 'FAILED', 'issues 判负');
eq(rd.counts.error, 1, 'issues error 计数');

const e2 = svc2.submit(plot('v5'));
const re = svc2.run(e2.job.id, {
  validator: () => ({
    list: [
      { lvl: 'ok', code: 'PASS', msg: '没问题' },
      { lvl: 'err', code: 'C120', msg: '重叠' }
    ]
  })
});
eq(re.code, 'FAILED', 'rules.check list 判负');
eq(re.counts.error, 1, 'lvl:ok 不计入问题');
eq(re.issues[0].code, 'C120', '问题码保留');

const f2 = svc2.submit(plot('v6'));
const rf = svc2.run(f2.job.id, {
  validator: () => ({ ok: true, issues: [{ level: 'error', code: 'X1', msg: '仍判负' }] })
});
eq(rf.code, 'FAILED', '声明通过但含 error 仍判负');

const g2 = svc2.submit(plot('v7'));
const rg = svc2.run(g2.job.id, {
  validator: () => { throw new Error('爆了'); }
});
eq(rg.code, 'ERROR', '抛错 = error');
eq(rg.job.state, 'error', '工单 error 态');
ok(rg.issues.some(i => i.code === 'VALIDATOR_THREW'), '抛错码');
eq(svc2.gate(g2.job.id).code, 'BLOCK', 'error 态拦门');

const h2 = svc2.submit(plot('v8'));
const rh = svc2.run(h2.job.id, { validator: () => 42 });
eq(rh.code, 'ERROR', '坏输出 = error');
ok(rh.issues.some(i => i.code === 'VALIDATOR_BAD_OUTPUT'), '坏输出码');

// 提交快照：提交后改原对象，机检仍看提交那一刻
const live = plot('v10');
const snapJob = svc2.submit(live);
live.content[0].asset = 'hacked';
let seen = null;
const rs = svc2.run(snapJob.job.id, {
  validator: (p) => { seen = p.content[0].asset; return true; }
});
eq(seen, 'tree-v10', '机检看提交快照');
eq(rs.code, 'PASSED', '快照机检通过');

eq(svc2.run('ck-9999').code, 'E_JOB', '未知工单不能机检');

/* ── 组 3：超时转人工 ───────────────────────────── */
let ts = 2000000000000;
const svc3 = S.createService({ now: () => ts, validator: () => true });

const q1 = svc3.submit(plot('t1'), { timeout: 1000 });
eq(q1.job.deadline, ts + 1000, '自定义超时写进截止时刻');
eq(svc3.sweep(ts + 999).count, 0, '未到截止不转人工');
const sw = svc3.sweep(ts + 1000);
eq(sw.count, 1, '到点转人工');
eq(sw.escalated[0], q1.job.id, '转人工工单号');
eq(svc3.get(q1.job.id).state, 'manual', '工单转人工');
eq(svc3.get(q1.job.id).reason, 'QUEUE_TIMEOUT', '队列超时原因');
eq(svc3.run(q1.job.id).code, 'MANUAL', '人工单不再机检');
eq(svc3.gate(q1.job.id).code, 'MANUAL', '人工门');
eq(svc3.gate(q1.job.id).manual, true, '人工标记');

const late = svc3.settle(q1.job.id, true);
eq(late.code, 'LATE', '迟到结果不改状态');
eq(svc3.get(q1.job.id).late, true, '记录迟到');

const resolved = svc3.resolve(q1.job.id, { decision: 'pass', by: '审阅者' });
eq(resolved.code, 'RESOLVED', '人工放行');
eq(resolved.job.state, 'passed', '放行后 passed');
eq(resolved.job.error, false, '放行清空 error');
eq(resolved.job.counts.error, 0, '放行后 error 计数 0');
eq(resolved.job.reviewedBy, '审阅者', '记录审阅人');
eq(svc3.gate(q1.job.id).code, 'PASS', '放行后门开');
eq(svc3.resolve(q1.job.id, { decision: 'pass' }).code, 'E_STATE', '已结案拒绝再裁决');

// 执行中超时
const q2 = svc3.submit(plot('t2'), { timeout: 1000 });
const rq2 = svc3.run(q2.job.id, { validator: () => new Promise(() => {}) });
eq(rq2.code, 'RUNNING', '异步机检挂起');
eq(rq2.pending, true, 'pending 标记');
eq(svc3.get(q2.job.id).state, 'checking', '执行中');
ts += 1000;
eq(svc3.sweep().count, 1, '执行中超时转人工');
eq(svc3.get(q2.job.id).reason, 'CHECK_TIMEOUT', '执行中超时原因');

// 人工判负
const q3 = svc3.submit(plot('t3'), { timeout: 500 });
ts += 500;
eq(svc3.sweep().count, 1, '判负前先转人工');
const rj = svc3.resolve(q3.job.id, { decision: 'fail', by: '审阅者' });
eq(rj.code, 'RESOLVED', '人工判负');
eq(rj.job.state, 'failed', '判负态');
eq(rj.job.error, true, '判负 error=true');
ok(rj.job.issues.some(i => i.level === 'error'), '判负带回 error 明细');
eq(svc3.gate(q3.job.id).code, 'BLOCK', '判负拦门');

const q4 = svc3.submit(plot('t4'), { timeout: 500 });
ts += 500;
svc3.sweep();
eq(svc3.resolve(q4.job.id, { decision: 'maybe' }).code, 'E_DECISION', '非法裁决词被拒');
eq(svc3.resolve('ck-9999', { decision: 'pass' }).code, 'E_JOB', '未知工单裁决');

/* ── 组 4：队列、统计与台账 ─────────────────────── */
let tt = 3000000000000;
const svc4 = S.createService({ now: () => tt, validator: () => true, maxJobs: 2 });

const j1 = svc4.submit(plot('q1'), { reuse: false });
eq(svc4.run(j1.job.id).code, 'PASSED', '容量：第一张通过');
const j2 = svc4.submit(plot('q2'));
eq(svc4.run(j2.job.id).code, 'PASSED', '容量：第二张通过');
const j3 = svc4.submit(plot('q3'));
eq(j3.code, 'QUEUED', '容量：第三张入队');
eq(svc4.size(), 2, '容量上限保持 2');
eq(svc4.get(j1.job.id), null, '最旧已结案被裁');
eq(svc4.stats().total, 2, '统计总数');
eq(svc4.stats().passed, 1, '统计通过数');
eq(svc4.stats().queued, 1, '统计排队数');
eq(svc4.stats().passRate, 0.5, '统计通过率');

svc4.run(j3.job.id);
eq(svc4.stats().passed, 2, '全部通过后统计');
eq(svc4.stats().passRate, 1, '全部通过后通过率');
eq(svc4.list({ state: 'passed' }).length, 2, '按状态过滤');
eq(svc4.list({ plotId: ID }).length, 2, '按地块过滤');
eq(svc4.list()[0].id, j2.job.id, 'list 按工单号排序');

const dmp = svc4.dump();
eq(dmp.schema, 'flux.checkservice/1', 'dump 带台账 schema');
eq(dmp.jobs.length, 2, 'dump 工单数');
ok(!JSON.stringify(dmp.jobs).includes('"content"'), 'dump 不含地块正文');
ok(svc4.format(j2.job.id).includes(j2.job.id), 'format 输出工单号');
eq(svc4.clear().removed, 2, 'clear 清空工单');
eq(svc4.size(), 0, 'clear 后为空');

const svc5 = S.createService({ now: () => tt, maxJobs: 1 });
const m1 = svc5.submit(plot('m1'));
eq(m1.code, 'QUEUED', '容量 1：首张入队');
eq(svc5.submit(plot('m2')).code, 'E_MAX', '未结案占满被拒');

let threw = false;
try { S.createService({ maxJobs: 0 }); } catch (e) { threw = true; }
eq(threw, true, '非法 maxJobs 构造期抛错');
threw = false;
try { S.createService({ timeout: 0 }); } catch (e) { threw = true; }
eq(threw, true, '非法默认超时构造期抛错');

/* ── 组 5：契约 ─────────────────────────────────── */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 10 个必填项未变');
eq(schema.additionalProperties, false, 'schema 仍拒绝未知字段');
eq(schema.properties.id.pattern, S.ID_SOURCE, '编号规则与 schema 同源');
eq(schema.properties.version.minimum, 1, 'schema version 未收紧');
eq(schema.properties.history.maxItems, 200, 'schema history 上限未变');

const idRe = new RegExp(schema.properties.id.pattern);
for (const pid of ['city-01/p-0001', 'a/p-9999', 'City-01/p-0001', '../p-0001', 'city-01/p-001']) {
  eq(idRe.test(pid), S.validateId(pid).ok, '编号判定与 schema 一致：' + pid);
}

const registry = readJson('assets.registry.json');
ok(Array.isArray(registry.assets) && registry.assets.length > 0, '资产注册表仍可读且非空');

const html = fs.readFileSync(path.join(ROOT, 'demo', 'index.html'), 'utf8');
ok(html.indexOf('js/plot-check-service.js') > 0, '页面加载校验服务');
ok(html.indexOf('js/plot-check-service.js') < html.indexOf('js/ui.js'), '校验服务在 ui 之前加载');
ok(html.indexOf('js/plot-portal.js') < html.indexOf('js/ui.js'), '既有加载顺序未破坏');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
