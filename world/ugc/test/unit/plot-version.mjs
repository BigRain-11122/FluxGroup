#!/usr/bin/env node
/**
 * M9-2 内容哈希版本 + 编辑锁（TTL）单测（L1 unit）
 * 直接加载演示层同一份 demo/js/plot-version.js：
 *   1. 内容哈希：确定性、键序无关、内容敏感、version 字段不进哈希
 *   2. 版本推进：diff / commit / readVersion 的修订号与幂等
 *   3. 编辑锁：acquire / RENEW / LOCKED / release / TTL 过期接管 / base 校验
 *   4. 锁表持久化：dump → state 恢复、过期锁不复活、purge / clear
 *   5. 契约：与 plot-store 同源序列化、schema 必填项与资产注册表未变
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const V = require(path.join(ROOT, 'demo', 'js', 'plot-version.js'));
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
const clone = v => JSON.parse(JSON.stringify(v));

/** 最小合法地块：只用于版本层，不代替机检用例。 */
function plot(id, tag) {
  return {
    schema: 'flux.plot/1',
    id: id,
    author: { id: 'local-player', name: '本地作者' },
    version: 1,
    size: { w: 64, h: 64 },
    origin: { x: 0, z: 0 },
    edges: { n: [], e: [], s: [], w: [] },
    palette: 'warm',
    budget: { tris: 0, draws: 0 },
    content: tag ? [{ kind: 'prop', asset: 'tree-' + tag, pos: [1, 0, 2] }] : []
  };
}

/* ── 组 1：内容哈希 ─────────────────────────────── */
const id = 'city-01/p-0001';
const p1 = plot(id, 'a');
const h1 = V.hash(p1);
eq(h1.ok, true, '哈希成功');
eq(h1.code, 'OK', '哈希 code=OK');
ok(/^[0-9a-f]{16}$/.test(h1.hash), '哈希为 16 位十六进制');
eq(h1.version, 'v1-' + h1.hash, '版本号 = v1-<hash>');
ok(V.VERSION_RE.test(h1.version), '版本号匹配 VERSION_RE');
ok(h1.bytes > 0, '回报参与哈希的字节数');
eq(V.hash(p1).version, h1.version, '同内容哈希确定');
eq(V.contentOf(p1).version, undefined, 'contentOf 去掉 version');
eq(V.contentOf(p1).id, id, 'contentOf 保留内容字段');

// 键序打乱（含嵌套对象）仍应同哈希
const shuffled = {
  content: [{ pos: [1, 0, 2], asset: 'tree-a', kind: 'prop' }],
  budget: { draws: 0, tris: 0 },
  palette: 'warm',
  edges: { w: [], s: [], e: [], n: [] },
  origin: { z: 0, x: 0 },
  size: { h: 64, w: 64 },
  version: 1,
  author: { name: '本地作者', id: 'local-player' },
  id: id,
  schema: 'flux.plot/1'
};
eq(V.hash(shuffled).version, h1.version, '键序无关');

// 内容变化 → 哈希变化
const moved = clone(p1);
moved.content[0].pos[0] = 2;
ok(V.hash(moved).version !== h1.version, '内容变化换哈希');
const retagged = plot(id, 'b');
ok(V.hash(retagged).version !== h1.version, '资产变化换哈希');

// 手写 version 不进哈希；history 是内容，进哈希
const bumped = clone(p1);
bumped.version = 9;
eq(V.hash(bumped).version, h1.version, '手写 version 不参与哈希');
const withHistory = clone(p1);
withHistory.history = [{ author: '本地作者', at: 1700000000000, action: 'edit' }];
ok(V.hash(withHistory).version !== h1.version, 'history 参与内容哈希');

