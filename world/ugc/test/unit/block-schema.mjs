#!/usr/bin/env node
/**
 * 块契约测试（L1 unit）：flux.block/1 校验器
 *   - 好块通过
 *   - 缺字段 / 错单位 / 错 PPU / 掩码长度不符 / socket 越界 → 各自报对码
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validateBlock } from '../../tools/validate-block.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');

let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };
const has = (r, code) => r.errors.some(e => e.code === code);

const good = JSON.parse(fs.readFileSync(path.join(ROOT, 'assets/blocks/bld-repair-01.block.json'), 'utf8'));

/* 1. 好块 */
const r1 = validateBlock(good);
ok(r1.ok, `好块被拒：${JSON.stringify(r1.errors)}`);

/* 2. 缺字段 */
const noUnit = JSON.parse(JSON.stringify(good)); delete noUnit.unit;
ok(has(validateBlock(noUnit), 'B001'), '缺 unit 没报 B001');
ok(has(validateBlock(noUnit), 'B003'), '缺 unit 没报 B003');

/* 3. 错单位 */
const badUnit = JSON.parse(JSON.stringify(good)); badUnit.unit = 'meters';
ok(has(validateBlock(badUnit), 'B003'), '错单位没报 B003');

/* 4. 错 PPU（本仓 PPU 以 2m 格为单位，96px/m 应为 192） */
const badPpu = JSON.parse(JSON.stringify(good)); badPpu.render.ppu = 96;
ok(has(validateBlock(badPpu), 'B020'), 'PPU 写 96 没报 B020');

/* 5. 掩码长度不符 */
const badMask = JSON.parse(JSON.stringify(good));
badMask.occupancy.bits = badMask.occupancy.bits.slice(0, 4);
ok(has(validateBlock(badMask), 'B011'), '掩码长度错没报 B011');

/* 6. footprint 与掩码不一致 */
const badFp = JSON.parse(JSON.stringify(good));
badFp.footprint.cells = [99, 99];
ok(has(validateBlock(badFp), 'B013'), 'footprint 与掩码不一致没报 B013');

/* 7. socket 越界 */
const badSock = JSON.parse(JSON.stringify(good));
badSock.sockets = [{ type: 'door', edge: 'S', offsetCells: 6, widthCells: 9 }];
ok(has(validateBlock(badSock), 'B018'), 'socket 越界没报 B018');

/* 8. 非法 socket 类型 */
const badType = JSON.parse(JSON.stringify(good));
badType.sockets = [{ type: 'teleport', edge: 'N', offsetCells: 0, widthCells: 1 }];
ok(has(validateBlock(badType), 'B015'), 'socket 类型非法没报 B015');

/* 9. 体素档位写错 */
const badVox = JSON.parse(JSON.stringify(good));
badVox.voxel.structure = 0.3;
ok(has(validateBlock(badVox), 'B008'), '体素档位错没报 B008');

/* 10. 掩码 cellM 只允许 0.25 / 0.5 */
ok([0.25, 0.5].includes(good.occupancy.cellM), '占位掩码 cellM 必须是 0.25 或 0.5');

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
