#!/usr/bin/env node
/**
 * M14 门牌页（访客视角）单测（L1 unit）
 * 直接加载演示层同一份 plot-visitor.js，验证：
 *   - 访客页模型：作者 / 年轮 / 留言簿 / 点赞 / 本人或访客视角
 *   - 点赞：只增、坏数据归零、输入零改写、门牌其他字段原样保留
 *   - 摘要与格式、自检 V101
 *   - schema 可选 likes、页面接线、契约字段未删除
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

const V = require(path.join(DIR, 'plot-visitor.js'));
const DP = require(path.join(DIR, 'plot-doorplate.js'));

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
  history: [
    { author: '阿澄', at: 100, action: 'create' },
    { author: '阿澄', at: 200, action: 'place' },
    { author: '访客乙', at: 300, action: 'edit', note: '改了屋顶' },
    { author: '访客丙', at: 400, action: 'submit', op: 'op-1' }
  ],
  doorplate: {
    no: '0033',
    visits: 7,
    likes: 5,
    book: [MSG(1, 150), MSG(2, 350), MSG(3, 250)]
  }
};

/* ── 组 1：访客页模型 ─────────────────────────── */
const v = V.view(plot, { viewer: '路人甲', ringLimit: 3, bookLimit: 2 });
eq(v.id, 'city-01/p-0033', '模型带地块号');
eq(v.no, '0033', '模型带门牌号');
eq(v.label, '门牌 0033', '模型带门牌标签');
eq(v.author, '阿澄', '模型取作者名');
eq(v.visits, 7, '模型取访客数');
eq(v.likes, 5, '模型取点赞数');
eq(v.messages, 3, '模型统计留言总数');
eq(v.ringTotal, 4, '模型统计年轮总数');
eq(v.ring.length, 3, '年轮按 ringLimit 截断');
eq(v.ring[0].action, 'submit', '年轮新→旧：最新一条在前');
eq(v.ring[0].label, '提交', '年轮动作带中文标签');
eq(v.ring[1].action, 'edit', '年轮第二条');
eq(v.ring[2].action, 'place', '年轮第三条');
eq(v.ring[1].note, '改了屋顶', '年轮备注保留');
eq(v.lastRingAt, 400, '最新年轮时间');
eq(v.book.length, 2, '留言按 bookLimit 截断');
eq(v.book[0].id, 'm-0002', '留言新→旧：最新一条在前');
eq(v.book[1].id, 'm-0003', '留言第二条按时间');
eq(v.lastMessageAt, 350, '最新留言时间');
eq(v.owner, false, '路人打开 = 访客视角');
eq(v.mode, 'visitor', '模式 = visitor');
eq(v.empty.book, false, '有留言时 empty.book=false');
eq(v.empty.ring, false, '有年轮时 empty.ring=false');
eq(v.empty.likes, false, '有点赞时 empty.likes=false');

const own = V.view(plot, { viewer: '阿澄' });
eq(own.owner, true, '作者本人打开 = 本人视角');
eq(own.mode, 'owner', '模式 = owner');
eq(V.view(plot).owner, false, '不传 viewer 一律按访客视角');
eq(V.view(plot).mode, 'visitor', '不传 viewer 模式 = visitor');

const bad = V.view({
  id: 'city-01/p-0001',
  author: '   ',
  history: 'nope',
  doorplate: { no: 'bad space', visits: -1, likes: 2.5, book: 'x' }
});
eq(bad.label, '门牌 0001', '非法门牌号回退地块号');
eq(bad.author, '匿名', '缺作者显示匿名');
eq(bad.visits, 0, '负访客数读成 0');
eq(bad.likes, 0, '小数点赞数读成 0');
eq(bad.ringTotal, 0, '坏年轮读成空');
eq(bad.bookTotal, 0, '坏留言簿读成空');
ok(bad.empty.ring && bad.empty.book && bad.empty.likes, '空地块三个 empty 标记为真');

