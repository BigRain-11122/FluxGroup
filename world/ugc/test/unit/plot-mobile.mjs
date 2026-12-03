#!/usr/bin/env node
/**
 * M22 移动端只读页单测（L1 unit）
 * 直接加载演示层同一份 plot-mobile.js，验证：
 *   - 竖屏三行卡：作者 / 年份、边契约状态、一句评语（优先级与兜底）
 *   - 浏览：归一 / 去重 / 筛选 / 排序 / 分页；收藏与分享深链
 *   - 自检 X101..X104、页面接线、schema 与资产注册表契约未破坏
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

const M = require(path.join(DIR, 'plot-mobile.js'));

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

const CREATE_AT = Date.UTC(2024, 4, 1);
const EDIT_AT = Date.UTC(2025, 7, 9);

const MSG = (n, at, text, author) => ({
  id: 'm-' + String(n).padStart(4, '0'),
  author: author || '阿明',
  at: at,
  text: text || ('第 ' + n + ' 条')
});

const EDGES = {
  n: [{ kind: 'road', offset: 2, width: 6 }],
  e: [{ kind: 'wall' }],
  s: [{ kind: 'road' }],
  w: [{ kind: 'open' }]
};

const plot = {
  id: 'city-01/p-0033',
  author: { id: 'u7', name: '阿澄' },
  kind: 'res',
  palette: 'warm',
  edges: EDGES,
  history: [
    { author: '阿澄', at: CREATE_AT, action: 'create' },
    { author: '阿澄', at: EDIT_AT, action: 'edit', note: '补了一盏灯' }
  ],
  doorplate: {
    no: '0033',
    visits: 7,
    likes: 5,
    book: [
      MSG(1, EDIT_AT, '今天路过，灯光很暖'),
      MSG(2, EDIT_AT + 1000, '屋顶那盏灯一到晚上就亮')
    ]
  }
};

/* ── 组 1：三行卡 ─────────────────────────────── */
const c = M.cardOf(plot);
eq(c.id, 'city-01/p-0033', '卡片带地块编号');
eq(c.no, '0033', '卡片带门牌号');
eq(c.label, '门牌 0033', '卡片标签取门牌号');
eq(c.author, '阿澄', '卡片取作者名');
eq(c.year, 2024, '年份取年轮里最早的一笔（立项年）');
eq(M.yearOf(plot), 2024, 'yearOf 取立项年份');
eq(c.authorYear || c.lines[0].text, '阿澄 · 2024', '第一行 = 作者 + 年份');
eq(c.lines.length, 3, '卡片固定三行');
eq(c.lines[0].key, 'authorYear', '第一行键 = authorYear');
eq(c.lines[1].key, 'edges', '第二行键 = edges');
eq(c.lines[2].key, 'remark', '第三行键 = remark');
eq(c.lines[0].label, '作者 / 年份', '第一行标签');
eq(c.lines[1].label, '边契约', '第二行标签');
eq(c.lines[2].label, '一句评语', '第三行标签');
ok(c.lines.every((l) => typeof l.text === 'string' && l.text.length > 0), '三行都是非空文本');
eq(c.edge.code, 'SEALED', '四边都声明 = SEALED');
eq(c.edge.declared, 4, '四边声明数 = 4');
eq(c.edge.counts.road, 2, '路接口计数 = 2');
eq(c.edge.counts.wall, 1, '墙接口计数 = 1');
eq(c.edge.counts.open, 1, '开口计数 = 1');
eq(c.edge.counts.water, 0, '水接口计数 = 0');
eq(c.edge.text, '四边已接 · 路2 墙1 开口1', '边契约行写明接口构成');
eq(c.remark.source, 'book', '有留言时评语取最新留言');
eq(c.remark.text, '屋顶那盏灯一到晚上就亮', '评语取最新一条留言（按时间）');
eq(c.messages, 2, '卡片统计留言数');
eq(c.ring, 2, '卡片统计年轮数');
eq(c.likes, 5, '卡片带点赞数');
eq(c.visits, 7, '卡片带访客数');
eq(c.share, 'flux://plot/city-01/p-0033', '卡片带分享深链');
eq(c.favorite, false, '未收藏时 favorite=false');
eq(c.current, false, '未指定当前地块时 current=false');
eq(M.cardOf(plot, { current: 'city-01/p-0033' }).current, true, '传 current 时标记本块');
eq(M.cardOf(plot, { favorites: ['city-01/p-0033'] }).favorite, true, '传收藏时标记已收藏');
eq(M.format(c), '阿澄 · 2024\n四边已接 · 路2 墙1 开口1\n屋顶那盏灯一到晚上就亮', 'format 输出三行');
eq(M.format(plot), M.format(c), 'format 接受地块原对象');

