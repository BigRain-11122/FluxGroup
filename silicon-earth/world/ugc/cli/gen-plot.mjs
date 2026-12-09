#!/usr/bin/env node
/**
 * 单块地块生成器（M39）
 *
 *   node cli/gen-plot.mjs --seed 42 --at 3,2 --out tmp/gen-plot --check
 *
 * 四个开关：
 *   --seed   世界种子（0..4294967295，默认 42）
 *   --at     世界栅格坐标 x,y（默认 0,0；也吃 city-01/p-0068 这种地块号）
 *   --out    落盘目标：目录（默认 tmp/gen-plot）或 .json 文件路径
 *   --check  自检：同 seed 复现逐字节一致 + 过 validate-plot + 落盘回读一致（不过退出码 1）
 *
 * 口径（与 cli/gen-region.mjs 同源，不是另一套生成逻辑）：
 *   - 世界是 32×32 栅格（与 demo/js/world-tiles.js 同源），序号 = y × 32 + x + 1
 *   - 四边按「边界」先生成、再由地块引用，所以同一 (seed, x, y) 的四边与内容
 *     与区域生成器逐字节一致（单元测试逐项对账）
 *   - 不用随机数 / 不用时钟 / 不用 locale：字节只由 seed + 坐标决定
 *
 * 退出码：0 成功；1 --check 未过；2 参数错误
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { buildEdgeNet } from '../gen/edgenet.mjs';
import { genPlot } from '../gen/plot.mjs';
import { validatePlot, loadRegistry, loadPlugins } from '../validate-plot.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');

export const WORLD_COLS = 32;          // 世界 32 列（与 world-tiles 的 GRID 同源）
export const MAX_SEQ = 9999;           // 编号 p-XXXX 只能装四位
export const DEFAULT_SEED = 42;
export const DEFAULT_DOMAIN = 'city-01';
export const DEFAULT_OUT = 'tmp/gen-plot';

const PLOT_ID_RE = /^([a-z0-9-]+)\/p-([0-9]{4})$/;
const DOMAIN_RE = /^[a-z0-9-]+$/;

const USAGE = [
  '用法: node cli/gen-plot.mjs [--seed 42] [--at x,y | --at <domain>/p-XXXX] [--out 目录|文件.json] [--check]',
  '  --seed   世界种子（0..4294967295，默认 42）',
  '  --at     世界栅格坐标 x,y，或直接给地块号 city-01/p-0068（默认 0,0）',
  '  --out    目录（默认 tmp/gen-plot，文件名 <domain>__p-XXXX.json）或 .json 文件路径',
  '  --check  自检：同 seed 复现一致 + 过机检 + 落盘回读一致',
].join('\n');

/* ── 参数解析 ─────────────────────────────────── */

/** "--at" 取值 → { x, y, domain }；非法输入一律抛错（不猜） */
export function parseAt(text) {
  const raw = String(text == null ? '' : text).trim();
  const byId = PLOT_ID_RE.exec(raw);
  if (byId) {
    const seq = Number(byId[2]);
    if (!Number.isInteger(seq) || seq < 1 || seq > MAX_SEQ)
      throw new Error(`--at 地块号越界：${raw}（序号 0001..${MAX_SEQ}）`);
    return { x: (seq - 1) % WORLD_COLS, y: Math.floor((seq - 1) / WORLD_COLS), domain: byId[1] };
  }
  const parts = raw.split(/[,\uFF0C:xX×]/).map(s => s.trim());
  if (parts.length !== 2 || parts.some(s => s === ''))
    throw new Error(`--at 需要 x,y 两个整数（或 <domain>/p-XXXX）：${raw}`);
  const x = Number(parts[0]);
  const y = Number(parts[1]);
  if (!Number.isInteger(x) || !Number.isInteger(y) || x < 0 || y < 0)
    throw new Error(`--at 必须是两个非负整数：${raw}`);
  if (x >= WORLD_COLS) throw new Error(`--at 的 x 必须 < ${WORLD_COLS}（世界 ${WORLD_COLS} 列）：${raw}`);
  if (y * WORLD_COLS + x + 1 > MAX_SEQ) throw new Error(`--at 序号超过 ${MAX_SEQ}：${raw}`);
  return { x, y, domain: null };
}

/** "--seed" 取值 → uint32 */
export function parseSeed(text) {
  const n = Number(String(text).trim());
  if (!Number.isInteger(n) || n < 0 || n > 0xFFFFFFFF)
    throw new Error(`--seed 必须是 0..4294967295 的整数：${text}`);
  return n >>> 0;
}

