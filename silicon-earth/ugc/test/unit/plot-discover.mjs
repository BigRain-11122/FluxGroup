#!/usr/bin/env node
/**
 * M18 发现页单测（L1 unit）
 * 直接加载演示层同一份 plot-discover.js，验证：
 *   - 世界浏览：排序 / 类型与城域筛选 / 分页 / 坏记录与重号容忍
 *   - 精选：热度打分、理由分型、上限与并列稳定
 *   - 搜索：空查询拒绝、多词 AND、大小写与中文类型词、分页
 *   - 总览：三入口、城域 / 类型分布、自检 F101..F103、格式化
 *   - 页面接线、加载顺序、schema / 资产注册表零删除
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const D = require(path.join(ROOT, 'demo', 'js', 'plot-discover.js'));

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

const M1 = { id: 'm-0001', author: '阿明', at: 150, text: '好地方' };
const M2 = { id: 'm-0002', author: '阿亮', at: 250, text: '再来' };

const P1 = {
  id: 'city-01/p-0003', author: '阿澄', kind: 'res', palette: 'warm', density: 0.4,
  doorplate: { no: '0003', visits: 7, likes: 5, book: [M1] },
  history: [
    { author: '阿澄', at: 100, action: 'create' },
    { author: '访客乙', at: 400, action: 'edit' }
  ]
};
const P2 = {
  id: 'city-01/p-0011', author: { id: 'u2', name: '老周' }, kind: 'shop', palette: 'neon', density: 0.9,
  doorplate: { no: '0011', visits: 20, likes: 1, book: [] },
  history: [{ author: '老周', at: 900, action: 'create' }]
};
const P3 = {
  id: 'city-01/p-0100', author: '小满', kind: 'park', palette: 'cool', density: 0.1,
  doorplate: { no: '0100', visits: 0, likes: 0 }, history: []
};
const P4 = {
  id: 'city-01/p-0033', author: '阿澄', kind: 'tower', palette: 'mono', density: 1,
  doorplate: { no: '0033', visits: 3, likes: 9, book: [M1, M2] }, history: []
};
const LIST = [P1, P2, P3, P4];

const ids = (rows) => rows.map((r) => r.id);

/* ── 组 1：世界浏览 ───────────────────────────── */
eq(D.VERSION, 1, '模块版本 1');
eq(D.PAGE_SCHEMA, 'flux.discover/1', '页面 schema 标识');
eq(D.ENTRIES.length, 3, '三个入口');
eq(D.ENTRY_KEYS.join(','), 'browse,featured,search', '入口顺序 = 世界浏览 / 精选 / 搜索');
eq(D.ENTRIES[0].label, '世界浏览', '第一入口是世界浏览');
eq(D.ENTRIES[1].label, '精选', '第二入口是精选');
eq(D.ENTRIES[2].label, '搜索', '第三入口是搜索');
const entriesCopy = D.entries();
eq(entriesCopy.length, 3, 'entries() 返回三张入口卡');
entriesCopy.pop();
eq(D.entries().length, 3, 'entries() 返回副本，改它不污染目录');
eq(D.KINDS.length, 6, '六类地块');
eq(D.DEFAULT_LIMIT, 10, '默认每页 10 块');
eq(D.MAX_LIMIT, 50, '单页上限 50 块');
eq(D.MAX_FEATURED, 12, '精选上限 12 块');

const b0 = D.browse(LIST);
eq(b0.ok, true, 'browse 成功');
eq(b0.code, 'BROWSE', 'browse 返回 BROWSE');
eq(b0.entry, 'browse', 'browse 自带入口键');
eq(b0.total, 4, 'browse 统计全城 4 块');
eq(b0.shown, 4, '不足一页时全给');
eq(b0.hasMore, false, '第一页没有更多');
eq(b0.filters.sort, 'recent', '默认按最近排序');
eq(b0.filters.kind, 'all', '默认全部类型');
eq(ids(b0.rows).join(','), 'city-01/p-0011,city-01/p-0003,city-01/p-0033,city-01/p-0100',
  '最近排序：年轮新的在前，无年轮按编号');
eq(b0.rows[1].text, '门牌 0003 · 住宅 · 阿澄 · 赞 5 · 访客 7 · 留言 1 · 年轮 2',
  '行文案含门牌 / 类型 / 作者 / 四项计数');
eq(b0.rows[1].score, 43, '热度分 = 赞25 + 留言3 + 年轮4 + 访客7 + 密度4');

const hot = D.browse(LIST, { sort: 'hot' });
eq(ids(hot.rows).join(','), 'city-01/p-0033,city-01/p-0003,city-01/p-0011,city-01/p-0100',
  '热度排序');
