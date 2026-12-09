#!/usr/bin/env node
/**
 * M28 导入导出单测（L1 unit）
 * 直接加载演示层同一份 plot-io.js，验证：
 *   1. 导出：排序键 JSON 可复现、文件名与 M9-1 同源、信封、体积与坏输入返回码
 *   2. 导入：纯地块 / 信封解析、形状与编号闸、apply 一次性接线、零部分写入
 *   3. 分享链接：纯深链、#p= 内嵌地块往返、编号错配与体积上限
 *   4. 自检与摘要：I101..I104、format
 *   5. 契约与接线：常量同源、页面加载顺序、ui.js 接线、schema / 资产注册表零删除
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const DIR = path.join(ROOT, 'demo', 'js');
const O = require(path.join(DIR, 'plot-io.js'));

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

function deepEq(actual, expected, msg) {
  if (JSON.stringify(actual) === JSON.stringify(expected)) pass++;
  else failures.push(`${msg}（实际 ${JSON.stringify(actual)}，期望 ${JSON.stringify(expected)}）`);
}

function throws(fn) {
  try { fn(); return false; } catch (e) { return true; }
}

/* ── 夹具 ─────────────────────────────────────── */
const plot = (id, extra) => Object.assign({
  schema: 'flux.plot/1',
  id: id,
  author: { id: 'u1', name: '本地作者' },
  version: 1,
  size: { w: 64, h: 64 },
  origin: { x: 0, z: 0 },
  edges: { n: [], e: [], s: [], w: [] },
  palette: 'warm',
  budget: { tris: 0, draws: 0 },
  content: []
}, extra || {});

const rich = plot('city-01/p-0001', {
  terrain: { type: 'flat', elevation: 0 },
  content: [
    { kind: 'building', asset: 'house-01', sprite: 'house-01', tiles: [4, 4], pos: [8, 0, 8] }
  ],
  rooms: {
    'r-main': { size: { w: 8, h: 8 }, floor: 'wood-01', items: [], doors: [] }
  },
  history: [
    { author: 'u1', at: 100, action: 'create' },
    { author: 'u1', at: 200, action: 'place', note: '摆了一栋屋' }
  ],
  doorplate: { no: 'A-01', visits: 3, likes: 1, book: [] }
});

/* ── 组 1：导出 ───────────────────────────────── */
const exp = O.exportJSON(rich);
eq(exp.ok, true, '导出成功');
eq(exp.code, 'EXPORTED', '导出返回 EXPORTED');
eq(exp.id, 'city-01/p-0001', '导出带编号');
eq(exp.revision, 1, '导出带修订号');
eq(exp.envelope, false, '默认导出纯地块');
ok(exp.bytes > 0, '导出记录字节数');
eq(exp.bytes, O.byteLength(exp.text), '字节数与文本一致');
eq(exp.fileName, 'city-01__p-0001.json', '文件名与 M9-1 同形');
ok(exp.text.charAt(0) === '{', '导出是以 { 开头的 JSON');
ok(exp.text.indexOf('\n') > 0, '默认导出带缩进');

const compact = O.exportJSON(rich, { pretty: 0 });
eq(compact.text.indexOf('\n'), -1, 'pretty=0 输出紧凑 JSON');
ok(compact.bytes < exp.bytes, '紧凑体积小于缩进版本');

const a = { id: 'city-01/p-0002', schema: 'flux.plot/1', author: { name: 'x', id: 'u' }, content: [] };
const b = { schema: 'flux.plot/1', author: { id: 'u', name: 'x' }, content: [], id: 'city-01/p-0002' };
eq(O.exportJSON(a).text, O.exportJSON(b).text, '属性书写顺序不影响导出字节');

const before = JSON.stringify(rich);
O.exportJSON(rich);
eq(JSON.stringify(rich), before, '导出不改写入参');

const env = O.exportJSON(rich, { envelope: true, now: 1700000000000 });
eq(env.ok, true, '信封导出成功');
eq(env.envelope, true, '信封标记为真');
eq(env.at, 1700000000000, '信封记录导出时刻');
ok(env.text.indexOf('flux.io/1') > 0, '信封带 schema');
const envBack = O.parse(env.text);
eq(envBack.ok, true, '信封可解析');
eq(envBack.envelope, true, '解析识别信封');
eq(envBack.source, 'envelope', '信封来源标记');
eq(envBack.at, 1700000000000, '信封时刻往返');
ok(O.stableStringify(envBack.plot) === O.stableStringify(rich), '信封内地块零丢失');

