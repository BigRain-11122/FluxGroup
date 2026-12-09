/**
 * M36 反馈收集：点赞 / 举报 / 文字反馈（纯逻辑，UMD）
 *
 * 反馈账是旁路账：只记谁在何时对哪块地做了什么，由 UI 负责持久化与展示；
 * 不写地块 JSON、不新增 schema 字段、不进导入导出。
 *
 * 口径：
 *  - 目标地块编号沿用 schema 的 ^[a-z0-9-]+/p-[0-9]{4}$；
 *  - 点赞可重复记录（与门牌点赞只增不减同源），每次默认 1，amount 1..99；
 *  - 举报必须有白名单理由；同一人对同一地块同一理由的未结举报 DUP（force 可破）；
 *  - 文字反馈正文 1..200 字；同一人对同一地块同一句话只记一次（force 可破）；
 *  - 处置只走 settle：举报 open → resolved / dismissed，文字反馈 new → read / dismissed；
 *  - 账本上限默认 100 / 硬上限 500，超出只裁最旧；时间、上限、冷却全部可注入。
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else {
    root.UGC = root.UGC || {};
    root.UGC.plotFeedback = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const SCHEMA = 'flux.feedback/1';
  const KINDS = Object.freeze(['like', 'report', 'text']);
  const KIND_LABELS = Object.freeze({ like: '点赞', report: '举报', text: '文字反馈' });
  const KIND_HINTS = Object.freeze({
    like: '喜欢这块地就点个赞',
    report: '内容不合规就告诉平台',
    text: '写一句给作者和平台'
  });

  const REASON_KEYS = Object.freeze(['spam', 'abuse', 'fake', 'broken', 'other']);
  const REASON_LABELS = Object.freeze({
    spam: '垃圾广告',
    abuse: '攻击辱骂',
    fake: '虚假内容',
    broken: '坏图 / 穿模',
    other: '其他'
  });
  const REASONS = Object.freeze(REASON_KEYS.map(function (key) {
    return Object.freeze({ key: key, label: REASON_LABELS[key] });
  }));

  const ENTRIES = Object.freeze([
    Object.freeze({ key: 'like', label: KIND_LABELS.like, hint: KIND_HINTS.like }),
    Object.freeze({ key: 'report', label: KIND_LABELS.report, hint: KIND_HINTS.report }),
    Object.freeze({ key: 'text', label: KIND_LABELS.text, hint: KIND_HINTS.text })
  ]);

  const TARGET_RE = /^[a-z0-9-]+\/p-[0-9]{4}$/;
  const ID_RE = /^f-[0-9]{4,}$/;
  const MAX_TEXT = 200;
  const MAX_NOTE = 120;
  const MAX_BY = 24;
  const MAX_AMOUNT = 99;
  const DEFAULT_MAX = 100;
  const LIMIT_MAX = 500;
  const DEFAULT_LIMIT = 20;
  const MAX_LIMIT = 200;

  const REPORT_STATUS = Object.freeze(['open', 'resolved', 'dismissed']);
  const TEXT_STATUS = Object.freeze(['new', 'read', 'dismissed']);
  const STATUS_LABELS = Object.freeze({
    logged: '已记录',
    open: '待处理',
    resolved: '已处理',
    dismissed: '已忽略',
    new: '未读',
    read: '已读'
  });

  /* ── 纯工具 ─────────────────────────────────── */

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isCount(v) {
    return typeof v === 'number' && Number.isInteger(v) && v >= 0;
  }

  function trimTo(v, max) {
    return String(v == null ? '' : v).trim().slice(0, max);
  }

  function num(v) {
    return (typeof v === 'number' && isFinite(v) && v >= 0) ? Math.floor(v) : null;
  }

  function kindOf(v) {
    return KINDS.indexOf(v) >= 0 ? v : '';
  }

  function kindLabel(v) {
    return KIND_LABELS[v] || '';
  }

  function reasonLabel(v) {
    return REASON_LABELS[v] || '';
  }

  function targetOf(v) {
    const s = trimTo(v, 64);
    return TARGET_RE.test(s) ? s : '';
  }

  function byOf(v) {
    return trimTo(v, MAX_BY);
  }

  function clampMax(v) {
    const n = num(v);
    if (n === null || n < 1) return DEFAULT_MAX;
    return Math.min(n, LIMIT_MAX);
  }

  function clockOf(opts) {
    const src = opts && opts.now;
    return function () {
      let v = null;
      try { v = typeof src === 'function' ? src() : src; } catch (e) { v = null; }
      const t = num(v);
      return t === null ? Date.now() : t;
    };
  }

  function initialStatus(kind) {
    if (kind === 'like') return 'logged';
    if (kind === 'report') return 'open';
    return 'new';
  }

  function statusOf(kind, raw) {
    if (kind === 'like') return 'logged';
    const v = typeof raw === 'string' ? raw.trim() : '';
    if (kind === 'report') return REPORT_STATUS.indexOf(v) >= 0 ? v : 'open';
    return TEXT_STATUS.indexOf(v) >= 0 ? v : 'new';
  }

  function truncate(v, max) {
    const s = String(v == null ? '' : v);
    return s.length > max ? s.slice(0, max - 1) + '…' : s;
  }

  function labelOf(e) {
    if (e.kind === 'like') {
      return '点赞 · ' + e.target + (e.amount > 1 ? ' ×' + e.amount : '');
    }
    if (e.kind === 'report') return '举报 · ' + (REASON_LABELS[e.reason] || e.reason || '');
    return '反馈 · ' + truncate(e.text || '', 24);
  }

  function clone(e) {
    const out = { id: e.id, kind: e.kind, target: e.target, by: e.by, at: e.at, status: e.status };
    if (e.kind === 'like') out.amount = e.amount;
    if (e.reason) out.reason = e.reason;
    if (e.note) out.note = e.note;
    if (e.text) out.text = e.text;
    return out;
  }

  function rowOf(e) {
    const row = clone(e);
    row.kindLabel = kindLabel(e.kind);
    row.statusLabel = STATUS_LABELS[e.status] || e.status;
    if (e.reason) row.reasonLabel = reasonLabel(e.reason);
    row.label = labelOf(e);
    return row;
  }

  function newestFirst(a, b) {
    if (a.at !== b.at) return b.at - a.at;
    if (a.id === b.id) return 0;
    return a.id < b.id ? 1 : -1;
  }

  function entries() {
    return ENTRIES.map(function (e) {
      return { key: e.key, label: e.label, hint: e.hint };
    });
  }

  function selfCheck() {
    const issues = [];
    if (KINDS.join(',') !== 'like,report,text') issues.push('KINDS');
    if (ENTRIES.length !== KINDS.length) issues.push('ENTRIES');
    KINDS.forEach(function (k) {
      if (!KIND_LABELS[k]) issues.push('LABEL:' + k);
      if (!KIND_HINTS[k]) issues.push('HINT:' + k);
    });
    if (REASON_KEYS.length !== 5) issues.push('REASONS');
    REASON_KEYS.forEach(function (k) {
      if (!REASON_LABELS[k]) issues.push('REASON:' + k);
    });
    if (!TARGET_RE.test('city-01/p-0001')) issues.push('TARGET');
    if (TARGET_RE.test('city-01/p-1')) issues.push('TARGET');
    if (!(MAX_TEXT > 0 && MAX_NOTE > 0 && DEFAULT_MAX > 0 && DEFAULT_MAX <= LIMIT_MAX)) issues.push('LIMITS');
    return {
      ok: !issues.length,
      code: issues.length ? 'E_TABLE' : 'OK',
      kinds: KINDS.length,
      reasons: REASON_KEYS.length,
      issues: issues
    };
  }

  /* ── 反馈账 ─────────────────────────────────── */

  function createInbox(opts) {
    const o = opts || {};
    const clock = clockOf(o);
    const max = clampMax(o.max);
    const cooldownNum = num(o.cooldown);
    const cooldown = cooldownNum === null ? 0 : cooldownNum;
    let log = [];

    function trim() {
      while (log.length > max) log.shift();
    }

    function nextId() {
      let top = 0;
      for (let i = 0; i < log.length; i++) {
        const m = /^f-([0-9]+)$/.exec(log[i].id);
        if (m) top = Math.max(top, Number(m[1]));
      }
      return 'f-' + String(top + 1).padStart(4, '0');
    }

    function lastAtFor(kind, target, by) {
      for (let i = log.length - 1; i >= 0; i--) {
        const e = log[i];
        if (e.kind === kind && e.target === target && e.by === by) return e.at;
      }
      return null;
    }

    function sanitize(raw) {
      if (!isObj(raw)) return null;
      const kind = kindOf(raw.kind);
      if (!kind) return null;
      const target = targetOf(raw.target);
      if (!target) return null;
      const by = byOf(raw.by);
      if (!by) return null;
      if (!isCount(raw.at)) return null;
      const id = trimTo(raw.id, 32);
      if (!ID_RE.test(id)) return null;

      const e = {
        id: id,
        kind: kind,
        target: target,
        by: by,
        at: raw.at,
        status: statusOf(kind, raw.status)
      };

      if (kind === 'like') {
        const amt = isCount(raw.amount) ? raw.amount : 1;
        e.amount = Math.min(Math.max(amt, 1), MAX_AMOUNT);
      } else if (kind === 'report') {
        const reason = typeof raw.reason === 'string' ? raw.reason.trim() : '';
        if (REASON_KEYS.indexOf(reason) < 0) return null;
        e.reason = reason;
      } else {
        const text = typeof raw.text === 'string' ? raw.text.trim() : '';
        if (!text || text.length > MAX_TEXT) return null;
        e.text = text;
      }

      if (kind !== 'like' && typeof raw.note === 'string' && raw.note.trim()) {
        e.note = trimTo(raw.note, MAX_NOTE);
      }
      return e;
    }

    function add(input) {
      const x = isObj(input) ? input : {};
      const kind = kindOf(x.kind);
      if (!kind) return { ok: false, code: 'E_KIND' };
      const target = targetOf(x.target);
      if (!target) return { ok: false, code: 'E_TARGET' };
      const by = byOf(x.by);
      if (!by) return { ok: false, code: 'E_BY' };

      const at = isCount(x.at) ? x.at : clock();
      const force = x.force === true;
      let amount = null;
      let reason = '';
      let note = '';
      let text = '';

      if (kind === 'like') {
        amount = 1;
        if (x.amount !== undefined && x.amount !== null) {
          if (!isCount(x.amount) || x.amount < 1 || x.amount > MAX_AMOUNT) {
            return { ok: false, code: 'E_AMOUNT' };
          }
          amount = x.amount;
        }
      } else if (kind === 'report') {
        reason = typeof x.reason === 'string' ? x.reason.trim() : '';
        if (REASON_KEYS.indexOf(reason) < 0) return { ok: false, code: 'E_REASON' };
      } else {
        if (typeof x.text !== 'string') return { ok: false, code: 'E_TEXT' };
        text = x.text.trim();
        if (!text) return { ok: false, code: 'E_TEXT' };
        if (text.length > MAX_TEXT) return { ok: false, code: 'E_LONG' };
      }

      if (kind !== 'like' && x.note !== undefined && x.note !== null) {
        if (typeof x.note !== 'string') return { ok: false, code: 'E_NOTE' };
        note = x.note.trim();
        if (note.length > MAX_NOTE) return { ok: false, code: 'E_NOTE' };
      }

      if (!force) {
        if (cooldown > 0) {
          const prev = lastAtFor(kind, target, by);
          if (prev !== null && at >= prev && at - prev < cooldown) {
            return { ok: false, code: 'THROTTLED' };
          }
        }
        if (kind === 'report' && log.some(function (e) {
          return e.kind === 'report' && e.target === target && e.by === by &&
            e.reason === reason && e.status === 'open';
        })) {
          return { ok: false, code: 'DUP' };
        }
        if (kind === 'text' && log.some(function (e) {
          return e.kind === 'text' && e.target === target && e.by === by && e.text === text;
        })) {
          return { ok: false, code: 'DUP' };
        }
      }

      const entry = {
        id: nextId(),
        kind: kind,
        target: target,
        by: by,
        at: at,
        status: initialStatus(kind)
      };
      if (kind === 'like') entry.amount = amount;
      if (reason) entry.reason = reason;
      if (note) entry.note = note;
      if (text) entry.text = text;

      log.push(entry);
      let code = 'ADDED';
      if (log.length > max) {
        log.shift();
        code = 'ADDED_TRIMMED';
      }
      return { ok: true, code: code, entry: rowOf(entry) };
    }

    function like(target, meta) {
      const m = isObj(meta) ? meta : {};
      return add({
        kind: 'like',
        target: target,
        by: m.by,
        at: m.at,
        amount: m.amount,
        force: m.force
      });
    }

    function report(target, meta) {
      const m = isObj(meta) ? meta : {};
      return add({
        kind: 'report',
        target: target,
        by: m.by,
        at: m.at,
        reason: m.reason,
        note: m.note,
        force: m.force
      });
    }

    function feedback(target, meta) {
      const m = isObj(meta) ? meta : {};
      return add({
        kind: 'text',
        target: target,
        by: m.by,
        at: m.at,
        text: m.text,
        note: m.note,
        force: m.force
      });
    }

    function list(opts2) {
      const q = isObj(opts2) ? opts2 : {};
      const offset = isCount(q.offset) ? q.offset : 0;
      const limit = isCount(q.limit) && q.limit > 0 ? Math.min(q.limit, MAX_LIMIT) : DEFAULT_LIMIT;
      const kind = q.kind && q.kind !== 'all' ? kindOf(q.kind) : '';
      const status = typeof q.status === 'string' && q.status !== 'all' ? q.status.trim() : '';
      const by = q.by ? byOf(q.by) : '';
      const words = typeof q.q === 'string' ? q.q.trim().toLowerCase() : '';
      let target = '';
      if (q.target !== undefined && q.target !== null && String(q.target).trim()) {
        target = targetOf(q.target);
        if (!target) {
          return {
            schema: SCHEMA, code: 'E_TARGET', total: 0, shown: 0,
            offset: offset, limit: limit, hasMore: false, rows: []
          };
        }
      }

      const rows = log.map(rowOf).filter(function (r) {
        if (kind && r.kind !== kind) return false;
        if (status && r.status !== status) return false;
        if (target && r.target !== target) return false;
        if (by && r.by !== by) return false;
        if (words) {
          const hay = (r.id + ' ' + r.kindLabel + ' ' + r.target + ' ' + r.by + ' '
            + (r.text || '') + ' ' + (r.note || '') + ' ' + (r.reasonLabel || '')).toLowerCase();
          if (hay.indexOf(words) < 0) return false;
        }
        return true;
      }).sort(newestFirst);

      const slice = rows.slice(offset, offset + limit);
      return {
        schema: SCHEMA,
        total: rows.length,
        shown: slice.length,
        offset: offset,
        limit: limit,
        hasMore: offset + slice.length < rows.length,
        rows: slice
      };
    }

    function stats() {
      let likes = 0;
      let likeAmount = 0;
      let reports = 0;
      let openReports = 0;
      let texts = 0;
      let lastAt = null;
      const targets = new Set();
      const byKind = { like: 0, report: 0, text: 0 };
      for (let i = 0; i < log.length; i++) {
        const e = log[i];
        byKind[e.kind] = (byKind[e.kind] || 0) + 1;
        targets.add(e.target);
        if (lastAt === null || e.at > lastAt) lastAt = e.at;
        if (e.kind === 'like') {
          likes++;
          likeAmount += e.amount || 1;
        } else if (e.kind === 'report') {
          reports++;
          if (e.status === 'open') openReports++;
        } else {
          texts++;
        }
      }
      return {
        schema: SCHEMA,
        total: log.length,
        likes: likes,
        likeAmount: likeAmount,
        reports: reports,
        openReports: openReports,
        texts: texts,
        targets: targets.size,
        lastAt: lastAt,
        byKind: byKind
      };
    }

    function forPlot(target) {
      const t = targetOf(target);
      if (!t) return { ok: false, code: 'E_TARGET' };
      let likes = 0;
      let likeAmount = 0;
      let reports = 0;
      let openReports = 0;
      let texts = 0;
      let lastAt = null;
      const rows = [];
      for (let i = 0; i < log.length; i++) {
        const e = log[i];
        if (e.target !== t) continue;
        rows.push(rowOf(e));
        if (lastAt === null || e.at > lastAt) lastAt = e.at;
        if (e.kind === 'like') {
          likes++;
          likeAmount += e.amount || 1;
        } else if (e.kind === 'report') {
          reports++;
          if (e.status === 'open') openReports++;
        } else {
          texts++;
        }
      }
      rows.sort(newestFirst);
      return {
        ok: true,
        target: t,
        likes: likes,
        likeAmount: likeAmount,
        reports: reports,
        openReports: openReports,
        texts: texts,
        lastAt: lastAt,
        entries: rows
      };
    }

    function available(target, by) {
      const t = targetOf(target);
      if (!t) return { ok: false, code: 'E_TARGET', entries: [] };
      const who = byOf(by);
      let likes = 0;
      let openMine = 0;
      for (let i = 0; i < log.length; i++) {
        const e = log[i];
        if (e.target !== t) continue;
        if (e.kind === 'like') likes++;
        if (e.kind === 'report' && e.status === 'open' && who && e.by === who) openMine++;
      }
      const rows = ENTRIES.map(function (x) {
        const row = { key: x.key, label: x.label, hint: x.hint, enabled: true, note: '' };
        if (x.key === 'like' && likes) row.note = '已记录 ' + likes + ' 次';
        if (x.key === 'report' && openMine) {
          row.enabled = false;
          row.note = '已有待处理举报';
        }
        return row;
      });
      return { ok: true, target: t, by: who, entries: rows };
    }

    function settle(id, action) {
      const key = trimTo(id, 32);
      const entry = log.find(function (e) { return e.id === key; });
      if (!entry) return { ok: false, code: 'E_ID' };
      if (entry.kind === 'like') return { ok: false, code: 'E_STATE' };

      const act = typeof action === 'string' ? action.trim() : '';
      let next = '';
      if (entry.kind === 'report') {
        if (act === 'resolve') next = 'resolved';
        else if (act === 'dismiss') next = 'dismissed';
      } else {
        if (act === 'read') next = 'read';
        else if (act === 'dismiss') next = 'dismissed';
      }
      if (!next) return { ok: false, code: 'E_ACTION' };
      if (entry.status === next) {
        return { ok: true, code: 'REPEAT', entry: rowOf(entry) };
      }
      entry.status = next;
      return { ok: true, code: 'SETTLED', entry: rowOf(entry) };
    }

    function dump() {
      return { schema: SCHEMA, entries: log.map(clone) };
    }

    function state() {
      return { schema: SCHEMA, entries: log.map(clone) };
    }

    function restore(saved) {
      log = [];
      let doc = saved;
      if (typeof doc === 'string') {
        try { doc = JSON.parse(doc); } catch (e) { doc = null; }
      }
      if (!isObj(doc)) return { ok: false, code: 'E_SAVED' };
      if (!Array.isArray(doc.entries)) return { ok: false, code: 'E_SAVED' };
      const seen = new Set();
      for (let i = 0; i < doc.entries.length; i++) {
        const e = sanitize(doc.entries[i]);
        if (!e || seen.has(e.id)) continue;
        seen.add(e.id);
        log.push(e);
      }
      trim();
      return { ok: true, code: 'RESTORED', count: log.length };
    }

    function reset() {
      log = [];
      return { ok: true, code: 'RESET' };
    }

    restore(o.saved);

    return {
      schema: SCHEMA,
      add: add,
      like: like,
      report: report,
      feedback: feedback,
      list: list,
      stats: stats,
      forPlot: forPlot,
      available: available,
      settle: settle,
      dump: dump,
      state: state,
      restore: restore,
      reset: reset,
      selfCheck: selfCheck
    };
  }

  return {
    SCHEMA: SCHEMA,
    KINDS: KINDS,
    KIND_LABELS: KIND_LABELS,
    KIND_HINTS: KIND_HINTS,
    REASONS: REASONS,
    REASON_KEYS: REASON_KEYS,
    REASON_LABELS: REASON_LABELS,
    ENTRIES: ENTRIES,
    TARGET_RE: TARGET_RE,
    ID_RE: ID_RE,
    MAX_TEXT: MAX_TEXT,
    MAX_NOTE: MAX_NOTE,
    MAX_BY: MAX_BY,
    MAX_AMOUNT: MAX_AMOUNT,
    DEFAULT_MAX: DEFAULT_MAX,
    LIMIT_MAX: LIMIT_MAX,
    DEFAULT_LIMIT: DEFAULT_LIMIT,
    MAX_LIMIT: MAX_LIMIT,
    REPORT_STATUS: REPORT_STATUS,
    TEXT_STATUS: TEXT_STATUS,
    STATUS_LABELS: STATUS_LABELS,
    kindOf: kindOf,
    kindLabel: kindLabel,
    reasonLabel: reasonLabel,
    targetOf: targetOf,
    byOf: byOf,
    entries: entries,
    createInbox: createInbox,
    selfCheck: selfCheck
  };
});
