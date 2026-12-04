#!/usr/bin/env node
/**
 * M8-2 门 / 传送门单测（L1 unit）
 * 直接加载演示层同一份 plot-portal.js，并对照引擎 C116 / C119 / C124：
 *   - 地址分型：他地小屋 / 他地 / 世界 URI / 非法
 *   - 校验：普通门回所属地块、传送门可跨地块/世界、禁自指
 *   - 入口渲染数据：墙侧、标签、配色、统计
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';
import {
  DOOR_KINDS, PLOT_ADDR_PATTERN, WORLD_URI_PATTERN
} from '../../rules/constants.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const ROOT = path.join(__dirname, '..', '..');
const P = require(path.join(ROOT, 'demo', 'js', 'plot-portal.js'));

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

function hasCode(list, code, msg) {
  ok(Array.isArray(list) && list.some(x => x.code === code), msg);
}

const OWN = 'city-01/p-0606';

/* ── 组 1：地址分型 ─────────────────────────────── */
eq(P.MAX_TO, 200, '地址上限 200');
eq(P.DOOR_KINDS.join(','), 'door,portal', '门类型枚举与 schema 一致');

const t1 = P.parse('city-01/p-0605#r-main');
eq(t1.ok, true, '他地小屋地址可解析');
eq(t1.kind, 'plot', '他地小屋是地块地址');
eq(t1.plotId, 'city-01/p-0605', '他地小屋 plotId');
eq(t1.roomId, 'r-main', '他地小屋 roomId');

const t2 = P.parse('city-01/p-0605');
eq(t2.ok, true, '地块入口地址可解析');
eq(t2.roomId, null, '地块入口没有房间');

const t3 = P.parse('  Flux://World/Portal  ');
eq(t3.ok, true, '世界 URI 可解析（去空白）');
eq(t3.kind, 'world', '世界 URI 分型');
eq(t3.scheme, 'flux', '世界 URI scheme 小写');
eq(t3.world, 'World/Portal', '世界 URI 路径');

for (const bad of ['', '   ', 'city-01/p-060', 'city-01/p-0605#R-Main',
  'city-01/p-0605#', 'not a target', 'flux://', 'city-01/p-0605#r_main']) {
  eq(P.parse(bad).ok, false, `非法地址拒绝：${bad || '(空)'}`);
}
eq(P.parse('x'.repeat(201)).reason, 'too-long', '超长地址报 too-long');

eq(P.relation(t1, OWN), 'other', '他地关系');
eq(P.relation('city-01/p-0606#r-main', OWN), 'self', '同地块关系');
eq(P.relation(t3, OWN), 'world', '世界关系');
eq(P.relation('bad', OWN), 'invalid', '非法关系');

eq(P.classify({ kind: 'portal', to: t1.raw }, OWN), 'portal-plot', '传送门 → 他地');
eq(P.classify({ kind: 'portal', to: t3.raw }, OWN), 'portal-world', '传送门 → 世界');
eq(P.classify({ kind: 'portal', to: OWN + '#r-main' }, OWN), 'portal-self', '传送门 → 本域');
eq(P.classify({ kind: 'door', to: OWN + '#r-main' }, OWN), 'door', '普通门分类');
eq(P.classify({ kind: 'portal', to: 'bad' }, OWN), 'invalid', '非法传送门分类');

eq(P.label(t1, OWN), '他地 · p-0605#r-main', '他地标签');
eq(P.label(t3, OWN), '世界 · flux://World/Portal', '世界标签');
eq(P.label(OWN + '#r-main', OWN), '本域 · p-0606#r-main', '本域标签');
eq(P.label('bad', OWN), '地址非法', '非法标签');

eq(P.tone({ kind: 'portal', to: t1.raw }, OWN).color, '#7fd8ff', '他地入口蓝色');
eq(P.tone({ kind: 'portal', to: t3.raw }, OWN).color, '#b48cff', '世界入口紫色');
eq(P.tone({ kind: 'portal', to: OWN + '#r-main' }, OWN).color, '#efcf3f', '本域入口黄色');
eq(P.tone({ kind: 'door', to: OWN + '#r-main' }, OWN).color, '#4fe3dc', '普通门青色');
eq(P.tone({ kind: 'portal', to: 'bad' }, OWN).color, '#ef6f76', '非法入口红色');

/* ── 组 2：校验 ─────────────────────────────────── */
const doorOk = P.validateDoor({ id: 'd1', kind: 'door', to: OWN + '#r-main', pos: [0, 0, 4] }, { plotId: OWN, roomId: 'r-main' });
eq(doorOk.length, 0, '回所属地块的普通门零问题');