eq(O.exportJSON(null).code, 'E_PLOT', '非对象导出 → E_PLOT');
eq(O.exportJSON('x').code, 'E_PLOT', '字符串导出 → E_PLOT');
eq(O.exportJSON(plot('p-0001')).code, 'E_ID', '非法编号导出 → E_ID');
eq(O.exportJSON(plot('p-0001')).field, 'id', 'E_ID 指名字段');

const cyc = plot('city-01/p-0003');
cyc.self = cyc;
eq(O.exportJSON(cyc).code, 'E_PLOT', '循环引用导出 → E_PLOT');

const huge = plot('city-01/p-0004', { note: 'x'.repeat(2200 * 1024) });
eq(O.exportJSON(huge).code, 'E_SIZE', '超过 2MB 导出 → E_SIZE');
ok(O.exportJSON(huge).bytes > O.MAX_JSON, 'E_SIZE 回传实际字节');

eq(O.fileNameOf('city-01/p-0007'), 'city-01__p-0007.json', '文件名函数可用');
eq(O.fileNameOf(plot('city-01/p-0008')), 'city-01__p-0008.json', '文件名接受地块对象');
eq(O.fileNameOf('bad'), '', '非法编号文件名为空');

/* ── 组 2：导入 ───────────────────────────────── */
const back = O.parse(exp.text);
eq(back.ok, true, '纯地块文本可解析');
eq(back.code, 'PARSED', '解析返回 PARSED');
eq(back.id, 'city-01/p-0001', '解析带编号');
eq(back.revision, 1, '解析带修订号');
eq(back.envelope, false, '纯地块不是信封');
eq(back.source, 'plot', '来源标记为 plot');
eq(back.bytes, exp.bytes, '解析字节数与导出一致');
ok(O.stableStringify(back.plot) === O.stableStringify(rich), '纯地块往返零丢失');
ok(back.plot !== rich, '解析返回副本');

back.plot.author.name = '篡改';
eq(rich.author.name, '本地作者', '解析副本不回写入参');

eq(O.parse(null).code, 'E_TEXT', 'null 文本 → E_TEXT');
eq(O.parse('').code, 'E_TEXT', '空文本 → E_TEXT');
eq(O.parse('   ').code, 'E_TEXT', '全空白文本 → E_TEXT');
eq(O.parse('{bad').code, 'E_JSON', '坏 JSON → E_JSON');
eq(O.parse('[]').code, 'E_SHAPE', '数组根 → E_SHAPE');
eq(O.parse('null').code, 'E_SHAPE', 'null 根 → E_SHAPE');
eq(O.parse('{"id":"city-01/p-0001"}').code, 'E_SHAPE', '缺 content → E_SHAPE');
eq(O.parse('{"id":"city-01/p-0001"}').field, 'content', 'E_SHAPE 指向 content');
eq(O.parse(JSON.stringify(plot('p-0001'))).code, 'E_ID', '非法编号文本 → E_ID');
eq(O.parse('{"schema":"flux.plot/2","id":"city-01/p-0001","content":[]}').field, 'schema', 'schema 不匹配指向 schema');
eq(O.parse('x'.repeat(2200 * 1024)).code, 'E_SIZE', '超过 2MB 文本 → E_SIZE');

eq(O.parse(JSON.stringify({ schema: 'flux.io/1', version: 2, plot: rich })).ok, true, '未来信封版本仍可读');
eq(O.parse(JSON.stringify({ schema: 'flux.io/1', version: 0, plot: rich })).code, 'E_ENVELOPE', '信封版本 0 拒绝');
eq(O.parse(JSON.stringify({ schema: 'flux.io/1' })).code, 'E_ENVELOPE', '信封缺 plot → E_ENVELOPE');
eq(O.parse(JSON.stringify({ schema: 'flux.io/1', plot: rich })).ok, true, '信封可省略 version');

const plain = O.importJSON(exp.text);
eq(plain.ok, true, 'importJSON 解析成功');
eq(plain.code, 'PARSED', '无 apply 时停在 PARSED');
eq(plain.applied, null, '无 apply 时 applied 为 null');

let received = null;
const applied = O.importJSON(exp.text, { apply: (p) => { received = p; return true; } });
eq(applied.code, 'IMPORTED', 'apply 成功 → IMPORTED');
eq(applied.applied, true, 'applied 标记为真');
ok(!!received && O.stableStringify(received) === O.stableStringify(rich), 'apply 收到完整地块');
eq(rich.author.name, '本地作者', 'apply 收到的是副本');

const rejected = O.importJSON(exp.text, { apply: () => false });
eq(rejected.ok, false, 'apply 拒绝时 ok 为假');
eq(rejected.code, 'E_REJECT', 'apply 拒绝 → E_REJECT');
eq(rejected.applied, false, 'applied 标记为假');

