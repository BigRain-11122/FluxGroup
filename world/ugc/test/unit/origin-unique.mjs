#!/usr/bin/env node
/**
 * M43 origin 唯一 + 64m 网格重叠即错（J204）单测（L1 unit）
 * 目标位置：E:\Flux\world\ugc\test\unit\origin-unique.mjs
 *
 * 直接打引擎同一份 validate-plot.mjs 与 rules/origin.mjs，验证：
 *   - 占地矩形 / 网格格 / 重叠三件纯函数的边界（贴边不算重叠、负坐标向下取整）
 *   - J204 三型判据：同一 origin、跨格重叠、同格不同位；坏 origin 交给 S005/S006 不重复报
 *   - 引擎接线：两条坏例变红、既有 join 好例与 32×32 全网格邻接零误报
 *   - 契约：schema / 注册表既有字段零删除零收紧，新规则文件已挂到 PLUGIN_FILES
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';
import plugin, { footprintOf, cellOf, overlaps } from '../../rules/origin.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const CASES = path.join(ROOT, 'test', 'cases');

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const readCase = (rel) => JSON.parse(fs.readFileSync(path.join(CASES, rel), 'utf8'));
const clone = (v) => JSON.parse(JSON.stringify(v));

let pass = 0;
const failures = [];
function ok(cond, msg) { if (cond) pass++; else failures.push(msg); }
function eq(actual, expected, msg) {
  if (Object.is(actual, expected)) pass++;
  else failures.push(`${msg}（实际 ${String(actual)}，期望 ${String(expected)}）`);
}

const base = readCase('good/good-minimal.json');
const rule = plugin.rules.find(r => r.code === 'J204');
const at = (origin, size) => ({ origin, size: size || { w: 64, h: 64 } });

/* ── 组 1：几何纯函数 ─────────────────────────── */
const fpBase = footprintOf(base);
eq(fpBase.x, 64, '占地矩形沿用 origin.x');
eq(fpBase.z, 0, '占地矩形沿用 origin.z');
eq(fpBase.w, 64, '占地宽取 size.w');
eq(fpBase.h, 64, '占地深取 size.h');

eq(footprintOf({ origin: { x: -64, z: 32 } }).x, -64, '负坐标原样保留（不夹取）');
eq(footprintOf({ origin: { x: 0, z: 0 } }).w, 64, '缺 size 时按 64m 格兜底');

for (const [name, value] of [
  ['null', null],
  ['数组', []],
  ['字符串', 'x'],
  ['缺 origin', { size: { w: 64, h: 64 } }],
  ['origin 是字符串', { origin: 'x' }],
  ['origin 是 NaN', { origin: { x: NaN, z: 0 } }],
  ['origin 是 Infinity', { origin: { x: 0, z: Infinity } }],
  ['origin 是字符串分量', { origin: { x: '0', z: '0' } }],
]) {
  eq(footprintOf(value), null, `占地矩形对「${name}」返回 null（形状交给 S005/S006）`);
}

const a64 = { x: 0, z: 0, w: 64, h: 64 };
ok(!overlaps(a64, { x: 64, z: 0, w: 64, h: 64 }), '东侧贴边不算重叠（边契约管这条）');
ok(!overlaps(a64, { x: 0, z: 64, w: 64, h: 64 }), '南侧贴边不算重叠');
ok(!overlaps(a64, { x: 64, z: 64, w: 64, h: 64 }), '斜角相接不算重叠');
ok(overlaps(a64, { x: 32, z: 32, w: 64, h: 64 }), '压角算重叠');
ok(overlaps(a64, { x: 16, z: 16, w: 8, h: 8 }), '整块内含算重叠');
ok(overlaps(a64, { x: 0, z: 0, w: 64, h: 64 }), '同一矩形算重叠');
ok(!overlaps(null, a64), '缺矩形不算重叠');

eq(cellOf({ origin: { x: 0, z: 0 } }).cx, 0, '格号：x=0 → 0');
eq(cellOf({ origin: { x: -1, z: -64 } }).cx, -1, '格号：x=-1 向下取整到 -1');
eq(cellOf({ origin: { x: -1, z: -64 } }).cz, -1, '格号：z=-64 → -1');
eq(cellOf({ origin: { x: 63, z: 63 } }).cx, 0, '格号：x=63 仍属格 0');
eq(cellOf({ origin: { x: 64, z: 64 } }).cz, 1, '格号：z=64 → 1');
eq(cellOf({}), null, '格号对坏 origin 返回 null');

