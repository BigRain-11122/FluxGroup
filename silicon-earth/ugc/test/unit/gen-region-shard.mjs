#!/usr/bin/env node
/**
 * M40 区域 manifest + 2×2 扇区 shard 单测（L1 unit）
 *
 * 覆盖：
 *  1. 扇区口径：2×2 切分、扇区计数、shard 命名；每块在 manifest 恰好一次、
 *     在分片里恰好一次；重复 / 缺件会被 auditManifest 抓住
 *  2. 数据面：整片与 genRegion 逐字节一致、每块过机检、扇区接缝两侧边一致、
 *     逐块哈希与整片哈希对账
 *  3. 落盘：run --check 四面自检（复现 / 机检 / 恰好一次 / 回读）、
 *     manifest 与 shard 文件内容 / 计数 / 哈希三方对账、临时目录自清理
 *  4. CLI 与契约：参数解析与边界报错、manifest 路径解析、schema / 注册表零改动、QUEUE 登记
 *
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 * 第 3 组会写 tmp/m40-region-shard/ 并自行清理，不污染仓库。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildEdgeNet } from '../../gen/edgenet.mjs';
import { genRegion } from '../../gen/plot.mjs';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';
import { DEFAULT_SEED, serialize, digest } from '../../cli/gen-plot.mjs';
import {
  SECTOR_SIZE, DEFAULT_COLS, DEFAULT_ROWS, DEFAULT_SECTOR, DEFAULT_OUT,
  MANIFEST_SCHEMA, SHARD_SCHEMA,
  parseSeed, parseArgs, sectorOf, sectorCounts, shardIdOf, shardFileOf,
  buildRegion, planShards, buildManifest, serializeShard, serializeManifest,
  manifestPathOf, auditManifest, auditSeams, run,
} from '../../cli/gen-region-shard.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');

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
function deepEq(actual, expected, msg) {
  const a = JSON.stringify(actual), b = JSON.stringify(expected);
  if (a === b) pass++;
  else failures.push(`${msg}（实际 ${a}，期望 ${b}）`);
}
function throws(fn, msg) {
  try { fn(); ok(false, msg + '（未抛错）'); } catch { pass++; }
}
function readJson(file) {
  return JSON.parse(fs.readFileSync(path.join(ROOT, file), 'utf8'));
}
function readText(file) {
  return fs.readFileSync(path.join(ROOT, file), 'utf8');
}
function clone(v) {
  return JSON.parse(JSON.stringify(v));
}
const QUIET = { log() {}, error() {} };

const registry = loadRegistry();
const plugins = await loadPlugins();
const SCHEMA = readJson('plot.schema.json');
const BASELINE = readJson('test/contract-baseline.json');
const REGISTRY = readJson('assets.registry.json');

/* ── 组 1：扇区口径与「恰好一次」 ───────────────── */
eq(SECTOR_SIZE, 2, '扇区边长 2（2×2 地块一块 shard）');
eq(DEFAULT_SECTOR, 2, '默认扇区边长 2');
eq(DEFAULT_COLS, 32, '默认列数 32（与世界栅格同宽）');
eq(DEFAULT_ROWS, 8, '默认行数 8');
eq(DEFAULT_OUT, 'tmp/gen-region-shard', '默认落盘目录');
eq(MANIFEST_SCHEMA, 'flux.region.manifest/1', 'manifest schema 固定');
eq(SHARD_SCHEMA, 'flux.region.sector/1', 'shard schema 固定');

deepEq(sectorOf(0, 0), { sx: 0, sy: 0 }, '(0,0) 在 sector-0-0');
deepEq(sectorOf(1, 1), { sx: 0, sy: 0 }, '(1,1) 仍在 sector-0-0');
deepEq(sectorOf(2, 0), { sx: 1, sy: 0 }, '(2,0) 跨到 sector-1-0');
deepEq(sectorOf(3, 5), { sx: 1, sy: 2 }, '(3,5) 在 sector-1-2');
deepEq(sectorOf(4, 5, 3), { sx: 1, sy: 1 }, '可注入扇区边长 3');
deepEq(sectorCounts(32, 8, 2), { cols: 16, rows: 4 }, '32×8 区域 = 16×4 个扇区');
deepEq(sectorCounts(5, 3, 2), { cols: 3, rows: 2 }, '5×3 区域向上取整 = 3×2 个扇区');
eq(shardIdOf(1, 2), 'sector-1-2', 'shard id 带扇区坐标');
eq(shardFileOf(1, 2), 'sector-1-2.json', 'shard 文件名 = <id>.json');

