/* plot-mobile.js — M22 移动端只读页（竖屏单栏 · 三行卡；纯数据，浏览器 / Node 同源）
 *
 * 手机上只读，不给编辑：竖屏一列卡，每块地固定三行——
 *   1. 作者 + 年份（年份取年轮里最早的一笔；没有就不写年份）
 *   2. 边契约状态（四边接了几条 / 各类接口数量）
 *   3. 一句评语（最新留言 → 最新年轮备注 → 配色 / 类型兜底）
 * 卡片下方带赞 / 收藏 / 分享深链；收藏只活在调用方的内存里，本层不写存储。
 *
 * 本层零依赖、不碰 DOM、不读文件，也不改写输入地块；
 * 浏览器挂 UGC.plotMobile，Node require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotMobile = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const SCHEMA = 'flux.mobile/1';
  const LAYOUT = 'portrait';
  const COLUMNS = 1;
  const PAGE_LIMIT = 6;
  const MAX_LIMIT = 24;
  const MAX_AUTHOR = 24;
  const MAX_TEXT = 120;
  const MAX_BOOK = 50;
  const MAX_RING = 200;
  const MAX_REMARK = 48;

  const PLOT_RE = /^[a-z0-9-]+\/p-[0-9]{4}$/;
  const NO_RE = /^[A-Za-z0-9-]{1,12}$/;
  const BOOK_ID_RE = /^m-[0-9]{4,}$/;

  const EDGE_KEYS = ['n', 'e', 's', 'w'];
  const EDGE_KINDS = ['road', 'wall', 'open', 'water'];
  const EDGE_LABEL = { road: '路', wall: '墙', open: '开口', water: '水' };

  const KINDS = ['res', 'shop', 'park', 'farm', 'tower', 'plaza'];
  const KIND_LABEL = {
    res: '住宅', shop: '商铺', park: '公园', farm: '农田', tower: '高塔', plaza: '广场'
  };
  const KIND_LINE = {
    res: '住宅地块，等人来写第一句',
    shop: '商铺门脸还空着，等一块招牌',
    park: '公园地块，风先来了',
    farm: '农田地块，等第一行垄',
    tower: '高塔地块，还没封顶',
    plaza: '广场地块，等第一场聚会'
  };

  const PALETTES = ['warm', 'cool', 'neutral', 'neon', 'mono'];
  const PALETTE_LABEL = { warm: '暖', cool: '冷', neutral: '中性', neon: '霓虹', mono: '单色' };
  const PALETTE_LINE = {
    warm: '暖色街区里的一角，适合傍晚路过',
    cool: '冷调灯光，夜里看更安静',
    neutral: '中性配色，稳当的一手',
    neon: '霓虹招牌，热闹但不吵',
    mono: '单色世界，克制得刚好'
  };

  const SORTS = ['recent', 'hot', 'no'];
  const SORT_LABEL = { recent: '最近', hot: '热门', no: '门牌' };

  const LINES = [
    { key: 'authorYear', label: '作者 / 年份' },
    { key: 'edges', label: '边契约' },
    { key: 'remark', label: '一句评语' }
  ];

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isCount(v) {
    return typeof v === 'number' && Number.isInteger(v) && v >= 0;
  }

  function trimTo(v, max) {
    return String(v == null ? '' : v).trim().slice(0, max);
  }

  function cut(v, max) {
    const s = trimTo(v, max + 1);
    if (s.length <= max) return s;
    return s.slice(0, max - 1) + '…';
  }

  function plateNo(id) {
    if (typeof id !== 'string') return '';
    const m = /^[a-z0-9-]+\/p-([0-9]{4})$/.exec(id.trim());
    return m ? m[1] : '';
  }

  function authorOf(plot) {
    const a = plot && plot.author;
    if (typeof a === 'string') return trimTo(a, MAX_AUTHOR);
    if (isObj(a) && typeof a.name === 'string') return trimTo(a.name, MAX_AUTHOR);
    return '';
  }

  function plateOf(plot) {
    const d = isObj(plot) && isObj(plot.doorplate) ? plot.doorplate : {};
    const fallback = plateNo(plot && plot.id ? plot.id : '');
    const wanted = typeof d.no === 'string' ? trimTo(d.no, 12) : '';
    return {
      no: NO_RE.test(wanted) ? wanted : fallback,
      visits: isCount(d.visits) ? d.visits : 0,
      likes: isCount(d.likes) ? d.likes : 0
    };
  }

  /** 留言簿净化：坏条目跳过、同 id 只留第一条、最多 50 条（与 M11 / M14 同口径）。 */
  function bookOf(plot) {
    const raw = isObj(plot) && isObj(plot.doorplate) ? plot.doorplate.book : null;
    const out = [];
    const seen = new Set();
    if (!Array.isArray(raw)) return out;
    for (const e of raw) {
      if (!isObj(e)) continue;
      const id = trimTo(e.id, 32);
      const author = trimTo(e.author, MAX_AUTHOR);
      const text = trimTo(e.text, MAX_TEXT);
      if (!BOOK_ID_RE.test(id) || !author || !text || !isCount(e.at)) continue;
      if (seen.has(id)) continue;
      seen.add(id);
      out.push({ id: id, author: author, at: e.at, text: text });
      if (out.length >= MAX_BOOK) break;
    }
    return out;
  }

  function latestBook(book) {
    let best = null;
    for (const e of book) {
      if (!best || e.at > best.at || (e.at === best.at && e.id > best.id)) best = e;
    }
    return best;
  }

  /** 年轮净化：坏条目跳过、同 op 只留一笔；返回笔数 / 最后时间 / 立项时间 / 最新备注。 */
  function ringOf(plot) {
    const raw = isObj(plot) && Array.isArray(plot.history) ? plot.history : [];
    const seen = new Set();
    let count = 0;
    let lastAt = 0;
    let firstAt = 0;
    let createAt = 0;
    let note = '';
    let noteAt = -1;
    for (const e of raw) {
      if (!isObj(e)) continue;
      const author = trimTo(e.author, 32);
      const action = trimTo(e.action, 32);
      if (!author || !action || !isCount(e.at)) continue;
      if (typeof e.op === 'string' && e.op.trim()) {
        const op = trimTo(e.op, 64);
        if (seen.has(op)) continue;
        seen.add(op);
      }
      count++;
      if (e.at > lastAt) lastAt = e.at;
      if (e.at > 0 && (!firstAt || e.at < firstAt)) firstAt = e.at;
      if (action === 'create' && e.at > 0 && (!createAt || e.at < createAt)) createAt = e.at;
      if (typeof e.note === 'string' && e.note.trim()) {
        const n = cut(e.note, MAX_REMARK);
        if (e.at >= noteAt) { note = n; noteAt = e.at; }
      }
      if (count >= MAX_RING) break;
    }
    return { count: count, lastAt: lastAt, createAt: createAt || firstAt, note: note };
  }

  function yearOf(plot) {
    const at = ringOf(plot).createAt;
    return at ? new Date(at).getUTCFullYear() : 0;
  }

  function emptyCounts() {
    const counts = {};
    for (const k of EDGE_KINDS) counts[k] = 0;
    return counts;
  }

  /**
   * 边契约状态：四边各是一条 edgeList（数组）。
   * code: SEALED / PARTIAL / EMPTY / E_MISSING；RESERVED 由 cardOf 给未建瓦片用。
   */
  function edgeStateOf(plot) {
    const e = isObj(plot) && isObj(plot.edges) ? plot.edges : null;
    const counts = emptyCounts();
    let declared = 0;
    if (e) {
      for (const k of EDGE_KEYS) {
        const side = e[k];
        if (!Array.isArray(side)) continue;
        let good = 0;
        for (const it of side) {
          if (!isObj(it)) continue;
          if (EDGE_KINDS.indexOf(it.kind) < 0) continue;
          good++;
          counts[it.kind]++;
        }
        if (good) declared++;
      }
    }
    if (!e) {
      return {
        ok: false, code: 'E_MISSING', declared: 0, counts: counts, text: '四边未确认'
      };
    }
    const bits = [];
    for (const k of EDGE_KINDS) if (counts[k]) bits.push(EDGE_LABEL[k] + counts[k]);
    const tail = bits.length ? ' · ' + bits.join(' ') : '';
    if (declared === 4) {
      return { ok: true, code: 'SEALED', declared: declared, counts: counts, text: '四边已接' + tail };
    }
    if (declared > 0) {
      return {
        ok: false, code: 'PARTIAL', declared: declared, counts: counts,
        text: '已接 ' + declared + '/4 边' + tail
      };
    }
    return { ok: false, code: 'EMPTY', declared: 0, counts: counts, text: '四边待定' };
  }

  /** 一句评语：最新留言 → 最新年轮备注 → 配色 / 类型兜底 → 空。 */
  function remarkOf(plot, parts) {
    const p = isObj(plot) ? plot : {};
    const given = isObj(parts) ? parts : {};
    const book = Array.isArray(given.book) ? given.book : bookOf(p);
    const latest = latestBook(book);
    if (latest) return { text: cut(latest.text, MAX_REMARK), source: 'book' };
    const ring = isObj(given.ring) ? given.ring : ringOf(p);
    if (ring.note) return { text: cut(ring.note, MAX_REMARK), source: 'ring' };
    const palette = PALETTES.indexOf(p.palette) >= 0 ? p.palette : given.palette;
    if (PALETTE_LINE[palette]) return { text: PALETTE_LINE[palette], source: 'palette' };
    const kind = KINDS.indexOf(p.kind) >= 0 ? p.kind : given.kind;
    if (KIND_LINE[kind]) return { text: KIND_LINE[kind], source: 'kind' };
    return { text: '还没有人留下评语', source: 'empty' };
  }

  function favSetOf(v) {
    const out = new Set();
    if (!v) return out;
    if (typeof v === 'string') {
      const s = v.trim();
      if (PLOT_RE.test(s)) out.add(s);
      return out;
    }
    if (typeof v[Symbol.iterator] !== 'function') return out;
    for (const id of v) {
      const s = typeof id === 'string' ? id.trim() : '';
      if (PLOT_RE.test(s)) out.add(s);
    }
    return out;
  }

  function shareLink(id) {
    const s = typeof id === 'string' ? id.trim() : '';
    return PLOT_RE.test(s) ? 'flux://plot/' + s : '';
  }

  function isBare(raw) {
    return !isObj(raw.edges) && !authorOf(raw) && !Array.isArray(raw.history)
      && !isObj(raw.doorplate) && !isObj(raw.rooms) && !Array.isArray(raw.content);
  }

  /**
   * 三行卡：{ id, no, label, author, year, lines[3], edge, remark, likes, visits, ... }。
   * 坏记录（非对象 / 编号不合法）返回 null。
   */
  function cardOf(raw, opts) {
    if (!isObj(raw)) return null;
    const id = typeof raw.id === 'string' ? raw.id.trim() : '';
    if (!PLOT_RE.test(id)) return null;
    const o = isObj(opts) ? opts : {};
    const favs = favSetOf(o.favorites);
    const plate = plateOf(raw);
    const ring = ringOf(raw);
    const book = bookOf(raw);
    const author = authorOf(raw) || '匿名';
    const year = ring.createAt ? new Date(ring.createAt).getUTCFullYear() : 0;
    const kind = KINDS.indexOf(raw.kind) >= 0 ? raw.kind : '';
    const palette = PALETTES.indexOf(raw.palette) >= 0 ? raw.palette : '';
    const kindLabel = kind ? KIND_LABEL[kind] : '';
    const paletteLabel = palette ? PALETTE_LABEL[palette] : '';
    const density = typeof raw.density === 'number' && raw.density >= 0 && raw.density <= 1
      ? Math.round(raw.density * 1000) / 1000 : 0;

    let edge;
    if (isBare(raw)) {
      edge = {
        ok: false, code: 'RESERVED', declared: 0, counts: emptyCounts(),
        text: '预留地块 · 四边未定'
      };
    } else {
      edge = edgeStateOf(raw);
    }

    const remark = remarkOf(raw, { book: book, ring: ring, palette: palette, kind: kind });
    const label = plate.no ? '门牌 ' + plate.no : id;
    const authorYear = year ? author + ' · ' + year : author;
    const lines = [
      { key: 'authorYear', label: LINES[0].label, text: authorYear },
      { key: 'edges', label: LINES[1].label, text: edge.text },
      { key: 'remark', label: LINES[2].label, text: remark.text }
    ];
    const card = {
      id: id,
      no: plate.no,
      label: label,
      author: author,
      year: year,
      yearText: year ? String(year) : '',
      kind: kind,
      kindLabel: kindLabel,
      palette: palette,
      paletteLabel: paletteLabel,
      density: density,
      visits: plate.visits,
      likes: plate.likes,
      messages: book.length,
      ring: ring.count,
      lastAt: ring.lastAt,
      score: 0,
      edge: edge,
      remark: remark,
      favorite: favs.has(id),
      current: typeof o.current === 'string' && o.current === id,
      share: shareLink(id),
      lines: lines,
      text: lines.map(function (l) { return l.text; }).join('\n')
    };
    card.score = card.likes * 5 + card.messages * 3 + card.ring * 2
      + card.visits + Math.round(card.density * 10);
    return card;
  }

  function rawList(input) {
    if (Array.isArray(input)) return input;
    if (isObj(input) && Array.isArray(input.plots)) return input.plots;
    if (isObj(input) && Array.isArray(input.tiles)) return input.tiles;
    if (input && typeof input[Symbol.iterator] === 'function' && typeof input !== 'string') {
      try { return Array.from(input); } catch (e) { return null; }
    }
    return null;
  }

  function normalizeFilters(opts) {
    const o = isObj(opts) ? opts : {};
    return {
      kind: KINDS.indexOf(o.kind) >= 0 ? o.kind : 'all',
      sort: SORTS.indexOf(o.sort) >= 0 ? o.sort : 'recent',
      favOnly: o.favOnly === true,
      page: isCount(o.page) ? o.page : 0,
      limit: isCount(o.limit) && o.limit > 0 ? Math.min(o.limit, MAX_LIMIT) : PAGE_LIMIT
    };
  }

  function comparator(sort) {
    if (sort === 'hot') {
      return function (a, b) {
        if (a.score !== b.score) return b.score - a.score;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    if (sort === 'no') {
      return function (a, b) {
        if (a.no !== b.no) return a.no < b.no ? -1 : 1;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    return function (a, b) {
      if (a.lastAt !== b.lastAt) return b.lastAt - a.lastAt;
      return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
    };
  }

  /**
   * 竖屏浏览：归一 → 去重 → 筛选 → 排序 → 分页。
   * 越界页码夹到最后一页；空表也返回 pages=1，页面不留白屏。
   */
  function cards(input, opts) {
    const raw = rawList(input);
    const o = isObj(opts) ? opts : {};
    const f = normalizeFilters(o);
    if (!raw) {
      return {
        ok: false, code: 'E_LIST', schema: SCHEMA, layout: LAYOUT, columns: COLUMNS,
        filters: f, total: 0, pages: 1, page: 0, offset: 0, limit: f.limit,
        shown: 0, hasMore: false, favorites: 0, rows: []
      };
    }
    const favs = favSetOf(o.favorites);
    const seen = new Set();
    const all = [];
    for (const item of raw) {
      const c = cardOf(item, { favorites: favs, current: o.current });
      if (!c || seen.has(c.id)) continue;
      seen.add(c.id);
      if (f.kind !== 'all' && c.kind !== f.kind) continue;
      if (f.favOnly && !c.favorite) continue;
      all.push(c);
    }
    all.sort(comparator(f.sort));
    const pages = Math.max(1, Math.ceil(all.length / f.limit));
    const page = Math.min(f.page, pages - 1);
    const offset = page * f.limit;
    const rows = all.slice(offset, offset + f.limit);
    return {
      ok: true,
      code: 'CARDS',
      schema: SCHEMA,
      layout: LAYOUT,
      columns: COLUMNS,
      filters: f,
      total: all.length,
      pages: pages,
      page: page,
      offset: offset,
      limit: f.limit,
      shown: rows.length,
      hasMore: offset + rows.length < all.length,
      favorites: favs.size,
      rows: rows
    };
  }

  /** 收藏切换（只活在调用方内存）：不修改入参，返回新数组。 */
  function toggleFav(favorites, id) {
    const pid = typeof id === 'string' ? id.trim() : '';
    if (!PLOT_RE.test(pid)) return { ok: false, code: 'E_ID' };
    const cur = favSetOf(favorites);
    const had = cur.has(pid);
    if (had) cur.delete(pid);
    else cur.add(pid);
    return {
      ok: true,
      code: had ? 'REMOVED' : 'ADDED',
      on: !had,
      list: [...cur].sort()
    };
  }

  /** 三行文本；接受卡片模型或地块原对象。 */
  function format(input) {
    const c = isObj(input) && Array.isArray(input.lines) && input.lines.length === LINES.length
      ? input
      : cardOf(input);
    return c ? c.lines.map(function (l) { return l.text; }).join('\n') : '';
  }

  /** 自检：X101 表形状 / X102 编号 / X103 重复 / X104 边契约形状；空表合法。 */
  function validate(input) {
    const issues = [];
    const raw = rawList(input);
    if (!raw) {
      return {
        ok: false,
        issues: [{ code: 'X101', level: 'error', msg: '地块表必须是数组或可迭代' }]
      };
    }
    const seen = new Set();
    for (const item of raw) {
      if (!isObj(item)) {
        issues.push({ code: 'X102', level: 'error', msg: '地块必须是对象' });
        continue;
      }
      const id = typeof item.id === 'string' ? item.id.trim() : '';
      if (!PLOT_RE.test(id)) {
        issues.push({ code: 'X102', level: 'error', msg: '地块编号不合法 ' + (id || '(空)') });
        continue;
      }
      if (seen.has(id)) {
        issues.push({ code: 'X103', level: 'error', msg: '地块编号重复 ' + id });
        continue;
      }
      seen.add(id);
      if (item.edges !== undefined && item.edges !== null) {
        const e = item.edges;
        let bad = !isObj(e);
        if (!bad) {
          for (const k of EDGE_KEYS) {
            const side = e[k];
            if (!Array.isArray(side)) { bad = true; break; }
            if (side.some(function (it) {
              return !isObj(it) || EDGE_KINDS.indexOf(it.kind) < 0;
            })) { bad = true; break; }
          }
        }
        if (bad) {
          issues.push({ code: 'X104', level: 'error', msg: '边契约形状不合法 ' + id });
        }
      }
    }
    return { ok: !issues.some(function (x) { return x.level === 'error'; }), issues: issues };
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    LAYOUT: LAYOUT,
    COLUMNS: COLUMNS,
    PAGE_LIMIT: PAGE_LIMIT,
    MAX_LIMIT: MAX_LIMIT,
    MAX_REMARK: MAX_REMARK,
    LINES: LINES,
    EDGE_KEYS: EDGE_KEYS,
    EDGE_KINDS: EDGE_KINDS,
    EDGE_LABEL: EDGE_LABEL,
    KINDS: KINDS,
    KIND_LABEL: KIND_LABEL,
    PALETTES: PALETTES,
    PALETTE_LABEL: PALETTE_LABEL,
    SORTS: SORTS,
    SORT_LABEL: SORT_LABEL,
    plateNo: plateNo,
    authorOf: authorOf,
    bookOf: bookOf,
    ringOf: ringOf,
    yearOf: yearOf,
    plateOf: plateOf,
    edgeStateOf: edgeStateOf,
    remarkOf: remarkOf,
    cardOf: cardOf,
    cards: cards,
    normalizeFilters: normalizeFilters,
    toggleFav: toggleFav,
    shareLink: shareLink,
    format: format,
    validate: validate
  };
});