const noYear = M.cardOf({ id: 'city-01/p-0002', author: '匿名者' });
eq(noYear.year, 0, '没有年轮时年份 = 0');
eq(noYear.lines[0].text, '匿名者', '没有年份时第一行只写作者');
eq(noYear.edge.code, 'E_MISSING', '缺 edges = E_MISSING');
eq(noYear.edge.text, '四边未确认', '缺 edges 行写「四边未确认」');

const bare = M.cardOf({ id: 'city-01/p-0007', kind: 'park', palette: 'cool', density: 0.4 });
eq(bare.author, '匿名', '世界瓦片没有作者时显示匿名');
eq(bare.year, 0, '世界瓦片没有年份');
eq(bare.kindLabel, '公园', '世界瓦片带类型标签');
eq(bare.edge.code, 'RESERVED', '未建瓦片 = RESERVED');
eq(bare.edge.text, '预留地块 · 四边未定', '未建瓦片边契约行');
eq(bare.remark.source, 'palette', '未建瓦片评语按配色兜底');
eq(bare.remark.text, '冷调灯光，夜里看更安静', '配色兜底评语内容');
eq(bare.share, 'flux://plot/city-01/p-0007', '未建瓦片也有分享深链');

eq(M.edgeStateOf({}).code, 'E_MISSING', 'edgeStateOf 缺对象 = E_MISSING');
eq(M.edgeStateOf({ edges: { n: [], e: [], s: [], w: [] } }).code, 'EMPTY', '四边空数组 = EMPTY');
eq(M.edgeStateOf({ edges: { n: [], e: [], s: [], w: [] } }).text, '四边待定', '四边空数组文案');
eq(M.edgeStateOf({ edges: { n: [{ kind: 'road' }], e: [{ kind: 'wall' }], s: [], w: [] } }).text,
  '已接 2/4 边 · 路1 墙1', '部分接边写明进度与构成');
eq(M.edgeStateOf({ edges: { n: [{ kind: 'bogus' }], e: [{ kind: 'wall' }], s: [], w: [] } }).declared,
  1, '非法接口类型不计入声明数');
eq(M.edgeStateOf(plot).ok, true, '四边齐全 ok=true');

eq(M.remarkOf({ history: [{ author: 'A', at: 5, action: 'edit', note: '旧墙换新' }] }).source,
  'ring', '无留言时评语取最新年轮备注');
eq(M.remarkOf({ palette: 'cool' }).source, 'palette', '无留言无备注时按配色兜底');
eq(M.remarkOf({ kind: 'shop' }).source, 'kind', '无配色时按类型兜底');
eq(M.remarkOf({}).source, 'empty', '什么都没有时用空评语');
eq(M.remarkOf({}).text, '还没有人留下评语', '空评语文案');

const longText = '甲'.repeat(60);
const longCard = M.cardOf({
  id: 'city-01/p-0008',
  doorplate: { book: [MSG(1, 10, longText)] }
});
eq(longCard.remark.text.length, 48, '超长评语截到 48 字');
ok(longCard.remark.text.endsWith('…'), '超长评语以省略号收尾');

const badBook = M.cardOf({
  id: 'city-01/p-0009',
  palette: 'warm',
  doorplate: { book: [{ id: 'bad', author: '', at: -1, text: '' }, MSG(1, 20, '留下的第一句')] }
});
eq(badBook.messages, 1, '坏留言跳过、只算有效条目');
eq(badBook.remark.text, '留下的第一句', '坏留言不参与评语选择');

/* ── 组 2：竖屏浏览 / 收藏 / 分享 ─────────────── */
const P = (n, extra) => Object.assign({
  id: 'city-01/p-' + String(n).padStart(4, '0'),
  author: { name: '阿澄' },
  edges: EDGES,
  history: [{ author: '阿澄', at: n * 1000, action: 'create' }],
  doorplate: { likes: n, visits: n * 2 }
}, extra || {});