const small = buildRegion({ seed: 42, cols: 4, rows: 4, registry });
const smallPlan = planShards(small, 4, 4, 2);
eq(smallPlan.shards.length, 4, '4×4 区域切出 4 个扇区');
ok(smallPlan.shards.every(s => s.plots.length === 4), '4×4 区域每个扇区 4 块（边界刚好整除）');
eq(smallPlan.entries.length, 16, 'manifest 逐块指针 16 条');
eq(new Set(smallPlan.entries.map(e => e.id)).size, 16, '16 条指针 id 互不相同');

const smallManifest = buildManifest({
  seed: 42, domain: 'city-01', cols: 4, rows: 4, size: 2, plots: small, plan: smallPlan,
});
eq(smallManifest.plots.length, 16, 'manifest 里 16 条逐块记录');
const listedCount = new Map();
for (const e of smallManifest.plots) listedCount.set(e.id, (listedCount.get(e.id) || 0) + 1);
eq([...listedCount.values()].filter(n => n !== 1).length, 0, '每块在 manifest 里恰好出现一次');
const placedCount = new Map();
for (const s of smallPlan.shards) for (const p of s.plots) placedCount.set(p.id, (placedCount.get(p.id) || 0) + 1);
eq([...placedCount.values()].filter(n => n !== 1).length, 0, '每块在分片里恰好出现一次');
eq(listedCount.size, placedCount.size, 'manifest 与分片的 id 集合大小一致');

const auditOk = auditManifest(smallManifest, smallPlan.shards);
ok(auditOk.ok, 'auditManifest：干净样本通过（无缺、无多、无重复）');
eq(auditOk.plots, 16, 'audit 报 16 块');
eq(auditOk.shards, 4, 'audit 报 4 个 shard');

const dupManifest = clone(smallManifest);
dupManifest.plots.push(clone(dupManifest.plots[0]));
dupManifest.counts.plots = dupManifest.plots.length;
const dupAudit = auditManifest(dupManifest, smallPlan.shards);
ok(!dupAudit.ok, '重复一条指针 → audit 判红');
ok(dupAudit.problems.some(p => p.includes('manifest 里') && p.includes('次')), '问题点名为「manifest 里出现 N 次」');

const shortShards = clone(smallPlan.shards);
shortShards[0].plots.pop();
const missingAudit = auditManifest(smallManifest, shortShards);
ok(!missingAudit.ok, '分片少一块 → audit 判红');
ok(missingAudit.problems.some(p => p.includes('manifest 有、分片无')), '问题点名为「manifest 有、分片无」');

const movedShards = clone(smallPlan.shards);
movedShards[1].plots.push(movedShards[0].plots.pop());
const movedAudit = auditManifest(smallManifest, movedShards);
ok(!movedAudit.ok, '地块被挪到别的扇区 → audit 判红');
ok(movedAudit.problems.some(p => p.includes('不在它自称的扇区')), '问题点名为「不在它自称的扇区」');

