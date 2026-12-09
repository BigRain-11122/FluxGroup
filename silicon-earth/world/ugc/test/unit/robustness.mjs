#!/usr/bin/env node
/**
 * 健壮性测试（L1 unit）：把机检器当"外部输入的第一道闸"来打
 *
 * 这里的输入全是"玩家/导入/网络回包能塞进来的东西"，标准是：
 *   - 垃圾输入**不许抛异常**（抛了就是白屏），要么返回 ok=false，要么给出错误列表
 *   - 不许因为一条坏数据就中断整份校验
 *   - 不许悄悄放过（fail-open）
 *   - 不许改写调用方传进来的对象（纯函数契约）
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');

let pass = 0;
const failures = [];
const ok = (cond, msg) => { if (cond) pass++; else failures.push(msg); };

const plugins = await loadPlugins();
const registry = loadRegistry();
const check = (plot) => validatePlot(plot, { registry, plugins });

// 统一取"错误条数"：validatePlot 的返回结构可能带 errors 或 issues
const errCount = (r) => {
  if (!r) return 0;
  if (Array.isArray(r.errors)) return r.errors.length;
  if (Array.isArray(r.issues)) return r.issues.filter(i => i.level === 'error' || i.lvl === 'err').length;
  return 0;
};

const garbage = [
  ['null', null],
  ['undefined', undefined],
  ['数组', []],
  ['空对象', {}],
  ['content=null', { content: null }],
  ['content=字符串', { content: 'abc' }],
  ['content=[null]', { content: [null] }],
  ['content=[{}]', { content: [{}] }],
  ['asset 为原型链键', { content: [{ asset: '__proto__', pos: [1, 0, 1] }] }],
  ['constructor 当资产', { content: [{ asset: 'constructor', pos: [1, 0, 1] }] }],
  ['坐标 NaN', { content: [{ asset: 'tree-01', pos: [NaN, 0, NaN] }] }],
  ['坐标 Infinity', { content: [{ asset: 'tree-01', pos: [Infinity, 0, -Infinity] }] }],
  ['坐标是字符串', { content: [{ asset: 'tree-01', pos: ['a', 'b', 'c'] }] }],
  ['超长 id', { id: 'x'.repeat(500), content: [] }],
  ['rooms 是数组', { content: [], rooms: [] }],
  ['rooms 键是原型链', { content: [], rooms: { __proto__: { items: [] } } }],
  ['emoji 编号', { id: '🌏/p-0001', content: [] }],
];

for (const [name, plot] of garbage) {
  let threw = null;
  let r = null;
  try { r = await check(plot); } catch (e) { threw = e; }
  ok(!threw, `机检对「${name}」抛出异常：${threw && threw.message}（应返回错误而不是崩）`);
  if (!threw) ok(r && r.ok === false, `机检对「${name}」判成通过（fail-open）`);
  if (!threw) ok(errCount(r) > 0 || !!threw, `机检对「${name}」没给出任何错误码`);
}

/* ── 超量：不许崩，且必须判负 ────────────────────── */
const huge = { content: Array.from({ length: 400 }, (_, i) => ({ kind: 'prop', asset: 'tree-01', pos: [(i % 30) * 2 + 1, 0, (Math.floor(i / 30) % 30) * 2 + 1] })) };
let t0 = Date.now();
let hr = null, hErr = null;
try { hr = await check(huge); } catch (e) { hErr = e; }
const ms = Date.now() - t0;
ok(!hErr, `400 条内容让机检抛错：${hErr && hErr.message}`);
ok(hr && hr.ok === false, '400 条内容（超 MAX_ITEMS）居然判通过');
ok(ms < 3000, `400 条内容机检耗时 ${ms}ms（>3s 说明有 O(n²) 或重复全扫描）`);

/* ── 注册表：BOM 能读、坏了必须失败 ───────────────── */
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ugc-bom-'));
const bomFile = path.join(tmp, 'reg-bom.json');
fs.writeFileSync(bomFile, '\uFEFF' + JSON.stringify({ assets: [{ id: 'tree-01', tiles: [1, 1], place: [] }] }), 'utf8');
let bomOk = true;
try { loadRegistry(bomFile); } catch (e) { bomOk = false; }
ok(bomOk, '带 BOM 的注册表读不了（Windows 上很常见）');

const brokenFile = path.join(tmp, 'reg-broken.json');
fs.writeFileSync(brokenFile, '{ "assets": [', 'utf8');
let brokenThrew = false;
try { loadRegistry(brokenFile); } catch (e) { brokenThrew = true; }
ok(brokenThrew, '损坏的注册表被静默接受（会 fail-open 掉全部资产规则）');
fs.rmSync(tmp, { recursive: true, force: true });

/* ── 纯函数：不许改写入参 ───────────────────────── */
const fixture = JSON.parse(fs.readFileSync(path.join(ROOT, 'test/cases/good/good-room.json'), 'utf8'));
const before = JSON.stringify(fixture);
await check(fixture);
ok(JSON.stringify(fixture) === before, '机检改写了传入的地块对象（调用方会被污染）');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
