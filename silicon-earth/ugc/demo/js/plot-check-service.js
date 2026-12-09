/* plot-check-service.js — M9-3 校验服务（提交 → 机检 → 结果；超时转人工）
 *
 * 职责：把「一次提交的机检」做成可追踪的工单，而不是按钮里的一段内联判断。
 *   - 六态工单：queued → checking → passed / failed / error，任何未结案工单都可被转 manual；
 *   - 判据不在本层：validator 注入（页面 = UGC.rules.check()，Node = validate-plot.mjs）；
 *   - 超时只有一个权威：sweep()。run() 不自建定时器，避免人工接管与迟到结果互相覆盖；
 *   - 内容版本用于「同内容复用」，与 M9-2 同算法（v1-<16hex>），但不依赖其是否加载；
 *   - 工单不进地块 JSON（schema 拒绝未知字段），台账走 dump()。
 *
 * 本层不碰 DOM，也不读文件；浏览器挂 UGC.plotCheckService，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotCheckService = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const JOB_SCHEMA = 'flux.checkservice/1';
  const DEFAULT_TIMEOUT = 90 * 1000;
  const MIN_TIMEOUT = 1;
  const MAX_TIMEOUT = 10 * 60 * 1000;
  const DEFAULT_MAX_JOBS = 256;
  const MAX_JOBS_LIMIT = 100000;
  const MAX_ISSUES = 500;
  const MAX_CODE = 40;
  const MAX_MSG = 200;
  const MAX_PATH = 120;
  const MAX_NOTE = 200;
  const MAX_SOURCE = 64;
  const MAX_REVIEWER = 32;

  // 与 plot.schema.json 的 properties.id.pattern 完全一致
  const ID_SOURCE = '^[a-z0-9-]+/p-[0-9]{4}$';
  const ID_RE = new RegExp(ID_SOURCE);

  const STATES = ['queued', 'checking', 'passed', 'failed', 'error', 'manual'];
  const CLOSED = { passed: true, failed: true, error: true };

  const CODE = {
    QUEUED: 'QUEUED',
    REUSE: 'REUSE',
    REPLAY: 'REPLAY',
    RUNNING: 'RUNNING',
    PASSED: 'PASSED',
    FAILED: 'FAILED',
    ERROR: 'ERROR',
    MANUAL: 'MANUAL',
    LATE: 'LATE',
    SWEPT: 'SWEPT',
    RESOLVED: 'RESOLVED',
    PASS: 'PASS',
    BLOCK: 'BLOCK',
    PENDING: 'PENDING',
    DONE: 'DONE',
    OK: 'OK',
    E_PLOT: 'E_PLOT',
    E_ID: 'E_ID',
    E_TIMEOUT: 'E_TIMEOUT',
    E_CYCLE: 'E_CYCLE',
    E_OP: 'E_OP',
    E_MAX: 'E_MAX',
    E_JOB: 'E_JOB',
    E_STATE: 'E_STATE',
    E_DECISION: 'E_DECISION'
  };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function normalizeText(value, max) {
    if (typeof value !== 'string') return null;
    const s = value.trim();
    return s ? s.slice(0, max) : null;
  }

  function validateId(id) {
    if (typeof id !== 'string' || !ID_RE.test(id)) return { ok: false, code: CODE.E_ID };
    return { ok: true, id: id };
  }

  function normalizeTimeout(value) {
    if (typeof value !== 'number' || !isFinite(value)) return null;
    const n = Math.floor(value);
    if (n < MIN_TIMEOUT || n > MAX_TIMEOUT) return null;
    return n;
  }

  function normalizeMaxJobs(value) {
    if (typeof value !== 'number' || !isFinite(value)) return null;
    const n = Math.floor(value);
    if (n < 1 || n > MAX_JOBS_LIMIT) return null;
    return n;
  }

  /** 排序键 JSON：与 plot-store / plot-version 同一语义（键序无关）。 */
  function canonical(value) {
    const seen = new Set();
    function walk(v) {
      if (v === null) return 'null';
      const t = typeof v;
      if (t === 'number') return isFinite(v) ? JSON.stringify(v) : 'null';
      if (t === 'string' || t === 'boolean') return JSON.stringify(v);
      if (t === 'undefined' || t === 'function' || t === 'symbol') return undefined;
      if (t !== 'object') return JSON.stringify(String(v));
      if (seen.has(v)) throw new Error('cycle');
      seen.add(v);
      let out;
      if (Array.isArray(v)) {
        const parts = [];
        for (let i = 0; i < v.length; i++) {
          const s = walk(v[i]);
          parts.push(s === undefined ? 'null' : s);
        }
        out = '[' + parts.join(',') + ']';
      } else {
        const parts = [];
        const keys = Object.keys(v).sort();
        for (const k of keys) {
          const s = walk(v[k]);
          if (s !== undefined) parts.push(JSON.stringify(k) + ':' + s);
        }
        out = '{' + parts.join(',') + '}';
      }
      seen.delete(v);
      return out;
    }
    const out = walk(value);
    return out === undefined ? 'null' : out;
  }

  function byteLength(text) {
    if (typeof TextEncoder !== 'undefined') return new TextEncoder().encode(text).length;
    if (typeof Buffer !== 'undefined') return Buffer.byteLength(text, 'utf8');
    return unescape(encodeURIComponent(text)).length;
  }

  function fnv1a(text, seed) {
    let h = seed >>> 0;
    for (let i = 0; i < text.length; i++) {
      h ^= text.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  }

  function hex8(n) {
    return ('00000000' + (n >>> 0).toString(16)).slice(-8);
  }

  function hashText(text) {
    if (typeof text !== 'string') return null;
    return hex8(fnv1a(text, 0x811c9dc5)) + hex8(fnv1a(text, 0x9e3779b9));
  }

  /** 内容哈希：顶层 version 是修订号（结果），不参与内容。 */
  function contentOf(plot) {
    const out = {};
    if (!isPlainObject(plot)) return out;
    for (const k of Object.keys(plot)) {
      if (k !== 'version') out[k] = plot[k];
    }
    return out;
  }

  function hashPlot(plot) {
    if (!isPlainObject(plot)) return { ok: false, code: CODE.E_PLOT };
    let text;
    try { text = canonical(contentOf(plot)); }
    catch (e) { return { ok: false, code: CODE.E_CYCLE }; }
    const h = hashText(text);
    return { ok: true, code: CODE.OK, hash: h, version: 'v1-' + h, bytes: byteLength(text) };
  }

  /* ── 机检结果归一 ─────────────────────────────── */

  function levelOf(value) {
    const s = String(value === undefined || value === null ? '' : value).toLowerCase();
    if (s === 'error' || s === 'err' || s === 'fatal') return 'error';
    if (s === 'warn' || s === 'warning') return 'warn';
    if (s === 'info' || s === 'note') return 'info';
    return '';
  }

  /** 页面 rules.check() 的 lvl:'ok' 条目不是问题，整条丢弃。 */
  function isPassMark(item) {
    if (!isPlainObject(item)) return false;
    const raw = item.level !== undefined ? item.level : item.lvl;
    const s = String(raw === undefined || raw === null ? '' : raw).toLowerCase();
    return s === 'ok' || s === 'pass' || s === 'passed' || s === 'success';
  }

  function mapItem(item, fallbackLevel) {
    if (typeof item === 'string') {
      const msg = item.trim();
      return msg ? { level: fallbackLevel, code: 'E_ISSUE', msg: msg.slice(0, MAX_MSG) } : null;
    }
    if (!isPlainObject(item)) return null;
    const raw = item.level !== undefined ? item.level : (item.lvl !== undefined ? item.lvl : fallbackLevel);
    const level = levelOf(raw) || fallbackLevel;
    const code = typeof item.code === 'string' && item.code.trim()
      ? item.code.trim().slice(0, MAX_CODE) : 'E_ISSUE';
    let msg = item.msg !== undefined ? item.msg : (item.message !== undefined ? item.message : '');
    msg = typeof msg === 'string' ? msg.trim() : String(msg === undefined || msg === null ? '' : msg);
    const out = { level: level, code: code, msg: msg.slice(0, MAX_MSG) };
    if (typeof item.path === 'string' && item.path.trim()) out.path = item.path.trim().slice(0, MAX_PATH);
    return out;
  }

  /**
   * 把 validator 的各种返回形状归一成 { error, counts, issues, truncated }。
   * 支持：boolean / 问题数组 / {issues} / {list}（rules.check） / {errors,warns} / {ok}。
   * 失败闭合：声明 ok:true 但仍有 error，照样判负；声明 ok:false 却没有明细，补 E_GATE。
   */
  function normalize(raw) {
    const issues = [];
    let truncated = false;
    let claimedOk = null;

    function add(list, fallbackLevel) {
      for (const item of list) {
        if (issues.length >= MAX_ISSUES) { truncated = true; break; }
        if (isPassMark(item)) continue;
        const mapped = mapItem(item, fallbackLevel);
        if (mapped) issues.push(mapped);
      }
    }

    if (raw === undefined || raw === null) {
      issues.push({ level: 'error', code: 'VALIDATOR_BAD_OUTPUT', msg: '机检器没有返回结果' });
    } else if (typeof raw === 'boolean') {
      if (!raw) issues.push({ level: 'error', code: 'E_GATE', msg: '机检判负' });
    } else if (Array.isArray(raw)) {
      add(raw, 'error');
    } else if (isPlainObject(raw)) {
      if (typeof raw.ok === 'boolean') claimedOk = raw.ok;
      if (Array.isArray(raw.issues)) add(raw.issues, 'error');
      else if (Array.isArray(raw.list)) add(raw.list, 'error');
      else if (Array.isArray(raw.errors)) {
        add(raw.errors, 'error');
        if (Array.isArray(raw.warns)) add(raw.warns, 'warn');
      } else if (typeof raw.ok !== 'boolean') {
        issues.push({ level: 'error', code: 'VALIDATOR_BAD_OUTPUT', msg: '机检结果形状无法识别' });
      }
    } else {
      issues.push({ level: 'error', code: 'VALIDATOR_BAD_OUTPUT', msg: '机检结果形状无法识别' });
    }

    const counts = { error: 0, warn: 0, info: 0 };
    for (const i of issues) counts[i.level] += 1;

    if (claimedOk === false && counts.error === 0) {
      issues.push({ level: 'error', code: 'E_GATE', msg: '机检声明未通过' });
      counts.error += 1;
    }

    return { error: counts.error > 0, counts: counts, issues: issues, truncated: truncated };
  }

  /**
   * 校验服务。
   * opts = { validator, now, timeout, maxJobs }
   *   validator 默认判据 (plot, meta) => 结果；run/submit 时可临时覆盖
   *   now       注入时钟（测试 / 未来服务端统一时间）
   *   timeout   默认超时（毫秒，1..10 分钟）
   *   maxJobs   工单表上限（只裁已结案的最旧工单）
   */
  function createService(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const clock = typeof o.now === 'function' ? o.now : function () { return Date.now(); };
    const defTimeout = o.timeout === undefined ? DEFAULT_TIMEOUT : normalizeTimeout(o.timeout);
    if (defTimeout === null) throw new TypeError('plot-check-service: 默认超时非法');
    const maxJobs = o.maxJobs === undefined ? DEFAULT_MAX_JOBS : normalizeMaxJobs(o.maxJobs);
    if (maxJobs === null) throw new TypeError('plot-check-service: maxJobs 非法');
    const optValidator = typeof o.validator === 'function' ? o.validator : null;

    const jobs = new Map();
    const snapshots = new Map();
    const ops = new Map();
    let seq = 0;

    function copyIssue(issue) {
      const out = { level: issue.level, code: issue.code, msg: issue.msg };
      if (issue.path !== undefined) out.path = issue.path;
      return out;
    }

    function view(job) {
      return {
        id: job.id,
        seq: job.seq,
        plotId: job.plotId,
        hash: job.hash,
        state: job.state,
        at: job.at,
        timeout: job.timeout,
        deadline: job.deadline,
        startedAt: job.startedAt,
        finishedAt: job.finishedAt,
        duration: job.duration,
        attempts: job.attempts,
        source: job.source,
        reason: job.reason,
        escalatedAt: job.escalatedAt,
        late: job.late,
        reviewedBy: job.reviewedBy,
        reviewedAt: job.reviewedAt,
        note: job.note,
        error: job.error,
        truncated: job.truncated,
        counts: { error: job.counts.error, warn: job.counts.warn, info: job.counts.info },
        issues: job.issues.map(copyIssue)
      };
    }

    function findReuse(plotId, version) {
      for (const job of jobs.values()) {
        if (job.plotId === plotId && job.hash === version && job.state !== 'error') return job;
      }
      return null;
    }

    function pruneFinal() {
      const finals = [];
      for (const job of jobs.values()) if (CLOSED[job.state]) finals.push(job);
      finals.sort(function (a, b) { return a.seq - b.seq; });
      let i = 0;
      while (jobs.size >= maxJobs && i < finals.length) {
        const job = finals[i++];
        jobs.delete(job.id);
        snapshots.delete(job.id);
      }
      return i;
    }

    function escalate(job, reason, t) {
      job.state = 'manual';
      job.reason = reason;
      job.escalatedAt = t;
      return job;
    }

    /** 落结果：ok = 是否通过；kind='error' 表示机检执行异常（不是内容判负）。 */
    function finish(job, normalized, t, kind) {
      job.counts = normalized.counts;
      job.issues = normalized.issues;
      job.truncated = normalized.truncated;
      job.error = normalized.error;
      job.state = kind === 'error' ? 'error' : (normalized.error ? 'failed' : 'passed');
      job.finishedAt = t;
      const from = job.startedAt === null ? job.at : job.startedAt;
      job.duration = Math.max(0, t - from);
      const code = job.state === 'error' ? CODE.ERROR : (job.state === 'passed' ? CODE.PASSED : CODE.FAILED);
      return {
        ok: job.state === 'passed',
        code: code,
        state: job.state,
        manual: false,
        counts: { error: job.counts.error, warn: job.counts.warn, info: job.counts.info },
        issues: job.issues.map(copyIssue),
        job: view(job)
      };
    }

    function submit(plot, options) {
      if (!isPlainObject(plot)) return { ok: false, code: CODE.E_PLOT };
      const v = validateId(plot.id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof plot.id === 'string' ? plot.id : '' };

      const p = options && typeof options === 'object' ? options : {};
      const timeout = p.timeout === undefined ? defTimeout : normalizeTimeout(p.timeout);
      if (timeout === null) return { ok: false, code: CODE.E_TIMEOUT, id: v.id };

      // 提交快照：机检看「提交那一刻」的内容，调用方后续改动不影响结论
      let snapshot;
      try { snapshot = JSON.parse(JSON.stringify(plot)); }
      catch (e) {
        const msg = String(e && e.message || '');
        return { ok: false, code: /circular|cycle/i.test(msg) ? CODE.E_CYCLE : CODE.E_PLOT, id: v.id };
      }

      const h = hashPlot(snapshot);
      if (!h.ok) return { ok: false, code: h.code, id: v.id };

      let opId = null;
      if (p.opId !== undefined && p.opId !== null) {
        opId = normalizeText(p.opId, MAX_NOTE);
        if (!opId) return { ok: false, code: CODE.E_OP, id: v.id };
      }
      if (opId) {
        const prev = ops.get(opId);
        if (prev) {
          if (prev.plotId !== v.id || prev.hash !== h.version) {
            return { ok: false, code: CODE.E_OP, id: v.id, opId: opId };
          }
          const old = jobs.get(prev.jobId);
          if (old) {
            return { ok: true, code: CODE.REPLAY, id: old.id, plotId: v.id, hash: h.version, job: view(old) };
          }
        }
      }

      if (p.reuse !== false) {
        const old = findReuse(v.id, h.version);
        if (old) {
          return { ok: true, code: CODE.REUSE, id: old.id, plotId: v.id, hash: h.version, job: view(old) };
        }
      }

      if (jobs.size >= maxJobs) {
        pruneFinal();
        if (jobs.size >= maxJobs) {
          return { ok: false, code: CODE.E_MAX, id: v.id, maxJobs: maxJobs };
        }
      }

      const t = clock();
      const job = {
        id: '',
        seq: 0,
        plotId: v.id,
        hash: h.version,
        state: 'queued',
        at: t,
        timeout: timeout,
        deadline: t + timeout,
        startedAt: null,
        finishedAt: null,
        duration: null,
        attempts: 0,
        source: normalizeText(p.source, MAX_SOURCE),
        reason: null,
        escalatedAt: null,
        late: false,
        reviewedBy: null,
        reviewedAt: null,
        note: null,
        error: false,
        truncated: false,
        counts: { error: 0, warn: 0, info: 0 },
        issues: []
      };
      job.seq = ++seq;
      job.id = 'ck-' + String(job.seq).padStart(4, '0');
      jobs.set(job.id, job);
      snapshots.set(job.id, snapshot);
      if (opId) ops.set(opId, { plotId: v.id, hash: h.version, jobId: job.id });

      return {
        ok: true,
        code: CODE.QUEUED,
        id: job.id,
        plotId: v.id,
        hash: h.version,
        job: view(job)
      };
    }

    function run(jobId, options) {
      const job = jobs.get(jobId);
      if (!job) return { ok: false, code: CODE.E_JOB, id: jobId };
      if (job.state === 'manual') return { ok: true, code: CODE.MANUAL, manual: true, job: view(job) };
      if (CLOSED[job.state]) return { ok: true, code: CODE.DONE, job: view(job) };

      const p = options && typeof options === 'object' ? options : {};
      const validator = typeof p.validator === 'function' ? p.validator : optValidator;
      const t = clock();

      if (job.deadline <= t) {
        escalate(job, job.state === 'checking' ? 'CHECK_TIMEOUT' : 'QUEUE_TIMEOUT', t);
        return { ok: true, code: CODE.MANUAL, manual: true, job: view(job) };
      }

      if (!validator) {
        return finish(job, {
          error: true,
          truncated: false,
          counts: { error: 1, warn: 0, info: 0 },
          issues: [{ level: 'error', code: 'E_VALIDATOR', msg: '未提供机检器' }]
        }, t, 'error');
      }

      job.state = 'checking';
      job.startedAt = t;
      job.attempts += 1;

      const snapshot = snapshots.get(job.id);
      let out;
      try {
        out = validator(snapshot === undefined ? null : snapshot, { job: view(job), id: job.plotId });
      } catch (e) {
        return settle(job.id, { thrown: true, error: String(e && e.message || e) });
      }

      if (out && typeof out.then === 'function') {
        const jid = job.id;
        out.then(function (value) { settle(jid, value); },
          function (e) { settle(jid, { thrown: true, error: String(e && e.message || e) }); });
        return { ok: true, code: CODE.RUNNING, pending: true, job: view(job) };
      }

      return settle(job.id, out);
    }

    /** 外部驱动 / 异步回调落结果；已转人工的工单只记迟到，不改状态。 */
    function settle(jobId, raw) {
      const job = jobs.get(jobId);
      if (!job) return { ok: false, code: CODE.E_JOB, id: jobId };
      const t = clock();
      if (job.state === 'manual') {
        job.late = true;
        return { ok: true, code: CODE.LATE, late: true, job: view(job) };
      }
      if (CLOSED[job.state]) return { ok: true, code: CODE.DONE, job: view(job) };

      if (raw && typeof raw === 'object' && raw.thrown === true) {
        return finish(job, {
          error: true,
          truncated: false,
          counts: { error: 1, warn: 0, info: 0 },
          issues: [{
            level: 'error',
            code: 'VALIDATOR_THREW',
            msg: String(raw.error || '机检器抛错').slice(0, MAX_MSG)
          }]
        }, t, 'error');
      }

      const n = normalize(raw);
      let bad = false;
      for (const issue of n.issues) {
        if (issue.code === 'VALIDATOR_BAD_OUTPUT') { bad = true; break; }
      }
      return finish(job, n, t, bad ? 'error' : '');
    }

    /** 超时唯一权威：未结案且过了截止时刻 → 转人工。 */
    function sweep(at) {
      const t = typeof at === 'number' && isFinite(at) ? at : clock();
      const escalated = [];
      for (const job of jobs.values()) {
        if (CLOSED[job.state] || job.state === 'manual') continue;
        if (job.deadline <= t) {
          escalate(job, job.state === 'checking' ? 'CHECK_TIMEOUT' : 'QUEUE_TIMEOUT', t);
          escalated.push(job.id);
        }
      }
      return { ok: true, code: CODE.SWEPT, at: t, count: escalated.length, escalated: escalated };
    }

    /** 人工结案：只对 manual 生效；放行清空 error，判负至少留一条 error。 */
    function resolve(jobId, options) {
      const job = jobs.get(jobId);
      if (!job) return { ok: false, code: CODE.E_JOB, id: jobId };
      if (job.state !== 'manual') return { ok: false, code: CODE.E_STATE, id: jobId, state: job.state };

      const p = options && typeof options === 'object' ? options : {};
      let pass = null;
      if (typeof p.ok === 'boolean') pass = p.ok;
      if (p.decision !== undefined && p.decision !== null) {
        const d = String(p.decision).toLowerCase();
        if (d === 'pass' || d === 'passed' || d === 'approve') pass = true;
        else if (d === 'fail' || d === 'failed' || d === 'reject') pass = false;
        else return { ok: false, code: CODE.E_DECISION, id: jobId };
      }
      if (pass === null) return { ok: false, code: CODE.E_DECISION, id: jobId };

      if (Array.isArray(p.issues)) {
        const n = normalize(p.issues);
        job.issues = n.issues;
        job.counts = n.counts;
        job.truncated = n.truncated;
        job.error = n.error;
      }

      const t = clock();
      if (pass) {
        job.state = 'passed';
        job.error = false;
        job.issues = job.issues.filter(function (i) { return i.level !== 'error'; });
        job.counts.error = 0;
      } else {
        job.state = 'failed';
        job.error = true;
        let hasError = false;
        for (const i of job.issues) if (i.level === 'error') { hasError = true; break; }
        if (!hasError) {
          job.issues.push({ level: 'error', code: 'E_MANUAL', msg: '人工判负' });
          job.counts.error = (job.counts.error || 0) + 1;
        }
      }

      job.reviewedBy = normalizeText(p.by, MAX_REVIEWER) || 'reviewer';
      job.reviewedAt = t;
      job.note = normalizeText(p.note, MAX_NOTE);
      if (job.finishedAt === null) job.finishedAt = t;
      if (job.duration === null) {
        const from = job.startedAt === null ? job.at : job.startedAt;
        job.duration = Math.max(0, t - from);
      }

      return {
        ok: pass,
        code: CODE.RESOLVED,
        state: job.state,
        manual: false,
        counts: { error: job.counts.error, warn: job.counts.warn, info: job.counts.info },
        issues: job.issues.map(copyIssue),
        job: view(job)
      };
    }

    /** 供 M6 流转消费的机检门：只认 passed；manual 显式标记，由调用方决定是否放行。 */
    function gate(jobId) {
      const job = jobs.get(jobId);
      if (!job) return { ok: false, code: CODE.E_JOB, id: jobId, gate: false };
      const base = { gate: false, manual: false, state: job.state, job: view(job) };
      if (job.state === 'passed') return { ok: true, code: CODE.PASS, gate: true, manual: false, state: job.state, job: view(job) };
      if (job.state === 'manual') return { ok: false, code: CODE.MANUAL, gate: false, manual: true, state: job.state, job: view(job) };
      if (job.state === 'failed' || job.state === 'error') return { ok: false, code: CODE.BLOCK, gate: false, manual: false, state: job.state, job: view(job) };
      base.code = CODE.PENDING;
      return base;
    }

    function get(jobId) {
      const job = jobs.get(jobId);
      return job ? view(job) : null;
    }

    function list(filter) {
      const f = filter && typeof filter === 'object' ? filter : {};
      let out = [];
      for (const job of jobs.values()) out.push(job);
      out.sort(function (a, b) { return a.seq - b.seq; });
      if (f.state) out = out.filter(function (j) { return j.state === f.state; });
      if (f.plotId) out = out.filter(function (j) { return j.plotId === f.plotId; });
      return out.map(view);
    }

    function stats() {
      const s = { total: jobs.size, passRate: 0 };
      for (const st of STATES) s[st] = 0;
      for (const job of jobs.values()) if (s[job.state] !== undefined) s[job.state] += 1;
      s.pending = s.queued + s.checking;
      s.passRate = s.total ? Math.round((s.passed / s.total) * 1000) / 1000 : 0;
      return s;
    }

    function format(target) {
      const id = typeof target === 'string' ? target : (target && target.id);
      const job = id ? jobs.get(id) : null;
      if (!job) return '';
      const lines = [];
      lines.push(job.id + ' ' + job.plotId + ' · ' + job.state + (job.reason ? '（' + job.reason + '）' : ''));
      lines.push('  hash ' + job.hash + ' · error ' + job.counts.error + ' / warn ' + job.counts.warn);
      const shown = job.issues.slice(0, 10);
      for (const i of shown) lines.push('  ' + i.level + ' ' + i.code + ' ' + i.msg);
      if (job.issues.length > shown.length) lines.push('  … 共 ' + job.issues.length + ' 条');
      return lines.join('\n');
    }

    /** 可序列化台账：只存事实，正文与 validator 都不落盘。 */
    function dump() {
      const jobsOut = [];
      for (const job of jobs.values()) jobsOut.push(view(job));
      jobsOut.sort(function (a, b) { return a.seq - b.seq; });
      const opsOut = [];
      for (const entry of ops.entries()) {
        opsOut.push({ opId: entry[0], plotId: entry[1].plotId, hash: entry[1].hash, jobId: entry[1].jobId });
      }
      return { schema: JOB_SCHEMA, version: VERSION, seq: seq, jobs: jobsOut, ops: opsOut };
    }

    function clear() {
      const n = jobs.size;
      jobs.clear();
      snapshots.clear();
      ops.clear();
      seq = 0;
      return { ok: true, code: CODE.OK, removed: n };
    }

    return {
      submit: submit,
      run: run,
      settle: settle,
      sweep: sweep,
      resolve: resolve,
      gate: gate,
      get: get,
      list: list,
      stats: stats,
      format: format,
      dump: dump,
      clear: clear,
      has: function (jobId) { return jobs.has(jobId); },
      size: function () { return jobs.size; }
    };
  }

  return {
    VERSION: VERSION,
    JOB_SCHEMA: JOB_SCHEMA,
    DEFAULT_TIMEOUT: DEFAULT_TIMEOUT,
    MIN_TIMEOUT: MIN_TIMEOUT,
    MAX_TIMEOUT: MAX_TIMEOUT,
    DEFAULT_MAX_JOBS: DEFAULT_MAX_JOBS,
    MAX_JOBS_LIMIT: MAX_JOBS_LIMIT,
    MAX_ISSUES: MAX_ISSUES,
    ID_SOURCE: ID_SOURCE,
    STATES: STATES,
    CODE: CODE,
    canonical: canonical,
    byteLength: byteLength,
    hashText: hashText,
    contentOf: contentOf,
    hashPlot: hashPlot,
    normalize: normalize,
    validateId: validateId,
    createService: createService
  };
});
