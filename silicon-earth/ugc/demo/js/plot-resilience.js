/* plot-resilience.js — M23 错误处理与降级（缺资产 / 断网 / 超时）
 *
 * 职责：把「出错怎么办」收敛成三条可复算的降级路径，而不是散落在各处的 if：
 *   1. 缺资产：assetOf() 按 exact → alias → placeholder → hidden 逐级停下，占位件带可绘制外形；
 *   2. 断网：createNet() 记录在线 / 降级 / 离线三态与退避时刻，plan() 给出每类动作的落点；
 *   3. 超时 / 抛错：guard() / guardAsync() 兜住任务，返回统一形状，调用方拿 fallback 继续走。
 *
 * 降级顺序与 M10 分发层一致（exact → stale → official-alias → placeholder → hidden），
 * 但本层看的是「运行时已加载的资产」，不改分发清单，也不新增存储通道。
 * 离线写先入内存队列（createQueue），恢复后由 flush() 逐条补写；队列不入地块 JSON。
 *
 * 本层不碰 DOM、不读文件、不 require；浏览器挂 UGC.plotResilience，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotResilience = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const SCHEMA = 'flux.resilience/1';
  const MODES = ['online', 'degraded', 'offline'];
  const KINDS = ['save', 'check', 'browse', 'asset'];
  const LEVELS = ['exact', 'alias', 'placeholder', 'hidden'];
  const OP_KINDS = ['save', 'delete', 'visit', 'check'];

  const DEFAULT_TIMEOUT = 5000;
  const MIN_TIMEOUT = 1;
  const MAX_TIMEOUT = 60 * 1000;
  const DEFAULT_QUEUE = 64;
  const MAX_QUEUE_LIMIT = 1000;
  const MAX_OP = 64;
  const MAX_ID = 64;
  const MAX_ERROR = 160;
  const DEFAULT_RETRY = 2000;
  const MAX_RETRY = 60000;
  const MAX_TILES = 8;

  // 占位阈值沿用 M10：>20% 打水印，>60% 降 LOD（不阻断进入）
  const WARN_RATIO = 0.2;
  const COARSE_RATIO = 0.6;

  const CODE = {
    OK: 'OK',
    PLAN: 'PLAN',
    EXACT: 'EXACT',
    ALIAS: 'ALIAS',
    PLACEHOLDER: 'PLACEHOLDER',
    HIDDEN: 'HIDDEN',
    ONLINE: 'ONLINE',
    DEGRADED: 'DEGRADED',
    OFFLINE: 'OFFLINE',
    QUEUED: 'QUEUED',
    REPLAY: 'REPLAY',
    REMOVED: 'REMOVED',
    MISSING: 'MISSING',
    FLUSHED: 'FLUSHED',
    EMPTY: 'EMPTY',
    RETRY: 'RETRY',
    PARTIAL: 'PARTIAL',
    TIMEOUT: 'E_TIMEOUT',
    E_ID: 'E_ID',
    E_REF: 'E_REF',
    E_KIND: 'E_KIND',
    E_OP: 'E_OP',
    E_OPTS: 'E_OPTS',
    E_TASK: 'E_TASK',
    E_APPLY: 'E_APPLY'
  };

  const PLACEHOLDER = {
    surface: { w: 3, d: 3, h: 0, top: '#6f7480', left: '#5d626c', right: '#494e57' },
    building: { w: 2, d: 2, h: 2, top: '#7a7470', left: '#635e5a', right: '#4b4744' },
    prop: { w: 1, d: 1, h: 1, top: '#8a8177', left: '#6f675f', right: '#544e48' }
  };

  const KIND_LABEL = { surface: '地面', building: '建筑', prop: '道具' };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function normalizeText(value, max) {
    if (typeof value !== 'string') return null;
    const s = value.trim();
    return s ? s.slice(0, max) : null;
  }

  function normalizeTimeout(value) {
    if (typeof value !== 'number' || !isFinite(value)) return null;
    const n = Math.floor(value);
    if (n < MIN_TIMEOUT || n > MAX_TIMEOUT) return null;
    return n;
  }

  function normalizeQueueSize(value) {
    if (typeof value !== 'number' || !isFinite(value)) return null;
    const n = Math.floor(value);
    if (n < 1 || n > MAX_QUEUE_LIMIT) return null;
    return n;
  }

  function normalizeMode(state) {
    if (typeof state === 'string' && MODES.indexOf(state) >= 0) return state;
    if (isPlainObject(state) && MODES.indexOf(state.mode) >= 0) return state.mode;
    if (isPlainObject(state) && state.online === false) return 'offline';
    return 'online';
  }

  /** 排序键 JSON：与 plot-store / plot-check-service 同一语义（键序无关）。 */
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
        for (const k of Object.keys(v).sort()) {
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

  function fingerprint(value) {
    try { return canonical(value === undefined ? null : value); }
    catch (e) { return '!unserializable'; }
  }

  /* ── 1. 缺资产：exact → alias → placeholder → hidden ───────── */

  function kindOf(ref) {
    const raw = isPlainObject(ref) ? String(ref.kind || '').toLowerCase() : '';
    if (raw === 'surface' || raw === 'ground' || raw === 'tile') return 'surface';
    if (raw === 'building' || raw === 'house' || raw === 'plot') return 'building';
    return 'prop';
  }

  function tilesOf(ref) {
    if (!isPlainObject(ref) || !Array.isArray(ref.tiles) || ref.tiles.length < 2) return null;
    const w = ref.tiles[0];
    const d = ref.tiles[1];
    if (!Number.isInteger(w) || !Number.isInteger(d) || w < 1 || d < 1) return null;
    return [Math.min(MAX_TILES, w), Math.min(MAX_TILES, d)];
  }

  function assetsIndex(ctx) {
    const map = new Map();
    const c = ctx && typeof ctx === 'object' ? ctx : {};
    function add(a, key) {
      if (!isPlainObject(a)) return;
      const id = typeof a.id === 'string' && a.id ? a.id : key;
      if (typeof id === 'string' && id) map.set(id, a);
    }
    if (Array.isArray(c.assets)) {
      for (let i = 0; i < c.assets.length; i++) add(c.assets[i]);
    } else if (isPlainObject(c.assets)) {
      for (const k of Object.keys(c.assets)) add(c.assets[k], k);
    } else if (isPlainObject(c.assetMap)) {
      for (const k of Object.keys(c.assetMap)) add(c.assetMap[k], k);
    }
    return map;
  }

  function registryList(ctx) {
    const c = ctx && typeof ctx === 'object' ? ctx : {};
    if (Array.isArray(c.registry)) return c.registry;
    if (isPlainObject(c.registry) && Array.isArray(c.registry.assets)) return c.registry.assets;
    return [];
  }

  /** 别名件未加载时，再看一眼运行时有没有同类型同尺寸的件可顶。 */
  function runtimeMatch(map, kind, tiles) {
    for (const asset of map.values()) {
      if (kindOf(asset) !== kind) continue;
      const at = tiles && Array.isArray(asset.tiles) ? tilesOf(asset) : null;
      if (at && at[0] === tiles[0] && at[1] === tiles[1]) return asset;
    }
    return null;
  }

  function placeholderFor(id, kind, tiles) {
    const k = KIND_LABEL[kind] ? kind : 'prop';
    const base = PLACEHOLDER[k];
    const size = tiles || [base.w, base.d];
    const w = Math.min(MAX_TILES, size[0]);
    const d = Math.min(MAX_TILES, size[1]);
    return {
      id: id,
      name: '占位 · ' + KIND_LABEL[k],
      kind: k,
      w: w,
      d: d,
      h: base.h,
      top: base.top,
      left: base.left,
      right: base.right,
      tiles: [w, d],
      placeholder: true,
      level: 'placeholder'
    };
  }

  function hiddenResult(id, code) {
    return { ok: false, code: code || CODE.E_REF, level: 'hidden', id: id || '', missing: true, asset: null };
  }

  /**
   * 运行时资产解析。ref = { id, kind?, tiles? }；ctx = { assets|assetMap, registry, allowPlaceholder }。
   * 永远返回同一形状：{ ok, code, level, id, asset, alias?, missing, placeholder }。
   */
  function assetOf(ref, ctx) {
    if (!isPlainObject(ref)) return hiddenResult('', CODE.E_REF);
    const id = normalizeText(ref.id, MAX_ID);
    if (!id || !/^[a-z0-9][a-z0-9_-]{0,63}$/.test(id)) return hiddenResult(id || '', CODE.E_ID);

    const c = ctx && typeof ctx === 'object' ? ctx : {};
    const map = assetsIndex(c);
    const hit = map.get(id);
    if (hit) {
      return {
        ok: true,
        code: CODE.EXACT,
        level: 'exact',
        id: id,
        asset: hit,
        missing: false,
        placeholder: false,
        aliased: false
      };
    }

    const kind = kindOf(ref);
    const tiles = tilesOf(ref);
    if (tiles) {
      const list = registryList(c);
      for (let i = 0; i < list.length; i++) {
        const entry = list[i];
        if (!isPlainObject(entry) || typeof entry.id !== 'string') continue;
        if (kindOf(entry) !== kind) continue;
        const et = tilesOf(entry);
        if (!et || et[0] !== tiles[0] || et[1] !== tiles[1]) continue;
        const runtime = map.get(entry.id) || runtimeMatch(map, kind, et);
        const shape = runtime || placeholderFor(entry.id, kind, et);
        return {
          ok: true,
          code: CODE.ALIAS,
          level: 'alias',
          id: id,
          alias: entry.id,
          asset: shape,
          missing: false,
          placeholder: !runtime,
          aliased: true
        };
      }
    }

    if (c.allowPlaceholder === false) return hiddenResult(id, CODE.HIDDEN);

    const shape = placeholderFor(id, kind, tiles);
    return {
      ok: true,
      code: CODE.PLACEHOLDER,
      level: 'placeholder',
      id: id,
      asset: shape,
      missing: false,
      placeholder: true,
      aliased: false
    };
  }

  /** 批量解析：计数 / 缺失率 / 水印与 LOD 门槛。 */
  function resolveAll(refs, ctx) {
    const list = Array.isArray(refs) ? refs : [];
    const results = [];
    const counts = { exact: 0, alias: 0, placeholder: 0, hidden: 0 };
    for (let i = 0; i < list.length; i++) {
      const r = assetOf(list[i], ctx);
      results.push(r);
      counts[r.level] += 1;
    }
    const total = results.length;
    const missing = counts.placeholder + counts.hidden;
    const missingRatio = total ? missing / total : 0;
    return {
      ok: true,
      code: CODE.OK,
      results: results,
      counts: counts,
      total: total,
      missing: missing,
      missingRatio: missingRatio,
      watermark: missingRatio > WARN_RATIO,
      lod: missingRatio > COARSE_RATIO ? 'coarse' : 'full'
    };
  }

  function summary(resolved) {
    const r = resolved && typeof resolved === 'object' ? resolved : resolveAll([]);
    const c = r.counts || {};
    const pct = Math.round((r.missingRatio || 0) * 100);
    return '资产 ' + (r.total || 0) + ' 件 · 缺 ' + (r.missing || 0)
      + '（' + pct + '%）· ' + (r.lod === 'coarse' ? '降 LOD' : '完整')
      + (r.watermark ? ' · 水印' : '');
  }

  /* ── 2. 断网：在线 / 降级 / 离线 + 退避 ───────────────────── */

  /**
   * opts = { online, now, retryBase, maxRetry }
   *   mark(true) → online；mark(false,{offline:true}) → offline；其余失败 → degraded。
   *   retryAt 之前 canTry=false，到点后允许半开重试（不自动改状态）。
   */
  function createNet(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const clock = typeof o.now === 'function' ? o.now : function () { return Date.now(); };
    const retryBase = Number.isInteger(o.retryBase) && o.retryBase > 0 ? o.retryBase : DEFAULT_RETRY;
    const maxRetry = Number.isInteger(o.maxRetry) && o.maxRetry >= retryBase ? o.maxRetry : MAX_RETRY;

    const state = {
      mode: 'online',
      online: true,
      degraded: false,
      failures: 0,
      error: null,
      lastOkAt: null,
      lastFailAt: null,
      retryAt: null
    };

    function snapshot(at) {
      const t = typeof at === 'number' && isFinite(at) ? at : clock();
      const retryIn = state.retryAt === null ? 0 : Math.max(0, state.retryAt - t);
      return {
        schema: SCHEMA,
        version: VERSION,
        at: t,
        mode: state.mode,
        online: state.online,
        degraded: state.degraded,
        failures: state.failures,
        error: state.error,
        lastOkAt: state.lastOkAt,
        lastFailAt: state.lastFailAt,
        retryAt: state.retryAt,
        retryIn: retryIn,
        canTry: state.mode === 'online' || state.retryAt === null || t >= state.retryAt
      };
    }

    function mark(ok, info) {
      const p = info && typeof info === 'object' ? info : {};
      const t = typeof p.at === 'number' && isFinite(p.at) ? p.at : clock();
      if (ok) {
        state.mode = 'online';
        state.online = true;
        state.degraded = false;
        state.failures = 0;
        state.error = null;
        state.retryAt = null;
        state.lastOkAt = t;
        return snapshot(t);
      }

      state.failures += 1;
      state.online = false;
      state.degraded = true;
      state.lastFailAt = t;
      state.error = normalizeText(p.error, MAX_ERROR) || (p.offline ? 'offline' : 'service-error');
      state.mode = p.offline === true || p.mode === 'offline' ? 'offline' : 'degraded';
      const step = Math.min(state.failures - 1, 8);
      state.retryAt = t + Math.min(maxRetry, retryBase * Math.pow(2, step));
      return snapshot(t);
    }

    function reset(at) {
      const t = typeof at === 'number' && isFinite(at) ? at : clock();
      state.mode = 'online';
      state.online = true;
      state.degraded = false;
      state.failures = 0;
      state.error = null;
      state.retryAt = null;
      state.lastFailAt = null;
      return snapshot(t);
    }

    return {
      snapshot: snapshot,
      mark: mark,
      reset: reset,
      mode: function () { return state.mode; }
    };
  }

  function banner(snap) {
    const mode = normalizeMode(snap);
    if (mode === 'offline') return '离线 · 已缓存地块可看，改动先排队';
    if (mode === 'degraded') return '服务不稳 · 已降级为本地兜底';
    return '在线';
  }

  /**
   * 每类动作的落点。kind = save|check|browse|asset；
   * 返回 { action: 'store'|'queue'|'service'|'local'|'fresh'|'cache'|'fallback', readOnly, queue }。
   */
  function plan(kind, netState) {
    const mode = normalizeMode(netState);
    if (KINDS.indexOf(kind) < 0) return { ok: false, code: CODE.E_KIND, kind: kind, mode: mode };

    const out = {
      ok: true,
      code: CODE.PLAN,
      kind: kind,
      mode: mode,
      action: 'fallback',
      readOnly: false,
      queue: false,
      text: ''
    };

    if (kind === 'asset') {
      out.action = 'fallback';
      out.text = '缺资产走占位 / 别名，不阻断进入';
      return out;
    }

    if (kind === 'save') {
      if (mode === 'online') {
        out.action = 'store';
        out.text = '直写本地仓库';
      } else {
        out.action = 'queue';
        out.queue = true;
        out.text = '先排队，恢复后自动补写';
      }
      return out;
    }

    if (kind === 'check') {
      if (mode === 'online') {
        out.action = 'service';
        out.text = '走校验服务';
      } else {
        out.action = 'local';
        out.text = '校验服务不可用 · 本地机检兜底';
      }
      return out;
    }

    if (mode === 'online') {
      out.action = 'fresh';
      out.text = '读最新地块';
    } else {
      out.action = 'cache';
      out.readOnly = true;
      out.text = '读缓存地块（只读）';
    }
    return out;
  }

  function formatPlan(p) {
    if (!p || typeof p !== 'object') return '';
    if (!p.ok) return String(p.kind || '') + ' · ' + String(p.code || '');
    return p.kind + '/' + p.mode + ' → ' + p.action + (p.text ? '（' + p.text + '）' : '');
  }

  /* ── 3. 离线写队列（内存，恢复后 flush） ─────────────────── */

  function normalizeOp(raw) {
    if (!isPlainObject(raw)) return { ok: false, code: CODE.E_OP };
    const opId = normalizeText(raw.opId, MAX_OP);
    if (!opId) return { ok: false, code: CODE.E_OP, field: 'opId' };
    const kind = normalizeText(raw.kind, 16);
    if (!kind || OP_KINDS.indexOf(kind) < 0) return { ok: false, code: CODE.E_OP, field: 'kind' };
    return {
      ok: true,
      op: {
        opId: opId,
        kind: kind,
        payload: raw.payload === undefined ? null : raw.payload,
        at: typeof raw.at === 'number' && isFinite(raw.at) ? raw.at : null
      }
    };
  }

  function createQueue(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const max = o.max === undefined ? DEFAULT_QUEUE : normalizeQueueSize(o.max);
    if (max === null) throw new TypeError('plot-resilience: 队列上限非法');

    const ops = [];

    function indexOf(opId) {
      for (let i = 0; i < ops.length; i++) if (ops[i].opId === opId) return i;
      return -1;
    }

    function add(raw) {
      const n = normalizeOp(raw);
      if (!n.ok) return n;
      const op = n.op;
      const i = indexOf(op.opId);
      if (i >= 0) {
        if (fingerprint(ops[i].payload) === fingerprint(op.payload)) {
          return { ok: true, code: CODE.REPLAY, op: ops[i], size: ops.length, dropped: [] };
        }
        return { ok: false, code: CODE.E_OP, opId: op.opId };
      }
      const dropped = [];
      while (ops.length >= max) {
        const old = ops.shift();
        dropped.push(old.opId);
      }
      ops.push(op);
      return { ok: true, code: CODE.QUEUED, op: op, size: ops.length, dropped: dropped };
    }

    function remove(opId) {
      const i = indexOf(opId);
      if (i < 0) return { ok: false, code: CODE.MISSING, opId: opId, size: ops.length };
      const op = ops.splice(i, 1)[0];
      return { ok: true, code: CODE.REMOVED, op: op, size: ops.length };
    }

    function list() {
      return ops.map(function (op) {
        return { opId: op.opId, kind: op.kind, payload: op.payload, at: op.at };
      });
    }

    function clear() {
      const n = ops.length;
      ops.length = 0;
      return { ok: true, code: CODE.OK, removed: n };
    }

    return {
      add: add,
      remove: remove,
      list: list,
      clear: clear,
      size: function () { return ops.length; },
      has: function (opId) { return indexOf(opId) >= 0; },
      max: max
    };
  }

  /**
   * 逐条补写。apply(op) 返回 {ok:true} 才算完成；
   * 抛错 / {retry:true} 留队；{fatal:true} 或 retry:false 出队并记入 fatal。
   */
  function flush(queue, apply, opts) {
    if (!queue || typeof queue.list !== 'function' || typeof queue.remove !== 'function' || typeof queue.size !== 'function') {
      return { ok: false, code: CODE.E_APPLY };
    }
    if (typeof apply !== 'function') return { ok: false, code: CODE.E_APPLY };
    const o = opts && typeof opts === 'object' ? opts : {};
    let limit = queue.size();
    if (o.limit !== undefined) {
      if (!Number.isInteger(o.limit) || o.limit < 1) return { ok: false, code: CODE.E_OPTS, field: 'limit' };
      limit = Math.min(limit, o.limit);
    }

    const pending = queue.list().slice(0, limit);
    if (!pending.length) {
      return { ok: true, code: CODE.EMPTY, done: [], retry: [], fatal: [], remaining: queue.size() };
    }

    const done = [];
    const retry = [];
    const fatal = [];
    for (let i = 0; i < pending.length; i++) {
      const op = pending[i];
      let out;
      try {
        out = apply(op);
      } catch (e) {
        retry.push({ opId: op.opId, code: CODE.E_TASK, error: String(e && e.message || e).slice(0, MAX_ERROR) });
        continue;
      }
      if (out && out.ok) {
        queue.remove(op.opId);
        done.push(op.opId);
      } else if (out && (out.fatal === true || out.retry === false)) {
        queue.remove(op.opId);
        fatal.push({ opId: op.opId, code: (out && out.code) || CODE.E_APPLY });
      } else {
        retry.push({ opId: op.opId, code: (out && out.code) || CODE.RETRY });
      }
    }

    return {
      ok: fatal.length === 0,
      code: fatal.length ? CODE.PARTIAL : (retry.length ? CODE.RETRY : CODE.FLUSHED),
      done: done,
      retry: retry,
      fatal: fatal,
      remaining: queue.size()
    };
  }

  /* ── 4. 超时 / 抛错守卫 ───────────────────────────────────── */

  function guard(task, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    if (typeof task !== 'function') {
      return { ok: false, code: CODE.E_TASK, error: 'task 不是函数', fallback: o.fallback };
    }
    const timeout = o.timeout === undefined ? DEFAULT_TIMEOUT : normalizeTimeout(o.timeout);
    if (timeout === null) return { ok: false, code: CODE.E_OPTS, field: 'timeout', fallback: o.fallback };
    const clock = typeof o.now === 'function' ? o.now : function () { return Date.now(); };

    const t0 = clock();
    let value;
    try {
      value = task();
    } catch (e) {
      const elapsed = Math.max(0, clock() - t0);
      return {
        ok: false,
        code: CODE.E_TASK,
        error: String(e && e.message || e).slice(0, MAX_ERROR),
        elapsed: elapsed,
        fallback: o.fallback
      };
    }
    const elapsed = Math.max(0, clock() - t0);
    if (elapsed > timeout) {
      return {
        ok: false,
        code: CODE.TIMEOUT,
        timedOut: true,
        elapsed: elapsed,
        timeout: timeout,
        late: value,
        fallback: o.fallback
      };
    }
    return { ok: true, code: CODE.OK, value: value, elapsed: elapsed, fallback: o.fallback };
  }

  /** 异步版：真超时（定时器到点即回 fallback），迟到结果丢弃。 */
  function guardAsync(task, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    if (typeof task !== 'function') {
      return Promise.resolve({ ok: false, code: CODE.E_TASK, error: 'task 不是函数', fallback: o.fallback });
    }
    const timeout = o.timeout === undefined ? DEFAULT_TIMEOUT : normalizeTimeout(o.timeout);
    if (timeout === null) {
      return Promise.resolve({ ok: false, code: CODE.E_OPTS, field: 'timeout', fallback: o.fallback });
    }

    return new Promise(function (resolve) {
      let settled = false;
      const timer = setTimeout(function () {
        if (settled) return;
        settled = true;
        resolve({ ok: false, code: CODE.TIMEOUT, timedOut: true, timeout: timeout, fallback: o.fallback });
      }, timeout);

      Promise.resolve().then(task).then(function (value) {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve({ ok: true, code: CODE.OK, value: value, fallback: o.fallback });
      }, function (e) {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        resolve({
          ok: false,
          code: CODE.E_TASK,
          error: String(e && e.message || e).slice(0, MAX_ERROR),
          fallback: o.fallback
        });
      });
    });
  }

  /* ── 自检 ─────────────────────────────────────────────────── */

  function validate(input) {
    const issues = [];
    function add(code, msg) { issues.push({ code: code, msg: msg }); }

    if (!isPlainObject(input)) {
      add('R101', '自检输入必须是对象');
      return { ok: false, code: 'ISSUES', issues: issues };
    }

    let resolved = null;
    if (input.refs !== undefined) {
      if (!Array.isArray(input.refs)) {
        add('R101', 'refs 必须是数组');
      } else {
        resolved = resolveAll(input.refs, input.ctx);
        for (let i = 0; i < resolved.results.length; i++) {
          if (resolved.results[i].level === 'hidden') add('R102', '引用不可解析：' + (resolved.results[i].id || '?'));
        }
        if (resolved.missingRatio > COARSE_RATIO) add('R103', '缺资产比例超过 60% · 已降 LOD');
      }
    }

    if (input.kinds !== undefined) {
      if (!Array.isArray(input.kinds)) {
        add('R101', 'kinds 必须是数组');
      } else {
        for (let i = 0; i < input.kinds.length; i++) {
          if (KINDS.indexOf(input.kinds[i]) < 0) add('R104', '未知动作类型：' + String(input.kinds[i]));
        }
      }
    }

    if (input.ops !== undefined) {
      if (!Array.isArray(input.ops)) {
        add('R101', 'ops 必须是数组');
      } else {
        for (let i = 0; i < input.ops.length; i++) {
          if (!normalizeOp(input.ops[i]).ok) add('R105', '队列项非法（第 ' + (i + 1) + ' 条）');
        }
      }
    }

    return { ok: issues.length === 0, code: issues.length ? 'ISSUES' : 'OK', issues: issues, resolved: resolved };
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    MODES: MODES,
    KINDS: KINDS,
    LEVELS: LEVELS,
    OP_KINDS: OP_KINDS,
    DEFAULT_TIMEOUT: DEFAULT_TIMEOUT,
    DEFAULT_QUEUE: DEFAULT_QUEUE,
    WARN_RATIO: WARN_RATIO,
    COARSE_RATIO: COARSE_RATIO,
    CODE: CODE,
    canonical: canonical,
    kindOf: kindOf,
    tilesOf: tilesOf,
    assetOf: assetOf,
    resolveAll: resolveAll,
    summary: summary,
    createNet: createNet,
    banner: banner,
    plan: plan,
    formatPlan: formatPlan,
    createQueue: createQueue,
    flush: flush,
    guard: guard,
    guardAsync: guardAsync,
    validate: validate
  };
});
