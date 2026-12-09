/* plot-a11y.js — M24 无障碍基础（对比度 / 键盘可达 / 焦点管理）
 *
 * 把无障碍的三件事收敛成可复算的纯函数，页面只负责接线：
 *   1. 对比度：parseColor / luminance / contrast 按 WCAG 相对亮度算，auditPairs 给逐项结论；
 *   2. 键盘：focusables / moveFocus 给出一条确定的焦点顺序与走位（含 Home / End / 循环）；
 *   3. 焦点：trapFocus 管模态框 Tab 循环，roving 给 tablist 的 0 / -1 游标；
 *      aria* 辅助生成 role / aria-* 属性，避免页面里散落字符串。
 *
 * 主题色表与 demo/css/app.css 的 :root 变量一一对应；改色时两处同步，自检 A101 / A102 会拦。
 * 本层零依赖、不碰 DOM、不读文件；页面挂 UGC.plotA11y，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotA11y = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const SCHEMA = 'flux.a11y/1';

  // WCAG 2.1：正文 AA 4.5 / 大字与 UI 组件 AA 3 / 正文 AAA 7 / 大字 AAA 4.5 / UI 增强 4.5
  const THRESHOLDS = {
    normal: 4.5,
    large: 3,
    ui: 3,
    aaaNormal: 7,
    aaaLarge: 4.5,
    aaaUi: 4.5
  };

  // 与 demo/css/app.css 的 :root 同步（--acc2 已调到 UI 边界 3:1 以上）
  const TOKENS = {
    bg: '#0b0f14',
    panel: '#121821',
    panel2: '#0f151d',
    line: '#1f2a36',
    line2: '#2b3a4a',
    txt: '#dbe3ee',
    dim: '#7f8e9f',
    acc: '#4fe3dc',
    acc2: '#33939a',
    ok: '#5fd08a',
    warn: '#efcf3f',
    err: '#ef6f76'
  };

  const THEME_PAIRS = [
    { name: '正文 / 页底', fg: TOKENS.txt, bg: TOKENS.bg, size: 'normal' },
    { name: '正文 / 面板', fg: TOKENS.txt, bg: TOKENS.panel, size: 'normal' },
    { name: '次要文字 / 面板', fg: TOKENS.dim, bg: TOKENS.panel, size: 'normal' },
    { name: '次要文字 / 卡片', fg: TOKENS.dim, bg: TOKENS.panel2, size: 'normal' },
    { name: '强调色 / 面板', fg: TOKENS.acc, bg: TOKENS.panel, size: 'normal' },
    { name: '强调边 / 面板', fg: TOKENS.acc2, bg: TOKENS.panel, size: 'ui' },
    { name: '强调边 / 输入底', fg: TOKENS.acc2, bg: TOKENS.panel2, size: 'ui' },
    { name: '通过色 / 面板', fg: TOKENS.ok, bg: TOKENS.panel, size: 'normal' },
    { name: '提醒色 / 面板', fg: TOKENS.warn, bg: TOKENS.panel, size: 'normal' },
    { name: '错误色 / 面板', fg: TOKENS.err, bg: TOKENS.panel, size: 'normal' }
  ];

  // 可聚焦元素选择器：tabindex=-1 只能被脚本聚焦，不进 Tab 序列
  const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),'
    + 'select:not([disabled]),textarea:not([disabled]),summary,'
    + '[tabindex]:not([tabindex="-1"])';

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function clamp(n, min, max) {
    return Math.max(min, Math.min(max, n));
  }

  function channel(v) {
    const s = v / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  }

  /** 颜色解析：支持 #rgb / #rgba / #rrggbb / #rrggbbaa、rgb() / rgba()（含百分数）。 */
  function parseColor(value) {
    if (isObj(value)) {
      const r = Number(value.r);
      const g = Number(value.g);
      const b = Number(value.b);
      if (![r, g, b].every(function (n) { return isFinite(n); })) return null;
      const a = value.a === undefined ? 1 : Number(value.a);
      return {
        r: clamp(r, 0, 255), g: clamp(g, 0, 255), b: clamp(b, 0, 255),
        a: isFinite(a) ? clamp(a, 0, 1) : 1
      };
    }
    if (typeof value !== 'string') return null;
    const s = value.trim().toLowerCase();
    if (!s) return null;
    if (s.charAt(0) === '#') {
      let h = s.slice(1);
      if (h.length === 3 || h.length === 4) {
        h = h.split('').map(function (c) { return c + c; }).join('');
      }
      if (!/^[0-9a-f]{6}([0-9a-f]{2})?$/.test(h)) return null;
      return {
        r: parseInt(h.slice(0, 2), 16),
        g: parseInt(h.slice(2, 4), 16),
        b: parseInt(h.slice(4, 6), 16),
        a: h.length === 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1
      };
    }
    const m = /^rgba?\(([^)]+)\)$/.exec(s);
    if (!m) return null;
    const parts = m[1].split(/[,/\s]+/).filter(function (p) { return p !== ''; });
    if (parts.length < 3) return null;
    const rgb = parts.slice(0, 3).map(function (p) {
      const pct = p.charAt(p.length - 1) === '%';
      const n = parseFloat(p);
      if (!isFinite(n)) return NaN;
      return pct ? n / 100 * 255 : n;
    });
    if (rgb.some(function (n) { return !isFinite(n); })) return null;
    let a = 1;
    if (parts.length >= 4) {
      const raw = parts[3];
      const pct = raw.charAt(raw.length - 1) === '%';
      const n = parseFloat(raw);
      if (isFinite(n)) a = pct ? n / 100 : n;
    }
    return {
      r: clamp(rgb[0], 0, 255), g: clamp(rgb[1], 0, 255), b: clamp(rgb[2], 0, 255),
      a: clamp(a, 0, 1)
    };
  }

  /** alpha 合成：把上层颜色叠到不透明底上（底若半透明先叠白）。 */
  function composite(top, bottom) {
    const a = top.a;
    return {
      r: top.r * a + bottom.r * (1 - a),
      g: top.g * a + bottom.g * (1 - a),
      b: top.b * a + bottom.b * (1 - a),
      a: 1
    };
  }

  /** 相对亮度（WCAG 2.1 公式）。 */
  function luminance(color) {
    const c = parseColor(color);
    if (!c) return null;
    return 0.2126 * channel(c.r) + 0.7152 * channel(c.g) + 0.0722 * channel(c.b);
  }

  /** 对比度：返回 1–21，两位小数；参数无法解析返回 null。 */
  function contrast(fg, bg) {
    let f = parseColor(fg);
    let b = parseColor(bg);
    if (!f || !b) return null;
    if (b.a < 1) b = composite(b, { r: 255, g: 255, b: 255, a: 1 });
    if (f.a < 1) f = composite(f, b);
    const l1 = luminance(f);
    const l2 = luminance(b);
    if (l1 == null || l2 == null) return null;
    const hi = Math.max(l1, l2);
    const lo = Math.min(l1, l2);
    return Math.round(((hi + 0.05) / (lo + 0.05)) * 100) / 100;
  }

  /** 单组配色的 WCAG 结论：level = AAA / AA / fail。 */
  function wcag(ratio, size) {
    const kind = size === 'large' || size === 'ui' ? size : 'normal';
    const need = THRESHOLDS[kind];
    if (typeof ratio !== 'number' || !isFinite(ratio)) {
      return { ok: false, level: 'fail', need: need, ratio: 0 };
    }
    if (kind === 'ui') {
      return { ok: ratio >= need, level: ratio >= need ? 'AA' : 'fail', need: need, ratio: ratio };
    }
    const aaa = kind === 'normal' ? THRESHOLDS.aaaNormal : THRESHOLDS.aaaLarge;
    let level = 'fail';
    if (ratio >= aaa) level = 'AAA';
    else if (ratio >= need) level = 'AA';
    return { ok: ratio >= need, level: level, need: need, ratio: ratio };
  }

  /**
   * 批量对比度审计。pair = { name, fg, bg, size: 'normal'|'large'|'ui' }。
   * 无法解析的颜色记 A100；正文不足记 A101；大字 / UI 不足记 A102。
   */
  function auditPairs(pairs) {
    const rows = [];
    const failed = [];
    const list = Array.isArray(pairs) ? pairs : [];
    for (const p of list) {
      if (!isObj(p)) continue;
      const name = typeof p.name === 'string' ? p.name : '';
      const ratio = contrast(p.fg, p.bg);
      if (ratio == null) {
        const bad = {
          name: name, fg: p.fg, bg: p.bg, size: p.size || 'normal',
          ratio: 0, level: 'fail', ok: false, need: 0, code: 'A100'
        };
        rows.push(bad);
        failed.push(bad);
        continue;
      }
      const size = p.size === 'large' || p.size === 'ui' ? p.size : 'normal';
      const w = wcag(ratio, size);
      const row = {
        name: name, fg: p.fg, bg: p.bg, size: size, ratio: ratio,
        level: w.level, ok: w.ok, need: w.need,
        code: w.ok ? 'PASS' : (size === 'normal' ? 'A101' : 'A102')
      };
      rows.push(row);
      if (!row.ok) failed.push(row);
    }
    const min = rows.length
      ? Math.min.apply(null, rows.map(function (r) { return r.ratio; })) : 0;
    return {
      ok: failed.length === 0,
      code: failed.length ? 'E_CONTRAST' : 'CONTRAST_OK',
      total: rows.length, failed: failed, min: min, rows: rows
    };
  }

  function auditTheme() {
    return auditPairs(THEME_PAIRS);
  }

  /** 焦点序列：过滤隐藏 / 禁用 / tabindex<0，按 order（缺省原序）稳定排序，返回 id 数组。 */
  function focusables(list) {
    if (!Array.isArray(list)) return [];
    const out = [];
    list.forEach(function (item, index) {
      if (!isObj(item)) return;
      const id = typeof item.id === 'string' ? item.id.trim() : '';
      if (!id || item.hidden === true || item.disabled === true) return;
      const ti = typeof item.tabindex === 'number'
        ? item.tabindex
        : (typeof item.tabIndex === 'number' ? item.tabIndex : 0);
      if (ti < 0) return;
      out.push({
        id: id,
        order: typeof item.order === 'number' ? item.order : index,
        index: index
      });
    });
    out.sort(function (a, b) {
      return a.order - b.order || a.index - b.index;
    });
    return out.map(function (x) { return x.id; });
  }

  function moved(ids, from, index, wrapped) {
    return {
      ok: true, handled: true, code: 'MOVED',
      from: from, to: ids[index], index: index, count: ids.length, wrapped: wrapped
    };
  }

  function emptyFocus(code) {
    return {
      ok: false, handled: false, code: code || 'E_EMPTY',
      from: '', to: '', index: -1, count: 0, wrapped: false
    };
  }

  /** 下一个 / 上一个焦点，越界循环；当前焦点不在表里时落到首 / 尾。 */
  function nextFocus(list, currentId, dir) {
    const ids = focusables(list);
    if (!ids.length) return emptyFocus();
    const step = dir < 0 ? -1 : 1;
    const cur = typeof currentId === 'string' ? currentId : '';
    const i = ids.indexOf(cur);
    if (i < 0) return moved(ids, cur, step < 0 ? ids.length - 1 : 0, false);
    const raw = i + step;
    const wrapped = raw < 0 || raw >= ids.length;
    return moved(ids, cur, (raw + ids.length) % ids.length, wrapped);
  }

  function focusAt(list, which) {
    const ids = focusables(list);
    if (!ids.length) return emptyFocus();
    return moved(ids, '', which === 'last' ? ids.length - 1 : 0, false);
  }

  /** 键盘走位：横向 ArrowLeft/Right，纵向 ArrowUp/Down，Home/End 到两端。 */
  function moveFocus(list, currentId, key, opts) {
    const o = isObj(opts) ? opts : {};
    const vertical = o.orientation === 'vertical';
    const nextKeys = vertical ? ['ArrowDown'] : ['ArrowRight'];
    const prevKeys = vertical ? ['ArrowUp'] : ['ArrowLeft'];
    if (nextKeys.indexOf(key) >= 0) return nextFocus(list, currentId, 1);
    if (prevKeys.indexOf(key) >= 0) return nextFocus(list, currentId, -1);
    if (key === 'Home') return focusAt(list, 'first');
    if (key === 'End') return focusAt(list, 'last');
    return {
      ok: false, handled: false, code: 'IGNORED',
      from: '', to: '', index: -1, count: focusables(list).length, wrapped: false
    };
  }

  /** 模态框 Tab 循环：shift=true 反向；当前焦点不在表里时落到首 / 尾。 */
  function trapFocus(list, currentId, shift) {
    const ids = focusables(list);
    if (!ids.length) return emptyFocus();
    const cur = typeof currentId === 'string' ? currentId : '';
    const i = ids.indexOf(cur);
    const step = shift ? -1 : 1;
    if (i < 0) return moved(ids, cur, shift ? ids.length - 1 : 0, false);
    const raw = i + step;
    const wrapped = raw < 0 || raw >= ids.length;
    const idx = (raw + ids.length) % ids.length;
    const r = moved(ids, cur, idx, wrapped);
    r.code = 'TRAPPED';
    return r;
  }

  /** roving tabindex：活动项 0，其余 -1；current 不在表里时取第一项。 */
  function roving(list, currentId) {
    const ids = focusables(list);
    const cur = typeof currentId === 'string' ? currentId : '';
    const active = ids.indexOf(cur) >= 0 ? cur : (ids[0] || '');
    const map = {};
    for (const id of ids) map[id] = id === active ? 0 : -1;
    return { ok: ids.length > 0, active: active, ids: ids, map: map };
  }

  function ariaTab(selected) {
    const on = selected === true;
    return {
      role: 'tab',
      'aria-selected': on ? 'true' : 'false',
      tabindex: on ? '0' : '-1'
    };
  }

  function ariaTablist(label) {
    return {
      role: 'tablist',
      'aria-label': typeof label === 'string' && label.trim() ? label.trim() : '模块页'
    };
  }

  function ariaDialog(titleId, modal) {
    const id = typeof titleId === 'string' ? titleId.trim() : '';
    const out = {
      role: 'dialog',
      'aria-modal': modal === false ? 'false' : 'true'
    };
    if (id) out['aria-labelledby'] = id;
    return out;
  }

  function ariaLive(politeness) {
    const p = politeness === 'assertive' ? 'assertive' : 'polite';
    return { role: 'status', 'aria-live': p, 'aria-atomic': 'true' };
  }

  function ariaCanvas(label) {
    return {
      role: 'img',
      'aria-label': typeof label === 'string' && label.trim() ? label.trim() : '地块画布'
    };
  }

  /**
   * 自检：pairs（A100/A101/A102）、items（A103）、tabs（A104）、dialogs（A105）。
   * 只报 error；空输入不算错。
   */
  function validate(input) {
    const o = isObj(input) ? input : {};
    const issues = [];

    if (Array.isArray(o.pairs)) {
      const audit = auditPairs(o.pairs);
      for (const row of audit.failed) {
        issues.push({
          code: row.code || 'A101',
          level: 'error',
          msg: '对比度不足 ' + (row.name || (String(row.fg) + '/' + String(row.bg)))
            + '（' + row.ratio + ':1）'
        });
      }
    }

    if (Array.isArray(o.items)) {
      const ids = focusables(o.items);
      if (!ids.length) {
        issues.push({ code: 'A103', level: 'error', msg: '焦点序列为空' });
      } else {
        const seen = new Set();
        for (const id of ids) {
          if (seen.has(id)) {
            issues.push({ code: 'A103', level: 'error', msg: '焦点序列重复 ' + id });
          }
          seen.add(id);
        }
      }
    }

    if (Array.isArray(o.tabs)) {
      let selected = 0;
      let zero = 0;
      for (const t of o.tabs) {
        if (!isObj(t)) continue;
        if (t.selected === true || t['aria-selected'] === 'true') selected++;
        if (Number(t.tabindex) === 0) zero++;
      }
      if (selected !== 1 || zero !== 1) {
        issues.push({
          code: 'A104', level: 'error',
          msg: 'tablist 需要唯一选中项与唯一 tabindex=0'
        });
      }
    }

    if (Array.isArray(o.dialogs)) {
      for (const d of o.dialogs) {
        if (!isObj(d)) continue;
        const modal = d.modal === true || d['aria-modal'] === 'true';
        const label = (typeof d.label === 'string' && d.label.trim())
          || (typeof d.labelId === 'string' && d.labelId.trim())
          || (typeof d['aria-labelledby'] === 'string' && d['aria-labelledby'].trim());
        if (!modal || !label) {
          issues.push({
            code: 'A105', level: 'error',
            msg: '模态框缺少 aria-modal 或标题关联'
          });
        }
      }
    }

    return { ok: !issues.some(function (x) { return x.level === 'error'; }), issues: issues };
  }

  function summary(pairs) {
    const audit = auditPairs(pairs || THEME_PAIRS);
    if (!audit.total) return '没有可审计的配色';
    if (audit.ok) return audit.total + ' 组配色全过（最低 ' + audit.min + ':1）';
    return audit.total + ' 组配色 · ' + audit.failed.length + ' 组不足（最低 ' + audit.min + ':1）';
  }

  function report(pairs) {
    const audit = auditPairs(pairs || THEME_PAIRS);
    const lines = [SCHEMA + ' · ' + summary(pairs)];
    for (const r of audit.rows) {
      lines.push((r.ok ? '✓' : '✗') + ' ' + (r.name || (r.fg + ' / ' + r.bg))
        + ' ' + r.ratio + ':1（' + r.level + '）');
    }
    return lines.join('\n');
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    THRESHOLDS: THRESHOLDS,
    TOKENS: TOKENS,
    THEME_PAIRS: THEME_PAIRS,
    FOCUSABLE: FOCUSABLE,
    parseColor: parseColor,
    luminance: luminance,
    contrast: contrast,
    wcag: wcag,
    auditPairs: auditPairs,
    auditTheme: auditTheme,
    focusables: focusables,
    nextFocus: nextFocus,
    focusAt: focusAt,
    moveFocus: moveFocus,
    trapFocus: trapFocus,
    roving: roving,
    ariaTab: ariaTab,
    ariaTablist: ariaTablist,
    ariaDialog: ariaDialog,
    ariaLive: ariaLive,
    ariaCanvas: ariaCanvas,
    validate: validate,
    summary: summary,
    report: report
  };
});