eq(hot.rows[0].score, 64, '最高热度 64');
eq(ids(D.browse(LIST, { sort: 'likes' }).rows).join(','),
  'city-01/p-0033,city-01/p-0003,city-01/p-0011,city-01/p-0100', '点赞排序');
eq(ids(D.browse(LIST, { sort: 'visits' }).rows).join(','),
  'city-01/p-0011,city-01/p-0003,city-01/p-0033,city-01/p-0100', '访客排序');
eq(ids(D.browse(LIST, { sort: 'no' }).rows).join(','),
  'city-01/p-0003,city-01/p-0011,city-01/p-0033,city-01/p-0100', '门牌排序');
eq(ids(D.browse(LIST, { sort: 'id' }).rows).join(','),
  'city-01/p-0003,city-01/p-0011,city-01/p-0033,city-01/p-0100', '编号排序');
eq(D.browse(LIST, { sort: 'bogus' }).filters.sort, 'recent', '非法排序回默认');

const page1 = D.browse(LIST, { limit: 2 });
eq(page1.shown, 2, 'limit=2 只给两行');
eq(page1.hasMore, true, 'limit=2 还有更多');
const page2 = D.browse(LIST, { limit: 2, offset: 2 });
eq(ids(page2.rows).join(','), 'city-01/p-0033,city-01/p-0100', '第二页续上');
eq(page2.hasMore, false, '第二页到底');
eq(D.browse(LIST, { limit: 2, offset: 4 }).rows.length, 0, '越界页给空列表');
eq(D.browse(LIST, { limit: 999 }).filters.limit, 50, 'limit 夹到 50');

eq(D.browse(LIST, { kind: 'park' }).total, 1, '类型筛选：公园只有 1 块');
eq(D.browse(LIST, { kind: 'park' }).rows[0].id, 'city-01/p-0100', '类型筛选命中 p-0100');
eq(D.browse(LIST, { kind: 'bogus' }).filters.kind, 'all', '非法类型回全部');
eq(D.browse(LIST, { domain: 'CITY-01' }).total, 4, '城域筛选大小写不敏感');
eq(D.browse(LIST, { domain: 'city-02' }).total, 0, '别的城域为空');

const junk = LIST.concat([null, 'x', { id: 'nope' }, { id: 'city-01/p-0033', doorplate: { likes: 999 } }]);
const bJunk = D.browse(junk);
eq(bJunk.total, 4, '坏记录跳过、重号只留第一条');
eq(bJunk.rows[1].id, 'city-01/p-0003', '重号保留的是先出现的那条');
eq(bJunk.rows[1].likes, 5, '重号不覆盖已有计数');
eq(D.browse([]).total, 0, '空城给空列表');
eq(D.browse([]).rows.length, 0, '空城没有行');

const tileOnly = D.browse([{ id: 'city-01/p-0001', i: 0, j: 0, kind: 'plaza', palette: 'warm', density: 0.5 }]);
eq(tileOnly.total, 1, '世界瓦片记录也能进发现页');
eq(tileOnly.rows[0].author, '匿名', '瓦片无作者显示匿名');
eq(tileOnly.rows[0].no, '0001', '瓦片无门牌按编号补');
eq(tileOnly.rows[0].kindLabel, '广场', '瓦片类型带中文标签');

/* ── 组 2：精选 ───────────────────────────────── */
const f0 = D.featured(LIST);
eq(f0.ok, true, 'featured 成功');
eq(f0.code, 'FEATURED', 'featured 返回 FEATURED');
eq(f0.total, 4, '精选池 4 块');
eq(f0.shown, 4, '不足上限全给');
eq(ids(f0.rows).join(','), 'city-01/p-0033,city-01/p-0003,city-01/p-0011,city-01/p-0100',
  '精选按热度降序');
eq(f0.rows[0].reason.code, 'liked', '高赞地块理由 = 最受欢迎');
eq(f0.rows[0].reason.label, '最受欢迎', '理由文案');
eq(f0.rows[3].reason.code, 'pick', '全零地块理由 = 街区推荐');
eq(f0.rows[3].reason.label, '街区推荐', '兜底文案');

const R1 = { id: 'city-01/p-0200', doorplate: { no: '0200', book: [M1, M2], likes: 0, visits: 0 } };
const R2 = { id: 'city-01/p-0201', history: [{ author: '无名', at: 10, action: 'edit' }] };
const R3 = { id: 'city-01/p-0202' };
const R4 = { id: 'city-01/p-0203', doorplate: { likes: 4 } };
const reasons = D.featured([R1, R2, R3, R4]);
eq(reasons.rows[0].reason.code, 'liked', '有赞 → 最受欢迎');
eq(reasons.rows[1].reason.code, 'talked', '无赞有留言 → 留言热闹');
eq(reasons.rows[1].reason.label, '留言热闹', '留言理由文案');
eq(reasons.rows[2].reason.code, 'story', '只有年轮 → 有新故事');
eq(reasons.rows[3].reason.code, 'pick', '全空 → 街区推荐');

