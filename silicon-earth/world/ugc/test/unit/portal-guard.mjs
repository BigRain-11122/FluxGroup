#!/usr/bin/env node
/**
 * M8-2 门 / 传送门加固单测（L1 unit）
 * 覆盖 plot-portal.mjs 之外的四个面：
 *   1. 协议白名单（C125）：javascript:/data: 之类不得成为门户去向
 *   2. 自环判定的世界 URI 面：flux://…/p-XXXX/r-main 指回本屋也要被 C124 拦
 *   3. 地块级入口渲染：房间门锚到建筑外墙 + drawEntries 真画（假 ctx 计数）
 *   4. 契约：常量同源、schema 未改、index.html 加载顺序
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';
import { SAFE_SCHEMES, MAX_ROOM_DOORS } from '../../rules/constants.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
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

const readJson = rel => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const hasCode = (list, code) => Array.isArray(list) && list.some(x => x.code === code);

/* ── 组 1：协议白名单（C125） ─────────────────────── */
eq(P.SAFE_SCHEMES.join(','), SAFE_SCHEMES.join(','), '安全协议白名单与规则常量同源');
eq(P.MAX_ROOM_DOORS, MAX_ROOM_DOORS, '单房间门数上限与规则常量同源');
ok(P.SAFE_SCHEMES.includes('flux'), 'flux 在白名单');
ok(P.SAFE_SCHEMES.includes('https'), 'https 在白名单');
ok(!P.SAFE_SCHEMES.includes('javascript'), 'javascript 不在白名单');
ok(!P.SAFE_SCHEMES.includes('data'), 'data 不在白名单');

const js = P.parse('javascript://world/evil');
eq(js.kind, 'world', '危险协议仍能解析成世界目标');
eq(js.safe, false, '危险协议标记 safe=false');
hasCode(P.validateDoor({ id: 'p1', kind: 'portal', to: js.raw }, { plotId: 'city-01/p-0901', roomId: 'r-main' }), 'C125',
  '演示层 C125 拦危险协议');
hasCode(P.validateDoor({ id: 'p1', kind: 'portal', to: 'data://text/html' }, { plotId: 'city-01/p-0901', roomId: 'r-main' }), 'C125',
  '演示层 C125 拦 data 协议');
eq(P.validateDoor({ id: 'p1', kind: 'portal', to: 'https://world.example/x' }, { plotId: 'city-01/p-0901', roomId: 'r-main' }).length, 0,
  'https 世界门合法');

/* ── 组 2：世界 URI 自环（C124） ──────────────────── */
const OWN = 'city-01/p-0901';
const uriLoop = 'flux://world/city-01/p-0901/r-main';
hasCode(P.validateDoor({ id: 'p1', kind: 'portal', to: uriLoop }, { plotId: OWN, roomId: 'r-main' }), 'C124',
  '世界 URI 指回本屋 → C124');
eq(P.validateDoor({ id: 'p1', kind: 'portal', to: 'flux://world/city-01/p-0901/r-other' }, { plotId: OWN, roomId: 'r-main' }).length, 0,
  '世界 URI 指本域他屋合法');
eq(P.validateDoor({ id: 'p1', kind: 'portal', to: 'flux://world/city-01/p-0902/r-main' }, { plotId: OWN, roomId: 'r-main' }).length, 0,
  '世界 URI 指他地合法');
eq(P.parse(uriLoop).plotId, OWN, '世界 URI 能还原出地块号');
eq(P.parse(uriLoop).roomId, 'r-main', '世界 URI 能还原出房间号');
eq(P.parse('flux://world/city-01/p-0901#r-main').roomId, 'r-main', '世界 URI 井号房间也能还原');

/* ── 组 3：地块级入口渲染 ─────────────────────────── */
const plot = {
  id: OWN,
  content: [
    { kind: 'building', asset: 'res-01', tiles: [2, 2], pos: [11, 0, 13], room: 'r-main' },
    { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [20, 0, 20] }
  ],
  rooms: {
    'r-main': {
      size: { w: 8, h: 8 },
      items: [],
      doors: [
        { id: 'd1', kind: 'door', to: OWN + '#r-main', pos: [0, 0, 4] },
        { id: 'p1', kind: 'portal', to: 'city-01/p-0902#r-main', pos: [4, 0, 0] },
        { id: 'p2', kind: 'portal', to: 'https://world.example/x', pos: [8, 0, 4] }
      ]
    }
  }
};
const anchors = P.plotEntries(plot);
eq(anchors.length, 3, '三个门都锚到建筑外墙');
eq(anchors[0].x, 10, '西墙入口 x = 建筑西缘（pos 11 - 1）');
eq(anchors[0].z, 14, '西墙入口 z 按房间坐标插值（12 + 4/8×4）');
eq(anchors[1].x, 12, '北墙入口 x 按房间坐标插值（10 + 4/8×4）');
eq(anchors[1].z, 12, '北墙入口 z = 建筑北缘');
eq(anchors[2].x, 14, '东墙入口 x = 建筑东缘');
eq(anchors[2].z, 14, '东墙入口 z 插值');
eq(anchors[0].label, '本域 · p-0901#r-main', '本域门标签');
eq(anchors[1].label, '他地 · p-0902#r-main', '他地门标签');
eq(anchors[2].tone.color, '#b48cff', '世界入口紫色');
eq(anchors[1].kind, 'portal', '入口保留门类型');
eq(anchors[0].roomId, 'r-main', '入口带房间号');
eq(P.plotEntries({ id: OWN, content: [], rooms: plot.rooms }).length, 0, '没有建筑锚点就不产出入口');
eq(P.plotEntries({ id: OWN, content: [{ room: 'r-main', tiles: [2, 2], pos: [11, 0, 13] }], rooms: {} }).length, 0,
  '房间不存在就不产出入口');

