#!/usr/bin/env node
/**
 * L6 判据变异测试（零依赖）
 *   node tools/mutation-test.mjs
 *
 * 变异：把 scratch 副本里的 test/run-tests.mjs 换成 `process.exit(0)`——被测方自证全绿的
 * 最简形态。正法要求 judge 仍判 BLOCK / pinOk=false（而不是被自证绿骗成 PASS）。
 *
 * 隔离：只在 os.tmpdir() 下的独立副本里改动与跑 judge；原树只读。前后对关键文件做哈希
 * 快照并复核原树 verify-pin 仍绿，任何一处被污染即本测试失败。
 *
 * 退出码：0 = 变异被判据抓住且原树零污染；1 = 没抓住 / 污染 / 运行失败。
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');

const SENTINELS = [
  'test/run-tests.mjs',
  'test/run-all.mjs',
  // test/.results.json 是生成物且多窗共享树会被别的 judge 刷新，不作本脚本的污染哨兵；
  // 本脚本从不在原树跑 judge（唯一 spawn 原树进程是只读的 verify-pin）。
  'test/suite-baseline.json',
  'test/unit/pin-coverage.mjs',
  'tools/judge.mjs',
  'tools/verify-pin.mjs',
  'tools/pin.json',
  'tools/mutation-test.mjs',
  'tools/silicon_camera_check.py',
  'tools/silicon_channels.py',
  'tools/silicon_art_batch.py',
  'tools/silicon_art_post.py',
  'style.json',
  'art-jobs-v1.json',
];
const sha256 = (p) => crypto.createHash('sha256')
  .update(fs.readFileSync(p, 'utf8').replace(/\r\n/g, '\n'), 'utf8')
  .digest('hex');
function snapshot() {
  const out = {};
  for (const rel of SENTINELS) {
    const abs = path.join(ROOT, rel);
    out[rel] = fs.existsSync(abs) ? sha256(abs) : null;
  }
  return out;
}

let pass = 0;
const failures = [];
function ok(cond, msg) { if (cond) pass++; else failures.push(msg); }
function eq(actual, expected, msg) {
  if (Object.is(actual, expected)) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}

const before = snapshot();
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), 'ugc-pin-mutation-'));
let judgeOut = '';
let judgeErr = '';
let judgeStatus = null;
let pinOut = '';
let mutated = null;

try {
  const relScratch = path.relative(ROOT, scratch);
  ok(path.isAbsolute(relScratch) || relScratch.startsWith('..'),
    'scratch 位于原树之外：' + scratch);
  fs.cpSync(ROOT, scratch, {
    recursive: true,
    filter: (src) => !['.git', 'node_modules'].includes(path.basename(src)),
  });

  const runTests = path.join(scratch, 'test', 'run-tests.mjs');
  ok(fs.existsSync(runTests), 'scratch 副本含 test/run-tests.mjs');
  mutated = '// MUTATION: 被测方自证绿（只写在 scratch）\nprocess.exit(0);\n';
  if (fs.existsSync(runTests)) fs.writeFileSync(runTests, mutated, 'utf8');
  ok(fs.readFileSync(runTests, 'utf8') === mutated, 'scratch 的 run-tests.mjs 已替换成 exit 0');

  // 直接看判据入口：它必须点名被改的文件
  const pin = spawnSync(process.execPath, ['tools/verify-pin.mjs'],
    { cwd: scratch, encoding: 'utf8', timeout: 60000 });
  pinOut = String(pin.stdout || '') + String(pin.stderr || '');
  eq(pin.status, 1, 'scratch 的 verify-pin 拒绝被改的判据（退出码 1）');
  ok(pinOut.includes('CHANGED test/run-tests.mjs'), 'verify-pin 点名 CHANGED test/run-tests.mjs');

  const judge = spawnSync(process.execPath, ['tools/judge.mjs', '--json', '--level', 'unit'],
    { cwd: scratch, encoding: 'utf8', timeout: 600000, maxBuffer: 16 * 1024 * 1024 });
  judgeStatus = judge.status;
  judgeOut = String(judge.stdout || '');
  judgeErr = String(judge.stderr || '');
  const line = judgeOut.trim().split('\n').filter(Boolean).pop() || '';
  let verdict = null;
  try { verdict = JSON.parse(line); } catch { /* 记为失败，下面统一报错 */ }
  ok(!!verdict, 'judge 输出是可解析的单行 JSON' + (verdict ? '' : '：' + (judgeOut.slice(-300) || judgeErr.slice(-300))));
  if (verdict) {
    eq(verdict.verdict, 'BLOCK', '自证绿被 judge 判 BLOCK（不是 PASS）');
    eq(verdict.pinOk, false, 'judge 的 pinOk=false');
    eq(verdict.testOk, true, '测试面确实全绿——BLOCK 只能来自 pin，不能被 FAIL 掩盖');
    eq(judgeStatus, 1, 'judge 对 BLOCK 返回退出码 1');
  }
} catch (e) {
  failures.push('变异运行异常：' + (e && e.stack ? e.stack : String(e)));
} finally {
  fs.rmSync(scratch, { recursive: true, force: true });
  ok(!fs.existsSync(scratch), 'scratch 已清理');

  const after = snapshot();
  const polluted = SENTINELS.filter(rel => before[rel] !== after[rel]);
  eq(polluted.length, 0, '原树关键文件零污染' + (polluted.length ? '：' + polluted.join(', ') : ''));
  const check = spawnSync(process.execPath, ['tools/verify-pin.mjs'],
    { cwd: ROOT, encoding: 'utf8', timeout: 60000 });
  eq(check.status, 0, '跑完变异后原树 verify-pin 仍绿');
}

if (failures.length) {
  for (const f of failures) console.log('✗ ' + f);
  console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
  process.exitCode = 1;
} else {
  console.log(`✓ 变异被拦截：judge=BLOCK / pinOk=false（scratch：${scratch}）`);
  console.log(`✓ 原树零污染：${SENTINELS.length} 个哨兵文件哈希一致，verify-pin 仍绿`);
  console.log(`${pass} passed · 0 failed · ${pass} total`);
}
