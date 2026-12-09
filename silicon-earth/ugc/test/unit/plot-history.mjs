#!/usr/bin/env node
/**
 * M8-1 地块年轮单测（L1 unit）
 * 直接加载演示层同一份 demo/js/plot-history.js，避免测试与浏览器两份逻辑漂移。
 * 另用机检引擎跑一条「带年轮的地块」，确认 S012 与 schema 口径一致。
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { RING_ACTIONS, MAX_RING, MAX_RING_AUTHOR, MAX_RING_NOTE, MAX_RING_OP } from '../../rules/constants.mjs';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const H = require(path.join(ROOT, 'demo', 'js', 'plot-history.js'));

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

const readJson = function (rel) {
  return JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
};

/* ── 组 1：条目规范化（author / at / action） ───── */
eq(H.VERSION, 1, '年轮载荷版本应为 1');
eq(H.KEY, 'history', '地块字段名应为 history');
eq(H.MAX_ENTRIES, 200, '年轮上限应为 200');
eq(H.MAX_AUTHOR, 32, '作者最多 32 字');
eq(H.MAX_NOTE, 120, '备注最多 120 字');
eq(H.MAX_OP, 64, '幂等键最多 64 字');
eq(H.ACTIONS.join(','), 'create,place,remove,move,edit,submit,publish,import,clear', '动作枚举固定');
eq(H.LABELS.publish, '入世', '动作有中文标签');

const n1 = H.normalize({ author: '  张三 ', at: 1700000000000, action: 'place', note: '  街角树  ' });
ok(n1.ok, '合法条目通过规范化');
eq(n1.code, 'OK', '合法条目 code=OK');
eq(n1.entry.author, '张三', '作者去首尾空白');
eq(n1.entry.at, 1700000000000, '时间戳原样保留');
eq(n1.entry.action, 'place', '动作原样保留');
eq(n1.entry.note, '街角树', '备注去首尾空白');
ok(!('op' in n1.entry), '空 op 不落字段');

eq(H.normalize({ author: { id: 'u1', name: '李四' }, at: 1, action: 'edit' }).entry.author, '李四', '作者可传 plot.author 对象');
eq(H.normalize({ author: '   ', at: 1, action: 'edit' }).code, 'E_AUTHOR', '空作者被拒');
eq(H.normalize({ at: 1, action: 'edit' }).code, 'E_AUTHOR', '缺作者被拒');
eq(H.normalize({ author: 'x'.repeat(40), at: 1, action: 'edit' }).entry.author.length, 32, '超长作者截到 32 字');
eq(H.normalize({ author: 'a', action: 'edit' }, { now: 1234 }).entry.at, 1234, '缺省 at 用注入的 now');
eq(H.normalize({ author: 'a', at: 12.6, action: 'edit' }).entry.at, 13, '小数时间戳取整');
eq(H.normalize({ author: 'a', at: -1, action: 'edit' }).code, 'E_TIME', '负时间戳被拒');
eq(H.normalize({ author: 'a', at: '100', action: 'edit' }).code, 'E_TIME', '字符串时间戳被拒');
eq(H.normalize({ author: 'a', action: 'edit' }, { requireAt: true }).code, 'E_TIME', 'requireAt 下缺 at 被拒');
eq(H.normalize({ author: 'a', at: 1, action: 'party' }).code, 'E_ACTION', '未知动作被拒');
eq(H.normalize({ author: 'a', at: 1 }).code, 'E_ACTION', '缺动作被拒');
eq(H.normalize(null).code, 'E_ENTRY', 'null 条目被拒');
eq(H.normalize([]).code, 'E_ENTRY', '数组条目被拒');
eq(H.normalize({ author: 'a', at: 1, action: 'edit', op: 5 }).code, 'E_OP', '非字符串 op 被拒');
eq(H.normalize({ author: 'a', at: 1, action: 'edit', note: 5 }).code, 'E_NOTE', '非字符串 note 被拒');
eq(H.normalize({ author: 'a', at: 1, action: 'edit', note: 'y'.repeat(200) }).entry.note.length, 120, '超长备注截到 120 字');
eq(H.normalize({ author: 'a', at: 1, action: 'edit', op: 'z'.repeat(80) }).entry.op.length, 64, '超长 op 截到 64 字');

/* ── 组 2：追加（零改写 / 幂等 / 时间单调 / 上限） ─ */
const empty = [];
const r1 = H.append(empty, { author: 'a', at: 100, action: 'create' });
ok(r1.ok, '首笔追加成功');
eq(r1.code, 'OK', '首笔 code=OK');
eq(r1.list.length, 1, '首笔后长度 1');
eq(empty.length, 0, '输入数组零改写');
ok(r1.list !== empty, '返回新数组');

const base = r1.list;
const r2 = H.append(base, { author: 'b', at: 200, action: 'place' });
eq(r2.list.length, 2, '第二笔追加');
eq(base.length, 1, '旧数组不被就地修改');
eq(r2.list[1].action, 'place', '追加顺序为写入顺序');

