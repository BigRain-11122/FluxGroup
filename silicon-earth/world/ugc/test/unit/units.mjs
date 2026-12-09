#!/usr/bin/env node
/**
 * 单位表一致性测试（L1 unit）
 *   - world-units.js 必须由 world.units.json 生成，且内容一致（防漂移）
 *   - core.js 必须从 U.worldUnits 读机位/尺寸，不得写死
 *   - 关键口径锁死：96px/m、PPU 96（1 单位=1 米）、tile 12m、正交 / 俯角 55° / yaw 25° / 半高 13m / 距离 44m
 */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const read = (p) => fs.readFileSync(path.join(ROOT, p), 'utf8');

let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };

/* 1. world-units.js 由 JSON 生成，内容一致 */
const json = JSON.parse(read('world.units.json'));
const sandbox = { window: {} };
vm.createContext(sandbox);
vm.runInContext(read('demo/js/world-units.js'), sandbox);
const U = sandbox.window.UGC;
ok(!!U.worldUnits, 'world-units.js 没有导出 worldUnits');
ok(JSON.stringify(U.worldUnits) === JSON.stringify(json), 'world-units.js 与 world.units.json 漂移了（跑 node tools/gen-units.mjs）');
ok(/^[0-9a-f]{16}$/.test(U.worldUnitsHash || ''), 'worldUnitsHash 缺失或格式不对');

/* 2. 口径锁死 */
ok(json.density.pixelsPerMeter === 96, '源密度必须 96px/m');
ok(json.density.unityPPU === 96, 'PPU 必须 96（1 单位 = 1 米）');
ok(json.world.tileMeters === 12, 'tile 必须 12m');
ok(json.camera.pitchDeg === 55 && json.camera.yawDeg === 25 && json.camera.projection === 'orthographic', '机位必须 正交/55/25（2026-12-04 CEO 最终拍板）');
ok(json.camera.orthoSizeM === 13, '正交半高必须 13 米');
ok(json.camera.cameraDistanceM === 44, '相机距跟随点必须 44 米');
ok(json.camera.fovDeg == null, 'camera.fovDeg 必须为空：正交口径下 fov 不是资产口径');
ok(json.camera.preview && json.camera.preview.projection === 'perspective' && json.camera.preview.fovDeg === 30 && /预览/.test(json.camera.preview.note), '透视只作编辑器预览选项，必须放在 camera.preview 并注明');
ok(json.zoom.levels.some(l => l.default && l.pxPerMeter === 48), '默认档必须 48px/m');
ok(json.zoom.levels.every(l => l.pxPerMeter <= json.density.pixelsPerMeter), '有缩放档位超过源密度（会放大变糊）');

/* 3. core.js 不得写死机位/尺寸 */
const core = read('demo/js/core.js');
ok(/U\.worldUnits/.test(core), 'core.js 没读 U.worldUnits');
ok(/pitchDeg|fovDeg/.test(core), 'core.js 没从单位表取机位');
ok(!/pitch:\s*56\s*,/.test(core), 'core.js 里仍写死 pitch 56');

/* 4. index.html 先加载单位表再加载 core.js */
const html = read('demo/index.html');
const iUnits = html.indexOf('js/world-units.js');
const iCore = html.indexOf('js/core.js');
ok(iUnits > 0 && iCore > 0 && iUnits < iCore, 'index.html 里 world-units.js 必须排在 core.js 之前');

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
