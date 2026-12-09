#!/usr/bin/env node
/**
 * M30 官方样板街区单测（L1 unit）
 * 直接加载演示层同一份 plot-districts.js，验证：
 *   - 三个 8×8 街区（骨架 + 地标 + 预留）的规模、编号与锚点
 *   - 街道骨架共边（A.e == B.w、A.s == B.n）与边接口取值
 *   - 地标 / 预留 / 预算 / 资产登记
 *   - 全部 192 块过同一套 validate-plot 机检（官方件不享受特权）
 *   - 可加载性：provider / worldPlotAt / asTile 与页面接线
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 */
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const require = createRequire(import.meta.url);
const DIR = path.join(ROOT, 'demo', 'js');

const D = require(path.join(DIR, 'plot-districts.js'));
const T = require(path.join(DIR, 'world-tiles.js'));

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, rel), 'utf8'));
const readText = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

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

const PLOT_RE = /^[a-z0-9-]+\/p-[0-9]{4}$/;
const all = D.buildAll();
const byId = {};
for (const d of all) byId[d.id] = d;

/* ── 组 1：街区清单与规模 ───────────────────────── */
eq(D.DISTRICTS.length, 3, '样板街区固定三个');
eq(D.GRID, 8, '街区按 8×8 地块');
eq(D.PLOT_M, 64, '地块边长 64m');
eq(D.WORLD_GRID, 32, '世界网格 32×32');
eq(D.CITY, 'city-01', '街区落在 city-01');
eq(byId.D1.name, '启明街区', 'D1 名称');
eq(byId.D2.name, '潮汐街区', 'D2 名称');
eq(byId.D3.name, '喧夜街区', 'D3 名称');
eq(byId.D1.palette, 'warm', 'D1 配色');
eq(byId.D2.palette, 'cool', 'D2 配色');
eq(byId.D3.palette, 'neon', 'D3 配色');

for (const d of all) {
  eq(d.count, 64, d.id + ' 地块数 = 64');
  eq(d.plots.length, 64, d.id + ' 地块数组长度');
  eq(d.cols, 8, d.id + ' 列数');
  eq(d.rows, 8, d.id + ' 行数');
  eq(d.roles.landmark, 1, d.id + ' 地标恰好 1 块');
  eq(d.roles.reserved, 6, d.id + ' 预留 6 块');
  eq(d.roles.skeleton, 57, d.id + ' 骨架 57 块');
  eq(d.stats.plots, 64, d.id + ' 统计地块数');
  ok(d.hash.startsWith('h-'), d.id + ' 内容指纹形如 h-xxxxxxxx');
}

const ids = new Set();
const origins = new Set();
for (const d of all) {
  for (const p of d.plots) {
    ids.add(p.id);
    origins.add(p.origin.x + ',' + p.origin.z);
    ok(PLOT_RE.test(p.id), p.id + ' 编号合法');
    eq(p.origin.x % 64, 0, p.id + ' origin.x 是 64 的整数倍');
    eq(p.origin.z % 64, 0, p.id + ' origin.z 是 64 的整数倍');
    eq(p.size.w, 64, p.id + ' size.w');
    eq(p.size.h, 64, p.id + ' size.h');
    eq(p.schema, 'flux.plot/1', p.id + ' schema 版本');
    eq(p.author.name, '官方样板', p.id + ' 官方作者');
  }
}
eq(ids.size, 192, '三街区共 192 个不重复编号');
eq(origins.size, 192, '三街区 origin 两两不重叠');

// 街区之间必须留空（不相邻），否则未来扩展会被边契约锁死
const occupied = new Set();
for (const d of all) {
  for (let z = 0; z < 8; z++) {
    for (let x = 0; x < 8; x++) occupied.add((d.anchor.x + x) + ',' + (d.anchor.z + z));
  }
}
eq(occupied.size, 192, '街区占据的世界网格不重叠');
eq(D.worldPlotAt(8, 8), null, '街区之间的空档不产地块');