/** argv → 归一化的运行参数；所有非法开关在此抛错 */
export function parseArgs(argv = []) {
  const raw = { seed: String(DEFAULT_SEED), at: '0,0', out: DEFAULT_OUT, domain: '', check: false, help: false };
  const takesValue = ['seed', 'at', 'out', 'domain'];
  for (let i = 0; i < argv.length; i++) {
    const a = String(argv[i]);
    if (a === '--check') { raw.check = true; continue; }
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
  if (raw.help) return { help: true, seed: DEFAULT_SEED, x: 0, y: 0, domain: DEFAULT_DOMAIN, out: DEFAULT_OUT, check: false };

  const seed = parseSeed(raw.seed);
  const at = parseAt(raw.at);
  let domain = raw.domain || DEFAULT_DOMAIN;
  if (!DOMAIN_RE.test(domain)) throw new Error(`--domain 必须是小写字母数字连字符：${domain}`);
  if (at.domain && raw.domain && at.domain !== raw.domain)
    throw new Error(`--at 的域 ${at.domain} 与 --domain ${raw.domain} 不一致`);
  if (at.domain) domain = at.domain;
  return { help: false, seed, x: at.x, y: at.y, domain, out: raw.out, check: raw.check };
}

/* ── 生成 ─────────────────────────────────────── */

/** 单块生成：与 genRegion 共用 gen/plot.mjs，只把边网裁到这一块需要的行数 */
export function buildPlot(opts = {}) {
  const registry = opts.registry;
  if (!registry || typeof registry.get !== 'function')
    throw new Error('buildPlot 需要资产注册表（loadRegistry()）');
  const seed = (opts.seed === undefined ? DEFAULT_SEED : opts.seed) >>> 0;
  const x = opts.x || 0;
  const y = opts.y || 0;
  const domain = opts.domain || DEFAULT_DOMAIN;
  // 边只按 (seed, 方向, i, j) 派生，与行数无关：这里只算到 y 这一行，结果与整片区域一致
  const net = buildEdgeNet(seed, WORLD_COLS, Math.max(1, y + 1));
  return genPlot({ seed, domain, x, y, net, registry });
}

/** 落盘用的稳定序列化（2 空格缩进 + 结尾换行，与 cli/gen-region.mjs 同形） */
export function serialize(plot) {
  return JSON.stringify(plot, null, 2) + '\n';
}

export function digest(text) {
  return crypto.createHash('sha256').update(String(text), 'utf8').digest('hex');
}

/** --out 解析：以 .json 结尾按文件写，否则按目录 + <domain>__p-XXXX.json */
export function outPathOf(out, plot) {
  const abs = path.resolve(ROOT, String(out || DEFAULT_OUT));
  if (/\.json$/i.test(abs)) return abs;
  return path.join(abs, `${plot.id.split('/')[0]}__${plot.id.split('/')[1]}.json`);
}

/** 机检：与玩家提交同一套规则（官方不享受特权） */
export async function checkPlot(plot, deps = {}) {
  const registry = deps.registry || loadRegistry();
  const plugins = deps.plugins || await loadPlugins();
  const result = await validatePlot(plot, { registry, plugins });
  return { ok: result.ok, errors: result.errors || [], warns: result.warns || [], result };
}

/* ── 主流程 ───────────────────────────────────── */

/**
 * 跑一次生成。返回报告对象（供测试直读），不吞异常：
 *   { ok, seed, x, y, domain, id, file, hash, bytes, reproducible, checked, machine, readBack }
 */
export async function run(argv = process.argv.slice(2), io = console) {
  const args = parseArgs(argv);
  if (args.help) { io.log(USAGE); return { ok: true, help: true }; }

  const registry = loadRegistry();
  const opts = { seed: args.seed, domain: args.domain, x: args.x, y: args.y, registry };
  const first = buildPlot(opts);
  const text = serialize(first);
  // 复现性：同一组参数再生成一遍，比序列化后的字节（不是比对象）
  const again = serialize(buildPlot(opts));
  const reproducible = text === again;

  const file = outPathOf(args.out, first);
  const report = {
    ok: true, seed: args.seed, x: args.x, y: args.y, domain: args.domain,
    id: first.id, file, hash: digest(text), bytes: Buffer.byteLength(text, 'utf8'),
    reproducible, checked: false, machine: null, readBack: false,
  };

  if (args.check) {
    const machine = await checkPlot(first, { registry });
    report.checked = true;
    report.machine = { ok: machine.ok, codes: machine.errors.map(e => e.code) };
    if (!machine.ok) {
      report.ok = false;
      io.error(`[gen-plot] 机检未过：${machine.errors.map(e => `${e.code} ${e.msg}`).join('；')}`);
    }
    if (!reproducible) {
      report.ok = false;
      io.error('[gen-plot] 同 seed 复现不一致（生成器有隐藏状态）');
    }
    if (!report.ok) return report;      // 自检未过不落盘，避免把坏块写进世界
  }

  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, text, 'utf8');

  if (args.check) {
    report.readBack = fs.readFileSync(file, 'utf8') === text;
    if (!report.readBack) { report.ok = false; io.error('[gen-plot] 落盘回读与内存字节不一致'); }
  }

  io.log(`[gen-plot] seed=${args.seed} at=${args.x},${args.y} → ${first.id}`);
  io.log(`[gen-plot] 文件 ${path.relative(ROOT, file)} · ${report.bytes} 字节 · sha256 ${report.hash.slice(0, 16)}`);
  if (args.check) {
    io.log(`[gen-plot] 自检：复现 ${reproducible ? '一致' : '不一致'} · 机检 ${report.machine.ok ? '通过' : '未过'} · 回读 ${report.readBack ? '一致' : '不一致'}`);
  }
  return report;
}

const isMain = process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url;
if (isMain) {
  run().then(r => {
    process.exitCode = r.ok ? 0 : 1;
  }).catch(e => {
    console.error(`[gen-plot] ${e.message}`);
    if (String(e.message).indexOf('--') >= 0) console.error(USAGE);
    process.exitCode = 2;
  });
}
