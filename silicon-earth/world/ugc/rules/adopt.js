/* W2 / job 14 —— 世界侧采用规则（D15 / D16，PLAN-v2 P0–P3）
 *
 * 唯一责任：把作者包里的「声明式参数」在世界侧结算成 Adoption。
 *   - 作者包禁 effects / affects；本文件从不读这两类字段，遇到直接抛错。
 *   - review.status=pass 只解锁候选：零 trials / 无世界需求时 status=pending，绝不是 adopted。
 *   - 证据绑内容：workDigest / evidence.dryrun.digest / evidence.review.contentDigest 必须同值。
 *   - 纯函数、无 I/O、无 Date.now()、无随机数：同一输入永远同一输出。
 *
 * CommonJS，供 .mjs 工具通过 createRequire 或 ESM default import 使用。
 */
'use strict';

const crypto = require('node:crypto');

const RULE_ID = 'rules/adopt';
const RULE_VERSION = '0.1.0';
const RULES = Object.freeze({ id: RULE_ID, version: RULE_VERSION });
const DIGEST_RE = /^sha256:[0-9a-f]{64}$/;
const ISO_Z_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/;
const HELPFUL_TRIALS_REQUIRED = 2;
const FORBIDDEN_KEYS = Object.freeze(['effects', 'affects']);

function cmp(a, b) { return a < b ? -1 : a > b ? 1 : 0; }

function canonical(value) {
  if (value === null) return 'null';
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (typeof value === 'object') {
    return '{' + Object.keys(value).sort(cmp)
      .map((k) => JSON.stringify(k) + ':' + canonical(value[k])).join(',') + '}';
  }
  return JSON.stringify(value);
}

function sha256(text) {
  return 'sha256:' + crypto.createHash('sha256').update(text, 'utf8').digest('hex');
}

function num(value, fallback) {
  const n = Number(value);
  return Number.isFinite(n) ? n : fallback;
}

function round3(n) { return Math.round(n * 1000) / 1000; }

/** 扫描任意嵌套对象/数组，返回所有 effects/affects 键的路径。 */
function findDeclaredEffects(root) {
  const hits = [];
  (function walk(v, p) {
    if (!v || typeof v !== 'object') return;
    for (const [k, val] of Object.entries(v)) {
      const at = p ? p + '.' + k : k;
      if (FORBIDDEN_KEYS.includes(k)) hits.push(at);
      walk(val, at);
    }
  })(root, '');
  return hits;
}

function assertNoDeclaredEffects(pkg) {
  const hits = findDeclaredEffects(pkg);
  if (hits.length) {
    throw new Error('package declares effects/affects (D15 forbidden): ' + hits.join(', '));
  }
  return true;
}

/** 内容寻址公式（pkg-check 与 adopt 共用同一实现）：
 *  digest = sha256( canonical({
 *      workId, version, role,
 *      params: { values },
 *      channels: { <name>: 'sha256:<hex of raw channel bytes>' }
 *  }) )
 *  覆盖 workId/version/role/params.values/通道文件哈希；不含 review/证据本身。
 */
function workDigestFromManifest({ workId, version, role, values, channels }) {
  return sha256(canonical({
    workId,
    version,
    role,
    params: { values: values && typeof values === 'object' ? values : {} },
    channels: channels && typeof channels === 'object' ? channels : {},
  }));
}

/** 从真实事件 + 结算态派生世界需求（不手写、不伪造）。 */
function deriveNeeds(world) {
  const regions = Array.isArray(world && world.regions) ? world.regions : [];
  const events = Array.isArray(world && world.events) ? world.events : [];
  const byRegion = {};
  for (const r of regions) {
    byRegion[r.id] = {
      name: r.name, positivity: r.positivity, state: r.state,
      events: r.events, types: {},
    };
  }
  for (const e of events) {
    const bucket = byRegion[e.region_id];
    if (!bucket) continue;
    const t = e.type || 'unknown';
    bucket.types[t] = (bucket.types[t] || 0) + 1;
  }
  let memorial = 0;
  let tool = 0;
  for (const b of Object.values(byRegion)) {
    if (b.state === 'dispersing' || b.state === 'waiting') memorial += b.types.help || 0;
    if (b.state === 'repairing' || b.state === 'waiting') tool += b.types.repair || 0;
  }
  return { needs: { memorial, tool }, byRegion };
}