// 非整除边界：5×3 → 3×2 个扇区，右列 / 下行不满
const odd = buildRegion({ seed: 42, cols: 5, rows: 3, registry });
const oddPlan = planShards(odd, 5, 3, 2);
eq(oddPlan.shards.length, 6, '5×3 区域切出 6 个扇区');
const oddManifest = buildManifest({
  seed: 42, domain: 'city-01', cols: 5, rows: 3, size: 2, plots: odd, plan: oddPlan,
});
eq(oddManifest.counts.plots, 15, '5×3 = 15 块全部进 manifest');
eq(new Set(oddManifest.plots.map(e => e.id)).size, 15, '非整除边界下 id 仍互不相同');
const oddAudit = auditManifest(oddManifest, oddPlan.shards);
ok(oddAudit.ok, '非整除边界下 audit 仍通过（每块恰好一次）');
eq(oddPlan.shards.find(s => s.id === 'sector-2-1').plots.length, 1, '右下角落单块的扇区只装 1 块');
eq(oddPlan.shards.find(s => s.id === 'sector-0-1').plots.length, 2, '最后一行扇区按实有列数装块');

/* ── 组 2：数据面（逐字节 / 机检 / 接缝） ────────── */
const net = buildEdgeNet(42, 4, 4);
const region = genRegion({ seed: 42, domain: 'city-01', cols: 4, rows: 4, net, registry });
eq(region.length, 16, '区域生成器产出 16 块');
eq(serialize(region[5]), serialize(small[5]), '第 6 块与区域生成器逐字节一致');
eq(serialize(region[15]), serialize(small[15]), '最后一块与区域生成器逐字节一致');
ok(small.every((p, i) => serialize(p) === serialize(region[i])), '16 块全部与 genRegion 逐字节一致（同源）');

eq(smallManifest.hash, digest(JSON.stringify(small)), 'manifest.hash 与区域生成器 content hash 同口径');
eq(smallManifest.hash, digest(JSON.stringify(region)), 'manifest.hash 对同一片区域可复算');

const byIdPlot = new Map(small.map(p => [p.id, p]));
ok(smallManifest.plots.every(e => byIdPlot.has(e.id)), 'manifest 指针都落在真实地块上');
ok(smallManifest.plots.every(e => e.hash === digest(serialize(byIdPlot.get(e.id)))),
  '逐块 sha256 与地块正文一致');
ok(smallManifest.plots.every(e => e.bytes === Buffer.byteLength(serialize(byIdPlot.get(e.id)), 'utf8')),
  '逐块字节数与地块正文一致');
ok(smallManifest.plots.every(e => {
  const s = sectorOf(e.x, e.y);
  return e.sector === shardIdOf(s.sx, s.sy);
}), '逐块声明的扇区 = 坐标算出的扇区');

for (const p of small) {
  const ra = await validatePlot(p, { registry, plugins });
  ok(ra.ok, `${p.id} 过机检${ra.ok ? '' : '：' + ra.errors.map(e => e.code + ' ' + e.msg).join('；')}`);
}

const seams = auditSeams(small, 4, 4);
ok(seams.ok, '扇区接缝自检通过（切分没有改边）');
eq(seams.pairs, 24, '4×4 区域相邻边 24 对');
// 专门验扇区边界：x=1 与 x=2 属于不同扇区，边必须仍是同一份
eq(serialize(small[1].edges.e), serialize(small[2].edges.w), '扇区边界 x=1↔2 东西边一致');
eq(serialize(small[3].edges.s), serialize(small[7].edges.n), '扇区边界 y=0↔1 南北边一致');

/* ── 组 3：落盘与回读 ───────────────────────────── */
const TMP = path.join(ROOT, 'tmp', 'm40-region-shard');
fs.rmSync(TMP, { recursive: true, force: true });

const rep = await run(['--seed', '42', '--cols', '4', '--rows', '4', '--out', path.join('tmp', 'm40-region-shard'), '--check'], QUIET);
eq(rep.ok, true, '--check 全绿（复现 + 机检 + 恰好一次 + 回读）');
ok(rep.reproducible, 'run 报告同 seed 复现一致');
eq(rep.checked, true, 'run 报告做过自检');
ok(rep.machine && rep.machine.ok, 'run 机检通过');
ok(rep.audit && rep.audit.ok, 'run 每块恰好一次审计通过');
ok(rep.seams && rep.seams.ok, 'run 扇区接缝一致');
eq(rep.readBack, true, 'run 落盘回读一致');
eq(rep.shards, 4, 'run 报告 4 个 shard');
eq(rep.plots, 16, 'run 报告 16 块');
eq(rep.files, 5, '落盘文件 = 4 个 shard + 1 个 manifest');