eq(D.buildDistrict('NOPE'), null, '未知街区返回 null');
eq(D.plotAt('D1', 0, 0).id, 'city-01/p-0001', 'D1 左上角地块号');
eq(D.plotAt('D1', 7, 7).id, 'city-01/p-0232', 'D1 右下角地块号');
eq(D.plotAt('D1', 8, 0), null, '局部列越界返回 null');
eq(D.plotAt('D1', 0, -1), null, '局部行越界返回 null');

/* ── 组 2：街道骨架与共边 ───────────────────────── */
const EDGE_KINDS = ['road', 'wall', 'open', 'water'];
for (const d of all) {
  let pairs = 0;
  let conflicts = 0;
  for (let z = 0; z < 8; z++) {
    for (let x = 0; x < 8; x++) {
      const p = d.plots[z * 8 + x];
      for (const side of ['n', 'e', 's', 'w']) {
        ok(Array.isArray(p.edges[side]), p.id + ' edges.' + side + ' 是数组');
        for (const e of p.edges[side]) ok(EDGE_KINDS.includes(e.kind), p.id + ' 边类型合法');
      }
      if (x + 1 < 8) {
        pairs++;
        if (JSON.stringify(p.edges.e) !== JSON.stringify(d.plots[z * 8 + x + 1].edges.w)) conflicts++;
      }
      if (z + 1 < 8) {
        pairs++;
        if (JSON.stringify(p.edges.s) !== JSON.stringify(d.plots[(z + 1) * 8 + x].edges.n)) conflicts++;
      }
    }
  }
  eq(pairs, 112, d.id + ' 内部共边 112 对');
  eq(conflicts, 0, d.id + ' 相邻边零冲突');
}

const corner = D.plotAt('D1', 0, 0);
eq(corner.edges.w[0].kind, 'road', '西侧临主街');
eq(corner.edges.n[0].kind, 'road', '北侧临主街');
eq(corner.edges.w[0].offset, 28, '主街 offset=28');
eq(corner.edges.w[0].width, 8, '主街 width=8');
eq(D.plotAt('D1', 7, 7).edges.e[0].kind, 'road', '东侧临主街');
eq(D.plotAt('D1', 7, 7).edges.s[0].kind, 'road', '南侧临主街');
eq(D.plotAt('D1', 0, 1).edges.w[0].kind, 'road', '西侧边界仍是主街');
eq(D.plotAt('D1', 1, 0).edges.w[0].kind, 'wall', '院落界线是墙');
eq(D.plotAt('D1', 1, 0).edges.w[0].offset, 32, '院墙 offset=32');
eq(D.plotAt('D1', 3, 0).edges.w.length, 0, '巷口是开放边（空数组）');

const again = D.buildDistrict('D1');
eq(JSON.stringify(again), JSON.stringify(byId.D1), '同参数重建成逐字节一致');
eq(again.hash, byId.D1.hash, '内容指纹可复现');
eq(new Set([byId.D1.hash, byId.D2.hash, byId.D3.hash]).size, 3, '三街区指纹互不相同');
eq(D.digest({ a: 1 }), D.digest({ a: 1 }), 'digest 同输入同输出');
ok(D.digest({ a: 1 }) !== D.digest({ a: 2 }), 'digest 对内容敏感');

/* ── 组 3：地标 / 预留 / 预算 / 资产 ─────────────── */
const registry = readJson('assets.registry.json');
const regMap = new Map((registry.assets || []).map((a) => [a.id, a]));

