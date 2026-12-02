#!/usr/bin/env node
/**
 * M9-1 地块存储 CRUD 单测（L1 unit）
 * 直接加载演示层同一份 demo/js/plot-store.js，三种后端共用一套 CRUD：
 *   1. 内存后端：save / load / list / remove、内容键序无关的幂等
 *   2. 边界：编号契约（防路径穿越）、坏数据、超大、循环引用
 *   3. 文件后端：真实落盘、原子写无残留、坏文件计入 bad、删除幂等
 *   4. localStorage 后端：前缀隔离、读写删、后端异常降级为 E_BACKEND
 *   5. 契约：编号规则与 plot.schema.json 同源，资产注册表仍可读
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const S = require(path.join(ROOT, 'demo', 'js', 'plot-store.js'));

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

const readJson = rel => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));

/** 最小合法地块：只用于存储层，不代替机检用例。 */
function plot(id, version) {
  return {
    schema: 'flux.plot/1',
    id: id,
    author: { id: 'local-player', name: '本地作者' },
    version: version || 1,
    size: { w: 64, h: 64 },
    origin: { x: 0, z: 0 },
    edges: { n: [], e: [], s: [], w: [] },
    palette: 'warm',
    budget: { tris: 0, draws: 0 },
    content: []
  };
}

/* ── 组 1：内存后端 CRUD + 幂等 ─────────────────── */
const mem = S.createMemoryStore({ now: () => 1700000000000 });
eq(mem.kind, 'memory', '内存后端类型');

const p1 = plot('city-01/p-0001');
const s1 = mem.save(p1);
eq(s1.ok, true, '首次保存成功');
eq(s1.code, 'SAVED', '首次保存 code=SAVED');
eq(s1.id, 'city-01/p-0001', '保存返回编号');
eq(s1.name, 'city-01__p-0001.json', '保存返回文件名');
eq(s1.existed, false, '首次保存 existed=false');
ok(s1.bytes > 0, '保存回报字节数');

const s2 = mem.save(p1);
eq(s2.code, 'UNCHANGED', '同内容重复保存 = UNCHANGED');
ok(s2.existed === true, '重复保存 existed=true');

// 同一份数据的键序完全打乱，仍应判为「未变化」
const p1b = {
  content: [],
  budget: { draws: 0, tris: 0 },
  palette: 'warm',
  edges: { w: [], s: [], e: [], n: [] },
  origin: { z: 0, x: 0 },
  size: { h: 64, w: 64 },
  version: 1,
  author: { name: '本地作者', id: 'local-player' },
  id: 'city-01/p-0001',
  schema: 'flux.plot/1'
};
eq(mem.save(p1b).code, 'UNCHANGED', '键序不同但内容相同 → 幂等');

const ld1 = mem.load('city-01/p-0001');
eq(ld1.ok, true, '读取成功');
eq(ld1.code, 'OK', '读取 code=OK');
eq(ld1.plot.id, 'city-01/p-0001', '读回编号一致');
eq(ld1.plot.version, 1, '读回版本一致');
eq(ld1.bytes, s1.bytes, '读回字节数与保存一致');

const list1 = mem.list();
eq(list1.ok, true, '列表成功');
eq(list1.code, 'OK', '无坏文件时 code=OK');
eq(list1.items.length, 1, '列表长度 1');
eq(list1.items[0].id, 'city-01/p-0001', '列表编号');
eq(list1.items[0].at, 1700000000000, '内存后端列表带写入时间（注入时钟）');
eq(list1.bad, 0, '无坏文件');
eq(list1.truncated, false, '未触列表上限');
eq(mem.has('city-01/p-0001'), true, 'has 命中');
eq(mem.ids().join(','), 'city-01/p-0001', 'ids 便捷接口');

eq(mem.save(plot('city-01/p-0001', 2)).code, 'UPDATED', '内容变化 code=UPDATED');
eq(mem.load('city-01/p-0001').plot.version, 2, '读回新版本');

mem.save(plot('city-02/p-0001'));
eq(mem.list().items.map(x => x.id).join(','), 'city-01/p-0001,city-02/p-0001', '列表按编号排序');

const rm1 = mem.remove('city-01/p-0001');
eq(rm1.ok, true, '删除成功');
eq(rm1.code, 'DELETED', '删除已有文件 code=DELETED');
eq(rm1.existed, true, '删除回报 existed=true');
const rm2 = mem.remove('city-01/p-0001');
eq(rm2.ok, true, '重复删除不算错');
eq(rm2.code, 'MISSING', '重复删除 code=MISSING');
eq(rm2.existed, false, '重复删除 existed=false');
eq(mem.load('city-01/p-0001').code, 'E_NOT_FOUND', '删除后读取 E_NOT_FOUND');
eq(mem.has('city-01/p-0001'), false, '删除后 has=false');
mem.remove('city-02/p-0001');
eq(mem.list().items.length, 0, '删空后列表为空');
mem.save(plot('city-04/p-0001'));
eq(typeof mem.delete, 'function', '提供 delete 别名（CRUD 验收口径）');
eq(mem.delete('city-04/p-0001').code, 'DELETED', 'delete 与 remove 同义');
eq(mem.list().items.length, 0, 'delete 后列表为空');

