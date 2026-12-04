#!/usr/bin/env node
/**
 * M39 单块生成器单测（L1 unit）
 *
 * 覆盖：
 *  1. 单块口径：编号 = y×32+x+1、origin = (x,z)×64、四边/内容与区域生成器逐字节一致、
 *     同 seed 可复现、换 seed 必不同
 *  2. 过机检：seed 42 的几块过 validate-plot；预算 / 资产登记 / 2m 退线自洽
 *  3. CLI：--seed / --at / --out / --check 解析与边界报错、两种落盘方式、
 *     落盘回读字节一致、契约零改动、QUEUE 登记
 *
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 * 第 3 组会写 tmp/m39-gen-plot/ 并自行清理，不污染仓库。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildEdgeNet } from '../../gen/edgenet.mjs';
import { genRegion } from '../../gen/plot.mjs';
import { validatePlot, loadRegistry, loadPlugins } from '../../validate-plot.mjs';
import {
  WORLD_COLS, MAX_SEQ, DEFAULT_SEED, DEFAULT_DOMAIN, DEFAULT_OUT,
  parseAt, parseSeed, parseArgs, buildPlot, serialize, digest, outPathOf, checkPlot, run,
} from '../../cli/gen-plot.mjs';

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
const QUIET = { log() {}, error() {} };

const registry = loadRegistry();
const plugins = await loadPlugins();
const SCHEMA = readJson('plot.schema.json');
const BASELINE = readJson('test/contract-baseline.json');
const REGISTRY = readJson('assets.registry.json');

/* ── 组 1：单块口径与可复现 ─────────────────────── */
eq(WORLD_COLS, 32, '世界 32 列（与 world-tiles 同源）');
eq(MAX_SEQ, 9999, '编号上限 9999（p-XXXX 只装四位）');
eq(DEFAULT_SEED, 42, '默认 seed 42');
eq(DEFAULT_DOMAIN, 'city-01', '默认域 city-01');
eq(DEFAULT_OUT, 'tmp/gen-plot', '默认落盘目录 tmp/gen-plot');

const p00 = buildPlot({ seed: 42, x: 0, y: 0, registry });
eq(p00.id, 'city-01/p-0001', '(0,0) 编号 p-0001');
deepEq(p00.origin, { x: 0, z: 0 }, '(0,0) 原点');
eq(p00.schema, 'flux.plot/1', 'schema 为 flux.plot/1');
eq(p00.size.w, 64, '地块宽 64');
eq(p00.size.h, 64, '地块高 64');

const p32 = buildPlot({ seed: 42, x: 3, y: 2, registry });
eq(p32.id, 'city-01/p-0068', '(3,2) 编号 = 2×32+3+1 = p-0068');
deepEq(p32.origin, { x: 192, z: 128 }, '(3,2) 原点 = 坐标×64');

const pEast = buildPlot({ seed: 42, x: 31, y: 7, registry });
eq(pEast.id, 'city-01/p-0256', '(31,7) 编号 p-0256（东边界也取得到）');
deepEq(pEast.origin, { x: 31 * 64, z: 7 * 64 }, '(31,7) 原点');

const t1 = serialize(p32);
const t2 = serialize(buildPlot({ seed: 42, x: 3, y: 2, registry }));
eq(t1, t2, '同 seed 同坐标两次生成逐字节一致');
eq(digest(t1), digest(t2), '同 seed 两次 sha256 一致');
eq(digest(t1).length, 64, 'sha256 为 64 位 hex');
ok(t1.endsWith('\n'), '序列化以换行收尾（与区域生成器同形）');
eq(JSON.parse(t1).id, 'city-01/p-0068', '序列化结果可被 JSON 解析');
ok(t1 !== serialize(buildPlot({ seed: 43, x: 3, y: 2, registry })), '换 seed 字节不同（种子真的被用上）');
ok(t1 !== serialize(buildPlot({ seed: 42, x: 4, y: 2, registry })), '换坐标字节不同');

// 与区域生成器同源：同一 (seed, x, y) 的四边、内容、编号逐字节一致
const REGION_ROWS = 3;
const net = buildEdgeNet(42, WORLD_COLS, REGION_ROWS);
const region = genRegion({ seed: 42, cols: WORLD_COLS, rows: REGION_ROWS, net, registry });
eq(region.length, WORLD_COLS * REGION_ROWS, '区域生成器产出 32×3 块');
for (const [x, y] of [[0, 0], [3, 2], [31, 2]]) {
  const one = buildPlot({ seed: 42, x, y, registry });
  eq(serialize(one), serialize(region[y * WORLD_COLS + x]), `单块 (${x},${y}) 与区域生成器同坐标逐字节一致`);
}

