/* plot-visitor.js — M14 门牌页（访客视角，纯数据；浏览器 / Node 同源）
 *
 * 访客打开一块地时看到的一页：作者 / 年轮 / 留言簿 / 点赞。
 * 本层只做读取与派生，不碰 DOM、不读文件，也不改写输入地块。
 *
 * 约定：
 *  - 年轮读 plot.history（M8-1），坏条目跳过，按时间新→旧；同时间按写入顺序倒序；
 *  - 留言簿读 plot.doorplate.book（M11），坏条目跳过，新→旧；
 *  - 点赞读 plot.doorplate.likes（M14 可选字段，旧存档缺省 0）；
 *  - like() 只增不减，返回新对象；作者 / 访客数 / 留言簿原样保留；
 *  - owner 由 viewer 与作者名是否一致判断；不传 viewer 一律按访客视角。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotVisitor = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const MAX_BOOK = 50;
  const MAX_RING = 200;
  const MAX_AUTHOR = 24;
  const MAX_TEXT = 120;
  const MAX_RING_AUTHOR = 32;
  const MAX_NOTE = 120;
  const MAX_OP = 64;
  const NO_RE = /^[A-Za-z0-9-]{1,12}$/;
  const ID_RE = /^m-[0-9]{4,}$/;

  const ACTION_LABELS = {
    create: '创建',
    place: '放置',
    remove: '移除',
    move: '移动',
    edit: '编辑',
    submit: '提交',
    publish: '发布',
    import: '导入',
    clear: '清空'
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

  /** 年轮净化：坏条目跳过，带上原始顺序以便同时间稳定倒序。 */
  function historyOf(plot) {
    const raw = Array.isArray(plot && plot.history) ? plot.history : [];
    const out = [];
    const seen = new Set();
    raw.forEach(function (e, i) {
      if (!isObj(e)) return;
      const author = trimTo(e.author, MAX_RING_AUTHOR);
      const action = trimTo(e.action, 32);
      if (!author || !action || !isCount(e.at)) return;
      if (e.op !== undefined && e.op !== null) {
        const op = trimTo(e.op, MAX_OP);
        if (op) {
          if (seen.has(op)) return;
          seen.add(op);
        }
      }
      const row = { author: author, at: e.at, action: action, index: i };
      if (typeof e.note === 'string' && e.note.trim()) row.note = trimTo(e.note, MAX_NOTE);
      if (typeof e.op === 'string' && e.op.trim()) row.op = trimTo(e.op, MAX_OP);
      out.push(row);
    });
    out.sort(function (a, b) {
      if (a.at !== b.at) return b.at - a.at;
      return b.index - a.index;
    });
    return out.slice(0, MAX_RING).map(function (e) {
      const row = { author: e.author, at: e.at, action: e.action };
      if (e.op) row.op = e.op;
      if (e.note) row.note = e.note;
      return row;
    });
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

  function limitOf(v, fallback, max) {
    if (!isCount(v)) return fallback;
    return Math.min(v, max);
  }

  /**
   * 访客页模型。
   * opts: { viewer?, ringLimit?, bookLimit? }
   * 返回 { id, no, label, author, visits, likes, messages, ringTotal, bookTotal,
   *        ring, book, lastRingAt, lastMessageAt, viewer, owner, mode, empty }
   */
  function view(plot, opts) {
    const p = isObj(plot) ? plot : {};
    const o = isObj(opts) ? opts : {};
    const plate = plateOf(p);
    const author = authorOf(p) || '匿名';
    const viewer = typeof o.viewer === 'string' ? trimTo(o.viewer, MAX_AUTHOR) : '';
    const owner = !!viewer && author !== '匿名' && viewer === author;

    const ringAll = historyOf(p);
    const bookAll = plate.book.slice().sort(function (a, b) {
      if (a.at !== b.at) return b.at - a.at;
      if (a.id === b.id) return 0;
      return a.id < b.id ? 1 : -1;
    });
    const ring = ringAll.slice(0, limitOf(o.ringLimit, 6, MAX_RING)).map(function (e) {
      return Object.assign({}, e, { label: label(e.action) });
    });
    const book = bookAll.slice(0, limitOf(o.bookLimit, 10, MAX_BOOK)).map(function (e) {
      return Object.assign({}, e);
    });

    return {
      id: typeof p.id === 'string' ? p.id : '',
      no: plate.no,
      label: plate.no ? '门牌 ' + plate.no : '未挂牌',
      author: author,
      visits: plate.visits,
      likes: plate.likes,
      messages: bookAll.length,
      ringTotal: ringAll.length,
      bookTotal: bookAll.length,
      ring: ring,
      book: book,
      lastRingAt: ringAll.length ? ringAll[0].at : null,
      lastMessageAt: bookAll.length ? bookAll[0].at : null,
      viewer: viewer,
      owner: owner,
      mode: owner ? 'owner' : 'visitor',
      empty: {
        ring: ringAll.length === 0,
        book: bookAll.length === 0,
        likes: plate.likes === 0
      }
    };
  }

  /**
   * 点赞：只增；opts.amount 必须是 ≥1 的整数（缺省 1）。
   * 返回 { ok, code, likes, plot?, doorplate? }，code：LIKED / E_AMOUNT / E_PLOT。
   */
  function like(plot, opts) {
    if (!isObj(plot)) return { ok: false, code: 'E_PLOT' };
    const o = isObj(opts) ? opts : {};
    let amount = 1;
    if (o.amount !== undefined && o.amount !== null) {
      if (!isCount(o.amount) || o.amount < 1) return { ok: false, code: 'E_AMOUNT' };
      amount = o.amount;
    }
    const plate = plateOf(plot);
    const likes = plate.likes + amount;
    const next = {
      no: plate.no,
      visits: plate.visits,
      likes: likes,
      book: plate.book.map(function (e) { return Object.assign({}, e); })
    };
    return {
      ok: true,
      code: 'LIKED',
      likes: likes,
      plot: Object.assign({}, plot, { doorplate: next }),
      doorplate: next
    };
  }

  function likes(plot) {
    return plateOf(plot).likes;
  }

  function summary(plot) {
    const v = view(plot, { ringLimit: 0, bookLimit: 0 });
    return {
      id: v.id,
      no: v.no,
      label: v.label,
      author: v.author,
      visits: v.visits,
      likes: v.likes,
      messages: v.messages,
      ring: v.ringTotal,
      lastRingAt: v.lastRingAt,
      lastMessageAt: v.lastMessageAt
    };
  }

  function label(action) {
    return ACTION_LABELS[action] || (typeof action === 'string' && action ? action : '');
  }

  /** 一句话门牌页摘要；接受 view 模型或地块原对象。 */
  function format(input) {
    const v = input && typeof input.label === 'string' ? input : view(input);
    return v.label + ' · 作者 ' + v.author
      + ' · 访客 ' + v.visits + ' · 赞 ' + v.likes
      + ' · 留言 ' + v.messages + ' · 年轮 ' + v.ringTotal;
  }

  /** 自检：V101 点赞数必须是 ≥0 的整数（缺省不报错）。 */
  function validate(plot) {
    const issues = [];
    const d = isObj(plot) ? plot.doorplate : null;
    if (isObj(d) && d.likes !== undefined && !isCount(d.likes)) {
      issues.push({ code: 'V101', level: 'error', msg: '点赞数必须是 ≥0 的整数' });
    }
    return { ok: !issues.some(function (x) { return x.level === 'error'; }), issues: issues };
  }

  return {
    VERSION: VERSION,
    MAX_BOOK: MAX_BOOK,
    MAX_RING: MAX_RING,
    MAX_AUTHOR: MAX_AUTHOR,
    ACTION_LABELS: ACTION_LABELS,
    plateNo: plateNo,
    plateOf: plateOf,
    historyOf: historyOf,
    view: view,
    like: like,
    likes: likes,
    summary: summary,
    label: label,
    format: format,
    validate: validate
  };
});
