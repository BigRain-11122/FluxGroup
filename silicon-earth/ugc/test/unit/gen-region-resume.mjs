#!/usr/bin/env node
/**
 * M41 区域 shard 生成器断点续跑单测（L1 unit）
 *
 * 覆盖：
 *  1. 凭证口径：`.state.json` 字段集固定、无时间戳、同输入逐字节一致；
 *     `readStateFile` 对坏 JSON / 非本 schema / 缺文件一律返回 null；
 *     `sameParams / stateMatches / decideWrite` 的复用与漂移判定
 *  2. 原子写：成功不留 `.tmp`；覆盖成功；tmp 写完、rename 前抛错时
 *     旧文件字节完好、新文件不存在、`.tmp` 被清理
 *  3. 中断 → 续跑：两个中断点（写下个 shard 前 / rename 前）都只留下已完成扇区；
 *     `--resume` 后 resumed / written / stale 计数正确，且 manifest / shard / state
 *     三面与不间断跑**逐字节**一致；已完成再续跑 = 零写入、零改写
 *  4. 漂移自愈：外部改坏 shard、改错凭证参数、残留 `.tmp` → 记 stale 并修回原字节
 *  5. CLI 与契约：`--resume` 解析、源码无随机源与时钟、schema / 注册表既有签名一条未删、QUEUE 登记
 *
 * 输出形如 “N passed · 0 failed · N total”，供 test/run-all.mjs 汇总。
 * 本文件在 tmp/ 下自建临时目录并自行清理，不污染仓库。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  STATE_SCHEMA, TMP_SUFFIX,
  parseArgs, stateFileOf, buildState, serializeState, readStateFile,
  sameParams, stateMatches, decideWrite, writeAtomic, run,
} from '../../cli/gen-region-shard.mjs';
import { digest } from '../../cli/gen-plot.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(__dirname, '..', '..');
const QUIET = { log() {}, error() {} };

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

/** 目录快照：文件名 → 原始字节（逐字节对账用，不经过 JSON 往返） */
function snapshot(dir) {
  const out = {};
  for (const name of fs.readdirSync(dir).sort()) {
    out[name] = fs.readFileSync(path.join(dir, name));
  }
  return out;
}
function sameBytes(a, b, msg) {
  const ka = Object.keys(a).sort(), kb = Object.keys(b).sort();
  ok(ka.join('|') === kb.join('|'), `${msg}：文件清单一致`);
  let bad = 0;
  for (const k of ka) {
    if (!b[k] || Buffer.compare(a[k], b[k]) !== 0) bad++;
  }
  eq(bad, 0, `${msg}：逐字节一致`);
}
function hasTmp(dir) {
  return fs.readdirSync(dir).some(n => n.endsWith(TMP_SUFFIX));
}

/** 与 tools/judge.mjs 同口径的契约签名（用于「既有字段一条未删」） */
function signature(obj, prefix = '') {
  const out = [];
  if (Array.isArray(obj)) {
    if (obj.length <= 20 && obj.every(x => typeof x !== 'object')) {
      out.push(prefix + '=' + JSON.stringify(obj));
    } else {
      out.push(prefix + '[*]');
    }
    return out;
  }
  if (obj && typeof obj === 'object') {
    for (const k of Object.keys(obj)) {
      out.push(prefix + k);
      out.push(...signature(obj[k], prefix + k + '.'));
    }
  }
  return out;
}

fs.mkdirSync(path.join(ROOT, 'tmp'), { recursive: true });
const sandbox = fs.mkdtempSync(path.join(ROOT, 'tmp', 'm41-resume-'));

/* ── 组 1：凭证口径与落盘决策 ───────────────────── */
const shardA = { id: 'sector-0-0', file: 'sector-0-0.json', plots: [{ id: 'a' }, { id: 'b' }] };
const paramsA = { seed: 42, domain: 'city-01', cols: 4, rows: 4, sector: 2 };
const textA = '{"schema":"x"}\n';
const stA = buildState(shardA, paramsA, textA);

