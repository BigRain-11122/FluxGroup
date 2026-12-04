/* plot-offline.js — M27 离线模式（断网可看已缓存地块）
 *
 * 职责：把「断网还能不能看」收敛成一层只读缓存，而不是在各页面里散写 if：
 *   - 缓存粒度是一块地：put() 存的是地块对象的快照副本，不改地块 JSON、不新增字段；
 *   - 读取恒为只读：get() / open() 带 readOnly=真，写动作一律由 block() 拒绝；
 *   - 时效与容量可控：ttl 过期仍可读（标 stale），prune() 清理；max 超限按最旧淘汰；
 *   - 预热只读 M9-1 store.load（注入），dump() / restore() 交给 M28 导入导出接手持久化。
 *
 * 依赖：零 require；时间由 now 注入，存储由 store 注入，不碰 DOM、不读文件。
 * 浏览器挂 UGC.plotOffline，Node 用 require 同源（测试与演示共用一份逻辑）。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotOffline = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const SCHEMA = 'flux.offline/1';

  // 与 plot.schema.json 的 properties.id.pattern 完全一致（也等同 plot-store 的 ID_SOURCE）
  const PLOT_ID_SOURCE = '^[a-z0-9-]+/p-[0-9]{4}$';
  const PLOT_ID_RE = new RegExp(PLOT_ID_SOURCE);

  const DEFAULT_MAX = 64;
  const MAX_ENTRIES = 512;
  const DEFAULT_TTL = 7 * 24 * 60 * 60 * 1000;   // 7 天
  const MAX_TTL = 90 * 24 * 60 * 60 * 1000;      // 90 天
  const MAX_BYTES = 512 * 1024;                  // 与 M9-1 单块上限一致
  const DEFAULT_LIMIT = 50;
  const MAX_LIMIT = 200;
  const MAX_WARM = 512;
  const MAX_ACTION = 32;

  // 离线快照只读：这些动作用户在离线页里点了也一律拒绝（返回值而非抛错）
  const READONLY_ACTIONS = ['save', 'delete', 'move', 'submit', 'import', 'visit', 'like', 'leave'];

  const CODE = {
    CACHED: 'CACHED',
    REPLAY: 'REPLAY',
    HIT: 'HIT',
    MISS: 'MISS',
    EXPIRED: 'EXPIRED',
    REMOVED: 'REMOVED',
    CLEARED: 'CLEARED',
    PRUNED: 'PRUNED',
    WARMED: 'WARMED',
    PARTIAL: 'PARTIAL',
    OK: 'OK',
    E_ID: 'E_ID',
    E_PLOT: 'E_PLOT',
    E_SIZE: 'E_SIZE',
    E_STORE: 'E_STORE',
    E_DUMP: 'E_DUMP',
    E_READONLY: 'E_READONLY'
  };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function normalizeText(value, max) {
    if (typeof value !== 'string') return null;
    const s = value.trim();
    return s ? s.slice(0, max) : null;
  }

  /** 排序键 JSON：同一份数据不因属性书写顺序不同而产生不同字节（与 M9-1 同语义）。 */
  function stableStringify(value) {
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

  function clone(value) {
    return JSON.parse(stableStringify(value));
  }

  /** 编号校验：必须已是契约原样（不 trim），否则文件名与内容会不一致（沿用 M9-1 口径）。 */
  function validateId(id) {
    if (typeof id !== 'string' || !PLOT_ID_RE.test(id)) return { ok: false, code: CODE.E_ID };
    return { ok: true, id: id };
  }

  function normalizeMax(value) {
    if (typeof value !== 'number' || !isFinite(value)) return null;
    const n = Math.floor(value);
    if (n < 1 || n > MAX_ENTRIES) return null;
    return n;
  }

  function normalizeTtl(value) {
    if (typeof value !== 'number' || !isFinite(value)) return null;
    const n = Math.floor(value);
    if (n < 0 || n > MAX_TTL) return null;
    return n;
  }

  function normalizeAt(value) {
    if (typeof value !== 'number' || !isFinite(value) || value < 0) return null;
    return Math.floor(value);
  }

  function normalizeLimit(value) {
    if (typeof value !== 'number' || !isFinite(value)) return DEFAULT_LIMIT;
    const n = Math.floor(value);
    if (n < 1) return DEFAULT_LIMIT;
    return Math.min(MAX_LIMIT, n);
  }

  function normalizeOffset(value) {
    if (typeof value !== 'number' || !isFinite(value)) return 0;
    const n = Math.floor(value);
    return n < 0 ? 0 : n;
  }

  /**
   * 地块 → 缓存快照。返回 { ok, code, id, at, bytes, revision, plot, text }。
   * at 由调用方给（put / restore 各自决定），缺省为 null，由上层补时钟。
   */
  function snapshotOf(plot, at) {
    if (!isPlainObject(plot)) return { ok: false, code: CODE.E_PLOT, id: '', at: null };
    const v = validateId(plot.id);
    if (!v.ok) return { ok: false, code: CODE.E_ID, id: typeof plot.id === 'string' ? plot.id : '', at: null };

    let text;
    try { text = stableStringify(plot); }
    catch (e) { return { ok: false, code: CODE.E_PLOT, id: v.id, at: null, error: 'cycle' }; }

    const bytes = byteLength(text);
    if (bytes > MAX_BYTES) return { ok: false, code: CODE.E_SIZE, id: v.id, bytes: bytes, at: null };

    let copy;
    try { copy = JSON.parse(text); }
    catch (e) { return { ok: false, code: CODE.E_PLOT, id: v.id, at: null }; }

    const revision = Number.isInteger(plot.version) ? plot.version : null;
    const t = at === undefined ? null : normalizeAt(at);
    return { ok: true, code: CODE.OK, id: v.id, at: t, bytes: bytes, revision: revision, plot: copy, text: text };
  }

  function stamp(at) {
    const iso = new Date(at).toISOString();
    return iso.slice(0, 10) + ' ' + iso.slice(11, 16);
  }

  function createCache(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const clock = typeof o.now === 'function' ? o.now : function () { return Date.now(); };
    const max = o.max === undefined ? DEFAULT_MAX : normalizeMax(o.max);
    if (max === null) throw new TypeError('plot-offline: max 必须是 1..' + MAX_ENTRIES + ' 的整数');
    const ttl = o.ttl === undefined ? DEFAULT_TTL : normalizeTtl(o.ttl);
    if (ttl === null) throw new TypeError('plot-offline: ttl 必须是 0..' + MAX_TTL + ' 毫秒（0 = 永不过期）');

    const entries = new Map();

    function now() {
      const t = normalizeAt(clock());
      return t === null ? 0 : t;
    }

    function isStale(entry, t) {
      return ttl > 0 && t - entry.at > ttl;
    }

    function rowOf(entry, t) {
      return {
        id: entry.id,
        at: entry.at,
        bytes: entry.bytes,
        revision: entry.revision,
        stale: isStale(entry, t)
      };
    }

    function oldestId() {
      let best = null;
      for (const e of entries.values()) {
        if (!best || e.at < best.at || (e.at === best.at && e.id < best.id)) best = e;
      }
      return best ? best.id : null;
    }

    function size() {
      return entries.size;
    }

    /**
     * 写入一块地。同内容重复写 → REPLAY（时间戳不动，字节与条目都不变）。
     * 返回 { ok, code, id, entry, evicted, replaced }。
     */
    function put(plot) {
      const snap = snapshotOf(plot, now());
      if (!snap.ok) {
        return {
          ok: false,
          code: snap.code,
          id: snap.id || '',
          field: snap.code === CODE.E_ID ? 'id' : undefined,
          bytes: snap.bytes
        };
      }

      const prev = entries.get(snap.id);
      if (prev) {
        if (prev.bytes === snap.bytes && stableStringify(prev.plot) === snap.text) {
          return { ok: true, code: CODE.REPLAY, id: snap.id, entry: prev, evicted: [], replaced: true };
        }
        const entry = {
          id: snap.id,
          at: snap.at,
          bytes: snap.bytes,
          revision: snap.revision,
          plot: snap.plot
        };
        entries.set(snap.id, entry);
        return { ok: true, code: CODE.CACHED, id: snap.id, entry: entry, evicted: [], replaced: true };
      }

      const evicted = [];
      while (entries.size >= max) {
        const victim = oldestId();
        if (!victim) break;
        entries.delete(victim);
        evicted.push(victim);
      }

      const entry = {
        id: snap.id,
        at: snap.at,
        bytes: snap.bytes,
        revision: snap.revision,
        plot: snap.plot
      };
      entries.set(snap.id, entry);
      return { ok: true, code: CODE.CACHED, id: snap.id, entry: entry, evicted: evicted, replaced: false };
    }

    /**
     * 读取缓存块。默认允许过期（stale 标记，仍可看）；allowStale=false 时过期返回 EXPIRED。
     * 恒带 readOnly=真。
     */
    function get(id, getOpts) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '', readOnly: true };

      const entry = entries.get(v.id);
      if (!entry) return { ok: false, code: CODE.MISS, id: v.id, readOnly: true };

      const g = getOpts && typeof getOpts === 'object' ? getOpts : {};
      const stale = isStale(entry, now());
      if (stale && g.allowStale === false) {
        return { ok: false, code: CODE.EXPIRED, id: v.id, entry: entry, stale: true, readOnly: true };
      }
      return { ok: true, code: CODE.HIT, id: v.id, entry: entry, stale: stale, readOnly: true };
    }

    /** 离线页数据：只读视图模型（行内全是字符串，不暴露可变内部对象）。 */
    function open(id, openOpts) {
      const hit = get(id, openOpts);
      if (!hit.ok) {
        return { ok: false, code: hit.code, id: hit.id, readOnly: true, stale: Boolean(hit.stale), entry: hit.entry || null };
      }

      const entry = hit.entry;
      const plot = entry.plot;
      const authored = plot.author && typeof plot.author.name === 'string' && plot.author.name ? plot.author.name : '';
      const items = Array.isArray(plot.content) ? plot.content.length : 0;
      const rooms = isPlainObject(plot.rooms) ? Object.keys(plot.rooms).length : 0;

      return {
        ok: true,
        code: CODE.HIT,
        readOnly: true,
        stale: hit.stale,
        id: entry.id,
        title: '离线缓存 · ' + (authored || entry.id),
        author: authored,
        at: entry.at,
        bytes: entry.bytes,
        revision: entry.revision,
        lines: [
          { k: '编号', v: entry.id },
          { k: '作者', v: authored || '未署名' },
          { k: '内容', v: items + ' 件 · 房间 ' + rooms },
          { k: '缓存', v: stamp(entry.at) },
          { k: '状态', v: hit.stale ? '过期缓存 · 只读' : '缓存 · 只读' }
        ],
        plot: clone(plot)
      };
    }

    /** 离线写拦截：不改状态、不抛错，统一返回 E_READONLY。 */
    function block(action) {
      const a = normalizeText(action, MAX_ACTION) || '';
      return {
        ok: false,
        code: CODE.E_READONLY,
        action: a,
        readOnly: true,
        text: '离线缓存只读 · 恢复联网后再改'
      };
    }

    /** 列表：按缓存时间新→旧，同刻按编号升序；支持关键词、过期过滤与分页。 */
    function list(listOpts) {
      const l = listOpts && typeof listOpts === 'object' ? listOpts : {};
      const t = now();
      const q = typeof l.query === 'string' ? l.query.trim().toLowerCase() : '';

      let rows = Array.from(entries.values()).map(function (e) { return rowOf(e, t); });
      if (q) rows = rows.filter(function (r) { return r.id.toLowerCase().indexOf(q) >= 0; });
      if (l.stale === true) rows = rows.filter(function (r) { return r.stale; });
      else if (l.stale === false) rows = rows.filter(function (r) { return !r.stale; });

      rows.sort(function (a, b) {
        if (b.at !== a.at) return b.at - a.at;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      });

      const staleCount = rows.filter(function (r) { return r.stale; }).length;
      const total = rows.length;
      const offset = normalizeOffset(l.offset);
      const limit = normalizeLimit(l.limit);

      return {
        ok: true,
        code: CODE.OK,
        rows: rows.slice(offset, offset + limit),
        total: total,
        stale: staleCount,
        offset: offset,
        limit: limit
      };
    }

    function stats() {
      const t = now();
      let bytes = 0;
      let stale = 0;
      let oldest = null;
      let newest = null;
      for (const e of entries.values()) {
        bytes += e.bytes;
        if (isStale(e, t)) stale += 1;
        if (!oldest || e.at < oldest.at || (e.at === oldest.at && e.id < oldest.id)) oldest = e;
        if (!newest || e.at > newest.at || (e.at === newest.at && e.id > newest.id)) newest = e;
      }
      return {
        ok: true,
        code: CODE.OK,
        total: entries.size,
        bytes: bytes,
        stale: stale,
        max: max,
        ttl: ttl,
        readOnly: true,
        oldest: oldest ? { id: oldest.id, at: oldest.at } : null,
        newest: newest ? { id: newest.id, at: newest.at } : null
      };
    }

    function has(id) {
      const v = validateId(id);
      return v.ok && entries.has(v.id);
    }

    function ids() {
      return Array.from(entries.keys()).sort();
    }

    function remove(id) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };
      if (!entries.has(v.id)) return { ok: false, code: CODE.MISS, id: v.id };
      entries.delete(v.id);
      return { ok: true, code: CODE.REMOVED, id: v.id, size: entries.size };
    }

    function clear() {
      const removed = entries.size;
      entries.clear();
      return { ok: true, code: CODE.CLEARED, removed: removed };
    }

    /** 维护：先丢过期，再按 max 从最旧裁。 */
    function prune() {
      const t = now();
      const removed = [];
      for (const e of Array.from(entries.values())) {
        if (isStale(e, t)) {
          entries.delete(e.id);
          removed.push(e.id);
        }
      }
      while (entries.size > max) {
        const victim = oldestId();
        if (!victim) break;
        entries.delete(victim);
        removed.push(victim);
      }
      return { ok: true, code: CODE.PRUNED, removed: removed, kept: entries.size };
    }

    /** 预热：从 M9-1 store 读地块后入缓存；不改 store，也不写地块文件。 */
    function warm(store, warmIds) {
      if (!store || typeof store.load !== 'function') {
        return { ok: false, code: CODE.E_STORE, field: 'store' };
      }

      let list = warmIds;
      if (list === undefined) {
        if (typeof store.list !== 'function') return { ok: false, code: CODE.E_STORE, field: 'list' };
        const lr = store.list();
        if (!lr || lr.ok === false) {
          return { ok: false, code: CODE.E_STORE, field: 'list', error: lr && lr.error ? String(lr.error).slice(0, 160) : '' };
        }
        list = (Array.isArray(lr.items) ? lr.items : []).map(function (x) { return x && x.id; });
      } else if (!Array.isArray(list)) {
        return { ok: false, code: CODE.E_ID, field: 'ids' };
      }

      list = list.slice(0, MAX_WARM);
      const loaded = [];
      const skipped = [];
      const failed = [];

      for (let i = 0; i < list.length; i++) {
        const v = validateId(list[i]);
        if (!v.ok) {
          skipped.push({ id: typeof list[i] === 'string' ? list[i] : '', code: CODE.E_ID });
          continue;
        }

        let res;
        try { res = store.load(v.id); }
        catch (e) { failed.push({ id: v.id, code: CODE.E_STORE }); continue; }

        if (!res || res.ok === false) {
          skipped.push({ id: v.id, code: (res && res.code) || CODE.MISS });
          continue;
        }

        const putRes = put(res.plot);
        if (!putRes.ok) {
          skipped.push({ id: v.id, code: putRes.code });
          continue;
        }
        loaded.push(v.id);
      }

      return {
        ok: failed.length === 0,
        code: failed.length || skipped.length ? CODE.PARTIAL : CODE.WARMED,
        loaded: loaded,
        skipped: skipped,
        failed: failed,
        size: entries.size
      };
    }

    /** 快照导出（JSON 安全）：交给 M28 持久化，本层不写任何存储。 */
    function dump() {
      const out = [];
      for (const id of Array.from(entries.keys()).sort()) {
        const e = entries.get(id);
        out.push({ id: e.id, at: e.at, bytes: e.bytes, revision: e.revision, plot: clone(e.plot) });
      }
      return {
        schema: SCHEMA,
        version: VERSION,
        savedAt: now(),
        max: max,
        ttl: ttl,
        entries: out
      };
    }

    /** 恢复：重建条目（重算字节数防篡改），at 沿用快照里的时间。 */
    function restore(doc) {
      if (!isPlainObject(doc) || !Array.isArray(doc.entries)) {
        return { ok: false, code: CODE.E_DUMP, restored: [], skipped: [], evicted: [], size: entries.size };
      }

      const restored = [];
      const skipped = [];

      for (let i = 0; i < doc.entries.length; i++) {
        const raw = doc.entries[i];
        if (!isPlainObject(raw)) {
          skipped.push({ id: '', code: CODE.E_DUMP });
          continue;
        }
        const snap = snapshotOf(raw.plot, raw.at);
        if (!snap.ok) {
          skipped.push({ id: typeof raw.id === 'string' ? raw.id : '', code: snap.code });
          continue;
        }
        if (typeof raw.id === 'string' && raw.id !== snap.id) {
          skipped.push({ id: raw.id, code: CODE.E_ID });
          continue;
        }
        entries.set(snap.id, {
          id: snap.id,
          at: snap.at === null ? now() : snap.at,
          bytes: snap.bytes,
          revision: snap.revision,
          plot: snap.plot
        });
        restored.push(snap.id);
      }

      const evicted = [];
      while (entries.size > max) {
        const victim = oldestId();
        if (!victim) break;
        entries.delete(victim);
        evicted.push(victim);
      }

      return {
        ok: true,
        code: skipped.length ? CODE.PARTIAL : CODE.OK,
        restored: restored,
        skipped: skipped,
        evicted: evicted,
        size: entries.size
      };
    }

    return {
      put: put,
      get: get,
      open: open,
      block: block,
      list: list,
      stats: stats,
      has: has,
      ids: ids,
      size: size,
      remove: remove,
      clear: clear,
      prune: prune,
      warm: warm,
      dump: dump,
      restore: restore
    };
  }

  /** 一行摘要（面板 / 日志可直接显示）。 */
  function format(input) {
    if (!isPlainObject(input)) return '';
    if (input.total === undefined && input.bytes === undefined) return '';
    const total = Number.isInteger(input.total) ? input.total : 0;
    const bytes = typeof input.bytes === 'number' && isFinite(input.bytes) ? input.bytes : 0;
    const kb = Math.round((bytes / 1024) * 10) / 10;
    const stale = Number.isInteger(input.stale) ? input.stale : 0;
    return '离线缓存 ' + total + ' 块 · ' + kb + ' KB' + (stale ? ' · 过期 ' + stale : '');
  }

  /** 自检 C101..C104：输入形状、编号与产物、体积上限、条数上限。 */
  function validate(input) {
    const issues = [];
    function add(code, msg) { issues.push({ code: code, msg: msg }); }

    if (!isPlainObject(input)) {
      add('C101', '自检输入必须是对象');
      return { ok: false, code: 'ISSUES', issues: issues, total: 0 };
    }

    let total = 0;
    if (input.entries !== undefined) {
      if (!Array.isArray(input.entries)) {
        add('C101', 'entries 必须是数组');
      } else {
        total = input.entries.length;
        for (let i = 0; i < input.entries.length; i++) {
          const raw = input.entries[i];
          if (!isPlainObject(raw)) { add('C102', '第 ' + (i + 1) + ' 条不是对象'); continue; }

          const v = validateId(raw.id);
          if (!v.ok) { add('C102', '第 ' + (i + 1) + ' 条编号非法'); continue; }

          if (raw.at !== undefined && normalizeAt(raw.at) === null) {
            add('C102', '第 ' + (i + 1) + ' 条时间非法');
            continue;
          }

          const snap = snapshotOf(raw.plot, raw.at);
          if (!snap.ok) {
            add(snap.code === CODE.E_SIZE ? 'C103' : 'C102', '第 ' + (i + 1) + ' 条缓存体非法（' + snap.code + '）');
            continue;
          }
          if (snap.id !== v.id) add('C102', '第 ' + (i + 1) + ' 条编号与地块不一致');
        }

        const cap = Number.isInteger(input.max) && input.max > 0 ? input.max : DEFAULT_MAX;
        if (total > cap) add('C104', '缓存条数 ' + total + ' 超过上限 ' + cap);
      }
    }

    return { ok: issues.length === 0, code: issues.length ? 'ISSUES' : 'OK', issues: issues, total: total };
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    PLOT_ID_SOURCE: PLOT_ID_SOURCE,
    PLOT_ID_RE: PLOT_ID_RE,
    DEFAULT_MAX: DEFAULT_MAX,
    MAX_ENTRIES: MAX_ENTRIES,
    DEFAULT_TTL: DEFAULT_TTL,
    MAX_TTL: MAX_TTL,
    MAX_BYTES: MAX_BYTES,
    DEFAULT_LIMIT: DEFAULT_LIMIT,
    MAX_LIMIT: MAX_LIMIT,
    MAX_WARM: MAX_WARM,
    READONLY_ACTIONS: READONLY_ACTIONS,
    CODE: CODE,
    stableStringify: stableStringify,
    byteLength: byteLength,
    validateId: validateId,
    snapshotOf: snapshotOf,
    createCache: createCache,
    format: format,
    validate: validate
  };
});