const src = [
  P(1),
  P(2, { kind: 'res', doorplate: { likes: 9, visits: 20 } }),
  P(3, { kind: 'res' }),
  P(4, { kind: 'shop' }),
  P(5, { kind: 'park' }),
  P(6, { kind: 'tower', history: [{ author: '阿澄', at: 6000, action: 'edit' }] }),
  { id: 'city-01/p-0007', kind: 'farm', palette: 'warm', density: 0.4 },
  P(1, { doorplate: { likes: 99, visits: 999 } }),
  { id: 'not-a-plot' }
];

const first = M.cards(src, { limit: 3 });
eq(first.ok, true, 'cards 返回 ok');
eq(first.code, 'CARDS', 'cards 返回 CARDS');
eq(first.layout, 'portrait', '竖屏布局');
eq(first.columns, 1, '单栏');
eq(first.total, 7, '去重与坏记录跳过后共 7 块');
eq(first.pages, 3, '每页 3 块时共 3 页');
eq(first.page, 0, '默认第一页');
eq(first.shown, 3, '第一页 3 块');
eq(first.hasMore, true, '第一页还有更多');
eq(first.rows[0].id, 'city-01/p-0006', '最近排序：最新一笔在前');
eq(first.rows[1].id, 'city-01/p-0005', '最近排序第二块');
eq(first.rows[2].id, 'city-01/p-0004', '最近排序第三块');
eq(first.rows[1].lines.length, 3, '浏览行仍是三行卡');
eq(M.cards(src, { limit: 3 }).rows[0].id, first.rows[0].id, '同参两跑顺序一致');

const dupFirst = M.cards(src, { limit: 7 }).rows.find((r) => r.id === 'city-01/p-0001');
eq(dupFirst.likes, 1, '同编号只留第一条（后到的 99 赞不算）');

const last = M.cards(src, { limit: 3, page: 2 });
eq(last.page, 2, '第三页');
eq(last.shown, 1, '第三页只剩 1 块');
eq(last.hasMore, false, '第三页没有更多');
eq(last.rows[0].id, 'city-01/p-0007', '第三页是最早的一块');

const clamped = M.cards(src, { limit: 3, page: 99 });
eq(clamped.page, 2, '越界页码夹到最后一页');
eq(clamped.offset, 6, '越界页码 offset 落在最后一页');

eq(M.cards(src, { limit: 999 }).limit, M.MAX_LIMIT, 'limit 上限夹到 MAX_LIMIT');
eq(M.cards(src, { limit: 0 }).limit, M.PAGE_LIMIT, 'limit=0 回退默认页长');
eq(M.cards(src, { limit: 3, page: 0 }, {}).page, 0, 'page 缺省 0');

const hot = M.cards(src, { limit: 7, sort: 'hot' });
eq(hot.rows[0].id, 'city-01/p-0002', '热门排序：点赞 / 留言 / 年轮加权最高在前');
eq(hot.rows[1].id, 'city-01/p-0006', '热门排序第二块');
eq(hot.rows[2].id, 'city-01/p-0005', '热门排序第三块');

const byNo = M.cards(src, { limit: 7, sort: 'no' });
eq(byNo.rows[0].id, 'city-01/p-0001', '门牌排序从 0001 起');
eq(byNo.rows[6].id, 'city-01/p-0007', '门牌排序到 0007 止');

const res = M.cards(src, { limit: 7, kind: 'res' });
eq(res.total, 2, '类型筛选只留住宅');
ok(res.rows.every((r) => r.kind === 'res'), '类型筛选结果全为住宅');

const favs = M.cards(src, { limit: 7, favorites: ['city-01/p-0003', 'bad', 'city-01/p-0005'] });
eq(favs.favorites, 2, '收藏表跳过非法编号');
eq(favs.rows.filter((r) => r.favorite).length, 2, '两块被标记收藏');

const onlyFav = M.cards(src, { limit: 7, favOnly: true, favorites: ['city-01/p-0003'] });
eq(onlyFav.total, 1, '只看收藏时只剩 1 块');
eq(onlyFav.rows[0].id, 'city-01/p-0003', '只看收藏命中正确地块');

const badInput = M.cards(null);
eq(badInput.ok, false, '非列表输入返回 ok=false');
eq(badInput.code, 'E_LIST', '非列表输入返回 E_LIST');
eq(badInput.rows.length, 0, '非列表输入无行');
eq(M.cards([]).pages, 1, '空表也返回 1 页，页面不留白');

