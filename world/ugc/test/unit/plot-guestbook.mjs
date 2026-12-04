#!/usr/bin/env node
/**
 * M15 留言簿 UI 单测（L1 unit）
 * 直接加载演示层同一份 plot-guestbook.js，验证：
 *   - 展示：新→旧排序、时间并列按 id 倒序、limit / offset、坏条目跳过
 *   - 归属：mine / canDelete 只认作者名完全一致，不传 viewer 一律不可删
 *   - 留言：ADDED / DUP / force / 50 条只裁最旧 / 长度与作者边界
 *   - 删除：仅本人可删，错误码 E_NOT_MINE / E_MISSING / E_ID / E_BY
 *   - 统计 / 自检 G101..G104 / 页面接线 / 契约字段未删除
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

const G = require(path.join(DIR, 'plot-guestbook.js'));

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

const MSG = (n, at, author, text) => ({
  id: 'm-' + String(n).padStart(4, '0'),
  author: author || '阿明',
  at: at,
  text: text || ('第 ' + n + ' 条')
});

const plot = {
  id: 'city-01/p-0033',
  author: { id: 'u7', name: '阿澄' },
  doorplate: {
    no: '0033',
    visits: 7,
    likes: 5,
    book: [MSG(1, 150, '阿明', '第一条'), MSG(2, 350, '阿澄', '第二条'), MSG(3, 250, '阿明', '第三条')]
  }
};

/* ── 组 1：展示与归属 ─────────────────────────── */
const rows = G.rows(plot, { viewer: '阿澄', limit: 10 });
eq(rows.length, 3, '展示全部三条留言');
eq(rows[0].id, 'm-0002', '新→旧：最新一条在前');
eq(rows[1].id, 'm-0003', '第二条按时间');
eq(rows[2].id, 'm-0001', '最旧一条在最后');
eq(rows[0].author, '阿澄', '展示行带作者');
eq(rows[0].text, '第二条', '展示行带正文');
eq(rows[0].at, 350, '展示行带时间');
eq(rows[0].mine, true, '本人留言 mine=true');
eq(rows[0].canDelete, true, '本人留言可删');
eq(rows[1].mine, false, '别人留言 mine=false');
eq(rows[1].canDelete, false, '别人留言不可删');
ok(G.rows(plot).every((e) => e.canDelete === false), '不传 viewer 一律不可删');
eq(G.rows(plot, { viewer: '阿澄', limit: 2 }).length, 2, 'limit 截断');
eq(G.rows(plot, { viewer: '阿澄', limit: 2 })[1].id, 'm-0003', 'limit=2 取前两条');
eq(G.rows(plot, { viewer: '阿澄', offset: 1, limit: 1 })[0].id, 'm-0003', 'offset 跳过最新一条');
eq(G.rows(plot, { viewer: '阿澄', limit: 0 }).length, 3, 'limit=0 允许取全部');

const tie = G.rows({ doorplate: { book: [MSG(1, 10), MSG(2, 10)] } }, { viewer: '阿明' });
eq(tie[0].id, 'm-0002', '同时间按 id 倒序：m-0002 在前');
eq(tie[1].id, 'm-0001', '同时间第二条 m-0001');

const fiftyOne = Array.from({ length: 51 }, (_, i) => MSG(i + 1, i + 1));
const capped = G.rows({ doorplate: { book: fiftyOne } }, { viewer: '阿明' });
eq(capped.length, 50, '展示最多 50 条');
eq(capped[0].id, 'm-0051', '超限只留最新 50 条');

const dirty = G.rows({
  doorplate: {
    book: [
      MSG(1, 100),
      { id: 'bad-id', author: '阿明', at: 200, text: '坏的' },
      { id: 'm-0002', author: '阿明', at: -1, text: '负时间' },
      { id: 'm-0003', author: '  ', at: 300, text: '没作者' },
      MSG(1, 400),
      MSG(4, 500)
    ]
  }
}, { viewer: '阿明' });
eq(dirty.length, 2, '坏条目与重复 id 跳过');
eq(dirty[0].id, 'm-0004', '保留合法的最新一条');
ok(G.rows({ doorplate: { book: 'x' } }).length === 0, '簿不是数组时展示为空');
ok(G.rows(null).length === 0, '空地块展示为空');

