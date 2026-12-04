#!/usr/bin/env node
/**
 * M11 门牌与访客单测（L1 unit）
 * 直接加载演示层同一份 plot-doorplate.js，验证：
 *   - 门牌号规范化 / 挂牌 / 展示模型
 *   - 访客计数（FIRST / RETURN、坏数据归零、输入零改写）
 *   - 留言簿（递增 id、去重、容量裁剪、读取顺序）
 *   - 自检 D101..D106
 *   - 世界视图跳转换算 + schema / 契约 / 页面接线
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

const DP = require(path.join(DIR, 'plot-doorplate.js'));
const W = require(path.join(DIR, 'world.js'));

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

const BOOK_ENTRY = (n) => ({
  id: 'm-' + String(n).padStart(4, '0'),
  author: '阿明',
  at: n,
  text: '第 ' + n + ' 条'
});

/* ── 组 1：门牌号与挂牌 ─────────────────────────── */
eq(DP.plateNo('city-01/p-0033'), '0033', '地块号后四位 = 门牌号');
eq(DP.plateNo('district-9/p-0007'), '0007', '任意域名都取后四位');
eq(DP.plateNo('p-0007'), '', '缺域名的编号不算地块号');
eq(DP.plateNo('city-01/p-00011'), '', '五位地块号非法');
eq(DP.plateNo(null), '', 'null 编号返回空串');
eq(DP.plateNo(42), '', '非字符串编号返回空串');

ok(DP.validNo('A-12'), '门牌号允许字母/数字/短横线');
ok(DP.validNo('0001'), '纯数字门牌号合法');
ok(!DP.validNo('has space'), '门牌号拒绝空格');
ok(!DP.validNo('x'.repeat(13)), '门牌号超过 12 位非法');
ok(!DP.validNo(''), '空门牌号非法');
ok(!DP.validNo(7), '非字符串门牌号非法');

const n0 = DP.normalize(undefined, { plotId: 'city-01/p-0001' });
eq(n0.no, '0001', '没有门牌时缺省取地块号');
eq(n0.visits, 0, '没有门牌时访客数为 0');
eq(n0.book.length, 0, '没有门牌时留言簿为空');

const n1 = DP.normalize({ no: ' 9 ', visits: -3, book: 'oops' }, { plotId: 'city-01/p-0001' });
eq(n1.no, '9', '显式门牌号去空白后保留');
eq(n1.visits, 0, '负访客数读成 0');
eq(Array.isArray(n1.book) && n1.book.length, 0, '坏留言簿读成空数组');

const n2 = DP.normalize({ no: 'bad space', visits: 3.7 }, { plotId: 'city-01/p-0007' });
eq(n2.no, '0007', '非法门牌号回退地块号');
eq(n2.visits, 0, '小数访客数读成 0');

const plotA = {
  id: 'city-01/p-0001',
  author: { id: 'u1', name: '阿明' },
  doorplate: { no: '0001', visits: 2, book: [BOOK_ENTRY(1), BOOK_ENTRY(2)] }
};
const pA = DP.plate(plotA);
eq(pA.no, '0001', '展示模型取门牌号');
eq(pA.label, '门牌 0001', '展示标签');
eq(pA.author, '阿明', '展示模型取作者');
eq(pA.visits, 2, '展示模型取访客数');
eq(pA.messages, 2, '展示模型统计留言数');
eq(pA.last.id, 'm-0002', '最新一条留言');
ok(pA.book.length === 2 && pA.book[0].id === 'm-0001', '展示模型带整本留言');

const pB = DP.plate({ id: 'city-01/p-0009' });
eq(pB.label, '门牌 0009', '未挂牌也按地块号显示');
eq(pB.author, '匿名', '缺作者显示匿名');
eq(pB.visits, 0, '未挂牌访客数为 0');

const fmt = DP.format(plotA);
ok(fmt.includes('门牌 0001') && fmt.includes('阿明') && fmt.includes('访客 2') && fmt.includes('留言 2'),
  '一句话门牌包含四要素');

const sm = DP.summary(plotA);
eq(sm.no, '0001', 'summary 门牌号');
eq(sm.messages, 2, 'summary 留言数');
eq(sm.lastAt, 2, 'summary 最新留言时间');

const st0 = DP.stamp({ id: 'city-01/p-0001', author: { name: '阿明' } });
eq(st0.ok, true, '无门牌的第一次挂牌成功');
eq(st0.code, 'STAMPED', '第一次挂牌 = STAMPED');
eq(st0.doorplate.no, '0001', '挂牌缺省门牌号 = 地块号');
ok(st0.plot && st0.plot.doorplate && st0.plot.doorplate.no === '0001', '新地块对象带门牌');

