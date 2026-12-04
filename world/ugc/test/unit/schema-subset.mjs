#!/usr/bin/env node
/**
 * M42 schema 子集校验单测（L1 unit）
 * 目标位置：E:\Flux\world\ugc\test\unit\schema-subset.mjs
 *
 * 直接打引擎同一份 validate-plot.mjs，验证：
 *   - 只认 required / additionalProperties / enum / maximum 四个关键字，且四面各自报对码
 *   - 子集走 $ref（edgeList / contentItem）与 additionalProperties-as-schema（rooms）
 *   - 机检顺序 = schema 前置 → 规则插件；schema:null 可显式跳过
 *   - 全部好例零 schema 问题（schema 不许把合法地块判红）
 *   - 校验器对垃圾输入不抛、不改写入参、同输入同输出
 *   - 新码 S100..S103 不与既有规则码冲突；schema / 注册表既有枚举一条未收紧
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validatePlot, validateSchema, loadSchema, loadRegistry, loadPlugins } from '../../validate-plot.mjs';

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

const codesOf = (issues) => issues.map(i => i.code);
const hasCode = (issues, code) => issues.some(i => i.code === code);
const pathsOf = (issues, code) => issues.filter(i => i.code === code).map(i => i.path);

const schema = loadSchema();
const base = readCase('good/good-minimal.json');

/* ── 组 1：schema 文件与加载面 ──────────────────── */
eq(schema.$id, 'https://flux.world/schemas/flux.plot/1', 'schema $id 不变');
eq(schema.type, 'object', 'schema 根是对象');
eq(schema.additionalProperties, false, 'schema 根拒绝未知字段');
eq(schema.required.join(','), 'schema,id,author,version,size,origin,edges,palette,budget,content', '必填十项不变');
ok(!!schema.definitions.edgeList && !!schema.definitions.contentItem, 'definitions 有边与内容项');
eq(Object.keys(schema.properties).length, 17, '根字段 17 个（含可选；2026-12-03 新增 zone）');
eq(validateSchema(base, schema).length, 0, '好样本零 schema 问题');

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ugc-schema-'));
let missingThrew = false;
try { loadSchema(path.join(tmp, 'nope.json')); } catch { missingThrew = true; }
ok(missingThrew, 'schema 缺文件时 fail-closed');

const badSchemaFile = path.join(tmp, 'bad.json');
fs.writeFileSync(badSchemaFile, JSON.stringify({ type: 'array' }), 'utf8');
let shapeThrew = false;
try { loadSchema(badSchemaFile); } catch { shapeThrew = true; }
ok(shapeThrew, 'schema 结构不合理时 fail-closed');

const bomFile = path.join(tmp, 'bom.json');
fs.writeFileSync(bomFile, '\uFEFF' + JSON.stringify(schema), 'utf8');
let bomOk = true;
try { loadSchema(bomFile); } catch { bomOk = false; }
ok(bomOk, '带 BOM 的 schema 可加载');
fs.rmSync(tmp, { recursive: true, force: true });

/* ── 组 2：required ────────────────────────────── */
const noPalette = clone(base); delete noPalette.palette;
const rNoPalette = validateSchema(noPalette, schema);
ok(hasCode(rNoPalette, 'S100'), '缺 palette 报 S100');
ok(pathsOf(rNoPalette, 'S100').includes('palette'), 'S100 点名 palette');

const noName = clone(base); delete noName.author.name;
ok(pathsOf(validateSchema(noName, schema), 'S100').includes('author.name'),
  'S100 点名 author.name（规则层拦不住的必填项）');

const noItems = clone(base);
noItems.rooms = { 'r-main': { size: { w: 8, h: 8 } } };
ok(pathsOf(validateSchema(noItems, schema), 'S100').includes('rooms.r-main.items'),
  '房间缺 items 报 S100（additionalProperties 对象形态）');

/* ── 组 3：additionalProperties ────────────────── */
const extraRoot = clone(base); extraRoot.unknownRoot = 1;
ok(pathsOf(validateSchema(extraRoot, schema), 'S101').includes('unknownRoot'), '根未知字段报 S101');

const extraItem = clone(base); extraItem.content[0].label = 'x';
ok(pathsOf(validateSchema(extraItem, schema), 'S101').includes('content[0].label'),
  '内容项未知字段报 S101（$ref 走入 contentItem）');