const NEXT_BY_STATE = Object.freeze({
  dispersing: 'repair', repairing: 'repair', waiting: 'teach', growing: 'visit',
});

/** A10：plan.json{who,next,why} 从真实区域态与真实事件派生。 */
function derivePlan(world, needs) {
  const regions = Array.isArray(world && world.regions) ? world.regions : [];
  const events = Array.isArray(world && world.events) ? world.events : [];
  if (!regions.length) return { who: '', next: 'visit', why: 'no real regions available' };
  const target = [...regions].sort((a, b) =>
    (a.positivity - b.positivity) || cmp(a.id, b.id))[0];
  const actorCounts = {};
  for (const e of events) {
    if (e.region_id !== target.id) continue;
    for (const actor of (Array.isArray(e.actors) ? e.actors : [])) {
      actorCounts[actor] = (actorCounts[actor] || 0) + 1;
    }
  }
  const ranked = Object.entries(actorCounts).sort((a, b) => (b[1] - a[1]) || cmp(a[0], b[0]));
  const who = ranked.length ? ranked[0][0] : target.id;
  const next = NEXT_BY_STATE[target.state] || 'visit';
  const resolvedNeeds = needs || deriveNeeds(world);
  const why = `${target.name}(${target.id}) positivity=${target.positivity} `
    + `state=${target.state} realEvents=${target.events}; ${who} appears `
    + `${actorCounts[who] || 0}x in that region; derivedNeeds `
    + `memorial=${resolvedNeeds.needs.memorial} tool=${resolvedNeeds.needs.tool}`;
  return { who, next, why };
}

/** 世界规则结算 effects。只读 params.values 与世界派生需求，绝不读作者声明的后果。 */
function computeEffects(work, world, at) {
  const role = work && work.role;
  const values = (work && work.params && work.params.values) || {};
  const needs = (world && world.needs) || { memorial: 0, tool: 0 };
  const withAt = (e) => (at ? { ...e, at } : e);
  if (role === 'memorial') {
    const comfort = num(values.comfort, 5);
    const served = Math.max(0, Math.min(needs.memorial, 1000));
    return [
      withAt({ metric: 'needs.memorial.comfort', value: round3(comfort * (1 + served / 100)), unit: 'score' }),
      withAt({ metric: 'needs.memorial.served', value: served, unit: 'residents' }),
    ];
  }
  if (role === 'tool') {
    return [
      withAt({ metric: 'power.saving', value: round3(num(values.powerSaving, 0)), unit: 'kw-day' }),
      withAt({ metric: 'labor.efficiency', value: round3(num(values.laborEfficiency, 0)), unit: 'pct' }),
    ];
  }
  return [withAt({ metric: 'presence.score', value: 1, unit: 'count' })];
}

function uniqueActorCount(world) {
  const set = new Set();
  for (const e of (world && world.events) || []) {
    for (const a of (Array.isArray(e.actors) ? e.actors : [])) set.add(a);
  }
  return set.size;
}

