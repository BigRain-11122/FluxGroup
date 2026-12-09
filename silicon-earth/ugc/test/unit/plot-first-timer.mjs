#!/usr/bin/env node
/**
 * M35 首块计时器单测（L1 unit）
 * 直接加载演示层同一份 plot-first-timer.js，验证：
 *   - 表与格式化：四步顺序 / 标签 / 3 分钟线；时长与中位 / 均值
 *   - 单跑计时：里程碑幂等、跳步、倒退、时钟回拨、耗时与时间线
 *   - 漏斗：只认每个主体的第一次进入；到达率 / 相对上一步 / 流失；中位与慢线
 *   - 持久化与边界：dump 往返、坏存档清洗、样本上限、重置、快照隔离
 *   - 契约与接线：schema / 注册表未删字段、页面加载顺序、ui.js 三个里程碑接线
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const T = require(path.join(ROOT, 'demo', 'js', 'plot-first-timer.js'));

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

/* ── 组 1：表与格式化 ─────────────────────────── */
eq(T.SCHEMA, 'flux.first-timer/1', '模块声明 flux.first-timer/1');
eq(T.STEPS.join(','), 'enter,place,check,submit', '四个里程碑顺序固定');
eq(T.STEPS.length, 4, '里程碑共四步');
eq(T.LABELS.enter, '进入', '第一步标签');
eq(T.LABELS.place, '放首件', '第二步标签');
eq(T.LABELS.check, '机检', '第三步标签');
eq(T.LABELS.submit, '提交', '第四步标签');
eq(T.TARGET_MS, 180000, '目标线是 3 分钟');
eq(T.stepOf('enter'), 0, '进入排第 0 位');
eq(T.stepOf('submit'), 3, '提交排第 3 位');
eq(T.stepOf('nope'), -1, '未知里程碑返回 -1');
eq(T.labelOf('check'), '机检', '标签可回显');
eq(T.labelOf('nope'), '', '未知里程碑没有标签');

eq(T.format(null), '—', '空值格式化');
eq(T.format(-1), '—', '负值格式化');
eq(T.format(0), '0s', '零秒格式化');
eq(T.format(999), '0s', '不足一秒向下取整');
eq(T.format(1000), '1s', '整秒格式化');
eq(T.format(59000), '59s', '接近一分钟');
eq(T.format(60000), '1m', '整分不带秒');
eq(T.format(90000), '1m 30s', '分秒组合');
eq(T.format(3600000), '1h', '整小时');
eq(T.format(5400000), '1h 30m', '小时与分');

eq(T.isSlow(180000), false, '正好 3 分钟不算慢');
eq(T.isSlow(180001), true, '超过 3 分钟判慢');
eq(T.isSlow(null), false, '空值不判慢');
eq(T.median([3, 1, 2]), 2, '奇数样本取中位');
eq(T.median([1, 2, 3, 4]), 2.5, '偶数样本取中间两数均值');
eq(T.median([]), null, '空样本中位为空');
eq(T.median(['x', -1, null]), null, '非法样本被丢弃');
eq(T.mean([1000, 3000]), 2000, '均值取整');
eq(T.mean([]), null, '空样本均值为空');
eq(T.subjectOf('  小林  '), '小林', '主体名去两侧空白');
eq(T.subjectOf('   '), 'local-player', '空主体回落到 local-player');
eq(T.subjectOf('x'.repeat(80)).length, 40, '主体名截到 40 字');

eq(T.selfCheck().ok, true, '表自检全绿');
eq(T.selfCheck().code, 'OK', '表自检返回 OK');
eq(T.selfCheck().steps, 4, '表自检统计四步');
eq(T.selfCheck().issues.length, 0, '表自检零问题');

/* ── 组 2：单跑计时 ───────────────────────────── */
let now = 1000;
const tm = T.createTimer({
  now: function () { return now; },
  subject: '  小林 ',
  id: 'city-01/p-0001'
});

eq(tm.started(), false, '未进入时没有开跑');
eq(tm.summary().ok, false, '未进入时摘要为未开跑');
eq(tm.summary().subject, '小林', '摘要回显净化后的主体');
eq(tm.summary().plotId, 'city-01/p-0001', '摘要回显地块编号');
eq(tm.summary().elapsed, 0, '未开跑耗时为零');
eq(tm.mark('place').code, 'E_NO_RUN', '没开跑就放件被拒');
eq(tm.submit().code, 'E_NO_RUN', '没开跑就提交被拒');
eq(tm.mark('nope').code, 'E_STEP', '未知里程碑被拒');

