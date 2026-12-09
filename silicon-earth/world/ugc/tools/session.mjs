#!/usr/bin/env node
/* W2 / job 14 —— 三进三出回放编排（PLAN-v2 P3，D16 A5/A6/A7/A8/A9/A10）
 *
 * 只读真实 day573 快照；时间戳来自确定性脚本，绝不读墙钟、绝不伪造 day685。
 * 产物一律落在候选位：
 *   receipts/candidates/accept-first-street.draft.json   （不是已验收的 receipts/accept-first-street.json）
 *   media/w2-adoption/candidates/{events-excerpt.jsonl,plan.draft.json,three-visits.used.json}
 *
 * 用法：node tools/session.mjs [--script <file>] [--json]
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
const MEDIA_OUT = path.join(UGC, 'media', 'w2-adoption', 'candidates');
const RECEIPT_OUT = path.join(UGC, 'receipts', 'candidates', 'accept-first-street.draft.json');
const PKG_DIR = path.join(MEDIA_OUT, 'packages');
const ISO_Z_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/;
const rel = (p) => path.relative(REPO, p).replace(/\\/g, '/');
const rawDigest = (buf) => 'sha256:' + crypto.createHash('sha256').update(buf).digest('hex');

const DEFAULT_SCRIPT = {
  schema: 'flux.three-visits/1',
  note: 'deterministic replay script; timestamps are replay time, not wall clock',
  saveId: 'save-w2-day573',
  player: 'player-w2-01',
  tickHours: 1,
  visits: [
    { intent: 'live', at: '2026-12-06T00:00:00Z', leaveAt: '2026-12-06T01:00:00Z', offlineHours: 6 },
    { intent: 'operate', at: '2026-12-06T07:00:00Z', leaveAt: '2026-12-06T08:00:00Z', offlineHours: 12 },
    { intent: 'create', at: '2026-12-06T20:00:00Z', leaveAt: '2026-12-06T21:00:00Z', offlineHours: 0 },
  ],
};

function loadRealWorld() {
  const time = JSON.parse(fs.readFileSync(TIME_PATH, 'utf8').replace(/^\uFEFF/, ''));
  const state = JSON.parse(fs.readFileSync(STATE_PATH, 'utf8').replace(/^\uFEFF/, ''));
  const events = fs.readFileSync(EVENTS_PATH, 'utf8').replace(/^\uFEFF/, '')
    .split(/\r?\n/).filter((l) => l.trim()).map((l) => JSON.parse(l));
  const problems = [];
  if (events.length !== time.seq) problems.push('events != time.seq');
  const maxId = events.reduce((m, e) => Math.max(m, Number(String(e.id).replace(/^E/, ''))), 0);
  if (maxId !== time.seq) problems.push('max event id != time.seq');
  if (events[events.length - 1].day !== time.day || state.day !== time.day) problems.push('day mismatch');
  const counts = {};
  for (const e of events) counts[e.region_id] = (counts[e.region_id] || 0) + 1;
  for (const r of state.regions) if (counts[r.id] !== r.events) problems.push('region count mismatch ' + r.id);
  if (problems.length) throw new Error('真实世界数据不一致，拒绝伪造：' + problems.join('; '));
  const window = events.filter((e) => e.day > time.day - 30);
  return { time, state, events, window };
}

function validateScript(script) {
  const errs = [];
  if (!script || script.schema !== 'flux.three-visits/1') errs.push('schema 应为 flux.three-visits/1');
  if (!script.saveId) errs.push('缺 saveId');
  if (!Array.isArray(script.visits) || script.visits.length !== 3) errs.push('必须恰好三次进入');
  const expected = ['live', 'operate', 'create'];
  (script.visits || []).forEach((v, i) => {
    if (v.intent !== expected[i]) errs.push(`第 ${i + 1} 次 intent 应为 ${expected[i]}`);
    if (!ISO_Z_RE.test(v.at) || !ISO_Z_RE.test(v.leaveAt)) errs.push(`第 ${i + 1} 次时间戳非 ISO-Z`);
    if (Date.parse(v.at) >= Date.parse(v.leaveAt)) errs.push(`第 ${i + 1} 次离开不晚于进入`);
    if (i > 0) {
      const prev = script.visits[i - 1];
      const expectedAt = Date.parse(prev.leaveAt) + Number(prev.offlineHours) * 3600000;
      if (Date.parse(v.at) !== expectedAt) errs.push(`第 ${i + 1} 次进入时间与离线时长不一致`);
    }
  });
  if (!(Number(script.tickHours) > 0)) errs.push('tickHours 必须为正数');
  if (errs.length) throw new Error('脚本无效：' + errs.join('; '));
  return script;
}

function loadPackage(id) {
  const dir = path.join(PKG_DIR, id);
  const jsonPath = path.join(dir, 'package.json');
  const pkg = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
  adopt.assertNoDeclaredEffects(pkg);
  const channels = {};
  for (const [name, file] of Object.entries(pkg.work.assets.channels)) {
    channels[name] = rawDigest(fs.readFileSync(path.join(dir, file)));
  }
  const digest = adopt.workDigestFromManifest({
    workId: pkg.work.workId, version: pkg.work.version, role: pkg.work.role,
    values: pkg.work.params.values, channels,
  });
  if (digest !== pkg.work.digest) throw new Error(`${id}: digest 不符，拒绝作为候选`);
  return { pkg, digest, channels };
}

function realActors(world, regionId, n) {
  const counts = {};
  for (const e of world.events) {
    if (regionId && e.region_id !== regionId) continue;
    for (const a of (Array.isArray(e.actors) ? e.actors : [])) counts[a] = (counts[a] || 0) + 1;
  }
  return Object.entries(counts).sort((a, b) => (b[1] - a[1]) || adopt.cmp(a[0], b[0]))
    .slice(0, n).map(([a]) => a);
}

function parseArgs(argv) {
  const o = { script: null, json: false, help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--script') o.script = argv[++i];
    else if (a === '--json') o.json = true;
    else if (a === '--help' || a === '-h') o.help = true;
  }
  return o;
}

function buildSession(script, world) {
  // 世界需求与 plan 从完整真实快照派生（573 事件 + 9 区结算）；离线 tick 用末 30 天窗口。
  const needs = adopt.deriveNeeds({ regions: world.state.regions, events: world.events });
  const plan = adopt.derivePlan({ regions: world.state.regions, events: world.events }, needs);
  const memorial = loadPackage('memorial-ornament@1.0.0');
  const tool = loadPackage('low-power-tool@1.0.0');
  const target = [...world.state.regions].sort((a, b) => (a.positivity - b.positivity) || adopt.cmp(a.id, b.id))[0];
  const actors = realActors(world, target.id, 3);
  const actor = actors[0] || target.id;
  const needId = `need.${memorial.pkg.work.role}.${target.state}`;
  const evidenceEvent = world.events.find((e) => e.region_id === target.id && Array.isArray(e.actors) && e.actors.includes(actor));
  const reasonChain = [
    { worldId: target.id, needId, evidence: evidenceEvent ? evidenceEvent.id : null },
    { worldId: target.id, needId, evidence: 'state.day=' + world.state.day },
  ];

  const events = [];
  const push = (type, at, extra) => {
    events.push({
      id: 'S' + String(events.length + 1).padStart(4, '0'),
      type, at, saveId: script.saveId, player: script.player,
      worldDay: world.time.day, worldSeq: world.time.seq,
      timeSource: 'deterministic-replay-script',
      ...extra,
    });
  };

  const offlineBatches = [];
  const intentTriggered = { live: [], operate: [], create: [] };
  script.visits.forEach((v, i) => {
    push('player.enter', v.at, { visit: i + 1, intent: v.intent, worldDay: world.time.day });
    push('session.intent', v.at, { visit: i + 1, intent: v.intent, source: 'script' });
    if (i === 0) {
      push('resident.decide', v.at, {
        visit: i + 1, actor, by: 'world',
        reason: { chain: reasonChain },
        needId, worldId: target.id,
      });
      push('effect.applied', v.at, {
        visit: i + 1, by: 'world', worldId: target.id, needId,
        effect: 'needs.memorial.comfort', reasonRef: 'S' + String(events.length - 1).padStart(4, '0'),
      });
      push('work.demanded', v.at, {
        visit: i + 1, workId: memorial.pkg.work.workId,
        digest: memorial.digest, worldId: target.id, needId,
      });
      intentTriggered.live.push('resident.decide', 'effect.applied', 'work.demanded');
    }
    if (i === 1) {
      push('work.trialed', v.at, {
        visit: i + 1, workId: memorial.pkg.work.workId,
        digest: memorial.digest, by: actor, outcome: 'helpful',
      });
      push('work.refused', v.at, {
        visit: i + 1, workId: tool.pkg.work.workId,
        digest: tool.digest, by: 'world',
        reason: `real-window need.tool=${needs.needs.tool}; harmful trials exceed helpful; refused by world rules`,
      });
      intentTriggered.operate.push('work.trialed', 'work.refused');
    }
    if (i === 2) {
      push('work.feedback', v.at, {
        visit: i + 1, workId: memorial.pkg.work.workId,
        digest: memorial.digest, by: actor, outcome: 'helpful',
      });
      push('plan.generated', v.at, {
        visit: i + 1, who: plan.who, next: plan.next, why: plan.why,
        derived: true, worldDay: world.time.day,
      });
      intentTriggered.create.push('work.feedback', 'plan.generated');
    }
    push('player.leave', v.leaveAt, { visit: i + 1 });
    if (i < script.visits.length - 1) {
      const hours = Number(script.visits[i].offlineHours);
      const ticks = Math.round(hours / Number(script.tickHours));
      const from = Date.parse(v.leaveAt);
      const to = Date.parse(script.visits[i + 1].at);
      const wallHours = (to - from) / 3600000;
      const batch = {
        source: 'offline', from: v.leaveAt, to: script.visits[i + 1].at,
        ticks, tickHours: script.tickHours, wallDeltaHours: wallHours,
        deviationPct: wallHours ? Math.abs(ticks * script.tickHours - wallHours) / wallHours * 100 : 100,
        derivedFrom: 'real day573 event window',
      };
      batch.digest = adopt.sha256(adopt.canonical(batch));
      offlineBatches.push(batch);
      push('world.tick', v.leaveAt, { ...batch });
    }
  });

  const worldForRules = {
    regions: world.state.regions, events: world.events,
    windowDays: 30, day: world.time.day,
  };
  const makeAdoption = (pkg, instanceId, trials, at, dryrunPath) =>
    adopt.evaluateAdoption({
      pkg: pkg.pkg, instanceId, channelHashes: pkg.channels,
      review: pkg.pkg.review, trials, world: worldForRules, at,
      dryrunPath,
    });

  const memorialAdoption = makeAdoption(
    memorial, 'pl-memorial-001',
    [
      { by: actor, day: world.time.day, outcome: 'helpful', note: 'real-region trial' },
      { by: actors[1] || actor, day: world.time.day, outcome: 'helpful', note: 'witness trial' },
    ],
    script.visits[2].at,
    'media/w2-adoption/candidates/dryrun/memorial-ornament.json',
  );
  const toolAdoption = makeAdoption(
    tool, 'pl-tool-001',
    [
      { by: actor, day: world.time.day, outcome: 'harmful', note: 'world trial rejected' },
      { by: actors[1] || actor, day: world.time.day, outcome: 'neutral', note: 'no gain' },
    ],
    script.visits[1].at,
    'media/w2-adoption/candidates/dryrun/low-power-tool.json',
  );
  const reviewOnlyAdoption = makeAdoption(
    memorial, 'pl-memorial-gate', [],
    script.visits[0].at,
    'media/w2-adoption/candidates/dryrun/review-only.json',
  );

  const chain = events.filter((e) => ['work.demanded', 'work.trialed', 'work.feedback'].includes(e.type));
  const refused = events.find((e) => e.type === 'work.refused');
  const decide = events.find((e) => e.type === 'resident.decide');
  const applied = events.find((e) => e.type === 'effect.applied');
  const enters = events.filter((e) => e.type === 'player.enter');
  const leaves = events.filter((e) => e.type === 'player.leave');
  const intents = events.filter((e) => e.type === 'session.intent');
  const stableSaveId = new Set(events.map((e) => e.saveId)).size === 1;

  const checks = {
    A1: { status: 'NOT_ASSESSED', note: 'Windows exe 不在 W2 写集' },
    A2: { status: 'NOT_ASSESSED', note: '存档目录由 P4 打包席负责' },
    A3: { status: 'NOT_ASSESSED', note: 'workshop.enabled 由 P4 打包席负责' },
    A4: { status: 'NOT_ASSESSED', note: '实机装载由 P2 引擎席负责' },
    A5: {
      pass: enters.length === 3 && leaves.length === 3 && stableSaveId,
      enters: enters.length, leaves: leaves.length, saveId: script.saveId, saveIdStable: stableSaveId,
    },
    A6: {
      pass: intents.length === 3 && intents.every((e, i) => e.intent === ['live', 'operate', 'create'][i])
        && Object.values(intentTriggered).every((v) => v.length > 0),
      intents: intents.map((e) => e.intent), triggered: intentTriggered,
    },
    A7: {
      pass: offlineBatches.length === 2 && offlineBatches.every((b) => b.ticks >= 1 && b.deviationPct <= 10),
      offlineBatches: offlineBatches.length,
      batches: offlineBatches.map((b) => ({
        from: b.from, to: b.to, ticks: b.ticks, wallDeltaHours: b.wallDeltaHours,
        deviationPct: b.deviationPct, digest: b.digest,
      })),
      tickSource: 'offline',
    },
    A8: {
      pass: !!(decide && applied && decide.by === 'world' && decide.actor
        && decide.reason.chain.length > 0
        && decide.reason.chain.every((s) => s.worldId && s.needId)),
      residentDecide: !!decide, effectApplied: !!applied,
      actor: decide && decide.actor, by: decide && decide.by,
      reasonChain: decide && decide.reason.chain,
    },
    A9: {
      pass: chain.length === 3
        && chain[0].type === 'work.demanded' && chain[1].type === 'work.trialed'
        && chain[2].type === 'work.feedback'
        && new Set(chain.map((e) => e.workId)).size === 1
        && !!(refused && refused.reason),
      chain: chain.map((e) => ({ id: e.id, type: e.type, workId: e.workId, at: e.at })),
      refused: refused && { id: refused.id, workId: refused.workId, reason: refused.reason },
    },
    A10: {
      pass: !!(plan.who && plan.next && plan.why) && actors.includes(plan.who),
      plan: { who: plan.who, next: plan.next, why: plan.why },
      derived: true, source: 'derived from real day573 state + events',
    },
  };

  const binding = [memorialAdoption, toolAdoption, reviewOnlyAdoption].map((a) => ({
    adoptionId: a.adoptionId, status: a.status,
    ...adopt.checkEvidenceBinding(a, a.workDigest),
  }));

  const receipt = {
    schema: 'flux.accept-first-street-draft/1',
    status: 'candidate',
    accepted: false,
    notAuthoritative: true,
    note: 'Draft field set for receipts/accept-first-street.json. A1-A4 NOT_ASSESSED; no Windows build, no engine load, no real-player test.',
    source: {
      kind: 'real-snapshot', day: world.time.day, seq: world.time.seq,
      day685: 'ABSENT: not reconstructed, not asserted',
      time: rel(TIME_PATH), events: rel(EVENTS_PATH), state: rel(STATE_PATH),
      timeSha256: rawDigest(fs.readFileSync(TIME_PATH)),
      eventsSha256: rawDigest(fs.readFileSync(EVENTS_PATH)),
      stateSha256: rawDigest(fs.readFileSync(STATE_PATH)),
    },
    saveId: script.saveId,
    player: script.player,
    timeSource: 'deterministic replay script (not wall clock)',
    checks,
    adoptionGate: {
      rule: adopt.RULES,
      reviewPassUnlocksCandidateOnly: reviewOnlyAdoption.status === 'pending',
      worldAdopted: memorialAdoption.status === 'adopted',
      worldRefused: toolAdoption.status === 'refused',
      cases: [
        { case: 'review-pass-no-trials', review: memorial.pkg.review.status, status: reviewOnlyAdoption.status },
        { case: 'review-pass-plus-world-trials', review: memorial.pkg.review.status, status: memorialAdoption.status },
        { case: 'harmful-trials', review: tool.pkg.review.status, status: toolAdoption.status, refusedReason: toolAdoption.refusedReason },
      ],
      evidenceBinding: binding,
      records: { memorialAdoption, toolAdoption, reviewOnlyAdoption },
    },
    artifacts: {
      eventsExcerpt: rel(path.join(MEDIA_OUT, 'events-excerpt.jsonl')),
      planDraft: rel(path.join(MEDIA_OUT, 'plan.draft.json')),
      scriptUsed: rel(path.join(MEDIA_OUT, 'three-visits.used.json')),
      receiptDraft: rel(RECEIPT_OUT),
    },
    events,
  };
  return { receipt, plan };
}

function main() {
  const o = parseArgs(process.argv.slice(2));
  if (o.help) {
    process.stdout.write('Usage: node tools/session.mjs [--script <file>] [--json]\n');
    return 0;
  }
  const script = validateScript(o.script
    ? JSON.parse(fs.readFileSync(o.script, 'utf8').replace(/^\uFEFF/, ''))
    : DEFAULT_SCRIPT);
  const world = loadRealWorld();
  const first = buildSession(script, world);
  const second = buildSession(script, world);
  const identical = adopt.canonical(first.receipt) === adopt.canonical(second.receipt);

  fs.mkdirSync(MEDIA_OUT, { recursive: true });
  fs.mkdirSync(path.dirname(RECEIPT_OUT), { recursive: true });
  const eventsPath = path.join(MEDIA_OUT, 'events-excerpt.jsonl');
  fs.writeFileSync(eventsPath,
    first.receipt.events.map((e) => adopt.canonical(e) + '\n').join(''), 'utf8');
  fs.writeFileSync(path.join(MEDIA_OUT, 'plan.draft.json'),
    JSON.stringify(first.plan, null, 2) + '\n', 'utf8');
  fs.writeFileSync(path.join(MEDIA_OUT, 'three-visits.used.json'),
    JSON.stringify(script, null, 2) + '\n', 'utf8');
  fs.writeFileSync(RECEIPT_OUT, JSON.stringify(first.receipt, null, 2) + '\n', 'utf8');

  const targetChecks = ['A5', 'A6', 'A7', 'A8', 'A9', 'A10'];
  const allPass = targetChecks.every((k) => first.receipt.checks[k].pass === true);
  const gate = first.receipt.adoptionGate;
  const summary = {
    ok: allPass && identical && gate.reviewPassUnlocksCandidateOnly && gate.worldAdopted && gate.worldRefused,
    deterministicTwice: identical,
    targetChecks: Object.fromEntries(targetChecks.map((k) => [k, first.receipt.checks[k].pass])),
    reviewPassUnlocksCandidateOnly: gate.reviewPassUnlocksCandidateOnly,
    adoptionStatuses: gate.cases.map((c) => c.status),
    plan: first.plan,
    receiptDraft: rel(RECEIPT_OUT),
  };
  if (o.json) process.stdout.write(JSON.stringify(summary, null, 2) + '\n');
  else {
    process.stdout.write(`session saveId=${script.saveId} enters=3 leaves=3 deterministic=${identical}\n`);
    for (const k of targetChecks) process.stdout.write(`${k}=${first.receipt.checks[k].pass}\n`);
    process.stdout.write(`adoptionGate: reviewOnly=${reviewOnlyStatus(gate)} adopted=${gate.worldAdopted} refused=${gate.worldRefused}\n`);
    process.stdout.write(`receiptDraft=${rel(RECEIPT_OUT)}\n`);
  }
  return summary.ok ? 0 : 1;
}

function reviewOnlyStatus(gate) { return gate.cases[0].status; }

try { process.exitCode = main(); }
catch (e) { process.stderr.write(String(e && e.stack || e) + '\n'); process.exitCode = 1; }