/** 产生符合 flux.adoption/1 的记录。review pass 只解锁候选；adopted 需世界规则再判。 */
function evaluateAdoption({
  pkg, instanceId, channelHashes, review, trials = [], world, at, by = 'world',
  dryrunPath = 'media/w2-adoption/candidates/dryrun.json',
}) {
  assertNoDeclaredEffects(pkg);
  const work = pkg.work;
  if (!work || !work.workId) throw new Error('missing pkg.work');
  if (!DIGEST_RE.test(String(work.digest || ''))) throw new Error('invalid work.digest');
  const digest = workDigestFromManifest({
    workId: work.workId, version: work.version, role: work.role,
    values: work.params && work.params.values, channels: channelHashes,
  });
  if (digest !== work.digest) throw new Error('channelHashes do not match work.digest');
  if (!ISO_Z_RE.test(String(at === undefined ? '' : at))) {
    // at 由调用方给确定性时间戳；本函数不读墙钟，绝不自行生成。
    throw new Error('evaluateAdoption requires deterministic ISO-Z `at`');
  }

  const needed = deriveNeeds(world);
  const relevantNeed = work.role === 'tool' ? needed.needs.tool : needed.needs.memorial;
  const helpful = trials.filter((t) => t.outcome === 'helpful').length;
  const harmful = trials.filter((t) => t.outcome === 'harmful').length;

  let status = 'pending';
  let refusedReason;
  const reviewMismatch = review && review.contentDigest && review.contentDigest !== digest;
  if (reviewMismatch) {
    status = 'refused';
    refusedReason = 'evidence contentDigest mismatch: review evidence invalidated by content change';
  } else if (!review || review.status !== 'pass') {
    status = 'pending'; // 未评审通过：连候选都未解锁
  } else if (relevantNeed <= 0) {
    status = 'pending'; // 解锁候选，但世界无此需求
  } else if (harmful > helpful) {
    status = 'refused';
    refusedReason = `world trials harmful(${harmful}) > helpful(${helpful}); need=${relevantNeed}`;
  } else if (helpful < HELPFUL_TRIALS_REQUIRED) {
    status = 'pending'; // 关键：review pass 不等于 adopted
  } else {
    status = 'adopted'; // 世界规则判定：评审 + 需求 + 足够 helpful 试用
  }

  const evidence = {
    dryrun: { path: dryrunPath, digest },
  };
  if (review && (review.status === 'pass' || review.status === 'fail')) {
    evidence.review = {
      status: review.status,
      contentDigest: review.contentDigest || '',
      by: review.by || 'world',
      at: review.at || at,
    };
  }
  if (trials.length) {
    evidence.trials = trials.map((t) => ({
      by: t.by, day: t.day, outcome: t.outcome, note: t.note || '',
    }));
  }

  const adoptionId = 'ad-' + sha256(canonical({ instanceId, digest, status, at }))
    .slice(7, 19);
  const record = {
    schema: 'flux.adoption/1',
    adoptionId,
    instanceId,
    workDigest: digest,
    scope: {
      residents: uniqueActorCount(world),
      radiusM: num(work.params && work.params.values && work.params.values.radiusM, 12),
      durationDays: num(world && world.windowDays, 30),
    },
    rules: { ...RULES },
    effects: computeEffects(work, { needs: needed.needs }, at),
    evidence,
    status,
    at,
    by: status === 'adopted' ? 'world' : by,
  };
  if (refusedReason) record.refusedReason = refusedReason;
  return record;
}

/** 校验证据是否仍绑定当前内容；内容一改，旧证据即失效。 */
function checkEvidenceBinding(adoption, digest) {
  const mismatches = [];
  const pairs = [
    ['workDigest', adoption && adoption.workDigest],
    ['evidence.dryrun.digest', adoption && adoption.evidence && adoption.evidence.dryrun && adoption.evidence.dryrun.digest],
    ['evidence.review.contentDigest', adoption && adoption.evidence && adoption.evidence.review && adoption.evidence.review.contentDigest],
  ];
  for (const [field, value] of pairs) {
    if (value !== undefined && value !== digest) mismatches.push(field + '=' + String(value));
  }
  return { ok: mismatches.length === 0, mismatches };
}

module.exports = {
  RULES,
  RULE_ID,
  RULE_VERSION,
  HELPFUL_TRIALS_REQUIRED,
  canonical,
  sha256,
  cmp,
  findDeclaredEffects,
  assertNoDeclaredEffects,
  workDigestFromManifest,
  deriveNeeds,
  derivePlan,
  computeEffects,
  evaluateAdoption,
  checkEvidenceBinding,
};
