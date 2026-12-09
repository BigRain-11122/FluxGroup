#!/usr/bin/env node
/**
 * M13 年轮回看单测（L1 unit）
 * 直接加载演示层同一份 plot-timeline.js，验证：
 *   - 年轮读取与净化（宽容、只读、上限）
 *   - 时间线：按天分组 + 30 分钟静默窗切会话
 *   - 前任痕迹：别人动手留痕、位置确定、唯一、可开关、不吞行政动作
 *   - 摘要 / 格式化 / 时间闭环
 *   - schema / 契约基线 / 页面与接线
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

const TL = require(path.join(DIR, 'plot-timeline.js'));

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

const MIN = 60 * 1000;
const HOUR = 60 * MIN;
// 用本地时间构造，日键 / 时钟断言与时区无关
const at = (d, h, m) => new Date(2026, 11, d, h, m || 0, 0, 0).getTime();
const D2 = 2;
const D3 = 3;
const T0 = at(D2, 9, 0);

const E = (author, when, action, extra) =>
  Object.assign({ author, at: when, action }, extra || {});

/* ── 组 1：读取与净化 ───────────────────────────── */
eq(TL.from(null).length, 0, 'null 读成空年轮');
eq(TL.from({ id: 'city-01/p-0001' }).length, 0, '无 history 字段读成空年轮');
eq(TL.from({ history: 'oops' }).length, 0, 'history 不是数组读成空年轮');

const messy = [
  null,
  E('阿明', T0, 'place'),
  { author: '', at: T0, action: 'place' },
  { at: T0, action: 'place' },
  { author: '阿明', at: T0, action: 'teleport' },
  { author: '阿明', at: -1, action: 'place' },
  { author: '阿明', at: '1000', action: 'place' },
  { author: { name: '小林' }, at: T0 + MIN, action: 'edit', note: '  刷墙  ', op: ' op-1 ' }
];
const clean = TL.from(messy);
eq(clean.length, 2, '坏条目跳过，保留 2 笔');
eq(clean[0].author, '阿明', '第一条作者保留');
eq(clean[1].author, '小林', '作者对象取 name');
eq(clean[1].note, '刷墙', 'note 去空白');
eq(clean[1].op, 'op-1', 'op 去空白');
eq(clean[1].at, T0 + MIN, '时间按毫秒整数保留');

const shuffled = [E('b', T0 + 2 * MIN, 'place'), E('a', T0, 'place'), E('c', T0 + MIN, 'place')];
eq(TL.from(shuffled).map((x) => x.author).join(','), 'a,c,b', '倒挂年轮按时间重排');

const before = JSON.stringify(messy);
TL.from(messy);
eq(JSON.stringify(messy), before, '读取不改写输入');

const longNote = 'x'.repeat(400);
eq(TL.from([E('a', T0, 'edit', { note: longNote })])[0].note.length, TL.MAX_NOTE, 'note 截到上限');

const many = [];
for (let i = 0; i < 205; i++) many.push(E('a', T0 + i * MIN, 'place'));
const capped = TL.from({ history: many });
eq(capped.length, TL.MAX_ENTRIES, '年轮最多 200 笔');
eq(capped[capped.length - 1].at, T0 + 204 * MIN, '超上限只裁最旧，保留最新');

/* ── 组 2：时间线与会话 ─────────────────────────── */
const day1 = [
  E('阿明', at(D2, 9, 0), 'place', { note: '树' }),
  E('小林', at(D2, 9, 5), 'place'),
  E('阿明', at(D2, 9, 50), 'edit'),
  E('阿明', at(D2, 10, 0), 'publish'),
  E('小林', at(D3, 9, 0), 'place')
];
const plot = { id: 'city-01/p-0001', history: day1 };

const S = TL.sessions(day1);
eq(S.length, 3, '30 分钟静默 → 3 段会话');
eq(S[0].count, 2, '第一段 2 笔');
eq(S[0].span, 5 * MIN, '第一段跨度 5 分钟');
eq(S[1].count, 2, '第二段 2 笔');
eq(S[2].count, 1, '第三段 1 笔');
eq(S[0].index, 1, '会话序号从 1 起');
eq(S[2].start, at(D3, 9, 0), '隔天新会话');

const s60 = TL.sessions(day1, { gapMs: 2 * HOUR });
eq(s60.length, 2, '放大到 2 小时 → 按天切 2 段');
eq(s60[1].count, 1, '第二天只 1 笔');

const rows = TL.timeline(plot);
eq(rows.length, 5, '时间线 5 行');
eq(rows[0].label, '放置', '动作标签');
eq(rows[0].author, '阿明', '时间线作者');
eq(rows[0].clock, '09:00', '本地时钟');
eq(rows[0].day, '2026-12-02', '本地日键');
eq(rows[0].session, 1, '第一行属第 1 段');
eq(rows[3].session, 2, '09:50 起属第 2 段');
eq(rows[4].session, 3, '隔天第 3 段');
eq(rows[3].action, 'publish', '行政动作也进时间线');