const f2 = D.featured(LIST, { limit: 2 });
eq(f2.shown, 2, 'limit=2 只给两块');
eq(f2.rows[0].id, 'city-01/p-0033', 'limit 截断保留最高热度');
eq(D.featured(LIST, { limit: 99 }).limit, 12, '精选上限夹到 12');
eq(D.featured(LIST, { limit: 99 }).shown, 4, '上限大于池子时全给');
eq(D.featured(LIST, { kind: 'park' }).total, 1, '精选按类型过滤');
eq(D.featured(LIST, { kind: 'park' }).rows[0].id, 'city-01/p-0100', '精选类型命中');
eq(D.featured([]).rows.length, 0, '空城精选为空');
eq(D.featured([]).ok, true, '空城精选不报错');

const tie = D.featured([{ id: 'city-01/p-0002' }, { id: 'city-01/p-0001' }]);
eq(ids(tie.rows).join(','), 'city-01/p-0001,city-01/p-0002', '同分按编号升序');

/* ── 组 3：搜索 ───────────────────────────────── */
const empty = D.search(LIST, '');
eq(empty.ok, false, '空查询不返回全城');
eq(empty.code, 'E_QUERY', '空查询返回 E_QUERY');
eq(empty.rows.length, 0, '空查询没有行');
eq(D.search(LIST, '   ').code, 'E_QUERY', '纯空格也算空查询');
eq(D.searchTerms(' a  b c d e ').length, 4, '关键词最多 4 个');

const byAuthor = D.search(LIST, '阿澄');
eq(byAuthor.ok, true, '作者搜索成功');
eq(byAuthor.code, 'SEARCH', '搜索返回 SEARCH');
eq(byAuthor.total, 2, '作者命中两块');
eq(ids(byAuthor.rows).join(','), 'city-01/p-0033,city-01/p-0003', '搜索结果按热度排序');
eq(byAuthor.q, '阿澄', '回显查询词');
eq(byAuthor.terms.join(','), '阿澄', '回显分词');

eq(D.search(LIST, 'CITY-01').total, 4, '编号搜索大小写不敏感');
eq(D.search(LIST, ' 阿澄 ').q, '阿澄', '查询词首尾空白被裁掉');
eq(D.search(LIST, '阿澄 住宅').total, 1, '多词 AND');
eq(D.search(LIST, '阿澄 住宅').rows[0].id, 'city-01/p-0003', '多词 AND 命中 p-0003');
eq(D.search(LIST, '高塔').total, 1, '按中文类型名搜索');
eq(D.search(LIST, '霓虹').total, 1, '按配色搜索');
eq(D.search(LIST, 'p-0033').total, 1, '按编号片段搜索');
eq(D.search(LIST, '不存在').total, 0, '无匹配给空结果');
eq(D.search(LIST, '不存在').ok, true, '无匹配不是错误');
eq(D.search(LIST, '住宅', { limit: 1 }).hasMore, false, '结果不足一页没有更多');
eq(D.search(LIST, 'city-01', { limit: 2 }).hasMore, true, '结果超过一页有更多');
eq(D.search(LIST, 'city-01', { offset: 4, limit: 2 }).rows.length, 0, '搜索越界给空');
eq(D.search(LIST, '高塔', { kind: 'park' }).total, 0, '搜索也受类型筛选');

/* ── 组 4：总览 / 自检 / 格式化 ───────────────── */
const pg = D.page(LIST);
eq(pg.ok, true, 'page 成功');
eq(pg.code, 'PAGE', 'page 返回 PAGE');
eq(pg.total, 4, 'page 统计全城');
eq(pg.entries.length, 3, 'page 带三个入口');
eq(pg.entries.map((e) => e.key).join(','), 'browse,featured,search', '入口顺序稳定');
eq(pg.domains.length, 1, '只有一个城域');
eq(pg.domains[0].domain, 'city-01', '城域名');
eq(pg.domains[0].count, 4, '城域地块数');
eq(pg.kinds.res, 1, '类型分布：住宅 1');
eq(pg.kinds.shop, 1, '类型分布：商铺 1');
eq(pg.kinds.park, 1, '类型分布：公园 1');
eq(pg.kinds.tower, 1, '类型分布：高塔 1');
eq(pg.kinds.farm, 0, '类型分布：农田 0');
eq(pg.kinds.plaza, 0, '类型分布：广场 0');
eq(pg.featured.length, 3, '总览给精选前三');
eq(pg.featured[0].id, 'city-01/p-0033', '总览精选第一位');
eq(pg.empty, false, '有地块时 empty=false');
eq(D.page(LIST, { limit: 2 }).featured.length, 2, '总览精选条数可调');
const pgEmpty = D.page([]);
eq(pgEmpty.total, 0, '空城总览 0 块');
eq(pgEmpty.empty, true, '空城 empty=true');
eq(pgEmpty.domains.length, 0, '空城没有城域');
eq(pgEmpty.featured.length, 0, '空城没有精选');