const thrown = O.importJSON(exp.text, { apply: () => { throw new Error('boom'); } });
eq(thrown.code, 'E_REJECT', 'apply 抛错 → E_REJECT');
eq(thrown.error, 'throw', 'apply 抛错留痕');
eq(O.importJSON('{bad', { apply: () => true }).code, 'E_JSON', '坏文本不进入 apply');

/* ── 组 3：分享链接 ───────────────────────────── */
eq(O.shareLink('city-01/p-0001'), 'flux://plot/city-01/p-0001', '纯深链形状');
eq(O.shareLink(rich), 'flux://plot/city-01/p-0001', '深链接受地块对象');
eq(O.shareLink('city-01/p-0001', { room: 'r-main' }), 'flux://plot/city-01/p-0001#r-main', '深链可带房间');
eq(O.shareLink('city-01/p-0001', { room: 'bad room' }), 'flux://plot/city-01/p-0001', '坏房间号忽略');
eq(O.shareLink('p-0001'), '', '非法编号深链为空');
eq(O.shareLink(null), '', '空值深链为空');

const linked = O.encodeLink(rich);
eq(linked.ok, true, '编码分享链接成功');
eq(linked.code, 'LINKED', '编码返回 LINKED');
eq(linked.schema, 'flux.iolink/1', '链接 schema');
eq(linked.payload, true, '链接标记含地块');
ok(linked.link.indexOf('flux://plot/city-01/p-0001#p=') === 0, '链接前缀与负载段形状');
ok(linked.length <= O.MAX_LINK, '链接长度不超上限');

const decoded = O.parseLink(linked.link);
eq(decoded.ok, true, '分享链接可解析');
eq(decoded.code, 'DECODED', '带负载解析返回 DECODED');
eq(decoded.payload, true, '解析标记含地块');
eq(decoded.id, 'city-01/p-0001', '解析编号');
eq(decoded.room, null, '未指定房间');
ok(!!decoded.plot && O.stableStringify(decoded.plot) === O.stableStringify(rich), '链接内地块零丢失');
eq(decoded.bytes, O.byteLength(decoded.text), '链接负载字节数自洽');

const zh = plot('city-01/p-0010', { author: { id: 'u2', name: '本地作者·小明🚀' } });
const zhLink = O.encodeLink(zh);
eq(zhLink.ok, true, '中文与 emoji 可编码');
const zhBack = O.parseLink(zhLink.link);
eq(zhBack.ok, true, '中文与 emoji 可解码');
eq(zhBack.plot.author.name, '本地作者·小明🚀', '中文与 emoji 往返一致');

const withRoom = O.encodeLink(rich, { room: 'r-main' });
ok(withRoom.link.indexOf('#r-main&p=') > 0, '含房间的链接片段形状');
eq(O.parseLink(withRoom.link).room, 'r-main', '链接房间号往返');

const plainLink = O.parseLink('flux://plot/city-01/p-0011#r-main');
eq(plainLink.code, 'LINK', '纯深链解析返回 LINK');
eq(plainLink.payload, false, '纯深链不含地块');
eq(plainLink.id, 'city-01/p-0011', '纯深链编号');
eq(plainLink.room, 'r-main', '纯深链房间号');
eq(plainLink.plot, null, '纯深链不返回地块');

eq(O.parseLink('https://example.com/x').code, 'E_LINK', '非 flux 协议 → E_LINK');
eq(O.parseLink('').code, 'E_LINK', '空链接 → E_LINK');
eq(O.parseLink(null).code, 'E_LINK', '空值链接 → E_LINK');
eq(O.parseLink('flux://plot/p-0001').code, 'E_ID', '链接内非法编号 → E_ID');
eq(O.parseLink('flux://plot/city-01/p-0001#p=!!!!').code, 'E_PAYLOAD', '坏 base64 → E_PAYLOAD');
eq(O.parseLink(O.LINK_SCHEME + 'city-01/p-0009#p=' + O.payloadOf(rich).b64).code, 'E_ID', '编号错配 → E_ID');
eq(O.parseLink(O.LINK_SCHEME + 'x'.repeat(O.MAX_LINK)).code, 'E_SIZE', '超长链接 → E_SIZE');

const heavy = plot('city-01/p-0012', { note: 'x'.repeat(9 * 1024) });
eq(O.encodeLink(heavy).code, 'E_PAYLOAD', '超过 8KB 负载 → E_PAYLOAD');
eq(O.payloadOf(heavy).code, 'E_PAYLOAD', 'payloadOf 同样拦体积');
eq(O.payloadOf(plot('p-0001')).code, 'E_ID', 'payloadOf 拦非法编号');
eq(O.payloadOf(null).code, 'E_PLOT', 'payloadOf 拦非对象');