const dd = TL.days(plot);
eq(dd.length, 2, '两天分组');
eq(dd[0].key, '2026-12-03', '新的一天在前');
eq(dd[1].count, 4, '12-02 共 4 笔');
eq(dd[1].label, '12-02 周三', '日标签带星期');
eq(dd[1].sessions.length, 2, '12-02 有 2 段会话');
eq(dd[1].sessions[0].index, 2, '会话新 → 旧（序号仍是时间序）');
eq(dd[1].sessions[0].label.indexOf('09:50'), 0, '会话时间窗起点');
ok(dd[1].sessions[0].label.includes('10:00'), '会话时间窗终点');
eq(dd[1].sessions[0].rows[0].clock, '10:00', '会话内新 → 旧');
eq(dd[1].sessions[1].rows.length, 2, '第一段两行');

const dd1 = TL.days(plot, { maxDays: 1 });
eq(dd1.length, 1, 'maxDays 截断天');
const ddRow = TL.days(plot, { maxRows: 1 });
ok(ddRow.every((d) => d.sessions.every((g) => g.rows.length <= 1)), 'maxRows 截断会话行');
eq(dd[0].sessions[0].rows[0].note, undefined, '无 note 不留空字段');

/* ── 组 3：前任痕迹 ─────────────────────────────── */
const hist = [
  E('小林', T0, 'place', { note: '种树' }),
  E('阿明', T0 + MIN, 'place'),
  E('小林', T0 + 2 * MIN, 'edit'),
  E('小林', T0 + 3 * MIN, 'submit'),
  E('阿明', T0 + 4 * MIN, 'publish'),
  E('小林', T0 + 5 * MIN, 'move')
];
const hplot = { id: 'city-01/p-0001', history: hist };

const tr = TL.traces(hplot, { me: '阿明', grid: 32 });
eq(tr.count, 3, '只留别人的动手动作（place/edit/move）');
eq(tr.grid, 32, '网格回显');
eq(tr.traces.map((x) => x.author).join(','), '小林,小林,小林', '痕迹全属前任');
eq(tr.traces[0].action, 'move', '新 → 旧排序');
eq(tr.traces[0].id, 't-0001', '痕迹编号');
eq(tr.traces[0].label, '移动', '痕迹动作标签');
ok(tr.traces.every((x) => x.x >= 2 && x.x <= 28), 'x 落在地块内侧');
ok(tr.traces.every((x) => x.z >= 2 && x.z <= 28), 'z 落在地块内侧');
ok(new Set(tr.traces.map((x) => x.x + ',' + x.z)).size === 3, '痕迹位置互不重叠');

const tr2 = TL.traces(hplot, { me: '阿明', grid: 32 });
eq(JSON.stringify(tr2.traces.map((x) => [x.x, x.z])), JSON.stringify(tr.traces.map((x) => [x.x, x.z])),
  '同一份年轮 → 位置确定');
eq(tr2.traces[0].tone, tr.traces[0].tone, '色调确定');

const trNoMe = TL.traces(hplot, { grid: 32 });
eq(trNoMe.count, 4, '不指定 me 时所有动手动作留痕');
eq(trNoMe.traces.filter((x) => x.author === '阿明').length, 1, '阿明的 place 也在内（publish 不算）');

const trAll = TL.traces(hplot, { me: '阿明', grid: 32, includeMe: true });
eq(trAll.count, 4, 'includeMe 含自己的动手动作');

const trMax = TL.traces(hplot, { me: '阿明', grid: 32, max: 1 });
eq(trMax.count, 1, 'max 截断痕迹');
eq(trMax.traces[0].action, 'move', '截断优先保留最新');

eq(TL.traces(hplot, { me: '阿明', grid: 999 }).grid, TL.TRACE_GRID, '非法网格回退默认');
eq(TL.traces(null).count, 0, '空年轮无痕迹');
eq(TL.traces([E('a', T0, 'publish'), E('b', T0, 'clear'), E('c', T0, 'submit')]).count, 0,
  '行政动作不在地面留痕');

const adminOnly = TL.traces({ history: [E('a', T0, 'publish')] }, { me: 'b' });
eq(adminOnly.count, 0, '全行政动作 → 零痕迹');

const fresh = TL.traces(hplot, { me: '阿明', now: T0 + 5 * MIN });
ok(fresh.traces.every((x) => x.fresh === true), '近 24h 痕迹 fresh');
const old = TL.traces(hplot, { me: '阿明', now: T0 + 30 * HOUR });
ok(old.traces.every((x) => x.fresh === false), '超过 24h 不再 fresh');
eq(old.traces[0].age, T0 + 30 * HOUR - (T0 + 5 * MIN), 'age 相对 now');

const crowd = [];
for (let i = 0; i < 40; i++) crowd.push(E('小林', T0, 'place', { note: 'n' + i }));
const crowdTr = TL.traces({ history: crowd }, { grid: 32, max: 24 });
eq(crowdTr.count, 24, '痕迹上限 24');
eq(new Set(crowdTr.traces.map((x) => x.x + ',' + x.z)).size, 24, '同种子冲突也各自占位');