const extraRoom = clone(base);
extraRoom.rooms = { 'r-main': { size: { w: 8, h: 8 }, items: [], name: '主室' } };
ok(pathsOf(validateSchema(extraRoom, schema), 'S101').includes('rooms.r-main.name'), '房间未知字段报 S101');

const openExt = clone(base); openExt.extensions = { anything: { deep: true } };
eq(validateSchema(openExt, schema).length, 0, 'extensions 是开放扩展位，不报 S101');

/* ── 组 4：enum ───────────────────────────────── */
const badPalette = clone(base); badPalette.palette = 'red';
ok(pathsOf(validateSchema(badPalette, schema), 'S102').includes('palette'), 'palette 越界报 S102');

const badKind = clone(base); badKind.content[0].kind = 'vehicle';
ok(pathsOf(validateSchema(badKind, schema), 'S102').includes('content[0].kind'), '内容 kind 越界报 S102');

const badTerrain = clone(base); badTerrain.terrain = { type: 'lava', elevation: 0 };
ok(pathsOf(validateSchema(badTerrain, schema), 'S102').includes('terrain.type'), 'terrain.type 越界报 S102');

const badEdge = clone(base);
badEdge.edges.n = [{ kind: 'fence', offset: 32, width: 8 }];
ok(pathsOf(validateSchema(badEdge, schema), 'S102').includes('edges.n[0].kind'), '边 kind 越界报 S102');

/* ── 组 5：maximum ────────────────────────────── */
const overTris = clone(base); overTris.budget.tris = 30001;
ok(pathsOf(validateSchema(overTris, schema), 'S103').includes('budget.tris'), 'budget.tris 超上限报 S103');
const atTris = clone(base); atTris.budget.tris = 30000;
ok(!hasCode(validateSchema(atTris, schema), 'S103'), 'budget.tris 恰好 30000 不报');

const overDraws = clone(base); overDraws.budget.draws = 13;
ok(pathsOf(validateSchema(overDraws, schema), 'S103').includes('budget.draws'), 'budget.draws 超上限报 S103');

const highTerrain = clone(base); highTerrain.terrain = { type: 'flat', elevation: 33 };
ok(pathsOf(validateSchema(highTerrain, schema), 'S103').includes('terrain.elevation'), '地形高度超上限报 S103');

const lowTerrain = clone(base); lowTerrain.terrain = { type: 'flat', elevation: -9 };
ok(!hasCode(validateSchema(lowTerrain, schema), 'S103'), '子集不含 minimum：不会被误报成 maximum');

const overOffset = clone(base); overOffset.edges.e = [{ kind: 'road', offset: 65, width: 8 }];
ok(pathsOf(validateSchema(overOffset, schema), 'S103').includes('edges.e[0].offset'), '边 offset 超上限报 S103');

const overTiles = clone(base); overTiles.content[0].tiles = [9, 1];
ok(pathsOf(validateSchema(overTiles, schema), 'S103').includes('content[0].tiles[0]'), '占格超上限报 S103');

const overPx = clone(base); overPx.render.pxPerMeter = 33;
ok(pathsOf(validateSchema(overPx, schema), 'S103').includes('render.pxPerMeter'), 'render.pxPerMeter 超上限报 S103');

/* ── 组 6：机检接线与顺序 ───────────────────────── */
const registry = loadRegistry();
const plugins = await loadPlugins();

const req = readCase('bad/bad-schema-required.json');
const rReq = await validatePlot(req, { registry, plugins });
eq(rReq.ok, false, '缺必填地块判负');
ok(hasCode(rReq.issues, 'S100'), '引擎带上 S100');
eq(rReq.issues[0].code, 'S100', 'schema 问题排在规则问题之前');
ok(pathsOf(rReq.issues, 'S100').includes('author.name'), '引擎 S100 点名 author.name');

const extra = readCase('bad/bad-schema-extra.json');
const rExtra = await validatePlot(extra, { registry, plugins });
eq(rExtra.ok, false, '未知根字段判负');
ok(hasCode(rExtra.issues, 'S101'), '引擎带上 S101');

const en = readCase('bad/bad-schema-enum.json');
const rEn = await validatePlot(en, { registry, plugins });
eq(rEn.ok, false, '枚举越界判负');
ok(hasCode(rEn.issues, 'S102'), '引擎带上 S102');