const st1 = DP.stamp(st0.plot, { no: 'A-7' });
eq(st1.code, 'STAMPED', '改号 = STAMPED');
eq(st1.doorplate.no, 'A-7', '改号写入新门牌号');
const st2 = DP.stamp(st1.plot, { no: 'A-7' });
eq(st2.code, 'UNCHANGED', '同号重挂 = UNCHANGED');
eq(st2.doorplate.no, 'A-7', '同号重挂不丢门牌');

const st3 = DP.stamp(st0.plot, { no: 'bad space' });
eq(st3.ok, false, '非法门牌号拒绝挂牌');
eq(st3.code, 'E_NO', '非法门牌号错误码 E_NO');
eq(DP.stamp(null).code, 'E_PLOT', '非对象拒绝挂牌');

const keepBooking = { id: 'city-01/p-0002', author: { name: '小周' }, doorplate: { no: '0002', visits: 4, book: [BOOK_ENTRY(1)] } };
const st4 = DP.stamp(keepBooking, { no: 'X-9' });
eq(st4.doorplate.visits, 4, '改号保留访客计数');
eq(st4.doorplate.book.length, 1, '改号保留留言簿');
ok(st4.plot !== keepBooking && keepBooking.doorplate.no === '0002', '挂牌不改输入对象');

/* ── 组 2：访客计数 ─────────────────────────────── */
const v0 = DP.visit({ id: 'city-01/p-0003', author: { name: '阿明' } });
eq(v0.ok, true, '到访成功');
eq(v0.code, 'FIRST', '第一次到访 = FIRST');
eq(v0.visits, 1, '第一次到访计数 1');
eq(v0.doorplate.visits, 1, '新门牌写入访客计数');

const v1 = DP.visit(v0.plot);
eq(v1.code, 'RETURN', '第二次到访 = RETURN');
eq(v1.visits, 2, '回访计数累加');

const v2 = DP.visit({ id: 'city-01/p-0004', doorplate: { visits: -8 } });
eq(v2.code, 'FIRST', '坏访客数按 0 读 → FIRST');
eq(v2.visits, 1, '坏访客数不参与累加');

const v3 = DP.visit({ id: 'city-01/p-0005', doorplate: { visits: 3.5 } });
eq(v3.visits, 1, '小数访客数读成 0 后 +1');

const frozen = { id: 'city-01/p-0006' };
DP.visit(frozen);
ok(!('doorplate' in frozen), '到访不改输入对象');

const withBook = { id: 'city-01/p-0007', doorplate: { no: '0007', visits: 1, book: [BOOK_ENTRY(1)] } };
const v4 = DP.visit(withBook);
eq(v4.doorplate.book.length, 1, '到访不动留言簿');
eq(v4.doorplate.no, '0007', '到访不动门牌号');
eq(DP.visit(null).code, 'E_PLOT', '非对象拒绝到访');

/* ── 组 3：留言簿 ───────────────────────────────── */
const bookPlot = { id: 'city-01/p-0001', author: { name: '阿明' } };
const m0 = DP.leave(bookPlot, { text: '第一句' });
eq(m0.ok, true, '留言成功');
eq(m0.code, 'ADDED', '首条留言 = ADDED');
eq(m0.entry.id, 'm-0001', '首条留言 id = m-0001');
eq(m0.entry.author, '阿明', '缺省作者取地块作者');
eq(m0.entry.text, '第一句', '留言正文去空白');
eq(m0.plot.doorplate.book.length, 1, '留言写回新门牌');
ok(!('doorplate' in bookPlot), '留言不改输入对象');

const m1 = DP.leave(m0.plot, { text: '第一句' });
eq(m1.ok, false, '同人同句默认拒绝');
eq(m1.code, 'DUP', '同人同句 = DUP');

const m2 = DP.leave(m0.plot, { text: '第一句' }, { force: true });
eq(m2.ok, true, 'force 允许重复');
eq(m2.entry.id, 'm-0002', '重复留言按序号递增');

const m3 = DP.leave(m0.plot, { author: ' 小红 ', text: ' 你好 ' }, { force: true });
eq(m3.entry.author, '小红', '留言作者去空白');
eq(m3.entry.text, '你好', '留言正文去空白（显式作者）');

const m4 = DP.leave(bookPlot, { text: 123 });
eq(m4.ok, false, '非文本留言拒绝');
eq(m4.code, 'E_TEXT', '非文本 = E_TEXT');
eq(DP.leave(bookPlot, { text: '   ' }).code, 'E_TEXT', '空留言 = E_TEXT');
eq(DP.leave(bookPlot, { text: 'x'.repeat(121) }).code, 'E_LONG', '超 120 字 = E_LONG');
eq(DP.leave(bookPlot, { text: 'hi', author: 'x'.repeat(25) }).code, 'E_AUTHOR', '超 24 字作者 = E_AUTHOR');
eq(DP.leave(bookPlot, { text: 'hi', author: '   ' }).code, 'E_AUTHOR', '空作者 = E_AUTHOR');
eq(DP.leave(null, { text: 'hi' }).code, 'E_PLOT', '非对象拒绝留言');