const entered = tm.enter();
eq(entered.ok, true, '进入成功');
eq(entered.code, 'STARTED', '首次进入返回 STARTED');
eq(entered.at, 1000, '进入时刻取注入时钟');
eq(tm.enter().code, 'REPEAT', '重复进入不重置起点');
eq(tm.enter().at, 1000, '重复进入回原起点');
eq(tm.summary().plotId, 'city-01/p-0001', '开跑后仍带地块编号');

now = 4000;
const placed = tm.mark('place');
eq(placed.code, 'MARKED', '放首件落笔');
eq(placed.at, 4000, '放首件时刻取注入时钟');
eq(placed.gap, 3000, '放首件与进门间隔 3 秒');
now = 5000;
const placedAgain = tm.mark('place');
eq(placedAgain.code, 'REPEAT', '重复放件幂等');
eq(placedAgain.at, 4000, '重复放件回第一次的时刻');
eq(placedAgain.gap, null, '重复放件不产生间隔');

now = 10000;
eq(tm.mark('check').code, 'MARKED', '机检落笔');
eq(tm.mark('check').at, 10000, '机检时刻正确');
now = 20000;
const submitted = tm.submit();
eq(submitted.code, 'SUBMITTED', '提交落笔并封账');
eq(submitted.at, 20000, '提交时刻正确');
eq(submitted.gap, 10000, '机检到提交间隔 10 秒');
eq(tm.finished(), true, '提交后视为完成');
eq(tm.mark('check').code, 'IGNORED', '封账后重复里程碑被忽略');
eq(tm.mark('enter').code, 'IGNORED', '封账后重进也被忽略');

const durations = tm.durations();
eq(durations.place, 3000, '到放首件耗时 3 秒');
eq(durations.check, 9000, '到机检耗时 9 秒');
eq(durations.submit, 19000, '到提交耗时 19 秒');
eq(durations.placeToSubmit, 16000, '放首件到提交 16 秒');

const line = tm.timeline();
eq(line.length, 4, '时间线四步');
eq(line[0].at, 1000, '时间线首步在起点');
eq(line[0].gap, 0, '时间线首步无间隔');
eq(line[0].elapsed, 0, '时间线首步耗时为零');
eq(line[1].gap, 3000, '时间线第二步间隔');
eq(line[2].gap, 6000, '时间线第三步间隔');
eq(line[3].gap, 10000, '时间线第四步间隔');
eq(line[3].elapsed, 19000, '时间线末步累计耗时');
eq(line[1].label, '放首件', '时间线带标签');

const s1 = tm.summary();
eq(s1.ok, true, '完成后摘要有效');
eq(s1.step, 'submit', '当前停在提交');
eq(s1.stepLabel, '提交', '当前步骤有标签');
eq(s1.elapsed, 19000, '摘要耗时为到最后一个里程碑');
eq(s1.closed, 'submitted', '摘要带封账状态');
eq(s1.slow, false, '19 秒不算慢');
eq(tm.text(), '提交 · 19s · 已封账', '单跑文字摘要');
eq(tm.get('check'), 10000, '取单步时刻');
eq(tm.get('nope'), null, '未知单步返回空');
eq(tm.span('place', 'submit'), 16000, '两里程碑之间的跨度');
eq(tm.span('check', 'nope'), null, '缺里程碑时跨度为 0 值');

tm.reset();
eq(tm.started(), false, '重置后没有开跑');
eq(tm.summary().elapsed, 0, '重置后耗时归零');
eq(tm.summary().step, null, '重置后没有当前步骤');
eq(tm.submit().code, 'E_NO_RUN', '重置后提交被拒');

const t2 = T.createTimer({ now: 5000, subject: 'bob' });
t2.enter(1000);
eq(t2.mark('check', 2000).code, 'MARKED', '允许跳步');
const back = t2.mark('place', 3000);
eq(back.code, 'E_ORDER', '倒退里程碑被拒');
eq(back.ok, false, '倒退不落笔');
eq(t2.get('place'), null, '倒退后仍无该里程碑');
eq(t2.mark('check').code, 'REPEAT', '已落笔的里程碑重复标记');
const clamp = t2.mark('submit', 500);
eq(clamp.code, 'SUBMITTED', '时钟回拨仍可落笔');
eq(clamp.at, 2000, '回拨被夹到上一里程碑');
eq(t2.summary().clockBack, 1, '回拨计数留痕');
eq(t2.durations().submit, 1000, '回拨后耗时不为负');