const mx = readCase('bad/bad-schema-max.json');
const rMx = await validatePlot(mx, { registry, plugins });
eq(rMx.ok, false, '超上限判负');
ok(hasCode(rMx.issues, 'S103'), '引擎带上 S103');
eq(rMx.issues[0].code, 'S103', '超上限也排在规则问题之前');

const skipMx = await validatePlot(mx, { registry, plugins, schema: null });
ok(!hasCode(skipMx.issues, 'S103'), 'schema:null 可显式跳过前置');
ok(hasCode(skipMx.issues, 'C112'), '跳过前置后规则照跑（C112 仍出）');

// 既有坏例不许被前置校验打乱：规则码必须还在
const badPaletteCase = readCase('bad/bad-palette.json');
const rBadPalette = await validatePlot(badPaletteCase, { registry, plugins });
ok(hasCode(rBadPalette.issues, 'S007'), '既有规则码 S007 仍出');
ok(hasCode(rBadPalette.issues, 'S102'), '同一份坏例也能被 schema 前置抓到');
const badBudgetCase = readCase('bad/bad-budget.json');
const rBadBudget = await validatePlot(badBudgetCase, { registry, plugins });
ok(hasCode(rBadBudget.issues, 'C104'), '既有规则码 C104 仍出');
ok(hasCode(rBadBudget.issues, 'S103'), '同一份坏例也能被 schema 上限抓到');

/* ── 组 7：全部好例零 schema 问题 ───────────────── */
const manifest = readJson('test/cases/manifest.json');
let goodCount = 0;
for (const c of manifest.cases) {
  if (c.expectOk !== true) continue;
  const plot = readCase(c.file);
  const issues = validateSchema(plot, schema);
  ok(issues.length === 0,
    `${c.name} 好例零 schema 问题（${issues.map(i => i.code + '@' + i.path).join(',')}）`);
  goodCount++;
}
ok(goodCount >= 9, '好例覆盖不少于九条（含 demo-export）');

/* ── 组 8：健壮 / 纯函数 / 确定性 ───────────────── */
for (const [name, value] of [['null', null], ['数组', []], ['字符串', 'x'], ['content 为字符串', { content: 'abc' }]]) {
  let threw = null;
  try { validateSchema(value, schema); } catch (e) { threw = e; }
  ok(!threw, `schema 校验对「${name}」不抛异常`);
}

const before = JSON.stringify(base);
await validatePlot(base, { registry, plugins });
eq(JSON.stringify(base), before, '机检不改写传入地块');

const a1 = await validatePlot(mx, { registry, plugins });
const a2 = await validatePlot(mx, { registry, plugins });
eq(codesOf(a1.issues).join(','), codesOf(a2.issues).join(','), '同输入两次机检问题序列一致');

/* ── 组 9：契约 / 未来兼容 ─────────────────────── */
const ruleCodes = [];
for (const plugin of plugins) for (const rule of plugin.rules) ruleCodes.push(rule.code);
ok(ruleCodes.every(code => !/^S1\d\d$/.test(code)), '新码 S1xx 不与既有规则码冲突');

eq(schema.properties.palette.enum.join(','), 'warm,cool,neutral,neon,mono', 'palette 枚举未被收紧');
eq(schema.definitions.contentItem.properties.kind.enum.join(','), 'building,prop,road,surface,landmark', '内容 kind 枚举未被收紧');
eq(schema.definitions.edgeList.items.properties.kind.enum.join(','), 'road,wall,open,water', '边 kind 枚举未被收紧');
eq(schema.definitions.edgeList.items.required.join(','), 'kind', '边必填项未被收紧');
eq(schema.definitions.contentItem.additionalProperties, false, '内容项仍拒绝未知字段');

const registryJson = readJson('assets.registry.json');
ok(registryJson.assets.length >= 23, '资产注册表条目没有减少');
ok(registryJson.assets.some(a => a.id === 'tree-01'), '资产注册表仍有 tree-01');

const queue = fs.readFileSync(path.join(ROOT, 'work/loop/QUEUE.md'), 'utf8');
ok(queue.includes('M42'), 'QUEUE 登记 M42');
ok(queue.includes('schema 子集校验'), 'QUEUE 记录 schema 子集校验');
ok(queue.includes('bad-schema-required'), 'QUEUE 记录本轮新增坏例');

/* ── 汇总 ─────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
