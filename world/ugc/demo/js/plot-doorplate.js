/* plot-doorplate.js — M11 门牌与访客（纯数据；浏览器 / Node 同源）
 *
 * 门牌 = 一块地对外的“门面”：门牌号、作者、访客计数、留言簿、点赞。
 * 纯逻辑，不碰 DOM；写操作一律返回新对象，输入零改写。
 *
 * 约定：
 *  - 门牌挂在 plot.doorplate（可选字段），旧存档没有该字段时按“未挂牌”读取；
 *  - 门牌号缺省取地块号 p-XXXX 的后四位；显式门牌号 1..12 位字母/数字/短横线；
 *  - 访客计数只增不减，坏数据（负数 / 小数 / 字符串）读成 0；
 *  - 留言簿 append-only、上限 MAX_BOOK 条，超出只裁最旧；
 *  - 同一作者 + 同一句正文默认去重（DUP），force 可显式重复；
 *  - 留言 id 形如 m-0001，按簿内最大序号递增，跨机对账可比。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotDoorplate = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const KEY = 'doorplate';
  const MAX_BOOK = 50;      // 与 plot.schema.json 的 doorplate.book.maxItems 一致
  const MAX_NO = 12;        // 门牌号长度上限
  const MAX_TEXT = 120;     // 留言正文长度上限
  const MAX_AUTHOR = 24;    // 访客名长度上限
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

  /** 地块号 p-XXXX → 四位门牌号；不是合法地块号则返回空串。 */
  function plateNo(id) {
    if (typeof id !== 'string') return '';
    const m = /^[a-z0-9-]+\/p-([0-9]{4})$/.exec(id.trim());
    return m ? m[1] : '';
  }

  function validNo(no) {
    return typeof no === 'string' && NO_RE.test(no);
  }

  function authorOf(plot) {
    const a = plot && plot.author;
    if (typeof a === 'string') return trimTo(a, MAX_AUTHOR);
    if (isObj(a) && typeof a.name === 'string') return trimTo(a.name, MAX_AUTHOR);
    return '';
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

  /** 留言簿净化：坏条目跳过、同 id 先到先得、只留最近 MAX_BOOK 条。 */
  function normalizeBook(raw) {
    const out = [];
    const seen = new Set();
    if (!Array.isArray(raw)) return out;
    for (const e of raw) {
      if (!isObj(e)) continue;
      const id = typeof e.id === 'string' ? e.id.trim() : '';
      const author = trimTo(e.author, MAX_AUTHOR);
      const text = trimTo(e.text, MAX_TEXT);
      const at = isCount(e.at) ? e.at : 0;
      if (!ID_RE.test(id) || !author || !text) continue;
      if (seen.has(id)) continue;
      seen.add(id);
      out.push({ id: id, author: author, at: at, text: text });
    }
    return out.slice(-MAX_BOOK);
  }

  /** 门牌规范化（读侧宽容）：raw 可以是任意旧数据，返回 { no, visits, likes, book }。 */
  function normalize(raw, opts) {
    const o = isObj(opts) ? opts : {};
    const d = isObj(raw) ? raw : {};
    const fallback = plateNo(o.plotId || o.id || '');
    const wanted = typeof d.no === 'string' ? d.no.trim() : '';
    return {
      no: validNo(wanted) ? wanted : fallback,
      visits: isCount(d.visits) ? d.visits : 0,
      likes: isCount(d.likes) ? d.likes : 0,
      book: normalizeBook(d.book)
    };
  }

  /** 展示模型：号 / 标签 / 作者 / 访客 / 点赞 / 留言数 / 最新一条。 */
  function plate(plot) {
    const p = isObj(plot) ? plot : {};
    const dp = normalize(p.doorplate, { plotId: p.id });
    const last = dp.book.length ? dp.book[dp.book.length - 1] : null;
    return {
      no: dp.no,
      label: dp.no ? '门牌 ' + dp.no : '未挂牌',
      author: authorOf(p) || '匿名',
      visits: dp.visits,
      likes: dp.likes,
      messages: dp.book.length,
      last: last ? Object.assign({}, last) : null,
      book: dp.book.map(function (e) { return Object.assign({}, e); })
    };
  }

  function summary(plot) {
    const info = plate(plot);
    return {
      no: info.no,
      label: info.label,
      author: info.author,
      visits: info.visits,
      likes: info.likes,
      messages: info.messages,
      lastAt: info.last ? info.last.at : null
    };
  }

  function format(plot) {
    const info = plate(plot);
    return info.label + ' · 作者 ' + info.author
      + ' · 访客 ' + info.visits + ' · 赞 ' + info.likes + ' · 留言 ' + info.messages;
  }

  /**
   * 挂牌 / 改号：no 缺省时取地块号，显式 no 必须合法。
   * 返回 { ok, code, plot?, doorplate? }，code：STAMPED / UNCHANGED / E_NO / E_PLOT
   */
  function stamp(plot, opts) {
    if (!isObj(plot)) return { ok: false, code: 'E_PLOT' };
    const o = isObj(opts) ? opts : {};
    const dp = normalize(plot.doorplate, { plotId: plot.id });
    const wanted = o.no === undefined || o.no === null ? '' : String(o.no).trim();
    let no = '';
    if (!wanted) no = dp.no || plateNo(plot.id);
    else if (validNo(wanted)) no = wanted;
    else return { ok: false, code: 'E_NO' };
    if (!no) return { ok: false, code: 'E_NO' };

    const had = isObj(plot.doorplate) && typeof plot.doorplate.no === 'string'
      && plot.doorplate.no.trim() === no;
    const next = { no: no, visits: dp.visits, likes: dp.likes, book: dp.book };
    return {
      ok: true,
      code: had ? 'UNCHANGED' : 'STAMPED',
      plot: Object.assign({}, plot, { doorplate: next }),
      doorplate: next
    };
  }

  /**
   * 到访：计数 +1。返回 { ok, code, plot?, doorplate?, visits? }，
   * code：FIRST（第一次来）/ RETURN（回访）/ E_PLOT
   */
  function visit(plot) {
    if (!isObj(plot)) return { ok: false, code: 'E_PLOT' };
    const dp = normalize(plot.doorplate, { plotId: plot.id });
    const visits = dp.visits + 1;
    const next = { no: dp.no, visits: visits, likes: dp.likes, book: dp.book };
    return {
      ok: true,
      code: dp.visits === 0 ? 'FIRST' : 'RETURN',
      visits: visits,
      plot: Object.assign({}, plot, { doorplate: next }),
      doorplate: next
    };
  }

  /**
   * 留言：msg = { author?, text, at? }，opts = { author?, now?, force? }。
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

    const dp = normalize(plot.doorplate, { plotId: plot.id });
    const force = !!(o.force || m.force);
    if (!force && dp.book.some(function (e) { return e.author === author && e.text === text; }))
      return { ok: false, code: 'DUP' };

    const at = isCount(m.at) ? m.at : isCount(o.now) ? o.now : Math.round(Date.now());
    const entry = { id: nextId(dp.book), author: author, at: at, text: text };
    const book = dp.book.concat([entry]);
    let code = 'ADDED';
    if (book.length > MAX_BOOK) {
      book.splice(0, book.length - MAX_BOOK);
      code = 'ADDED_TRIMMED';
    }
    const next = { no: dp.no, visits: dp.visits, likes: dp.likes, book: book };
    return {
      ok: true,
      code: code,
      entry: Object.assign({}, entry),
      plot: Object.assign({}, plot, { doorplate: next }),
      doorplate: next
    };
  }

  /** 读取：新→旧；同时间按 id 倒序；limit 只取前 N 条。 */
  function read(plot, opts) {
    const o = isObj(opts) ? opts : {};
    const dp = normalize(plot && plot.doorplate, { plotId: plot && plot.id });
    const list = dp.book.slice().sort(function (a, b) {
      if (a.at !== b.at) return b.at - a.at;
      if (a.id === b.id) return 0;
      return a.id < b.id ? 1 : -1;
    });
    const limit = isCount(o.limit) && o.limit > 0 ? o.limit : list.length;
    return list.slice(0, limit).map(function (e) { return Object.assign({}, e); });
  }

  /**
   * 自检：D101 牌号 / D102 计数 / D107 点赞 / D103 簿形状与上限 / D104 条目 / D105 重 id / D106 牌号漂移（warn）。
   * 返回 { ok, issues: [{ code, level, msg }] }；没有 doorplate 不算错。
   */
  function validate(plot) {
    const issues = [];
    const p = isObj(plot) ? plot : {};
    const d = p.doorplate;
    if (d !== undefined && d !== null) {
      if (!isObj(d)) {
        issues.push({ code: 'D103', level: 'error', msg: 'doorplate 必须是对象' });
      } else {
        if (d.no !== undefined && !(typeof d.no === 'string' && validNo(d.no.trim())))
          issues.push({ code: 'D101', level: 'error', msg: '门牌号必须是 1..' + MAX_NO + ' 位字母/数字/短横线' });
        if (d.visits !== undefined && !isCount(d.visits))
          issues.push({ code: 'D102', level: 'error', msg: '访客计数必须是 ≥0 的整数' });
        if (d.likes !== undefined && !isCount(d.likes))
          issues.push({ code: 'D107', level: 'error', msg: '点赞数必须是 ≥0 的整数' });
        if (d.book !== undefined) {
          if (!Array.isArray(d.book)) {
            issues.push({ code: 'D103', level: 'error', msg: '留言簿必须是数组' });
          } else {
            if (d.book.length > MAX_BOOK)
              issues.push({ code: 'D103', level: 'error', msg: '留言簿最多 ' + MAX_BOOK + ' 条' });
            const ids = new Set();
            d.book.forEach(function (e, i) {
              const at = 'book[' + i + ']';
              if (!isObj(e)) {
                issues.push({ code: 'D104', level: 'error', msg: '留言 ' + (i + 1) + ' 必须是对象' });
                return;
              }
              if (typeof e.id !== 'string' || !ID_RE.test(e.id.trim()))
                issues.push({ code: 'D104', level: 'error', msg: '留言 ' + (i + 1) + ' 的 id 应形如 m-0001' });
              if (typeof e.author !== 'string' || !e.author.trim() || e.author.trim().length > MAX_AUTHOR)
                issues.push({ code: 'D104', level: 'error', msg: '留言 ' + (i + 1) + ' 的作者必须是 1..' + MAX_AUTHOR + ' 字' });
              if (!isCount(e.at))
                issues.push({ code: 'D104', level: 'error', msg: '留言 ' + (i + 1) + ' 的时间必须是 ≥0 的整数' });
              if (typeof e.text !== 'string' || !e.text.trim() || e.text.trim().length > MAX_TEXT)
                issues.push({ code: 'D104', level: 'error', msg: '留言 ' + (i + 1) + ' 的正文必须是 1..' + MAX_TEXT + ' 字' });
              if (typeof e.id === 'string') {
                const id = e.id.trim();
                if (ids.has(id))
                  issues.push({ code: 'D105', level: 'error', msg: '留言 id 重复：' + id + '（' + at + '）' });
                ids.add(id);
              }
            });
          }
        }
      }
    }

    const no = isObj(d) && typeof d.no === 'string' ? d.no.trim() : '';
    const fallback = plateNo(p.id);
    if (no && fallback && no !== fallback)
      issues.push({ code: 'D106', level: 'warn', msg: '门牌号 ' + no + ' 与地块号 ' + fallback + ' 不一致' });

    return { ok: !issues.some(function (x) { return x.level === 'error'; }), issues: issues };
  }

  return {
    VERSION: VERSION,
    KEY: KEY,
    MAX_BOOK: MAX_BOOK,
    MAX_NO: MAX_NO,
    MAX_TEXT: MAX_TEXT,
    MAX_AUTHOR: MAX_AUTHOR,
    NO_RE: NO_RE,
    plateNo: plateNo,
    validNo: validNo,
    normalize: normalize,
    plate: plate,
    summary: summary,
    format: format,
    nextId: nextId,
    stamp: stamp,
    visit: visit,
    leave: leave,
    read: read,
    validate: validate
  };
});