const filtered = V.view({
  history: [
    { author: 'A', at: 1, action: 'edit', op: 'same' },
    { author: 'B', at: 2, action: 'edit', op: 'same' },
    { author: 'C', at: 3, action: 'bogus' },
    { author: '', at: 4, action: 'edit' },
    { author: 'D', at: -1, action: 'edit' }
  ]
});
eq(filtered.ringTotal, 2, '坏年轮跳过、同 op 只留一笔');
eq(filtered.ring[0].author, 'C', '未知动作仍展示，按时间在前');
eq(filtered.ring[0].label, 'bogus', '未知动作原样作标签');
eq(filtered.ring[1].author, 'A', '同 op 保留先写入的一笔');
eq(V.view(plot, { ringLimit: 0 }).ring.length, 0, 'ringLimit=0 允许清空');
eq(V.view(plot, { bookLimit: 0 }).book.length, 0, 'bookLimit=0 允许清空');
eq(V.view(plot, { ringLimit: 999 }).ringTotal, 4, 'ringLimit 上限不影响总数');

const bookTie = V.view({
  doorplate: {
    book: [MSG(1, 10), MSG(2, 10)]
  }
}, { bookLimit: 2 });
eq(bookTie.book[0].id, 'm-0002', '同时间留言按 id 倒序');
eq(bookTie.book[1].id, 'm-0001', '同时间第二条按 id 倒序');

const fiftyOne = Array.from({ length: 51 }, (_, i) => MSG(i + 1, i + 1));
const capped = V.view({ doorplate: { book: fiftyOne } }, { bookLimit: 99 });
eq(capped.bookTotal, 50, '留言簿最多读 50 条');
eq(capped.book[0].id, 'm-0051', '超限只留最新 50 条');

/* ── 组 2：点赞与门牌往返 ─────────────────────── */
const r0 = V.like(plot);
eq(r0.ok, true, '点赞成功');
eq(r0.code, 'LIKED', '点赞返回 LIKED');
eq(r0.likes, 6, '点赞 +1');
eq(r0.doorplate.likes, 6, '新门牌写入点赞数');
eq(r0.doorplate.no, '0033', '点赞保留门牌号');
eq(r0.doorplate.visits, 7, '点赞保留访客数');
eq(r0.doorplate.book.length, 3, '点赞保留留言簿');
ok(r0.plot !== plot && plot.doorplate.likes === 5, '点赞不改输入对象');

eq(V.like(plot, { amount: 2 }).likes, 7, 'amount 可一次加 2');
eq(V.like(plot, { amount: 0 }).code, 'E_AMOUNT', 'amount=0 拒绝');
eq(V.like(plot, { amount: 1.5 }).code, 'E_AMOUNT', '小数 amount 拒绝');
eq(V.like(null).code, 'E_PLOT', '非对象拒绝点赞');
eq(V.like('x').code, 'E_PLOT', '字符串拒绝点赞');

const fresh = V.like({ id: 'city-01/p-0002' });
eq(fresh.likes, 1, '无门牌首次点赞 = 1');
eq(fresh.doorplate.no, '0002', '首次点赞按地块号补门牌号');
eq(fresh.doorplate.visits, 0, '首次点赞访客数为 0');

const badLikes = V.like({ id: 'city-01/p-0003', doorplate: { likes: '9', visits: 2 } });
eq(badLikes.likes, 1, '坏点赞数按 0 读后 +1');
eq(badLikes.doorplate.visits, 2, '坏点赞数不牵连访客数');

eq(V.likes(plot), 5, 'likes() 读取点赞数');
eq(V.likes(null), 0, 'likes() 对空对象返回 0');

eq(DP.normalize(plot.doorplate).likes, 5, '门牌规范化保留点赞数');
eq(DP.plate(plot).likes, 5, '门牌展示模型带点赞数');
eq(DP.summary(plot).likes, 5, '门牌摘要带点赞数');
eq(DP.stamp(plot).doorplate.likes, 5, '挂牌保留点赞数');
eq(DP.visit(plot).doorplate.likes, 5, '到访保留点赞数');
eq(DP.leave(plot, { text: '新留言' }, { now: 500 }).doorplate.likes, 5, '留言保留点赞数');
ok(DP.normalize({ visits: 3 }).likes === 0, '旧门牌缺 likes 读成 0');
ok(DP.validate({ id: 'city-01/p-0001', doorplate: { likes: -1 } })
  .issues.some((x) => x.code === 'D107' && x.level === 'error'), '负点赞数 → D107');
ok(DP.validate({ id: 'city-01/p-0001', doorplate: { likes: 2.5 } })
  .issues.some((x) => x.code === 'D107'), '小数点赞数 → D107');
eq(DP.validate({ id: 'city-01/p-0001', doorplate: { likes: 0 } }).issues.length, 0, '点赞 0 合法');
eq(DP.validate({ id: 'city-01/p-0001' }).issues.length, 0, '缺 likes 不报错');