const manifestFile = path.join(TMP, 'manifest.json');
ok(fs.existsSync(manifestFile), '生成 manifest.json');
const manifestOnDisk = JSON.parse(fs.readFileSync(manifestFile, 'utf8'));
eq(manifestOnDisk.schema, MANIFEST_SCHEMA, '盘上 manifest schema');
eq(manifestOnDisk.counts.plots, 16, '盘上 manifest counts.plots');
eq(manifestOnDisk.counts.shards, 4, '盘上 manifest counts.shards');
eq(manifestOnDisk.plots.length, 16, '盘上 manifest 16 条逐块记录');
eq(new Set(manifestOnDisk.plots.map(e => e.id)).size, 16, '盘上 manifest id 无重复');
eq(manifestOnDisk.hash, rep.hash, '盘上 manifest hash = run 报告 hash');

const planOnDisk = planShards(small, 4, 4, 2);
const manifestAgain = buildManifest({
  seed: 42, domain: 'city-01', cols: 4, rows: 4, size: 2, plots: small, plan: planOnDisk,
});
eq(fs.readFileSync(manifestFile, 'utf8'), serializeManifest(manifestAgain), '盘上 manifest 字节 = 同参数重建字节');

for (const shard of planOnDisk.shards) {
  const file = path.join(TMP, shard.file);
  ok(fs.existsSync(file), `生成 ${shard.file}`);
  const parsed = JSON.parse(fs.readFileSync(file, 'utf8'));
  eq(parsed.schema, SHARD_SCHEMA, `${shard.id} schema`);
  eq(parsed.id, shard.id, `${shard.id} 自报 id`);
  eq(parsed.count, 4, `${shard.id} 装 4 块（4×4 整除）`);
  eq(parsed.plots.length, 4, `${shard.id} plots 长度与 count 一致`);
  const ids = new Set(manifestOnDisk.plots.filter(e => e.sector === shard.id).map(e => e.id));
  eq(parsed.plots.filter(p => ids.has(p.id)).length, 4, `${shard.id} 的地块与 manifest 指针一一对应`);
  const entry = manifestOnDisk.shards.find(s => s.id === shard.id);
  ok(!!entry, `manifest 有 ${shard.id} 的条目`);
  if (entry) {
    eq(entry.hash, digest(serializeShard(shard)), `${shard.id} 文件哈希与 manifest 记录一致`);
    eq(entry.count, 4, `${shard.id} manifest 记录块数`);
  }
}

const planeCheck = await run(['--seed', '42', '--cols', '2', '--rows', '2', '--out', path.join('tmp', 'm40-region-shard', 'plain'), '--check'], QUIET);
eq(planeCheck.ok, true, '2×2 区域 --check 全绿（单个扇区）');
eq(planeCheck.shards, 1, '2×2 区域只切出 1 个扇区');
const plainShard = JSON.parse(fs.readFileSync(path.join(TMP, 'plain', 'sector-0-0.json'), 'utf8'));
eq(plainShard.count, 4, '单扇区装 4 块');

fs.rmSync(TMP, { recursive: true, force: true });
ok(!fs.existsSync(TMP), '临时目录已清理');

/* ── 组 4：CLI 与契约 ───────────────────────────── */
deepEq(parseArgs([]), {
  help: false, seed: DEFAULT_SEED, cols: DEFAULT_COLS, rows: DEFAULT_ROWS,
  sector: DEFAULT_SECTOR, domain: 'city-01', out: DEFAULT_OUT, check: false,
}, '缺省参数全套默认值');
eq(parseSeed('7'), 7, 'seed 正常取值');
throws(() => parseSeed('-1'), 'seed 负数抛错');
throws(() => parseSeed('4294967296'), 'seed 超 uint32 抛错');

