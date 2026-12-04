/* plot-timeline.js — M13 年轮回看（纯数据；浏览器 / Node 同源）
 *
 * 年轮（plot.history）只是流水；回看要把流水变成「时间线」与「前任痕迹」。
 *  - 时间线：按天分组，再按 30 分钟静默窗切成会话（一次连续施工 = 一段）；
 *  - 前任痕迹：别人的施工动作在本地块上留一枚印记，位置由文本哈希确定性算出，
 *    同一份年轮每次打开都落在同一处，无需写进地块 JSON。
 *
 * 约定：
 *  - 只读：不改输入数组 / 对象，不碰 DOM、不读文件；
 *  - 宽容：坏条目跳过、未知动作丢弃、时间倒挂按出现顺序稳定排序；
 *  - 确定性：痕迹位置只依赖 author/action/at，与机器、时区、调用次序无关；
 *  - 上限：痕迹最多 TRACE_MAX 枚，时间线按调用方 limit 截断。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotTimeline = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const KEY = 'history';
  const MAX_ENTRIES = 200;
  const MAX_AUTHOR = 32;
  const MAX_NOTE = 120;

  // 与 plot.schema.json 的 history.items.action 枚举保持一致
  const ACTIONS = ['create', 'place', 'remove', 'move', 'edit', 'submit', 'publish', 'import', 'clear'];
  const LABELS = {
    create: '创建',
    place: '放置',
    remove: '移除',
    move: '移动',
    edit: '修改',
    submit: '提交',
    publish: '入世',
    import: '导入',
    clear: '清空'
  };
  // 只有「动手」类动作留痕；提交 / 入世 / 清空是行政动作，不在地面上画印记
  const TRACE_ACTIONS = ['create', 'place', 'move', 'remove', 'edit'];

  const SESSION_MS = 30 * 60 * 1000;   // 静默 30 分钟 → 新会话
  const TRACE_MAX = 12;
  const TRACE_GRID = 32;
  const TRACE_INSET = 2;               // 留出地块边缘
  const TONES = ['#4fe3dc', '#efcf3f', '#b58cff', '#78d16a'];

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isAt(v) {
    return typeof v === 'number' && isFinite(v) && v >= 0;
  }

  function pad2(n) {
    return n < 10 ? '0' + n : String(n);
  }

  function authorName(v) {
    if (typeof v === 'string') return v.trim().slice(0, MAX_AUTHOR);
    if (isObj(v) && typeof v.name === 'string') return v.name.trim().slice(0, MAX_AUTHOR);
    return '';
  }

  function label(action) {
    return LABELS[action] || String(action || '—');
  }

  function isTraceAction(action) {
    return TRACE_ACTIONS.indexOf(action) >= 0;
  }

  /**
   * 净化一条年轮；返回 null 表示丢弃。
   * 字段与 plot.schema.json 的 history.items 对齐（author/at/action 必填，op/note 可选）。
   */
  function normalizeEntry(raw) {
    if (!isObj(raw)) return null;
    const author = authorName(raw.author);
    if (!author) return null;
    const action = typeof raw.action === 'string' ? raw.action.trim() : '';
    if (ACTIONS.indexOf(action) < 0) return null;
    if (!isAt(raw.at)) return null;
    const entry = { author: author, at: Math.round(raw.at), action: action };
    if (typeof raw.op === 'string' && raw.op.trim()) entry.op = raw.op.trim().slice(0, 64);
    if (typeof raw.note === 'string' && raw.note.trim()) entry.note = raw.note.trim().slice(0, MAX_NOTE);
    return entry;
  }

  /** 年轮来源：地块对象取 .history，数组直接用；坏数据 → 空数组。输入零改写。 */
  function from(source) {
    let raw = [];
    if (Array.isArray(source)) raw = source;
    else if (isObj(source)) raw = Array.isArray(source[KEY]) ? source[KEY] : [];
    const out = [];
    for (let i = 0; i < raw.length; i++) {
      const e = normalizeEntry(raw[i]);
      if (!e) continue;
      out.push({ entry: e, i: i });
    }
    // 稳定按时间升序；同一毫秒按原始次序（不依赖 Array.prototype.sort 稳定性）
    out.sort(function (a, b) {
      if (a.entry.at !== b.entry.at) return a.entry.at - b.entry.at;
      return a.i - b.i;
    });
    const list = out.map(function (x) { return x.entry; });
    return list.length > MAX_ENTRIES ? list.slice(list.length - MAX_ENTRIES) : list;
  }

  /** 本地日键 YYYY-MM-DD。 */
  function dayKey(at) {
    const d = new Date(Math.round(at));
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }

  /** 本地时钟 HH:mm。 */
  function clock(at) {
    const d = new Date(Math.round(at));
    return pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  const WEEK = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

  /** 可读日标签，如「12-02 周三」。 */
  function dayLabel(at) {
    const d = new Date(Math.round(at));
    return pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) + ' ' + WEEK[d.getDay()];
  }

  /**
   * 会话切分：相邻两笔间隔 > gapMs（默认 30 分钟）即新会话。
   * 返回 [{ index, start, end, span, count, entries }]，index 从 1 起按时间升序。
   */
  function sessions(list, opts) {
    const o = isObj(opts) ? opts : {};
    const gap = isAt(o.gapMs) && o.gapMs > 0 ? o.gapMs : SESSION_MS;
    const rows = Array.isArray(list) ? list : from(list);
    const out = [];
    let cur = null;
    for (const e of rows) {
      if (!cur || e.at - cur.end > gap) {
        cur = {
          index: out.length + 1,
          start: e.at,
          end: e.at,
          span: 0,
          count: 0,
          entries: []
        };
        out.push(cur);
      }
      cur.end = e.at;
      cur.count++;
      cur.entries.push(e);
    }
    for (const s of out) s.span = s.end - s.start;
    return out;
  }

  /**
   * 时间线行（时间升序）：{ at, author, action, label, note, day, clock, session }。
   * opts = { gapMs }
   */
  function timeline(source, opts) {
    const list = from(source);
    const groups = sessions(list, opts);
    const rows = [];
    for (const g of groups) {
      for (const e of g.entries) {
        const row = {
          at: e.at,
          author: e.author,
          action: e.action,
          label: label(e.action),
          day: dayKey(e.at),
          clock: clock(e.at),
          session: g.index
        };
        if (e.note) row.note = e.note;
        if (e.op) row.op = e.op;
        rows.push(row);
      }
    }
    return rows;
  }

  /**
   * 按天分组（新 → 旧），每天内按会话（新 → 旧），会话内按时间（新 → 旧）。
   * opts = { gapMs, maxDays, maxRows }
   */
  function days(source, opts) {
    const o = isObj(opts) ? opts : {};
    const rows = timeline(source, o);
    const byDay = new Map();
    for (const r of rows) {
      if (!byDay.has(r.day)) byDay.set(r.day, []);
      byDay.get(r.day).push(r);
    }
    const keys = Array.from(byDay.keys()).sort().reverse();
    const maxDays = isAt(o.maxDays) && o.maxDays > 0 ? Math.floor(o.maxDays) : keys.length;
    const maxRows = isAt(o.maxRows) && o.maxRows > 0 ? Math.floor(o.maxRows) : 0;
    const out = [];
    for (const key of keys.slice(0, maxDays)) {
      const dayRows = byDay.get(key).slice().reverse();      // 新 → 旧
      const groups = sessions(dayRows.slice().reverse(), o).reverse();  // 会话新 → 旧
      const day = {
        key: key,
        label: dayLabel(dayRows[dayRows.length - 1].at),
        count: dayRows.length,
        start: dayRows[dayRows.length - 1].at,
        end: dayRows[0].at,
        sessions: groups.map(function (g) {
          let list = g.entries.slice().reverse();             // 会话内新 → 旧
          if (maxRows > 0) list = list.slice(0, maxRows);
          return {
            index: g.index,
            start: g.start,
            end: g.end,
            span: g.span,
            count: g.count,
            label: clock(g.start) + '–' + clock(g.end),
            rows: list
          };
        })
      };
      out.push(day);
    }
    return out;
  }

  /** 稳定 32 位哈希（FNV-1a），只用于摆位，不做安全用途。 */
  function hash32(str) {
    let h = 0x811c9dc5;
    const s = String(str);
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0;
    }
    return h >>> 0;
  }

  function clampGrid(grid) {
    if (!isAt(grid)) return TRACE_GRID;
    const g = Math.floor(grid);
    return g >= 8 && g <= 256 ? g : TRACE_GRID;
  }

  /**
   * 前任痕迹：别人做过的「动手」动作，各自留一枚印记。
   * opts = { me, grid, max, now, includeMe }
   * 返回 { count, grid, traces: [{ id, author, action, label, at, x, z, age, fresh, tone }] }
   *  - 按时间新 → 旧排序，最多 max（默认 12，上限 24）枚；
   *  - 位置 = hash(author|action|at) 投影到 grid 内，冲突时 +1 格线性探位；
   *  - age 相对 now（缺省取最新一笔时间），fresh = 24 小时内。
   */
  function traces(source, opts) {
    const o = isObj(opts) ? opts : {};
    const list = from(source);
    const me = authorName(o.me);
    const includeMe = !!o.includeMe;
    const grid = clampGrid(o.grid);
    const span = grid - TRACE_INSET * 2 - 1;
    const max = isAt(o.max) && o.max > 0 ? Math.min(24, Math.floor(o.max)) : TRACE_MAX;

    const cand = [];
    for (const e of list) {
      if (!isTraceAction(e.action)) continue;
      if (!includeMe && me && e.author === me) continue;
      cand.push(e);
    }
    cand.sort(function (a, b) {
      if (a.at !== b.at) return b.at - a.at;
      return a.author < b.author ? -1 : a.author > b.author ? 1 : 0;
    });

    const now = isAt(o.now) ? Math.round(o.now)
      : (list.length ? list[list.length - 1].at : 0);
    const used = new Set();
    const slots = span * span;
    const out = [];
    for (const e of cand) {
      if (out.length >= max) break;
      const seed = e.author + '|' + e.action + '|' + e.at + '|' + (e.op || '') + '|' + (e.note || '');
      const h = hash32(seed);
      let slot = h % slots;
      let guard = 0;
      while (used.has(slot) && guard < slots) {
        slot = (slot + 1) % slots;
        guard++;
      }
      used.add(slot);
      const x = TRACE_INSET + (slot % span);
      const z = TRACE_INSET + Math.floor(slot / span);
      const age = Math.max(0, now - e.at);
      out.push({
        id: 't-' + String(out.length + 1).padStart(4, '0'),
        author: e.author,
        action: e.action,
        label: label(e.action),
        at: e.at,
        x: x,
        z: z,
        age: age,
        fresh: age <= 24 * 60 * 60 * 1000,
        tone: TONES[hash32(e.author) % TONES.length]
      });
    }
    return { count: out.length, grid: grid, traces: out };
  }

  /** 痕迹摘要：{ count, authors, latest, fresh }。 */
  function traceSummary(result) {
    const list = result && Array.isArray(result.traces) ? result.traces : Array.isArray(result) ? result : [];
    const authors = [];
    let latest = null;
    let fresh = 0;
    for (const t of list) {
      if (authors.indexOf(t.author) < 0) authors.push(t.author);
      if (latest === null || t.at > latest) latest = t.at;
      if (t.fresh) fresh++;
    }
    return { count: list.length, authors: authors, latest: latest, fresh: fresh };
  }

  /** 毫秒 → 人话：不到 1 分钟 / 12 分钟 / 4 小时 / 3 天。 */
  function formatSpan(ms) {
    if (!isAt(ms)) return '—';
    const min = Math.floor(ms / 60000);
    if (min < 1) return '不到 1 分钟';
    if (min < 60) return min + ' 分钟';
    const hours = Math.floor(min / 60);
    if (hours < 24) {
      const rest = min % 60;
      return hours + ' 小时' + (rest ? ' ' + rest + ' 分钟' : '');
    }
    const d = Math.floor(hours / 24);
    const rh = hours % 24;
    return d + ' 天' + (rh ? ' ' + rh + ' 小时' : '');
  }

  /** 一行回看文案，如「放置」张三 · 12-02 13:05 · 街角树。 */
  function format(entry) {
    if (!isObj(entry)) return '';
    const at = isAt(entry.at) ? entry.at : null;
    let s = '「' + label(entry.action) + '」' + (entry.author || '匿名');
    if (at !== null) s += ' · ' + dayLabel(at) + ' ' + clock(at);
    if (entry.note) s += ' · ' + entry.note;
    return s;
  }

  /** 摘要：{ total, first, last, span, authors, sessions }。 */
  function stats(source, opts) {
    const list = from(source);
    const authors = [];
    for (const e of list) if (authors.indexOf(e.author) < 0) authors.push(e.author);
    const first = list.length ? list[0].at : 0;
    const last = list.length ? list[list.length - 1].at : 0;
    return {
      total: list.length,
      first: first,
      last: last,
      span: list.length ? last - first : 0,
      authors: authors,
      sessions: sessions(list, opts).length
    };
  }

  return {
    VERSION: VERSION,
    KEY: KEY,
    MAX_ENTRIES: MAX_ENTRIES,
    MAX_AUTHOR: MAX_AUTHOR,
    MAX_NOTE: MAX_NOTE,
    SESSION_MS: SESSION_MS,
    TRACE_MAX: TRACE_MAX,
    TRACE_GRID: TRACE_GRID,
    TRACE_INSET: TRACE_INSET,
    TONES: TONES,
    ACTIONS: ACTIONS,
    LABELS: LABELS,
    TRACE_ACTIONS: TRACE_ACTIONS,
    label: label,
    isTraceAction: isTraceAction,
    normalizeEntry: normalizeEntry,
    from: from,
    dayKey: dayKey,
    dayLabel: dayLabel,
    clock: clock,
    sessions: sessions,
    timeline: timeline,
    days: days,
    hash32: hash32,
    traces: traces,
    traceSummary: traceSummary,
    formatSpan: formatSpan,
    format: format,
    stats: stats
  };
});