const baseFav = ['city-01/p-0001'];
const add = M.toggleFav(baseFav, 'city-01/p-0003');
eq(add.ok, true, '收藏切换成功');
eq(add.code, 'ADDED', '新收藏返回 ADDED');
eq(add.on, true, '新收藏 on=true');
eq(add.list.join(','), 'city-01/p-0001,city-01/p-0003', '收藏列表排序后返回');
eq(baseFav.length, 1, '收藏切换不改写入参');

const removed = M.toggleFav(add.list, 'city-01/p-0001');
eq(removed.code, 'REMOVED', '再点一次返回 REMOVED');
eq(removed.on, false, '取消收藏 on=false');
eq(removed.list.join(','), 'city-01/p-0003', '取消后只剩另一块');
eq(M.toggleFav(new Set(['city-01/p-0002']), 'city-01/p-0001').list.join(','),
  'city-01/p-0001,city-01/p-0002', '收藏表接受 Set 入参');
eq(M.toggleFav([], 'bad').code, 'E_ID', '非法编号拒绝收藏');
eq(M.toggleFav([], 'bad').ok, false, '非法编号收藏 ok=false');

eq(M.shareLink('city-01/p-0033'), 'flux://plot/city-01/p-0033', '分享深链按地块编号生成');
eq(M.shareLink('bad'), '', '非法编号没有分享深链');
eq(M.shareLink(null), '', '空编号没有分享深链');

/* ── 组 3：自检 / 页面接线 / 契约 ─────────────── */
eq(M.validate([{ id: 'city-01/p-0001' }, { id: 'city-01/p-0002' }]).ok, true, '合法表自检通过');
eq(M.validate([]).ok, true, '空表自检通过');
eq(M.validate(null).ok, false, '非表自检失败');
eq(M.validate(null).issues[0].code, 'X101', '非表 → X101');
ok(M.validate([{ id: 'x' }]).issues.some((x) => x.code === 'X102'), '非法编号 → X102');
ok(M.validate([{ id: 'city-01/p-0001' }, { id: 'city-01/p-0001' }])
  .issues.some((x) => x.code === 'X103'), '重复编号 → X103');
ok(M.validate([{ id: 'city-01/p-0001', edges: { n: 'x' } }])
  .issues.some((x) => x.code === 'X104'), '边契约形状非法 → X104');
eq(M.validate([{ id: 'city-01/p-0001', edges: EDGES }]).ok, true, '合法边契约不报错');

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-mobile.js');
ok(tag > 0, '页面加载 plot-mobile.js');
ok(tag > html.indexOf('js/plot-visitor.js'), '移动端页在访客页模块之后加载');
ok(tag < html.indexOf('js/ui.js'), '移动端页先于 ui.js 加载');
ok(html.includes('class="mobile-page"'), '页面含移动端容器样式钩子');
for (const id of ['mobilePage', 'btnMobile', 'btnMobileClose', 'mobileList', 'mpStats',
  'mpPage', 'btnMobilePrev', 'btnMobileNext', 'mobileSort']) {
  ok(html.includes('id="' + id + '"'), '页面含移动端元素 #' + id);
}

const uiSrc = readText('demo/js/ui.js');
for (const name of ['UI.openMobilePage', 'UI.closeMobilePage', 'UI.renderMobilePage',
  'UI.mobileModel', 'UI.mobileSource', 'UI.toggleMobileFav', 'UI.shareMobile']) {
  ok(uiSrc.includes(name), 'UI 有移动端入口 ' + name);
}
ok(uiSrc.includes('plotMobile'), 'UI 调用 plotMobile 模块');
ok(uiSrc.includes("getElementById('mobilePage')"), 'UI 读取移动端容器');

const css = readText('demo/css/app.css');
ok(css.includes('.mobile-page'), '样式含移动端容器');
ok(css.includes('.mp-card'), '样式含竖屏卡片');
ok(css.includes('.mcard-line'), '样式含三行卡行');

const modSrc = readText('demo/js/plot-mobile.js');
ok(!/require\s*\(/.test(modSrc), '模块零 require 依赖');
ok(!/document\./.test(modSrc), '模块不碰 DOM');
ok(!/window\./.test(modSrc), '模块不读全局 window');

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

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(schema.required.includes('edges'), 'edges 仍是必填字段');
ok(!!schema.properties.history, '既有 history 字段仍在');
ok(!!schema.properties.doorplate, '既有 doorplate 字段仍在');
eq(schema.properties.edges.additionalProperties, false, 'edges 仍拒绝未知字段');
eq(schema.properties.doorplate.additionalProperties, false, 'doorplate 仍拒绝未知字段');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