/* ── 组 4：自检与摘要 ─────────────────────────── */
const vOk = O.validate({ plot: rich });
eq(vOk.ok, true, '地块自检通过');
eq(vOk.code, 'OK', '自检返回 OK');
eq(vOk.total, 1, '自检统计一项');
eq(vOk.issues.length, 0, '自检零问题');

const vAll = O.validate({ plot: rich, text: exp.text, link: linked.link });
eq(vAll.ok, true, '三面同时自检通过');
eq(vAll.total, 3, '自检统计三项');

const vBadPlot = O.validate({ plot: plot('p-0001') });
eq(vBadPlot.ok, false, '坏地块自检失败');
eq(vBadPlot.issues[0].code, 'I102', '坏地块报 I102');

const vBig = O.validate({ text: 'x'.repeat(2200 * 1024) });
ok(vBig.issues.some((i) => i.code === 'I103'), '超大体报 I103');

const vLink = O.validate({ link: 'https://example.com' });
ok(vLink.issues.some((i) => i.code === 'I104'), '坏链接报 I104');

eq(O.validate(null).ok, false, '非对象自检失败');
eq(O.validate(null).issues[0].code, 'I101', '非对象报 I101');

ok(O.format(exp).indexOf('导出') === 0, '摘要以「导出」开头');
ok(O.format(exp).indexOf('KB') > 0, '摘要含体积');
ok(O.format(linked).indexOf('分享链接') === 0, '摘要以「分享链接」开头');
ok(O.format(linked).indexOf('含地块') > 0, '摘要点明含地块');
eq(O.format(null), '', '空摘要');
eq(O.format({}), '', '无字段摘要为空');

/* ── 组 5：常量、接线与契约 ───────────────────── */
eq(O.VERSION, 1, '模块版本常量');
eq(O.SCHEMA, 'flux.io/1', '信封 schema 常量');
eq(O.PLOT_SCHEMA, 'flux.plot/1', '地块 schema 常量');
eq(O.LINK_SCHEME, 'flux://plot/', '链接前缀常量');
eq(O.MAX_JSON, 2 * 1024 * 1024, 'JSON 上限 2MB');
eq(O.MAX_PAYLOAD, 8 * 1024, '负载上限 8KB');
eq(O.MAX_LINK, 16 * 1024, '链接上限 16KB');
eq(O.DEFAULT_INDENT, 2, '默认缩进 2');
eq(O.CODE.EXPORTED, 'EXPORTED', 'EXPORTED 常量');
eq(O.CODE.DECODED, 'DECODED', 'DECODED 常量');
eq(O.CODE.E_PAYLOAD, 'E_PAYLOAD', 'E_PAYLOAD 常量');
eq(O.validateId('city-01/p-0001').ok, true, '契约编号可识别');
eq(O.validateId(' City-01/p-0001').ok, false, '带空白编号拒绝');
eq(O.validateId('city-01/p-1').ok, false, '短编号拒绝');
eq(O.validateId(null).ok, false, '空编号拒绝');

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-io.js');
ok(tag > 0, '页面加载 plot-io.js');
ok(tag > html.indexOf('js/plot-store.js'), '导入导出在存储层之后加载');
ok(tag > html.indexOf('js/plot-offline.js'), '导入导出在离线缓存之后加载');
ok(tag < html.indexOf('js/ui.js'), '导入导出先于 ui.js 加载');
ok(html.indexOf('id="btnShareLink"') > 0, '页面有分享链接按钮');
ok(html.indexOf('id="shareLink"') > 0, '页面有分享链接输出位');

const uiSrc = readText('demo/js/ui.js');
ok(uiSrc.indexOf('U.plotIo') > 0, 'ui.js 接入 plotIo');
ok(uiSrc.indexOf('UI.sharePlot') > 0, 'ui.js 暴露 sharePlot');

const modSrc = readText('demo/js/plot-io.js');
ok(!/document\./.test(modSrc), '模块不碰 DOM');
ok(!/getElementById/.test(modSrc), '模块不查页面元素');
ok(!/window\./.test(modSrc), '模块不读全局 window');
ok(modSrc.indexOf('UGC.plotIo') > 0, '浏览器入口挂到 UGC.plotIo');
ok(modSrc.indexOf('require(') < 0, '模块零 require 依赖');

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
eq(schema.additionalProperties, false, 'schema 仍拒绝未知字段');
eq(schema.properties.history.maxItems, 200, 'history 上限未变');
eq(schema.properties.id.pattern, O.PLOT_ID_SOURCE, '编号规则与 schema 同源');
ok(!!schema.properties.content, 'content 字段仍在');
ok(!!schema.properties.rooms, 'rooms 字段仍在');
ok(!!schema.properties.doorplate, 'doorplate 字段仍在');

/* ── 汇总 ───────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