/* ── 组 2：留言 ───────────────────────────────── */
const a1 = G.leave(plot, { author: '阿澄', text: '很好的一块地', at: 500 });
eq(a1.ok, true, '留言成功');
eq(a1.code, 'ADDED', '留言返回 ADDED');
eq(a1.entry.id, 'm-0004', '新留言按簿内最大序号递增');
eq(a1.doorplate.book.length, 4, '留言追加一条');
eq(a1.doorplate.no, '0033', '留言保留门牌号');
eq(a1.doorplate.visits, 7, '留言保留访客数');
eq(a1.doorplate.likes, 5, '留言保留点赞数');
ok(a1.plot !== plot && plot.doorplate.book.length === 3, '留言不改输入对象');
eq(G.leave(plot, { author: '阿明', text: '第一条' }).code, 'DUP', '同人同句默认去重');
eq(G.leave(plot, { author: '阿明', text: '第一条', force: true }).code, 'ADDED', 'force 允许重复');
eq(G.leave(plot, { author: '阿明', text: '' }).code, 'E_TEXT', '空正文拒绝');
eq(G.leave(plot, { author: '阿明', text: 42 }).code, 'E_TEXT', '非字符串正文拒绝');
eq(G.leave(plot, { author: '阿明', text: 'x'.repeat(121) }).code, 'E_LONG', '超过 120 字拒绝');
eq(G.leave({ id: 'city-01/p-0001', doorplate: {} }, { text: '无作者' }).code, 'E_AUTHOR', '缺作者拒绝');
eq(G.leave(plot, { author: 'a'.repeat(25), text: '太长' }).code, 'E_AUTHOR', '作者超过 24 字拒绝');
eq(G.leave(null, { text: 'x' }).code, 'E_PLOT', '非对象拒绝留言');
eq(G.leave({ id: 'city-01/p-0001' }, { author: '阿明', text: '第一句' }, { now: 888 }).entry.at, 888, '时间可注入 now');

const fullBook = Array.from({ length: 50 }, (_, i) => MSG(i + 1, i + 1));
const trimmed = G.leave({ id: 'city-01/p-0009', doorplate: { book: fullBook } },
  { author: '新人', text: '挤掉最旧一条' });
eq(trimmed.code, 'ADDED_TRIMMED', '超 50 条返回 ADDED_TRIMMED');
eq(trimmed.doorplate.book.length, 50, '裁后仍为 50 条');
eq(trimmed.doorplate.book[0].id, 'm-0002', '只裁最旧一条');
eq(trimmed.entry.id, 'm-0051', '新留言序号继续递增');

/* ── 组 3：删除（本人） ───────────────────────── */
const d1 = G.remove(plot, { id: 'm-0001', by: '阿明' });
eq(d1.ok, true, '本人删除成功');
eq(d1.code, 'REMOVED', '删除返回 REMOVED');
eq(d1.removed.id, 'm-0001', '返回被删条目');
eq(d1.doorplate.book.length, 2, '删除后少一条');
eq(d1.doorplate.book.map((e) => e.id).join(','), 'm-0002,m-0003', '保留其余条目');
eq(d1.doorplate.likes, 5, '删除保留点赞数');
eq(d1.doorplate.visits, 7, '删除保留访客数');
ok(d1.plot !== plot && plot.doorplate.book.length === 3, '删除不改输入对象');

eq(G.remove(plot, { id: 'm-0001', by: '阿澄' }).code, 'E_NOT_MINE', '别人不能删');
eq(G.remove(plot, { id: 'm-0001' }).code, 'E_BY', '缺删除人拒绝');
eq(G.remove(plot, { id: 'm-0099', by: '阿明' }).code, 'E_MISSING', '编号不存在拒绝');
eq(G.remove(plot, { id: 'x', by: '阿明' }).code, 'E_ID', '坏编号拒绝');
eq(G.remove(plot, { by: '阿明' }).code, 'E_ID', '缺编号拒绝');
eq(G.remove(null, { id: 'm-0001', by: '阿明' }).code, 'E_PLOT', '非对象拒绝删除');
eq(G.remove({ id: 'city-01/p-0001' }, { id: 'm-0001', by: '阿明' }).code, 'E_MISSING', '空簿删除返回 E_MISSING');