eq(STATE_SCHEMA, 'flux.region.sector.state/1', '凭证 schema 固定');
eq(TMP_SUFFIX, '.tmp', '原子写临时后缀 = .tmp');
eq(stateFileOf('sector-1-2'), 'sector-1-2.state.json', '字符串入参 → <id>.state.json');
eq(stateFileOf(shardA), 'sector-0-0.state.json', '对象入参取 id → <id>.state.json');

deepEq(Object.keys(stA).sort(),
  ['bytes', 'count', 'done', 'file', 'hash', 'id', 'params', 'schema'],
  '凭证字段集合固定 8 项');
eq(stA.schema, STATE_SCHEMA, '凭证自报 schema');
eq(stA.id, shardA.id, '凭证记 shard id');
eq(stA.file, shardA.file, '凭证记 shard 文件名');
eq(stA.count, 2, '凭证记块数');
eq(stA.hash, digest(textA), '凭证哈希 = 分片字节 sha256');
eq(stA.bytes, Buffer.byteLength(textA, 'utf8'), '凭证记字节数');
eq(stA.done, true, '凭证标记已完成');
deepEq(stA.params, paramsA, '凭证参数签名 = seed/domain/cols/rows/sector');
eq(serializeState(stA), serializeState(buildState(shardA, { ...paramsA }, textA)),
  '同输入凭证序列化逐字节一致');
ok(serializeState(stA).endsWith('\n'), '凭证以换行结尾（与地块序列化同形）');
ok(!serializeState(stA).includes('"at"'), '凭证不含时间戳字段');

const stFile = path.join(sandbox, 'roundtrip.state.json');
fs.writeFileSync(stFile, serializeState(stA), 'utf8');
deepEq(readStateFile(stFile), stA, '凭证落盘后可原样读回');
const badJson = path.join(sandbox, 'bad.state.json');
fs.writeFileSync(badJson, '{oops', 'utf8');
eq(readStateFile(badJson), null, '坏 JSON 凭证视为不可复用');
const wrongSchema = path.join(sandbox, 'other.state.json');
fs.writeFileSync(wrongSchema, JSON.stringify({ schema: 'x/2', id: shardA.id }), 'utf8');
eq(readStateFile(wrongSchema), null, '非本 schema 凭证视为不可复用');
eq(readStateFile(path.join(sandbox, 'missing.state.json')), null, '缺凭证返回 null');

ok(sameParams(paramsA, { ...paramsA }), 'sameParams：同参数匹配');
ok(!sameParams(paramsA, { ...paramsA, seed: 7 }), 'sameParams：换 seed 不匹配');
ok(!sameParams(paramsA, { ...paramsA, sector: 4 }), 'sameParams：换 sector 不匹配');
ok(!sameParams(null, paramsA), 'sameParams：缺参数不匹配');
ok(!sameParams({ seed: 42 }, paramsA), 'sameParams：键不全不匹配');

ok(stateMatches(stA, buildState(shardA, { ...paramsA }, textA)), 'stateMatches：同内容匹配');
ok(!stateMatches(stA, buildState(shardA, { ...paramsA, seed: 7 }, textA)), 'stateMatches：参数漂移不匹配');
ok(!stateMatches(stA, buildState(shardA, paramsA, '{"schema":"y"}\n')), 'stateMatches：字节漂移不匹配');
ok(!stateMatches(null, stA), 'stateMatches：缺旧凭证不匹配');

