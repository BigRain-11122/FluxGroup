#!/usr/bin/env node
/**
 * M33 前任痕迹生成单测（L1 unit）
 * 直接加载演示层同一份 plot-remnant.js，验证：
 *   - 读年轮：只认动手动作、别人优先、备注点名道具
 *   - 自动放旧物件：确定性摆位、避让地块内容、上限与满位跳过
 *   - 年龄 → 磨损 / 透明度 / fresh，摘要与格式化
 *   - 自检与结构校验，输入零改写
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
const R = require(path.join(ROOT, 'demo', 'js', 'plot-remnant.js'));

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
const DAY = 24 * 60 * MIN;
// 本地时间构造，日 / 时钟断言与时区无关
const at = (d, h, m) => new Date(2026, 11, d, h, m || 0, 0, 0).getTime();
const T0 = at(2, 9, 0);

const E = (author, when, action, extra) =>
  Object.assign({ author, at: when, action }, extra || {});

/* ── 组 1：读年轮与素材映射 ─────────────────────── */
eq(R.from(null).length, 0, 'null 读成空年轮');
eq(R.from({ id: 'city-01/p-0001' }).length, 0, '无 history 字段读成空年轮');
eq(R.from({ history: 'oops' }).length, 0, 'history 不是数组读成空年轮');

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
const clean = R.from(messy);
eq(clean.length, 2, '坏条目跳过，保留 2 笔');
eq(clean[0].author, '阿明', '第一条作者保留');
eq(clean[1].author, '小林', '作者对象取 name');
eq(clean[1].note, '刷墙', '备注去空白');
eq(clean[1].op, 'op-1', 'op 去空白');
eq(clean[1].at, T0 + MIN, '时间按毫秒整数保留');

const shuffled = [E('b', T0 + 2 * MIN, 'place'), E('a', T0, 'place'), E('c', T0 + MIN, 'place')];
eq(R.from(shuffled).map((x) => x.author).join(','), 'a,c,b', '倒挂年轮按时间重排');
eq(R.normalizeEntry({ author: 'x', at: T0, action: 'publish' }), null, '行政动作不生成旧物件');

const manyEntries = [];
for (let i = 0; i < 205; i++) manyEntries.push(E('a', T0 + i * MIN, 'place'));
eq(R.from({ history: manyEntries }).length, R.MAX_ENTRIES, '年轮最多 200 笔');

const adminOnly = { history: [E('a', T0, 'publish'), E('b', T0, 'clear'), E('c', T0, 'submit')] };
eq(R.generate(adminOnly).count, 0, '全行政动作 → 零旧物件');

const mePlot = { history: [E('小林', T0, 'place'), E('阿明', T0 + MIN, 'place')] };
eq(R.generate(mePlot, { me: '阿明' }).count, 1, '默认只留别人的旧物件');
eq(R.generate(mePlot, { me: '阿明' }).items[0].author, '小林', '留下的旧物件属于前任');
eq(R.generate(mePlot, { me: '阿明', includeMe: true }).count, 2, 'includeMe 含自己');
eq(R.generate(mePlot).count, 2, '不指定 me 时全部动手动作留旧物');

const notePlot = {
  history: [
    E('小林', T0, 'move', { note: '种树' }),
    E('小林', T0 + MIN, 'place', { note: '换招牌' }),
    E('小林', T0 + 2 * MIN, 'edit', { note: '修路灯' })
  ]
};
const noted = R.generate(notePlot);
ok(noted.items.some((x) => x.asset === 'tree-01'), '备注「种树」优先留树');
ok(noted.items.some((x) => x.asset === 'sign-01'), '备注「招牌」优先留招牌');
ok(noted.items.some((x) => x.asset === 'lamp-01'), '备注「路灯」优先留路灯');

/* ── 组 2：确定性摆位与避让 ─────────────────────── */
const hist = [
  E('小林', T0, 'place', { note: '种树' }),
  E('阿明', T0 + MIN, 'place'),
  E('小林', T0 + 2 * MIN, 'edit')
];
const hplot = { id: 'city-01/p-0001', history: hist };
const g = R.generate(hplot, { grid: 32 });
eq(g.count, 3, '三条动手动作 → 三件旧物');
eq(g.grid, 32, '网格回显');
eq(g.items[0].id, 'r-0001', '旧物件编号从 r-0001 起');
eq(g.items[2].id, 'r-0003', '编号按最老先摆递增');
eq(g.items[0].at, T0, '最老的动作先占位');
eq(g.items[0].ghost, true, '旧物件是派生层');
eq(g.items[0].kind, 'prop', '旧物件都是道具');
ok(g.items.every((x) => Number.isInteger(x.x) && Number.isInteger(x.z)), '坐标都是整数格');
ok(g.items.every((x) => x.x >= 2 && x.x <= 29 && x.z >= 2 && x.z <= 29), '旧物件落在地块内侧');
eq(new Set(g.items.map((x) => x.x + ',' + x.z)).size, 3, '旧物件位置互不重叠');