const at0 = DP.leave(bookPlot, { text: '带时间' }, { now: 1700000000000 });
eq(at0.entry.at, 1700000000000, '注入时间戳可复现');

const tiny = {
  id: 'city-01/p-0050',
  author: { name: '阿明' },
  doorplate: { no: '0050', visits: 0, book: Array.from({ length: 50 }, (_, i) => BOOK_ENTRY(i + 1)) }
};
const trim = DP.leave(tiny, { text: '新来的' }, { force: true, now: 99 });
eq(trim.code, 'ADDED_TRIMMED', '满 50 条再留言 = ADDED_TRIMMED');
eq(trim.doorplate.book.length, 50, '裁剪后仍为 50 条');
eq(trim.doorplate.book[0].id, 'm-0002', '只裁掉最旧一条');
eq(trim.doorplate.book[49].id, 'm-0051', '新留言按最大序号 +1');

const dup = DP.normalize({
  book: [BOOK_ENTRY(1), { id: 'm-0001', author: '别人', at: 9, text: '重复 id' }, { id: 'bad', author: 'a', at: 1, text: 'x' }]
});
eq(dup.book.length, 1, '同 id 先到先得、坏 id 丢弃');
eq(dup.book[0].author, '阿明', '保留先到的那条');

let chain = { id: 'city-01/p-0008', author: { name: '阿明' } };
chain = DP.leave(chain, { text: 'a' }, { now: 1000 }).plot;
chain = DP.leave(chain, { text: 'b' }, { now: 2000 }).plot;
chain = DP.leave(chain, { text: 'c' }, { now: 3000 }).plot;
const newest = DP.read(chain);
eq(newest.length, 3, '读取全部留言');
eq(newest[0].id, 'm-0003', '新→旧：最新一条在最前');
eq(newest[2].id, 'm-0001', '最旧一条在最后');
const limited = DP.read(chain, { limit: 2 });
eq(limited.length, 2, 'limit 截断');
eq(limited[0].id, 'm-0003', 'limit 保留最新');
ok(limited !== newest, '读取返回新数组');

const sameAt = DP.normalize({
  book: [
    { id: 'm-0001', author: 'a', at: 5, text: 'x' },
    { id: 'm-0002', author: 'b', at: 5, text: 'y' }
  ]
});
const tie = DP.read({ doorplate: sameAt });
eq(tie[0].id, 'm-0002', '同时间按 id 倒序');
eq(tie[1].id, 'm-0001', '同时间第二条按 id 倒序');

/* ── 组 4：门牌自检 ─────────────────────────────── */
const z0 = DP.validate({ id: 'city-01/p-0001' });
eq(z0.ok, true, '没有门牌不报错');
eq(z0.issues.length, 0, '没有门牌零问题');
eq(DP.validate({ id: 'city-01/p-0001', doorplate: null }).issues.length, 0, 'null 门牌按未挂牌处理');

const z1 = DP.validate({ id: 'city-01/p-0001', doorplate: { no: 'bad space' } });
ok(z1.ok === false && z1.issues.some((i) => i.code === 'D101' && i.level === 'error'), '非法门牌号 → D101');

const z2 = DP.validate({ id: 'city-01/p-0001', doorplate: { visits: -1 } });
ok(z2.issues.some((i) => i.code === 'D102' && i.level === 'error'), '负访客数 → D102');
ok(DP.validate({ id: 'city-01/p-0001', doorplate: { visits: 2.5 } }).issues.some((i) => i.code === 'D102'),
  '小数访客数 → D102');

const z3 = DP.validate({ id: 'city-01/p-0001', doorplate: { book: 'x' } });
ok(z3.issues.some((i) => i.code === 'D103' && i.level === 'error'), '留言簿不是数组 → D103');

const fiftyOne = Array.from({ length: 51 }, (_, i) => BOOK_ENTRY(i + 1));
ok(DP.validate({ id: 'city-01/p-0001', doorplate: { book: fiftyOne } }).issues.some((i) => i.code === 'D103'),
  '超过 50 条 → D103');

const z4 = DP.validate({ id: 'city-01/p-0001', doorplate: { book: [{ id: 'm-0001', author: 'a', at: 1 }] } });
ok(z4.issues.some((i) => i.code === 'D104' && i.level === 'error'), '缺正文 → D104');

