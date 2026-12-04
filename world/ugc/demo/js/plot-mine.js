/* plot-mine.js — M19 我的地块（列表 / 状态 / 版本 / 删除；浏览器 / Node 同源）
 *
 * 只补「我的」视图与三个动作，数据面全部复用既有模块：
 *   - 列表：plot-store.list() / load() 读仓库（store 由调用方注入，本层不碰 fs / localStorage）；
 *   - 状态：M6 submit-flow 的流转表（旁路），缺表 / 缺记录 / 坏状态一律回 draft；
 *   - 版本：修订号取地块的 version，内容哈希由注入的 plot-version.hash 提供（不注入只有修订号）；
 *   - 删除：plot-store.remove() 外面加确认 / 编辑锁两道闸，MISSING 按幂等成功处理。
 *
 * 状态 / 版本 / 锁都是派生值，不写进地块 JSON；schema 与资产注册表零改动。
 * 本层不碰 DOM：浏览器挂 UGC.plotMine，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotMine = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const SCHEMA = 'flux.mine/1';

  const STATUS = ['draft', 'checking', 'reviewing', 'live'];
  const STATUS_LABEL = { draft: '草稿', checking: '机检中', reviewing: '审阅中', live: '已入世' };
  const STATUS_INDEX = { draft: 0, checking: 1, reviewing: 2, live: 3 };
  const STATUS_FILTERS = ['all'].concat(STATUS).concat(['locked']);

  const SORTS = ['recent', 'name', 'status', 'size'];
  const SORT_LABEL = { recent: '最近', name: '门牌', status: '状态', size: '体积' };

  const DEFAULT_LIMIT = 10;
  const MAX_LIMIT = 50;
  const MAX_Q = 40;
  const MAX_NO = 12;
  const MAX_AUTHOR = 24;

  // 与 plot.schema.json 的 properties.id.pattern 完全一致
  const PLOT_RE = /^[a-z0-9-]+\/p-[0-9]{4}$/;
  const PLATE_RE = /^[a-z0-9-]+\/p-([0-9]{4})$/;

  const CODE = {
    LIST: 'LIST',
    OK: 'OK',
    SAVED: 'SAVED',
    UPDATED: 'UPDATED',
    UNCHANGED: 'UNCHANGED',
    DELETED: 'DELETED',
    MISSING: 'MISSING',
    E_PLOT: 'E_PLOT',
    E_ID: 'E_ID',
    E_CONFIRM: 'E_CONFIRM',
    E_LOCKED: 'E_LOCKED',
    E_STORE: 'E_STORE'
  };

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isCount(v) {
    return typeof v === 'number' && Number.isInteger(v) && v >= 0;
  }

  function trimTo(v, max) {
    return String(v == null ? '' : v).trim().slice(0, max);
  }

  /** 编号校验：与 schema / plot-store 同源；空白先 trim，形状不合返回空串。 */
  function normalizeId(id) {
    if (typeof id !== 'string') return '';
    const s = id.trim();
    return PLOT_RE.test(s) ? s : '';
  }

  function domainOf(id) {
    const at = typeof id === 'string' ? id.indexOf('/') : -1;
    return at > 0 ? id.slice(0, at) : '';
  }

  function plateNo(id) {
    if (typeof id !== 'string') return '';
    const m = PLATE_RE.exec(id.trim());
    return m ? m[1] : '';
  }

  function authorOf(plot) {
    const a = isObj(plot) ? plot.author : null;
    if (typeof a === 'string') return trimTo(a, MAX_AUTHOR);
    if (isObj(a)) {
      const name = trimTo(a.name, MAX_AUTHOR);
      return name || trimTo(a.id, MAX_AUTHOR);
    }
    return '';
  }

  function authorIdOf(plot) {
    const a = isObj(plot) ? plot.author : null;
    return isObj(a) ? trimTo(a.id, MAX_AUTHOR) : '';
  }

  /** 门牌号：优先 doorplate.no，缺省取地块号 p-XXXX 的后四位。 */
  function noOf(plot) {
    const dp = isObj(plot) && isObj(plot.doorplate) ? plot.doorplate : null;
    const no = dp && typeof dp.no === 'string' ? trimTo(dp.no, MAX_NO) : '';
    return no || plateNo(isObj(plot) ? plot.id : '');
  }

  /** 状态：读流转表；缺表 / 缺记录 / 坏状态一律回 draft（与 M6 statusOf 同口径）。 */
  function statusOf(plotOrId, flow) {
    const id = typeof plotOrId === 'string'
      ? normalizeId(plotOrId)
      : (isObj(plotOrId) ? normalizeId(plotOrId.id) : '');
    if (!id) return 'draft';
    const rec = isObj(flow) && isObj(flow.plots) ? flow.plots[id] : null;
    const st = isObj(rec) && typeof rec.status === 'string' ? rec.status : '';
    return STATUS.indexOf(st) >= 0 ? st : 'draft';
  }

  /**
   * 版本：revision = 地块 version（内容变了才涨，由 M9-2 维护）；
   * 注入 versionApi（plot-version）时附内容哈希，version = `v1-<hash>`，否则 `v<revision>`。
   */
  function versionOf(plot, versionApi) {
    const revision = isObj(plot) && isCount(plot.version) && plot.version >= 1 ? plot.version : (isObj(plot) ? 1 : 0);
    let hash = null;
    if (isObj(plot) && versionApi && typeof versionApi.hash === 'function') {
      try {
        const h = versionApi.hash(plot);
        if (h && h.ok && typeof h.hash === 'string') hash = h.hash;
      } catch (e) { hash = null; }
    }
    const tag = 'v' + revision;
    return { revision: revision, hash: hash, tag: tag, version: hash ? 'v1-' + hash : tag };
  }

  function lastRingAt(plot) {
    const raw = isObj(plot) && Array.isArray(plot.history) ? plot.history : [];
    let last = 0;
    for (const e of raw) {
      if (isObj(e) && isCount(e.at) && e.at > last) last = e.at;
    }
    return last;
  }

  function atOf(plot, rec) {
    const flowAt = isObj(rec) && isCount(rec.updatedAt) ? rec.updatedAt : 0;
    return Math.max(lastRingAt(plot), flowAt);
  }

  function flowRec(flow, id) {
    return isObj(flow) && isObj(flow.plots) ? (flow.plots[id] || null) : null;
  }

  /** 读仓库：store.list 给编号、store.load 给地块；坏件只计数，不进列表。 */
  function readAll(store) {
    if (!store || typeof store.list !== 'function' || typeof store.load !== 'function')
      return { ok: false, code: CODE.E_STORE, entries: [], bad: 0, total: 0 };
    let ls;
    try { ls = store.list(); }
    catch (e) { return { ok: false, code: CODE.E_STORE, entries: [], bad: 0, total: 0 }; }
    if (!ls || ls.ok !== true)
      return { ok: false, code: CODE.E_STORE, entries: [], bad: isCount(ls && ls.bad) ? ls.bad : 0, total: 0 };

    let bad = isCount(ls.bad) ? ls.bad : 0;
    const entries = [];
    const items = Array.isArray(ls.items) ? ls.items : [];
    for (const item of items) {
      const id = isObj(item) ? normalizeId(item.id) : '';
      if (!id) { bad++; continue; }
      let got = null;
      try { got = store.load(id); }
      catch (e) { got = null; }
      if (!got || !got.ok || !isObj(got.plot)) { bad++; continue; }
      entries.push({
        plot: got.plot,
        bytes: isCount(item.bytes) ? item.bytes : 0,
        at: isCount(item.at) ? item.at : 0
      });
    }
    return { ok: true, code: CODE.OK, entries: entries, bad: bad, total: entries.length };
  }

  /** 输入统一成条目：仓库走 readAll，数组只做编号校验 + 同号留第一张。 */
  function entryList(input) {
    if (!Array.isArray(input)) return readAll(input);
    const entries = [];
    const seen = new Set();
    let bad = 0;
    for (const plot of input) {
      const id = isObj(plot) ? normalizeId(plot.id) : '';
      if (!id) { bad++; continue; }
      if (seen.has(id)) continue;
      seen.add(id);
      entries.push({ plot: plot, bytes: 0, at: 0 });
    }
    return { ok: true, code: CODE.OK, entries: entries, bad: bad, total: entries.length };
  }

  function normalizeFilters(opts) {
    const o = isObj(opts) ? opts : {};
    const status = STATUS_FILTERS.indexOf(o.status) >= 0 ? o.status : 'all';
    const sort = SORTS.indexOf(o.sort) >= 0 ? o.sort : 'recent';
    const q = typeof o.q === 'string' ? o.q.trim().slice(0, MAX_Q) : '';
    const limit = isCount(o.limit) && o.limit > 0 ? Math.min(o.limit, MAX_LIMIT) : DEFAULT_LIMIT;
    const offset = isCount(o.offset) ? o.offset : 0;
    return { status: status, sort: sort, q: q, limit: limit, offset: offset };
  }

  function checkLock(locks, id) {
    if (!locks || typeof locks.check !== 'function') return null;
    try { return locks.check(id); }
    catch (e) { return null; }
  }

  /** 行模型：一块地一行；所有字段都是派生值，不改输入。 */
  function rowOf(plot, ctx) {
    if (!isObj(plot)) return null;
    const id = normalizeId(plot.id);
    if (!id) return null;
    const c = isObj(ctx) ? ctx : {};
    const flow = isObj(c.flow) ? c.flow : null;
    const status = statusOf(plot, flow);
    const v = versionOf(plot, c.version);
    const dp = isObj(plot.doorplate) ? plot.doorplate : null;
    const lock = checkLock(c.locks, id);
    const rec = flowRec(flow, id);
    const row = {
      id: id,
      domain: domainOf(id),
      no: noOf(plot),
      author: authorOf(plot),
      authorId: authorIdOf(plot),
      status: status,
      statusLabel: STATUS_LABEL[status],
      revision: v.revision,
      hash: v.hash,
      version: v.version,
      versionTag: v.tag,
      bytes: isCount(c.bytes) ? c.bytes : 0,
      at: Math.max(isCount(c.at) ? c.at : 0, atOf(plot, rec)),
      content: Array.isArray(plot.content) ? plot.content.length : 0,
      rooms: isObj(plot.rooms) ? Object.keys(plot.rooms).length : 0,
      visits: dp && isCount(dp.visits) ? dp.visits : 0,
      likes: dp && isCount(dp.likes) ? dp.likes : 0,
      locked: !!(lock && lock.held)
    };
    row.text = format(row);
    return row;
  }

  function matches(row, f) {
    if (f.status === 'locked') {
      if (!row.locked) return false;
    } else if (f.status !== 'all' && row.status !== f.status) {
      return false;
    }
    if (f.q) {
      const hay = (row.id + ' ' + row.no + ' ' + row.domain + ' ' + row.author + ' ' + row.statusLabel).toLowerCase();
      if (hay.indexOf(f.q.toLowerCase()) < 0) return false;
    }
    return true;
  }

  function comparator(sort) {
    if (sort === 'name') {
      return function (a, b) {
        const an = a.no || a.id;
        const bn = b.no || b.id;
        if (an !== bn) return an < bn ? -1 : 1;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    if (sort === 'status') {
      return function (a, b) {
        const ai = STATUS_INDEX[a.status] === undefined ? 0 : STATUS_INDEX[a.status];
        const bi = STATUS_INDEX[b.status] === undefined ? 0 : STATUS_INDEX[b.status];
        if (ai !== bi) return ai - bi;
        if (a.at !== b.at) return b.at - a.at;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    if (sort === 'size') {
      return function (a, b) {
        if (a.bytes !== b.bytes) return b.bytes - a.bytes;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    return function (a, b) {
      if (a.at !== b.at) return b.at - a.at;
      return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
    };
  }

  function summaryMany(rows) {
    const s = { total: 0, draft: 0, checking: 0, reviewing: 0, live: 0, locked: 0, bytes: 0 };
    for (const r of rows) {
      if (!r) continue;
      s.total++;
      if (STATUS_INDEX[r.status] !== undefined) s[r.status]++;
      if (r.locked) s.locked++;
      if (isCount(r.bytes)) s.bytes += r.bytes;
    }
    return s;
  }

  /**
   * 列表：读仓库 → 行模型 → 筛选 → 排序 → 分页 → 汇总。
   * 返回 { ok, code:'LIST', schema, rows, total（筛选后）, shown, hasMore,
   *        filters, summary（全仓）, empty, bad }。
   */
  function list(input, opts) {
    const o = isObj(opts) ? opts : {};
    const f = normalizeFilters(o);
    const got = entryList(input);
    if (!got.ok) {
      return {
        ok: false, code: got.code, schema: SCHEMA,
        filters: f, rows: [], total: 0, shown: 0, hasMore: false,
        summary: summaryMany([]), empty: true, bad: got.bad || 0
      };
    }
    const all = [];
    for (const entry of got.entries) {
      const row = rowOf(entry.plot, {
        flow: o.flow, version: o.version, locks: o.locks,
        at: entry.at, bytes: entry.bytes
      });
      if (row) all.push(row);
    }
    const filtered = all.filter(function (r) { return matches(r, f); });
    filtered.sort(comparator(f.sort));
    const page = filtered.slice(f.offset, f.offset + f.limit);
    return {
      ok: true,
      code: CODE.LIST,
      schema: SCHEMA,
      filters: f,
      rows: page,
      total: filtered.length,
      shown: page.length,
      hasMore: f.offset + page.length < filtered.length,
      summary: summaryMany(all),
      empty: all.length === 0,
      bad: got.bad || 0
    };
  }

  function rows(input, opts) {
    return list(input, opts).rows;
  }

  function summary(input, opts) {
    return list(input, opts).summary;
  }

  /** 保存：有 plot-version 走 commit（内容不变不涨修订号），否则退回 store.save。 */
  function save(store, plot, opts) {
    if (!store || typeof store.save !== 'function') return { ok: false, code: CODE.E_STORE };
    if (!isObj(plot)) return { ok: false, code: CODE.E_PLOT };
    const id = normalizeId(plot.id);
    if (!id) return { ok: false, code: CODE.E_ID, id: '' };

    const o = isObj(opts) ? opts : {};
    if (o.version && typeof o.version.commit === 'function') {
      let r = null;
      try { r = o.version.commit(store, plot); }
      catch (e) { return { ok: false, code: CODE.E_STORE, id: id }; }
      if (!r || !r.ok) return { ok: false, code: (r && r.code) || CODE.E_STORE, id: id };
      return {
        ok: true,
        code: r.code,
        id: id,
        revision: isCount(r.revision) ? r.revision : 1,
        version: typeof r.version === 'string' ? r.version : null,
        plot: r.plot || plot
      };
    }

    let r = null;
    try { r = store.save(plot); }
    catch (e) { return { ok: false, code: CODE.E_STORE, id: id }; }
    if (!r || !r.ok) return { ok: false, code: (r && r.code) || CODE.E_STORE, id: id };
    return {
      ok: true,
      code: r.code,
      id: id,
      revision: isCount(plot.version) ? plot.version : 1,
      version: null,
      plot: plot
    };
  }

  /**
   * 删除：确认 → 编辑锁 → 真删。
   * 不存在的编号返回 MISSING（幂等，不算错）；force 只给显式调用方。
   */
  function remove(store, id, opts) {
    const pid = normalizeId(id);
    if (!pid) return { ok: false, code: CODE.E_ID, id: typeof id === 'string' ? id : '' };
    if (!store || typeof store.remove !== 'function') return { ok: false, code: CODE.E_STORE, id: pid };

    const o = isObj(opts) ? opts : {};
    if (o.confirm !== true) return { ok: false, code: CODE.E_CONFIRM, id: pid };

    const lock = checkLock(o.locks, pid);
    if (lock && lock.held && o.force !== true)
      return { ok: false, code: CODE.E_LOCKED, id: pid, holder: lock.owner || '' };

    let r = null;
    try { r = store.remove(pid); }
    catch (e) { return { ok: false, code: CODE.E_STORE, id: pid }; }
    if (!r || !r.ok) return { ok: false, code: (r && r.code) || CODE.E_STORE, id: pid };
    return { ok: true, code: r.code === CODE.MISSING ? CODE.MISSING : CODE.DELETED, id: pid, existed: !!r.existed };
  }

  /** 自检 M101..M103：表形状 / 坏记录 / 重号。空表不报错。 */
  function validate(input) {
    const issues = [];
    if (!Array.isArray(input)) {
      return { ok: false, issues: [{ code: 'M101', level: 'error', msg: '地块清单必须是数组' }] };
    }
    const seen = new Set();
    for (const plot of input) {
      const id = isObj(plot) ? normalizeId(plot.id) : '';
      if (!id) { issues.push({ code: 'M102', level: 'error', msg: '地块记录缺合法编号' }); continue; }
      if (seen.has(id)) issues.push({ code: 'M103', level: 'error', msg: '地块编号重复 ' + id });
      seen.add(id);
    }
    return { ok: !issues.some(function (x) { return x.level === 'error'; }), issues: issues };
  }

  /** 单行文案：门牌 / 地块 · 作者 · 状态 · 修订。 */
  function format(row) {
    const r = isObj(row) ? row : {};
    const head = r.no ? '门牌 ' + r.no : (typeof r.id === 'string' && r.id ? '地块 ' + r.id : '未命名');
    const who = r.author ? ' · ' + r.author : '';
    const st = STATUS_LABEL[r.status] ? ' · ' + STATUS_LABEL[r.status] : '';
    const rev = isCount(r.revision) && r.revision > 0 ? ' · 修订 ' + r.revision : '';
    return head + who + st + rev;
  }

  /** 页面侧只绑一次：store / 流转表 / 版本 / 锁 注入后，方法内补当前上下文。 */
  function createMine(deps) {
    const d = isObj(deps) ? deps : {};
    const store = d.store || null;

    function merged(opts) {
      const o = isObj(opts) ? opts : {};
      return {
        flow: o.flow !== undefined ? o.flow : d.flow,
        version: o.version !== undefined ? o.version : d.version,
        locks: o.locks !== undefined ? o.locks : d.locks,
        status: o.status, sort: o.sort, q: o.q, limit: o.limit, offset: o.offset
      };
    }

    const api = {
      list: function (opts) { return list(store, merged(opts)); },
      rows: function (opts) { return list(store, merged(opts)).rows; },
      summary: function (opts) { return list(store, merged(opts)).summary; },
      save: function (plot) { return save(store, plot, { version: d.version }); },
      remove: function (id, opts) {
        const o = isObj(opts) ? opts : {};
        return remove(store, id, { confirm: o.confirm === true, locks: d.locks, force: o.force === true });
      },
      statusOf: function (plotOrId) { return statusOf(plotOrId, d.flow); },
      versionOf: function (plot) { return versionOf(plot, d.version); },
      readAll: function () { return readAll(store); }
    };
    return api;
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    STATUS: STATUS,
    STATUS_LABEL: STATUS_LABEL,
    STATUS_FILTERS: STATUS_FILTERS,
    SORTS: SORTS,
    SORT_LABEL: SORT_LABEL,
    DEFAULT_LIMIT: DEFAULT_LIMIT,
    MAX_LIMIT: MAX_LIMIT,
    PLOT_RE: PLOT_RE,
    CODE: CODE,
    normalizeId: normalizeId,
    domainOf: domainOf,
    plateNo: plateNo,
    authorOf: authorOf,
    noOf: noOf,
    statusOf: statusOf,
    versionOf: versionOf,
    readAll: readAll,
    normalizeFilters: normalizeFilters,
    rowOf: rowOf,
    list: list,
    rows: rows,
    summary: summary,
    save: save,
    remove: remove,
    validate: validate,
    format: format,
    createMine: createMine
  };
});