ok(G.canDelete({ author: '阿明' }, '阿明'), 'canDelete：本人为真');
ok(!G.canDelete({ author: '阿明' }, '阿澄'), 'canDelete：他人为假');
ok(!G.canDelete({ author: '阿明' }, ''), 'canDelete：空 viewer 为假');
ok(!G.canDelete(null, '阿明'), 'canDelete：坏条目为假');

/* ── 组 4：统计与自检 ─────────────────────────── */
const st = G.stats(plot, '阿明');
eq(st.total, 3, '统计留言总数');
eq(st.mine, 2, '统计我的留言数');
eq(st.lastAt, 350, '统计最新留言时间');
eq(st.last.id, 'm-0002', '统计最新一条');
eq(G.stats(plot).mine, 0, '不传 viewer 我的条数为 0');
eq(G.format(plot), '门牌 0033 · 留言 3', '一句话摘要');
eq(G.label({ id: 'city-01/p-0003' }), '门牌 0003', '缺省门牌号取地块号');
eq(G.label({}), '未挂牌', '无地块号显示未挂牌');

eq(G.validate({}).ok, true, '没有门牌不报错');
eq(G.validate({ doorplate: {} }).ok, true, '空门牌不报错');
eq(G.validate(plot).ok, true, '正常留言簿通过自检');
ok(G.validate({ doorplate: { book: 'x' } }).issues
  .some((x) => x.code === 'G101' && x.level === 'error'), '簿不是数组 → G101');
ok(G.validate({ doorplate: { book: [{ id: 'bad', author: 'a', at: 1, text: 't' }] } }).issues
  .some((x) => x.code === 'G102'), '坏条目 → G102');
ok(G.validate({ doorplate: { book: [MSG(1, 1), MSG(1, 2)] } }).issues
  .some((x) => x.code === 'G103'), '重复 id → G103');
ok(G.validate({ doorplate: { book: fiftyOne } }).issues
  .some((x) => x.code === 'G104'), '超过 50 条 → G104');

/* ── 组 5：页面接线与契约 ─────────────────────── */
const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-guestbook.js');
ok(tag > 0, '页面加载 plot-guestbook.js');
ok(tag > html.indexOf('js/plot-visitor.js'), '留言簿模块在访客页模块之后加载');
ok(tag < html.indexOf('js/ui.js'), '留言簿模块先于 ui.js 加载');
for (const id of ['gbText', 'btnGbLeave', 'vpBook']) {
  ok(html.includes('id="' + id + '"'), '页面含留言簿元素 #' + id);
}
ok(html.includes('class="vp-leave"'), '页面含留言簿输入条样式钩子');

const uiSrc = readText('demo/js/ui.js');
for (const name of ['UI.guestbookModel', 'UI.leaveGuestbook', 'UI.removeGuestbook']) {
  ok(uiSrc.includes(name), 'UI 有留言簿入口 ' + name);
}
ok(uiSrc.includes('plotGuestbook'), 'UI 调用 plotGuestbook 模块');
ok(uiSrc.includes('vp-del'), 'UI 渲染删除按钮');
ok(uiSrc.includes('canDelete'), 'UI 只在本人条目上给删除按钮');

const css = readText('demo/css/app.css');
ok(css.includes('.vp-leave'), '样式含留言输入条');
ok(css.includes('.vp-del'), '样式含删除按钮');

const schema = readJson('plot.schema.json');
eq(schema.properties.doorplate.properties.book.maxItems, 50, '既有留言上限保留');
eq(schema.properties.doorplate.properties.book.items.required.length, 4, '既有留言必填项保留');
eq(schema.properties.doorplate.additionalProperties, false, '门牌仍拒绝未知字段');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!schema.required.includes('doorplate'), 'doorplate 仍是可选字段');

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

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
