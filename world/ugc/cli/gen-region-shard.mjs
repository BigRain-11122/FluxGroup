#!/usr/bin/env node
/**
 * 区域 manifest + 2×2 扇区 shard 生成器（M40 / M41）
 *
 *   node cli/gen-region-shard.mjs --seed 42 --cols 32 --rows 8 --sector 2 --out tmp/gen-region-shard --check
 *   node cli/gen-region-shard.mjs --seed 42 --cols 32 --rows 8 --out tmp/gen-region-shard --resume --check
 *
 * 开关：
 *   --seed    世界种子（0..4294967295，默认 42）
 *   --cols    区域列数（1..32，默认 32 = 世界栅格宽度，与 world-tiles / gen-plot 同源）
 *   --rows    区域行数（1..9999/cols，默认 8）
 *   --sector  扇区边长（地块数，默认 2 → 2×2 一块 shard）
 *   --out     落盘目录（默认 tmp/gen-region-shard）；以 .json 结尾时按 manifest 文件名
 *   --domain  域（默认 city-01）
 *   --check   自检：同 seed 复现 + 每块过机检 + manifest 恰好一次 + 落盘回读（不过退出码 1）
 *   --resume  断点续跑：按每 shard 的 .state.json + 现有文件哈希跳过已完成扇区（M41）
 *
 * 口径（与 cli/gen-region.mjs / cli/gen-plot.mjs 同源）：
 *   - 地块正文一律由 gen/plot.mjs 的 genRegion 产出，本模块不写任何地块字段
 *   - 编号 = y × cols + x + 1；cols=32 时与世界 32×32 栅格一一对应
 *   - 扇区按「地块坐标」切：sx = floor(x / sector)、sy = floor(y / sector)，
 *     一块地块只属于一个扇区，manifest 为每块记一条 { id, x, y, sector, index }
 *   - 每个 shard 一个文件 sector-<sx>-<sy>.json，manifest.json 记 shard 清单与逐块指针
 *   - 每个 shard 另写 sidecar sector-<sx>-<sy>.state.json（参数签名 + 文件哈希，不写时间戳）；
 *     所有落盘（shard / state / manifest）都是 tmp → rename 原子写
 *   - --resume 的跳过判据只看「盘上字节哈希 = 本次应产字节哈希」，state 只是加速凭证：
 *     参数不符 / 文件漂移记 stale 并重写，续跑结果与不间断跑逐字节一致
 *   - 决策集中在纯函数 decideWrite()；manifest 字节未变时不重写（续跑零副作用）
 *
 * 退出码：0 成功；1 --check 未过；2 参数错误
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { buildEdgeNet, edgeSet } from '../gen/edgenet.mjs';
import { genRegion } from '../gen/plot.mjs';
import { validatePlot, loadRegistry, loadPlugins } from '../validate-plot.mjs';
import {
  WORLD_COLS, MAX_SEQ, DEFAULT_SEED, DEFAULT_DOMAIN, serialize, digest,
} from './gen-plot.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');

export const SECTOR_SIZE = 2;                 // 2×2 地块一个扇区
export const DEFAULT_COLS = WORLD_COLS;       // 与世界栅格同宽，编号才与 world-tiles 对得上
export const DEFAULT_ROWS = 8;
export const DEFAULT_SECTOR = SECTOR_SIZE;
export const DEFAULT_OUT = 'tmp/gen-region-shard';
export const MANIFEST_SCHEMA = 'flux.region.manifest/1';
export const SHARD_SCHEMA = 'flux.region.sector/1';
export const STATE_SCHEMA = 'flux.region.sector.state/1';
export const TMP_SUFFIX = '.tmp';

const DOMAIN_RE = /^[a-z0-9-]+$/;

const USAGE = [
  '用法: node cli/gen-region-shard.mjs [--seed 42] [--cols 32] [--rows 8] [--sector 2] [--out 目录|manifest.json] [--domain city-01] [--check] [--resume]',
  '  --seed   世界种子（0..4294967295，默认 42）',
  '  --cols   区域列数（1..32，默认 32）',
  '  --rows   区域行数（默认 8）',
  '  --sector 扇区边长（地块数，默认 2 = 2×2）',
  '  --out    目录（默认 tmp/gen-region-shard，含 manifest.json + sector-*.json）或 manifest 文件名',
  '  --check  自检：同 seed 复现 + 每块过机检 + manifest 恰好一次 + 落盘回读',
  '  --resume 断点续跑：按每 shard 的 .state.json 与文件哈希跳过已完成扇区',
].join('\n');

/* ── 参数解析 ─────────────────────────────────── */