const r3 = H.append(r2.list, { author: 'c', at: 150, action: 'edit' });
eq(r3.entry.at, 200, '回拨的时间被夹到上一笔');
ok(r3.clamped === true, '夹取有显式标记');
eq(r3.list.length, 3, '夹取仍落笔');

const r4 = H.append(r3.list, { author: 'd', at: 300, action: 'place', op: 'op-1' });
eq(r4.entry.op, 'op-1', 'op 落在条目上');
const r5 = H.append(r4.list, { author: 'd', at: 400, action: 'place', op: 'op-1' });
eq(r5.code, 'REPLAY', '同 op 重放不重复落笔');
ok(r5.list === r4.list, '重放返回原数组');
eq(r5.list.length, r4.list.length, '重放长度不变');
ok(r5.duplicate === true, '重放有显式标记');

const r6 = H.append(r4.list, { author: '  ', at: 500, action: 'place' });
ok(r6.ok === false, '坏条目追加失败');
eq(r6.code, 'E_AUTHOR', '坏条目带回错误码');
eq(r6.list.length, r4.list.length, '坏条目零副作用');
eq(r6.entry, null, '失败不产出条目');

let big = [];
for (let i = 0; i < 205; i++) big = H.append(big, { author: 'a', at: i + 1, action: 'edit' }).list;
eq(big.length, 200, '超出上限只保留 200 笔');
eq(big[0].at, 6, '裁掉的是最旧的 5 笔');
eq(big[199].at, 205, '最新一笔仍在尾部');
const rT = H.append(big, { author: 'a', at: 999, action: 'edit' });
eq(rT.code, 'TRIMMED', '触顶追加标记 TRIMMED');
eq(rT.trimmed, 1, 'TRIMMED 记录裁掉笔数');
eq(rT.list.length, 200, '触顶后仍为 200 笔');
eq(rT.list[199].at, 999, '新笔落在尾部');

const plotWrite = {};
const rw = H.record(plotWrite, { author: 'a', at: 7, action: 'create' });
ok(rw.ok, 'record 写入地块成功');
eq(plotWrite.history.length, 1, 'record 落到 plot.history');
eq(H.record(null, { author: 'a', at: 1, action: 'create' }).code, 'E_PLOT', 'record 拒绝非法地块');

const messyPlot = { history: [{ author: '', at: -1, action: 'party' }, { author: 'a', at: 5, action: 'edit' }] };
const rMessy = H.record(messyPlot, { author: 'b', at: 10, action: 'place' });
ok(rMessy.ok, 'record 可在脏年轮上落笔');
eq(messyPlot.history.length, 2, 'record 落笔前清掉坏条目');
eq(messyPlot.history[0].action, 'edit', 'record 保留合法旧笔迹');
eq(messyPlot.history[1].action, 'place', 'record 新笔落在尾部');

const plotReplay = { history: [{ author: 'a', at: 1, action: 'edit', op: 'k' }] };
const beforeReplay = plotReplay.history;
const rReplay = H.record(plotReplay, { author: 'a', at: 2, action: 'edit', op: 'k' });
eq(rReplay.code, 'REPLAY', 'record 同 op 重放');
ok(plotReplay.history === beforeReplay, '重放不改写地块');

/* ── 组 3：读取接口 ─────────────────────────────── */
const source = {
  id: 'city-01/p-0001',
  history: [
    { author: '张三', at: 1000, action: 'create', op: 'c1' },
    { author: '张三', at: 2000, action: 'place', note: '树' },
    { author: '', at: 2100, action: 'place' },
    { author: '李四', at: 2200, action: 'party' },
    { author: '李四', at: 2300, action: 'submit' },
    { author: '王五', at: 2400, action: 'publish', op: 'p1' }
  ]
};
const rd = H.read(source);
eq(rd.length, 4, 'read 跳过坏条目');
eq(source.history.length, 6, 'read 不改输入');
ok(rd[0] !== source.history[0], 'read 返回规范化副本');
eq(rd[3].action, 'publish', 'read 保持原顺序');
eq(H.read(null).length, 0, 'read(null) 为空');
eq(H.read({}).length, 0, '无 history 为空');
eq(H.read({ history: 'x' }).length, 0, 'history 非数组为空');
eq(H.read({ history: [{ author: 'a', action: 'edit' }] }).length, 0, '缺 at 的条目读取时被跳过');

const disordered = {
  history: [
    { author: 'a', at: 500, action: 'edit', op: 'x' },
    { author: 'a', at: 100, action: 'edit' },
    { author: 'b', at: 300, action: 'edit', op: 'x' }
  ]
};
const rdOrder = H.read(disordered);
eq(rdOrder.length, 2, 'read 丢弃重复 op 的条目');
eq(rdOrder[0].at, 500, 'read 保留先到的 op 条目');
eq(rdOrder[1].at, 500, 'read 把回拨时间夹到上一笔');

const many = { history: [] };
for (let i = 0; i < 205; i++) many.history.push({ author: 'a', at: i + 1, action: 'edit' });
eq(H.read(many).length, 200, 'read 只保留最近 200 笔');
eq(H.read(many)[0].at, 6, 'read 裁掉最旧的 5 笔');
eq(many.history.length, 205, 'read 裁剪不改输入数组');

