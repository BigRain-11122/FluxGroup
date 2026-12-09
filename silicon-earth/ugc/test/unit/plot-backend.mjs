#!/usr/bin/env node
/**
 * M29 后端适配层单测（L1 unit）
 * 直接加载演示层同一份 plot-backend.js，验证：
 *   1. 协议：请求编码 / 回包解码 / 体积与形状闸（E_OP / E_SIZE / E_RESPONSE）
 *   2. 本地 mock：复用 M9-1 存储与 M9-3 校验服务，CRUD 全链路 + 依赖缺失降级
 *   3. 真实后端：注入 fetch 的 HTTP 驱动，状态码 / 网络 / 坏回包 / 超时分开记
 *   4. 同一接口：mock 与 http 客户端方法表一致、校验服务三态结果一致、返回形状一致
 *   5. 常量 / 接线 / 契约：schema 与资产注册表零删除，页面加载顺序与 UI 接线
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
const B = require(path.join(DIR, 'plot-backend.js'));
const PS = require(path.join(DIR, 'plot-store.js'));
const CS = require(path.join(DIR, 'plot-check-service.js'));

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

const okEnvelope = (code, data) => ({ schema: 'flux.backend/1', ok: true, code: code, data: data || {} });

/* ── 组 1：协议 ───────────────────────────────── */
const enc = B.encodeRequest('ping', { a: 1 });
eq(enc.ok, true, '请求编码成功');
eq(enc.code, 'OK', '请求编码返回 OK');
eq(enc.body.schema, 'flux.backend/1', '请求信封 schema');
eq(enc.body.op, 'ping', '请求信封 op');
deepEq(enc.body.payload, { a: 1 }, '请求信封 payload');
eq(enc.bytes, B.byteLength(enc.text), '请求字节数与文本一致');
eq(JSON.parse(enc.text).op, 'ping', '请求文本可复读');

const encNull = B.encodeRequest('ping');
eq(encNull.body.payload, null, 'payload 省略时写 null');

eq(B.encodeRequest('nope').code, 'E_OP', '未知操作 → E_OP');
eq(B.encodeRequest(null).code, 'E_OP', '空操作 → E_OP');
eq(B.encodeRequest(42).code, 'E_OP', '非字符串操作 → E_OP');

const cyc = {};
cyc.self = cyc;
eq(B.encodeRequest('save', { plot: cyc }).code, 'E_CYCLE', '循环引用 → E_CYCLE');

const huge = { note: 'x'.repeat(2100 * 1024) };
eq(B.encodeRequest('save', { plot: huge }).code, 'E_SIZE', '超过 2MB 请求 → E_SIZE');
ok(B.encodeRequest('save', { plot: huge }).bytes > B.MAX_BODY, 'E_SIZE 回传实际字节');

const d1 = B.decodeResponse(okEnvelope('OK', { id: 'city-01/p-0001' }));
eq(d1.schemaOk, true, '回包对象可解码');
eq(d1.ok, true, '回包 ok 透传');
eq(d1.code, 'OK', '回包 code 透传');
eq(d1.data.id, 'city-01/p-0001', '回包 data 透传');

const d2 = B.decodeResponse(JSON.stringify(okEnvelope('SAVED', { bytes: 12 })));
eq(d2.schemaOk, true, '回包文本可解码');
eq(d2.code, 'SAVED', '文本回包 code');
eq(d2.data.bytes, 12, '文本回包 data');
eq(d2.message, null, '无 message 时为 null');

eq(B.decodeResponse({ schema: 'other', ok: true, code: 'OK' }).code, 'E_RESPONSE', 'schema 不符 → E_RESPONSE');
eq(B.decodeResponse({ schema: 'flux.backend/1', ok: 'yes', code: 'OK' }).code, 'E_RESPONSE', 'ok 非布尔 → E_RESPONSE');
eq(B.decodeResponse({ schema: 'flux.backend/1', ok: true }).code, 'E_RESPONSE', '缺 code → E_RESPONSE');
eq(B.decodeResponse(null).code, 'E_RESPONSE', 'null 回包 → E_RESPONSE');
eq(B.decodeResponse('').code, 'E_RESPONSE', '空文本回包 → E_RESPONSE');
eq(B.decodeResponse('{bad').code, 'E_RESPONSE', '坏 JSON 回包 → E_RESPONSE');
eq(B.decodeResponse('[]').code, 'E_RESPONSE', '数组回包 → E_RESPONSE');
eq(B.decodeResponse('x'.repeat(2100 * 1024)).code, 'E_SIZE', '超大回包 → E_SIZE');
eq(B.decodeResponse({ schema: 'flux.backend/1', ok: false, code: 'E_X', message: '坏了' }).message, '坏了', '回包 message 透传');

