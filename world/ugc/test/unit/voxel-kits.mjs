#!/usr/bin/env node
/**
 * 体素套件单测（L1 unit）
 *   - 首街 16 件 ↔ asset.prompts.json 一一对应；每件材质 ≤12 且都在调色板里
 *   - 地面件 12m×12m；人物用 0.125m 细体素、高 1.6–1.9m
 *   - 俯角 60° / 12m 画幅下不出画幅（遮罩首行末行全透明）、覆盖率在合理范围
 *   - 渲染确定性：同模型两次渲染 8 通道逐字节一致
 * 输出形如 “N passed · M failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
import { KITS, PALETTE, EMISSIVE, buildKits } from '../../tools/voxel-kits.mjs';
import { renderVoxel } from '../../tools/voxel-render2.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };

const assets = JSON.parse(fs.readFileSync(path.join(ROOT, 'asset.prompts.json'), 'utf8')).assets.map(a => a.id);
const kits = buildKits();
ok(KITS.length === 16, `套件必须 16 件（实际 ${KITS.length}）`);
ok(new Set(KITS.map(k => k.asset)).size === 16, '套件 asset 字段不得重复');
for (const a of assets) ok(KITS.some(k => k.asset === a), `缺少资产 ${a} 的套件`);
ok(Object.keys(PALETTE).length <= 29, '调色板 ≤29 键（材质通道灰度 = 序号×9）');
ok([...EMISSIVE].every(e => e in PALETTE), '自发光材质必须在调色板里');

const mats = (m) => new Set(m.values());
for (const k of kits) {
  const ms = mats(k.model);
  ok(ms.size <= 12, `${k.id} 材质 ${ms.size} 种 > 12`);
  ok([...ms].every(x => x in PALETTE), `${k.id} 用了调色板外的材质`);
  const r = renderVoxel(k.model, { pitch: 60, pxm: 48, tileM: 12, voxelM: k.voxelM, anchor: k.anchor, ss: 1 });
  const [fw, fd] = r.meta.footprintM, h = r.meta.heightM;
  if (k.kind === 'ground') ok(Math.abs(fw - 12) < 0.3 && Math.abs(fd - 12) < 0.3 && h <= 0.5, `${k.id} 地面件应 12×12m 薄块（实际 ${fw}×${fd}×${h}）`);
  if (k.kind === 'npc') ok(k.voxelM === 0.125 && h >= 1.6 && h <= 1.9, `${k.id} 人物应 0.125m 细体素、高 1.6–1.9m（实际 voxelM ${k.voxelM} 高 ${h}）`);
  // 出画幅：遮罩首行与末行全透明
  const A = r.mask;
  let top = 0, bottom = 0;
  for (let x = 0; x < r.W; x++) { top = Math.max(top, A[x * 4 + 3]); bottom = Math.max(bottom, A[((r.H - 1) * r.W + x) * 4 + 3]); }
  ok(top === 0 && bottom === 0, `${k.id} 出画幅（首行 alpha ${top} / 末行 ${bottom}）`);
  // 覆盖率在合理范围（太空=模型残缺；太满=出画幅或地面块口径错）
  let cov = 0;
  const W2 = r.W, H2 = r.H;
  for (let i = 0; i < W2 * H2; i++) cov += A[i * 4 + 3] > 127 ? 1 : 0;
  const ratio = cov / (W2 * H2);
  ok(ratio > 0.005 && ratio < 0.95, `${k.id} 覆盖率异常 ${(ratio * 100).toFixed(1)}%`);
}
// 确定性
{
  const k = kits.find(x => x.id === 'shop-repair') || kits[0];
  const a = renderVoxel(k.model, { pitch: 60, pxm: 48, tileM: 12, voxelM: k.voxelM, anchor: k.anchor, ss: 1 });
  const b = renderVoxel(k.model, { pitch: 60, pxm: 48, tileM: 12, voxelM: k.voxelM, anchor: k.anchor, ss: 1 });
  for (const ch of ['beauty', 'albedo', 'normal', 'depth', 'mask', 'material', 'emissive', 'ao']) {
    ok(Buffer.compare(Buffer.from(a[ch]), Buffer.from(b[ch])) === 0, `${ch} 通道两次渲染不一致`);
  }
  ok(JSON.stringify(a.meta) === JSON.stringify(b.meta), 'meta 两次渲染不一致');
}
// 命令行：人物件 gb.json 记录 0.125
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'kits-'));
  const r = execFileSync(process.execPath, [path.join(ROOT, 'tools', 'voxel-render2.mjs'), '--out', dir, '--pxm', '96', '--tile', '3', '--models', 'resident-fine'], { encoding: 'utf8' });
  const gb = JSON.parse(fs.readFileSync(path.join(dir, 'resident-fine-p60-x96.gb.json'), 'utf8'));
  ok(gb.voxelMeters === 0.125, '命令行渲染人物件 voxelMeters 应为 0.125');
  ok(/resident-fine/.test(r), '命令行输出应包含 resident-fine');
  fs.rmSync(dir, { recursive: true, force: true });
}

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