const dOff = decideWrite({ resume: false, onDisk: stA.hash, prev: stA, state: stA });
ok(!dOff.reuse, 'decideWrite：未开 --resume 一律不复用');
const dOk = decideWrite({ resume: true, onDisk: stA.hash, prev: stA, state: stA });
ok(dOk.reuse && dOk.stateOk && !dOk.stale, 'decideWrite：字节与凭证都对 → 复用且不写 state');
const dDrift = decideWrite({ resume: true, onDisk: stA.hash, prev: buildState(shardA, { ...paramsA, seed: 7 }, textA), state: stA });
ok(dDrift.reuse && !dDrift.stateOk && dDrift.stale, 'decideWrite：凭证漂移 → 复用但重写 state 并记 stale');
const dNoPrev = decideWrite({ resume: true, onDisk: stA.hash, prev: null, state: stA });
ok(dNoPrev.reuse && !dNoPrev.stateOk && !dNoPrev.stale, 'decideWrite：缺凭证 → 复用并补写 state（不算漂移）');
const dBytes = decideWrite({ resume: true, onDisk: 'deadbeef', prev: stA, state: stA });
ok(!dBytes.reuse && !dBytes.stale, 'decideWrite：盘上字节不符 → 重写（凭证不可当家）');

/* ── 组 2：原子写 ──────────────────────────────── */
const atomicFile = path.join(sandbox, 'atomic.txt');
writeAtomic(atomicFile, 'hello\n');
eq(fs.readFileSync(atomicFile, 'utf8'), 'hello\n', '原子写：首次写内容正确');
ok(!fs.existsSync(atomicFile + TMP_SUFFIX), '原子写：成功后不留 .tmp');

writeAtomic(atomicFile, 'hello again\n');
eq(fs.readFileSync(atomicFile, 'utf8'), 'hello again\n', '原子写：覆盖旧文件成功');
ok(!fs.existsSync(atomicFile + TMP_SUFFIX), '原子写：覆盖后不留 .tmp');

let killed = false;
try { writeAtomic(atomicFile, 'boom\n', () => { throw new Error('kill'); }); } catch { killed = true; }
ok(killed, '原子写：rename 前被杀时错误上抛');
eq(fs.readFileSync(atomicFile, 'utf8'), 'hello again\n', '原子写：rename 前被杀 → 旧文件字节完好');
ok(!fs.existsSync(atomicFile + TMP_SUFFIX), '原子写：rename 前被杀 → .tmp 被清理');

const freshFile = path.join(sandbox, 'fresh.txt');
killed = false;
try { writeAtomic(freshFile, 'x\n', () => { throw new Error('kill'); }); } catch { killed = true; }
ok(killed, '原子写：新文件写一半被杀同样上抛');
ok(!fs.existsSync(freshFile), '原子写：新文件写一半被杀 → 最终文件不存在');
ok(!fs.existsSync(freshFile + TMP_SUFFIX), '原子写：新文件写一半被杀 → .tmp 被清理');

/* ── 组 3：中断 → 续跑（逐字节对账） ─────────────── */
const ARGS = ['--seed', '42', '--cols', '4', '--rows', '4', '--out'];
const baseDir = path.join(sandbox, 'base');
const base = await run([...ARGS, baseDir, '--check'], QUIET);
eq(base.ok, true, '不间断跑 --check 全绿');
eq(base.shards, 4, '4×4 区域切出 4 个 shard');
eq(base.plots, 16, '4×4 区域 = 16 块');
eq(base.files, 5, '报告落盘文件 = 4 shard + manifest');
eq(base.stateFiles, 4, '报告落盘凭证 = 4 个 .state.json');
eq(base.readBack, true, '不间断跑落盘回读一致');
eq(base.stateBack, true, '不间断跑凭证回读一致');
eq(base.manifestReused, false, '空目录首跑必须写 manifest');
eq(fs.readdirSync(baseDir).length, 9, '目录里 = 5 产物 + 4 凭证');
ok(!hasTmp(baseDir), '不间断跑后目录没有 .tmp');
const baseSnap = snapshot(baseDir);