/* ── 组 2：本地 mock ──────────────────────────── */
const store = PS.createMemoryStore();
const validatorOk = () => true;
const svc = CS.createService({ validator: validatorOk, now: () => 1000 });
const mock = B.createMockBackend({ store: store, check: svc, now: () => 7 });
const client = B.createClient(mock, { timeout: 0 });

const ping = await client.ping();
eq(ping.ok, true, 'mock ping 成功');
eq(ping.code, 'OK', 'mock ping 返回 OK');
eq(ping.mode, 'mock', 'mock ping 标记驱动');
eq(ping.at, 7, 'mock ping 用注入时钟');
eq(client.mode, 'mock', '客户端标记 mock');

const fresh = plot('city-01/p-0001');
const saved = await client.save(fresh);
eq(saved.ok, true, 'mock save 成功');
eq(saved.code, 'SAVED', '新地块 SAVED');
eq(saved.id, 'city-01/p-0001', 'save 回传编号');
ok(saved.bytes > 0, 'save 回传字节数');

const again = await client.save(fresh);
eq(again.code, 'UNCHANGED', '同内容重复保存 UNCHANGED');

const loaded = await client.load('city-01/p-0001');
eq(loaded.ok, true, 'mock load 成功');
eq(loaded.code, 'OK', 'load 返回 OK');
eq(loaded.plot.id, 'city-01/p-0001', 'load 回传地块编号');
ok(loaded.plot !== fresh, 'load 回传的是副本');
ok(loaded.bytes > 0, 'load 回传字节数');

const listed = await client.list();
eq(listed.ok, true, 'mock list 成功');
eq(listed.items.length, 1, 'list 列出 1 块地');
eq(listed.items[0].id, 'city-01/p-0001', 'list 带编号');

const removed = await client.remove('city-01/p-0001');
eq(removed.ok, true, 'mock remove 成功');
eq(removed.code, 'DELETED', '删除已有地块 DELETED');
const removedAgain = await client.remove('city-01/p-0001');
eq(removedAgain.code, 'MISSING', '重复删除 MISSING 且不报错');

const gone = await client.load('city-01/p-0001');
eq(gone.ok, false, '删后 load 失败');
eq(gone.code, 'E_NOT_FOUND', '删后 load → E_NOT_FOUND');

const badId = await client.load('p-0001');
eq(badId.code, 'E_ID', '非法编号 → E_ID');

eq(B.missingMethods(client).length, 0, 'mock 客户端接口完备');
for (const name of B.INTERFACE) ok(typeof client[name] === 'function', '客户端暴露 ' + name);
deepEq(client.describe().ops, B.INTERFACE, 'describe 列出同一接口');
eq(client.describe().timeout, 0, 'describe 带超时配置');

const empty = B.createClient(B.createMockBackend({}), { timeout: 0 });
const noStore = await empty.load('city-01/p-0002');
eq(noStore.ok, false, '缺存储依赖时失败');
eq(noStore.code, 'E_UNAVAILABLE', '缺存储依赖 → E_UNAVAILABLE');
const noCheck = await empty.submit(plot('city-01/p-0003'));
eq(noCheck.code, 'E_UNAVAILABLE', '缺校验依赖 → E_UNAVAILABLE');

const unknown = await client.call('nope', {});
eq(unknown.code, 'E_OP', '客户端未知操作 → E_OP');

/* ── 组 3：真实后端（HTTP） ───────────────────── */
const calls = [];
const fetchOk = (url, init) => {
  calls.push({ url: url, init: init });
  return Promise.resolve({
    status: 200,
    text: () => Promise.resolve(JSON.stringify(okEnvelope('SAVED', { id: 'city-01/p-0001', bytes: 10 })))
  });
};

