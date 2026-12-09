#!/usr/bin/env node
/* W2 / job 14 —— 最小世界核 · 确定性回放（PLAN-v2 P1，D16 A7，D25）
 *
 * 真数据源（只读，绝不伪造 day685）：
 *   silicon-earth/modules/m-w2-clock/data/time.json      day=573 seq=573
 *   silicon-earth/modules/m-w2-clock/data/events.jsonl   E0001..E0573
 *   silicon-earth/modules/m-w3-settle/data/state.json    9 区结算态（由 settle.py 从真事件派生）
 *
 * --days N 解释为「真实快照末尾 N 天窗口」，不是「再推进 N 天」；day685 仍 ABSENT。
 * 同一输入连算两次，逐字节比较并分别落盘；无 Date.now / 无随机数 / 无绝对路径写入。
 *
 * 用法：node tools/world-run.mjs [--days 30] [--seed 7] [--json] [--out <dir>]
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const adopt = require('../rules/adopt.js');

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const UGC = path.resolve(__dirname, '..');
const REPO = path.resolve(UGC, '..', '..');
const CLOCK = path.join(REPO, 'silicon-earth', 'modules', 'm-w2-clock', 'data');
const TIME_PATH = path.join(CLOCK, 'time.json');
const EVENTS_PATH = path.join(CLOCK, 'events.jsonl');
const STATE_PATH = path.join(REPO, 'silicon-earth', 'modules', 'm-w3-settle', 'data', 'state.json');
const DEFAULT_OUT = path.join(UGC, 'media', 'w2-adoption', 'candidates', 'world-run');
const DEFAULT_RECEIPT = path.join(UGC, 'receipts', 'candidates', 'world-run.replay.json');

const rawDigest = (buf) => 'sha256:' + crypto.createHash('sha256').update(buf).digest('hex');
const rel = (p) => path.relative(REPO, p).replace(/\\/g, '/');
const cmp = adopt.cmp;

function loadRealWorld() {
  const timeRaw = fs.readFileSync(TIME_PATH);
  const eventsRaw = fs.readFileSync(EVENTS_PATH);
  const stateRaw = fs.readFileSync(STATE_PATH);
  const time = JSON.parse(timeRaw.toString('utf8').replace(/^\uFEFF/, ''));
  const state = JSON.parse(stateRaw.toString('utf8').replace(/^\uFEFF/, ''));
  const events = eventsRaw.toString('utf8').replace(/^\uFEFF/, '')
    .split(/\r?\n/).filter((line) => line.trim())
    .map((line, i) => {
      const ev = JSON.parse(line);
      ev._line = i + 1;
      return ev;
    });

  const problems = [];
  if (!Number.isInteger(time.day) || !Number.isInteger(time.seq)) problems.push('time.day/seq 非整数');
  if (events.length !== time.seq) problems.push(`事件数 ${events.length} != time.seq ${time.seq}`);
  const ids = events.map((e) => Number(String(e.id || '').replace(/^E/, '')));
  const maxId = ids.reduce((m, n) => (Number.isFinite(n) && n > m ? n : m), 0);
  if (maxId !== time.seq) problems.push(`最大事件号 E${maxId} != time.seq ${time.seq}`);
  const last = events[events.length - 1];
  if (!last || last.day !== time.day) problems.push('末事件 day != time.day');
  if (!state || state.day !== time.day) problems.push('state.day != time.day');
  if (!Array.isArray(state.regions) || !state.regions.length) problems.push('state.regions 为空');

  const actualCounts = {};
  for (const e of events) actualCounts[e.region_id] = (actualCounts[e.region_id] || 0) + 1;
  for (const r of state.regions || []) {
    if (actualCounts[r.id] !== r.events) {
      problems.push(`区域 ${r.id} 事件数 ${actualCounts[r.id]} != 结算 ${r.events}`);
    }
  }
  for (const rid of Object.keys(actualCounts)) {
    if (!(state.regions || []).some((r) => r.id === rid)) problems.push(`事件区 ${rid} 不在结算态`);
  }
  if (problems.length) throw new Error('真实世界数据一致性失败，拒绝伪造：' + problems.join('; '));

  return {
    time, state, events,
    sourceDigests: {
      time: rawDigest(timeRaw), events: rawDigest(eventsRaw), state: rawDigest(stateRaw),
    },
  };
}

function parseArgs(argv) {
  const o = { days: 30, seed: 7, json: false, out: DEFAULT_OUT, help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--days') o.days = Number(argv[++i]);
    else if (a === '--seed') o.seed = Number(argv[++i]);
    else if (a === '--out') o.out = argv[++i];
    else if (a === '--json') o.json = true;
    else if (a === '--help' || a === '-h') o.help = true;
  }
  return o;
}

function buildReplay(world, opts) {
  const day = world.time.day;
  const days = Math.max(1, Math.min(day, Math.floor(opts.days)));
  const fromDay = day - days + 1;
  const window = world.events.filter((e) => e.day >= fromDay && e.day <= day);

  const byDay = new Map();
  for (const e of window) {
    if (!byDay.has(e.day)) byDay.set(e.day, []);
    byDay.get(e.day).push(e);
  }
  const ticks = [...byDay.entries()].sort((a, b) => a[0] - b[0]).map(([d, evs]) => {
    const regionCounts = {};
    const typeCounts = {};
    for (const e of evs) {
      regionCounts[e.region_id] = (regionCounts[e.region_id] || 0) + 1;
      typeCounts[e.type] = (typeCounts[e.type] || 0) + 1;
    }
    const core = {
      source: 'offline', day: d,
      seqStart: Number(String(evs[0].id).replace(/^E/, '')),
      seqEnd: Number(String(evs[evs.length - 1].id).replace(/^E/, '')),
      events: evs.length, regionCounts, typeCounts,
    };
    return { ...core, digest: adopt.sha256(adopt.canonical(core)) };
  });

  const regionCounts = {};
  const typeCounts = {};
  for (const e of window) {
    regionCounts[e.region_id] = (regionCounts[e.region_id] || 0) + 1;
    typeCounts[e.type] = (typeCounts[e.type] || 0) + 1;
  }
  // 需求与计划属于「世界态」，按全部 573 条真实事件派生；离线 tick 才按末 N 天窗口。
  const needs = adopt.deriveNeeds({ regions: world.state.regions, events: world.events });
  const plan = adopt.derivePlan({ regions: world.state.regions, events: world.events }, needs);
  const core = {
    schema: 'flux.world-replay/1',
    source: {
      kind: 'real-snapshot',
      asOfDay: day,
      seq: world.time.seq,
      day685: 'ABSENT: not reconstructed, not asserted',
      files: {
        time: { path: rel(TIME_PATH), sha256: world.sourceDigests.time },
        events: { path: rel(EVENTS_PATH), sha256: world.sourceDigests.events, lines: world.events.length },
        state: { path: rel(STATE_PATH), sha256: world.sourceDigests.state },
      },
    },
    run: {
      days, seed: opts.seed, fromDay, toDay: day,
      seedNote: 'seed is a deterministic run tag only; no PRNG is used',
    },
    replay: {
      windowEvents: window.length,
      firstEvent: window.length ? window[0].id : null,
      lastEvent: window.length ? window[window.length - 1].id : null,
      regionCounts, typeCounts,
      offlineTickBatches: ticks.length,
      ticks,
    },
    derived: {
      basis: 'full real day573 snapshot (573 events + 9 settled regions)',
      needs: needs.needs,
      plan,
      rules: adopt.RULES,
    },
  };
  const digest = adopt.sha256(adopt.canonical(core));
  return { ...core, digest };
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) {
    process.stdout.write('Usage: node tools/world-run.mjs [--days 30] [--seed 7] [--json] [--out <dir>]\n');
    return 0;
  }
  const world = loadRealWorld();
  const a = buildReplay(world, opts);
  const b = buildReplay(world, opts);
  const bytesA = Buffer.from(adopt.canonical(a) + '\n', 'utf8');
  const bytesB = Buffer.from(adopt.canonical(b) + '\n', 'utf8');
  const identical = bytesA.equals(bytesB);

  fs.mkdirSync(opts.out, { recursive: true });
  const aPath = path.join(opts.out, 'replay-a.json');
  const bPath = path.join(opts.out, 'replay-b.json');
  fs.writeFileSync(aPath, bytesA);
  fs.writeFileSync(bPath, bytesB);

  const shaA = rawDigest(bytesA);
  const shaB = rawDigest(bytesB);
  const receiptPath = DEFAULT_RECEIPT;
  fs.mkdirSync(path.dirname(receiptPath), { recursive: true });
  const receipt = {
    schema: 'flux.replay-receipt/1',
    status: 'candidate',
    accepted: false,
    notAuthoritative: true,
    tool: 'world-run',
    source: a.source,
    run: a.run,
    replayDigest: a.digest,
    runs: [
      { path: rel(aPath), sha256: shaA },
      { path: rel(bPath), sha256: shaB },
    ],
    byteIdentical: identical,
    note: 'Derived from real day573 snapshot; two in-process passes byte-identical. Not an accepted world state; day685 absent.',
  };
  fs.writeFileSync(receiptPath, JSON.stringify(receipt, null, 2) + '\n', 'utf8');

  if (opts.json) {
    process.stdout.write(JSON.stringify({
      ok: identical,
      replayDigest: a.digest,
      byteIdentical: identical,
      sha256a: shaA,
      sha256b: shaB,
      sourceDay: a.source.asOfDay,
      day685: a.source.day685,
      offlineTickBatches: a.replay.offlineTickBatches,
      windowEvents: a.replay.windowEvents,
      artifacts: { a: rel(aPath), b: rel(bPath), receipt: rel(receiptPath) },
    }, null, 2) + '\n');
  } else {
    process.stdout.write(`world-run day=${a.source.asOfDay} window=${a.run.fromDay}..${a.run.toDay} events=${a.replay.windowEvents}\n`);
    process.stdout.write(`replayDigest=${a.digest}\n`);
    process.stdout.write(`sha256(a)=${shaA}\nsha256(b)=${shaB}\nbyteIdentical=${identical}\n`);
    process.stdout.write(`artifacts: ${rel(aPath)}, ${rel(bPath)}, ${rel(receiptPath)}\n`);
  }
  return identical ? 0 : 1;
}

try { process.exitCode = main(); }
catch (e) { process.stderr.write(String(e && e.stack || e) + '\n'); process.exitCode = 1; }
