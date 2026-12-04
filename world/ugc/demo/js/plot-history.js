/* plot-history.js — M8-1 地块年轮（纯数据；浏览器 / Node 同源）
 *
 * 年轮 = 地块的 append-only 变更记录：谁（author）、何时（at）、做了什么（action）。
 * 不碰 DOM、不读文件；渲染层只消费 read / recent / latest / stats 的返回值。
 *
 * 约定：
 *  - append 永远返回新数组（输入零改写），只追加、不删改已有笔迹；
 *  - 同一 op 重放 = REPLAY，不重复落笔（幂等键由调用方给）；
 *  - at 是毫秒时间戳（整数），按落笔顺序单调不减，回拨的时间夹到上一笔；
 *  - 上限 MAX_ENTRIES（与 plot.schema.json 的 maxItems 一致），超出只裁最旧；
 *  - read 宽容净化：坏条目跳过、op 去重（先到先得）、倒序时间夹取、超上限裁最旧，
 *    读出即可原样写回并通过 S012。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotHistory = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const KEY = 'history';
  const MAX_ENTRIES = 200;
  const MAX_AUTHOR = 32;
  const MAX_NOTE = 120;
  const MAX_OP = 64;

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

  function isFiniteNumber(v) {
    return typeof v === 'number' && isFinite(v);
  }

  /** 作者字段：接受 "名字" 或 plot.author 对象 { id, name }，统一存 1..32 字字符串。 */
  function authorName(v) {
    let s = '';
    if (typeof v === 'string') s = v;
    else if (v && typeof v === 'object' && typeof v.name === 'string') s = v.name;
    return s.trim().slice(0, MAX_AUTHOR);
  }

  /**
   * 规范化一笔年轮。
   * opts = { now, requireAt }
   * 返回 { ok, code, entry? }，code：OK / E_ENTRY / E_AUTHOR / E_TIME / E_ACTION / E_OP / E_NOTE
   */
  function normalize(entry, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    if (!entry || typeof entry !== 'object' || Array.isArray(entry))
      return { ok: false, code: 'E_ENTRY' };

    const author = authorName(entry.author);
    if (!author) return { ok: false, code: 'E_AUTHOR' };

    const action = typeof entry.action === 'string' ? entry.action.trim() : '';
    if (ACTIONS.indexOf(action) < 0) return { ok: false, code: 'E_ACTION' };

    let at = entry.at;
    if (at === undefined || at === null) {
      if (o.requireAt) return { ok: false, code: 'E_TIME' };
      at = isFiniteNumber(o.now) ? o.now : Date.now();
    }
    if (!isFiniteNumber(at) || at < 0) return { ok: false, code: 'E_TIME' };
    at = Math.round(at);

    if (entry.op !== undefined && typeof entry.op !== 'string')
      return { ok: false, code: 'E_OP' };
    if (entry.note !== undefined && typeof entry.note !== 'string')
      return { ok: false, code: 'E_NOTE' };

    const out = { author: author, at: at, action: action };
    const op = typeof entry.op === 'string' ? entry.op.trim().slice(0, MAX_OP) : '';
    if (op) out.op = op;
    const note = typeof entry.note === 'string' ? entry.note.trim().slice(0, MAX_NOTE) : '';
    if (note) out.note = note;
    return { ok: true, code: 'OK', entry: out };
  }

  /**
   * 宽松读取：丢坏条目、op 去重（先到先得）、把倒退的时间夹到上一笔、只留最近 MAX_ENTRIES 笔。
   * 读出即可原样写回：结果恒满足 S012（单调不减 / op 不重复 / 不超上限）。
   */
  function sanitize(list) {
    if (!Array.isArray(list)) return [];
    const out = [];
    const seen = new Set();
    for (const e of list) {
      const n = normalize(e, { requireAt: true, now: 0 });
      if (!n.ok) continue;
      const entry = n.entry;
      if (entry.op) {
        if (seen.has(entry.op)) continue;
        seen.add(entry.op);
      }
      const last = out.length ? out[out.length - 1] : null;
      if (last && entry.at < last.at) entry.at = last.at;
      out.push(entry);
    }
    return out.length > MAX_ENTRIES ? out.slice(out.length - MAX_ENTRIES) : out;
  }

  /** 读取接口：地块 JSON → 合法年轮数组（跳坏条目、去重 op、夹取时间、裁到上限；不改输入）。 */
  function read(plot) {
    if (!plot || typeof plot !== 'object' || Array.isArray(plot)) return [];
    return sanitize(plot[KEY]);
  }

  function listOf(source) {
    if (Array.isArray(source)) return sanitize(source);
    return read(source);
  }

  /**
   * 追加一笔（纯函数）：输入数组零改写，返回新数组。
   * 返回 { ok, code, list, entry, duplicate?, clamped?, trimmed? }
   */
  function append(list, entry, opts) {
    const base = Array.isArray(list) ? list : [];
    const n = normalize(entry, opts);
    if (!n.ok) return { ok: false, code: n.code, list: base, entry: null };

    const e = n.entry;
    if (e.op) {
      for (const old of base) {
        if (old && old.op === e.op)
          return { ok: true, code: 'REPLAY', list: base, entry: old, duplicate: true };
      }
    }

    let clamped = false;
    const last = base.length ? base[base.length - 1] : null;
    if (last && isFiniteNumber(last.at) && e.at < last.at) {
      e.at = last.at;
      clamped = true;
    }

    const out = base.slice();
    out.push(e);
    let trimmed = 0;
    while (out.length > MAX_ENTRIES) {
      out.shift();
      trimmed++;
    }
    return {
      ok: true,
      code: trimmed ? 'TRIMMED' : 'OK',
      list: out,
      entry: e,
      clamped: clamped,
      trimmed: trimmed
    };
  }

  /** 写入地块（plot.history 就地更新）；非法地块零副作用。旧笔迹先过读取接口再落笔。 */
  function record(plot, entry, opts) {
    if (!plot || typeof plot !== 'object' || Array.isArray(plot))
      return { ok: false, code: 'E_PLOT', list: [], entry: null };
    const r = append(sanitize(plot[KEY]), entry, opts);
    if (r.ok && r.code !== 'REPLAY') plot[KEY] = r.list;
    return r;
  }

  /** 最近 n 笔，最新在前；n 缺省 5。 */
  function recent(source, n) {
    const list = listOf(source);
    const k = isFiniteNumber(n) && n > 0 ? Math.floor(n) : 5;
    return list.slice(Math.max(0, list.length - k)).reverse();
  }

  /** 最后一笔（可按 action 过滤）；找不到返回 null。 */
  function latest(source, action) {
    const list = listOf(source);
    for (let i = list.length - 1; i >= 0; i--) {
      if (!action || list[i].action === action) return list[i];
    }
    return null;
  }

  /** 读取过滤：{ action, author, op, since, until }。 */
  function filter(source, query) {
    const list = listOf(source);
    const q = query && typeof query === 'object' ? query : {};
    return list.filter(function (e) {
      if (q.action && e.action !== q.action) return false;
      if (q.author && e.author !== q.author) return false;
      if (q.op && e.op !== q.op) return false;
      if (q.since !== undefined && e.at < q.since) return false;
      if (q.until !== undefined && e.at > q.until) return false;
      return true;
    });
  }

  /** 摘要：{ total, first, last, span, actions, authors }。 */
  function stats(source) {
    const list = listOf(source);
    const actions = {};
    const authors = {};
    for (const e of list) {
      actions[e.action] = (actions[e.action] || 0) + 1;
      authors[e.author] = (authors[e.author] || 0) + 1;
    }
    const first = list.length ? list[0].at : 0;
    const last = list.length ? list[list.length - 1].at : 0;
    return {
      total: list.length,
      first: first,
      last: last,
      span: list.length ? last - first : 0,
      actions: actions,
      authors: authors
    };
  }

  function pad2(n) {
    return n < 10 ? '0' + n : String(n);
  }

  /** 时间戳 → "YYYY-MM-DD HH:mm"（本地时区）。 */
  function formatAt(at) {
    if (!isFiniteNumber(at) || at < 0) return '—';
    const d = new Date(Math.round(at));
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate())
      + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  /** 一笔 → 可读单行，如「放置」张三 · 2026-12-02 13:05 · 街角树。 */
  function format(entry) {
    if (!entry || typeof entry !== 'object' || Array.isArray(entry)) return '';
    const label = LABELS[entry.action] || String(entry.action || '—');
    let s = '「' + label + '」' + (entry.author || '匿名') + ' · ' + formatAt(entry.at);
    if (entry.note) s += ' · ' + entry.note;
    return s;
  }

  return {
    VERSION: VERSION,
    KEY: KEY,
    MAX_ENTRIES: MAX_ENTRIES,
    MAX_AUTHOR: MAX_AUTHOR,
    MAX_NOTE: MAX_NOTE,
    MAX_OP: MAX_OP,
    ACTIONS: ACTIONS,
    LABELS: LABELS,
    normalize: normalize,
    append: append,
    record: record,
    read: read,
    recent: recent,
    latest: latest,
    filter: filter,
    stats: stats,
    format: format,
    formatAt: formatAt
  };
});