/* ── 组 2：过机检与生成器自留额度 ───────────────── */
for (const [x, y] of [[0, 0], [1, 2], [3, 3]]) {
  const p = buildPlot({ seed: 42, x, y, registry });
  const ra = await validatePlot(p, { registry, plugins });
  ok(ra.ok, `(${x},${y}) 过机检${ra.ok ? '' : '：' + ra.errors.map(e => e.code + ' ' + e.msg).join('；')}`);
}

const pv = buildPlot({ seed: 42, x: 3, y: 2, registry });
const direct = await checkPlot(pv, { registry, plugins });
ok(direct.ok, 'checkPlot 与 validatePlot 同判（官方不享受特权）');
eq(direct.errors.length, 0, 'checkPlot 零错误');

ok(Number.isInteger(pv.budget.tris) && pv.budget.tris >= 0 && pv.budget.tris <= 28000,
  '三角预算在生成器自留额度内（≤28000 < 契约 30000）');
ok(Number.isInteger(pv.budget.draws) && pv.budget.draws <= 12, 'draws ≤ 12');
ok(Array.isArray(pv.content) && pv.content.length <= 120, '内容件数 ≤ 120（契约 200）');
eq(pv.content.filter(c => !registry.has(c.asset)).length, 0, '内容资产全部在注册表内');
eq(pv.content.filter(c => c.kind !== 'road' && c.kind !== 'surface' && Array.isArray(c.pos))
  .filter(c => c.pos[0] < 2 || c.pos[0] > 62 || c.pos[2] < 2 || c.pos[2] > 62).length, 0,
  '实体内容落在 2m 退线内');
eq(pv.content.filter(c => Array.isArray(c.tiles) && registry.has(c.asset)
  && (c.tiles[0] !== registry.get(c.asset).tiles[0] || c.tiles[1] !== registry.get(c.asset).tiles[1])).length, 0,
  '占格与注册表逐件一致');

/* ── 组 3：CLI 参数、落盘与契约 ─────────────────── */
deepEq(parseAt('3,2'), { x: 3, y: 2, domain: null }, '--at x,y');
deepEq(parseAt('0:0'), { x: 0, y: 0, domain: null }, '--at 也吃冒号分隔');
deepEq(parseAt('city-01/p-0068'), { x: 3, y: 2, domain: 'city-01' }, '--at 地块号反解坐标与域');
throws(() => parseAt('32,0'), 'x 超出 32 列时抛错');
throws(() => parseAt('1'), '缺一个坐标时抛错');
throws(() => parseAt('1,2,3'), '多一个坐标时抛错');
throws(() => parseAt('city-01/p-0000'), '地块号 0000 抛错');
throws(() => parseAt('city-01/p-10000'), '五位序号抛错');
throws(() => parseSeed('-1'), 'seed 负数抛错');
throws(() => parseSeed('abc'), 'seed 非数字抛错');
throws(() => parseSeed('4294967296'), 'seed 超 uint32 抛错');
eq(parseSeed('7'), 7, 'seed 正常取值');

const a1 = parseArgs(['--seed', '7', '--at', '3,2', '--out', 'tmp/o.json', '--check']);
eq(a1.seed, 7, '--seed 空格形式');
eq(a1.x, 3, '--at 的 x');
eq(a1.y, 2, '--at 的 y');
eq(a1.domain, 'city-01', '缺省域 city-01');
eq(a1.out, 'tmp/o.json', '--out 取值');
eq(a1.check, true, '--check 开关');
eq(a1.help, false, '非 help 调用');
const a2 = parseArgs(['--seed=9', '--at=city-01/p-0068', '--domain=city-01']);
eq(a2.seed, 9, '--seed= 形式');
eq(a2.x, 3, '--at= 地块号取值');
eq(a2.domain, 'city-01', '--at 地块号带出域');
throws(() => parseArgs(['--at', 'city-01/p-0068', '--domain', 'city-02']), '--at 与 --domain 冲突时抛错');
throws(() => parseArgs(['--bogus', '1']), '未知开关抛错');
throws(() => parseArgs(['--seed']), '缺取值抛错');
eq(parseArgs([]).out, DEFAULT_OUT, '缺省 --out 用默认目录');
eq(parseArgs([]).seed, DEFAULT_SEED, '缺省 --seed 用默认值');
eq(parseArgs(['--help']).help, true, '--help 可识别');

ok(outPathOf('tmp/a.json', p32).endsWith(path.join('tmp', 'a.json')), '--out 以 .json 结尾按文件写');
ok(outPathOf('tmp/m39-dir', p32).endsWith(path.join('tmp', 'm39-dir', 'city-01__p-0068.json')),
  '--out 为目录时按 <domain>__p-XXXX.json 命名');

const TMP = path.join(ROOT, 'tmp', 'm39-gen-plot');
fs.rmSync(TMP, { recursive: true, force: true });