const a1 = parseArgs(['--seed', '7', '--cols', '4', '--rows', '3', '--sector', '3', '--domain', 'city-02', '--out', 'tmp/m.json', '--check']);
eq(a1.seed, 7, '--seed 空格形式');
eq(a1.cols, 4, '--cols 取值');
eq(a1.rows, 3, '--rows 取值');
eq(a1.sector, 3, '--sector 取值（可偏离默认 2）');
eq(a1.domain, 'city-02', '--domain 取值');
eq(a1.check, true, '--check 开关');
const a2 = parseArgs(['--cols=5', '--rows=2', '--sector=2']);
eq(a2.cols, 5, '--cols= 形式');
eq(a2.rows, 2, '--rows= 形式');
throws(() => parseArgs(['--cols', '0']), 'cols=0 抛错');
throws(() => parseArgs(['--cols', '33']), 'cols=33 超出世界 32 列抛错');
throws(() => parseArgs(['--rows', '0']), 'rows=0 抛错');
throws(() => parseArgs(['--sector', '0']), 'sector=0 抛错');
throws(() => parseArgs(['--bogus', '1']), '未知开关抛错');
throws(() => parseArgs(['--seed']), '缺取值抛错');
throws(() => parseArgs(['--domain', 'City 01']), '非法域名抛错');
eq(parseArgs(['--help']).help, true, '--help 可识别');
eq(parseArgs(['--cols', '32', '--rows', '312']).rows, 312, 'rows 上限随 cols 放宽（≤9999 编号）');
throws(() => parseArgs(['--cols', '1', '--rows', '10000']), 'rows 超过编号上限抛错');

ok(manifestPathOf('tmp/m40').endsWith(path.join('tmp', 'm40', 'manifest.json')), '--out 目录 → 目录下 manifest.json');
ok(manifestPathOf('tmp/m40/m.json').endsWith(path.join('tmp', 'm40', 'm.json')), '--out 以 .json 结尾 → 按 manifest 文件名');

const CLI = readText('cli/gen-region-shard.mjs');
for (const flag of ['--seed', '--cols', '--rows', '--sector', '--out', '--check']) ok(CLI.includes(flag), 'CLI 支持 ' + flag);
ok(CLI.includes('auditManifest'), 'CLI 导出 auditManifest（恰好一次审计）');
ok(CLI.includes("from '../gen/plot.mjs'"), 'CLI 复用 gen/plot.mjs（不是另一套生成逻辑）');
ok(CLI.includes("from '../gen/edgenet.mjs'"), 'CLI 复用 gen/edgenet.mjs 的边网');
ok(CLI.includes("from '../validate-plot.mjs'"), 'CLI 复用 validate-plot 机检');
ok(CLI.includes("from './gen-plot.mjs'"), 'CLI 复用 M39 的序列化 / 哈希口径');
ok(!/Math\.random\(|new Date\(|Date\.now\(/.test(CLI), 'CLI 无随机源与时钟（字节可复现）');

const QUEUE = readText('work/loop/QUEUE.md');
ok(/M40[^\n]*cli\/gen-region-shard\.mjs/.test(QUEUE), 'QUEUE 的 M40 行指向 cli/gen-region-shard.mjs');
ok(/M40[^\n]*扇区/.test(QUEUE), 'QUEUE 的 M40 行写明扇区切分');
ok(/M40 第 48 轮记录/.test(QUEUE), 'QUEUE 有 M40 第 48 轮记录');

eq(SCHEMA.$id, 'https://flux.world/schemas/flux.plot/1', 'plot schema $id 未变');
eq(SCHEMA.additionalProperties, false, 'plot schema 仍拒绝未知字段');
eq((SCHEMA.required || []).length, 10, 'plot schema 必填项仍为 10');
const ids = new Set(REGISTRY.assets.map(a => a.id));
eq((BASELINE.assetIds || []).filter(id => !ids.has(id)).length, 0, '资产注册表 id 一个未删');
ok(!JSON.stringify(SCHEMA).includes('manifest'), 'shard 生成器没有往 plot schema 里塞字段');
ok(REGISTRY.assets.length >= (BASELINE.assetIds || []).length, '资产注册表只增未减');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
