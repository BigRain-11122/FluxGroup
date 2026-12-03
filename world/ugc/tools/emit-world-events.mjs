/**
 * UGC → 硅基世界：事件投影
 *
 * 把地块生命周期映射到 FluxVerse 已有的 15 类事件（协议 v0.1），**不新增事件族**：
 *   机检通过 → GATE_PASS ｜ 机检失败 → GATE_BLOCK ｜ 上线件 → DEPLOY ｜ 全区齐 → LINE_OPEN
 *
 * 输出行严格遵循 `{ts_utc,type,actor,repo,zone,summary,data?}`；
 * 落点与仓库现有约定一致：`world/world-events-YYYYMMDD.jsonl`（append-only）。
 *
 *   node tools/emit-world-events.mjs --plots tmp/r42 [--zone gaming] [--out world/world-events-20261203.jsonl] [--dry]
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validatePlot, loadRegistry, loadPlugins } from '../validate-plot.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(here, '..');

export const EVENT_TYPES = ['GATE_PASS', 'GATE_BLOCK', 'DEPLOY', 'LINE_OPEN'];
export const ZONES = ['gaming', 'quant', 'media', 'lab', 'core'];

const argOf = (argv, name, dflt) => {
  const i = argv.indexOf('--' + name);
  if (i >= 0 && argv[i + 1] && !argv[i + 1].startsWith('--')) return argv[i + 1];
  const kv = argv.find(a => a.startsWith('--' + name + '='));
  return kv ? kv.split('=')[1] : dflt;
};

const dayKey = (d) => d.toISOString().slice(0, 10).replace(/-/g, '');

/**
 * @returns {Array<{ts_utc,type,actor,repo,zone,summary,data}>}
 */
export async function projectEvents(plots, opts = {}) {
  const registry = opts.registry || loadRegistry();
  const plugins = opts.plugins || await loadPlugins();
  const zone = ZONES.includes(opts.zone) ? opts.zone : 'gaming';
  const repo = opts.repo || 'FluxVerse/ugc';
  const ts = opts.ts || new Date().toISOString();
  const rows = [];

  let allLive = plots.length > 0;
  for (const p of plots) {
    const ra = await validatePlot(p, { registry, plugins });
    const codes = (ra.errors || []).map(e => e.code);
    rows.push({
      ts_utc: ts,
      type: ra.ok ? 'GATE_PASS' : 'GATE_BLOCK',
      actor: opts.actor || 'worldgen',
      repo,
      zone,
      summary: ra.ok
        ? `${p.id} 机检通过 · ${(p.content || []).length} 件 · 三角 ${p.budget ? p.budget.tris : '?'}`
        : `${p.id} 机检未过 · ${codes.slice(0, 3).join(',')}`,
      data: { plot: p.id, origin: p.origin, ok: ra.ok, codes }
    });
    if (ra.ok) {
      rows.push({
        ts_utc: ts,
        type: 'DEPLOY',
        actor: opts.actor || 'worldgen',
        repo,
        zone,
        summary: `${p.id} 入世候选（等审阅签 live）`,
        data: { plot: p.id }
      });
    } else {
      allLive = false;
    }
  }

  if (allLive) {
    rows.push({
      ts_utc: ts,
      type: 'LINE_OPEN',
      actor: opts.actor || 'worldgen',
      repo,
      zone,
      summary: `${zone} 区 ${plots.length} 块全部机检通过`,
      data: { zone, count: plots.length }
    });
  }
  return rows;
}

/** 读一个目录里的地块 JSON（跳过 manifest 等非地块文件）
 *  若目录里有 manifest.json 且带 files 清单，只读清单内的文件——
 *  否则目录里残留的旧批次会把块数算重（实测：4×4 目录里还剩上次 8×8 的 64 块）。 */
export function readPlots(dir) {
  const manifestPath = path.join(dir, 'manifest.json');
  let allow = null;
  try {
    const m = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
    if (Array.isArray(m.files) && m.files.length) allow = new Set(m.files);
  } catch { allow = null; }

  const out = [];
  for (const f of fs.readdirSync(dir).sort()) {
    if (!f.endsWith('.json') || f === 'manifest.json') continue;
    if (allow && !allow.has(f)) continue;
    try {
      const j = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
      if (j && typeof j.id === 'string' && Array.isArray(j.content)) out.push(j);
    } catch { /* 坏文件跳过，由机检在别处报 */ }
  }
  return out;
}

/* ── CLI ── */
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const argv = process.argv;
  const dir = path.resolve(ROOT, argOf(argv, 'plots', 'tmp/r42'));
  const plots = readPlots(dir);
  const rows = await projectEvents(plots, { zone: argOf(argv, 'zone', 'gaming') });
  const outRel = argOf(argv, 'out', `world/world-events-${dayKey(new Date())}.jsonl`);
  // 仓库根 = world/ugc 的上两级（world/ugc → world → 仓根）
  const out = path.resolve(ROOT, '../..', outRel);
  const dry = argv.includes('--dry');

  if (dry) {
    rows.forEach(r => console.log(JSON.stringify(r)));
  } else {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.appendFileSync(out, rows.map(r => JSON.stringify(r)).join('\n') + '\n', 'utf8');
    console.log(`[events] ${rows.length} 条 → ${out}`);
  }
  const byType = rows.reduce((m, r) => { m[r.type] = (m[r.type] || 0) + 1; return m; }, {});
  console.log('[events] ' + JSON.stringify(byType));
}
