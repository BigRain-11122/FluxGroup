/* plot-guestbook.js — M15 留言簿 UI（纯数据；浏览器 / Node 同源）
 *
 * 留言簿是地块门面的社交层：展示 / 留言 / 删除（仅本人）。
 * 纯逻辑，不碰 DOM，也不改写输入地块；写操作一律返回新对象。
 *
 * 约定：
 *  - 数据读 plot.doorplate.book（M11 append-only），坏条目跳过、同 id 先到先得；
 *  - 展示排序固定新→旧，同时间按 id 倒序；mine / canDelete 由 viewer 与条目作者名
 *    精确比对得出，不传 viewer 一律不可删；
 *  - 留言沿用 M11 规则：正文 1..120 字、作者 1..24 字、同人同句 DUP（force 可重复），
 *    上限 50 条只裁最旧；
 *  - 删除只认本人：by 必须与条目 author 完全一致，别人删一律 E_NOT_MINE；
 *  - 留言簿不新增存储通道：写回仍挂在 plot.doorplate 上，随地块 JSON 分发。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotGuestbook = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const MAX_BOOK = 50;      // 与 plot.schema.json 的 doorplate.book.maxItems 一致
  const MAX_TEXT = 120;
  const MAX_AUTHOR = 24;
  const NO_RE = /^[A-Za-z0-9-]{1,12}$/;
  const ID_RE = /^m-[0-9]{4,}$/;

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

  function authorOf(plot) {
    const a = plot && plot.author;
    if (typeof a === 'string') return trimTo(a, MAX_AUTHOR);
    if (isObj(a) && typeof a.name === 'string') return trimTo(a.name, MAX_AUTHOR);
    return '';
  }

  /** 留言簿净化：坏条目跳过、同 id 先到先得、只留最近 MAX_BOOK 条。 */
  function normalizeBook(raw) {
    const out = [];
    const seen = new Set();
    if (!Array.isArray(raw)) return out;
    for (const e of raw) {
      if (!isObj(e)) continue;
      const id = trimTo(e.id, 32);
      const author = trimTo(e.author, MAX_AUTHOR);
      const text = trimTo(e.text, MAX_TEXT);
      if (!ID_RE.test(id) || !author || !text) continue;
      if (!isCount(e.at)) continue;
      if (seen.has(id)) continue;
      seen.add(id);
      out.push({ id: id, author: author, at: e.at, text: text });
    }
    return out.slice(-MAX_BOOK);
  }

  function nextId(book) {
    let max = 0;
    for (const e of (Array.isArray(book) ? book : [])) {
      if (!e || typeof e.id !== 'string') continue;
      const m = /^m-([0-9]+)$/.exec(e.id);
      if (m) max = Math.max(max, Number(m[1]));
    }
    return 'm-' + String(max + 1).padStart(4, '0');
  }

  /** 门牌读侧：号 / 访客 / 点赞 / 留言簿，旧数据一律宽容。 */
  function plateOf(plot) {
    const p = isObj(plot) ? plot : {};
    const d = isObj(p.doorplate) ? p.doorplate : {};
    const fallback = plateNo(p.id || '');
    const wanted = typeof d.no === 'string' ? d.no.trim() : '';
    return {
      no: NO_RE.test(wanted) ? wanted : fallback,
      visits: isCount(d.visits) ? d.visits : 0,
      likes: isCount(d.likes) ? d.likes : 0,
      book: normalizeBook(d.book)
    };
  }

  function newestFirst(a, b) {
    if (a.at !== b.at) return b.at - a.at;
    if (a.id === b.id) return 0;
    return a.id < b.id ? 1 : -1;
  }

  /**
   * 展示行：新→旧，带 mine / canDelete。
   * opts: { viewer?, limit?, offset? }；limit 缺省取全部，offset 缺省 0。
   * 返回 [{ id, author, at, text, mine, canDelete }]
   */
  function rows(plot, opts) {
    const o = isObj(opts) ? opts : {};
    const viewer = typeof o.viewer === 'string' ? trimTo(o.viewer, MAX_AUTHOR) : '';
    const all = plateOf(plot).book.slice().sort(newestFirst);
    const offset = isCount(o.offset) ? o.offset : 0;
    const limit = isCount(o.limit) && o.limit > 0 ? o.limit : all.length;
    return all.slice(offset, offset + limit).map(function (e) {
      const mine = !!viewer && e.author === viewer;
      return { id: e.id, author: e.author, at: e.at, text: e.text, mine: mine, canDelete: mine };
    });
  }

  /** 只有留言作者本人能删。 */
  function canDelete(entry, viewer) {
    const by = typeof viewer === 'string' ? trimTo(viewer, MAX_AUTHOR) : '';
    return isObj(entry) && !!by && trimTo(entry.author, MAX_AUTHOR) === by;
  }

  /**
   * 留言：msg = { author?, text, at?, force? }，opts = { author?, now?, force? }。
   * 返回 { ok, code, plot?, doorplate?, entry? }，
   * code：ADDED / ADDED_TRIMMED / DUP / E_TEXT / E_LONG / E_AUTHOR / E_PLOT
   */
  function leave(plot, msg, opts) {
    if (!isObj(plot)) return { ok: false, code: 'E_PLOT' };
    const o = isObj(opts) ? opts : {};
    const m = isObj(msg) ? msg : (typeof msg === 'string' ? { text: msg } : {});

    if (typeof m.text !== 'string') return { ok: false, code: 'E_TEXT' };
    const text = m.text.trim();
    if (!text) return { ok: false, code: 'E_TEXT' };
    if (text.length > MAX_TEXT) return { ok: false, code: 'E_LONG' };

    const rawAuthor = m.author !== undefined && m.author !== null ? m.author
      : o.author !== undefined && o.author !== null ? o.author
        : authorOf(plot);
    const author = typeof rawAuthor === 'string' ? rawAuthor.trim() : '';
    if (!author) return { ok: false, code: 'E_AUTHOR' };
    if (author.length > MAX_AUTHOR) return { ok: false, code: 'E_AUTHOR' };

    const plate = plateOf(plot);
    const force = !!(o.force || m.force);
    if (!force && plate.book.some(function (e) { return e.author === author && e.text === text; }))
      return { ok: false, code: 'DUP' };

    const at = isCount(m.at) ? m.at : isCount(o.now) ? o.now : Math.round(Date.now());
    const entry = { id: nextId(plate.book), author: author, at: at, text: text };
    const book = plate.book.concat([entry]);
    let code = 'ADDED';
    if (book.length > MAX_BOOK) {
      book.splice(0, book.length - MAX_BOOK);
      code = 'ADDED_TRIMMED';
    }
    const next = { no: plate.no, visits: plate.visits, likes: plate.likes, book: book };
    return {
      ok: true,
      code: code,
      entry: Object.assign({}, entry),
      plot: Object.assign({}, plot, { doorplate: next }),
      doorplate: next
    };
  }

  /**
   * 删除（本人）：opts = { id, by }。by 缺省取 opts.author。
   * 返回 { ok, code, plot?, doorplate?, removed? }，
   * code：REMOVED / E_ID / E_BY / E_MISSING / E_NOT_MINE / E_PLOT
   */
  function remove(plot, opts) {
    if (!isObj(plot)) return { ok: false, code: 'E_PLOT' };
    const o = isObj(opts) ? opts : {};
    const id = trimTo(o.id, 32);
    if (!ID_RE.test(id)) return { ok: false, code: 'E_ID' };
    const rawBy = o.by !== undefined && o.by !== null ? o.by : o.author;
    const by = typeof rawBy === 'string' ? rawBy.trim() : '';
    if (!by) return { ok: false, code: 'E_BY' };

    const plate = plateOf(plot);
    const at = plate.book.findIndex(function (e) { return e.id === id; });
    if (at < 0) return { ok: false, code: 'E_MISSING' };
    if (plate.book[at].author !== by) return { ok: false, code: 'E_NOT_MINE' };

    const removed = Object.assign({}, plate.book[at]);
    const book = plate.book.slice(0, at).concat(plate.book.slice(at + 1));
    const next = { no: plate.no, visits: plate.visits, likes: plate.likes, book: book };
    return {
      ok: true,
      code: 'REMOVED',
      removed: removed,
      plot: Object.assign({}, plot, { doorplate: next }),
      doorplate: next
    };
  }

  /** 留言簿统计：总数 / 我的条数 / 最新一条时间。 */
  function stats(plot, viewer) {
    const o = typeof viewer === 'string' ? { viewer: viewer } : (isObj(viewer) ? viewer : {});
    const all = rows(plot, { viewer: o.viewer });
    return {
      total: all.length,
      mine: all.filter(function (e) { return e.mine; }).length,
      lastAt: all.length ? all[0].at : null,
      last: all.length ? Object.assign({}, all[0]) : null
    };
  }

  function label(plot) {
    const plate = plateOf(plot);
    return plate.no ? '门牌 ' + plate.no : '未挂牌';
  }

  function format(plot) {
    const s = stats(plot);
    return label(plot) + ' · 留言 ' + s.total;
  }

  /**
   * 自检：G101 簿形状 / G102 条目 / G103 重 id / G104 超上限。
   * 没有 doorplate 或没有 book 不算错（保留 M11 旧地块零迁移）。
   */
  function validate(plot) {
    const issues = [];
    const p = isObj(plot) ? plot : {};
    const d = p.doorplate;
    if (isObj(d) && d.book !== undefined) {
      if (!Array.isArray(d.book)) {
        issues.push({ code: 'G101', level: 'error', msg: '留言簿必须是数组' });
      } else {
        if (d.book.length > MAX_BOOK)
          issues.push({ code: 'G104', level: 'error', msg: '留言簿最多 ' + MAX_BOOK + ' 条' });
        const ids = new Set();
        d.book.forEach(function (e, i) {
          if (!isObj(e)) {
            issues.push({ code: 'G102', level: 'error', msg: '留言 ' + (i + 1) + ' 必须是对象' });
            return;
          }
          if (typeof e.id !== 'string' || !ID_RE.test(e.id.trim()))
            issues.push({ code: 'G102', level: 'error', msg: '留言 ' + (i + 1) + ' 的 id 应形如 m-0001' });
          if (typeof e.author !== 'string' || !e.author.trim() || e.author.trim().length > MAX_AUTHOR)
            issues.push({ code: 'G102', level: 'error', msg: '留言 ' + (i + 1) + ' 的作者必须是 1..' + MAX_AUTHOR + ' 字' });
          if (!isCount(e.at))
            issues.push({ code: 'G102', level: 'error', msg: '留言 ' + (i + 1) + ' 的时间必须是 ≥0 的整数' });
          if (typeof e.text !== 'string' || !e.text.trim() || e.text.trim().length > MAX_TEXT)
            issues.push({ code: 'G102', level: 'error', msg: '留言 ' + (i + 1) + ' 的正文必须是 1..' + MAX_TEXT + ' 字' });
          if (typeof e.id === 'string') {
            const id = e.id.trim();
            if (ids.has(id))
              issues.push({ code: 'G103', level: 'error', msg: '留言 id 重复：' + id });
            ids.add(id);
          }
        });
      }
    }
    return { ok: !issues.some(function (x) { return x.level === 'error'; }), issues: issues };
  }

  return {
    VERSION: VERSION,
    MAX_BOOK: MAX_BOOK,
    MAX_TEXT: MAX_TEXT,
    MAX_AUTHOR: MAX_AUTHOR,
    ID_RE: ID_RE,
    plateOf: plateOf,
    normalizeBook: normalizeBook,
    nextId: nextId,
    rows: rows,
    canDelete: canDelete,
    leave: leave,
    remove: remove,
    stats: stats,
    label: label,
    format: format,
    validate: validate
  };
});