const tA = T.createTimer({ now: 0, subject: 'cara' });
tA.enter(100);
tA.mark('place', 400);
tA.mark('check', 900);
tA.submit(1200);
const tB = T.createTimer({ saved: JSON.parse(JSON.stringify(tA.dump())) });
eq(tB.finished(), true, '恢复后仍是完成态');
eq(tB.summary().subject, 'cara', '恢复后主体一致');
eq(tB.get('place'), 400, '恢复后里程碑一致');
eq(tB.durations().submit, 1100, '恢复后耗时一致');
eq(tB.mark('place').code, 'IGNORED', '恢复后封账仍生效');
eq(T.createTimer({ saved: 'garbage' }).started(), false, '坏字符串存档不炸');
eq(T.createTimer({ saved: { runs: [] } }).started(), false, '空存档可用');

/* ── 组 3：漏斗 ───────────────────────────────── */
let clockA = 0;
const kit = T.createTimerKit({ now: function () { return clockA; } });

const a1 = kit.enter('alice');
eq(a1.code, 'STARTED', 'alice 首跑开始');
eq(a1.run.first, true, '第一次进入算首块样本');
kit.mark('alice', 'place', 60000);
kit.mark('alice', 'check', 120000);
eq(kit.submit('alice', 150000).code, 'SUBMITTED', 'alice 提交');
eq(kit.runOf('alice').marks.submit, 150000, 'alice 提交时刻');
eq(kit.current('alice'), null, '提交后没有当前跑');

clockA = 200000;
const b1 = kit.enter('bob');
eq(b1.run.first, true, 'bob 第一次进入算首块样本');
kit.mark('bob', 'place', 230000);

clockA = 230000 + T.TTL_MS + 1;
const b2 = kit.enter('bob');
eq(b2.code, 'STARTED', '超时后再进入开新跑');
eq(b2.run.first, false, '同一主体的第二次进入不算首块');
eq(kit.list().length, 3, '三条跑都保留');

let f1 = kit.funnel();
eq(f1.total, 2, '漏斗分母只认首块样本');
eq(f1.runs, 3, '台账记录全部跑');
eq(f1.completed, 1, '完成一块');
eq(f1.abandoned, 1, '超时一条记放弃');
eq(f1.open, 0, '没有挂起的首块样本');
eq(f1.rows.map(function (r) { return r.step; }).join(','), 'enter,place,check,submit', '漏斗四步顺序');
eq(f1.rows.map(function (r) { return r.label; }).join(','), '进入,放首件,机检,提交', '漏斗四步标签');
eq(f1.rows.map(function (r) { return r.count; }).join(','), '2,2,1,1', '四步到达人数');
eq(f1.rows[0].rate, 1, '进入到达率 100%');
eq(f1.rows[1].fromPrev, 1, '进入到放首件 100%');
eq(f1.rows[2].rate, 0.5, '机检到达率 50%');
eq(f1.rows[2].fromPrev, 0.5, '放首件到机检 50%');
eq(f1.rows[2].dropped, 1, '机检流失 1 人');
eq(f1.rows[3].fromPrev, 1, '机检到提交 100%');
eq(f1.median, 150000, '完成样本中位 2m30s');
eq(f1.mean, 150000, '完成样本均值');
eq(f1.fastest, 150000, '最快一块');
eq(f1.slowest, 150000, '最慢一块');
eq(f1.slow, 0, '没有超过 3 分钟');
eq(f1.target, 180000, '漏斗带目标线');

clockA = 7500000;
const c1 = kit.enter('carol');
eq(c1.run.first, true, 'carol 第一次进入算首块样本');
eq(kit.mark('carol', 'place', 7500000).gap, 0, '进入即放件间隔为零');
kit.mark('carol', 'check', 7600000);
kit.submit('carol', 7700000);

f1 = kit.funnel();
eq(f1.total, 3, '三条首块样本');
eq(f1.completed, 2, '完成两块');
eq(f1.rows[2].count, 2, '机检到达两人');
eq(f1.rows[2].rate, 2 / 3, '机检到达率 2/3');
eq(f1.rows[3].fromPrev, 1, '机检到提交仍是 100%');
eq(f1.median, 175000, '偶数样本中位取中间均值');
eq(f1.mean, 175000, '均值');
eq(f1.fastest, 150000, '最快仍为 150 秒');
eq(f1.slowest, 200000, '最慢 200 秒');
eq(f1.slow, 1, '超过 3 分钟一块');
eq(kit.text('alice'), '首块样本 3 · 完成 2 · 中位 2m 55s', '没有当前跑时只报汇总');
eq(kit.firstText(), '完成 2 块 · 中位 2m 55s · 超 3m 1 块', '首块摘要文字');