hasCode(P.validateDoor({ id: 'd1', kind: 'door', to: 'city-01/p-0605#r-main', pos: [0, 0, 4] }, { plotId: OWN, roomId: 'r-main' }), 'C119', '普通门指向他地 → C119');
hasCode(P.validateDoor({ id: 'd1', kind: 'door', to: OWN, pos: [0, 0, 4] }, { plotId: OWN, roomId: 'r-main' }), 'C119', '普通门缺房间 → C119');
hasCode(P.validateDoor({ id: 'd1', kind: 'door', to: 'bad', pos: [0, 0, 4] }, { plotId: OWN, roomId: 'r-main' }), 'C116', '普通门地址非法 → C116');

eq(P.validateDoor({ id: 'p1', kind: 'portal', to: t1.raw, pos: [4, 0, 0] }, { plotId: OWN, roomId: 'r-main' }).length, 0, '传送门 → 他地小屋合法');
eq(P.validateDoor({ id: 'p1', kind: 'portal', to: t2.raw, pos: [4, 0, 0] }, { plotId: OWN, roomId: 'r-main' }).length, 0, '传送门 → 他地合法');
eq(P.validateDoor({ id: 'p1', kind: 'portal', to: t3.raw, pos: [4, 0, 0] }, { plotId: OWN, roomId: 'r-main' }).length, 0, '传送门 → 世界合法');
hasCode(P.validateDoor({ id: 'p1', kind: 'portal', to: OWN + '#r-main', pos: [4, 0, 0] }, { plotId: OWN, roomId: 'r-main' }), 'C124', '传送门自指 → C124');
eq(P.validateDoor({ id: 'p1', kind: 'portal', to: OWN + '#r-other', pos: [4, 0, 0] }, { plotId: OWN, roomId: 'r-main' }).length, 0, '传送门 → 本域他屋合法');
hasCode(P.validateDoor({ id: 'p1', kind: 'portal', to: 'bad', pos: [4, 0, 0] }, { plotId: OWN, roomId: 'r-main' }), 'C116', '传送门地址非法 → C116');
hasCode(P.validateDoor({ id: 'p1', kind: 'gate', to: t3.raw, pos: [4, 0, 0] }, { plotId: OWN, roomId: 'r-main' }), 'C116', '门 kind 非法 → C116');
hasCode(P.validateDoor({ id: 'p1', kind: 'portal', to: t3.raw, pos: [4, 0] }, { plotId: OWN, roomId: 'r-main' }), 'C116', '门 pos 形状非法 → C116');
hasCode(P.validateDoor(null, { plotId: OWN, roomId: 'r-main' }), 'C116', '门不是对象 → C116');

const plotDup = {
  id: OWN,
  rooms: {
    'r-main': {
      size: { w: 8, h: 8 },
      items: [],
      doors: [
        { id: 'd1', kind: 'door', to: OWN + '#r-main', pos: [0, 0, 4] },
        { id: 'd1', kind: 'portal', to: 'flux://world/portal', pos: [4, 0, 0] }
      ]
    }
  }
};
hasCode(P.validateRoom(plotDup, 'r-main'), 'C116', '同房间门 id 重复 → C116');
hasCode(P.validateRoom({
  id: OWN,
  rooms: { 'r-main': { size: { w: 8, h: 8 }, items: [], doors: [{ id: 'd1', kind: 'door', to: OWN + '#r-main', pos: [4, 0, 4] }] } }
}, 'r-main'), 'C116', '门未贴墙 → C116 warn');
eq(P.validateRoom(plotDup, 'nope').length, 0, '未知房间不报错');
eq(P.validatePlot(null).length, 0, '空地块不抛异常');
const allIssues = P.validatePlot(plotDup);
hasCode(allIssues, 'C116', 'validatePlot 汇总房间问题');

/* ── 组 3：入口渲染数据 ─────────────────────────── */
const plot = {
  id: OWN,
  rooms: {
    'r-main': {
      size: { w: 8, h: 8 },
      items: [],
      doors: [
        { id: 'd1', kind: 'door', to: OWN + '#r-main', pos: [0, 0, 4] },
        { id: 'p1', kind: 'portal', to: 'city-01/p-0605#r-main', pos: [4, 0, 0] },
        { id: 'p2', kind: 'portal', to: 'flux://world/portal', pos: [8, 0, 4] }
      ]
    }
  }
};
const ent = P.entries(plot, 'r-main');
eq(ent.length, 3, '入口数量与数据一致');
eq(ent[0].side, 'w', '西墙门识别');
eq(ent[1].side, 'n', '北墙传送门识别');
eq(ent[2].side, 'e', '东墙传送门识别');
eq(ent[0].kind, 'door', '入口类型 door');
eq(ent[1].kind, 'portal', '入口类型 portal');
eq(ent[1].label, '他地 · p-0605#r-main', '入口标签带他地');
eq(ent[2].label, '世界 · flux://world/portal', '入口标签带世界');
eq(ent[1].tone.color, '#7fd8ff', '入口配色他地蓝');
eq(ent[0].ok, true, '合法入口 ok');
eq(P.entries(plot, 'nope').length, 0, '未知房间没有入口');