const g2 = R.generate(hplot, { grid: 32 });
eq(JSON.stringify(g2.items.map((x) => [x.asset, x.x, x.z])),
  JSON.stringify(g.items.map((x) => [x.asset, x.x, x.z])),
  '同一份年轮 → 摆位确定');

const firstKey = g.items[0].x + ',' + g.items[0].z;
const g3 = R.generate({ history: [E('小林', T0, 'place', { note: '种树' })] },
  { grid: 32, occupied: [firstKey] });
ok(g3.items[0].x + ',' + g3.items[0].z !== firstKey, '显式占位会被探位避开');

const blockedPlot = {
  history: [E('小林', T0, 'place', { note: '种树' })],
  content: [{
    kind: 'prop', asset: 'bench-01', tiles: [1, 1],
    pos: [g3.items[0].x * 2, 0, g3.items[0].z * 2]
  }]
};
const g4 = R.generate(blockedPlot, { grid: 32 });
ok(g4.items[0].x + ',' + g4.items[0].z !== (g3.items[0].x + ',' + g3.items[0].z),
  '地块内容占用的格子会被避开');

const crowd = [];
for (let i = 0; i < 20; i++) crowd.push(E(i % 2 ? 'a' : 'b', T0 + i * MIN, 'place'));
const capped = R.generate({ history: crowd }, { max: 5 });
eq(capped.count, 5, 'max 截断旧物件');
eq(capped.items[0].at, T0 + 15 * MIN, '截断保留最新五笔（选中集合最老一笔）');
eq(capped.items[4].at, T0 + 19 * MIN, '截断保留最新五笔（选中集合最新一笔）');
const hard = R.generate({ history: crowd }, { max: 999 });
eq(hard.count, R.MAX_ITEMS, '旧物件上限 16 件');
eq(hard.total, 20, '候选总数回显');

const tiny = R.generate({ history: crowd.slice(0, 10) }, { grid: 8, inset: 3, max: 16 });
eq(tiny.count, 4, '小网格只摆得下四个槽');
eq(tiny.skipped, 6, '满位后跳过，不叠放');
eq(tiny.total, 10, '跳过不影响候选计数口径');

eq(R.generate(hplot, { grid: 3 }).grid, R.GRID, '非法网格回退默认');
eq(R.generate(hplot, { grid: 999 }).grid, R.GRID, '过大网格回退默认');
eq(R.generate(hplot, { grid: 64 }).grid, 64, '合法网格原样');
eq(R.generate(hplot).inset, R.INSET, '默认内缩两格');

/* ── 组 3：年龄 / 磨损 / 摘要 / 格式化 ─────────── */
const one = E('小林', T0, 'place', { note: '种树' });
const ageAt = (age) => R.generate({ history: [one] }, { now: T0 + age }).items[0];

const fresh = ageAt(0);
eq(fresh.wear, 'fresh', '0 岁 → 新成');
eq(fresh.age, 0, '年龄回显');
eq(fresh.fade, R.WEAR[0].fade, '新成透明度');
ok(fresh.fresh, '0 岁算新鲜');

const used = ageAt(2 * DAY);
eq(used.wear, 'used', '2 天 → 常用');
eq(used.wearLabel, '常用', '磨损中文标签');
const weathered = ageAt(10 * DAY);
eq(weathered.wear, 'weathered', '10 天 → 风雨');
const ruin = ageAt(40 * DAY);
eq(ruin.wear, 'ruin', '40 天 → 残迹');
ok(!ruin.fresh, '超过 24h 不再 fresh');
eq(ruin.age, 40 * DAY, 'age 相对 now');
ok(fresh.fade > used.fade && used.fade > weathered.fade && weathered.fade > ruin.fade,
  '越旧越透明');
eq(R.wearOf(-5).id, 'fresh', '负年龄按新成');

const sumPlot = { history: [E('a', T0, 'place'), E('b', T0 + 2 * DAY, 'edit', { note: '换招牌' })] };
const sumG = R.generate(sumPlot, { now: T0 + 2 * DAY });
const sum = R.summary(sumG);
eq(sum.count, 2, '摘要旧物件数');
eq(sum.authors.length, 2, '摘要前任人数');
eq(sum.oldest, T0, '摘要最老时间');
eq(sum.newest, T0 + 2 * DAY, '摘要最新时间');
eq(sum.span, 2 * DAY, '摘要跨度');
eq(sum.fresh, 1, '摘要近 24h 计数');
eq(sum.assets.reduce((n, x) => n + x.count, 0), 2, '资产计数合计等于件数');
eq(R.summary(null).count, 0, '空摘要零旧物');

eq(R.wearOf(0).id, 'fresh', 'wearOf 零点');
eq(R.wearOf(1 * DAY).id, 'used', 'wearOf 一天');
eq(R.wearOf(7 * DAY).id, 'weathered', 'wearOf 七天');
eq(R.wearOf(30 * DAY).id, 'ruin', 'wearOf 三十天');