// 序列化与存储层同语义
eq(V.canonical({ b: 1, a: [2, { d: 4, c: 3 }] }), '{"a":[2,{"c":3,"d":4}],"b":1}', '排序键序列化');
eq(V.canonical({ a: undefined, b: null }), '{"b":null}', 'undefined 字段被丢弃');
eq(V.canonical([1, undefined, 2]), '[1,null,2]', '数组空位补 null');
eq(V.canonical(p1), S.stableStringify(p1), '与 plot-store 序列化同源');
eq(h1.bytes, V.byteLength(V.canonical(V.contentOf(p1))), 'bytes 与规范化文本一致');
eq(V.byteLength('中'), 3, 'UTF-8 中文 3 字节');
eq(V.hashText('abc'), V.hashText('abc'), 'hashText 确定');
ok(/^[0-9a-f]{16}$/.test(V.hashText('abc')), 'hashText 16 位');

// 非法输入 / 循环引用 / 零改写
eq(V.hash(null).code, 'E_PLOT', '非对象哈希被拒');
eq(V.hash([]).code, 'E_PLOT', '数组哈希被拒');
const cyc = { id: 'city-01/p-0008' };
cyc.self = cyc;
eq(V.hash(cyc).code, 'E_CYCLE', '循环引用被拒');
const frozen = Object.freeze(clone(p1));
eq(V.hash(frozen).version, h1.version, '只读地块也能哈希（零改写）');
eq(p1.version, 1, '哈希不改输入');
eq(p1.content[0].pos[0], 1, '哈希不改嵌套内容');

/* ── 组 2：diff / commit / readVersion ──────────── */
const p2 = plot(id, 'b');

const dNew = V.diff(null, p1);
eq(dNew.code, 'CHANGED', '新建 diff=CHANGED');
eq(dNew.changed, true, '新建 changed=true');
eq(dNew.revision, 1, '新建修订号 1');
eq(dNew.prevHash, null, '新建无前驱哈希');
eq(dNew.plot.version, 1, '返回地块带修订号');

const dSame = V.diff(p1, clone(p1));
eq(dSame.code, 'UNCHANGED', '同内容 diff=UNCHANGED');
eq(dSame.changed, false, '同内容 changed=false');
eq(dSame.revision, 1, '同内容沿用修订号');
eq(dSame.prevHash, h1.hash, '带回前驱哈希');
eq(dSame.version, h1.version, '带回内容版本号');

const dChanged = V.diff(p1, p2);
eq(dChanged.code, 'CHANGED', '内容变化 diff=CHANGED');
eq(dChanged.revision, 2, '内容变化修订号 +1');
eq(dChanged.plot.version, 2, '返回地块修订号 +1');
eq(p2.version, 1, 'diff 不改输入版本号');

const dManual = V.diff(p1, Object.assign(plot(id, 'c'), { version: 5 }));
eq(dManual.revision, 5, '手写更高版本号被采纳');

const prev3 = clone(p1);
prev3.version = 3;
const next9 = clone(p1);
next9.version = 9;
const dIgnored = V.diff(prev3, next9);
eq(dIgnored.code, 'UNCHANGED', '只改手写版本号 = 未变');
eq(dIgnored.revision, 3, '未变时手写版本号不算数');
eq(dIgnored.plot.version, 3, '未变时沿用旧修订号');

eq(V.diff(null, null).code, 'E_PLOT', 'diff 拒绝空新地块');
eq(V.diff('x', p1).code, 'E_PLOT', 'diff 拒绝坏旧地块');
eq(V.diff(null, cyc).code, 'E_CYCLE', 'diff 循环引用被拒');

// commit：读旧 → 比哈希 → 变了才写
const mem = S.createMemoryStore({ now: () => 1700000000000 });
const c1 = V.commit(mem, p1);
eq(c1.ok, true, '首次提交成功');
eq(c1.code, 'SAVED', '首次提交 code=SAVED');
eq(c1.revision, 1, '首次提交修订号 1');
eq(c1.storeCode, 'SAVED', '存储层 code=SAVED');
eq(c1.hash, h1.hash, '提交带回内容哈希');
eq(mem.load(id).plot.version, 1, '落盘地块带修订号');

const c1b = V.commit(mem, clone(p1));
eq(c1b.code, 'UNCHANGED', '同内容提交 UNCHANGED');
eq(c1b.revision, 1, '同内容不涨修订号');
eq(c1b.storeCode, 'UNCHANGED', '同内容零写盘');