/* ── 组 2：边界 / 编号契约 / 坏数据 ─────────────── */
eq(S.validateId('city-01/p-0001').ok, true, '合法编号通过');
eq(S.validateId('city-01/p-00012').ok, false, '地块号固定 4 位');
eq(S.validateId('City-01/p-0001').ok, false, '编号必须小写');
eq(S.validateId('city_01/p-0001').ok, false, '域内不允许下划线（文件名可逆）');
eq(S.validateId('../p-0001').ok, false, '拒绝路径穿越');
eq(S.validateId('city-01/p-0001#r-main').ok, false, '存储编号不带房间号');
eq(S.validateId('').ok, false, '空编号被拒');
eq(S.validateId(null).ok, false, '非字符串编号被拒');
eq(S.idToName('city-01/p-0001'), 'city-01__p-0001.json', '编号 → 文件名');
eq(S.nameToId('city-01__p-0001.json'), 'city-01/p-0001', '文件名 → 编号');
eq(S.nameToId('city-01__p-0001.txt'), null, '非 json 文件名不还原');
eq(S.nameToId('bad.json'), null, '不合法文件名不还原');

eq(mem.save(null).code, 'E_PLOT', 'save(null) 被拒');
eq(mem.save([]).code, 'E_PLOT', 'save(数组) 被拒');
eq(mem.save({ id: '../p-0001' }).code, 'E_ID', 'save 坏编号被拒');
eq(mem.load('bad').code, 'E_ID', 'load 坏编号被拒');
eq(mem.load(123).code, 'E_ID', 'load 非字符串被拒');
eq(mem.remove('../p-0001').code, 'E_ID', 'remove 坏编号被拒');
eq(mem.has('bad'), false, 'has 坏编号返回 false');
eq(mem.save({ id: 'city-01/p-0009', blob: 'x'.repeat(600 * 1024) }).code, 'E_SIZE', '超大文件被拒');
eq(mem.load('city-01/p-0009').code, 'E_NOT_FOUND', '拒写后不留文件');
const cyc = { id: 'city-01/p-0008' };
cyc.self = cyc;
eq(mem.save(cyc).code, 'E_CYCLE', '循环引用被拒');

eq(S.stableStringify({ b: 1, a: [2, { d: 4, c: 3 }] }), '{"a":[2,{"c":3,"d":4}],"b":1}', '排序键 JSON');
eq(S.stableStringify({ a: undefined, b: null }), '{"b":null}', 'undefined 字段被丢弃');
eq(S.stableStringify([1, undefined, 2]), '[1,null,2]', '数组空位补 null');
eq(S.byteLength('a'), 1, 'ASCII 字节数');
eq(S.byteLength('中'), 3, 'UTF-8 中文 3 字节');

/* ── 组 3：文件后端（真实落盘） ─────────────────── */
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ugc-plot-store-'));
const nested = path.join(dir, 'nested', 'plots');
try {
  const fsStore = S.createFsStore(nested);
  eq(fsStore.kind, 'fs', '文件后端类型');
  eq(fsStore.dir, path.resolve(nested), '文件后端根目录');

  const q1 = plot('city-01/p-0001');
  eq(fsStore.save(q1).code, 'SAVED', '文件后端首次保存');
  const file = path.join(fsStore.dir, 'city-01__p-0001.json');
  ok(fs.existsSync(file), '目录自动创建且文件落盘');
  const first = fs.readFileSync(file, 'utf8');
  ok(first.slice(-1) === '\n', '文件以换行结尾');
  ok(first.indexOf('"id":"city-01/p-0001"') > 0, '文件是排序键 JSON');

  eq(fsStore.save(q1).code, 'UNCHANGED', '文件后端重复保存幂等');
  eq(fs.readFileSync(file, 'utf8'), first, '幂等保存不改字节');
  eq(fs.readdirSync(fsStore.dir).filter(n => n.indexOf('.tmp-') >= 0).length, 0, '临时文件无残留');

  eq(fsStore.save(plot('city-01/p-0001', 2)).code, 'UPDATED', '文件后端更新');
  eq(fsStore.load('city-01/p-0001').plot.version, 2, '文件后端读回新版本');
  fsStore.save(plot('city-01/p-0002'));

  const listed = fsStore.list();
  eq(listed.code, 'OK', '两个好文件 code=OK');
  eq(listed.bad, 0, '两个好文件无坏件');
  eq(listed.items.map(x => x.id).join(','), 'city-01/p-0001,city-01/p-0002', '文件列表按编号排序');
  eq(listed.items[0].name, 'city-01__p-0001.json', '列表带文件名');
  ok(typeof listed.items[0].at === 'number' && listed.items[0].at > 0, '文件列表带 mtime');

  // 坏文件：解析失败
  fs.writeFileSync(path.join(fsStore.dir, 'city-01__p-0003.json'), '{oops', 'utf8');
  const part = fsStore.list();
  eq(part.code, 'PARTIAL', '存在坏文件 code=PARTIAL');
  eq(part.bad, 1, '解析失败计入 bad');
  eq(part.items.length, 2, '坏文件不阻断列表');
  eq(fsStore.load('city-01/p-0003').code, 'E_CORRUPT', '坏文件读取 E_CORRUPT');

  // 坏文件：文件名与文件内编号不一致
  fs.writeFileSync(path.join(fsStore.dir, 'city-01__p-0004.json'),
    JSON.stringify(plot('city-01/p-0005')), 'utf8');
  const part2 = fsStore.list();
  eq(part2.bad, 2, '文件名/编号不一致计入 bad');
  eq(part2.items.length, 2, '不一致文件不进列表');
  eq(fsStore.load('city-01/p-0004').code, 'E_CORRUPT', '按文件名读取判 E_CORRUPT');
  eq(fsStore.load('city-01/p-0005').code, 'E_NOT_FOUND', '不按错误文件名提供服务');

  eq(fsStore.remove('city-01/p-0002').code, 'DELETED', '文件后端删除');
  ok(!fs.existsSync(path.join(fsStore.dir, 'city-01__p-0002.json')), '删除后文件消失');
  eq(fsStore.remove('city-01/p-0002').code, 'MISSING', '文件后端删除幂等');
  eq(fsStore.has('city-01/p-0002'), false, '删除后 has=false');

  fsStore.save(plot('city-01/p-0002'));
  eq(fsStore.save(plot('city-01/p-0002')).code, 'UNCHANGED', '删后重存仍幂等');
  eq(fsStore.remove('city-01/p-0002').code, 'DELETED', '重存后可再删');
} finally {
  fs.rmSync(dir, { recursive: true, force: true });
}
ok(!fs.existsSync(dir), '临时目录已清理');

