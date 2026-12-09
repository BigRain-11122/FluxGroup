/* plot-timeline-axis.js — M17 年轮时间线 UI（时间轴 + 前任痕迹可视化；浏览器 / Node 同源）
 *
 * M13 已经把年轮变成「时间线行」与「前任痕迹」；本层补的是「怎么摆」：
 *  - 时间轴：整段历史映射成一条 0–100% 的轴，每段会话一根轴带（left/width），
 *    再按天给刻度；轴带太窄时保底 MIN_BAR，末端轴带贴右不越界；
 *  - 点位：每一笔在轴上落一个点，供渲染层画点 / 悬停看人话；
 *  - 痕迹图层：把 M13 的痕迹坐标（x/z 格）映射成 0–100% 的平面位置，
 *    按动作给尺寸、按作者给配色，并出图例（谁留了几处、几处在 24h 内）；
 *  - 自检 T100..T103：结构、轴带越界、点位/痕迹越界、痕迹 id 重号。
 *
 * 约定：
 *  - 只读：不改输入数组 / 对象；不碰 DOM、不读文件、不写存储；
 *  - 确定性：同一份年轮每次算出同一组百分比与配色，与机器、时区无关（百分比只依赖时间差）；
 *  - 宽容：坏条目丢弃、坐标越界夹回图内、重号 id 自动加后缀；空输入给空轴不报错。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotTimelineAxis = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const KEY = 'history';
  const MAX_ENTRIES = 200;
  const MAX_AUTHOR = 32;
  const MAX_NOTE = 120;
  const MIN_BAR = 1.5;            // 轴带最小宽度（%），极短会话仍可点
  const MAX_TICKS = 8;            // 轴刻度上限
  const DEFAULT_GAP = 30 * 60 * 1000;
  const TRACE_GRID = 32;
  const TRACE_MAX_GRID = 256;
  const TRACE_R = 6;              // 痕迹基准半径（px）
  const FRESH_MS = 24 * 60 * 60 * 1000;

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
  // 痕迹尺寸权重：越"重"的动手动作点越大（0–1.2 倍基准半径）
  const TRACE_WEIGHT = { create: 1.2, place: 1, move: 0.9, remove: 0.8, edit: 0.7 };
  const TONES = ['#4fe3dc', '#efcf3f', '#b58cff', '#78d16a'];

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isAt(v) {
    return typeof v === 'number' && isFinite(v) && v >= 0;
  }

  function isNum(v) {
    return typeof v === 'number' && isFinite(v);
  }

  function round2(v) {
    return isNum(v) ? Math.round(v * 100) / 100 : 0;
  }

  function clampPct(v) {
    if (!isNum(v)) return 0;
    return v < 0 ? 0 : v > 100 ? 100 : v;
  }

  function pad2(n) {
    return n < 10 ? '0' + n : String(n);
  }

  function authorName(v) {
    if (typeof v === 'string') return v.trim().slice(0, MAX_AUTHOR);
    if (isObj(v) && typeof v.name === 'string') return v.name.trim().slice(0, MAX_AUTHOR);
    return '';
  }

  function labelOf(action) {
    return LABELS[action] || String(action || '—');
  }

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

  /** 年轮来源：数组 / 地块对象（.history）→ 升序条目（坏条目丢弃，最多 200 笔）。输入零改写。 */
  function listOf(source) {
    let raw = [];
    if (Array.isArray(source)) raw = source;
    else if (isObj(source) && Array.isArray(source[KEY])) raw = source[KEY];
    const keep = [];
    for (let i = 0; i < raw.length; i++) {
      const e = normalizeEntry(raw[i]);
      if (!e) continue;
      keep.push({ entry: e, i: i });
    }
    keep.sort(function (a, b) {
      if (a.entry.at !== b.entry.at) return a.entry.at - b.entry.at;
      return a.i - b.i;
    });
    const list = keep.map(function (x) { return x.entry; });
    return list.length > MAX_ENTRIES ? list.slice(list.length - MAX_ENTRIES) : list;
  }

  function dayKey(at) {
    const d = new Date(Math.round(at));
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }

  function clock(at) {
    const d = new Date(Math.round(at));
    return pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  const WEEK = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

  function dayLabel(at) {
    const d = new Date(Math.round(at));
    return pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) + ' ' + WEEK[d.getDay()];
  }

  function pct(at, start, span) {
    if (!isNum(at)) return 0;
    if (!(span > 0)) return 0;
    return clampPct((at - start) / span * 100);
  }

  /** 轴带落位：保底宽度 + 末端贴右，保证 0 ≤ left 且 left+width ≤ 100。 */
  function segment(leftPct, widthPct, span) {
    if (!(span > 0)) return { left: 0, width: 100 };
    let width = Math.min(100, Math.max(isNum(widthPct) ? widthPct : 0, MIN_BAR));
    let left = Math.min(isNum(leftPct) ? leftPct : 0, 100 - width);
    if (left < 0) left = 0;
    return { left: round2(left), width: round2(width) };
  }

  function sessionSplit(list, gapMs) {
    const gap = isAt(gapMs) && gapMs > 0 ? gapMs : DEFAULT_GAP;
    const out = [];
    let cur = null;
    for (const e of list) {
      if (!cur || e.at - cur.end > gap) {
        cur = { index: out.length + 1, start: e.at, end: e.at, count: 0, entries: [] };
        out.push(cur);
      }
      cur.end = e.at;
      cur.count++;
      cur.entries.push(e);
    }
    return out;
  }

  /**
   * 时间轴模型。
   * opts = { gapMs, maxDays }
   * 返回 { ok, code:'AXIS', start, end, span, total, gapMs, bars, days, ticks }
   */
  function axis(source, opts) {
    const o = isObj(opts) ? opts : {};
    const list = listOf(source);
    const start = list.length ? list[0].at : 0;
    const end = list.length ? list[list.length - 1].at : 0;
    const span = list.length ? end - start : 0;
    const groups = sessionSplit(list, o.gapMs);

    const bars = groups.map(function (g) {
      const seg = segment(pct(g.start, start, span), pct(g.end, start, span) - pct(g.start, start, span), span);
      const acts = [];
      for (const e of g.entries) if (acts.indexOf(e.action) < 0) acts.push(e.action);
      return {
        index: g.index,
        start: g.start,
        end: g.end,
        span: g.end - g.start,
        count: g.count,
        actions: acts,
        label: g.end > g.start ? clock(g.start) + '–' + clock(g.end) : clock(g.start),
        left: seg.left,
        width: seg.width,
        tone: TONES[hash32(g.entries[0].author) % TONES.length]
      };
    });

    // 按天聚合（只做刻度与日带，不改变会话切分）
    const dayOrder = [];
    const dayMap = new Map();
    for (const e of list) {
      const key = dayKey(e.at);
      if (!dayMap.has(key)) {
        const d = { key: key, label: dayLabel(e.at), first: e.at, last: e.at, count: 0 };
        dayMap.set(key, d);
        dayOrder.push(d);
      }
      const d = dayMap.get(key);
      d.last = e.at;
      d.count++;
    }
    const days = dayOrder.map(function (d) {
      const seg = segment(pct(d.first, start, span), pct(d.last, start, span) - pct(d.first, start, span), span);
      return {
        key: d.key,
        label: d.label,
        first: d.first,
        last: d.last,
        count: d.count,
        left: seg.left,
        width: seg.width
      };
    });

    let tickRows = dayOrder.map(function (d) {
      return { key: d.key, label: d.label, at: d.first, left: round2(pct(d.first, start, span)) };
    });
    if (tickRows.length > MAX_TICKS) {
      const picked = [];
      for (let i = 0; i < MAX_TICKS; i++) {
        const idx = Math.round(i * (tickRows.length - 1) / (MAX_TICKS - 1));
        if (!picked.length || picked[picked.length - 1].key !== tickRows[idx].key) picked.push(tickRows[idx]);
      }
      tickRows = picked;
    }

    return {
      ok: true,
      code: 'AXIS',
      start: start,
      end: end,
      span: span,
      total: list.length,
      gapMs: isAt(o.gapMs) && o.gapMs > 0 ? o.gapMs : DEFAULT_GAP,
      bars: bars,
      days: days,
      ticks: tickRows
    };
  }

  /**
   * 点位模型：每一笔在轴上的位置（0–100%）。单笔 / 跨度为零时落在正中 50%。
   * opts = { now }
   * 返回 { ok, code:'DOTS', start, end, span, count, dots:[{ at, left, author, action, label, tone, fresh, day, clock }] }
   */
  function dots(source, opts) {
    const o = isObj(opts) ? opts : {};
    const list = listOf(source);
    const start = list.length ? list[0].at : 0;
    const end = list.length ? list[list.length - 1].at : 0;
    const span = list.length ? end - start : 0;
    const now = isAt(o.now) ? Math.round(o.now) : end;
    const out = [];
    for (const e of list) {
      out.push({
        at: e.at,
        left: span > 0 ? round2(clampPct((e.at - start) / span * 100)) : 50,
        author: e.author,
        action: e.action,
        label: labelOf(e.action),
        tone: TONES[hash32(e.author) % TONES.length],
        fresh: now - e.at <= FRESH_MS,
        day: dayKey(e.at),
        clock: clock(e.at)
      });
    }
    return {
      ok: true,
      code: 'DOTS',
      start: start,
      end: end,
      span: span,
      count: out.length,
      dots: out
    };
  }

  function clampGrid(a, b) {
    const pick = isAt(a) ? a : isAt(b) ? b : TRACE_GRID;
    const g = Math.floor(pick);
    return g >= 8 && g <= TRACE_MAX_GRID ? g : TRACE_GRID;
  }

  /**
   * 前任痕迹图层：M13 的 { grid, traces:[{id,author,action,x,z,at,tone,fresh}] } 或裸数组。
   * opts = { me, now, grid }
   * 返回 { ok, code:'TRACE', grid, count, fresh, mine, items, legend }
   *  - items：left/top 为 0–100%（格坐标 / (grid-1)），size 按动作权重；
   *  - 坐标越界夹回图内，重号 id 自动加后缀，缺 id 自动补；
   *  - legend：按作者聚合，数量降序、同数量按作者名升序。
   */
  function traceLayer(input, opts) {
    const o = isObj(opts) ? opts : {};
    const src = isObj(input) && Array.isArray(input.traces) ? input.traces
      : Array.isArray(input) ? input : [];
    const grid = clampGrid(isObj(input) ? input.grid : null, o.grid);
    const denom = grid > 1 ? grid - 1 : 1;
    const me = authorName(o.me);
    const seen = new Set();
    const items = [];
    let fresh = 0;
    let mine = 0;

    for (let i = 0; i < src.length; i++) {
      const t = src[i];
      if (!isObj(t)) continue;
      const author = authorName(t.author) || '匿名';
      const x = Math.max(0, Math.min(denom, isNum(t.x) ? t.x : 0));
      const z = Math.max(0, Math.min(denom, isNum(t.z) ? t.z : 0));
      let id = typeof t.id === 'string' ? t.id.trim().slice(0, 40) : '';
      if (!id) id = 't-' + String(i + 1).padStart(4, '0');
      if (seen.has(id)) id = id + '#' + (i + 1);
      seen.add(id);
      const action = typeof t.action === 'string' && t.action.trim() ? t.action.trim() : 'edit';
      const weight = TRACE_WEIGHT[action] !== undefined ? TRACE_WEIGHT[action] : 1;
      const isFresh = typeof t.fresh === 'boolean' ? t.fresh
        : (isAt(t.at) && isAt(o.now) ? o.now - t.at <= FRESH_MS : false);
      if (isFresh) fresh++;
      const isMine = !!me && author === me;
      if (isMine) mine++;
      items.push({
        id: id,
        author: author,
        action: action,
        label: labelOf(action),
        at: isAt(t.at) ? Math.round(t.at) : 0,
        x: x,
        z: z,
        left: round2(clampPct(x / denom * 100)),
        top: round2(clampPct(z / denom * 100)),
        size: round2(TRACE_R * weight),
        tone: typeof t.tone === 'string' && t.tone ? t.tone : TONES[hash32(author) % TONES.length],
        fresh: isFresh,
        mine: isMine
      });
    }

    const byAuthor = new Map();
    for (const it of items) {
      if (!byAuthor.has(it.author)) {
        byAuthor.set(it.author, { author: it.author, tone: it.tone, count: 0, fresh: 0 });
      }
      const row = byAuthor.get(it.author);
      row.count++;
      if (it.fresh) row.fresh++;
    }
    const legend = Array.from(byAuthor.values()).sort(function (a, b) {
      if (a.count !== b.count) return b.count - a.count;
      return a.author < b.author ? -1 : a.author > b.author ? 1 : 0;
    });

    return {
      ok: true,
      code: 'TRACE',
      grid: grid,
      count: items.length,
      fresh: fresh,
      mine: mine,
      items: items,
      legend: legend
    };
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

  function summaryOf(list, axisModel, traceModel) {
    const authors = [];
    for (const e of list) if (authors.indexOf(e.author) < 0) authors.push(e.author);
    return {
      total: list.length,
      authors: authors,
      first: list.length ? list[0].at : 0,
      last: list.length ? list[list.length - 1].at : 0,
      span: axisModel.span,
      sessions: axisModel.bars.length,
      traces: traceModel ? traceModel.count : 0,
      fresh: traceModel ? traceModel.fresh : 0
    };
  }

  /** 一行回看摘要，如「共 5 笔 · 2 位作者 · 跨度 23 小时 · 痕迹 3 处 · 近 24h 1」。 */
  function summaryText(view) {
    const s = view && view.summary;
    if (!s || !s.total) return '还没有记录';
    const parts = ['共 ' + s.total + ' 笔', s.authors.length + ' 位作者', '跨度 ' + formatSpan(s.span)];
    if (s.traces) parts.push('痕迹 ' + s.traces + ' 处' + (s.fresh ? ' · 近 24h ' + s.fresh : ''));
    return parts.join(' · ');
  }

  /**
   * 组合视图：轴 + 点位 + 痕迹 + 摘要。
   * opts = { gapMs, now, grid, me, traces }（traces = M13 的痕迹结果或其 traces 数组）
   */
  function view(source, opts) {
    const o = isObj(opts) ? opts : {};
    const list = listOf(source);
    const axisModel = axis(list, o);
    const dotModel = dots(list, o);
    const traceInput = o.traces !== undefined ? o.traces
      : isObj(source) && source.traces !== undefined ? source.traces : null;
    const traceModel = traceLayer(traceInput, { me: o.me, now: o.now, grid: o.grid });
    const out = {
      ok: true,
      code: 'VIEW',
      total: list.length,
      axis: axisModel,
      dots: dotModel,
      traces: traceModel,
      summary: summaryOf(list, axisModel, traceModel)
    };
    out.text = summaryText(out);
    return out;
  }

  /** 自检 T100 结构 / T101 轴带越界 / T102 点位或痕迹越界 / T103 痕迹 id 重号。 */
  function validate(model) {
    const issues = [];
    const m = isObj(model) ? model : null;
    if (!m) {
      return { ok: false, issues: [{ code: 'T100', level: 'error', msg: '视图必须是对象' }] };
    }
    const axisModel = isObj(m.axis) ? m.axis : (Array.isArray(m.bars) ? m : null);
    const bars = axisModel && Array.isArray(axisModel.bars) ? axisModel.bars : null;
    const dotArr = Array.isArray(m.dots) ? m.dots
      : isObj(m.dots) && Array.isArray(m.dots.dots) ? m.dots.dots : null;
    const traceItems = isObj(m.traces) && Array.isArray(m.traces.items) ? m.traces.items
      : Array.isArray(m.items) ? m.items : null;

    if (!bars && !dotArr && !traceItems) {
      issues.push({ code: 'T100', level: 'error', msg: '缺少轴带 / 点位 / 痕迹任一层' });
      return { ok: false, issues: issues };
    }

    if (bars) {
      for (const b of bars) {
        if (!b || !isNum(b.left) || !isNum(b.width)) {
          issues.push({ code: 'T100', level: 'error', msg: '轴带缺 left/width' });
          continue;
        }
        if (b.left < -0.01 || b.left + b.width > 100.5) {
          issues.push({ code: 'T101', level: 'error', msg: '轴带越界 ' + b.left + '+' + b.width });
        }
      }
    }

    if (dotArr) {
      for (const d of dotArr) {
        if (!d || !isNum(d.left) || d.left < -0.01 || d.left > 100.01) {
          issues.push({ code: 'T102', level: 'error', msg: '点位越界' });
          break;
        }
      }
    }

    if (traceItems) {
      const seen = new Set();
      for (const it of traceItems) {
        if (!it) {
          issues.push({ code: 'T100', level: 'error', msg: '痕迹必须是对象' });
          continue;
        }
        if (!isNum(it.left) || !isNum(it.top)
          || it.left < -0.01 || it.left > 100.01 || it.top < -0.01 || it.top > 100.01) {
          issues.push({ code: 'T102', level: 'error', msg: '痕迹坐标越界 ' + it.id });
        }
        const id = typeof it.id === 'string' ? it.id : '';
        if (id && seen.has(id)) issues.push({ code: 'T103', level: 'error', msg: '痕迹 id 重号 ' + id });
        if (id) seen.add(id);
      }
    }

    return {
      ok: !issues.some(function (x) { return x.level === 'error'; }),
      issues: issues
    };
  }

  /** 稳定 32 位哈希（FNV-1a），只用于配色，不做安全用途。 */
  function hash32(str) {
    let h = 0x811c9dc5;
    const s = String(str);
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0;
    }
    return h >>> 0;
  }

  return {
    VERSION: VERSION,
    KEY: KEY,
    MAX_ENTRIES: MAX_ENTRIES,
    MIN_BAR: MIN_BAR,
    MAX_TICKS: MAX_TICKS,
    DEFAULT_GAP: DEFAULT_GAP,
    TRACE_GRID: TRACE_GRID,
    TRACE_R: TRACE_R,
    TRACE_WEIGHT: TRACE_WEIGHT,
    ACTIONS: ACTIONS,
    LABELS: LABELS,
    TONES: TONES,
    normalizeEntry: normalizeEntry,
    listOf: listOf,
    dayKey: dayKey,
    dayLabel: dayLabel,
    clock: clock,
    segment: segment,
    axis: axis,
    dots: dots,
    traceLayer: traceLayer,
    summaryText: summaryText,
    view: view,
    validate: validate,
    formatSpan: formatSpan,
    hash32: hash32
  };
});