function parseCount(text, name, min, max) {
  const n = Number(String(text).trim());
  if (!Number.isInteger(n) || n < min || n > max)
    throw new Error(`--${name} 必须是 ${min}..${max} 的整数：${text}`);
  return n;
}

export function parseSeed(text) {
  return parseCount(text, 'seed', 0, 0xFFFFFFFF);
}

/** argv → 归一化的运行参数；所有非法开关在此抛错 */
export function parseArgs(argv = []) {
  const raw = {
    seed: String(DEFAULT_SEED), cols: String(DEFAULT_COLS), rows: String(DEFAULT_ROWS),
    sector: String(DEFAULT_SECTOR), out: DEFAULT_OUT, domain: '', check: false, resume: false, help: false,
  };
  const takesValue = ['seed', 'cols', 'rows', 'sector', 'out', 'domain'];
  for (let i = 0; i < argv.length; i++) {
    const a = String(argv[i]);
    if (a === '--check') { raw.check = true; continue; }
    if (a === '--resume') { raw.resume = true; continue; }
    if (a === '--help' || a === '-h') { raw.help = true; continue; }
    const m = /^--([a-z]+)(?:=(.*))?$/.exec(a);
    if (!m) throw new Error(`无法识别的参数：${a}`);
    const key = m[1];
    if (takesValue.indexOf(key) < 0) throw new Error(`未知开关：--${key}`);
    let val = m[2];
    if (val === undefined) {
      val = argv[i + 1];
      if (val === undefined || String(val).startsWith('--')) throw new Error(`--${key} 缺少取值`);
      i++;
    }
    raw[key] = String(val);
  }
  if (raw.help) {
    return {
      help: true, seed: DEFAULT_SEED, cols: DEFAULT_COLS, rows: DEFAULT_ROWS,
      sector: DEFAULT_SECTOR, domain: DEFAULT_DOMAIN, out: DEFAULT_OUT, check: false,
    };
  }

  const seed = parseSeed(raw.seed);
  const cols = parseCount(raw.cols, 'cols', 1, WORLD_COLS);
  const rows = parseCount(raw.rows, 'rows', 1, Math.floor(MAX_SEQ / cols));
  const sector = parseCount(raw.sector, 'sector', 1, WORLD_COLS);
  const domain = raw.domain || DEFAULT_DOMAIN;
  if (!DOMAIN_RE.test(domain)) throw new Error(`--domain 必须是小写字母数字连字符：${domain}`);
  const args = { help: false, seed, cols, rows, sector, domain, out: raw.out, check: raw.check };
  // 缺省对象保持 M40 的键集不变（既有测试逐键对账）；--resume 只在显式开启时出现
  if (raw.resume) args.resume = true;
  return args;
}

/* ── 扇区切分 ─────────────────────────────────── */

export function sectorOf(x, y, size = SECTOR_SIZE) {
  return { sx: Math.floor(x / size), sy: Math.floor(y / size) };
}

export function sectorCounts(cols, rows, size = SECTOR_SIZE) {
  return { cols: Math.ceil(cols / size), rows: Math.ceil(rows / size) };
}

export function shardIdOf(sx, sy) {
  return `sector-${sx}-${sy}`;
}

export function shardFileOf(sx, sy) {
  return `sector-${sx}-${sy}.json`;
}

/* ── 生成 ─────────────────────────────────────── */

/** 整片区域：与 cli/gen-region.mjs 同一套边网 + 生成器（不是另一套逻辑） */
export function buildRegion(opts = {}) {
  const registry = opts.registry;
  if (!registry || typeof registry.get !== 'function')
    throw new Error('buildRegion 需要资产注册表（loadRegistry()）');
  const seed = (opts.seed === undefined ? DEFAULT_SEED : opts.seed) >>> 0;
  const cols = opts.cols === undefined ? DEFAULT_COLS : opts.cols;
  const rows = opts.rows === undefined ? DEFAULT_ROWS : opts.rows;
  const domain = opts.domain || DEFAULT_DOMAIN;
  const net = buildEdgeNet(seed, cols, rows);
  return genRegion({ seed, domain, cols, rows, net, registry });
}

/**
 * 按扇区切分。plots 是行主序（genRegion 的顺序），x = i % cols、y = floor(i / cols)。
 * 返回 { shards, entries, counts }：shards 各带 .plots（完整地块正文），
 * entries 是 manifest 的逐块指针（每块恰一条）。
 */