/* ── 组 4：localStorage 后端 ────────────────────── */
function fakeStorage() {
  const m = new Map();
  return {
    get length() { return m.size; },
    key(i) { const keys = Array.from(m.keys()); return i >= 0 && i < keys.length ? keys[i] : null; },
    getItem(k) { return m.has(k) ? m.get(k) : null; },
    setItem(k, v) { m.set(k, String(v)); },
    removeItem(k) { m.delete(k); }
  };
}

const ls = fakeStorage();
ls.setItem('unrelated', 'keep');
const local = S.createLocalStore(ls, 'test.plot:');
eq(local.kind, 'local', 'localStorage 后端类型');
eq(local.save(plot('city-03/p-0001')).code, 'SAVED', 'localStorage 首次保存');
eq(local.save(plot('city-03/p-0001')).code, 'UNCHANGED', 'localStorage 重复保存幂等');
eq(local.load('city-03/p-0001').plot.id, 'city-03/p-0001', 'localStorage 读回');
const ll = local.list();
eq(ll.items.length, 1, 'localStorage 列表长度');
eq(ll.items[0].id, 'city-03/p-0001', 'localStorage 列表编号');
eq(ll.bad, 0, 'localStorage 无坏件');
ok(ls.getItem('test.plot:city-03__p-0001.json') !== null, '写入带前缀');
eq(ls.getItem('unrelated'), 'keep', '前缀隔离别家键');
eq(local.remove('city-03/p-0001').code, 'DELETED', 'localStorage 删除');
eq(local.load('city-03/p-0001').code, 'E_NOT_FOUND', 'localStorage 删后读取');
eq(ls.getItem('unrelated'), 'keep', '删除不动别家键');

const denied = {
  length: 0, key() { return null; },
  getItem() { throw new Error('denied'); },
  setItem() { throw new Error('denied'); },
  removeItem() { throw new Error('denied'); }
};
const localBad = S.createLocalStore(denied, 'x:');
eq(localBad.load('city-03/p-0001').code, 'E_BACKEND', '读取异常降级 E_BACKEND');
eq(localBad.save(plot('city-03/p-0001')).code, 'E_BACKEND', '写入异常降级 E_BACKEND');
eq(localBad.remove('city-03/p-0001').code, 'E_BACKEND', '删除异常降级 E_BACKEND');

/* ── 组 5：契约同源 ─────────────────────────────── */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 10 个必填项未变');
eq(schema.additionalProperties, false, 'schema 仍拒绝未知字段');
eq(schema.properties.id.pattern, S.ID_SOURCE, '存储编号规则与 schema 同源');
const idRe = new RegExp(schema.properties.id.pattern);
for (const id of ['city-01/p-0001', 'a/p-9999', 'City-01/p-0001', '../p-0001', 'city-01/p-001']) {
  eq(idRe.test(id), S.validateId(id).ok, '编号判定与 schema 一致：' + id);
}

const registry = readJson('assets.registry.json');
ok(Array.isArray(registry.assets) && registry.assets.length > 0, '资产注册表仍可读且非空');
eq(S.VERSION, 1, '存储层版本 1');
eq(S.EXT, '.json', '存储扩展名');
eq(S.MAX_BYTES, 512 * 1024, '单文件上限 512KB');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