for (const d of all) {
  const lm = D.plotAt(d.id, D.LANDMARK_AT.x, D.LANDMARK_AT.z);
  eq(lm.extensions.role, 'landmark', d.id + ' 地标角色');
  eq(lm.extensions.district, d.id, d.id + ' 地标扩展位写回街区');
  ok(lm.content.some((c) => c.kind === 'landmark' && c.asset === 'tower-01'), d.id + ' 地标含塔楼');
  ok(lm.content.filter((c) => c.kind === 'surface').length >= 4, d.id + ' 地标四角铺广场');

  const reserved = d.plots.filter((p) => p.extensions.role === 'reserved');
  eq(reserved.length, 6, d.id + ' 预留地块数');
  for (const p of reserved) {
    eq(p.content.length, 3, p.id + ' 预留地只留三件');
    ok(p.content.some((c) => c.asset === 'sign-01'), p.id + ' 预留地有牌');
    ok(p.content.every((c) => c.kind === 'surface' || c.kind === 'prop'), p.id + ' 预留地不压建筑');
  }

  const skeleton = d.plots.filter((p) => p.extensions.role === 'skeleton');
  eq(skeleton.length, 57, d.id + ' 骨架地块数');
  for (const p of skeleton) {
    ok(p.content.length >= 3, p.id + ' 骨架至少三件');
    ok(p.content.some((c) => c.kind === 'building'), p.id + ' 骨架至少一栋建筑');
  }

  for (const p of d.plots) {
    ok(p.budget.tris >= 0 && p.budget.tris <= 30000, p.id + ' 三角预算在 0..30000');
    ok(p.budget.draws >= 1 && p.budget.draws <= 12, p.id + ' 批次预算在 1..12');
    ok(p.content.length <= 200, p.id + ' 内容不超过 200');
    ok(p.content.length >= 3, p.id + ' 内容不少于三件');
    for (const c of p.content) {
      const keys = Object.keys(c).sort().join(',');
      ok(keys === 'asset,kind,pos,tiles' || keys === 'kind,pos,tiles' || keys === 'asset,kind,pos',
        p.id + ' 内容字段未越出 schema 白名单');
      if (c.asset) ok(regMap.has(c.asset), p.id + ' 资产已登记 ' + c.asset);
      if (c.kind !== 'surface' && c.kind !== 'road') {
        ok(c.pos[0] >= 2 && c.pos[0] <= 62 && c.pos[2] >= 2 && c.pos[2] <= 62,
          p.id + ' 退线内 ' + c.pos.join(','));
      }
    }
  }
}

// ASSET_META 与资产注册表双向一致（防"演示层预算表"悄悄漂移）
for (const id of Object.keys(D.ASSET_META)) {
  const meta = D.ASSET_META[id];
  const reg = regMap.get(id);
  ok(!!reg, '紧凑资产表里的资产已入册：' + id);
  if (!reg) continue;
  eq(meta.tiles[0], reg.tiles[0], id + ' 占格宽与注册表一致');
  eq(meta.tiles[1], reg.tiles[1], id + ' 占格深与注册表一致');
  eq(meta.tris, reg.tris, id + ' 三角数与注册表一致');
}
const usedAssets = new Set();
for (const d of all) for (const p of d.plots) for (const c of p.content) if (c.asset) usedAssets.add(c.asset);
for (const id of usedAssets) ok(regMap.has(id), '街区用到的资产已登记：' + id);

/* ── 组 4：过同一套机检（官方不享受特权） ───────── */
const plugins = await loadPlugins();
const regMapReal = loadRegistry();
const bad = [];
for (const d of all) {
  for (const p of d.plots) {
    const ra = await validatePlot(p, { registry: regMapReal, plugins });
    if (!ra.ok) bad.push(p.id + ':' + (ra.errors || []).map((e) => e.code).join(','));
  }
}
eq(bad.length, 0, '192 块官方地块全部过机检（' + bad.slice(0, 3).join(' ') + '）');

const self = D.validate('D1');
eq(self.ok, true, 'D1 自检全绿');
eq(self.code, 'OK', 'D1 自检返回 OK');
eq(self.plots, 64, 'D1 自检回显 64 块');
eq(D.validate('D1').issues.length, 0, 'D1 自检没有遗留问题');
eq(D.validate('NOPE').code, 'E_DISTRICT', '未知街区自检报 E_DISTRICT');
for (const d of all) eq(D.validate(d.id).code, 'OK', d.id + ' 自检全绿');