const rep = await run(['--seed', '42', '--at', '3,2', '--out', path.join('tmp', 'm39-gen-plot'), '--check'], QUIET);
eq(rep.ok, true, '--check 全绿（同 seed 复现 + 机检 + 回读）');
ok(rep.reproducible, 'run 报告同 seed 复现一致');
eq(rep.checked, true, 'run 报告做过机检');
ok(rep.machine && rep.machine.ok, 'run 机检通过');
eq(rep.id, 'city-01/p-0068', 'run 报告地块号');
eq(rep.readBack, true, 'run 报告落盘回读一致');

const dirFile = path.join(TMP, 'city-01__p-0068.json');
ok(fs.existsSync(dirFile), '目录式落盘生成 city-01__p-0068.json');
const bytes = fs.readFileSync(dirFile, 'utf8');
eq(bytes, t1, '盘上字节 = 同参数直接生成的字节');
eq(digest(bytes), rep.hash, 'run 的 sha256 与盘上字节一致');
eq(rep.bytes, Buffer.byteLength(bytes, 'utf8'), 'run 的字节数 = 盘上文件大小');

const rep2 = await run(['--seed', '42', '--at', '3,2', '--out', path.join('tmp', 'm39-gen-plot', 'single.json'), '--check'], QUIET);
eq(rep2.ok, true, '文件式 --out 自检全绿');
const singleFile = path.join(TMP, 'single.json');
ok(fs.existsSync(singleFile), '--out 以 .json 结尾时生成单文件');
eq(fs.readFileSync(singleFile, 'utf8'), bytes, '两种落盘方式字节一致（同 seed）');

const rep3 = await run(['--seed', '43', '--at', '3,2', '--out', path.join('tmp', 'm39-gen-plot', 'seed43.json')], QUIET);
eq(rep3.ok, true, '不带 --check 也能落盘');
ok(fs.readFileSync(path.join(TMP, 'seed43.json'), 'utf8') !== bytes, '换 seed 后盘上内容不同');

// 机检闸不是摆设：把一件资产改成未登记 id，必须被 A301 拦下
const ghost = JSON.parse(JSON.stringify(pv));
ok(ghost.content.length > 0, '(3,2) 生成的内容非空（下面换 asset 才有意义）');
if (ghost.content.length) ghost.content[0].asset = 'ghost-99';
const badCheck = await checkPlot(ghost, { registry, plugins });
ok(!badCheck.ok, '未登记资产被机检判红');
ok(badCheck.errors.some(e => e.code === 'A301'), '错误码为 A301（资产未登记）');

fs.rmSync(TMP, { recursive: true, force: true });
ok(!fs.existsSync(TMP), '临时目录已清理');

const CLI = readText('cli/gen-plot.mjs');
for (const flag of ['--seed', '--at', '--out', '--check']) ok(CLI.includes(flag), 'CLI 支持 ' + flag);
ok(CLI.includes('parseAt'), 'CLI 导出 parseAt');
ok(CLI.includes('buildPlot'), 'CLI 导出 buildPlot');
ok(CLI.includes("from '../gen/plot.mjs'"), 'CLI 复用 gen/plot.mjs（不是另一套生成逻辑）');
ok(CLI.includes("from '../gen/edgenet.mjs'"), 'CLI 复用 gen/edgenet.mjs 的边网');
ok(CLI.includes("from '../validate-plot.mjs'"), 'CLI 复用 validate-plot 机检');
ok(!/Math\.random\(|new Date\(|Date\.now\(/.test(CLI), 'CLI 无随机源与时钟（字节可复现）');
ok(!/Math\.random\(|new Date\(|Date\.now\(/.test(readText('gen/plot.mjs')), '生成地基同样无随机源与时钟');

const QUEUE = readText('work/loop/QUEUE.md');
ok(/M39[^\n]*cli\/gen-plot\.mjs/.test(QUEUE), 'QUEUE 的 M39 行指向 cli/gen-plot.mjs');
ok(/M39[^\n]*--seed[^\n]*--at[^\n]*--out[^\n]*--check/.test(QUEUE), 'QUEUE 的 M39 行写明四个开关');
ok(/M39 第 47 轮记录/.test(QUEUE), 'QUEUE 有 M39 第 47 轮记录');

eq(SCHEMA.$id, 'https://flux.world/schemas/flux.plot/1', 'plot schema $id 未变');
eq(SCHEMA.additionalProperties, false, 'plot schema 仍拒绝未知字段');
eq((SCHEMA.required || []).length, 10, 'plot schema 必填项仍为 10');
const ids = new Set(REGISTRY.assets.map(a => a.id));
eq((BASELINE.assetIds || []).filter(id => !ids.has(id)).length, 0, '资产注册表 id 一个未删');
ok(!JSON.stringify(SCHEMA).includes('gen-plot'), '生成器没有往 plot schema 里塞字段');

/* ── 汇总 ───────────────────────────────────────── */
for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
