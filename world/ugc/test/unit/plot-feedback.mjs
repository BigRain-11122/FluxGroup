#!/usr/bin/env node
/**
 * M36 反馈收集单测（L1 unit）
 * 直接加载演示层同一份 plot-feedback.js，验证：
 *   - 表与入口：三种入口 / 举报理由 / 地块编号口径 / 边界常量 / 自检
 *   - 记录与去重：点赞、举报、文字反馈的校验、去重、force、显式时间
 *   - 列表与统计：筛选 / 排序 / 分页 / 单地块聚合 / 入口可用性
 *   - 处置与持久化：settle、dump / restore、坏存档清洗、上限裁剪、冷却、重置
 *   - 契约与接线：schema / 注册表未删字段、页面加载顺序、ui.js 接线、旁路账
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const T = require(path.join(ROOT, 'demo', 'js', 'plot-feedback.js'));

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

const keyOf = (rows, key) => rows.map(function (r) { return r[key]; }).join(',');

/* ── 组 1：表与入口 ───────────────────────────── */
eq(T.SCHEMA, 'flux.feedback/1', '模块声明 flux.feedback/1');
eq(T.KINDS.join(','), 'like,report,text', '三种入口顺序固定');
eq(T.KINDS.length, 3, '入口共三种');
eq(T.KIND_LABELS.like, '点赞', '点赞标签');
eq(T.KIND_LABELS.report, '举报', '举报标签');
eq(T.KIND_LABELS.text, '文字反馈', '文字反馈标签');
eq(T.KIND_HINTS.report, '内容不合规就告诉平台', '举报提示');
eq(T.REASON_KEYS.join(','), 'spam,abuse,fake,broken,other', '举报理由顺序固定');
eq(T.REASON_KEYS.length, 5, '举报理由共五种');
eq(T.REASONS.length, 5, '理由表与键一致');
eq(T.REASONS[0].key, 'spam', '首条理由键');
eq(T.REASONS[0].label, '垃圾广告', '首条理由标签');
eq(T.REASON_LABELS.broken, '坏图 / 穿模', '坏图理由标签');
eq(T.reasonLabel('other'), '其他', '理由标签可回显');
eq(T.reasonLabel('nope'), '', '未知理由没有标签');

eq(T.ENTRIES.length, 3, '入口表三条');
eq(keyOf(T.entries(), 'key'), 'like,report,text', '入口键与 kind 对齐');
eq(keyOf(T.entries(), 'label'), '点赞,举报,文字反馈', '入口标签');
eq(T.entries()[0].hint, '喜欢这块地就点个赞', '入口提示');

eq(T.kindOf('like'), 'like', '合法 kind 原样返回');
eq(T.kindOf('nope'), '', '未知 kind 返回空');
eq(T.kindLabel('text'), '文字反馈', 'kind 标签可回显');
eq(T.kindLabel('nope'), '', '未知 kind 没有标签');
eq(T.targetOf(' city-01/p-0001 '), 'city-01/p-0001', '地块编号去空白后合法');
eq(T.targetOf('city-01/p-0001#r-main'), '', '带房间尾缀不是地块目标');
eq(T.targetOf('CITY-01/p-0001'), '', '编号必须小写');
eq(T.targetOf('city-01/p-1'), '', '编号必须四位');
eq(T.targetOf('bad'), '', '随便字符串不是目标');
eq(T.byOf('  小林  '), '小林', '反馈人去空白');
eq(T.byOf('x'.repeat(80)).length, 24, '反馈人截到 24 字');

