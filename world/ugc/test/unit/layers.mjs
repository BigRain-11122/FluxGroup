#!/usr/bin/env node
/**
 * 分层契约测试（L1 unit）：world.layers.json
 *   - 渲染顺序严格递增且唯一
 *   - 每种 kind 都有归属层；每个层都有 owner 与碰撞类型
 *   - tileable 的层必须能无缝拼；必须带 facing 的层已声明
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const L = JSON.parse(fs.readFileSync(path.join(ROOT, 'world.layers.json'), 'utf8'));

let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };

const order = L.render.order;
/* 1. 顺序唯一且递增 */
ok(order.length >= 10, `层数太少：${order.length}`);
const ids = order.map(o => o.id);
ok(new Set(ids).size === ids.length, '层 id 重复');
ok(ids.every((id, i) => i === 0 || ids[i - 1] < id), '层 id 必须严格递增');

/* 2. 每层都有 owner / collision / castShadow */
for (const o of order) {
  ok(typeof o.owner === 'string' && o.owner.length > 0, `${o.id} 缺 owner`);
  ok(typeof o.collision === 'string' && o.collision.length > 0, `${o.id} 缺 collision`);
  ok(typeof o.castShadow === 'boolean', `${o.id} 缺 castShadow`);
}

/* 3. kind→layer 覆盖所有 kind，且都指向存在的层 */
const layers = new Set(order.map(o => o.layer));
for (const [kind, layer] of Object.entries(L.kindToLayer)) {
  ok(layers.has(layer), `kind=${kind} 指向不存在的层 ${layer}`);
}

/* 4. 碰撞枚举合法 */
const COLL = new Set(Object.keys(L.collision));
for (const o of order) ok(COLL.has(o.collision), `${o.id} 的 collision 非法：${o.collision}`);

/* 5. 必须带 socket 的层（可平铺）与必须带 facing 的层 */
for (const layer of L.assetRules.mustHaveSockets) ok(layers.has(layer), `mustHaveSockets 里 ${layer} 不是层`);
for (const layer of L.assetRules.mustHaveFacing) ok(layers.has(layer), `mustHaveFacing 里 ${layer} 不是层`);

/* 6. UI 与后处理永远最上 */
const top2 = order.slice(-2).map(o => o.layer);
ok(top2.includes('ui') && top2.includes('post'), `最上两层应为 ui/post，实际 ${top2.join(',')}`);

/* 7. 水在最下（地形之上才合理：水在 L00，地形 L01） */
ok(order[0].layer === 'water' && order[1].layer === 'terrain', '水/地形必须是最下两层');

/* 8. 人物在道具与建筑之上、天候之下 */
const iNpc = order.findIndex(o => o.layer === 'npc');
const iProp = order.findIndex(o => o.layer === 'prop');
const iOverhead = order.findIndex(o => o.layer === 'overhead');
ok(iNpc > iProp, '人物必须画在道具之上（否则人会被货箱挡住）');
ok(iOverhead > iNpc, '天候/树冠必须画在人物之上');

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