kit.mark('bob', 'check', 7800000);
kit.submit('bob', 7900000);
eq(kit.runOf('bob').marks.submit, 7900000, '第二次进入也可记录');
eq(kit.funnel().total, 3, '非首块样本不进漏斗分母');
eq(kit.funnel().completed, 2, '非首块样本不涨完成数');
eq(kit.list().length, 4, '台账四条跑');

eq(kit.submit('alice', 9000000).code, 'IGNORED', '封账后重复提交被忽略');
eq(kit.mark('alice', 'place', 9000000).code, 'IGNORED', '封账后继续放件被忽略');
eq(kit.mark('nobody', 'place').code, 'E_NO_RUN', '没有跑的主体不能标记');
eq(kit.mark('alice', 'nope').code, 'E_STEP', '未知里程碑优先被拒');
eq(kit.submit('nobody').code, 'E_NO_RUN', '没有跑的主体不能提交');

let clockB = 1000;
const live = T.createTimerKit({ now: function () { return clockB; } });
live.enter('zoe');
clockB = 61000;
eq(live.text('zoe'), '当前 1m · 进入｜首块样本 1 · 完成 0', '挂起时显示当前耗时');
eq(live.firstText(), '还没有完成的首块', '未完成时不报中位');
live.submit('zoe', 61000);
eq(live.text('zoe'), '首块样本 1 · 完成 1 · 中位 1m', '完成后回到汇总');
eq(live.firstText(), '完成 1 块 · 中位 1m · 超 3m 0 块', '完成后的首块摘要');

let clockC = 0;
const ttlKit = T.createTimerKit({ ttl: 1000, now: function () { return clockC; } });
ttlKit.enter('eve');
clockC = 500;
eq(ttlKit.enter('eve').code, 'RESUMED', '时效内刷新续跑');
eq(ttlKit.runOf('eve').startedAt, 0, '续跑不重置起点');
clockC = 1600;
const eve2 = ttlKit.enter('eve');
eq(eve2.code, 'STARTED', '超时后开新跑');
eq(eve2.run.first, false, '超时后的新跑不是首块');
eq(ttlKit.funnel().total, 1, '旧跑仍算首块样本');
eq(ttlKit.funnel().abandoned, 1, '旧跑记放弃');

/* ── 组 4：持久化 / 边界 / 契约 / 接线 ─────────── */
let n = 0;
const k1 = T.createTimerKit({ now: function () { return n; } });
k1.enter('dana');
k1.mark('dana', 'place', 4000);
k1.mark('dana', 'check', 9000);
k1.submit('dana', 12000);
const saved = JSON.parse(JSON.stringify(k1.dump()));
eq(k1.dump().schema, 'flux.first-timer/1', 'dump 带 schema 标记');
ok(JSON.stringify(k1.dump()).indexOf('constructor') < 0, 'dump 不含函数痕迹');
ok(JSON.stringify(k1.dump()).indexOf('"schema":"flux.first-timer/1"') >= 0, 'dump 是纯 JSON');

const k2 = T.createTimerKit({ saved: saved });
eq(k2.funnel().total, 1, '恢复后样本数一致');
eq(k2.funnel().completed, 1, '恢复后完成数一致');
eq(k2.funnel().median, 12000, '恢复后中位一致');
eq(k2.runOf('dana').marks.submit, 12000, '恢复后提交时刻一致');
eq(k2.runOf('dana').first, true, '恢复后首块标记保留');
eq(k2.mark('dana', 'place').code, 'IGNORED', '恢复后封账仍生效');

let x = 0;
const many = T.createTimerKit({ now: function () { return ++x; }, max: 5 });
for (let i = 0; i < 12; i++) many.enter('u' + i);
eq(many.list().length, 5, '样本上限只裁最旧');
eq(many.list()[4].subject, 'u11', '保留最新的跑');
eq(many.funnel().total, 5, '裁剪后漏斗分母同步');
many.reset();
eq(many.list().length, 0, '重置清空台账');
eq(many.funnel().total, 0, '重置后漏斗归零');
eq(many.funnel().median, null, '重置后没有中位');

eq(T.createTimerKit({ saved: 'nope' }).funnel().total, 0, '坏字符串存档不炸');
eq(T.createTimerKit({ saved: { runs: 'x' } }).funnel().total, 0, '坏 runs 不炸');
eq(T.createTimerKit({ saved: [] }).funnel().total, 0, '数组存档不炸');
eq(T.createTimerKit({ saved: { runs: [null, 7, {}, { subject: 'eve' }] } }).funnel().total, 0, '缺起点与坏条目被丢弃');