eq(T.MAX_TEXT, 200, '文字反馈上限 200 字');
eq(T.MAX_NOTE, 120, '补充说明上限 120 字');
eq(T.MAX_BY, 24, '反馈人上限 24 字');
eq(T.MAX_AMOUNT, 99, '单次点赞上限 99');
eq(T.DEFAULT_MAX, 100, '账本默认上限 100');
eq(T.LIMIT_MAX, 500, '账本硬上限 500');
eq(T.DEFAULT_LIMIT, 20, '列表默认每页 20');
eq(T.MAX_LIMIT, 200, '列表每页上限 200');
eq(T.REPORT_STATUS.join(','), 'open,resolved,dismissed', '举报三态');
eq(T.TEXT_STATUS.join(','), 'new,read,dismissed', '文字反馈三态');
eq(T.STATUS_LABELS.open, '待处理', '待处理标签');
eq(T.STATUS_LABELS.read, '已读', '已读标签');

eq(T.selfCheck().ok, true, '表自检全绿');
eq(T.selfCheck().code, 'OK', '表自检返回 OK');
eq(T.selfCheck().kinds, 3, '自检统计三种入口');
eq(T.selfCheck().reasons, 5, '自检统计五种理由');
eq(T.selfCheck().issues.length, 0, '自检零问题');

/* ── 组 2：记录与去重 ─────────────────────────── */
let now = 1000;
const ib = T.createInbox({ now: function () { return now; } });

const like1 = ib.add({ kind: 'like', target: 'city-01/p-0002', by: ' 小林 ' });
eq(like1.ok, true, '点赞落账');
eq(like1.code, 'ADDED', '首次点赞 ADDED');
eq(like1.entry.id, 'f-0001', '点赞编号从 f-0001 起');
eq(like1.entry.kind, 'like', '记录带 kind');
eq(like1.entry.kindLabel, '点赞', '记录带 kind 标签');
eq(like1.entry.target, 'city-01/p-0002', '记录带地块目标');
eq(like1.entry.by, '小林', '记录带净化后的反馈人');
eq(like1.entry.at, 1000, '记录带注入时钟');
eq(like1.entry.status, 'logged', '点赞状态为已记录');
eq(like1.entry.statusLabel, '已记录', '点赞状态标签');
eq(like1.entry.amount, 1, '点赞默认一次');
eq(like1.entry.label, '点赞 · city-01/p-0002', '点赞一行摘要');

eq(ib.add({ kind: 'share', target: 'city-01/p-0002', by: 'a' }).code, 'E_KIND', '未知入口被拒');
eq(ib.add({ kind: 'like', target: 'city-01/p-2', by: 'a' }).code, 'E_TARGET', '目标编号不合法被拒');
eq(ib.add({ kind: 'like', target: 'CITY-01/p-0002', by: 'a' }).code, 'E_TARGET', '目标编号大写被拒');
eq(ib.add({ kind: 'like', target: 'city-01/p-0002', by: '   ' }).code, 'E_BY', '空反馈人被拒');
eq(ib.add({ kind: 'like', target: 'city-01/p-0002', by: 'a', amount: 0 }).code, 'E_AMOUNT', '零次点赞被拒');
eq(ib.add({ kind: 'like', target: 'city-01/p-0002', by: 'a', amount: 100 }).code, 'E_AMOUNT', '超过 99 次被拒');
eq(ib.add({ kind: 'like', target: 'city-01/p-0002', by: 'a', amount: 2.5 }).code, 'E_AMOUNT', '小数点赞被拒');

now = 2000;
const like2 = ib.add({ kind: 'like', target: 'city-01/p-0002', by: '小林', amount: 3 });
eq(like2.ok, true, '批量点赞落账');
eq(like2.entry.id, 'f-0002', '编号递增');
eq(like2.entry.amount, 3, '点赞次数保留');
eq(like2.entry.label, '点赞 · city-01/p-0002 ×3', '多次点赞摘要带倍数');

