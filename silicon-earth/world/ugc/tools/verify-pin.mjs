#!/usr/bin/env node
/**
 * 判据钉死（Pin）
 *   node tools/verify-pin.mjs           校验判据文件是否被改（不通过则退出码 1）
 *   node tools/verify-pin.mjs --update  有意改动判据后，重算并写回 tools/pin.json
 *
 * 为什么要有（三份审计的共同结论）：judge 的 PASS 目前建立在**被测方自己的输出**上，
 * 只要把 rules 改成 `return []`、把守卫单测换成 `process.exit(0)`，judge 照样判 PASS。
 * 钉死判据的哈希，是本项目"零依赖"前提下能做的最硬的防自证措施。
 *
 * 改判据的正当流程：改文件 → 跑 tools/checkpoint.mjs 全绿 → `--update` → 在
 * work/loop/PROCESS-LEDGER.md 记一行「为什么改 / 指标变化」→ 提交。
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');
const PIN = path.join(here, 'pin.json');
const UPDATE = process.argv.includes('--update');

// 判据集：这些文件变了，"通过"就可能不再可信
const STATIC = [
  'tools/judge.mjs',
  'tools/judge-results.mjs',
  'tools/verify-pin.mjs',
  'tools/checkpoint.mjs',
  'tools/asset-check.mjs',
  'tools/validate-block.mjs',
  'tools/render-voxel.mjs',
  'tools/voxel-models.mjs',
  'tools/export-block.mjs',
  'tools/silicon_art_batch.py',
  'tools/silicon_art_post.py',
  'tools/silicon_camera_check.py',
  'tools/silicon_channels.py',
  'tools/mutation-test.mjs',
  'style.json',
  'art-jobs-v1.json',
  'test/run-all.mjs',
  'test/run-tests.mjs',
  'test/cases/manifest.json',
  'test/contract-baseline.json',
  'test/suite-baseline.json',
  'validate-plot.mjs',
  'plot.schema.json',
  'block.schema.json',
  'assets.registry.json',
  'world.units.json',
  'world.layers.json',
  'contracts/ugc-package.schema.json',
  'contracts/placement.schema.json',
  'contracts/adoption.schema.json',
  'demo/js/core.js',
  'demo/js/render.js',
  'demo/js/world-units.js',
];
const DIRS = [
  ['rules', f => f.endsWith('.mjs')],
  ['test/unit', f => f.endsWith('.mjs')],
  ['test/integration', f => f.endsWith('.mjs')],
  ['test/integration/lib', f => f.endsWith('.mjs')],
];

// 判据内容哈希：忽略 CRLF/LF 差异。git 在 Windows 上会按 core.autocrlf  checkout，
// 直接哈希原始字节会让同一份判据在两台机器上得到不同结论（2026-12-05 群审 S1）。
const sha256 = (p) => crypto.createHash('sha256')
  .update(fs.readFileSync(p, 'utf8').replace(/\r\n/g, '\n'), 'utf8')
  .digest('hex');

const targets = [];
for (const rel of STATIC) if (fs.existsSync(path.join(ROOT, rel))) targets.push(rel);
for (const [dir, filter] of DIRS) {
  const abs = path.join(ROOT, dir);
  if (!fs.existsSync(abs)) continue;
  for (const f of fs.readdirSync(abs).filter(filter).sort()) targets.push(`${dir}/${f}`);
}

const current = {};
for (const rel of targets) current[rel] = sha256(path.join(ROOT, rel));

if (UPDATE) {
  const doc = { schema: 'ugc.pin/1', updatedAt: new Date().toISOString(), files: current };
  fs.writeFileSync(PIN, JSON.stringify(doc, null, 2) + '\n', 'utf8');
  console.log(`[pin] 已写入 ${targets.length} 个文件的 sha256`);
  process.exit(0);
}

if (!fs.existsSync(PIN)) {
  console.error('[pin] 缺少 tools/pin.json —— 判据未钉死，judge 的 PASS 不可信。先跑 `node tools/verify-pin.mjs --update`');
  process.exit(1);
}

const pinned = JSON.parse(fs.readFileSync(PIN, 'utf8')).files || {};
const changed = [];
const added = [];
const removed = [];
for (const rel of Object.keys(current)) {
  if (!(rel in pinned)) added.push(rel);
  else if (pinned[rel] !== current[rel]) changed.push(rel);
}
for (const rel of Object.keys(pinned)) if (!(rel in current)) removed.push(rel);

if (!changed.length && !added.length && !removed.length) {
  console.log(`[pin] 判据未变（${targets.length} 个文件）`);
  process.exit(0);
}
for (const f of changed) console.error('CHANGED ' + f);
for (const f of added) console.error('ADDED   ' + f);
for (const f of removed) console.error('REMOVED ' + f);
console.error('[pin] 判据被改动 —— 若是有意为之：跑 checkpoint 全绿后再 --update，并在 PROCESS-LEDGER.md 记一行');
process.exit(1);