/* ── 组 2：J204 三型判据（直接打规则，不经过引擎） ── */
ok(!!rule, '规则 J204 存在于 origin 插件');
eq(rule.check(base, {}).length, 0, '无邻居时不报（requires=neighbor）');
eq(rule.check(base, { neighbor: null }).length, 0, '邻居为 null 时不报');
eq(rule.check(base, { neighbor: at({ x: 128, z: 0 }) }).length, 0, '东侧邻块（+64m）不报');
eq(rule.check(base, { neighbor: at({ x: 0, z: 0 }) }).length, 0, '西侧邻块（-64m）不报');
eq(rule.check(base, { neighbor: at({ x: 128, z: 128 }) }).length, 0, '斜角相接（origin 差 64/64）不报');

const dup = rule.check(base, { neighbor: at({ x: base.origin.x, z: base.origin.z }) });
eq(dup.length, 1, '同一 origin 只报一条 J204');
eq(dup[0].code, 'J204', '同一 origin 的码是 J204');
eq(dup[0].level, 'error', 'J204 是 error 级');
eq(dup[0].path, 'origin', 'J204 点名 origin 字段');
ok(/同一 origin/.test(dup[0].msg), '同一 origin 的消息点明「同一 origin」');

const over = rule.check(at({ x: 0, z: 0 }), { neighbor: at({ x: 32, z: 32 }) });
eq(over.length, 1, '跨格重叠报一条 J204');
ok(/重叠/.test(over[0].msg), '重叠消息点明「重叠」');

const sameCell = rule.check(at({ x: 0, z: 0 }, { w: 16, h: 16 }), { neighbor: at({ x: 16, z: 16 }, { w: 16, h: 16 }) });
eq(sameCell.length, 1, '同格不同位且不压矩形也报 J204（一格只能一块地）');
ok(/网格格/.test(sameCell[0].msg), '同格消息点明「网格格」');

eq(rule.check(base, { neighbor: at({ x: NaN, z: 0 }) }).length, 0, '邻居 origin 坏掉时不报（S006 负责）');
eq(rule.check({ origin: { x: 0, z: 0 } }, { neighbor: 'x' }).length, 0, '邻居不是对象时不抛、不报');

eq(rule.check(at({ x: 0, z: 0 }), { neighbor: at({ x: 0, z: 0 }) }).length,
  dup.length, '判定与入参顺序无关（对称）');

const before = JSON.stringify(base);
rule.check(base, { neighbor: at({ x: 0, z: 0 }) });
eq(JSON.stringify(base), before, 'J204 不改写传入地块');

/* ── 组 3：引擎接线与零误报 ───────────────────── */
const registry = loadRegistry();
const plugins = await loadPlugins();
const codesOf = (r) => r.issues.map(i => i.code);

const dupA = readCase('join/join-origin-dup-a.json');
const dupB = readCase('join/join-origin-dup-b.json');
const rDup = await validatePlot(dupA, { registry, plugins, neighbor: dupB });
eq(rDup.ok, false, '同 origin 坏例判负');
ok(codesOf(rDup).includes('J204'), '同 origin 坏例带 J204');

const ovA = readCase('join/join-origin-overlap-a.json');
const ovB = readCase('join/join-origin-overlap-b.json');
const rOv = await validatePlot(ovA, { registry, plugins, neighbor: ovB });
eq(rOv.ok, false, '重叠坏例判负');
ok(codesOf(rOv).includes('J204'), '重叠坏例带 J204');

const joinA = readCase('join/join-ok-a.json');
const joinB = readCase('join/join-ok-b.json');
const rJoin = await validatePlot(joinA, { registry, plugins, neighbor: joinB });
eq(rJoin.ok, true, '既有 join 好例仍全绿');
ok(!codesOf(rJoin).includes('J204'), '相邻地块不误报 J204');

const shifted = clone(base);
shifted.origin = { x: 128, z: 0 };
const rShift = await validatePlot(base, { registry, plugins, neighbor: shifted });
ok(!codesOf(rShift).includes('J204'), '真实地块 + 东侧邻块不误报 J204');