const c2 = V.commit(mem, p2);
eq(c2.code, 'UPDATED', '内容变化提交 UPDATED');
eq(c2.revision, 2, '内容变化修订号 2');
eq(c2.storeCode, 'UPDATED', '存储层 code=UPDATED');
eq(mem.load(id).plot.content[0].asset, 'tree-b', '新内容已落盘');
eq(mem.load(id).plot.version, 2, '落盘版本 2');

const rv = V.readVersion(mem, id);
eq(rv.ok, true, 'readVersion 成功');
eq(rv.revision, 2, 'readVersion 修订号');
eq(rv.version, c2.version, 'readVersion 内容版本号');
eq(rv.hash, c2.hash, 'readVersion 内容哈希');
eq(rv.plot.version, 2, 'readVersion 带回地块');

eq(V.readVersion(mem, 'city-01/p-0009').code, 'E_NOT_FOUND', '未落盘 readVersion');
eq(V.readVersion(mem, 'bad').code, 'E_ID', '坏编号 readVersion');
eq(V.readVersion(null, id).code, 'E_STORE', '无存储 readVersion');

const p5 = plot(id, 'c');
p5.version = 5;
const c5 = V.commit(mem, p5);
eq(c5.revision, 5, '手写版本号推进到 5');
eq(mem.load(id).plot.version, 5, '落盘版本 5');

eq(V.commit(null, p1).code, 'E_STORE', 'commit 缺存储被拒');
eq(V.commit({}, p1).code, 'E_STORE', 'commit 坏存储被拒');
eq(V.commit(mem, null).code, 'E_PLOT', 'commit 空地块被拒');
eq(V.commit(mem, { id: 'bad' }).code, 'E_ID', 'commit 坏编号被拒');

/* ── 组 3：编辑锁（TTL） ────────────────────────── */
let lt = 5000000;
let lseq = 0;
const T = V.createLockTable({ now: () => lt, ttl: 1000, token: () => 't' + (++lseq) });

const a1 = T.acquire(id, '张三');
eq(a1.ok, true, '首次拿锁成功');
eq(a1.code, 'ACQUIRED', '拿锁 code=ACQUIRED');
eq(a1.token, 't1', '返回 token');
eq(a1.expires, lt + 1000, 'TTL 落到过期时刻');
eq(a1.remaining, 1000, '剩余时长');
eq(a1.stale, false, '非接管');
eq(a1.renewed, false, '非续期');
eq(a1.base, null, '未绑定 base');
eq(T.has(id), true, 'has 命中');
eq(T.size(), 1, '锁表大小 1');

const a2 = T.acquire(id, '张三', { ttl: 2000 });
eq(a2.code, 'RENEW', '同持有者重取 = RENEW');
eq(a2.token, 't1', '续期 token 不变');
eq(a2.expires, lt + 2000, '续期顺延');
eq(a2.remaining, 2000, '续期剩余时长');
eq(a2.renewed, true, '续期标记');

const a3 = T.acquire(id, '李四');
eq(a3.ok, false, '他人持锁时失败');
eq(a3.code, 'LOCKED', '被拒 code=LOCKED');
eq(a3.holder, '张三', '回报持有人');
eq(a3.owner, '李四', '回报请求者');
eq(a3.remaining, 2000, '回报剩余时长');

const chk = T.check(id);
eq(chk.held, true, 'check.held');
eq(chk.code, 'HELD', 'check code=HELD');
eq(chk.owner, '张三', 'check 持有人');
eq(chk.token, 't1', 'check 带回 token');
eq(chk.base, null, 'check 带回 base');
eq(chk.remaining, 2000, 'check 剩余时长');

const rOther = T.renew(id, '李四');
eq(rOther.ok, false, '他人不能续期');
eq(rOther.code, 'LOCKED', '续期被拒 code=LOCKED');
const rOk = T.renew(id, '张三', 500);
eq(rOk.code, 'RENEW', '正确持有者续期');
eq(rOk.expires, lt + 500, '续期按新 TTL 顺延');
eq(rOk.remaining, 500, '续期剩余时长');
eq(rOk.token, 't1', '续期后 token 不变');
eq(T.renew(id, '张三', 0).code, 'E_TTL', '非法 TTL 续期被拒');
eq(T.renew(id, '', 500).code, 'E_OWNER', '空持有人续期被拒');

