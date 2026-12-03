/**
 * UGC → 硅基世界：参观面投影
 *
 * 世界仓的规矩是「参观面只给摘要，不给内容载荷」（协议 §六 脱敏律），
 * 所以这里只产出白名单字段：id / zone / origin / tiles / status / activity / counts。
 * **不含 content、不含 author.name、不含留言正文**——需要全文走地块原件，不走这条通道。
 *
 *   node tools/export-city-plots.mjs --plots tmp/r42 [--zone gaming] [--out world-public/city-plots.json]
 *
 * 输出形状对齐 `city-snapshot.json` 的风格：{ protocol, ts_utc, zone, plots:[…] }
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readPlots } from './emit-world-events.mjs';

const here = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(here, '..');

const argOf = (argv, name, dflt) => {
  const i = argv.indexOf('--' + name);
  if (i >= 0 && argv[i + 1] && !argv[i + 1].startsWith('--')) return argv[i + 1];
  const kv = argv.find(a => a.startsWith('--' + name + '='));
  return kv ? kv.split('=')[1] : dflt;
};

/** 白名单投影：只保留参观面需要的字段 */
export function projectPlot(p, opts = {}) {
  const content = Array.isArray(p.content) ? p.content : [];
  const kinds = {};
  for (const c of content) kinds[c.kind || 'prop'] = (kinds[c.kind || 'prop'] || 0) + 1;
  return {
    id: p.id,
    zone: opts.zone || p.zone || 'gaming',
    origin: p.origin,
    tiles: p.size ? [p.size.w, p.size.h] : undefined,
    status: p.status || 'draft',
    // 活跃度 = 内容件数归一（0..1，供城市窗灯/热力用），不暴露具体内容
    activity: Math.min(1, Math.round(content.length / 120 * 100) / 100),
    counts: { items: content.length, kinds, rooms: p.rooms ? Object.keys(p.rooms).length : 0 },
    updatedAt: p.updatedAt || undefined
  };
}

export function projectCity(plots, opts = {}) {
  return {
    protocol: 'fluxverse/0.1',
    ts_utc: opts.ts || new Date().toISOString(),
    zone: opts.zone || 'gaming',
    plots: plots.map(p => projectPlot(p, opts))
  };
}

/* ── CLI ── */
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const argv = process.argv;
  const dir = path.resolve(ROOT, argOf(argv, 'plots', 'tmp/r42'));
  const plots = readPlots(dir);
  const snap = projectCity(plots, { zone: argOf(argv, 'zone', 'gaming') });
  const outRel = argOf(argv, 'out', 'world-public/city-plots.json');
  // 仓库根 = world/ugc 的上两级
  const out = path.resolve(ROOT, '../..', outRel);
  if (argv.includes('--dry')) {
    console.log(JSON.stringify(snap, null, 2).slice(0, 1200));
  } else {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, JSON.stringify(snap, null, 2) + '\n', 'utf8');
    console.log(`[city] ${plots.length} 块 → ${out}（白名单字段，无 content）`);
  }
}
