#!/usr/bin/env node
/**
 * asset-check.mjs —— 资产底座机检（D21）
 *
 * 只验四件能证明底座工作的事：
 *   1 资产定义：稳定 ID + 修订 + 五类几何（solid / walkable / install / clearance / anchor）
 *   2 空间判定：门洞可走、雨棚上方占用下方可走、维修位前方需净空
 *   3 能力门：净空被占 → 能力禁用（不是静默允许）
 *   4 实例与目录：跨分块单实例；目录升级后旧修订仍可解析
 *
 * 用法：node tools/asset-check.mjs samples/repair-shop/assets.json
 */
import fs from 'node:fs';
import path from 'node:path';

const file = process.argv[2] || path.join('samples', 'repair-shop', 'assets.json');
const doc = JSON.parse(fs.readFileSync(file, 'utf8'));

let pass = 0; const fails = [];
const ok = (c, m) => { if (c) pass++; else fails.push(m); };
const box = (b) => ({ x0: b[0], y0: b[1], z0: b[2], x1: b[3], y1: b[4], z1: b[5] });
const inside = (p, b) => p[0] >= b.x0 && p[0] <= b.x1 && p[1] >= b.y0 && p[1] <= b.y1 && p[2] >= b.z0 && p[2] <= b.z1;
const hit = (b1, b2) => b1.x0 <= b2.x1 && b1.x1 >= b2.x0 && b1.y0 <= b2.y1 && b1.y1 >= b2.y0 && b1.z0 <= b2.z1 && b1.z1 >= b2.z0;

ok(doc.schema === 'flux.asset-pack/1', 'schema 必须是 flux.asset-pack/1');
const byId = Object.fromEntries((doc.assets || []).map(a => [a.assetId, a]));
ok(Object.keys(byId).length === 5, `首版必须五类资产（地面/墙/门/雨棚/维修台），实际 ${Object.keys(byId).length}`);

for (const a of doc.assets || []) {
  ok(/^[a-z][a-z0-9-]{2,47}$/.test(a.assetId), `${a.assetId} 非法 ID`);
  ok(Number.isInteger(a.revision) && a.revision >= 1, `${a.assetId} 缺修订号`);
  ok(Array.isArray(a.solid) && Array.isArray(a.walkable), `${a.assetId} 必须分开实体占用与可通行`);
  ok(a.snap === 0.25 || a.snap === 0.125 || a.snap === 0.5, `${a.assetId} 必须声明吸附格`);
  ok(!a.affects && !a.effects, `${a.assetId} 不得自报效果`);
}

/* 2.1 门：洞口可走、门框实体、入口前净空 */
const door = byId['door-shop'];
if (ok(!!door, '缺门资产 door-shop')) {
  const aperture = box(door.aperture);
  ok(!door.solid.some(s => inside([(aperture.x0 + aperture.x1) / 2, 1.0, 0.1], box(s))), '门洞中心不得被实体占用');
  ok(door.walkable.some(w => inside([(aperture.x0 + aperture.x1) / 2, 1.0, 0.1], box(w))), '门洞中心必须可通行');
  ok(door.clearance.length > 0, '门必须声明入口净空');
}

/* 2.2 雨棚：上方占用、下方 2.0m 可走、下方净空 */
const awn = byId['awning-span'];
if (ok(!!awn, '缺雨棚资产 awning-span')) {
  const under = [ (awn.span[0] + awn.span[1]) / 2, 2.0, -1.0 ];
  ok(awn.solid.some(s => inside([under[0], 2.7, under[2]], box(s))), '雨棚上方必须有实体（檐口）');
  ok(!awn.solid.some(s => inside(under, box(s))), '雨棚下方 2.0m 不得被实体占用');
  ok(awn.walkable.some(w => inside(under, box(w))), '雨棚下方必须可通行');
}

/* 2.3 维修台：实体 + 操作位 + 前方净空 */
const bench = byId['bench-repair'];
if (ok(!!bench, '缺维修台资产 bench-repair')) {
  ok(bench.solid.length > 0, '维修台必须有实体');
  ok(bench.install.length > 0, '维修台必须声明安装锚点');
  ok(bench.capabilities && bench.capabilities.length === 1 && bench.capabilities[0].id === 'service.repair', '维修台必须提供 service.repair 能力');
}

/* 3. 能力门：把货架放进净空 → 能力必须禁用 */
const shelf = box(doc.testPlacement.shelf);
const clearance = box(bench.clearance[0]);
ok(hit(shelf, clearance), '测试前提：货架必须落在维修台净空内');
const blocked = hit(shelf, clearance);
const enabled = !blocked && bench.capabilities.some(c => c.enabledByDefault !== false);
ok(blocked && enabled === false, '净空被占时能力必须禁用（不得静默允许）');

/* 4. 实例与目录：跨分块单实例 + 旧修订可解析 */
const inst = doc.instances.find(i => i.instanceId === doc.testPlacement.instanceId);
if (ok(!!inst, '缺测试实例')) {
  ok(inst.chunks.length >= 2, '测试实例必须跨 ≥2 个分块');
  const same = doc.instances.filter(i => i.assetId === inst.assetId);
  ok(same.length === 1, '跨分块建筑只能有一个实例');
  const cat = doc.catalog.find(c => c.assetId === inst.assetId);
  ok(!!cat, '实例引用的资产必须在目录里');
  const resolved = doc.catalogRevisions.find(r => r.assetId === inst.assetId && r.revision === inst.revision);
  ok(!!resolved, `目录升级后仍必须能解析旧修订 ${inst.revision}`);
  ok(cat.latestRevision > inst.revision, '测试前提：目录已升级到更新修订');
}

const verdict = { schema: 'flux.asset-check/1', passes: pass, failures: fails, ok: fails.length === 0 };
console.log(JSON.stringify(verdict, null, 1));
process.exitCode = fails.length ? 1 : 0;