// 3a：写第 2 个 shard 前被杀
const dirA = path.join(sandbox, 'resume-a');
let killedA = false;
try {
  await run([...ARGS, dirA], QUIET, {
    beforeShard: ({ index }) => { if (index === 1) throw new Error('killed'); },
  });
} catch { killedA = true; }
ok(killedA, '写第 2 个 shard 前中断：run 抛错');
deepEq(fs.readdirSync(dirA).sort(), ['sector-0-0.json', 'sector-0-0.state.json'],
  '中断后只留第 1 个 shard + 凭证');
ok(!fs.existsSync(path.join(dirA, 'manifest.json')), '中断后没有 manifest');
ok(!hasTmp(dirA), '中断后没有残留 .tmp');

const repA = await run([...ARGS, dirA, '--resume', '--check'], QUIET);
eq(repA.ok, true, '续跑 --check 全绿');
eq(repA.resume.resumed, 1, '续跑复用 1 个 shard');
eq(repA.resume.written, 3, '续跑只重写 3 个未完成 shard');
eq(repA.resume.stale, 0, '干净中断不记漂移');
eq(repA.stateFiles, 4, '续跑后 4 个凭证齐全');
eq(repA.readBack, true, '续跑落盘回读一致');
eq(repA.stateBack, true, '续跑凭证回读一致');
sameBytes(baseSnap, snapshot(dirA), '中断→续跑与不间断跑');

const repA2 = await run([...ARGS, dirA, '--resume', '--check'], QUIET);
eq(repA2.resume.resumed, 4, '已完成再续跑：4 个 shard 全部复用');
eq(repA2.resume.written, 0, '已完成再续跑：零写入');
eq(repA2.manifestReused, true, '已完成再续跑：manifest 字节未变不重写');
sameBytes(baseSnap, snapshot(dirA), '幂等续跑后字节不变');

// 3b：tmp 已写、rename 前被杀
const dirB = path.join(sandbox, 'resume-b');
let killedB = false;
try {
  await run([...ARGS, dirB], QUIET, {
    afterTmp: ({ file }) => { if (path.basename(file) === 'sector-1-0.json') throw new Error('killed'); },
  });
} catch { killedB = true; }
ok(killedB, 'tmp 写完、rename 前中断：run 抛错');
ok(!fs.existsSync(path.join(dirB, 'sector-1-0.json')), '半截 shard 没有变成最终文件');
ok(!fs.existsSync(path.join(dirB, 'sector-1-0.json' + TMP_SUFFIX)), '半截 shard 的 .tmp 被清理');
ok(!fs.existsSync(path.join(dirB, 'manifest.json')), 'rename 前中断同样没有 manifest');
deepEq(fs.readdirSync(dirB).sort(), ['sector-0-0.json', 'sector-0-0.state.json'],
  'rename 前中断只留已完成的扇区');

const repB = await run([...ARGS, dirB, '--resume'], QUIET);
eq(repB.resume.resumed, 1, 'rename 前中断后续跑复用 1 个 shard');
eq(repB.resume.written, 3, 'rename 前中断后续跑重写 3 个 shard');
eq(repB.resume.stale, 0, 'rename 前中断不算漂移');
sameBytes(baseSnap, snapshot(dirB), 'rename 前中断→续跑与不间断跑');

// 3c：外部漂移 → 自愈
fs.writeFileSync(path.join(dirA, 'sector-0-0.json'), '{"broken":true}\n', 'utf8');
const driftFile = path.join(dirA, 'sector-1-0.state.json');
const drift = JSON.parse(fs.readFileSync(driftFile, 'utf8'));
drift.params.seed = 7;
fs.writeFileSync(driftFile, JSON.stringify(drift, null, 2) + '\n', 'utf8');
fs.writeFileSync(path.join(dirA, 'sector-1-1.json' + TMP_SUFFIX), 'stale\n', 'utf8');