now = 3000;
eq(ib.add({ kind: 'report', target: 'city-01/p-0002', by: '小林' }).code, 'E_REASON', '缺举报理由被拒');
eq(ib.add({ kind: 'report', target: 'city-01/p-0002', by: '小林', reason: 'nope' }).code, 'E_REASON', '理由不在白名单被拒');
const rep1 = ib.add({ kind: 'report', target: 'city-01/p-0002', by: '小林', reason: 'spam', note: '刷屏' });
eq(rep1.ok, true, '举报落账');
eq(rep1.entry.id, 'f-0003', '举报编号递增');
eq(rep1.entry.status, 'open', '举报初始为待处理');
eq(rep1.entry.statusLabel, '待处理', '举报状态标签');
eq(rep1.entry.reason, 'spam', '举报理由保留');
eq(rep1.entry.reasonLabel, '垃圾广告', '举报理由标签');
eq(rep1.entry.note, '刷屏', '举报补充保留');
eq(rep1.entry.label, '举报 · 垃圾广告', '举报一行摘要');

now = 4000;
eq(ib.add({ kind: 'report', target: 'city-01/p-0002', by: '小林', reason: 'spam' }).code, 'DUP', '同人同理由未结举报去重');
eq(ib.add({ kind: 'report', target: 'city-01/p-0002', by: 'bob', reason: 'spam' }).ok, true, '换人可举报同一理由');
eq(ib.add({ kind: 'report', target: 'city-01/p-0002', by: '小林', reason: 'abuse' }).ok, true, '同人可举报另一理由');
const repForce = ib.add({ kind: 'report', target: 'city-01/p-0002', by: '小林', reason: 'spam', force: true });
eq(repForce.ok, true, 'force 可重复举报');
eq(repForce.entry.id, 'f-0006', 'force 记录编号递增');

now = 5000;
eq(ib.add({ kind: 'text', target: 'city-01/p-0002', by: '小林' }).code, 'E_TEXT', '缺正文被拒');
eq(ib.add({ kind: 'text', target: 'city-01/p-0002', by: '小林', text: '   ' }).code, 'E_TEXT', '空白正文被拒');
eq(ib.add({ kind: 'text', target: 'city-01/p-0002', by: '小林', text: 'x'.repeat(201) }).code, 'E_LONG', '超长正文被拒');
const txt1 = ib.add({ kind: 'text', target: 'city-01/p-0002', by: '小林', text: '按钮太小', note: '首页' });
eq(txt1.ok, true, '文字反馈落账');
eq(txt1.entry.id, 'f-0007', '文字反馈编号递增');
eq(txt1.entry.status, 'new', '文字反馈初始未读');
eq(txt1.entry.statusLabel, '未读', '未读状态标签');
eq(txt1.entry.text, '按钮太小', '正文保留');
eq(txt1.entry.note, '首页', '补充保留');
eq(txt1.entry.label, '反馈 · 按钮太小', '文字反馈一行摘要');
eq(ib.add({ kind: 'text', target: 'city-01/p-0002', by: '小林', text: '按钮太小' }).code, 'DUP', '同人同句去重');
eq(ib.add({ kind: 'text', target: 'city-01/p-0002', by: '小林', text: '按钮太小', force: true }).ok, true, 'force 可重复同句');
now = 5200;
eq(ib.add({ kind: 'text', target: 'city-01/p-0002', by: '小林', text: '入口难找' }).ok, true, '同人可写另一句');
eq(ib.add({ kind: 'text', target: 'city-01/p-0002', by: '小林', text: '入口难找', note: 'x'.repeat(121) }).code, 'E_NOTE', '补充超长被拒');

const s2 = ib.stats();
eq(s2.total, 9, '本轮共九条记录');
eq(s2.likes, 2, '点赞两条');
eq(s2.likeAmount, 4, '点赞折算四次');
eq(s2.reports, 4, '举报四条');
eq(s2.openReports, 4, '四条举报都待处理');
eq(s2.texts, 3, '文字反馈三条');
eq(s2.targets, 1, '只涉及一块地');
eq(s2.lastAt, 5200, '最后时间取最新一条');
eq(s2.byKind.like, 2, '按入口统计点赞');
eq(s2.byKind.report, 4, '按入口统计举报');
eq(s2.byKind.text, 3, '按入口统计文字反馈');