const line = R.format(g.items[0]);
ok(line.indexOf('「') === 0, '格式化从旧物件名开始');
ok(line.includes('小林'), '格式化带作者');
ok(line.includes('12-02 周三 09:00'), '格式化带日与时钟');
ok(line.includes('新成'), '格式化带磨损档');
eq(R.format(null), '', '坏条目格式化空串');

/* ── 组 4：自检 / 结构校验 / 入参保护 ───────────── */
const good = R.validate(g);
ok(good.ok, '正常结果过自检');
eq(good.code, 'OK', '自检返回 OK');
eq(good.count, 3, '自检回显件数');

const tampered = () => JSON.parse(JSON.stringify(g));
const badAsset = tampered();
badAsset.items[0].asset = 'ghost-01';
ok(!R.validate(badAsset).ok, '未登记资产判负');
ok(R.validate(badAsset).issues.some((i) => i.code === 'Q101'), '未登记资产报 Q101');

const badPos = tampered();
badPos.items[0].x = -1;
ok(R.validate(badPos).issues.some((i) => i.code === 'Q102'), '越界坐标报 Q102');

const dupPos = tampered();
dupPos.items[1].x = dupPos.items[0].x;
dupPos.items[1].z = dupPos.items[0].z;
ok(R.validate(dupPos).issues.some((i) => i.code === 'Q103'), '重叠坐标报 Q103');

const badAuthor = tampered();
badAuthor.items[0].author = '';
ok(R.validate(badAuthor).issues.some((i) => i.code === 'Q104'), '缺作者报 Q104');

ok(!R.validate(null).ok, '空结果判负');
eq(R.validate(null).issues[0].code, 'Q100', '空结果报 Q100');

const self = R.selfCheck();
ok(self.ok, '表自检全绿');
eq(self.code, 'OK', '表自检返回 OK');
eq(self.assets, 4, '四件旧物件资产');
eq(self.actions, 5, '五类动手动作');
eq(self.issues.length, 0, '表自检零问题');

const before = JSON.stringify(hplot);
R.generate(hplot, { grid: 32 });
eq(JSON.stringify(hplot), before, '生成不改写输入');

const empty = R.generate({ history: [] });
eq(empty.count, 0, '空年轮零旧物');
ok(empty.ok, '空年轮不算错误');
eq(empty.items.length, 0, '空年轮 items 为空');
eq(R.generate(hplot).count, 3, '同一入参重复调用结果一致');

/* ── 组 5：契约与接线 ───────────────────────────── */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!!schema.properties.history, 'history 字段仍在');
eq(schema.properties.history.maxItems, 200, 'history 上限未被收紧');
eq(schema.properties.history.items.properties.action.enum.length, 9, 'history 动作枚举仍为 9');
eq(schema.properties.content.maxItems, 200, 'content 上限未被收紧');
eq(schema.additionalProperties, false, '地块根字段仍封闭');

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
for (const id of Object.keys(R.ASSETS)) ok(regIds.has(id), '旧物件资产已入册：' + id);

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-remnant.js');
ok(tag > 0, '页面加载 plot-remnant.js');
ok(tag > html.indexOf('js/plot-axiom.js'), '旧物件模块在视觉公理之后加载');
ok(tag < html.indexOf('js/ui.js'), '旧物件模块先于 ui.js 加载');
for (const id of ['remnantStats', 'btnRemnantToggle']) {
  ok(html.includes('id="' + id + '"'), '页面含旧物件元素 #' + id);
}

const src = readText('demo/js/plot-remnant.js');
ok(!src.includes('getElementById'), '旧物件模块零 DOM');
ok(!src.includes('require('), '旧物件模块零 require 依赖');
ok(src.includes('root.UGC.plotRemnant'), '浏览器侧挂到 UGC.plotRemnant');
ok(src.includes('flux.remnant/1'), '模块声明 flux.remnant/1');

const uiSrc = readText('demo/js/ui.js');
for (const fn of ['UI.syncRemnants', 'UI.toggleRemnants', 'UI.remnantPlot']) {
  ok(uiSrc.includes(fn), 'ui.js 含 ' + fn);
}
ok(uiSrc.includes('U.state.remnantsOn'), 'ui.js 有旧物件开关状态');

const coreSrc = readText('demo/js/core.js');
ok(coreSrc.includes('remnantsOn'), 'core.js 声明旧物件开关');
ok(coreSrc.includes('remnants: []'), 'core.js 声明旧物件派生位');

const renderSrc = readText('demo/js/render.js');
ok(renderSrc.includes('U.plotRemnant'), 'render.js 接旧物件模块');
ok(renderSrc.includes('U.state.remnants'), 'render.js 消费派生旧物件');

ok(!readText('demo/js/io.js').includes('remnants'), '旧物件不写进地块 JSON（io.js 零改动）');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
