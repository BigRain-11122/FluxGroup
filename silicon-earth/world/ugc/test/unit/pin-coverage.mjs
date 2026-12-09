#!/usr/bin/env node
/**
 * L6 判据入口覆盖回归（L1 unit）
 *
 * 锁的是「本轮新增的判据入口真的进了 pin」这条链：
 *   1. tools/pin.json 覆盖六个新增判据入口 + 变异测试脚本 + 本单测；
 *   2. verify-pin.mjs 的 STATIC / DIRS 仍把它们纳入重算范围（否则下次 --update 会静默丢覆盖）；
 *   3. pin 条目是真实内容哈希（不是占位串），且没有指向不存在的文件；
 *   4. 覆盖地板只增不减：文件数 >= 97，核心判据入口（judge / run-all / run-tests）仍在册。
 *
 * 注意：本测不校验 test/run-tests.mjs 的哈希——L6 变异测试会在 scratch 副本里把它改成
 * `process.exit(0)`，那时 pin 必须失配（pinOk=false），但单测本身仍应全绿，让 judge 判
 * BLOCK 而不是 FAIL。
 *
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..', '..');

const TARGETS = [
  'tools/silicon_camera_check.py',
  'tools/silicon_channels.py',
  'tools/silicon_art_batch.py',
  'tools/silicon_art_post.py',
  'style.json',
  'art-jobs-v1.json',
];
const META = [
  'tools/mutation-test.mjs',
  'test/unit/pin-coverage.mjs',
  'test/run-tests.mjs',
  'test/run-all.mjs',
  'tools/judge.mjs',
  'tools/verify-pin.mjs',
];

let pass = 0;
const failures = [];
function ok(cond, msg) { if (cond) pass++; else failures.push(msg); }
function eq(actual, expected, msg) {
  if (Object.is(actual, expected)) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}
const sha256 = (p) => crypto.createHash('sha256')
  .update(fs.readFileSync(p, 'utf8').replace(/\r\n/g, '\n'), 'utf8')
  .digest('hex');

const pinFile = path.join(ROOT, 'tools', 'pin.json');
const verifyFile = path.join(ROOT, 'tools', 'verify-pin.mjs');
const pin = JSON.parse(fs.readFileSync(pinFile, 'utf8'));
const files = pin.files || {};
const verify = fs.readFileSync(verifyFile, 'utf8');
const pinned = Object.keys(files);

/* ── 组 1：pin 文档与覆盖地板 ─────────────────── */
eq(pin.schema, 'ugc.pin/1', 'pin schema 是 ugc.pin/1');
ok(pinned.length >= 97, `pin 文件数不少于 97（实际 ${pinned.length}）`);
ok(new Set(pinned).size === pinned.length, 'pin 文件清单无重复项');
ok(pinned.every(rel => !rel.includes('\\')), 'pin 路径一律正斜杠（跨机器可比）');
const phantoms = pinned.filter(rel => !fs.existsSync(path.join(ROOT, rel)));
eq(phantoms.length, 0, 'pin 里没有指向不存在文件的条目' + (phantoms.length ? '：' + phantoms.join(', ') : ''));

/* ── 组 2：新增判据入口逐条入册 ───────────────── */
for (const rel of TARGETS) {
  ok(fs.existsSync(path.join(ROOT, rel)), `${rel} 在工作树上存在`);
  ok(rel in files, `pin.json 覆盖 ${rel}`);
  ok(verify.includes(`'${rel}'`) || verify.includes(`"${rel}"`), `verify-pin 的 STATIC 覆盖 ${rel}`);
  if (rel in files && fs.existsSync(path.join(ROOT, rel))) {
    eq(files[rel], sha256(path.join(ROOT, rel)), `pin.json 中 ${rel} 的哈希与本盘内容一致`);
  }
}
for (const rel of META) ok(rel in files, `pin.json 覆盖判据链文件 ${rel}`);

/* ── 组 3：verify-pin 的钉死范围没被改窄 ───────── */
const staticBlock = (verify.match(/const STATIC = \[([\s\S]*?)\];/) || [])[1] || '';
const staticEntries = [...staticBlock.matchAll(/'([^']+)'/g)].map(m => m[1]);
ok(staticEntries.length > 0, 'verify-pin 的 STATIC 列表可解析');
for (const rel of TARGETS) ok(staticEntries.includes(rel), `STATIC 条目可重算 ${rel}`);
ok(staticEntries.includes('tools/mutation-test.mjs'), 'STATIC 条目可重算变异测试脚本（防自证脚本被改）');
ok(staticEntries.includes('test/run-tests.mjs'), 'STATIC 仍覆盖规则回归入口');
ok(staticEntries.includes('tools/judge.mjs'), 'STATIC 仍覆盖判官');
ok(/\['rules',\s*f => f\.endsWith\('\.mjs'\)\]/.test(verify), 'DIRS 仍覆盖 rules/*.mjs');
ok(/\['test\/unit',\s*f => f\.endsWith\('\.mjs'\)\]/.test(verify), 'DIRS 仍覆盖 test/unit/*.mjs');
ok(verify.includes('--update'), '保留有意改判据后的 --update 正规流程');
ok(verify.includes('ADDED') && verify.includes('REMOVED') && verify.includes('CHANGED'),
  '判据差异仍区分改动 / 新增 / 删除（删覆盖不许蒙混过关）');

/* ── 收尾 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