const z5 = DP.validate({
  id: 'city-01/p-0001',
  doorplate: { book: [BOOK_ENTRY(1), BOOK_ENTRY(1)] }
});
ok(z5.issues.some((i) => i.code === 'D105' && i.level === 'error'), '重 id → D105');

const z6 = DP.validate({ id: 'city-01/p-0001', doorplate: { no: '9' } });
ok(z6.issues.some((i) => i.code === 'D106' && i.level === 'warn'), '门牌号与地块号漂移 → D106（warn）');
eq(z6.ok, true, 'D106 只是提醒，不算错');
eq(DP.validate({ id: 'city-01/p-0001', doorplate: { no: '0001' } }).issues.length, 0, '门牌号与地块号一致时零问题');
eq(DP.validate({ id: 'city-01/p-0009', doorplate: { no: 'T-9' } }).issues.length, 1, '显式门牌号允许与地块号不同（仅提醒）');

/* ── 组 5：世界视图跳转 + 契约 ──────────────────── */
const j00 = W.jumpTarget(0, 0);
eq(j00.ok, true, '格位 (0,0) 可跳转');
eq(j00.id, 'city-01/p-0001', '格位 (0,0) → p-0001');
const j99 = W.jumpTarget(31, 31);
eq(j99.id, 'city-01/p-1024', '格位 (31,31) → p-1024');
const j21 = W.jumpTarget(2, 1);
eq(j21.id, 'city-01/p-0035', '格位 (2,1) → p-0035');
eq(W.jumpTarget(-1, 0).ok, false, '负列越界');
eq(W.jumpTarget(0, 32).ok, false, '超行越界');
eq(W.jumpTarget(NaN, 0).ok, false, 'NaN 越界');
eq(W.jumpTarget('3', '2').id, 'city-01/p-0068', '字符串格位按整数处理');

const back = W.jumpToPlotId('city-01/p-0033');
eq(back.ok, true, '地块号可反解');
eq(back.i, 0, 'p-0033 第 0 列');
eq(back.j, 1, 'p-0033 第 1 行');
eq(W.jumpToPlotId('city-01/p-1024').i, 31, 'p-1024 第 31 列');
eq(W.jumpToPlotId('city-01/p-1024').j, 31, 'p-1024 第 31 行');
eq(W.jumpToPlotId('p-0033').ok, true, '缺域名编号也可反解');
eq(W.jumpToPlotId('city-01/p-1025').ok, false, 'p-1025 越界');
eq(W.jumpToPlotId('not-a-plot').ok, false, '非法编号拒绝');
eq(W.jumpToPlotId('').ok, false, '空编号拒绝');
eq(W.jumpToPlotId(null).ok, false, 'null 编号拒绝');

const rt = W.jumpToPlotId(W.jumpTarget(7, 12).id);
eq(rt.i, 7, '格位→编号→格位往返 i');
eq(rt.j, 12, '格位→编号→格位往返 j');
eq(W.planOverview(800, 600).scene.drawnPlots, 1024, '世界视图仍覆盖 1024 地块');

const schema = readJson('plot.schema.json');
ok(!!schema.properties.doorplate, 'schema 增补可选 doorplate');
eq(schema.properties.doorplate.type, 'object', 'doorplate 是对象');
eq(schema.properties.doorplate.additionalProperties, false, 'doorplate 拒绝未知字段');
eq(schema.properties.doorplate.properties.book.maxItems, 50, '留言上限与模块一致');
eq(schema.properties.doorplate.properties.book.items.properties.text.maxLength, 120, '正文上限与模块一致');
eq(schema.properties.doorplate.properties.book.items.properties.author.maxLength, 24, '访客名上限与模块一致');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!!schema.properties.history, 'history 字段仍在');
ok(!!schema.properties.content, 'content 字段仍在');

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
const jsTag = html.indexOf('js/plot-doorplate.js');
ok(jsTag > 0, '页面加载 plot-doorplate.js');
ok(jsTag < html.indexOf('js/ui.js'), '门牌模块先于 ui.js 加载');
ok(jsTag < html.indexOf('js/world.js'), '门牌模块先于 world.js 加载');
for (const id of ['doorSummary', 'btnStamp', 'btnVisit', 'visitCount', 'msgText', 'btnLeave', 'msgList']) {
  ok(html.includes('id="' + id + '"'), '页面含门牌元素 #' + id);
}
const uiSrc = readText('demo/js/ui.js');
ok(uiSrc.includes('UI.renderDoorplate'), 'UI 有门牌渲染入口');
ok(uiSrc.includes('UI.jumpToPlot'), 'UI 有世界视图跳转入口');
ok(typeof W.jumpTarget === 'function' && typeof W.jumpToPlotId === 'function', 'world.js 导出跳转换算');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
