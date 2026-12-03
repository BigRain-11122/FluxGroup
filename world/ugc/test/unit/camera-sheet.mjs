#!/usr/bin/env node
/**
 * M38 相机俯角对照图单测（L1 unit）
 *
 * 覆盖：
 *  1. 对照口径：同一批模型、同一 yaw、只改 pitch；两张 sheet 尺寸/列数/件序一致，像素不同
 *  2. 落盘与存在性：sheet-56.png / sheet-40.png 真在盘上、PNG 头与 IHDR 正确、
 *     sha256 与 manifest 一致、重跑幂等（内容不变不重写）
 *  3. 接线与决策：出图器消费 voxel-models / voxel-render、图集渲染器共用同一套渲染件、
 *     PROCESS-LEDGER 有一行 56°/40° 决策；注册表与地块 schema 零改动
 *
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 * 注意：第 2 组会写出两张交付图（M38 的验收物就是这两张图），其余只读。
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { MODELS, buildAll } from '../../tools/voxel-models.mjs';
import {
  PITCHES, DEFAULT_DIR, DEFAULT_CELL, DEFAULT_YAW,
  sheetOf, sheetsOf, writeSheets, verifySheets, inkOf, sha256,
} from '../../tools/camera-sheet.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');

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
function deepEq(actual, expected, msg) {
  const a = JSON.stringify(actual), b = JSON.stringify(expected);
  if (a === b) pass++;
  else failures.push(`${msg}（实际 ${a}，期望 ${b}）`);
}
function readJson(file) {
  return JSON.parse(fs.readFileSync(path.join(ROOT, file), 'utf8'));
}
function readText(file) {
  return fs.readFileSync(path.join(ROOT, file), 'utf8');
}
const pxHash = (sheet) => crypto.createHash('sha256')
  .update(Buffer.from(sheet.px.buffer, sheet.px.byteOffset, sheet.px.byteLength))
  .digest('hex');
const digestOf = (file) => (fs.existsSync(file) ? sha256(fs.readFileSync(file)) : '');

const REGISTRY = readJson('assets.registry.json');
const SCHEMA = readJson('plot.schema.json');
const BASELINE = readJson('test/contract-baseline.json');
const BUILT = buildAll();

/* ── 组 1：对照口径（同批模型、只改 pitch） ─────── */
deepEq(PITCHES, [56, 40], '对照俯角为 56° / 40°');
eq(DEFAULT_YAW, -12, '默认 yaw -12°');
eq(DEFAULT_CELL, 256, '默认单格 256');
eq(DEFAULT_DIR, 'assets/voxel/camera', '默认落盘目录 assets/voxel/camera');

const CELL = 96;                      // 组 1 用小格，只验口径，不占内存
const s56 = sheetOf(BUILT, { pitch: 56, cell: CELL });
const s40 = sheetOf(BUILT, { pitch: 40, cell: CELL });

eq(s56.schema, 'flux.camera-sheet/1', 'sheet schema');
eq(s56.pitch, 56, '56° sheet 记下 pitch');
eq(s40.pitch, 40, '40° sheet 记下 pitch');
eq(s56.cols, 4, '8 件排 4 列');
eq(s56.rows, 2, '8 件排 2 行');
eq(s56.width, 4 * CELL, '56° sheet 宽 = 4 × 单格');
eq(s56.height, 2 * CELL, '56° sheet 高 = 2 × 单格');
eq(s40.width, s56.width, '两张 sheet 同宽');
eq(s40.height, s56.height, '两张 sheet 同高');
eq(s40.cols, s56.cols, '两张 sheet 列数相同');
eq(s40.yaw, s56.yaw, '两张 sheet yaw 相同');