export function planShards(plots, cols, rows, size = SECTOR_SIZE) {
  const counts = sectorCounts(cols, rows, size);
  const shards = [];
  const byId = new Map();
  for (let sy = 0; sy < counts.rows; sy++) {
    for (let sx = 0; sx < counts.cols; sx++) {
      const shard = {
        id: shardIdOf(sx, sy),
        sector: { x: sx, y: sy },
        file: shardFileOf(sx, sy),
        plots: [],
      };
      byId.set(shard.id, shard);
      shards.push(shard);
    }
  }
  const entries = [];
  for (let i = 0; i < plots.length; i++) {
    const x = i % cols;
    const y = Math.floor(i / cols);
    const { sx, sy } = sectorOf(x, y, size);
    const shard = byId.get(shardIdOf(sx, sy));
    const text = serialize(plots[i]);
    entries.push({
      id: plots[i].id,
      x, y,
      sector: shard.id,
      index: shard.plots.length,
      hash: digest(text),
      bytes: Buffer.byteLength(text, 'utf8'),
    });
    shard.plots.push(plots[i]);
  }
  return { shards, entries, counts };
}

export function serializeShard(shard) {
  return JSON.stringify({
    schema: SHARD_SCHEMA,
    id: shard.id,
    sector: { x: shard.sector.x, y: shard.sector.y },
    count: shard.plots.length,
    plots: shard.plots,
  }, null, 2) + '\n';
}

export function serializeManifest(manifest) {
  return JSON.stringify(manifest, null, 2) + '\n';
}

export function buildManifest(opts = {}) {
  const { seed, domain, cols, rows } = opts;
  const size = opts.size === undefined ? SECTOR_SIZE : opts.size;
  const plots = opts.plots || [];
  const plan = opts.plan;
  if (!plan || !Array.isArray(plan.shards)) throw new Error('buildManifest 需要 planShards 的结果');

  let bytes = 0;
  const shards = plan.shards.map(s => {
    const text = serializeShard(s);
    const n = Buffer.byteLength(text, 'utf8');
    bytes += n;
    return {
      id: s.id,
      sector: { x: s.sector.x, y: s.sector.y },
      file: s.file,
      count: s.plots.length,
      hash: digest(text),
      bytes: n,
    };
  });

  return {
    schema: MANIFEST_SCHEMA,
    seed,
    domain,
    cols,
    rows,
    sector: size,
    counts: {
      plots: plots.length,
      shards: shards.length,
      sectors: { cols: plan.counts.cols, rows: plan.counts.rows },
      bytes,
    },
    shards,
    plots: plan.entries,
    // 与 cli/gen-region.mjs 的 content hash 同口径：对整片地块 JSON 求 sha256
    hash: digest(JSON.stringify(plots)),
  };
}

/** --out 解析：以 .json 结尾按 manifest 文件名，否则按目录 + manifest.json */
export function manifestPathOf(out) {
  const abs = path.resolve(ROOT, String(out || DEFAULT_OUT));
  if (/\.json$/i.test(abs)) return abs;
  return path.join(abs, 'manifest.json');
}

/* ── 断点续跑（M41） ──────────────────────────── */

/**
 * tmp → rename 原子写：读方要么看到旧字节，要么看到完整新字节。
 * 写 tmp 期间失败（含注入的 hooks.afterTmp 抛错）会清掉 tmp 再抛，不留半截文件。
 */
export function writeAtomic(file, text, afterTmp) {
  const tmp = file + TMP_SUFFIX;
  try {
    fs.writeFileSync(tmp, text, 'utf8');
    if (typeof afterTmp === 'function') afterTmp({ file, tmp });
    fs.renameSync(tmp, file);
  } catch (e) {
    try { fs.rmSync(tmp, { force: true }); } catch { /* 清理失败不掩盖根因 */ }
    throw e;
  }
}

export function stateFileOf(shard) {
  const id = typeof shard === 'string' ? shard : shard && shard.id;
  return `${id}.state.json`;
}

/** 参数签名：state 只对同参数可复用；不写时间戳，跨机字节一致 */
export function paramsOf(opts = {}) {
  return {
    seed: opts.seed,
    domain: opts.domain,
    cols: opts.cols,
    rows: opts.rows,
    sector: opts.sector,
  };
}