const evil = T.createTimerKit({ saved: { runs: [
  null, 7, {},
  { subject: 'eve', startedAt: 10, marks: { enter: 10, ghost: 20 }, closed: 'weird', first: true },
  { subject: 'eve', startedAt: 100, marks: { enter: 90, place: 50, check: 200, submit: 150 }, first: false }
] } });
eq(evil.list().length, 2, '合法跑被保留');
eq(evil.list()[0].marks.ghost, undefined, '未知里程碑被清洗');
eq(evil.list()[0].closed, null, '未知封账状态归零');
eq(evil.list()[1].marks.place, 100, '倒退的放件被夹到起点');
eq(evil.list()[1].marks.submit, 200, '倒退的提交被夹到上一里程碑');
eq(evil.list()[1].closed, 'submitted', '有提交笔迹即完成态');
eq(evil.list()[1].clockBack, 2, '清洗出的回拨被计数');
eq(evil.funnel().total, 1, '只有首块样本进分母');
eq(evil.funnel().rows[1].count, 0, '缺里程碑的样本不计到达');

const kk = T.createTimerKit({});
kk.enter('ann');
const snap = kk.state();
snap.runs.length = 0;
eq(kk.list().length, 1, 'state 快照改不动台账');

/* 契约 */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
eq(schema.properties.content.maxItems, 200, 'content 上限未被收紧');
eq(schema.additionalProperties, false, '地块根字段仍封闭');
ok(!JSON.stringify(schema).includes('first-timer'), 'schema 不新增计时字段');
ok(!JSON.stringify(schema).includes('funnel'), 'schema 不新增漏斗字段');

function signature(obj, prefix = '') {
  const out = [];
  if (Array.isArray(obj)) {
    if (obj.length <= 20 && obj.every((v) => typeof v !== 'object')) out.push(prefix + '=' + JSON.stringify(obj));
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

/* 页面与接线 */
const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-first-timer.js');
ok(tag > 0, '页面加载 plot-first-timer.js');
ok(tag > html.indexOf('js/plot-experiments.js'), '计时模块在实验模块之后加载');
ok(tag < html.indexOf('js/ui.js'), '计时模块先于 ui.js 加载');
for (const id of ['timerSummary', 'timerFunnel', 'timerFirst', 'btnTimerReset']) {
  ok(html.includes('id="' + id + '"'), '页面含计时元素 #' + id);
}

const src = readText('demo/js/plot-first-timer.js');
ok(!src.includes('getElementById'), '计时模块零 DOM');
ok(!src.includes('require('), '计时模块零 require 依赖');
ok(!src.includes('localStorage'), '计时模块不直读存储');
ok(src.includes('root.UGC.plotFirstTimer'), '浏览器侧挂到 UGC.plotFirstTimer');
ok(src.includes('flux.first-timer/1'), '模块声明 flux.first-timer/1');

const uiSrc = readText('demo/js/ui.js');
for (const fn of [
  'UI.loadFirstTimer', 'UI.saveFirstTimer', 'UI.timerSubject', 'UI.timerEnter',
  'UI.timerMark', 'UI.timerSubmit', 'UI.timerTick', 'UI.timerReset', 'UI.renderTimer'
]) ok(uiSrc.includes(fn), 'ui.js 含 ' + fn);
ok(uiSrc.includes("UI.timerKey = 'ugc.timer.v1'"), '计时账落在 ugc.timer.v1');
ok(uiSrc.includes("UI.timerMark('place')"), '放件记 place 里程碑');
ok(uiSrc.includes("UI.timerMark('check')"), '机检记 check 里程碑');
ok(uiSrc.includes('UI.timerSubmit()'), '入世纪 submit 里程碑');
ok(uiSrc.includes('UI.timerEnter()'), '初始化记进入里程碑');
ok(uiSrc.includes('setInterval(UI.timerTick, 1000)'), '当前耗时每秒刷新');

const ioSrc = readText('demo/js/io.js');
ok(!ioSrc.includes('first-timer'), '计时账不进导入导出（io.js 零改动）');
ok(!ioSrc.includes('plotFirstTimer'), 'io.js 不引用计时模块');
ok(!readText('demo/js/core.js').includes('plotFirstTimer'), 'core.js 不声明计时账');

/* ── 汇总 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