const http = B.createHttpBackend({ fetch: fetchOk, base: 'https://api.example.com/v1/' });
const httpClient = B.createClient(http, { timeout: 0 });
eq(httpClient.mode, 'http', '客户端标记 http');

const hres = await httpClient.save(plot('city-01/p-0001'));
eq(hres.ok, true, 'http save 成功');
eq(hres.code, 'SAVED', 'http save 回传 code');
eq(hres.id, 'city-01/p-0001', 'http save 回传编号');
eq(calls.length, 1, 'fetch 被调用一次');
eq(calls[0].url, 'https://api.example.com/v1/save', 'URL = base 去尾斜杠 + op');
eq(calls[0].init.method, 'POST', 'HTTP 方法为 POST');
eq(calls[0].init.headers['content-type'], 'application/json', '请求头为 JSON');
const sent = JSON.parse(calls[0].init.body);
eq(sent.schema, 'flux.backend/1', 'HTTP 请求带协议 schema');
eq(sent.op, 'save', 'HTTP 请求带 op');
eq(sent.payload.plot.id, 'city-01/p-0001', 'HTTP 请求带地块');

const statusErr = B.createClient(B.createHttpBackend({
  fetch: () => ({ status: 503, text: () => Promise.resolve('') }),
  base: 'https://x'
}), { timeout: 0 });
const s503 = await statusErr.ping();
eq(s503.ok, false, '非 2xx 失败');
eq(s503.code, 'E_STATUS', '非 2xx → E_STATUS');

const throwErr = B.createClient(B.createHttpBackend({
  fetch: () => { throw new Error('down'); },
  base: 'https://x'
}), { timeout: 0 });
eq((await throwErr.ping()).code, 'E_NETWORK', 'fetch 抛错 → E_NETWORK');

const rejectErr = B.createClient(B.createHttpBackend({
  fetch: () => Promise.reject(new Error('reset')),
  base: 'https://x'
}), { timeout: 0 });
eq((await rejectErr.ping()).code, 'E_NETWORK', 'fetch 拒绝 → E_NETWORK');

const htmlErr = B.createClient(B.createHttpBackend({
  fetch: () => ({ status: 200, text: () => Promise.resolve('<html>') }),
  base: 'https://x'
}), { timeout: 0 });
eq((await htmlErr.ping()).code, 'E_RESPONSE', '非 JSON 回包 → E_RESPONSE');

const wrongErr = B.createClient(B.createHttpBackend({
  fetch: () => ({ status: 200, text: () => Promise.resolve(JSON.stringify({ schema: 'other', ok: true, code: 'OK' })) }),
  base: 'https://x'
}), { timeout: 0 });
eq((await wrongErr.ping()).code, 'E_RESPONSE', 'schema 不符 → E_RESPONSE');

const bodyErr = B.createClient(B.createHttpBackend({
  fetch: () => ({ status: 200, text: () => Promise.reject(new Error('cut')) }),
  base: 'https://x'
}), { timeout: 0 });
eq((await bodyErr.ping()).code, 'E_RESPONSE', '回包读取失败 → E_RESPONSE');

const noFetch = B.createClient(B.createHttpBackend({ fetch: null, base: 'https://x' }), { timeout: 0 });
eq((await noFetch.ping()).code, 'E_UNAVAILABLE', '没有 fetch 实现 → E_UNAVAILABLE');

const noBase = B.createClient(B.createHttpBackend({ fetch: fetchOk, base: '' }), { timeout: 0 });
eq((await noBase.ping()).code, 'E_CONFIG', '缺 base → E_CONFIG');

const slow = B.createClient({
  mode: 'slow',
  request: function () { return new Promise(function () {}); }
}, { timeout: 20 });
eq((await slow.ping()).code, 'E_TIMEOUT', '超时 → E_TIMEOUT');