export function buildState(shard, params, text) {
  return {
    schema: STATE_SCHEMA,
    id: shard.id,
    file: shard.file,
    count: shard.plots.length,
    hash: digest(text),
    bytes: Buffer.byteLength(text, 'utf8'),
    params: paramsOf(params),
    done: true,
  };
}

export function serializeState(state) {
  return JSON.stringify(state, null, 2) + '\n';
}

/** 读 state：坏 JSON / 非本 schema 一律当没有（fail-open 到「重写」而不是信任坏凭证） */
export function readStateFile(file) {
  try {
    const state = JSON.parse(fs.readFileSync(file, 'utf8'));
    if (!state || state.schema !== STATE_SCHEMA) return null;
    return state;
  } catch {
    return null;
  }
}

export function sameParams(a, b) {
  return !!a && !!b
    && a.seed === b.seed && a.domain === b.domain && a.cols === b.cols
    && a.rows === b.rows && a.sector === b.sector;
}

export function stateMatches(prev, next) {
  return !!prev && !!next
    && prev.schema === next.schema && prev.id === next.id && prev.file === next.file
    && prev.count === next.count && prev.hash === next.hash && prev.bytes === next.bytes
    && prev.done === next.done && sameParams(prev.params, next.params);
}

/**
 * 单个 shard 的落盘决策（纯函数，不碰盘，供 run 与单测共用）：
 *   reuse   —— 盘上字节 = 本次应产字节，跳过分片写入（只有 --resume 才允许）
 *   stateOk —— 盘上凭证与本次应产凭证完全一致，跳过凭证写入
 *   stale   —— 有凭证却不可复用（参数 / 字节漂移），续跑要记一次自愈
 */
export function decideWrite(opts = {}) {
  const onDisk = opts.onDisk === undefined ? null : opts.onDisk;
  const prev = opts.prev || null;
  const state = opts.state || null;
  const reuse = !!opts.resume && !!state && onDisk === state.hash;
  const stateOk = stateMatches(prev, state);
  return { reuse, stateOk, stale: reuse && !!prev && !stateOk };
}

/* ── 自检 ─────────────────────────────────────── */

/**
 * manifest 恰好一次审计：
 *   - manifest.plots 里每块 id 恰好一条
 *   - 分片里每块 id 恰好出现一次
 *   - 两边集合相等（无缺、无多、无重复）
 *   - 扇区归属与扇区内序号对得上
 */
export function auditManifest(manifest, shards) {
  const problems = [];
  const listed = new Map();
  for (const e of (manifest && manifest.plots) || []) {
    const id = e && e.id;
    if (!id) { problems.push('manifest.plots 有条目缺 id'); continue; }
    listed.set(id, (listed.get(id) || 0) + 1);
  }
  for (const [id, n] of listed) if (n !== 1) problems.push(`manifest 里 ${id} 出现 ${n} 次`);

  const placed = new Map();
  for (const shard of shards || []) {
    for (const p of shard.plots || []) {
      const id = p && p.id;
      if (!id) { problems.push(`${shard.id} 有地块缺 id`); continue; }
      placed.set(id, (placed.get(id) || 0) + 1);
    }
  }
  for (const [id, n] of placed) if (n !== 1) problems.push(`分片里 ${id} 出现 ${n} 次`);

  for (const id of listed.keys()) if (!placed.has(id)) problems.push(`manifest 有、分片无：${id}`);
  for (const id of placed.keys()) if (!listed.has(id)) problems.push(`分片有、manifest 无：${id}`);

  const counts = (manifest && manifest.counts) || {};
  if (counts.plots !== undefined && counts.plots !== listed.size)
    problems.push(`counts.plots=${counts.plots} 与清单 ${listed.size} 不符`);
  if (counts.shards !== undefined && counts.shards !== (shards || []).length)
    problems.push(`counts.shards=${counts.shards} 与实有 ${(shards || []).length} 不符`);

  const byId = new Map((shards || []).map(s => [s.id, s]));
  for (const e of (manifest && manifest.plots) || []) {
    const shard = byId.get(e.sector);
    if (!shard) { problems.push(`${e.id} 指向不存在的扇区 ${e.sector}`); continue; }
    const at = (shard.plots || []).findIndex(p => p.id === e.id);
    if (at < 0) problems.push(`${e.id} 不在它自称的扇区 ${e.sector}`);
    else if (e.index !== undefined && e.index !== at)
      problems.push(`${e.id} 扇区内序号不符（${e.index} ≠ ${at}）`);
  }

  return { ok: problems.length === 0, problems, plots: listed.size, shards: (shards || []).length };
}