const modelIds = MODELS.map(m => m.id);
deepEq(s56.cells.map(c => c.id), modelIds, '56° sheet 件序 = 体素表件序');
deepEq(s40.cells.map(c => c.id), s56.cells.map(c => c.id), '两张 sheet 同一批模型同一顺序');
eq(new Set(s56.cells.map(c => c.id)).size, modelIds.length, '单张 sheet 内模型不重复');
ok(s56.ink > 0, '56° sheet 有可见像素');
ok(s40.ink > 0, '40° sheet 有可见像素');
eq(s56.ink, inkOf(s56.px), '56° 墨量与像素统计一致');
ok(pxHash(s56) !== pxHash(s40), '两种俯角渲染结果不同（不是同一张图）');
ok(s56.ink !== s40.ink, '两种俯角占用像素数不同（俯角真的生效）');

const again = sheetOf(BUILT, { pitch: 56, cell: CELL });
eq(pxHash(again), pxHash(s56), '同参数两次渲染逐字节一致（确定性）');

const both = sheetsOf(BUILT, { cell: CELL });
eq(both.length, 2, 'sheetsOf 一次出两张');
deepEq(both.map(s => s.pitch), [56, 40], 'sheetsOf 顺序为 56 → 40');
ok(both[0].cells.length === both[1].cells.length, '两张 sheet 件数相同');

/* ── 组 2：落盘与存在性（M38 交付物） ───────────── */
const OUT = path.join(ROOT, DEFAULT_DIR);
const first = writeSheets(OUT);
eq(first.sheets.length, 2, 'writeSheets 落两张图');

const f56 = path.join(OUT, 'sheet-56.png');
const f40 = path.join(OUT, 'sheet-40.png');
ok(fs.existsSync(f56), 'sheet-56.png 存在');
ok(fs.existsSync(f40), 'sheet-40.png 存在');
ok(fs.existsSync(path.join(OUT, 'camera-sheets.json')), 'camera-sheets.json 存在');

const verify = verifySheets(OUT);
eq(verify.ok, true, '两张图回读自检通过' + (verify.issues.length ? '（' + verify.issues.join('；') + '）' : ''));
eq(verify.issues.length, 0, '回读零问题');
ok(verify.manifest !== null, '回读拿到 manifest');

const MAN = verify.manifest || { sheets: [], decided: {} };
eq(MAN.schema, 'flux.camera-sheets/1', 'manifest schema');
eq(MAN.cell, DEFAULT_CELL, 'manifest 单格 = 默认 256');
eq(MAN.cols, 4, 'manifest 列数 4');
eq(MAN.rows, 2, 'manifest 行数 2');
eq(MAN.yaw, DEFAULT_YAW, 'manifest yaw = -12');
deepEq(MAN.models, modelIds, 'manifest 记同一批 8 件模型');
eq((MAN.decided || {}).main, 56, '决策主视角 56°');
eq((MAN.decided || {}).near, 40, '决策近档 40°');

const SHEETS = MAN.sheets || [];
for (const s of SHEETS) {
  const full = path.join(OUT, s.file);
  if (!fs.existsSync(full)) { ok(false, s.file + ' 存在'); continue; }
  const buf = fs.readFileSync(full);
  ok(buf.length > 1000, s.file + ' 不是空壳文件');
  ok(buf[0] === 0x89 && buf[1] === 0x50 && buf[2] === 0x4E && buf[3] === 0x47, s.file + ' PNG 魔数正确');
  eq(buf.readUInt32BE(16), s.width, s.file + ' IHDR 宽与 manifest 一致');
  eq(buf.readUInt32BE(20), s.height, s.file + ' IHDR 高与 manifest 一致');
  eq(sha256(buf), s.sha256, s.file + ' sha256 与 manifest 一致');
  ok(s.ink > 0, s.file + ' 墨量 > 0');
  eq(s.width, DEFAULT_CELL * 4, s.file + ' 宽 = 单格 × 4');
  eq(s.height, DEFAULT_CELL * 2, s.file + ' 高 = 单格 × 2');
}
deepEq(SHEETS.map(s => s.pitch), [56, 40], '落盘的两张图俯角为 56 / 40');
const h56 = digestOf(f56), h40 = digestOf(f40);
ok(h56 !== '' && h40 !== '' && h56 !== h40, '盘上两张图内容不同');