const negA = readCase('join/join-origin-neg-a.json');
const negB = readCase('join/join-origin-neg-b.json');
const rNeg = await validatePlot(negA, { registry, plugins, neighbor: negB });
eq(rNeg.ok, true, '负坐标相邻（-64m）地块仍全绿');
ok(!codesOf(rNeg).includes('J204'), '负坐标邻块不误报 J204');

// 32×32 世界全网格：每格与右邻 / 下邻都不该撞
let sweepBad = 0;
for (let cz = 0; cz < 32; cz++) {
  for (let cx = 0; cx < 32; cx++) {
    const me = at({ x: cx * 64, z: cz * 64 });
    if (cx + 1 < 32 && rule.check(me, { neighbor: at({ x: (cx + 1) * 64, z: cz * 64 }) }).length) sweepBad++;
    if (cz + 1 < 32 && rule.check(me, { neighbor: at({ x: cx * 64, z: (cz + 1) * 64 }) }).length) sweepBad++;
  }
}
eq(sweepBad, 0, '32×32 全网格 1984 对邻接零 J204');

let garbageThrew = false;
try { await validatePlot({}, { registry, plugins, neighbor: {} }); } catch { garbageThrew = true; }
ok(!garbageThrew, '垃圾地块 + 垃圾邻居不抛异常');

/* ── 组 4：契约 / 挂载 / 归档 ─────────────────── */
const schema = readJson('plot.schema.json');
eq(schema.properties.origin.properties.x.multipleOf, 64, 'origin.x 仍要求 64 的整数倍');
eq(schema.properties.origin.properties.z.multipleOf, 64, 'origin.z 仍要求 64 的整数倍');
eq(schema.required.join(','), 'schema,id,author,version,size,origin,edges,palette,budget,content', '必填十项未变');
eq(schema.properties.size.properties.w.const, 64, 'size.w 仍固定 64');
eq(schema.properties.palette.enum.join(','), 'warm,cool,neutral,neon,mono', 'palette 枚举未收紧');
eq(schema.definitions.contentItem.properties.kind.enum.join(','),
  'building,prop,road,surface,landmark', '内容 kind 枚举未收紧');

const registryJson = readJson('assets.registry.json');
ok(registryJson.assets.length >= 23, '资产注册表条目没有减少');
ok(registryJson.assets.some(a => a.id === 'tree-01'), '资产注册表仍有 tree-01');

const validatorSrc = fs.readFileSync(path.join(ROOT, 'validate-plot.mjs'), 'utf8');
ok(validatorSrc.includes("'origin.mjs'"), 'origin.mjs 已挂到 PLUGIN_FILES');
const allCodes = [];
for (const p of plugins) for (const r of p.rules) allCodes.push(r.code);
eq(allCodes.filter(c => c === 'J204').length, 1, 'J204 在全部插件里恰好一条（无重号）');
ok(allCodes.includes('J201'), '既有 J201 仍在（未顶掉 join 规则）');

const manifest = readJson('test/cases/manifest.json');
const dupCase = manifest.cases.find(c => c.name === 'join-origin-dup');
const ovCase = manifest.cases.find(c => c.name === 'join-origin-overlap');
ok(!!dupCase && dupCase.neighbor === 'join/join-origin-dup-b.json', 'manifest 登记同 origin 坏例（带邻居）');
ok(!!dupCase && dupCase.expect.join(',') === 'J204', '同 origin 坏例期望 J204');
ok(!!ovCase && ovCase.neighbor === 'join/join-origin-overlap-b.json', 'manifest 登记重叠坏例（带邻居）');
ok(!!ovCase && ovCase.expect.join(',') === 'J204', '重叠坏例期望 J204');
const negCase = manifest.cases.find(c => c.name === 'join-origin-neg');
ok(!!negCase && negCase.expectOk === true, 'manifest 登记负坐标好例（expectOk）');
ok(!!negCase && negCase.forbid.join(',') === 'J204', '负坐标好例禁出 J204');

const queue = fs.readFileSync(path.join(ROOT, 'work/loop/QUEUE.md'), 'utf8');
ok(queue.includes('M43'), 'QUEUE 登记 M43');
ok(queue.includes('J204'), 'QUEUE 记录 J204');
ok(queue.includes('join-origin-dup'), 'QUEUE 记录本轮新增坏例');

/* ── 汇总 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