const fixed = ib.add({ kind: 'text', target: 'city-01/p-0002', by: 'bob', text: '独立时间', at: 50 });
eq(fixed.ok, true, '显式时间可落账');
eq(fixed.entry.id, 'f-0010', '显式时间记录编号递增');
eq(fixed.entry.at, 50, '显式时间优先于注入时钟');
eq(ib.stats().lastAt, 5200, '旧时间不拉低最新时间');

/* ── 组 3：列表与统计 ─────────────────────────── */
let clock = 0;
const board = T.createInbox({ now: function () { return clock; } });
clock = 100; board.add({ kind: 'like', target: 'city-01/p-0001', by: 'ann' });
clock = 200; board.add({ kind: 'report', target: 'city-01/p-0001', by: 'bob', reason: 'spam' });
clock = 300; board.add({ kind: 'text', target: 'city-01/p-0002', by: 'ann', text: '入口难找' });
clock = 400; board.add({ kind: 'report', target: 'city-01/p-0001', by: 'ann', reason: 'abuse' });
clock = 500; board.add({ kind: 'like', target: 'city-01/p-0002', by: 'cid', amount: 2 });

const sb = board.stats();
eq(sb.total, 5, '统计五条记录');
eq(sb.likes, 2, '统计点赞两条');
eq(sb.likeAmount, 3, '统计点赞折算三次');
eq(sb.reports, 2, '统计举报两条');
eq(sb.openReports, 2, '统计待处理两条');
eq(sb.texts, 1, '统计文字反馈一条');
eq(sb.targets, 2, '统计涉及两块地');
eq(sb.lastAt, 500, '统计最新时间');

const all = board.list();
eq(all.schema, 'flux.feedback/1', '列表带 schema');
eq(all.total, 5, '默认列表总数');
eq(all.shown, 5, '默认列表全出');
eq(all.hasMore, false, '默认列表没有更多');
eq(all.rows[0].id, 'f-0005', '默认列表新→旧首条');
eq(all.rows[4].id, 'f-0001', '默认列表新→旧末条');
eq(all.rows[0].kindLabel, '点赞', '列表行带入口标签');
eq(all.rows[0].statusLabel, '已记录', '列表行带状态标签');

const reps = board.list({ kind: 'report' });
eq(reps.total, 2, '按举报筛选两条');
eq(reps.rows[0].by, 'ann', '举报筛选按时间倒序');
eq(reps.rows[0].reasonLabel, '攻击辱骂', '举报筛选带理由标签');
const likes = board.list({ kind: 'like' });
eq(likes.total, 2, '按点赞筛选两条');
eq(likes.rows[0].amount, 2, '批量点赞保留次数');
eq(likes.rows[1].amount, 1, '单次点赞次数为一');
eq(board.list({ target: 'city-01/p-0002' }).total, 2, '按地块筛选两条');
eq(keyOf(board.list({ target: 'city-01/p-0002' }).rows, 'id'), 'f-0005,f-0003', '按地块筛选取新→旧');
eq(board.list({ status: 'open' }).total, 2, '按待处理筛选两条');
eq(board.list({ status: 'logged' }).total, 2, '按已记录筛选两条');
eq(board.list({ by: 'ann' }).total, 3, '按反馈人筛选三条');
eq(board.list({ q: '入口' }).total, 1, '关键词命中正文');
eq(board.list({ q: '入口' }).rows[0].id, 'f-0003', '关键词命中行');
eq(board.list({ q: '垃圾' }).total, 1, '关键词命中理由标签');
eq(board.list({ limit: 2 }).shown, 2, '分页只出两条');
eq(board.list({ limit: 2 }).hasMore, true, '分页标记还有更多');
eq(keyOf(board.list({ limit: 2 }).rows, 'id'), 'f-0005,f-0004', '分页首屏顺序');
eq(board.list({ limit: 2, offset: 4 }).shown, 1, '第二页剩一条');
eq(board.list({ limit: 2, offset: 4 }).hasMore, false, '末页没有更多');
eq(board.list({ limit: 2, offset: 4 }).rows[0].id, 'f-0001', '末页最后一条');
eq(board.list({ offset: 10 }).shown, 0, '越界偏移没有行');
eq(board.list({ limit: 0 }).shown, 5, '零上限回落默认页');
eq(board.list({ target: 'bad' }).code, 'E_TARGET', '列表非法目标带错误码');
eq(board.list({ target: 'bad' }).total, 0, '列表非法目标零行');