const sample = D.plotAt('D1', 0, 0);
const east = D.plotAt('D1', 1, 0);
const south = D.plotAt('D1', 0, 1);
const jEast = await validatePlot(sample, { registry: regMapReal, plugins, neighbor: east });
ok(jEast.ok, '东侧邻块机检全绿');
ok(!jEast.issues.some((i) => i.code === 'J201'), '东侧无 J201 边冲突');
const jSouth = await validatePlot(sample, { registry: regMapReal, plugins, neighbor: south });
ok(!jSouth.issues.some((i) => i.code === 'J201'), '南侧无 J201 边冲突');

/* ── 组 5：可加载性与接线 ───────────────────────── */
const prov = D.provider('D1');
eq(typeof prov, 'function', 'provider 返回取块函数');
eq(prov(0, 0).id, 'city-01/p-0001', 'provider 取 D1 左上角');
eq(prov(7, 7).id, D.plotAt('D1', 7, 7).id, 'provider 取 D1 右下角');
eq(prov(8, 0), null, 'provider 越界返回 null');
eq(D.provider('NOPE'), null, '未知街区没有 provider');

eq(D.worldPlotAt(0, 0).id, 'city-01/p-0001', '世界坐标 0,0 命中 D1');
eq(D.worldPlotAt(12, 12).extensions.district, 'D2', '世界坐标 12,12 命中 D2');
eq(D.worldPlotAt(20, 20).extensions.district, 'D3', '世界坐标 20,20 命中 D3');
eq(D.worldPlotAt(31, 31), null, '世界角落不在样板街区');
eq(D.worldPlotAt(-1, 0), null, '负坐标返回 null');
eq(D.worldPlotAt(1.5, 0), null, '非整数坐标返回 null');

const tile = D.asTile(sample);
ok(!!tile, 'asTile 返回对象');
eq(tile.id, sample.id, 'asTile 保留地块号');
ok(T.KINDS.includes(tile.kind), 'asTile 类型落在 world-tiles 白名单');
eq(tile.edges, sample.edges, 'asTile 直接复用边对象');
ok(Array.isArray(tile.blocks), 'asTile 给出体块');
ok(tile.blocks.length >= 1, '骨架地块至少一个体块');
ok(tile.density >= 0 && tile.density <= 1, '密度在 0..1');
eq(D.asTile(null), null, 'asTile 对空输入返回 null');
eq(D.asTile({ content: [] }), null, 'asTile 缺扩展位返回 null');
const lmTile = D.asTile(D.plotAt('D1', 3, 3));
ok(lmTile.blocks.some((b) => b.h > 20), '地标塔楼在体块里有高度');

ok(D.summary('D1').includes('启明街区'), '摘要含街区名');
ok(D.summary('D1').includes('64'), '摘要含地块数');
eq(D.summary('NOPE'), '', '未知街区摘要为空');
eq(D.format, D.summary, 'format 是 summary 别名');

const html = readText('demo/index.html');
const jsTag = html.indexOf('js/plot-districts.js');
ok(jsTag > 0, '页面加载 plot-districts.js');
ok(jsTag < html.indexOf('js/ui.js'), '街区模块先于 ui.js 加载');
for (const id of ['districtSummary', 'districtList', 'btnDistrictCheck']) {
  ok(html.includes('id="' + id + '"'), '页面含街区元素 #' + id);
}
const uiSrc = readText('demo/js/ui.js');
for (const fn of ['UI.loadDistricts', 'UI.renderDistricts', 'UI.loadDistrictPlot', 'UI.districtCheck']) {
  ok(uiSrc.includes(fn), 'ui.js 含 ' + fn);
}
ok(uiSrc.includes('U.io.apply('), 'ui.js 载入走 io.apply 输入闸');
ok(readText('demo/css/app.css').includes('.district-row'), '样式含街区行');

const schema = readJson('plot.schema.json');
eq(schema.required.length, 10, 'schema 必填项仍为 10');
ok(!!schema.properties.extensions, 'extensions 扩展位仍在');
ok(!!schema.properties.content, 'content 字段仍在');
ok(!readText('demo/js/plot-districts.js').includes('getElementById'), '街区模块零 DOM');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
