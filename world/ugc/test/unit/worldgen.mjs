#!/usr/bin/env node
/**
 * 世界生成地基测试（L1 unit）
 *
 * 验收三条（也是 cli/gen-region.mjs --check 的三条）：
 *   1. 同 seed 逐字节一致（可复现是最大技术债的反面）
 *   2. 相邻边零冲突（A.e == B.w、A.s == B.n）——拼不上是第 2 号死因
 *   3. 每块过机检（官方生成与玩家提交用同一套规则）
 */
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildEdgeNet, edgeSet } from '../../gen/edgenet.mjs';
import { genRegion } from '../../gen/plot.mjs';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
createRequire(import.meta.url);

let pass = 0;
const failures = [];
const ok = (cond, msg) => { if (cond) pass++; else failures.push(msg); };

const registry = loadRegistry();
const plugins = await loadPlugins();
const SEED = 42, COLS = 4, ROWS = 4;

const build = () => genRegion({ seed: SEED, cols: COLS, rows: ROWS, net: buildEdgeNet(SEED, COLS, ROWS), registry });
const a = build();
const b = build();

/* 1. 可复现 */
ok(JSON.stringify(a) === JSON.stringify(b), '同 seed 两次生成结果不一致（不可复现）');
ok(a.length === COLS * ROWS, `地块数不对：${a.length}`);
ok(new Set(a.map(p => p.id)).size === a.length, '地块编号有重复');

/* 2. 相邻边 */
let pairs = 0, conflicts = 0;
for (let y = 0; y < ROWS; y++) {
  for (let x = 0; x < COLS; x++) {
    const p = a[y * COLS + x];
    if (x + 1 < COLS) {
      pairs++;
      if (edgeSet(p.edges.e) !== edgeSet(a[y * COLS + x + 1].edges.w)) conflicts++;
    }
    if (y + 1 < ROWS) {
      pairs++;
      if (edgeSet(p.edges.s) !== edgeSet(a[(y + 1) * COLS + x].edges.n)) conflicts++;
    }
  }
}
ok(pairs === (COLS - 1) * ROWS + COLS * (ROWS - 1), `相邻对数不对：${pairs}`);
ok(conflicts === 0, `相邻边冲突 ${conflicts} 对`);

/* 3. 过机检 */
let bad = 0;
for (const p of a) {
  const ra = await validatePlot(p, { registry, plugins });
  if (!ra.ok) bad++;
}
ok(bad === 0, `${bad} 块未过机检（官方件也必须过同一套规则）`);

/* 4. 预算与退线（生成器自己的硬约束） */
const overBudget = a.filter(p => p.budget.tris > 30000 || p.content.length > 200);
ok(overBudget.length === 0, `超预算地块：${overBudget.map(p => p.id).join(',')}`);
const empty = a.filter(p => p.content.length === 0);
ok(empty.length === 0, `空地块：${empty.map(p => p.id).join(',')}`);

/* 5. 不同 seed 必须不同（否则"种子"是假的） */
const other = genRegion({ seed: 43, cols: COLS, rows: ROWS, net: buildEdgeNet(43, COLS, ROWS), registry });
ok(JSON.stringify(other) !== JSON.stringify(a), '换 seed 结果没变（种子没被用上）');

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