const repC = await run([...ARGS, dirA, '--resume', '--check'], QUIET);
eq(repC.ok, true, '漂移自愈后续跑全绿');
eq(repC.resume.resumed, 3, '漂移场景复用 3 个完好 shard');
eq(repC.resume.written, 1, '漂移场景只重写被改坏的 shard');
eq(repC.resume.stale, 2, '被改坏 shard + 参数漂移凭证 = 2 次漂移');
ok(!hasTmp(dirA), '残留 .tmp 被清扫');
sameBytes(baseSnap, snapshot(dirA), '漂移自愈后与不间断跑逐字节一致');

/* ── 组 4：CLI 与契约 ──────────────────────────── */
ok(!('resume' in parseArgs([])), '缺省参数保持 M40 键集（不含 resume）');
eq(parseArgs(['--resume']).resume, true, '--resume 可识别');
eq(parseArgs(['--resume', '--check']).check, true, '--resume 可与 --check 同开');
eq(parseArgs(['--resume', '--seed', '7']).seed, 7, '--resume 与取值开关可混用');
throws(() => parseArgs(['--resume=1']), '--resume=1 无取值开关形式抛错');

const CLI = fs.readFileSync(path.join(ROOT, 'cli', 'gen-region-shard.mjs'), 'utf8');
for (const token of ['--resume', '.state.json', 'renameSync', 'writeAtomic', 'decideWrite',
  'beforeShard', 'afterTmp', 'stateBack']) {
  ok(CLI.includes(token), 'CLI 含 ' + token);
}
ok(!/Math\.random\(|new Date\(|Date\.now\(/.test(CLI), 'CLI 无随机源与时钟（续跑字节可复现）');

const SCHEMA = readJson('plot.schema.json');
const REGISTRY = readJson('assets.registry.json');
const BASELINE = readJson('test/contract-baseline.json');
eq(SCHEMA.$id, 'https://flux.world/schemas/flux.plot/1', 'plot schema $id 未变');
eq(SCHEMA.additionalProperties, false, 'plot schema 仍拒绝未知字段');
eq((SCHEMA.required || []).length, 10, 'plot schema 必填项仍为 10');
ok(!JSON.stringify(SCHEMA).includes('state.json'), '续跑凭证没有混进 plot schema');

const curSchema = new Set(signature(SCHEMA));
const baseSchema = (BASELINE.files && BASELINE.files['plot.schema.json']) || [];
eq(baseSchema.filter(k => !curSchema.has(k)).length, 0, 'plot schema 既有签名一条未删');
const curReg = new Set(signature(REGISTRY));
const baseReg = (BASELINE.files && BASELINE.files['assets.registry.json']) || [];
eq(baseReg.filter(k => !curReg.has(k)).length, 0, '资产注册表既有签名一条未删');
const regIds = new Set(REGISTRY.assets.map(a => a.id));
eq((BASELINE.assetIds || []).filter(id => !regIds.has(id)).length, 0, '资产注册表 id 一个未删');

const QUEUE = fs.readFileSync(path.join(ROOT, 'work', 'loop', 'QUEUE.md'), 'utf8');
ok(/M41[^\n]*--resume/.test(QUEUE), 'QUEUE 的 M41 记录写明 --resume');
ok(/M41[^\n]*\.state\.json/.test(QUEUE), 'QUEUE 的 M41 记录写明 .state.json');
ok(/M41[^\n]*原子写/.test(QUEUE), 'QUEUE 的 M41 记录写明原子写');
ok(/M41 第 49 轮记录/.test(QUEUE), 'QUEUE 有 M41 第 49 轮记录');

/* ── 汇总 ──────────────────────────────────────── */
try { fs.rmSync(sandbox, { recursive: true, force: true }); } catch { /* 清理失败不影响判读 */ }
ok(!fs.existsSync(sandbox), '临时目录已清理');

for (const f of failures) console.log('✗ ' + f);
const total = pass + failures.length;
console.log(`${pass} passed · ${failures.length} failed · ${total} total`);
process.exitCode = failures.length ? 1 : 0;