const fp1 = board.forPlot('city-01/p-0001');
eq(fp1.ok, true, '单地块聚合可用');
eq(fp1.target, 'city-01/p-0001', '单地块回显目标');
eq(fp1.likes, 1, '单地块点赞一条');
eq(fp1.likeAmount, 1, '单地块点赞折算一次');
eq(fp1.reports, 2, '单地块举报两条');
eq(fp1.openReports, 2, '单地块待处理两条');
eq(fp1.texts, 0, '单地块没有文字反馈');
eq(fp1.lastAt, 400, '单地块最新时间');
eq(fp1.entries.length, 3, '单地块三条记录');
eq(fp1.entries[0].id, 'f-0004', '单地块记录新→旧');
const fp2 = board.forPlot('city-01/p-0002');
eq(fp2.likes, 1, '第二块点赞一条');
eq(fp2.likeAmount, 2, '第二块点赞折算两次');
eq(fp2.texts, 1, '第二块文字反馈一条');
eq(fp2.lastAt, 500, '第二块最新时间');
eq(fp2.entries.length, 2, '第二块两条记录');
eq(board.forPlot('bad').ok, false, '非法地块聚合被拒');

const av1 = board.available('city-01/p-0001', 'bob');
eq(av1.ok, true, '入口可用性可用');
eq(av1.target, 'city-01/p-0001', '入口可用性回显目标');
eq(av1.by, 'bob', '入口可用性回显反馈人');
eq(av1.entries.length, 3, '入口可用性三条');
eq(av1.entries[0].key, 'like', '入口顺序点赞第一');
eq(av1.entries[0].note, '已记录 1 次', '点赞带已记录次数');
eq(av1.entries[1].key, 'report', '入口顺序举报第二');
eq(av1.entries[1].enabled, false, '已有待处理举报时禁用');
eq(av1.entries[1].note, '已有待处理举报', '禁用理由');
eq(av1.entries[2].key, 'text', '入口顺序文字反馈第三');
eq(av1.entries[2].enabled, true, '文字反馈恒可用');
eq(board.available('city-01/p-0001', 'cid').entries[1].enabled, true, '他人没有举报时可举报');
eq(board.available('city-01/p-0002', 'ann').entries[1].enabled, true, '没有举报的地块可举报');
eq(board.available('bad', 'ann').ok, false, '非法地块入口不可用');
eq(board.available('bad', 'ann').entries.length, 0, '非法地块入口为空');

/* ── 组 4：处置与持久化 ───────────────────────── */
eq(board.settle('f-9999', 'resolve').code, 'E_ID', '未知编号处置被拒');
eq(board.settle('f-0001', 'resolve').code, 'E_STATE', '点赞不可处置');

const st1 = board.settle('f-0002', 'resolve');
eq(st1.ok, true, '举报可结案');
eq(st1.code, 'SETTLED', '结案返回 SETTLED');
eq(st1.entry.status, 'resolved', '举报结案状态');
eq(st1.entry.statusLabel, '已处理', '结案状态标签');
eq(board.settle('f-0002', 'resolve').code, 'REPEAT', '重复结案幂等');
eq(board.settle('f-0004', 'dismiss').code, 'SETTLED', '举报可忽略');
eq(board.settle('f-0004', 'read').code, 'E_ACTION', '举报不接受已读动作');
eq(board.stats().openReports, 0, '处置后没有待处理举报');
eq(board.available('city-01/p-0001', 'bob').entries[1].enabled, true, '结案后可再次举报');