/** 相邻边自检：扇区边界两侧仍必须是同一份边（切分不得改边） */
export function auditSeams(plots, cols, rows) {
  const problems = [];
  let pairs = 0;
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      const a = plots[y * cols + x];
      if (x + 1 < cols) {
        const b = plots[y * cols + x + 1];
        pairs++;
        if (edgeSet(a.edges.e) !== edgeSet(b.edges.w)) problems.push(`${a.id} E ≠ ${b.id} W`);
      }
      if (y + 1 < rows) {
        const b = plots[(y + 1) * cols + x];
        pairs++;
        if (edgeSet(a.edges.s) !== edgeSet(b.edges.n)) problems.push(`${a.id} S ≠ ${b.id} N`);
      }
    }
  }
  return { ok: problems.length === 0, pairs, problems };
}

/** 机检：与玩家提交同一套规则（官方不享受特权） */
export async function checkPlots(plots, deps = {}) {
  const registry = deps.registry || loadRegistry();
  const plugins = deps.plugins || await loadPlugins();
  const bad = [];
  for (const p of plots) {
    const ra = await validatePlot(p, { registry, plugins });
    if (!ra.ok) bad.push(`${p.id}: ${(ra.errors || []).map(e => e.code).join(',')}`);
  }
  return { ok: bad.length === 0, bad };
}

/* ── 主流程 ───────────────────────────────────── */

/**
 * 跑一次生成。返回报告对象（供测试直读），不吞异常：
 *   { ok, seed, cols, rows, sector, shards, plots, manifest, hash,
 *     reproducible, checked, machine, audit, seams, readBack, stateBack,
 *     files, stateFiles, resume: { enabled, resumed, written, stale } }
 *
 * hooks（只给测试注入，CLI 不传）：
 *   hooks.beforeShard({ index, id, file })  写某 shard 前调用，抛错 = 模拟中断
 *   hooks.afterTmp({ file, tmp })           写完 tmp、rename 前调用，抛错 = 模拟写一半中断
 */