eq(D.validate(LIST).ok, true, '正常表自检通过');
eq(D.validate(LIST).issues.length, 0, '正常表没有 issue');
eq(D.validate([]).ok, true, '空表自检通过');
eq(D.validate(null).ok, false, '非表自检失败');
eq(D.validate(null).issues[0].code, 'F101', '非表 → F101');
const badTable = D.validate([{ id: 'bad' }, 'x', { id: 'city-01/p-0001' }, { id: 'city-01/p-0001' }]);
eq(badTable.ok, false, '坏表自检失败');
eq(badTable.issues.filter((x) => x.code === 'F102').length, 2, '非法编号 / 非对象各一条 F102');
eq(badTable.issues.filter((x) => x.code === 'F103').length, 1, '重号一条 F103');

eq(D.format(P1), '门牌 0003 · 住宅 · 阿澄 · 赞 5 · 访客 7 · 留言 1 · 年轮 2', 'format 输出一行文案');
eq(D.format(b0.rows[1]), b0.rows[1].text, 'format 接受行模型');
eq(D.format({ id: 'bad' }), '', '非法记录 format 给空串');
eq(D.entryOf(null), null, 'entryOf 拒绝空值');
eq(D.entryOf({ id: 'nope' }), null, 'entryOf 拒绝非法编号');
eq(D.entryOf({ id: 'city-01/p-0009' }).no, '0009', '缺门牌按编号补');
eq(D.entryOf({ id: 'city-01/p-0009' }).author, '匿名', '缺作者显示匿名');
eq(D.plateNo('city-01/p-0007'), '0007', 'plateNo 取四位号');
eq(D.plateNo('bad'), '', 'plateNo 非法给空');
eq(D.domainOf('city-01/p-0007'), 'city-01', 'domainOf 取城域');
eq(D.domainOf('bad'), '', 'domainOf 非法给空');

const snap = JSON.stringify(LIST);
D.browse(LIST, { sort: 'hot' });
D.featured(LIST);
D.search(LIST, '阿澄');
D.page(LIST);
eq(JSON.stringify(LIST), snap, '所有读接口零改写输入');

/* ── 组 5：页面接线 / 契约 ────────────────────── */
const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-discover.js');
ok(tag > 0, '页面加载 plot-discover.js');
ok(tag > html.indexOf('js/plot-order-board.js'), '发现模块在订单板之后加载');
ok(tag < html.indexOf('js/edit.js'), '发现模块先于 edit.js 加载');
ok(tag < html.indexOf('js/ui.js'), '发现模块先于 ui.js 加载');
ok(html.includes('data-tab="discover"'), '左栏有发现 tab');
ok(html.includes('data-page="discover"'), '左栏有发现页容器');
for (const id of ['discoverEntries', 'discoverSort', 'discoverKind', 'discoverSearch',
  'discoverSummary', 'discoverList', 'btnDiscoverMore', 'btnDiscoverRandom']) {
  ok(html.includes('id="' + id + '"'), '页面含发现页元素 #' + id);
}
for (const key of ['data-discover="browse"', 'data-discover="featured"', 'data-discover="search"']) {
  ok(html.includes(key), '页面含入口 ' + key);
}

const uiSrc = readText('demo/js/ui.js');
for (const name of ['U.plotDiscover', 'UI.renderDiscover', 'UI.setDiscoverEntry',
  'UI.setDiscoverFilter', 'UI.discoverSource', 'UI.openDiscover', 'UI.discoverRandom']) {
  ok(uiSrc.includes(name), 'UI 有发现页入口 ' + name);
}
ok(uiSrc.includes("if (name === 'discover') UI.renderDiscover();"), '切到发现 tab 会自动重绘');
ok(uiSrc.includes('data-plot-id'), '行点击按地块编号打开门牌页');
ok(uiSrc.includes('D.SORT_LABEL'), '排序文案复用模块常量');

const css = readText('demo/css/app.css');
ok(css.includes('.discover-entries'), '样式含入口条');
ok(css.includes('.disc-entry'), '样式含入口按钮');
ok(css.includes('.disc-row'), '样式含结果行');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!schema.required.includes('doorplate'), 'doorplate 仍是可选字段');
eq(schema.properties.doorplate.properties.likes.type, 'integer', '既有 likes 字段保留');
eq(schema.properties.doorplate.additionalProperties, false, 'doorplate 仍拒绝未知字段');
eq(schema.properties.history.maxItems, 200, '既有年轮上限保留');
ok(!!schema.properties.rooms, '既有 rooms 字段仍在');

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
