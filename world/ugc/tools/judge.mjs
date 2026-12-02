#!/usr/bin/env node
/**
 * 自动判官：跑测试 + 比对契约 + 给判定
 *   node tools/judge.mjs [--json] [--level unit|block|milestone]
 *
 * 契约检查：
 *  - 删除 key / enum 值 → BLOCK
 *  - 资产注册表的 id 被删除 → BLOCK
 *  - 新增 key → 记入 added（提示更新基线）
 *  - 数组长度变化不算破坏（资产只增，单独按 id 校验）
 */
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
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
      out.push(prefix + '=' + JSON.stringify(obj));      // enum 值集
    } else {
      out.push(prefix + '[*]');                          // 对象数组：不记长度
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

function assetIds() {
  try {
    const raw = JSON.parse(fs.readFileSync(path.join(ROOT, 'assets.registry.json'), 'utf8'));
    return (raw.assets || []).map(a => a.id).sort();
  } catch { return []; }
}

function checkContract() {
  const cur = currentSignature();
  const ids = assetIds();

  if (!fs.existsSync(BASELINE)) {
    fs.writeFileSync(BASELINE, JSON.stringify({ files: cur, assetIds: ids }, null, 2));
    return { ok: true, removed: [], added: [], note: '已建立契约基线' };
  }

  const base = JSON.parse(fs.readFileSync(BASELINE, 'utf8'));
  const baseFiles = base.files || base;          // 兼容旧格式
  const baseIds = base.assetIds || [];

  const removed = [], added = [];
  for (const f of CONTRACTS) {
    const baseSet = new Set(baseFiles[f] || []);
    const curSet = new Set(cur[f] || []);
    for (const k of baseSet) if (!curSet.has(k)) removed.push(f + ':' + k);
    for (const k of curSet) if (!baseSet.has(k)) added.push(f + ':' + k);
  }

  // 资产 id 只增不减
  const idSet = new Set(ids);
  for (const id of baseIds) if (!idSet.has(id)) removed.push('asset-removed:' + id);

  return { ok: removed.length === 0, removed, added };
}

function runTests() {
  const r = spawnSync('node', ['test/run-all.mjs', '--level', levelArg, '--quiet'],
    { cwd: ROOT, encoding: 'utf8', timeout: 300000 });
  const out = ((r.stdout || '') + (r.stderr || '')).trim();
  const m = out.match(/(\d+)\s*失败/);
  const failed = m ? Number(m[1]) : -1;
  return { ok: failed === 0 && /\[/.test(out), failed, out };
}

const contract = checkContract();
const test = runTests();
const unitDir = path.join(ROOT, 'test', 'unit');
let unitFiles = 0;
try { unitFiles = fs.readdirSync(unitDir).filter(f => f.endsWith('.mjs')).length; } catch { }

let verdict = 'PASS';
if (!test.ok) verdict = 'FAIL';
else if (!contract.ok) verdict = 'BLOCK';

if (JSON_OUT) {
  console.log(JSON.stringify({
    verdict, level: levelArg, testOk: test.ok, failed: test.failed,
    contractOk: contract.ok, removed: contract.removed, added: contract.added, unitFiles
  }));
} else {
  console.log(`判定 ${verdict}（${levelArg}）`);
  console.log(`  测试：${test.ok ? '全绿' : '有失败(' + test.failed + ')'}`);
  console.log(`  契约：${contract.ok ? '兼容' : '被破坏 → ' + contract.removed.slice(0, 5).join(', ')}`);
  if (contract.added && contract.added.length) {
    console.log(`  新增契约字段 ${contract.added.length} 个（需确认后更新基线）`);
  }
  if (contract.note) console.log(`  ${contract.note}`);
  if (!test.ok) console.log('  尾部：\n' + test.out.split('\n').slice(-6).join('\n'));
}

process.exitCode = verdict === 'PASS' ? 0 : 1;