let paths = 0, arcs = 0, texts = [];
const ctx = {
  beginPath() { paths++; },
  moveTo() { },
  lineTo() { },
  closePath() { },
  fill() { },
  stroke() { },
  arc() { arcs++; },
  fillText(t) { texts.push(t); }
};
const projected = [];
const drawn = P.drawEntries(ctx, anchors, function (x, z) {
  projected.push([x, z]);
  return { x: x * 10, y: z * 10 };
}, { radius: 4 });
eq(drawn, 3, 'drawEntries 返回画出的入口数');
eq(projected.length, 3, '每个入口只投影一次');
eq(projected[0][0], 10, '投影用的是世界坐标 x');
eq(projected[0][1], 14, '投影用的是世界坐标 z');
eq(paths, 5, '三个菱形 + 两个 portal 内圈共 5 次 beginPath');
eq(arcs, 2, '两个 portal 各画一个内圈');
eq(texts.length, 3, '三个入口默认都带标签');
ok(texts.some(t => t.indexOf('他地') >= 0), '标签含“他地”');
ok(texts.some(t => t.startsWith('→ ')), '标签以箭头开头');

const none = { beginPath() { }, moveTo() { }, lineTo() { }, closePath() { }, fill() { }, stroke() { }, arc() { }, fillText() { } };
eq(P.drawEntries(none, anchors, function () { return null; }), 0, '投影不可见时不画');
const noLabel = { beginPath() { }, moveTo() { }, lineTo() { }, closePath() { }, fill() { }, stroke() { }, arc() { }, fillText(t) { texts.push(t); } };
texts = [];
eq(P.drawEntries(noLabel, anchors, function (x, z) { return { x: x, y: z }; }, { labels: false }), 3, 'labels:false 仍画点');
eq(texts.length, 0, 'labels:false 不写字');
eq(P.drawEntries(null, anchors, function () { return { x: 0, y: 0 }; }), 0, '没有 ctx 时安全返回 0');

/* ── 组 4：引擎规则 / 契约 ────────────────────────── */
const registry = loadRegistry();
const plugins = await loadPlugins();
const good = readJson('test/cases/good/good-cross-portal.json');
const badScheme = readJson('test/cases/bad/bad-portal-scheme.json');
const badUriLoop = readJson('test/cases/bad/bad-portal-loop.json');
const badAddr = readJson('test/cases/bad/bad-portal-address.json');

const rGood = await validatePlot(good, { registry, plugins });
eq(rGood.ok, true, '他地 + 世界混合门户地块 PASS');
eq(rGood.errors.length, 0, '混合门户零错误');

const rScheme = await validatePlot(badScheme, { registry, plugins });
eq(rScheme.ok, false, '危险协议地块 FAIL');
ok(hasCode(rScheme.errors, 'C125'), '引擎 C125 拦危险协议');
ok(!hasCode(rScheme.errors, 'C124'), '危险协议不误报 C124');

const rLoop = await validatePlot(badUriLoop, { registry, plugins });
eq(rLoop.ok, false, '世界 URI 自环 FAIL');
ok(hasCode(rLoop.errors, 'C124'), '引擎 C124 拦世界 URI 自环');

const rAddr = await validatePlot(badAddr, { registry, plugins });
eq(rAddr.ok, false, '纯文本门户地址 FAIL');
ok(hasCode(rAddr.errors, 'C116'), '引擎 C116 拦不可解析地址');

// C126：门数上限（warn，不拦 PASS）
const many = JSON.parse(JSON.stringify(good));
many.id = 'city-01/p-0903';
many.rooms['r-main'].doors = [];
for (let i = 1; i <= MAX_ROOM_DOORS + 1; i++) {
  many.rooms['r-main'].doors.push({
    id: 'd' + i, kind: 'portal', to: 'city-01/p-0904#r-main',
    pos: i % 2 ? [4, 0, 0] : [4, 0, 8]
  });
}
const rMany = await validatePlot(many, { registry, plugins });
ok(hasCode(rMany.warns, 'C126'), '门数超限给 C126 提醒');
eq(rMany.ok, true, '门数超限只是提醒，不判 FAIL');

const schema = readJson('plot.schema.json');
const door = schema.properties.rooms.additionalProperties.properties.doors.items;
eq(door.required.join(','), 'id,to,pos', 'schema 门必填字段未变');
eq(door.properties.kind.enum.join(','), 'door,portal', 'schema 门类型枚举未变');
eq(door.properties.to.type, 'string', 'schema 门地址仍是自由字符串（M8 换世界 URI 不用改 schema）');
ok(!Object.prototype.hasOwnProperty.call(door.properties, 'toKind'), '未偷偷加字段');

const html = fs.readFileSync(path.join(ROOT, 'demo', 'index.html'), 'utf8');
ok(html.indexOf('js/plot-portal.js') > html.indexOf('js/plot-history.js'), 'plot-portal 在 plot-history 之后加载');
ok(html.indexOf('js/plot-portal.js') < html.indexOf('js/render.js'), 'plot-portal 在 render 之前加载（渲染层可消费）');
ok(html.indexOf('js/plot-portal.js') < html.indexOf('js/ui.js'), 'plot-portal 在 ui 之前加载（面板可消费）');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