eq(throws(() => B.createClient({})), true, '缺 request 的驱动直接拒绝构造');
eq(throws(() => B.createClient(mock, { timeout: -1 })), true, '负超时拒绝构造');
eq(throws(() => B.createClient(mock, { timeout: B.MAX_TIMEOUT + 1 })), true, '超上限超时拒绝构造');

/* ── 组 4：同一接口（校验服务 + 形状） ────────── */
const st2 = PS.createMemoryStore();
const svcOk = CS.createService({ validator: () => true, now: () => 500 });
const mockSvc = B.createMockBackend({ store: st2, check: svcOk, now: () => 500 });
const c2 = B.createClient(mockSvc, { timeout: 0 });

const sub = await c2.submit(plot('city-01/p-0020'));
eq(sub.ok, true, 'mock submit 成功');
eq(sub.code, 'QUEUED', 'submit → QUEUED');
eq(sub.id, 'ck-0001', '工单号确定性');
eq(sub.job.state, 'queued', '工单初始 queued');

const run = await c2.run(sub.id);
eq(run.ok, true, 'mock run 成功');
eq(run.code, 'PASSED', '机检通过 → PASSED');
eq(run.state, 'passed', '工单落 passed');

const gate = await c2.gate(sub.id);
eq(gate.ok, true, '机检门放行');
eq(gate.code, 'PASS', '门码 PASS');
eq(gate.gate, true, 'gate 标记为真');

const jobGone = await c2.run('ck-9999');
eq(jobGone.code, 'E_JOB', '未知工单 → E_JOB');

const svcBad = CS.createService({
  validator: () => [{ level: 'error', code: 'X1', msg: 'bad' }],
  now: () => 600
});
const c3 = B.createClient(B.createMockBackend({ store: PS.createMemoryStore(), check: svcBad, now: () => 600 }), { timeout: 0 });
const sub3 = await c3.submit(plot('city-01/p-0021'));
const run3 = await c3.run(sub3.id);
eq(run3.ok, false, '机检判负时 run 失败');
eq(run3.code, 'FAILED', '判负 → FAILED');
eq(run3.state, 'failed', '工单落 failed');
const gate3 = await c3.gate(sub3.id);
eq(gate3.code, 'BLOCK', '判负门码 BLOCK');
eq(gate3.gate, false, '判负不放行');

// HTTP 桥：把网络驱动接到同一份 mock 上，验证两条链路结果一致
const trace = [];
const bridgeBase = 'https://bridge.local';
const bridge = (url, init) => {
  const op = url.slice(bridgeBase.length + 1);
  const body = JSON.parse(init.body);
  trace.push(op);
  return {
    status: 200,
    text: () => Promise.resolve(JSON.stringify(mockSvc.request(body.op, body.payload)))
  };
};
const c4 = B.createClient(B.createHttpBackend({ fetch: bridge, base: bridgeBase }), { timeout: 0 });
const sub4 = await c4.submit(plot('city-01/p-0022'));
eq(sub4.code, 'QUEUED', 'HTTP 链路 submit 与 mock 同码');
const run4 = await c4.run(sub4.id);
eq(run4.code, 'PASSED', 'HTTP 链路 run 与 mock 同码');
const gate4 = await c4.gate(sub4.id);
eq(gate4.gate, true, 'HTTP 链路 gate 与 mock 同结果');
deepEq(trace, ['submit', 'run', 'gate'], 'HTTP 链路按序发出同一组 op');

const st3 = PS.createMemoryStore();
const mockA = B.createMockBackend({ store: st3, now: () => 1 });
const cA = B.createClient(mockA, { timeout: 0 });
const bridgeA = (url, init) => {
  const body = JSON.parse(init.body);
  return { status: 200, text: () => Promise.resolve(JSON.stringify(mockA.request(body.op, body.payload))) };
};
const cB = B.createClient(B.createHttpBackend({ fetch: bridgeA, base: bridgeBase }), { timeout: 0 });
await cA.save(plot('city-01/p-0030'));
const la = await cA.load('city-01/p-0030');
const lb = await cB.load('city-01/p-0030');
deepEq(Object.keys(la).sort(), Object.keys(lb).sort(), 'mock 与 http 返回形状一致');
deepEq(la.plot.content, lb.plot.content, 'mock 与 http 读回同一内容');
eq(la.code, lb.code, 'mock 与 http 同一 code');

