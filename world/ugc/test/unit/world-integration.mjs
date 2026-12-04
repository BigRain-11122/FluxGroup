#!/usr/bin/env node
/**
 * 接入层测试（L1 unit）：UGC → 硅基世界的两条投影
 *
 * 断言三件事：
 *   1. 事件投影只发协议已有的 15 类中的那 4 类，且每行字段齐全
 *   2. 坏地块必须出 GATE_BLOCK（不许"看起来都通过"）
 *   3. 参观面投影**绝不含 content / author**（脱敏律，协议 §六）
 */
import { buildEdgeNet } from '../../gen/edgenet.mjs';
import { genRegion } from '../../gen/plot.mjs';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';
import { projectEvents, EVENT_TYPES, ZONES } from '../../tools/emit-world-events.mjs';
import { projectCity } from '../../tools/export-city-plots.mjs';

let pass = 0;
const failures = [];
const ok = (c, m) => { if (c) pass++; else failures.push(m); };

const registry = loadRegistry();
const plugins = await loadPlugins();
const plots = genRegion({ seed: 7, cols: 2, rows: 2, net: buildEdgeNet(7, 2, 2), registry });

/* 1. 事件投影 */
const rows = await projectEvents(plots, { registry, plugins, zone: 'gaming', ts: '2026-12-03T00:00:00Z' });
const REQ = ['ts_utc', 'type', 'actor', 'repo', 'zone', 'summary'];
ok(rows.length > 0, '事件投影没有任何输出');
ok(rows.every(r => REQ.every(k => typeof r[k] === 'string' && r[k].length > 0)), '事件行缺必填字段');
ok(rows.every(r => EVENT_TYPES.includes(r.type)), '出现了协议外的事件类型');
ok(rows.every(r => ZONES.includes(r.zone)), 'zone 不在枚举内');
ok(rows.filter(r => r.type === 'GATE_PASS').length === 4, '4 块应各出 1 条 GATE_PASS');
ok(rows.some(r => r.type === 'LINE_OPEN'), '全区通过时应出 LINE_OPEN');

/* 2. 坏地块必须被拦 */
const broken = JSON.parse(JSON.stringify(plots));
broken[0].content[0].asset = 'not-registered-asset';
const rows2 = await projectEvents(broken, { registry, plugins, zone: 'quant' });
ok(rows2.some(r => r.type === 'GATE_BLOCK'), '坏地块没有出 GATE_BLOCK（脱敏/判据失效）');
ok(!rows2.some(r => r.type === 'LINE_OPEN'), '有坏地块时不该出 LINE_OPEN');

/* 3. 参观面投影：不许带内容与作者 */
const city = projectCity(plots, { zone: 'gaming' });
ok(city.plots.length === 4, '参观面块数不对');
ok(city.plots.every(p => !('content' in p) && !('author' in p)), '参观面带出了 content/author（违反脱敏律）');
ok(city.plots.every(p => typeof p.activity === 'number' && p.activity >= 0 && p.activity <= 1), 'activity 不在 0..1');
ok(city.plots.every(p => Array.isArray(p.tiles) && p.tiles.length === 2), 'tiles 形状不对');

/* 4. 与机检口径一致：投影里 ok 的块必须真的过机检 */
let mismatch = 0;
for (const p of plots) {
  const ra = await validatePlot(p, { registry, plugins });
  if (!ra.ok) mismatch++;
}
ok(mismatch === 0, `${mismatch} 块在投影时通过、直接机检却不通过（两套口径）`);

for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