// TTL 过期：自动失效 + 接管
lt += 500;
const ex = T.check(id);
eq(ex.held, false, '过期 check.held=false');
eq(ex.expired, true, '过期 check.expired=true');
eq(ex.code, 'EXPIRED', '过期 code=EXPIRED');
eq(ex.remaining, 0, '过期剩余 0');
const a4 = T.acquire(id, '王五');
eq(a4.code, 'ACQUIRED', '可接管过期锁');
eq(a4.stale, true, '接管标记 stale=true');
eq(a4.token, 't2', '接管换新 token');

eq(T.release(id, 'bogus').code, 'NOT_HOLDER', '错 token 不能放锁');
eq(T.release(id, '').code, 'E_TOKEN', '空 token 被拒');
eq(T.release(id, 't2').code, 'RELEASED', '正确 token 放锁');
eq(T.release(id, 't2').code, 'NO_LOCK', '重复放锁 = NO_LOCK（幂等）');
eq(T.has(id), false, '放锁后空闲');

// base 校验：拿锁期间内容被改 → MISMATCH
const hv1 = V.hash(p1).version;
const hv2 = V.hash(p2).version;
const lk = T.acquire(id, '甲', { base: hv1 });
eq(lk.code, 'ACQUIRED', '带 base 拿锁');
eq(lk.base, hv1, '锁记录 base');
eq(T.verify(id, hv1).code, 'MATCH', 'base 与内容一致');
const vm = T.verify(id, hv2);
eq(vm.ok, false, '内容变化 base 不一致');
eq(vm.code, 'MISMATCH', 'verify code=MISMATCH');
eq(vm.expected, hv1, '回报锁上 base');
eq(vm.actual, hv2, '回报当前内容版本');
eq(T.verify(id, 'nope').code, 'E_HASH', '坏版本号被拒');
eq(T.release(id, lk.token).code, 'RELEASED', '放锁');
eq(T.verify(id, hv1).code, 'NO_LOCK', '无锁 verify=NO_LOCK');

const lk2 = T.acquire(id, '乙');
eq(T.verify(id, hv1).code, 'UNBOUND', '未绑 base 的锁 verify=UNBOUND');
eq(T.release(id, lk2.token).code, 'RELEASED', '放锁 2');

const lk3 = T.acquire(id, '丙', { ttl: 100 });
lt += 101;
eq(T.verify(id, hv1).code, 'EXPIRED', '过期锁 verify=EXPIRED');

// purge / dump / state 恢复
const pg = T.purge();
eq(pg.removed, 1, 'purge 清掉过期锁');
eq(T.size(), 0, 'purge 后锁表空');

const lk4 = T.acquire(id, '丁', { base: hv1 });
const dump = T.dump();
eq(dump.schema, 'flux.editlock/1', 'dump 带锁表 schema');
eq(dump.locks.length, 1, 'dump 一把锁');
eq(dump.locks[0].owner, '丁', 'dump 持有人');
eq(dump.locks[0].base, hv1, 'dump 保留 base');
const T2 = V.createLockTable({ now: () => lt, ttl: 1000, state: dump });
eq(T2.has(id), true, 'state 恢复后锁仍有效');
eq(T2.size(), 1, 'state 恢复锁数');
eq(T2.check(id).base, hv1, 'state 恢复 base');
lt += 2000;
const T3 = V.createLockTable({ now: () => lt, ttl: 1000, state: dump });
eq(T3.size(), 0, '过期锁恢复时不复活');

const cl = T.clear();
eq(cl.removed, 1, 'clear 清掉一把锁');
eq(T.size(), 0, 'clear 后锁表空');

