#!/usr/bin/env node
/**
 * 地块机检引擎 v3
 *   node validate-plot.mjs <plot.json> [neighbor.json] [--json]
 * 规则插件在 ./rules/*.mjs，新增规则=加一个文件并登记到 PLUGIN_FILES。
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PLUGIN_FILES = ['structural.mjs', 'constraints.mjs', 'assets.mjs', 'join.mjs'];

export function loadRegistry(file) {
  const f = file || path.join(__dirname, 'assets.registry.json');
  try {
    const raw = JSON.parse(fs.readFileSync(f, 'utf8'));
    const map = new Map();
    for (const a of raw.assets || []) map.set(a.id, a);
    return map;
  } catch (e) {
    return null;
  }
}

export async function loadPlugins() {
  const plugins = [];
  for (const f of PLUGIN_FILES) {
    const mod = await import(pathToFileURL(path.join(__dirname, 'rules', f)).href);
    if (mod.default && Array.isArray(mod.default.rules)) plugins.push(mod.default);
  }
  return plugins;
}

/** 统一展开：地块 content + 各房间 items（带 path/where/roomSize） */
export function flattenItems(plot) {
  const out = [];
  (plot.content || []).forEach((c, i) => {
    out.push({ item: c, path: `content[${i}]`, where: 'plot' });
  });
  const rooms = plot.rooms || {};
  for (const rid of Object.keys(rooms)) {
    const room = rooms[rid] || {};
    (room.items || []).forEach((c, i) => {
      out.push({ item: c, path: `rooms.${rid}.items[${i}]`, where: 'room', roomSize: room.size });
    });
  }
  return out;
}

export function runRules(plot, ctx, plugins) {
  const issues = [];
  for (const plugin of plugins) {
    for (const rule of plugin.rules) {
      let out;
      try {
        out = rule.check(plot, ctx);
      } catch (e) {
        out = [{ code: rule.code, level: 'error', msg: '规则执行异常：' + e.message }];
      }
      if (Array.isArray(out)) issues.push(...out);
      else if (out) issues.push(out);
    }
  }
  return issues;
}

/**
 * 校验一块地。
 * opts: { registry?: Map, neighbor?: plot, plugins?: [] }
 */
export async function validatePlot(plot, opts = {}) {
  const plugins = opts.plugins || await loadPlugins();
  const registry = Object.prototype.hasOwnProperty.call(opts, 'registry') ? opts.registry : loadRegistry();
  const ctx = {
    registry,
    neighbor: opts.neighbor || null,
    items: flattenItems(plot || {}),
  };
  const issues = runRules(plot, ctx, plugins);
  const errors = issues.filter(i => i.level === 'error');
  const warns = issues.filter(i => i.level === 'warn');
  const infos = issues.filter(i => i.level === 'info');
  return {
    ok: errors.length === 0,
    plotId: (plot && plot.id) || '(无 id)',
    issues, errors, warns, infos
  };
}

export function formatReport(r) {
  const lines = [];
  lines.push(`${r.ok ? 'PASS' : 'FAIL'} ${r.plotId}${r.ok ? '' : `（${r.errors.length} 项错误）`}`);
  for (const i of r.issues) {
    const tag = i.level === 'error' ? '✕' : i.level === 'warn' ? '!' : '·';
    lines.push(`  ${tag} ${i.code} ${i.msg}${i.path ? `  @${i.path}` : ''}`);
  }
  return lines.join('\n');
}

/* ───────── CLI ───────── */
async function main() {
  const argv = process.argv.slice(2);
  const asJson = argv.includes('--json');
  const files = argv.filter(a => !a.startsWith('--'));

  if (!files.length) {
    console.log('用法: node validate-plot.mjs <plot.json> [neighbor.json] [--json]');
    process.exit(2);
  }

  const read = f => JSON.parse(fs.readFileSync(f, 'utf8'));
  const a = read(files[0]);
  const b = files[1] ? read(files[1]) : null;

  const registry = loadRegistry();
  const plugins = await loadPlugins();

  if (asJson) {
    const ra = await validatePlot(a, { registry, plugins, neighbor: b });
    const rb = b ? await validatePlot(b, { registry, plugins }) : null;
    console.log(JSON.stringify({ a: ra, b: rb, registry: registry ? registry.size : 0 }, null, 2));
    process.exitCode = ra.ok && (!rb || rb.ok) ? 0 : 1;
    return;
  }

  const ra = await validatePlot(a, { registry, plugins, neighbor: b });
  console.log(formatReport(ra));

  let ok = ra.ok;
  if (b) {
    const rb = await validatePlot(b, { registry, plugins });
    console.log(formatReport(rb));
    ok = ok && rb.ok;
  }

  if (registry === null) console.log('⚠ 未找到 assets.registry.json，资产规则已跳过');
  process.exitCode = ok ? 0 : 1;
}

const isMain = process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url;
if (isMain) main().catch(e => { console.error('引擎异常：', e); process.exit(1); });