const st3 = board.settle('f-0003', 'read');
eq(st3.code, 'SETTLED', '文字反馈可标已读');
eq(st3.entry.status, 'read', '文字反馈已读状态');
eq(st3.entry.statusLabel, '已读', '文字反馈已读标签');
eq(board.settle('f-0003', 'read').code, 'REPEAT', '重复已读幂等');
eq(board.settle('f-0003', 'nope').code, 'E_ACTION', '未知处置动作被拒');
eq(board.settle('f-0003', 'resolve').code, 'E_ACTION', '文字反馈不接受结案动作');

const saved = JSON.parse(JSON.stringify(board.dump()));
eq(saved.schema, 'flux.feedback/1', 'dump 带 schema 标记');
eq(saved.entries.length, 5, 'dump 保留五条');
ok(JSON.stringify(board.dump()).indexOf('"schema":"flux.feedback/1"') >= 0, 'dump 是纯 JSON');
ok(JSON.stringify(board.dump()).indexOf('constructor') < 0, 'dump 不含函数痕迹');

const copy = T.createInbox({ saved: saved });
eq(copy.stats().total, 5, '恢复后条数一致');
eq(copy.stats().openReports, 0, '恢复后处置状态一致');
eq(copy.stats().byKind.report, 2, '恢复后举报统计一致');
eq(copy.list().rows[0].id, 'f-0005', '恢复后排序一致');
eq(copy.settle('f-0003', 'read').code, 'REPEAT', '恢复后已读仍幂等');
eq(copy.settle('f-0002', 'resolve').code, 'REPEAT', '恢复后结案仍幂等');
eq(copy.forPlot('city-01/p-0001').lastAt, 400, '恢复后单地块聚合一致');

const snap = board.state();
snap.entries.length = 0;
eq(board.list().total, 5, 'state 快照改不动账本');

eq(T.createInbox({ saved: 'nope' }).stats().total, 0, '坏字符串存档不炸');
eq(T.createInbox({ saved: { entries: 'x' } }).stats().total, 0, '坏 entries 不炸');
eq(T.createInbox({ saved: [] }).stats().total, 0, '数组存档不炸');

const evil = T.createInbox({ saved: { entries: [
  null, 7, {},
  { id: 'f-0001', kind: 'like', target: 'bad', by: 'x', at: 1 },
  { id: 'f-0002', kind: 'report', target: 'city-01/p-0001', by: 'x', at: 2, reason: 'nope' },
  { id: 'f-0003', kind: 'text', target: 'city-01/p-0001', by: 'x', at: 3, text: '' },
  { id: 'f-0004', kind: 'like', target: 'city-01/p-0001', by: 'x', at: 4, amount: 0 },
  { id: 'f-0004', kind: 'like', target: 'city-01/p-0001', by: 'y', at: 5 },
  { id: 'f-0005', kind: 'text', target: 'city-01/p-0001', by: 'x', at: 6, text: 'ok', status: 'weird' }
] } });
eq(evil.list().total, 2, '邪值存档只留合法两条');
eq(keyOf(evil.list().rows, 'id'), 'f-0005,f-0004', '合法记录按新→旧');
eq(evil.list().rows[0].status, 'new', '未知状态归未读');
eq(evil.list().rows[1].amount, 1, '零次点赞被夹到一次');
eq(evil.list().rows[1].by, 'x', '重复编号只留先到');

let tick = 1000;
const cd = T.createInbox({ now: function () { return tick; }, cooldown: 5000 });
eq(cd.like('city-01/p-0001', { by: 'ann' }).ok, true, '冷却内首次点赞放行');
tick = 2000;
eq(cd.like('city-01/p-0001', { by: 'ann' }).code, 'THROTTLED', '冷却内再次点赞被限流');
tick = 7000;
eq(cd.like('city-01/p-0001', { by: 'ann' }).code, 'ADDED', '冷却过后放行');
tick = 7100;
eq(cd.like('city-01/p-0001', { by: 'ann', force: true }).code, 'ADDED', 'force 绕过冷却');
tick = 7200;
eq(cd.like('city-01/p-0001', { by: 'bob' }).code, 'ADDED', '换人不受冷却影响');
eq(cd.list().total, 4, '冷却账本四条');