const sum = P.summary(plot);
eq(sum.doors, 3, '统计门总数');
eq(sum.portals, 2, '统计传送门数');
eq(sum.world, 1, '统计世界入口');
eq(sum.plots, 1, '统计他地入口');
eq(sum.self, 0, '统计本域入口');
eq(sum.invalid, 0, '统计非法入口');

const one = P.entry(plot, 'r-main', plot.rooms['r-main'].doors[1], 1);
eq(one.id, 'p1', 'entry 保留 id');
eq(one.x, 4, 'entry 保留 x');
eq(one.z, 0, 'entry 保留 z');
eq(one.target.kind, 'plot', 'entry 带解析结果');
eq(P.side({ size: { w: 8, h: 8 } }, { pos: [8, 0, 7] }), 'e', '墙侧取最近边（东南角偏东）');
eq(P.side({}, { pos: [0, 0, 1] }), 'w', '缺尺寸按 8×8 默认');

/* ── 组 4：引擎规则 / 契约 / 回归用例 ───────────── */
const readCase = rel => JSON.parse(fs.readFileSync(path.join(ROOT, 'test', 'cases', rel), 'utf8'));
const registry = loadRegistry();
const plugins = await loadPlugins();

const goodWorld = readCase('good/good-room-portal.json');
const goodPlot = readCase('good/good-room-portal-plot.json');
const badAddr = readCase('bad/bad-room-portal.json');
const badLoop = readCase('bad/bad-room-portal-loop.json');

ok(!!registry, '资产注册表可加载');
ok(plugins.length >= 4, '规则插件齐全');

const rWorld = await validatePlot(goodWorld, { registry, plugins });
const rPlot = await validatePlot(goodPlot, { registry, plugins });
const rBad = await validatePlot(badAddr, { registry, plugins });
const rLoop = await validatePlot(badLoop, { registry, plugins });

eq(rWorld.ok, true, '世界传送门地块 PASS');
eq(rWorld.errors.length, 0, '世界传送门零错误');
eq(rPlot.ok, true, '他地传送门地块 PASS');
eq(rPlot.errors.length, 0, '他地传送门零错误');
eq(rBad.ok, false, '坏地址传送门 FAIL');
hasCode(rBad.errors, 'C116', '引擎 C116 拦坏地址');
eq(rLoop.ok, false, '自指传送门 FAIL');
hasCode(rLoop.errors, 'C124', '引擎 C124 拦自指');

const moduleGood = P.validatePlot(goodPlot);
eq(moduleGood.filter(x => x.level === 'error').length, 0, '演示层校验与他地用例一致');
hasCode(P.validatePlot(badAddr), 'C116', '演示层 C116 与引擎一致');
hasCode(P.validatePlot(badLoop), 'C124', '演示层 C124 与引擎一致');

ok(new RegExp(PLOT_ADDR_PATTERN).test('city-01/p-0605#r-main'), '常量地块地址正则可用');
ok(!new RegExp(PLOT_ADDR_PATTERN).test('city-01/p-0605#R-Main'), '常量地块地址正则拒绝大写房间');
ok(new RegExp(WORLD_URI_PATTERN, 'i').test('flux://world/portal'), '常量世界 URI 正则可用');
ok(DOOR_KINDS.includes('portal'), '常量门类型含 portal');

const schema = JSON.parse(fs.readFileSync(path.join(ROOT, 'plot.schema.json'), 'utf8'));
const doorSchema = schema.properties.rooms.additionalProperties.properties.doors.items;
eq(doorSchema.properties.kind.enum.join(','), 'door,portal', 'schema 门类型未变');
eq(doorSchema.required.join(','), 'id,to,pos', 'schema 门必填字段未变');
eq(doorSchema.properties.to.type, 'string', 'schema 门地址仍是字符串');
ok(!!schema.properties.history, 'M8-1 history 字段仍在');
ok(!!schema.properties.content, 'content 字段仍在');

const baseline = JSON.parse(fs.readFileSync(path.join(ROOT, 'test', 'contract-baseline.json'), 'utf8'));
const schemaPaths = baseline.files['plot.schema.json'];
ok(schemaPaths.includes('properties.rooms.additionalProperties.properties.doors.items.properties.to'), '契约基线仍含门地址字段');
ok(schemaPaths.includes('properties.rooms.additionalProperties.properties.doors.items.properties.kind.enum.=["door","portal"]'), '契约基线仍含门类型枚举');
ok(baseline.assetIds.length >= 20, '资产 id 基线未缩水');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
