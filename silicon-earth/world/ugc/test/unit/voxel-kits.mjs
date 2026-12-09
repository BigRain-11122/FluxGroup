#!/usr/bin/env node
/**
 * 体素套件单测（L1 unit）
 *   - 首街 16 件 ↔ asset.prompts.json 一一对应；每件材质 ≤12 且都在调色板里
 *   - 地面件 12m×12m；人物用 0.125m 细体素、高 1.6–1.9m
 *   - 机位/密度/摘要全部从 style.json + world.units.json 派生（不写死旧的 60°/48px）
 *   - 渲染确定性：同模型两次渲染 8 通道逐字节一致；albedo 不带烘焙光
 *   - 调色板：48 颜色角色 × 4 档笔触、像素色数在风格预算内、28 材质键全覆盖
 * 输出形如 “N passed · Tools/asset_index.py failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
import { KITS, PALETTE, EMISSIVE, buildKits } from '../../tools/voxel-kits.mjs';
import { renderVoxel } from '../../tools/voxel-render2.mjs';
import {
  CAMERA, RASTER, CHANNELS, COLOR_ROLES, PIXEL_COLORS, BRUSH_LEVELS,
  MATERIAL_ROLE, PALETTE_SUMMARY, brushColor,
} from '../../tools/palette.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const STYLE = JSON.parse(fs.readFileSync(path.join(ROOT, 'style.json'), 'utf8'));
const WORLD = JSON.parse(fs.readFileSync(path.join(ROOT, 'world.units.json'), 'utf8'));
const PITCH = STYLE.camera.eulerDeg.x;
const YAW = STYLE.camera.eulerDeg.y;
const PXM = WORLD.density.pixelsPerMeter;
const DIGEST = STYLE.camera.digest;
const CHANNEL_NAMES = ['beauty', 'albedo', 'normal', 'depth', 'mask', 'material', 'emissive', 'ao'];
let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };

ok(PITCH === 55 && YAW === 25 && PXM === 96, '风格/单位表必须给出 D18 机位 55°/25°/96px/m');
ok(WORLD.camera.pitchDeg === PITCH && WORLD.camera.yawDeg === YAW, 'world.units.json 机位与 style.json 不一致');

const assets = JSON.parse(fs.readFileSync(path.join(ROOT, 'asset.prompts.json'), 'utf8')).assets.map(a => a.id);
const kits = buildKits();
ok(KITS.length === 16, `套件必须 16 件（实际 ${KITS.length}）`);
ok(new Set(KITS.map(k => k.asset)).size === 16, '套件 asset 字段不得重复');
for (const a of assets) ok(KITS.some(k => k.asset === a), `缺少资产 ${a} 的套件`);
ok(Object.keys(PALETTE).length <= 29, '调色板 ≤29 键（材质通道灰度 = 序号×9）');
ok([...EMISSIVE].every(e => e in PALETTE), '自发光材质必须在调色板里');

/* 机读调色板（style.json 派生） */
ok(CAMERA.pitchDeg === PITCH && CAMERA.yawDeg === YAW && CAMERA.digest === DIGEST, 'palette.mjs 的机位摘要与 style.json 不一致');
ok(RASTER.pxPerMeter === PXM && RASTER.albedoBakedLight === false, 'palette.mjs 密度/albedo 不带烘焙光口径错');
ok(CHANNELS.length === 8 && CHANNEL_NAMES.every(c => CHANNELS.includes(c)), 'palette.mjs 必须导出固定 8 通道');
ok(COLOR_ROLES.length >= STYLE.raster.colorRoles.min && COLOR_ROLES.length <= STYLE.raster.colorRoles.max,
  `颜色角色 ${COLOR_ROLES.length} 必须在 ${STYLE.raster.colorRoles.min}–${STYLE.raster.colorRoles.max}`);
ok(COLOR_ROLES.every(r => r.ramps.length >= 3 && r.ramps.length <= 5), '每个颜色角色必须 3–5 档笔触明度');
ok(PIXEL_COLORS.length >= STYLE.raster.pixelColors.min && PIXEL_COLORS.length <= STYLE.raster.pixelColors.max,
  `像素色数 ${PIXEL_COLORS.length} 必须在 ${STYLE.raster.pixelColors.min}–${STYLE.raster.pixelColors.max}`);
ok(PIXEL_COLORS.length === COLOR_ROLES.length * BRUSH_LEVELS.length, '像素色数应等于 角色数 × 笔触档数（无重色）');
ok(Object.keys(PALETTE).every(k => k in MATERIAL_ROLE), '每个体素材质键都必须映射到颜色角色');
ok([...EMISSIVE].every(k => brushColor(k, 0).length === 3), '自发光材质也必须能从调色板取色');

