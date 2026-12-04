/**
 * M6 提交与流转 · 四态状态机（纯数据层，无 DOM、无副作用）
 *
 *   draft → checking → reviewing → live
 *
 * 契约要点：
 *  - 唯一写入口是 advance()；submit / passCheck / approve / revise / stepForward 只是语义包装。
 *  - 禁跳级：只能向前走一格；唯一回退是 revise 打回 draft（checking/reviewing → draft）。
 *  - 幂等两层：①推进到当前状态 = IDEMPOTENT（成功但零副作用）；②同一 opId 重放 = REPLAY。
 *  - 机检门：只拦向前推进，判负 E_GATE 并原样带回 errors；打回不受门限制。
 *  - 流转记录与 plot.schema 解耦：status 不写进地块 JSON。
 *
 * 浏览器：window.UGC.submitFlow；Node：require() 同一份实现。
 */
(function (root) {
  'use strict';

  const VERSION = 1;
  const STATES = ['draft', 'checking', 'reviewing', 'live'];
  const LABELS = { draft: '草稿', checking: '机检中', reviewing: '审阅中', live: '已入世' };
  const MAX_HISTORY = 50;
  const MAX_ID = 64;

  function isState(s) { return STATES.indexOf(s) >= 0; }

  function nextOf(s) {
    const i = STATES.indexOf(s);
    return i >= 0 && i + 1 < STATES.length ? STATES[i + 1] : null;
  }

  function label(s) { return LABELS[s] || String(s); }

  function normalizeId(id) {
    if (typeof id !== 'string') return '';
    const t = id.trim();
    return t && t.length <= MAX_ID ? t : '';
  }

  function asStr(v) { return typeof v === 'string' ? v : ''; }

  function fail(code, extra) {
    const out = { ok: false, code: code };
    if (extra) for (const k of Object.keys(extra)) out[k] = extra[k];
    return out;
  }

  function emptyFlow() {
    return { version: VERSION, seq: 0, plots: {}, ops: {} };
  }

  /** 新建一张流转表；seed 合法（含 seq/plots 的编码载荷）时按 decode 规则恢复。 */
  function createFlow(seed) {
    if (seed && typeof seed === 'object' && !Array.isArray(seed)) {
      const raw = encode(seed);
      if (raw) {
        const d = decode(raw);
        if (d) return d;
      }
    }
    return emptyFlow();
  }

  function statusOf(flow, plotId) {
    const id = normalizeId(plotId);
    if (!id || !flow || !flow.plots || typeof flow.plots !== 'object') return null;
    const rec = flow.plots[id];
    if (!rec || !isState(rec.status)) return 'draft';
    return rec.status;
  }

  function recordOf(flow, plotId) {
    const id = normalizeId(plotId);
    if (!id || !flow || !flow.plots || typeof flow.plots !== 'object') return null;
    return flow.plots[id] || null;
  }

  /** 纯判断：会不会发生一次写入（不含机检门）。 */
  function canAdvance(flow, plotId, to) {
    const id = normalizeId(plotId);
    if (!id) return fail('E_ID', { plotId: '' });
    if (!flow || typeof flow !== 'object' || !flow.plots || typeof flow.plots !== 'object')
      return fail('E_STATE', { plotId: id });
    if (!isState(to)) return fail('E_STATE', { plotId: id });
    const from = statusOf(flow, id);
    if (to === from) return fail('IDEMPOTENT', { from: from, to: to, plotId: id });
    const ci = STATES.indexOf(from);
    const ti = STATES.indexOf(to);
    if (ti > ci + 1) return fail('E_SKIP', { from: from, to: to, plotId: id });
    if (ti <= ci) return fail('E_BACK', { from: from, to: to, plotId: id });
    return { ok: true, code: 'OK', from: from, to: to, plotId: id };
  }

  function gateOf(opts) {
    if (!opts || typeof opts !== 'object') return { ok: true, errors: [] };
    if (Array.isArray(opts.errors) && opts.errors.length)
      return { ok: false, errors: opts.errors.slice() };
    const g = opts.gate;
    if (typeof g === 'function') {
      let r;
      try { r = g(); }
      catch (e) { return { ok: false, errors: [{ code: 'GATE_EXCEPTION', msg: String((e && e.message) || e) }] }; }
      if (r === false) return { ok: false, errors: [{ code: 'E_GATE', msg: '机检判负' }] };
      if (r && typeof r === 'object' && r.ok === false)
        return { ok: false, errors: Array.isArray(r.errors) ? r.errors.slice() : [{ code: 'E_GATE', msg: '机检判负' }] };
      return { ok: true, errors: [] };
    }
    if (g && typeof g === 'object' && g.ok === false)
      return { ok: false, errors: Array.isArray(g.errors) ? g.errors.slice() : [{ code: 'E_GATE', msg: '机检判负' }] };
    return { ok: true, errors: [] };
  }

  /**
   * 唯一写入口。
   * opts = { now, opId, by, note, kind, gate, errors }
   * 返回 { ok, code, state, seq, plotId, errors? }
   */
  function advance(flow, plotId, to, opts) {
    opts = opts && typeof opts === 'object' ? opts : {};
    const id = normalizeId(plotId);
    if (!id) return fail('E_ID', { plotId: '' });
    if (!flow || typeof flow !== 'object' || Array.isArray(flow)) return fail('E_STATE', { plotId: id });
    if (!flow.plots || typeof flow.plots !== 'object' || Array.isArray(flow.plots))
      return fail('E_STATE', { plotId: id });
    if (!isState(to)) return fail('E_STATE', { plotId: id });
    if (!flow.ops || typeof flow.ops !== 'object' || Array.isArray(flow.ops)) flow.ops = {};

    const opId = asStr(opts.opId).trim();
    if (opId && flow.ops[opId]) {
      const prev = flow.ops[opId];
      if (!prev || prev.plotId !== id || prev.to !== to) return fail('E_OP_CONFLICT', { plotId: id });
      return { ok: true, code: 'REPLAY', state: prev.state, seq: prev.seq, plotId: id };
    }

    const from = statusOf(flow, id);
    if (to === from) return fail('IDEMPOTENT', { state: from, plotId: id });

    const ci = STATES.indexOf(from);
    const ti = STATES.indexOf(to);
    const revise = opts.kind === 'revise' && to === 'draft'
      && (from === 'checking' || from === 'reviewing');

    if (!revise) {
      if (ti > ci + 1) return fail('E_SKIP', { from: from, to: to, plotId: id });
      if (ti <= ci) return fail('E_BACK', { from: from, to: to, plotId: id });
      const gate = gateOf(opts);
      if (!gate.ok) return fail('E_GATE', { state: from, to: to, errors: gate.errors, plotId: id });
    }

    const now = Number.isFinite(opts.now) ? opts.now : Date.now();
    const seq = (Number.isInteger(flow.seq) ? flow.seq : 0) + 1;
    flow.seq = seq;

    let rec = flow.plots[id];
    if (!rec || typeof rec !== 'object' || Array.isArray(rec)) {
      rec = { id: id, status: from, updatedAt: 0, history: [] };
      flow.plots[id] = rec;
    }
    if (!Array.isArray(rec.history)) rec.history = [];
    rec.id = id;
    rec.status = to;
    rec.updatedAt = now;
    rec.history.push({
      seq: seq, at: now, from: from, to: to,
      op: opId, by: asStr(opts.by), note: asStr(opts.note)
    });
    if (rec.history.length > MAX_HISTORY) rec.history = rec.history.slice(-MAX_HISTORY);

    if (opId) flow.ops[opId] = { plotId: id, to: to, state: to, seq: seq };
    return { ok: true, code: 'APPLIED', state: to, seq: seq, plotId: id };
  }

  function submit(flow, plotId, opts) { return advance(flow, plotId, 'checking', opts); }
  function passCheck(flow, plotId, opts) { return advance(flow, plotId, 'reviewing', opts); }
  function approve(flow, plotId, opts) { return advance(flow, plotId, 'live', opts); }

  function revise(flow, plotId, opts) {
    const o = {};
    if (opts && typeof opts === 'object') {
      for (const k of Object.keys(opts)) o[k] = opts[k];
    }
    o.kind = 'revise';
    return advance(flow, plotId, 'draft', o);
  }

  function stepForward(flow, plotId, opts) {
    const id = normalizeId(plotId);
    if (!id) return fail('E_ID', { plotId: '' });
    const cur = statusOf(flow, id);
    const to = nextOf(cur);
    if (!to) return fail('IDEMPOTENT', { state: cur, plotId: id });
    return advance(flow, id, to, opts);
  }

  function queue(flow, state) {
    const out = [];
    if (!flow || !flow.plots || typeof flow.plots !== 'object') return out;
    const ids = Object.keys(flow.plots).sort();
    for (const id of ids) {
      const rec = flow.plots[id];
      if (rec && rec.status === state) out.push(rec);
    }
    return out;
  }

  function summary(flow) {
    const out = { total: 0, draft: 0, checking: 0, reviewing: 0, live: 0 };
    if (!flow || !flow.plots || typeof flow.plots !== 'object') return out;
    for (const id of Object.keys(flow.plots)) {
      const rec = flow.plots[id];
      if (rec && isState(rec.status)) {
        out.total++;
        out[rec.status]++;
      }
    }
    return out;
  }

  function historyOf(flow, plotId) {
    const rec = recordOf(flow, plotId);
    return rec && Array.isArray(rec.history) ? rec.history.slice() : [];
  }

  function encode(flow) {
    try { return JSON.stringify(flow); }
    catch (e) { return null; }
  }

  function decode(raw) {
    if (typeof raw !== 'string' || !raw.trim()) return null;
    let obj;
    try { obj = JSON.parse(raw); }
    catch (e) { return null; }
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) return null;
    if (obj.version !== VERSION) return null;
    if (!obj.plots || typeof obj.plots !== 'object' || Array.isArray(obj.plots)) return null;

    const flow = emptyFlow();
    flow.seq = Number.isInteger(obj.seq) && obj.seq >= 0 ? obj.seq : 0;

    for (const key of Object.keys(obj.plots)) {
      const rec = obj.plots[key];
      const id = normalizeId(key);
      if (!id || !rec || typeof rec !== 'object' || Array.isArray(rec) || !isState(rec.status)) continue;
      const history = [];
      if (Array.isArray(rec.history)) {
        for (const h of rec.history) {
          if (!h || typeof h !== 'object' || !isState(h.from) || !isState(h.to)) continue;
          history.push({
            seq: Number.isInteger(h.seq) ? h.seq : 0,
            at: Number.isFinite(h.at) ? h.at : 0,
            from: h.from,
            to: h.to,
            op: asStr(h.op),
            by: asStr(h.by),
            note: asStr(h.note)
          });
        }
      }
      flow.plots[id] = {
        id: id,
        status: rec.status,
        updatedAt: Number.isFinite(rec.updatedAt) ? rec.updatedAt : 0,
        history: history.slice(-MAX_HISTORY)
      };
    }

    if (obj.ops && typeof obj.ops === 'object' && !Array.isArray(obj.ops)) {
      for (const key of Object.keys(obj.ops)) {
        const op = obj.ops[key];
        if (!op || typeof op !== 'object' || Array.isArray(op)) continue;
        const pid = normalizeId(op.plotId);
        if (!pid || !isState(op.to)) continue;
        flow.ops[key] = {
          plotId: pid,
          to: op.to,
          state: isState(op.state) ? op.state : op.to,
          seq: Number.isInteger(op.seq) ? op.seq : 0
        };
      }
    }

    return flow;
  }

  const api = {
    VERSION: VERSION,
    STATES: STATES,
    LABELS: LABELS,
    MAX_HISTORY: MAX_HISTORY,
    isState: isState,
    nextOf: nextOf,
    label: label,
    createFlow: createFlow,
    statusOf: statusOf,
    recordOf: recordOf,
    canAdvance: canAdvance,
    advance: advance,
    submit: submit,
    passCheck: passCheck,
    approve: approve,
    revise: revise,
    stepForward: stepForward,
    queue: queue,
    summary: summary,
    historyOf: historyOf,
    encode: encode,
    decode: decode
  };

  if (typeof module === 'object' && module && module.exports) module.exports = api;
  else {
    root.UGC = root.UGC || {};
    root.UGC.submitFlow = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this);
