/**
 * 单位表 → 浏览器可读的 JS（桥接层）
 *   node tools/gen-units.mjs
 *
 * 为什么需要：浏览器不能同步读 JSON；而单位表必须"唯一真源"，
 * 所以由本脚本从 world.units.json 生成 demo/js/world-units.js，
 * 并在头部写入内容哈希，供单测断言"没有漂移"。
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');
const SRC = path.join(ROOT, 'world.units.json');
const DEST = path.join(ROOT, 'demo/js/world-units.js');

const raw = fs.readFileSync(SRC, 'utf8');
const json = JSON.parse(raw);
const hash = crypto.createHash('sha256').update(raw).digest('hex').slice(0, 16);

const body = `/* 自动生成，勿手改 —— 源：world.units.json (${hash})
   重新生成：node tools/gen-units.mjs
   单一真源：任何模块要读尺寸/密度/机位，只从 U.worldUnits 读。 */
window.UGC = window.UGC || {};
window.UGC.worldUnits = ${JSON.stringify(json, null, 2)};
window.UGC.worldUnitsHash = '${hash}';
`;

fs.writeFileSync(DEST, body, 'utf8');
console.log(`[units] world.units.json → demo/js/world-units.js (${hash})`);
console.log(`[units] tile=${json.world.tileMeters}m plot=${json.world.plotMeters}m(→${json.world.plotMetersPlanned}) px/m=${json.density.pixelsPerMeter} ppu=${json.density.unityPPU} pitch=${json.camera.pitchDeg}`);