/* ── 组 3：摘要、格式与自检 ───────────────────── */
const sm = V.summary(plot);
eq(sm.no, '0033', 'summary 门牌号');
eq(sm.label, '门牌 0033', 'summary 标签');
eq(sm.author, '阿澄', 'summary 作者');
eq(sm.visits, 7, 'summary 访客数');
eq(sm.likes, 5, 'summary 点赞数');
eq(sm.messages, 3, 'summary 留言数');
eq(sm.ring, 4, 'summary 年轮数');
eq(sm.lastRingAt, 400, 'summary 最新年轮时间');
eq(sm.lastMessageAt, 350, 'summary 最新留言时间');

const f1 = V.format(plot);
ok(f1.includes('门牌 0033') && f1.includes('阿澄') && f1.includes('访客 7'),
  '一句话摘要含门牌 / 作者 / 访客');
ok(f1.includes('赞 5') && f1.includes('留言 3') && f1.includes('年轮 4'),
  '一句话摘要含点赞 / 留言 / 年轮');
eq(V.format(v), f1, 'format 接受 view 模型与地块原对象结果一致');

eq(V.label('place'), '放置', '动作标签 place');
eq(V.label('create'), '创建', '动作标签 create');
eq(V.label('odd'), 'odd', '未知动作原样返回');
eq(V.label(null), '', '空动作返回空串');

eq(V.validate({}).ok, true, '没有门牌不报错');
eq(V.validate({ doorplate: { likes: 0 } }).ok, true, '点赞 0 合法');
eq(V.validate({ doorplate: { likes: 9 } }).ok, true, '点赞 9 合法');
eq(V.validate({ doorplate: { likes: -2 } }).ok, false, '负点赞数不合法');
ok(V.validate({ doorplate: { likes: 1.2 } }).issues.some((x) => x.code === 'V101'), '小数点赞数 → V101');

/* ── 组 4：schema / 页面接线 / 契约 ───────────── */
const schema = readJson('plot.schema.json');
ok(!!schema.properties.doorplate, 'schema 仍有可选 doorplate');
ok(!!schema.properties.doorplate.properties.likes, 'schema 增补可选 likes');
eq(schema.properties.doorplate.properties.likes.type, 'integer', 'likes 是整数');
eq(schema.properties.doorplate.properties.likes.minimum, 0, 'likes 最小 0');
eq(schema.properties.doorplate.additionalProperties, false, 'doorplate 仍拒绝未知字段');
eq(schema.properties.doorplate.properties.visits.minimum, 0, '既有 visits 字段保留');
eq(schema.properties.doorplate.properties.book.maxItems, 50, '既有留言上限保留');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!schema.required.includes('doorplate'), 'doorplate 仍是可选字段');
ok(!!schema.properties.history, '既有 history 字段仍在');

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-visitor.js');
ok(tag > 0, '页面加载 plot-visitor.js');
ok(tag > html.indexOf('js/plot-doorplate.js'), '访客页模块在门牌模块之后加载');
ok(tag < html.indexOf('js/ui.js'), '访客页模块先于 ui.js 加载');
for (const id of ['visitorPage', 'vpTitle', 'vpMode', 'vpAuthor', 'vpStats',
  'vpRing', 'vpBook', 'btnVisitorLike', 'btnVisitorOpen', 'btnVisitorClose']) {
  ok(html.includes('id="' + id + '"'), '页面含访客页元素 #' + id);
}
ok(html.includes('class="visitor-page"'), '页面含访客页容器样式钩子');

const uiSrc = readText('demo/js/ui.js');
for (const name of ['UI.openVisitorPage', 'UI.closeVisitorPage', 'UI.renderVisitorPage',
  'UI.likePlot', 'UI.visitorModel', 'UI.visitorPlot']) {
  ok(uiSrc.includes(name), 'UI 有访客页入口 ' + name);
}
ok(uiSrc.includes('plotVisitor'), 'UI 调用 plotVisitor 模块');
const worldSrc = readText('demo/js/world.js');
ok(worldSrc.includes('{ visit: true }'), '世界视图双击打开访客页');
const ioSrc = readText('demo/js/io.js');
ok(ioSrc.includes('plate.likes'), '导出条件保留点赞数');
const css = readText('demo/css/app.css');
ok(css.includes('.visitor-page'), '样式含访客页容器');
ok(css.includes('.vp-cols'), '样式含访客页双栏');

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
