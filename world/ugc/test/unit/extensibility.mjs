#!/usr/bin/env node
/**
 * 可扩展性测试（L1 unit）
 *
 * 这一组回答一个问题：**加东西时会不会漏改另一处**。
 * UGC 工具是"契约 + 规则 + 编辑器 + 页面脚本"四份东西拼起来的，最容易出现的不是崩溃，
 * 而是"加了资产没登记 / 加了规则没挂载 / 加了脚本没加载"这种静默漂移。
 *
 * 覆盖：
 *   1. 资产白名单双向一致（assets.js ↔ assets.registry.json）
 *   2. 每条规则文件都被 validate-plot 的 PLUGIN_FILES 挂载
 *   3. demo/js 下每个脚本都被 index.html 加载，且 index.html 不引用不存在的脚本
 *   4. schema 的 $id 能被 rules/constants.mjs 的 KNOWN_SCHEMAS 认识
 *   5. 注册表条目自带 tiles / place（少了就会在规则侧静默降级）
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const read = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');

let pass = 0;
const failures = [];
const ok = (cond, msg) => { if (cond) pass++; else failures.push(msg); };
const eq = (a, b, msg) => { if (Object.is(a, b)) pass++; else failures.push(`${msg}（实际 ${String(a)}，期望 ${String(b)}）`); };
const sorted = (arr) => arr.slice().sort();

/* ── 1. 资产白名单双向一致 ───────────────────────── */
const registry = JSON.parse(read('assets.registry.json'));
const regIds = sorted((registry.assets || []).map(a => a.id));
const assetsSrc = read('demo/js/assets.js');
const assetIds = sorted([...assetsSrc.matchAll(/id:\s*'([a-z0-9-]+)'/g)].map(m => m[1]));

const onlyReg = regIds.filter(id => !assetIds.includes(id));
const onlyAssets = assetIds.filter(id => !regIds.includes(id));
ok(onlyReg.length === 0, `注册表里有编辑器不认识的资产：${onlyReg.join(',')}（加资产必须两边同时加）`);
ok(onlyAssets.length === 0, `编辑器里有注册表未登记的资产：${onlyAssets.join(',')}（未登记资产会被 A301 判负）`);
ok(regIds.length >= 20, `注册表资产数异常偏少：${regIds.length}`);

// 家具必须在注册表里标 indoor：否则 A304/A305 两条规则对它会静默跳过（fail-open），
// 把家具摆到地块上也不会被判负。这是"编辑器认为是室内、规则认为是室外"的典型漂移。
const furnitureIds = assetsSrc.split('\n')
  .filter(line => /cat:\s*'家具'/.test(line))
  .map(line => (line.match(/id:\s*'([a-z0-9-]+)'/) || [])[1])
  .filter(Boolean);
const notIndoor = furnitureIds.filter(id => {
  const a = (registry.assets || []).find(x => x.id === id);
  return !a || !Array.isArray(a.place) || !a.place.includes('indoor');
});
ok(furnitureIds.length >= 8, `assets.js 里家具条目异常偏少：${furnitureIds.length}`);
ok(notIndoor.length === 0, `家具在注册表里没标 indoor：${notIndoor.join(',')}（A304/A305 会对它们失效）`);

// 每条都要有 tiles：A302 的占格一致性依赖它，缺了就静默跳过
const noTiles = (registry.assets || []).filter(a => !Array.isArray(a.tiles));
ok(noTiles.length === 0, `注册表条目缺 tiles：${noTiles.map(a => a.id).join(',')}`);

/* ── 2. 规则插件都被挂载 ─────────────────────────── */
const ruleFiles = fs.readdirSync(path.join(ROOT, 'rules'))
  .filter(f => f.endsWith('.mjs') && f !== 'constants.mjs');
const validatorSrc = read('validate-plot.mjs');
const notMounted = ruleFiles.filter(f => !validatorSrc.includes(`'${f}'`) && !validatorSrc.includes(`"${f}"`));
ok(notMounted.length === 0, `规则文件没挂到 PLUGIN_FILES：${notMounted.join(',')}（写了规则但永远不执行）`);
ok(ruleFiles.length >= 4, `规则文件数异常偏少：${ruleFiles.length}`);

/* ── 3. 页面脚本与磁盘文件一一对应 ───────────────── */
const html = read('demo/index.html');
const htmlScripts = [...html.matchAll(/<script[^>]+src="js\/([^"]+)"/g)].map(m => m[1]);
const diskScripts = fs.readdirSync(path.join(ROOT, 'demo/js')).filter(f => f.endsWith('.js'));
const missingOnDisk = htmlScripts.filter(f => !diskScripts.includes(f));
// 允许"库文件"暂不进页面：它们是给后续模块用的纯逻辑库，已有单测，删了反而丢判据
const LIB_ONLY = new Set(['plot-store.js']);
const neverLoaded = diskScripts.filter(f => !htmlScripts.includes(f) && !LIB_ONLY.has(f));

ok(missingOnDisk.length === 0, `index.html 引用了不存在的脚本：${missingOnDisk.join(',')}`);
ok(neverLoaded.length === 0, `demo/js 下有文件从未被页面加载：${neverLoaded.join(',')}（死代码或忘了接线）`);

// 加载顺序：core.js 必须最先，ui.js 必须最后（ui 末尾挂 window.load）
// 加载顺序：world-units.js（单位表）→ core.js（读表）→ … → ui.js（末尾挂 window.load）
eq(htmlScripts[0], 'world-units.js', 'world-units.js 必须第一个加载（core.js 依赖它）');
eq(htmlScripts[1], 'core.js', 'core.js 必须第二个加载');
eq(htmlScripts[htmlScripts.length - 1], 'ui.js', 'ui.js 必须最后加载');

/* ── 4. schema 版本被引擎认识 ───────────────────── */
const schema = JSON.parse(read('plot.schema.json'));
const constantsSrc = read('rules/constants.mjs');
const known = (constantsSrc.match(/KNOWN_SCHEMAS\s*=\s*\[([^\]]*)\]/) || [, ''])[1];
const schemaVer = (String(schema.$id || '').split('/schemas/')[1]) || '';
ok(schemaVer !== '', 'plot.schema.json 缺少可解析的 $id');
ok(known.includes(schemaVer), `schema 版本「${schemaVer}」不在 KNOWN_SCHEMAS 里（引擎会当成未知版本）`);

/* ── 5. 页面结构自洽（扩展 UI 时最容易漏） ────────── */
ok(/id="assetGrid"/.test(html), '素材抽屉缺少 #assetGrid（新资产将无处渲染）');
ok(/id="catTabs"/.test(html), '素材抽屉缺少 #catTabs（分类无法扩展）');
ok(/id="inspSel"/.test(html) && /id="inspPlot"/.test(html), '检查器缺容器（新增可选字段会无处显示）');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
console.log(`${pass} passed · ${failures.length} failed · ${pass + failures.length} total`);
process.exitCode = failures.length ? 1 : 0;