const mats = (m) => new Set(m.values());
for (const k of kits) {
  const ms = mats(k.model);
  ok(ms.size <= 12, `${k.id} 材质 ${ms.size} 种 > 12`);
  ok([...ms].every(x => x in PALETTE), `${k.id} 用了调色板外的材质`);
  const r = renderVoxel(k.model, { pitch: PITCH, yawDeg: YAW, pxm: 48, tileM: 12, voxelM: k.voxelM, anchor: k.anchor, ss: 1 });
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
  // meta 必须从风格源带出机位摘要与 8 通道（不写死旧值）
  if (k === kits[0]) {
    ok(r.meta.cameraDigest === DIGEST, `meta.cameraDigest 必须等于 style.json 的 ${DIGEST}`);
    ok(r.meta.pitchDeg === PITCH && r.meta.yawDeg === YAW && r.meta.projection === 'orthographic', 'meta 机位必须正交 / 55° / 25°');
    ok(CHANNEL_NAMES.every(c => r.meta.channels.includes(c)), 'meta 必须声明 8 通道');
    ok(r.meta.palette.roles === COLOR_ROLES.length && r.meta.palette.pixelColors === PIXEL_COLORS.length, 'meta 调色板摘要与派生调色板不一致');
  }
}
// 确定性
{
  const k = kits.find(x => x.id === 'shop-repair') || kits[0];
  const a = renderVoxel(k.model, { pitch: PITCH, yawDeg: YAW, pxm: 48, tileM: 12, voxelM: k.voxelM, anchor: k.anchor, ss: 1 });
  const b = renderVoxel(k.model, { pitch: PITCH, yawDeg: YAW, pxm: 48, tileM: 12, voxelM: k.voxelM, anchor: k.anchor, ss: 1 });
  for (const ch of CHANNEL_NAMES) {
    ok(Buffer.compare(Buffer.from(a[ch]), Buffer.from(b[ch])) === 0, `${ch} 通道两次渲染不一致`);
  }
  ok(JSON.stringify(a.meta) === JSON.stringify(b.meta), 'meta 两次渲染不一致');
}
// albedo 不带烘焙光：同一体素的平色不随俯角/朝向阴影变化，beauty 必须变
{
  const one = new Map([['0,0,0', 'stone']]);
  const colorsOf = (r, ch) => {
    const set = new Set();
    for (let i = 0; i < r.W * r.H; i++) if (r[ch][i * 4 + 3] > 127) set.add(`${r[ch][i * 4]},${r[ch][i * 4 + 1]},${r[ch][i * 4 + 2]}`);
    return [...set].sort().join('|');
  };
  const a = renderVoxel(one, { pitch: PITCH, yawDeg: YAW, pxm: 48, tileM: 6, voxelM: 0.25, anchor: 0.8, ss: 1 });
  const b = renderVoxel(one, { pitch: 35, yawDeg: YAW, pxm: 48, tileM: 6, voxelM: 0.25, anchor: 0.8, ss: 1 });
  ok(colorsOf(a, 'albedo') === colorsOf(b, 'albedo'), 'albedo 色集随俯角变化 = 混进了烘焙光/朝向明暗');
  // beauty 的面明暗随俯角改变顶面/立面占比 → 亮暗像素比例必须变
  const litRatio = (r) => {
    let top = 0, front = 0;
    for (let i = 0; i < r.W * r.H; i++) {
      if (r.albedo[i * 4 + 3] <= 127 || r.beauty[i * 4] === 0) continue;
      if (r.beauty[i * 4] / r.albedo[i * 4] > 0.95) top++; else front++;
    }
    return top / Math.max(1, top + front);
  };
  ok(Math.abs(litRatio(a) - litRatio(b)) > 0.02, 'beauty 应随俯角改变面明暗占比（否则没在预览里打光）');
}
// 命令行：人物件默认机位来自 style.json / world.units.json，gb.json 记录 0.125
{
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'kits-'));
  const r = execFileSync(process.execPath, [path.join(ROOT, 'tools', 'voxel-render2.mjs'), '--out', dir, '--tile', '3', '--models', 'resident-fine'], { encoding: 'utf8' });
  const gb = JSON.parse(fs.readFileSync(path.join(dir, `resident-fine-p${PITCH}-x${PXM}.gb.json`), 'utf8'));
  ok(gb.voxelMeters === 0.125, '命令行渲染人物件 voxelMeters 应为 0.125');
  ok(gb.cameraDigest === DIGEST && gb.pitchDeg === PITCH && gb.yawDeg === YAW && gb.pxPerMeter === PXM, '命令行默认机位/摘要必须来自 style.json 与 world.units.json');
  ok(/resident-fine/.test(r), '命令行输出应包含 resident-fine');
  fs.rmSync(dir, { recursive: true, force: true });
}

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