const second = writeSheets(OUT);
eq(second.sheets.every(s => s.rewritten === false), true, '重跑幂等（内容不变不重写）');
eq(digestOf(f56), first.sheets[0].sha256, '重跑后 56° 图字节未变');
eq(digestOf(f40), first.sheets[1].sha256, '重跑后 40° 图字节未变');

const missing = verifySheets(path.join(ROOT, 'tmp', 'camera-sheet-not-exist-' + Date.now()));
eq(missing.ok, false, '缺目录时回读判红');
ok(missing.issues.length > 0, '缺目录时给出问题清单');

/* ── 组 3：接线 / 决策 / 契约 ───────────────────── */
const CAM = readText('tools/camera-sheet.mjs');
ok(CAM.includes("from './voxel-models.mjs'"), '出图器 import 体素表（不自带几何）');
ok(CAM.includes("from './voxel-render.mjs'"), '出图器 import 共用渲染件');
ok(CAM.includes('PITCHES = [56, 40]'), '出图器俯角表 = 56 / 40');
ok(CAM.includes("DEFAULT_DIR = 'assets/voxel/camera'"), '出图器默认落 assets/voxel/camera');
ok(CAM.includes('verifySheets'), '出图器带回读自检');
ok(CAM.includes('inkOf'), '出图器统计墨量供对照判读');
ok(!/function drawModel\b/.test(CAM), '出图器不自带投影实现');

const RV = readText('tools/render-voxel.mjs');
ok(RV.includes("from './voxel-render.mjs'"), '图集渲染器改用共用渲染件（与对照图同源）');
ok(RV.includes('0.94'), '图集渲染器取景仍压 94% 高度线');
ok(RV.includes("from './voxel-models.mjs'"), '图集渲染器仍从体素表取几何');

const VR = readText('tools/voxel-render.mjs');
ok(VR.includes('export function drawModel'), '渲染件导出 drawModel');
ok(VR.includes('export function encodePNG'), '渲染件导出 encodePNG');
ok(VR.includes('pitch'), '渲染件的 pitch 由调用方传入');
ok(!/node:fs/.test(VR), '渲染件不落盘（纯函数）');

const LEDGER = readText('work/loop/PROCESS-LEDGER.md');
ok(/R46/.test(LEDGER), 'PROCESS-LEDGER 有 R46 行');
ok(/R46[^\n]*M38/.test(LEDGER), 'R46 行挂在 M38 上');
ok(/R46[^\n]*56[^\n]*40/.test(LEDGER), 'R46 行记下 56° 与 40° 的对照结论');
ok(/保留/.test(LEDGER.split('\n').find(l => /R46/.test(l)) || ''), 'R46 行的结论列有「保留/回退」');

const QUEUE = readText('work/loop/QUEUE.md');
ok(/M38/.test(QUEUE), 'QUEUE 登记 M38');
ok(/M38[^\n]*相机对照/.test(QUEUE), 'QUEUE 的 M38 行写明相机对照图');

eq(SCHEMA.$id, 'https://flux.world/schemas/flux.plot/1', 'plot schema $id 未变');
eq(SCHEMA.additionalProperties, false, 'plot schema 仍拒绝未知字段');
eq((SCHEMA.required || []).length, 10, 'plot schema 必填项仍为 10');
ok(!JSON.stringify(SCHEMA).includes('camera'), '相机参数未混入 plot schema');

const ids = new Set(REGISTRY.assets.map(a => a.id));
const lost = (BASELINE.assetIds || []).filter(id => !ids.has(id));
eq(lost.length, 0, '资产注册表 id 一个未删');
eq(REGISTRY.assets.filter(a => a.camera).length, 0, '注册表未混入相机字段');
for (const a of REGISTRY.assets) {
  for (const k of ['id', 'name', 'kind', 'tiles', 'tris', 'license', 'source']) {
    ok(Object.prototype.hasOwnProperty.call(a, k), a.id + ' 保留字段 ' + k);
  }
}

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