// 非法输入与边界
eq(T.acquire('bad', 'x').code, 'E_ID', '坏编号拿锁被拒');
eq(T.acquire(id, '   ').code, 'E_OWNER', '空持有人被拒');
eq(T.acquire(id, 'x', { ttl: 0 }).code, 'E_TTL', '过小 TTL 被拒');
eq(T.acquire(id, 'x', { ttl: V.MAX_TTL + 1 }).code, 'E_TTL', '过大 TTL 被拒');
eq(T.acquire(id, 'x', { base: 123 }).code, 'E_BASE', '非字符串 base 被拒');
eq(T.acquire(id, 'x', { base: 'x'.repeat(V.MAX_BASE + 1) }).code, 'E_BASE', '超长 base 被拒');
eq(T.check('bad').ok, false, '坏编号 check 被拒');
eq(T.renew('bad', 'x').code, 'E_ID', '坏编号续期被拒');
eq(T.release('bad', 'x').code, 'E_ID', '坏编号放锁被拒');

/* ── 组 4：锁 + 版本协同 ────────────────────────── */
const mem2 = S.createMemoryStore({ now: () => lt });
const w1 = V.commit(mem2, p1);
eq(w1.code, 'SAVED', '协同：首次落盘 SAVED');
eq(w1.revision, 1, '协同：修订号 1');
const hold = T.acquire(id, '作者A', { base: w1.version });
eq(hold.code, 'ACQUIRED', '协同：作者A 拿锁');

// 第二个写者绕过锁直接提交
const w2 = V.commit(mem2, p2);
eq(w2.code, 'UPDATED', '协同：旁路提交 UPDATED');
eq(w2.revision, 2, '协同：旁路修订号 2');
const lost = T.verify(id, w2.version);
eq(lost.ok, false, '协同：拿锁期间内容被改');
eq(lost.code, 'MISMATCH', '协同：verify=MISMATCH');
eq(lost.expected, w1.version, '协同：锁上仍是旧版本');
eq(lost.actual, w2.version, '协同：磁盘已是新版本');
eq(T.release(id, hold.token).code, 'RELEASED', '协同：放锁');

const w3 = V.commit(mem2, p2);
eq(w3.code, 'UNCHANGED', '协同：同内容再提交 UNCHANGED');
eq(w3.revision, 2, '协同：同内容不涨修订号');
eq(mem2.load(id).plot.version, 2, '协同：磁盘版本未变');

const w4 = V.commit(mem2, Object.assign(plot(id, 'd'), { version: 7 }));
eq(w4.revision, 7, '协同：手写版本号 7 落盘');
eq(mem2.load(id).plot.version, 7, '协同：磁盘版本 7');

/* ── 组 5：契约同源 ─────────────────────────────── */
const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 10 个必填项未变');
eq(schema.additionalProperties, false, 'schema 仍拒绝未知字段');
eq(schema.properties.id.pattern, V.ID_SOURCE, '编号规则与 schema 同源');
eq(schema.properties.version.minimum, 1, 'schema version 字段未收紧');
eq(schema.properties.history.maxItems, 200, 'schema history 上限未变');
const idRe = new RegExp(schema.properties.id.pattern);
for (const pid of ['city-01/p-0001', 'a/p-9999', 'City-01/p-0001', '../p-0001', 'city-01/p-001']) {
  eq(idRe.test(pid), V.validateId(pid).ok, '编号判定与 schema 一致：' + pid);
}

const registry = readJson('assets.registry.json');
ok(Array.isArray(registry.assets) && registry.assets.length > 0, '资产注册表仍可读且非空');

eq(V.VERSION, 1, '版本层版本 1');
eq(V.HASH_TAG, 'v1', '哈希前缀 v1');
eq(V.HASH_LEN, 16, '哈希 16 位');
eq(V.LOCK_SCHEMA, 'flux.editlock/1', '锁表 schema');
eq(V.DEFAULT_TTL, 5 * 60 * 1000, '默认 TTL 5 分钟');
eq(V.MIN_TTL, 1, 'TTL 下限 1ms');
eq(V.MAX_TTL, 30 * 60 * 1000, 'TTL 上限 30 分钟');
eq(V.MAX_OWNER, 32, '持有人上限 32 字');
eq(V.MAX_BASE, 64, 'base 上限 64 字');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
