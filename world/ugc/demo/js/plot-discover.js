/* plot-discover.js — M18 发现页（世界浏览 / 精选 / 搜索，纯数据；浏览器 / Node 同源）
 *
 * 发现页要回答「现在去哪逛」：
 *   - 世界浏览：全城地块按最近 / 热度 / 赞 / 访客 / 门牌翻页；
 *   - 精选：点赞 / 留言 / 年轮 / 密度综合打分，附「为什么选它」的理由；
 *   - 搜索：编号 / 门牌 / 作者 / 类型 / 配色关键词，多词 AND、大小写不敏感。
 *
 * 读侧零依赖：接受地块数组、世界瓦片数组或任何可迭代的记录；
 * 坏记录跳过（不是抛错），同编号只留第一条。本层不碰 DOM、不读文件、不写存储。
 * 浏览器挂 UGC.plotDiscover，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotDiscover = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const PAGE_SCHEMA = 'flux.discover/1';

  const ENTRIES = [
    { key: 'browse', label: '世界浏览', hint: '整座城市按最近 / 热度 / 门牌翻' },
    { key: 'featured', label: '精选', hint: '点赞、留言、年轮综合选出来的地块' },
    { key: 'search', label: '搜索', hint: '按门牌 / 作者 / 类型搜' }
  ];

  const KINDS = ['res', 'shop', 'park', 'farm', 'tower', 'plaza'];
  const KIND_LABEL = {
    res: '住宅', shop: '商铺', park: '公园', farm: '农田', tower: '高塔', plaza: '广场'
  };
  const PALETTES = ['warm', 'cool', 'neutral', 'neon', 'mono'];
  const PALETTE_LABEL = { warm: '暖', cool: '冷', neutral: '中性', neon: '霓虹', mono: '单色' };

  const SORTS = ['recent', 'hot', 'likes', 'visits', 'no', 'id'];
  const SORT_LABEL = {
    recent: '最近', hot: '热度', likes: '点赞', visits: '访客', no: '门牌', id: '编号'
  };
  const ENTRY_KEYS = ENTRIES.map(function (e) { return e.key; });

  const DEFAULT_LIMIT = 10;
  const MAX_LIMIT = 50;
  const MAX_FEATURED = 12;
  const DEFAULT_FEATURED = 6;
  const MAX_Q = 40;
  const MAX_TERMS = 4;
  const MAX_AUTHOR = 24;
  const MAX_TEXT = 160;
  const MAX_BOOK = 50;
  const MAX_RING = 200;

  const PLOT_RE = /^[a-z0-9-]+\/p-[0-9]{4}$/;
  const BOOK_ID_RE = /^m-[0-9]{4,}$/;

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isCount(v) {
    return typeof v === 'number' && Number.isInteger(v) && v >= 0;
  }

  function trimTo(v, max) {
    return String(v == null ? '' : v).trim().slice(0, max);
  }

  function plateNo(id) {
    if (typeof id !== 'string') return '';
    const m = /^[a-z0-9-]+\/p-([0-9]{4})$/.exec(id.trim());
    return m ? m[1] : '';
  }

  function domainOf(id) {
    if (typeof id !== 'string') return '';
    const at = id.indexOf('/');
    return at > 0 ? id.slice(0, at) : '';
  }

  function authorOf(plot) {
    const a = plot && plot.author;
    if (typeof a === 'string') return trimTo(a, MAX_AUTHOR);
    if (isObj(a) && typeof a.name === 'string') return trimTo(a.name, MAX_AUTHOR);
    return '';
  }

  function plateOf(plot) {
    const d = isObj(plot) && isObj(plot.doorplate) ? plot.doorplate : {};
    return {
      no: typeof d.no === 'string' ? trimTo(d.no, 12) : '',
      visits: isCount(d.visits) ? d.visits : 0,
      likes: isCount(d.likes) ? d.likes : 0
    };
  }

  /** 留言计数：坏条目跳过、同 id 只算一次、最多 50 条。 */
  function messagesOf(plot) {
    const d = isObj(plot) && isObj(plot.doorplate) ? plot.doorplate : {};
    const raw = Array.isArray(d.book) ? d.book : [];
    const seen = new Set();
    for (const e of raw) {
      if (!isObj(e)) continue;
      const id = trimTo(e.id, 32);
      const author = trimTo(e.author, MAX_AUTHOR);
      const text = trimTo(e.text, MAX_TEXT);
      if (!BOOK_ID_RE.test(id) || !author || !text || !isCount(e.at)) continue;
      if (seen.has(id)) continue;
      seen.add(id);
      if (seen.size >= MAX_BOOK) break;
    }
    return seen.size;
  }

  /** 年轮：坏条目跳过、同 op 只算一次、最多 200 笔；返回笔数与最后一笔时间。 */
  function ringOf(plot) {
    const raw = isObj(plot) && Array.isArray(plot.history) ? plot.history : [];
    const seen = new Set();
    let n = 0;
    let lastAt = 0;
    for (const e of raw) {
      if (!isObj(e)) continue;
      if (!trimTo(e.author, 32) || !trimTo(e.action, 32) || !isCount(e.at)) continue;
      if (typeof e.op === 'string' && e.op.trim()) {
        const op = trimTo(e.op, 64);
        if (seen.has(op)) continue;
        seen.add(op);
      }
      n++;
      if (e.at > lastAt) lastAt = e.at;
      if (n >= MAX_RING) break;
    }
    return { count: n, lastAt: lastAt };
  }

  /**
   * 记录归一：地块（id/author/doorplate/history）与世界瓦片（i/j/kind/palette/density）
   * 都认，只要编号合法。坏记录返回 null。
   */
  function entryOf(raw) {
    if (!isObj(raw)) return null;
    const id = typeof raw.id === 'string' ? raw.id.trim() : '';
    if (!PLOT_RE.test(id)) return null;
    const kind = KINDS.indexOf(raw.kind) >= 0 ? raw.kind : '';
    const palette = PALETTES.indexOf(raw.palette) >= 0 ? raw.palette : '';
    const density = typeof raw.density === 'number' && raw.density >= 0 && raw.density <= 1
      ? Math.round(raw.density * 1000) / 1000 : 0;
    const plate = plateOf(raw);
    const ring = ringOf(raw);
    const author = authorOf(raw);
    const no = plate.no || plateNo(id);
    const entry = {
      id: id,
      domain: domainOf(id),
      no: no,
      author: author || '匿名',
      kind: kind,
      kindLabel: kind ? KIND_LABEL[kind] : '',
      palette: palette,
      paletteLabel: palette ? PALETTE_LABEL[palette] : '',
      density: density,
      visits: plate.visits,
      likes: plate.likes,
      messages: messagesOf(raw),
      ring: ring.count,
      lastAt: ring.lastAt
    };
    entry.score = scoreOf(entry);
    entry.text = formatRow(entry);
    entry.hay = [entry.id, entry.no, entry.author, entry.kind, entry.kindLabel,
      entry.palette, entry.paletteLabel].join(' ').toLowerCase();
    return entry;
  }

  /** 接受数组 / 迭代器 / { plots } / { tiles }；坏记录跳过，同编号只留第一条。 */
  function rawList(input) {
    if (Array.isArray(input)) return input;
    if (isObj(input) && Array.isArray(input.plots)) return input.plots;
    if (isObj(input) && Array.isArray(input.tiles)) return input.tiles;
    if (input && typeof input[Symbol.iterator] === 'function' && typeof input !== 'string') {
      try { return Array.from(input); } catch (e) { return null; }
    }
    return null;
  }

  function normalizeEntries(input) {
    const raw = rawList(input);
    const out = [];
    const seen = new Set();
    if (!raw) return out;
    for (const r of raw) {
      const e = entryOf(r);
      if (!e || seen.has(e.id)) continue;
      seen.add(e.id);
      out.push(e);
    }
    return out;
  }

  /** 热度分：点赞最重，其次留言、年轮、访客、街区密度。 */
  function scoreOf(e) {
    if (!e) return 0;
    return e.likes * 5 + e.messages * 3 + e.ring * 2 + e.visits + Math.round(e.density * 10);
  }

  function formatRow(e) {
    const head = e.no ? '门牌 ' + e.no : e.id;
    const kind = e.kindLabel ? ' · ' + e.kindLabel : '';
    return head + kind + ' · ' + e.author
      + ' · 赞 ' + e.likes + ' · 访客 ' + e.visits
      + ' · 留言 ' + e.messages + ' · 年轮 ' + e.ring;
  }

  function entries() {
    return ENTRIES.map(function (e) { return { key: e.key, label: e.label, hint: e.hint }; });
  }

  function normalizeFilters(opts) {
    const o = isObj(opts) ? opts : {};
    const sort = SORTS.indexOf(o.sort) >= 0 ? o.sort : 'recent';
    const kind = KINDS.indexOf(o.kind) >= 0 ? o.kind : 'all';
    const domain = typeof o.domain === 'string' ? trimTo(o.domain, 32).toLowerCase() : '';
    const limit = isCount(o.limit) && o.limit > 0 ? Math.min(o.limit, MAX_LIMIT) : DEFAULT_LIMIT;
    const offset = isCount(o.offset) ? o.offset : 0;
    return { sort: sort, kind: kind, domain: domain, limit: limit, offset: offset };
  }

  function comparator(sort) {
    if (sort === 'hot') {
      return function (a, b) {
        if (a.score !== b.score) return b.score - a.score;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    if (sort === 'likes') {
      return function (a, b) {
        if (a.likes !== b.likes) return b.likes - a.likes;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    if (sort === 'visits') {
      return function (a, b) {
        if (a.visits !== b.visits) return b.visits - a.visits;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    if (sort === 'no') {
      return function (a, b) {
        if (a.no !== b.no) return a.no < b.no ? -1 : 1;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    if (sort === 'id') {
      return function (a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; };
    }
    return function (a, b) {
      if (a.lastAt !== b.lastAt) return b.lastAt - a.lastAt;
      return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
    };
  }

  function rowOf(e) {
    return {
      id: e.id,
      no: e.no,
      author: e.author,
      kind: e.kind,
      kindLabel: e.kindLabel,
      palette: e.palette,
      paletteLabel: e.paletteLabel,
      density: e.density,
      visits: e.visits,
      likes: e.likes,
      messages: e.messages,
      ring: e.ring,
      lastAt: e.lastAt,
      score: e.score,
      text: e.text
    };
  }

  /**
   * 世界浏览：筛选（域 / 类型）→ 排序 → 分页。
   * 返回 { ok, code:'BROWSE', entry:'browse', filters, rows, total, shown, hasMore }。
   */
  function browse(input, opts) {
    const f = normalizeFilters(opts);
    const all = normalizeEntries(input);
    const filtered = all.filter(function (e) {
      if (f.kind !== 'all' && e.kind !== f.kind) return false;
      if (f.domain && e.domain.toLowerCase() !== f.domain) return false;
      return true;
    });
    filtered.sort(comparator(f.sort));
    const pageRows = filtered.slice(f.offset, f.offset + f.limit).map(rowOf);
    return {
      ok: true,
      code: 'BROWSE',
      entry: 'browse',
      filters: f,
      total: filtered.length,
      shown: pageRows.length,
      hasMore: f.offset + pageRows.length < filtered.length,
      rows: pageRows
    };
  }

  function featuredLimit(v) {
    if (!isCount(v) || v <= 0) return DEFAULT_FEATURED;
    return Math.min(v, MAX_FEATURED);
  }

  /** 精选理由：按最强信号给一句人话，全零地块退回「街区推荐」。 */
  function reasonOf(e) {
    if (e.likes > 0 && e.likes >= e.messages && e.likes >= e.ring) {
      return { code: 'liked', label: '最受欢迎' };
    }
    if (e.messages > 0 && e.messages >= e.ring) {
      return { code: 'talked', label: '留言热闹' };
    }
    if (e.ring > 0) return { code: 'story', label: '有新故事' };
    return { code: 'pick', label: '街区推荐' };
  }

  /** 精选（已归一的记录进，行模型出）：热度排序 + 理由，供 featured / page 共用。 */
  function featuredFrom(all, opts) {
    const o = isObj(opts) ? opts : {};
    const kind = KINDS.indexOf(o.kind) >= 0 ? o.kind : 'all';
    const pool = all.filter(function (e) { return kind === 'all' || e.kind === kind; });
    pool.sort(comparator('hot'));
    const rows = pool.slice(0, featuredLimit(o.limit)).map(function (e) {
      const row = rowOf(e);
      row.reason = reasonOf(e);
      return row;
    });
    return {
      ok: true,
      code: 'FEATURED',
      entry: 'featured',
      limit: featuredLimit(o.limit),
      total: pool.length,
      shown: rows.length,
      rows: rows
    };
  }

  /**
   * 精选：热度分排序取前 N（默认 6，上限 12），每行带理由。
   * 全城都空（新世界）时仍给 N 条「街区推荐」，发现页不留白屏。
   */
  function featured(input, opts) {
    return featuredFrom(normalizeEntries(input), opts);
  }

  function searchTerms(q) {
    const text = typeof q === 'string' ? q.trim().slice(0, MAX_Q).toLowerCase() : '';
    if (!text) return [];
    return text.split(/\s+/).filter(function (t) { return t; }).slice(0, MAX_TERMS);
  }

  /**
   * 搜索：空格分词、多词 AND、大小写不敏感；命中编号 / 门牌 / 作者 / 类型 / 配色。
   * 空查询给 E_QUERY（UI 显示提示），不把整座城当结果倒出来。
   */
  function search(input, q, opts) {
    const terms = searchTerms(q);
    if (!terms.length) {
      return { ok: false, code: 'E_QUERY', entry: 'search', q: '', terms: [], total: 0, shown: 0, hasMore: false, rows: [] };
    }
    const f = normalizeFilters(opts);
    const all = normalizeEntries(input).filter(function (e) {
      if (f.kind !== 'all' && e.kind !== f.kind) return false;
      if (f.domain && e.domain.toLowerCase() !== f.domain) return false;
      return terms.every(function (t) { return e.hay.indexOf(t) >= 0; });
    });
    all.sort(comparator(f.sort === 'recent' ? 'hot' : f.sort));
    const rows = all.slice(f.offset, f.offset + f.limit).map(rowOf);
    return {
      ok: true,
      code: 'SEARCH',
      entry: 'search',
      q: typeof q === 'string' ? q.trim().slice(0, MAX_Q) : '',
      terms: terms,
      total: all.length,
      shown: rows.length,
      hasMore: f.offset + rows.length < all.length,
      rows: rows
    };
  }

  /** 发现页总览：三个入口 + 城域 / 类型分布 + 精选前三，供入口卡与首页摘要。 */
  function page(input, opts) {
    const o = isObj(opts) ? opts : {};
    const all = normalizeEntries(input);
    const domains = new Map();
    const kinds = {};
    for (const k of KINDS) kinds[k] = 0;
    for (const e of all) {
      domains.set(e.domain, (domains.get(e.domain) || 0) + 1);
      if (e.kind) kinds[e.kind] += 1;
    }
    const domainRows = [...domains].map(function (pair) {
      return { domain: pair[0], count: pair[1] };
    }).sort(function (a, b) {
      if (a.count !== b.count) return b.count - a.count;
      return a.domain < b.domain ? -1 : a.domain > b.domain ? 1 : 0;
    });
    return {
      ok: true,
      code: 'PAGE',
      schema: PAGE_SCHEMA,
      entries: entries(),
      total: all.length,
      domains: domainRows,
      kinds: kinds,
      featured: featuredFrom(all, { limit: isCount(o.limit) ? o.limit : 3, kind: o.kind }).rows,
      empty: all.length === 0
    };
  }

  function format(input) {
    if (isObj(input) && typeof input.text === 'string') return input.text;
    const e = entryOf(input);
    return e ? e.text : '';
  }

  /** 自检 F101 表形状 / F102 编号非法 / F103 编号重复；空表合法。 */
  function validate(input) {
    const issues = [];
    const raw = rawList(input);
    if (!raw) {
      return { ok: false, issues: [{ code: 'F101', level: 'error', msg: '地块表必须是数组或可迭代' }] };
    }
    const seen = new Set();
    for (const item of raw) {
      if (!isObj(item)) {
        issues.push({ code: 'F102', level: 'error', msg: '地块必须是对象' });
        continue;
      }
      const id = typeof item.id === 'string' ? item.id.trim() : '';
      if (!PLOT_RE.test(id)) {
        issues.push({ code: 'F102', level: 'error', msg: '地块编号不合法 ' + (id || '(空)') });
        continue;
      }
      if (seen.has(id)) {
        issues.push({ code: 'F103', level: 'error', msg: '地块编号重复 ' + id });
        continue;
      }
      seen.add(id);
    }
    return { ok: !issues.some(function (x) { return x.level === 'error'; }), issues: issues };
  }

  return {
    VERSION: VERSION,
    PAGE_SCHEMA: PAGE_SCHEMA,
    ENTRIES: ENTRIES,
    ENTRY_KEYS: ENTRY_KEYS,
    KINDS: KINDS,
    KIND_LABEL: KIND_LABEL,
    PALETTES: PALETTES,
    PALETTE_LABEL: PALETTE_LABEL,
    SORTS: SORTS,
    SORT_LABEL: SORT_LABEL,
    DEFAULT_LIMIT: DEFAULT_LIMIT,
    MAX_LIMIT: MAX_LIMIT,
    MAX_FEATURED: MAX_FEATURED,
    DEFAULT_FEATURED: DEFAULT_FEATURED,
    MAX_TERMS: MAX_TERMS,
    plateNo: plateNo,
    domainOf: domainOf,
    entryOf: entryOf,
    normalizeEntries: normalizeEntries,
    normalizeFilters: normalizeFilters,
    scoreOf: scoreOf,
    entries: entries,
    browse: browse,
    featured: featured,
    reasonOf: reasonOf,
    searchTerms: searchTerms,
    search: search,
    page: page,
    format: format,
    validate: validate
  };
});