eq(JSON.stringify(Object.keys(cA).sort()), JSON.stringify(Object.keys(cB).sort()), '两个客户端方法表完全一致');

/* ── 组 5：常量、接线与契约 ───────────────────── */
eq(B.VERSION, 1, '模块版本常量');
eq(B.REQ_SCHEMA, 'flux.backend/1', '请求 schema 常量');
eq(B.RES_SCHEMA, 'flux.backend/1', '回包 schema 常量');
eq(B.MAX_BODY, 2 * 1024 * 1024, '体积上限 2MB');
eq(B.DEFAULT_TIMEOUT, 8000, '默认超时 8s');
eq(B.MAX_TIMEOUT, 60000, '超时上限 60s');
eq(B.OPS.length, 8, '八个后端操作');
deepEq(B.INTERFACE, B.OPS, '接口表与操作表同源');
eq(B.CODE.E_OP, 'E_OP', 'E_OP 常量');
eq(B.CODE.E_TIMEOUT, 'E_TIMEOUT', 'E_TIMEOUT 常量');
eq(B.CODE.E_UNAVAILABLE, 'E_UNAVAILABLE', 'E_UNAVAILABLE 常量');
eq(B.validateId('city-01/p-0001').ok, true, '契约编号可识别');
eq(B.validateId(' City-01/p-0001').ok, false, '带空白编号拒绝');
eq(B.validateId('city-01/p-1').ok, false, '短编号拒绝');

const vAll = B.validate({ request: { op: 'ping' }, response: okEnvelope('OK', {}), client: client });
eq(vAll.ok, true, '三面自检通过');
eq(vAll.code, 'OK', '自检返回 OK');
eq(vAll.total, 3, '自检统计三项');
eq(B.validate(null).issues[0].code, 'N101', '非对象报 N101');
eq(B.validate({ request: { op: 'nope' } }).issues[0].code, 'N102', '坏请求报 N102');
eq(B.validate({ response: { schema: 'x' } }).issues[0].code, 'N102', '坏回包报 N102');
ok(B.validate({ request: { op: 'save', payload: { plot: huge } } }).issues.some((i) => i.code === 'N104'), '超大请求报 N104');
eq(B.validate({ client: {} }).issues[0].code, 'N103', '缺方法客户端报 N103');

eq(B.format({ op: 'load', code: 'OK' }), 'load · OK', '摘要格式');
eq(B.format({}), '后端 · ?', '空摘要兜底');
eq(B.format(null), '', '非对象摘要为空');

const html = readText('demo/index.html');
const tag = html.indexOf('js/plot-backend.js');
ok(tag > 0, '页面加载 plot-backend.js');
ok(tag > html.indexOf('js/plot-check-service.js'), '后端适配层在校验服务之后加载');
ok(tag < html.indexOf('js/ui.js'), '后端适配层先于 ui.js 加载');
ok(html.indexOf('id="btnBackend"') > 0, '页面有后端自检按钮');

const uiSrc = readText('demo/js/ui.js');
ok(uiSrc.indexOf('U.plotBackend') > 0, 'ui.js 接入 plotBackend');
ok(uiSrc.indexOf('UI.loadBackend') > 0, 'ui.js 暴露 loadBackend');
ok(uiSrc.indexOf('UI.backendPing') > 0, 'ui.js 暴露 backendPing');

const modSrc = readText('demo/js/plot-backend.js');
ok(!/document\./.test(modSrc), '模块不碰 DOM');
ok(!/getElementById/.test(modSrc), '模块不查页面元素');
ok(!/window\./.test(modSrc), '模块不读全局 window');
ok(modSrc.indexOf('UGC.plotBackend') > 0, '浏览器入口挂到 UGC.plotBackend');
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
eq(schema.properties.id.pattern, B.ID_SOURCE, '编号规则与 schema 同源');
ok(!!schema.properties.content, 'content 字段仍在');
ok(!!schema.properties.rooms, 'rooms 字段仍在');
ok(!!schema.properties.doorplate, 'doorplate 字段仍在');

/* ── 汇总 ───────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