let stamp = 0;
const small = T.createInbox({ now: function () { return ++stamp; }, max: 3 });
small.like('city-01/p-0001', { by: 'u1' });
small.like('city-01/p-0001', { by: 'u2' });
small.like('city-01/p-0001', { by: 'u3' });
eq(small.like('city-01/p-0001', { by: 'u4' }).code, 'ADDED_TRIMMED', '超上限标记裁剪');
small.like('city-01/p-0001', { by: 'u5' });
eq(small.list().total, 3, '上限只留三条');
eq(keyOf(small.list().rows, 'id'), 'f-0005,f-0004,f-0003', '裁剪只裁最旧');
eq(small.list().rows[0].by, 'u5', '裁剪后最新记录保留');
small.reset();
eq(small.list().total, 0, '重置清空账本');
eq(small.stats().likes, 0, '重置后点赞归零');
eq(small.stats().lastAt, null, '重置后没有最新时间');

/* ── 组 5：契约与接线 ─────────────────────────── */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
eq(schema.properties.content.maxItems, 200, 'content 上限未被收紧');
eq(schema.additionalProperties, false, '地块根字段仍封闭');
ok(!JSON.stringify(schema).includes('flux.feedback'), 'schema 不新增反馈字段');
ok(!JSON.stringify(schema).includes('"feedback"'), 'schema 不出现 feedback 字段名');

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

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-feedback.js');
ok(tag > 0, '页面加载 plot-feedback.js');
ok(tag > html.indexOf('js/plot-discover.js'), '反馈模块在发现模块之后加载');
ok(tag < html.indexOf('js/ui.js'), '反馈模块先于 ui.js 加载');
for (const id of [
  'feedbackEntries', 'fbStats', 'fbReason', 'fbNote', 'fbText',
  'fbSummary', 'fbList', 'btnFbLike', 'btnFbReportSend', 'btnFbText'
]) {
  ok(html.includes('id="' + id + '"'), '页面含反馈元素 #' + id);
}

const src = readText('demo/js/plot-feedback.js');
ok(!src.includes('getElementById'), '反馈模块零 DOM');
ok(!src.includes('require('), '反馈模块零 require 依赖');
ok(!src.includes('localStorage'), '反馈模块不直读存储');
ok(src.includes('root.UGC.plotFeedback'), '浏览器侧挂到 UGC.plotFeedback');
ok(src.includes('flux.feedback/1'), '模块声明 flux.feedback/1');

const uiSrc = readText('demo/js/ui.js');
for (const fn of [
  'UI.loadFeedback', 'UI.saveFeedback', 'UI.feedbackAdd', 'UI.fbLike',
  'UI.fbReport', 'UI.fbText', 'UI.renderFeedback', 'UI.openFeedback'
]) ok(uiSrc.includes(fn), 'ui.js 含 ' + fn);
ok(uiSrc.includes("UI.feedbackKey = 'ugc.feedback.v1'"), '反馈账落在 ugc.feedback.v1');
ok(uiSrc.includes("UI.feedbackAdd({ kind: 'like' })"), '点赞经反馈账留痕');
ok(uiSrc.includes("document.querySelectorAll('#feedbackEntries .fb-entry')"), '发现页三入口已接线');
ok(uiSrc.includes('UI.openFeedback(b.dataset.feedback)'), '入口点击走 openFeedback');

const ioSrc = readText('demo/js/io.js');
ok(!ioSrc.includes('plotFeedback'), '反馈账不进导入导出（io.js 零改动）');
ok(!ioSrc.includes('flux.feedback'), 'io.js 不引用反馈模块');

/* ── 汇总 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