export async function run(argv = process.argv.slice(2), io = console, hooks = {}) {
  const args = parseArgs(argv);
  if (args.help) { io.log(USAGE); return { ok: true, help: true }; }

  const registry = loadRegistry();
  const build = () => {
    const plots = buildRegion({
      seed: args.seed, domain: args.domain, cols: args.cols, rows: args.rows, registry,
    });
    const plan = planShards(plots, args.cols, args.rows, args.sector);
    const manifest = buildManifest({
      seed: args.seed, domain: args.domain, cols: args.cols, rows: args.rows,
      size: args.sector, plots, plan,
    });
    return { plots, plan, manifest };
  };

  const first = build();
  const again = build();
  const textOf = (built) => JSON.stringify({
    manifest: built.manifest,
    shards: built.plan.shards.map(s => serializeShard(s)),
  });
  const reproducible = textOf(first) === textOf(again);

  const manifestFile = manifestPathOf(args.out);
  const dir = path.dirname(manifestFile);
  const params = paramsOf(args);
  const report = {
    ok: true, seed: args.seed, domain: args.domain, cols: args.cols, rows: args.rows,
    sector: args.sector, shards: first.plan.shards.length, plots: first.plots.length,
    manifest: manifestFile, hash: first.manifest.hash,
    reproducible, checked: false, machine: null, audit: null, seams: null,
    readBack: false, stateBack: false, manifestReused: false,
    resume: { enabled: !!args.resume, resumed: 0, written: 0, stale: 0 },
  };

  if (args.check) {
    const machine = await checkPlots(first.plots, { registry });
    const audit = auditManifest(first.manifest, first.plan.shards);
    const seams = auditSeams(first.plots, args.cols, args.rows);
    report.checked = true;
    report.machine = machine;
    report.audit = audit;
    report.seams = { ok: seams.ok, pairs: seams.pairs };
    if (!machine.ok) {
      report.ok = false;
      io.error(`[gen-region-shard] 机检未过 ${machine.bad.length} 块：${machine.bad.slice(0, 3).join('；')}`);
    }
    if (!audit.ok) {
      report.ok = false;
      io.error(`[gen-region-shard] manifest 自检未过：${audit.problems.slice(0, 3).join('；')}`);
    }
    if (!seams.ok) {
      report.ok = false;
      io.error(`[gen-region-shard] 扇区接缝不一致：${seams.problems.slice(0, 3).join('；')}`);
    }
    if (!reproducible) {
      report.ok = false;
      io.error('[gen-region-shard] 同 seed 复现不一致（生成器有隐藏状态）');
    }
    if (!report.ok) return report;      // 自检未过不落盘，避免把坏块写进世界
  }

  fs.mkdirSync(dir, { recursive: true });
  const expected = first.plan.shards.map(shard => {
    const text = serializeShard(shard);
    const state = buildState(shard, params, text);
    return {
      shard, text, state,
      file: path.join(dir, shard.file),
      stateFile: path.join(dir, stateFileOf(shard)),
      stateText: serializeState(state),
    };
  });

  for (let i = 0; i < expected.length; i++) {
    const e = expected[i];
    // 中断可能留下 .tmp：先清掉，续跑从确定状态开始
    for (const tmp of [e.file + TMP_SUFFIX, e.stateFile + TMP_SUFFIX]) {
      if (fs.existsSync(tmp)) fs.rmSync(tmp, { force: true });
    }
    const onDisk = fs.existsSync(e.file) ? digest(fs.readFileSync(e.file, 'utf8')) : null;
    const prev = args.resume ? readStateFile(e.stateFile) : null;
    // 跳过只看字节：盘上哈希 = 本次应产哈希；state 只说明「上次确实写完了」
    const d = decideWrite({ resume: args.resume, onDisk, prev, state: e.state });
    if (d.reuse) report.resume.resumed++;
    else {
      report.resume.written++;
      if (args.resume && (onDisk !== null || prev)) report.resume.stale++;
    }
    // 文件没坏但 state 漂移（换了参数 / 坏凭证）：仍算一次漂移，state 要重写
    if (d.stale) report.resume.stale++;
    if (!d.reuse) {
      if (typeof hooks.beforeShard === 'function')
        hooks.beforeShard({ index: i, id: e.shard.id, file: e.file });
      writeAtomic(e.file, e.text, hooks.afterTmp);
    }
    if (!d.reuse || !d.stateOk) writeAtomic(e.stateFile, e.stateText);
  }

  // manifest 同理：字节没变就不碰盘（续跑不改 mtime，字节仍与不间断跑一致）
  const manifestText = serializeManifest(first.manifest);
  const manifestOnDisk = fs.existsSync(manifestFile) ? fs.readFileSync(manifestFile, 'utf8') : null;
  report.manifestReused = manifestOnDisk === manifestText;
  if (!report.manifestReused) writeAtomic(manifestFile, manifestText);
  report.files = expected.length + 1;
  report.stateFiles = expected.length;

  if (args.check) {
    report.readBack = fs.readFileSync(manifestFile, 'utf8') === manifestText
      && expected.every(e => fs.readFileSync(e.file, 'utf8') === e.text);
    report.stateBack = expected.every(e => fs.readFileSync(e.stateFile, 'utf8') === e.stateText);
    if (!report.readBack) {
      report.ok = false;
      io.error('[gen-region-shard] 落盘回读与内存字节不一致');
    }
    if (!report.stateBack) {
      report.ok = false;
      io.error('[gen-region-shard] .state.json 回读与内存字节不一致');
    }
  }

  io.log(`[gen-region-shard] seed=${args.seed} ${args.cols}×${args.rows} · ${args.sector}×${args.sector} 扇区 → ${first.plan.shards.length} 个 shard / ${first.plots.length} 块`);
  io.log(`[gen-region-shard] 目录 ${path.relative(ROOT, dir)} · manifest ${path.basename(manifestFile)} · sha256 ${report.hash.slice(0, 16)}`);
  if (args.resume) {
    io.log(`[gen-region-shard] 续跑：复用 ${report.resume.resumed} · 重写 ${report.resume.written} · 漂移 ${report.resume.stale}`);
  }
  if (args.check) {
    io.log(`[gen-region-shard] 自检：复现 ${reproducible ? '一致' : '不一致'} · 机检 ${report.machine.ok ? '通过' : '未过'} · 每块恰好一次 ${report.audit.ok ? '通过' : '未过'} · 回读 ${report.readBack ? '一致' : '不一致'} · state ${report.stateBack ? '一致' : '不一致'}`);
  }
  return report;
}

const isMain = process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url;
if (isMain) {
  run().then(r => {
    process.exitCode = r.ok ? 0 : 1;
  }).catch(e => {
    console.error(`[gen-region-shard] ${e.message}`);
    if (String(e.message).indexOf('--') >= 0) console.error(USAGE);
    process.exitCode = 2;
  });
}