eq(H.recent(source, 2).length, 2, 'recent 数量受 n 限制');
eq(H.recent(source, 2)[0].at, 2400, 'recent 最新在前');
eq(H.recent(source, 2)[1].at, 2300, 'recent 次新在后');
eq(H.recent(source).length, 4, 'recent 缺省取 5 笔（不足则全取）');
eq(H.recent(source)[0].action, 'publish', 'recent 首项是最后一笔');

eq(H.latest(source, 'place').at, 2000, 'latest 按动作取最后一笔');
eq(H.latest(source).at, 2400, 'latest 无过滤取最后一笔');
eq(H.latest(source, 'remove'), null, 'latest 找不到返回 null');

eq(H.filter(source, { author: '张三' }).length, 2, 'filter 按作者');
eq(H.filter(source, { action: 'publish' }).length, 1, 'filter 按动作');
eq(H.filter(source, { since: 2300 }).length, 2, 'filter 按时间下界');
eq(H.filter(source, { until: 2000 }).length, 2, 'filter 按时间上界');
eq(H.filter(source, { op: 'p1' }).length, 1, 'filter 按幂等键');

const st = H.stats(source);
eq(st.total, 4, 'stats 只统计合法条目');
eq(st.first, 1000, 'stats 首笔时间');
eq(st.last, 2400, 'stats 末笔时间');
eq(st.span, 1400, 'stats 时间跨度');
eq(st.actions.place, 1, 'stats 按动作计数');
eq(st.actions.publish, 1, 'stats 记录入世');
eq(st.authors['张三'], 2, 'stats 按作者计数');
eq(H.stats([]).total, 0, '空年轮 stats.total=0');
eq(H.stats([]).span, 0, '空年轮跨度为 0');

ok(/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(H.formatAt(1700000000000)), 'formatAt 输出 YYYY-MM-DD HH:mm');
eq(H.formatAt(-1), '—', '非法时间显示占位符');
const line = H.format(H.latest(source, 'publish'));
ok(line.indexOf('「入世」') === 0, 'format 以动作标签开头');
ok(line.indexOf('王五') > 0, 'format 含作者');
ok(line.indexOf(H.formatAt(2400)) > 0, 'format 含时间');
eq(H.format(null), '', 'format(null) 为空串');

/* ── 组 4：契约（schema / 常量 / 机检） ─────────── */
const SCHEMA = readJson('plot.schema.json');
const HST = SCHEMA.properties.history;
ok(!!HST, 'plot schema 含 history 字段');
eq(HST.type, 'array', 'history 是数组');
eq(HST.maxItems, H.MAX_ENTRIES, 'schema 上限与模块一致');
eq(HST.items.additionalProperties, false, 'history 条目拒绝未知字段');
eq(HST.items.required.join(','), 'author,at,action', 'history 必填 author/at/action');
eq(HST.items.properties.action.enum.join(','), H.ACTIONS.join(','), 'schema 动作枚举与模块一致');
eq(HST.items.properties.author.maxLength, H.MAX_AUTHOR, 'schema 作者上限一致');
eq(HST.items.properties.note.maxLength, H.MAX_NOTE, 'schema 备注上限一致');
eq(HST.items.properties.op.maxLength, H.MAX_OP, 'schema 幂等键上限一致');
eq((SCHEMA.required || []).length, 10, '既有 10 个必填项未变');
eq(SCHEMA.additionalProperties, false, 'schema 仍拒绝未知字段');
ok(!('assets' in SCHEMA), '资产注册表未混入 plot schema');
eq(RING_ACTIONS.join(','), H.ACTIONS.join(','), '规则常量动作枚举同步');
eq(MAX_RING, H.MAX_ENTRIES, '规则常量上限同步');
eq(MAX_RING_AUTHOR, H.MAX_AUTHOR, '规则常量作者上限同步');
eq(MAX_RING_NOTE, H.MAX_NOTE, '规则常量备注上限同步');
eq(MAX_RING_OP, H.MAX_OP, '规则常量幂等键上限同步');

const registry = loadRegistry();
const plugins = await loadPlugins();
const clean = readJson('test/cases/good/good-l0-room.json');
clean.history = H.read(source);
const rClean = await validatePlot(clean, { registry, plugins });
ok(rClean.ok, '带合法年轮的地块通过机检');
ok(!rClean.issues.some(function (i) { return i.code === 'S012'; }), '合法年轮不触 S012');

const dirty = JSON.parse(JSON.stringify(clean));
dirty.history.push({ author: 'a', at: 2300, action: 'publish', op: 'p1' });
const rDirty = await validatePlot(dirty, { registry, plugins });
ok(rDirty.errors.some(function (e) { return e.code === 'S012'; }), '时间回拨 / op 重复触发 S012');

const noHistory = readJson('test/cases/good/good-l0-room.json');
const rNone = await validatePlot(noHistory, { registry, plugins });
ok(rNone.ok, '未带年轮的旧地块仍通过机检');
ok(!rNone.issues.some(function (i) { return i.code === 'S012'; }), '旧地块不产生 S012');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