/* ── 组 4：摘要 / 格式化 / 时间闭环 ─────────────── */
eq(TL.formatSpan(0), '不到 1 分钟', '零点跨度为「不到 1 分钟」');
eq(TL.formatSpan(5 * MIN), '5 分钟', '分钟级跨度');
eq(TL.formatSpan(90 * MIN), '1 小时 30 分钟', '小时 + 分钟跨度');
eq(TL.formatSpan(3 * 86400000 + 2 * HOUR), '3 天 2 小时', '天 + 小时跨度');
eq(TL.formatSpan(-1), '—', '坏跨度占位');
eq(TL.formatSpan('x'), '—', '非数字跨度占位');

const sum = TL.traceSummary(tr);
eq(sum.count, 3, '摘要痕迹数');
eq(sum.authors.length, 1, '摘要前任人数');
eq(sum.authors[0], '小林', '摘要前任名单');
eq(sum.latest, T0 + 5 * MIN, '摘要最新时间');
eq(TL.traceSummary(null).count, 0, '空摘要零痕迹');

const st = TL.stats(plot);
eq(st.total, 5, '统计总笔数');
eq(st.first, at(D2, 9, 0), '统计首笔');
eq(st.last, at(D3, 9, 0), '统计末笔');
eq(st.span, at(D3, 9, 0) - at(D2, 9, 0), '统计跨度');
eq(st.authors.length, 2, '统计作者数');
eq(st.sessions, 3, '统计会话数');

ok(TL.format(rows[0]).indexOf('「放置」阿明') === 0, '格式化从动作与作者开始');
ok(TL.format(rows[0]).includes('12-02 周三 09:00'), '格式化带日与时钟');
ok(TL.format(rows[0]).includes('树'), '格式化带备注');
eq(TL.format(null), '', '坏条目格式化空串');
eq(TL.label('place'), '放置', '动作标签映射');
eq(TL.label('nope'), 'nope', '未知动作原样');
eq(TL.isTraceAction('place'), true, 'place 是留痕动作');
eq(TL.isTraceAction('publish'), false, 'publish 不是留痕动作');
eq(TL.dayKey(T0), '2026-12-02', '日键函数');
eq(TL.dayLabel(T0), '12-02 周三', '日标签函数');
eq(TL.clock(T0), '09:00', '时钟函数');

// 时间闭环：痕迹作者与时间必须能在时间线里找到出处
const tlRows = TL.timeline(hplot);
for (const t of tr.traces) {
  ok(tlRows.some((r) => r.author === t.author && r.at === t.at && r.action === t.action),
    '痕迹可回溯到时间线（' + t.author + '/' + t.action + '）');
}
ok(tr.traces.every((t) => t.at <= T0 + 5 * MIN), '痕迹时间不越过年轮范围');

/* ── 组 5：契约与接线 ───────────────────────────── */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!!schema.properties.history, 'history 字段仍在');
eq(schema.properties.history.maxItems, 200, 'history 上限未被收紧');
eq(schema.properties.history.items.properties.action.enum.length, 9, 'history 动作枚举仍为 9');
eq(schema.properties.history.items.required.join(','), 'author,at,action', 'history 必填三项未变');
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
const tag = html.indexOf('js/plot-timeline.js');
ok(tag > 0, '页面加载 plot-timeline.js');
ok(tag > html.indexOf('js/plot-history.js'), '时间线模块在年轮之后加载');
ok(tag < html.indexOf('js/ui.js'), '时间线模块先于 ui.js 加载');
for (const id of ['timelineList', 'traceStats', 'btnTraceToggle']) {
  ok(html.includes('id="' + id + '"'), '页面含时间线元素 #' + id);
}

const uiSrc = readText('demo/js/ui.js');
for (const fn of ['UI.renderTimeline', 'UI.syncTraces', 'UI.toggleTraces', 'UI.timelinePlot']) {
  ok(uiSrc.includes(fn), 'ui.js 含 ' + fn);
}
ok(uiSrc.includes('U.state.tracesOn'), 'ui.js 有痕迹开关状态');

const coreSrc = readText('demo/js/core.js');
ok(coreSrc.includes('tracesOn'), 'core.js 声明痕迹开关');
ok(coreSrc.includes('traces: []'), 'core.js 声明痕迹派生位');

const renderSrc = readText('demo/js/render.js');
ok(renderSrc.includes('U.plotTimeline'), 'render.js 接时间线模块');
ok(renderSrc.includes('U.state.traces'), 'render.js 消费派生痕迹');

ok(!readText('demo/js/io.js').includes('traces'), '痕迹不写进地块 JSON（io.js 零改动）');

const css = readText('demo/css/app.css');
ok(css.includes('.timeline-list'), '样式含时间线列表');
ok(css.includes('.tl-row'), '样式含时间线行');
ok(css.includes('.trace-stats'), '样式含痕迹摘要');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
