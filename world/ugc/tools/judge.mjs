#!/usr/bin/env node
/**
 * 自动判官：跑测试 + 比对契约 + 给判定
 *   node tools/judge.mjs [--json] [--level unit|block|milestone]
 * 退出码：PASS=0，FAIL/BLOCK=1
 *
 * 契约检查：
 *  - 删除 key / enum 值 / 数组长度 → BLOCK（破坏）
 *  - 新增 key → 记入 added（不阻断，提示更新基线）
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const BASELINE = path.join(ROOT, 'test', 'contract-baseline.json');
const JSON_OUT = process.argv.includes('--json');
const levelArg = (() => {
  const i = process.argv.indexOf('--level');
  return i >= 0 ? (process.argv[i + 1] || 'unit') : 'unit';
})();

const CONTRACTS = ['plot.schema.json', 'assets.registry.json'];

function signature(obj, prefix = '') {
  const out = [];
  if (Array.isArray(obj)) {
    if (obj.length <= 20 && obj.every(x => typeof x !== 'object')) {
      out.push(prefix + '=' + JSON.stringify(obj));
    } else {
      out.push(prefix + '[' + obj.length + ']');
    }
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

function currentSignature() {
  const cur = {};
  for (const f of CONTRACTS) {
    const p = path.join(ROOT, f);
    if (!fs.existsSync(p)) { cur[f] = []; continue; }
    try { cur[f] = signature(JSON.parse(fs.readFileSync(p, 'utf8'))).sort(); }
    catch { cur[f] = ['<<parse-error>>']; }
  }
  return cur;
}

function checkContract() {
  const cur = currentSignature();
  if (!fs.existsSync(BASELINE)) {
    fs.writeFileSync(BASELINE, JSON.stringify(cur, null, 2));
    return { ok: true, removed: [], added: [], note: '已建立契约基线' };
  }
  const base = JSON.parse(fs.readFileSync(BASELINE, 'utf8'));
  const removed = [], added = [];
  for (const f of CONTRACTS) {
    const baseSet = new Set(base[f] || []);
    const curSet = new Set(cur[f] || []);
    for (const k of baseSet) if (!curSet.has(k)) removed.push(f + ':' + k);
    for (const k of curSet) if (!baseSet.has(k)) added.push(f + ':' + k);
  }
  return { ok: removed.length === 0, removed, added };
}

function runTests() {
  try {
    const out = execFileSync('node', ['test/run-all.mjs', '--level', levelArg, '--quiet'],
      { cwd: ROOT, encoding: 'utf8', timeout: 300000 });
    const m = out.match(/(\d+)\s*失败/);
    const failed = m ? Number(m[1]) : 0;
    return { ok: failed === 0 && /\[/.test(out), failed, out: out.trim() };
  } catch (e) {
    return { ok: false, failed: -1, out: String((e.stdout || '') + (e.stderr || '') || e.message).trim() };
  }
}

const contract = checkContract();
const test = runTests();

let verdict = 'PASS';
if (!test.ok) verdict = 'FAIL';
else if (!contract.ok) verdict = 'BLOCK';

if (JSON_OUT) {
  console.log(JSON.stringify({
    verdict, level: levelArg, testOk: test.ok, failed: test.failed,
    contractOk: contract.ok, removed: contract.removed, added: contract.added
  }));
} else {
  console.log(`判定 ${verdict}（${levelArg}）`);
  console.log(`  测试：${test.ok ? '全绿' : '有失败(' + test.failed + ')'}`);
  console.log(`  契约：${contract.ok ? '兼容' : '被破坏 → ' + contract.removed.slice(0, 5).join(', ')}`);
  if (contract.added && contract.added.length) {
    console.log(`  新增契约字段 ${contract.added.length} 个（需确认后更新基线）`);
    console.log('    ' + contract.added.slice(0, 8).join(', '));
  }
  if (contract.note) console.log(`  ${contract.note}`);
  if (!test.ok) console.log('  尾部：\n' + test.out.split('\n').slice(-6).join('\n'));
}

process.exitCode = verdict === 'PASS' ? 0 : 1;
