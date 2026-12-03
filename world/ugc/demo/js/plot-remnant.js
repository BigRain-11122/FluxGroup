/* plot-remnant.js — M33 前任痕迹生成（读年轮自动放旧物件）
 *
 * 年轮（plot.history）不只是流水：别人动过手的地方，会留下旧物件。
 * 本模块把「动手」动作翻译成一件旧道具（树 / 长椅 / 路灯 / 招牌），
 * 位置由作者 / 动作 / 时间 / 备注的哈希确定性算出，冲突时线性探位，
 * 并避开地块内容已占的格子；同一份年轮每次打开都摆在原处。
 *
 * 旧物件是派生绘制层：不写进地块 JSON、不进导入导出、不进撤销栈。
 * 只有 assets.registry.json 里登记过的道具会被选中，未知资产不出现。
 * 不碰 DOM、不读文件、零依赖；浏览器挂 UGC.plotRemnant，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotRemnant = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const SCHEMA = 'flux.remnant/1';
  const KEY = 'history';
  const MAX_ENTRIES = 200;
  const MAX_AUTHOR = 32;
  const MAX_NOTE = 120;
  const GRID = 32;
  const INSET = 2;
  const MAX_ITEMS = 16;
  const DEFAULT_MAX = 8;
  const CELL_M = 2;
  const DAY = 24 * 60 * 60 * 1000;

  // 只有「动手」类动作会留下旧物件；提交 / 入世 / 导入 / 清空不是施工
  const ACTIONS = ['create', 'place', 'move', 'remove', 'edit'];
  const LABELS = {
    create: '创建',
    place: '放置',
    move: '移动',
    remove: '移除',
    edit: '修改'
  };

  // 旧物件只从地块级道具里选（家具 place=["indoor"]，不落在地块上）
  const ASSETS = {
    'tree-01': { name: '树', kind: 'prop', tiles: [1, 1] },
    'bench-01': { name: '长椅', kind: 'prop', tiles: [1, 1] },
    'lamp-01': { name: '路灯', kind: 'prop', tiles: [1, 1] },
    'sign-01': { name: '招牌', kind: 'prop', tiles: [1, 1] }
  };

  // 动作 → 候选旧物件；哈希在其中选一件
  const CATALOG = {
    create: ['tree-01', 'sign-01'],
    place: ['tree-01', 'bench-01', 'lamp-01', 'sign-01'],
    move: ['bench-01', 'lamp-01', 'sign-01'],
    remove: ['bench-01', 'sign-01', 'tree-01'],
    edit: ['sign-01', 'bench-01', 'lamp-01']
  };

  // 备注里点到什么，就优先留下什么；没点到才按动作池哈希
  const KEYWORDS = [
    { asset: 'tree-01', words: ['树', '种树', '栽', 'tree', 'plant'] },
    { asset: 'bench-01', words: ['椅', '长椅', '坐', 'bench', 'seat'] },
    { asset: 'lamp-01', words: ['灯', '路灯', 'lamp', 'light'] },
    { asset: 'sign-01', words: ['牌', '招牌', '门牌', 'sign', 'name'] }
  ];

  // 四档磨损与 M32 同源：旧物件的透明度随档位下降
  const WEAR = [
    { id: 'fresh', label: '新成', min: 0, fade: 0.55 },
    { id: 'used', label: '常用', min: DAY, fade: 0.46 },
    { id: 'weathered', label: '风雨', min: 7 * DAY, fade: 0.36 },
    { id: 'ruin', label: '残迹', min: 30 * DAY, fade: 0.26 }
  ];

  const TONES = ['#4fe3dc', '#efcf3f', '#b58cff', '#78d16a'];
  const WEEK = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isAt(v) {
    return typeof v === 'number' && isFinite(v) && v >= 0;
  }

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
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

  function isRemnantAction(action) {
    return ACTIONS.indexOf(action) >= 0;
  }

  function normalizeEntry(raw) {
    if (!isObj(raw)) return null;
    const author = authorName(raw.author);
    if (!author) return null;
    const action = typeof raw.action === 'string' ? raw.action.trim() : '';
    if (!isRemnantAction(action)) return null;
    if (!isAt(raw.at)) return null;
    const entry = { author: author, at: Math.round(raw.at), action: action };
    if (typeof raw.op === 'string' && raw.op.trim()) entry.op = raw.op.trim().slice(0, 64);
    if (typeof raw.note === 'string' && raw.note.trim()) entry.note = raw.note.trim().slice(0, MAX_NOTE);
    return entry;
  }

  /** 内部读取：保留原始下标，供稳定排序与 source 指针；公开 from() 只回条目。 */
  function readEntries(source) {
    let raw = [];
    if (Array.isArray(source)) raw = source;
    else if (isObj(source) && Array.isArray(source[KEY])) raw = source[KEY];
    const rows = [];
    for (let i = 0; i < raw.length; i++) {
      const entry = normalizeEntry(raw[i]);
      if (entry) rows.push({ entry: entry, i: i });
    }
    rows.sort(function (a, b) {
      if (a.entry.at !== b.entry.at) return a.entry.at - b.entry.at;
      return a.i - b.i;
    });
    return rows.length > MAX_ENTRIES ? rows.slice(rows.length - MAX_ENTRIES) : rows;
  }

  /** 净化后的年轮（时间升序）；输入零改写。 */
  function from(source) {
    return readEntries(source).map(function (row) { return row.entry; });
  }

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
    if (!isAt(grid)) return GRID;
    const g = Math.floor(grid);
    return g >= 8 && g <= 256 ? g : GRID;
  }

  function clampInset(inset, grid) {
    if (!isAt(inset)) return INSET;
    const value = Math.floor(inset);
    if (value < 0) return 0;
    return value * 2 + 1 < grid ? value : 0;
  }

  function wearOf(age) {
    const ms = isAt(age) ? age : 0;
    let level = WEAR[0];
    for (let i = 0; i < WEAR.length; i++) {
      if (ms >= WEAR[i].min) level = WEAR[i];
    }
    return level;
  }

  function dayKey(at) {
    const d = new Date(Math.round(at));
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
  }

  function clock(at) {
    const d = new Date(Math.round(at));
    return pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  function dayLabel(at) {
    const d = new Date(Math.round(at));
    return pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) + ' ' + WEEK[d.getDay()];
  }

  function keywordAsset(note) {
    if (typeof note !== 'string' || !note) return '';
    const text = note.toLowerCase();
    for (let i = 0; i < KEYWORDS.length; i++) {
      const words = KEYWORDS[i].words;
      for (let k = 0; k < words.length; k++) {
        if (text.indexOf(String(words[k]).toLowerCase()) >= 0) return KEYWORDS[i].asset;
      }
    }
    return '';
  }

  function assetFor(entry) {
    const picked = keywordAsset(entry.note);
    if (picked) return picked;
    const pool = CATALOG[entry.action] || CATALOG.place;
    const seed = entry.author + '|' + entry.action + '|' + entry.at + '|'
      + (entry.op || '') + '|' + (entry.note || '');
    return pool[hash32(seed) % pool.length];
  }

  function keyOf(x, z) {
    return x + ',' + z;
  }

  function tileSize(asset) {
    const meta = typeof asset === 'string' && hasOwn(ASSETS, asset) ? ASSETS[asset] : null;
    return meta ? meta.tiles : [1, 1];
  }

  /**
   * 占用表：地块内容已占的格子 + 调用方显式给的占位。
   * opts = { cellM, posUnit, occupied, avoidContent }
   *  - content[].pos 默认按米解释（posUnit:'grid' 时按格）；
   *  - occupied 可传 "x,z" 字符串数组，或 { x, z, tiles|w,d } 对象数组。
   */
  function occupancyOf(plot, opts) {
    const o = isObj(opts) ? opts : {};
    const cellM = isAt(o.cellM) && o.cellM > 0 ? o.cellM : CELL_M;
    const posUnit = o.posUnit === 'grid' ? 'grid' : 'm';
    const used = new Set();

    function mark(x, z, w, d) {
      const width = isAt(w) && w > 0 ? Math.floor(w) : 1;
      const depth = isAt(d) && d > 0 ? Math.floor(d) : 1;
      for (let i = 0; i < width; i++) {
        for (let j = 0; j < depth; j++) used.add(keyOf(x + i, z + j));
      }
    }

    if (Array.isArray(o.occupied)) {
      for (let i = 0; i < o.occupied.length; i++) {
        const item = o.occupied[i];
        if (typeof item === 'string') {
          used.add(item);
        } else if (isObj(item)) {
          const x = Math.round(item.x);
          const z = Math.round(item.z);
          const t = Array.isArray(item.tiles) ? item.tiles : [item.w, item.d];
          mark(x, z, t[0], t[1]);
        }
      }
    }

    const content = isObj(plot) && Array.isArray(plot.content) ? plot.content : [];
    if (o.avoidContent !== false) {
      for (let i = 0; i < content.length; i++) {
        const c = content[i];
        if (!isObj(c) || !Array.isArray(c.pos) || c.pos.length < 3) continue;
        if (!isAt(c.pos[0]) || !isAt(c.pos[2])) continue;
        const x = posUnit === 'grid' ? Math.round(c.pos[0]) : Math.round(c.pos[0] / cellM);
        const z = posUnit === 'grid' ? Math.round(c.pos[2]) : Math.round(c.pos[2] / cellM);
        const t = Array.isArray(c.tiles) ? c.tiles : tileSize(c.asset);
        mark(x, z, t[0], t[1]);
      }
    }
    return used;
  }

  /**
   * 生成旧物件：读年轮，给每个「动手」动作配一件登记过的旧道具并确定性摆位。
   * opts = { me, includeMe, grid, inset, max, now, minAge, cellM, posUnit, occupied, avoidContent }
   * 返回 { ok, code, count, total, skipped, grid, inset, cellM, items[] }；不改入参。
   *  - 位置从地块内侧起算，冲突沿 +1 格线性探位，找不到空位就跳过（不叠放）；
   *  - 超过 max 时只取最近的动作，选中集合内仍按最老先摆，追加新历史不移动已有旧物件。
   */
  function generate(plot, opts) {
    const o = isObj(opts) ? opts : {};
    const rows = readEntries(plot);
    const me = authorName(o.me);
    const includeMe = !!o.includeMe;
    const grid = clampGrid(o.grid);
    const inset = clampInset(o.inset, grid);
    const span = grid - inset * 2;
    const slots = span * span;
    const max = isAt(o.max) && o.max > 0 ? Math.min(MAX_ITEMS, Math.floor(o.max)) : DEFAULT_MAX;
    const minAge = isAt(o.minAge) ? o.minAge : 0;
    const cellM = isAt(o.cellM) && o.cellM > 0 ? o.cellM : CELL_M;
    const now = isAt(o.now) ? Math.round(o.now)
      : (rows.length ? rows[rows.length - 1].entry.at : 0);
    const used = occupancyOf(plot, o);

    const eligible = [];
    for (let i = 0; i < rows.length; i++) {
      const row = rows[i];
      const entry = row.entry;
      if (!includeMe && me && entry.author === me) continue;
      if (now - entry.at < minAge) continue;
      eligible.push(row);
    }

    // 只保留最近 max 笔动手动作，但按最老先摆，确保选中集合内编号与摆位稳定
    const selected = eligible.length > max ? eligible.slice(eligible.length - max) : eligible;
    const items = [];
    let skipped = 0;

    for (let i = 0; i < selected.length; i++) {
      const row = selected[i];
      const entry = row.entry;
      const asset = assetFor(entry);
      const seed = entry.author + '|' + entry.action + '|' + entry.at + '|'
        + (entry.op || '') + '|' + (entry.note || '') + '|' + asset;
      let slot = hash32(seed) % slots;
      let guard = 0;
      while (used.has(keyOf(inset + (slot % span), inset + Math.floor(slot / span))) && guard < slots) {
        slot = (slot + 1) % slots;
        guard++;
      }
      if (guard >= slots) {
        skipped++;
        continue;
      }

      const x = inset + (slot % span);
      const z = inset + Math.floor(slot / span);
      used.add(keyOf(x, z));

      const age = Math.max(0, now - entry.at);
      const wear = wearOf(age);
      const meta = ASSETS[asset];
      const item = {
        id: 'r-' + String(items.length + 1).padStart(4, '0'),
        asset: asset,
        name: meta.name,
        kind: 'prop',
        x: x,
        z: z,
        tiles: [1, 1],
        pos: [x * cellM, 0, z * cellM],
        at: entry.at,
        author: entry.author,
        action: entry.action,
        label: label(entry.action),
        age: age,
        wear: wear.id,
        wearLabel: wear.label,
        fade: wear.fade,
        fresh: age <= DAY,
        tone: TONES[hash32(entry.author) % TONES.length],
        ghost: true,
        source: 'history[' + row.i + ']'
      };
      if (entry.note) item.note = entry.note;
      if (entry.op) item.op = entry.op;
      items.push(item);
    }

    return {
      ok: true,
      code: 'OK',
      count: items.length,
      total: eligible.length,
      skipped: skipped,
      grid: grid,
      inset: inset,
      cellM: cellM,
      items: items
    };
  }

  /** 只取旧物件数组。 */
  function list(plot, opts) {
    return generate(plot, opts).items;
  }

  /** 摘要：{ count, authors, assets, oldest, newest, span, fresh }。 */
  function summary(result) {
    const items = result && Array.isArray(result.items) ? result.items
      : Array.isArray(result) ? result : [];
    const authors = [];
    const assetRows = [];
    let oldest = null;
    let newest = null;
    let fresh = 0;
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      if (authors.indexOf(it.author) < 0) authors.push(it.author);
      let row = null;
      for (let k = 0; k < assetRows.length; k++) {
        if (assetRows[k].id === it.asset) { row = assetRows[k]; break; }
      }
      if (!row) {
        row = { id: it.asset, name: it.name || it.asset, count: 0 };
        assetRows.push(row);
      }
      row.count++;
      if (oldest === null || it.at < oldest) oldest = it.at;
      if (newest === null || it.at > newest) newest = it.at;
      if (it.fresh) fresh++;
    }
    assetRows.sort(function (a, b) {
      if (a.count !== b.count) return b.count - a.count;
      return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
    });
    return {
      count: items.length,
      authors: authors,
      assets: assetRows,
      oldest: oldest,
      newest: newest,
      span: items.length ? newest - oldest : 0,
      fresh: fresh
    };
  }

  /** 一行回显：『长椅』小林 · 12-02 周三 09:00 · 风雨 · 生活。 */
  function format(item) {
    if (!isObj(item)) return '';
    const meta = typeof item.asset === 'string' && hasOwn(ASSETS, item.asset) ? ASSETS[item.asset] : null;
    const wear = typeof item.wear === 'string' ? item.wear : '';
    let wearLabel = '';
    for (let i = 0; i < WEAR.length; i++) if (WEAR[i].id === wear) wearLabel = WEAR[i].label;
    let s = '「' + (meta ? meta.name : (item.asset || '旧物件')) + '」' + (item.author || '匿名');
    if (isAt(item.at)) s += ' · ' + dayLabel(item.at) + ' ' + clock(item.at);
    if (wearLabel) s += ' · ' + wearLabel;
    if (item.note) s += ' · ' + item.note;
    return s;
  }

  function issue(code, level, msg, path) {
    const out = { code: code, level: level, msg: msg };
    if (path) out.path = path;
    return out;
  }

  /** 自检生成结果：资产必须在册、坐标在内侧且不重复、条目字段完整。 */
  function validate(result) {
    const issues = [];
    const items = result && Array.isArray(result.items) ? result.items : null;
    if (!items) {
      issues.push(issue('Q100', 'error', '结果必须带 items 数组', 'items'));
      return { ok: false, code: 'E_REMNANT', count: 0, issues: issues };
    }
    const grid = result && isAt(result.grid) ? Math.floor(result.grid) : GRID;
    const inset = result && isAt(result.inset) ? Math.floor(result.inset) : INSET;
    const min = inset;
    const max = grid - inset - 1;
    const seen = new Set();

    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      const at = 'items[' + i + ']';
      if (!isObj(it)) {
        issues.push(issue('Q104', 'error', '旧物件必须是对象', at));
        continue;
      }
      if (typeof it.asset !== 'string' || !hasOwn(ASSETS, it.asset)) {
        issues.push(issue('Q101', 'error', '旧物件资产未登记：' + String(it.asset), at + '.asset'));
      }
      if (!Number.isInteger(it.x) || !Number.isInteger(it.z) || it.x < min || it.x > max || it.z < min || it.z > max) {
        issues.push(issue('Q102', 'error', '旧物件坐标越界：' + String(it.x) + ',' + String(it.z), at));
      } else {
        const key = keyOf(it.x, it.z);
        if (seen.has(key)) issues.push(issue('Q103', 'error', '旧物件位置重叠：' + key, at));
        seen.add(key);
      }
      if (typeof it.author !== 'string' || !it.author) {
        issues.push(issue('Q104', 'error', '旧物件缺少作者', at + '.author'));
      }
      if (!isAt(it.at)) {
        issues.push(issue('Q104', 'error', '旧物件时间非法', at + '.at'));
      }
      if (typeof it.action !== 'string' || !isRemnantAction(it.action)) {
        issues.push(issue('Q104', 'error', '旧物件动作非法', at + '.action'));
      }
      if (typeof it.id !== 'string' || !/^r-[0-9]{4,}$/.test(it.id)) {
        issues.push(issue('Q104', 'error', '旧物件编号非法', at + '.id'));
      }
    }

    const errors = issues.filter(function (x) { return x.level === 'error'; });
    return {
      ok: errors.length === 0,
      code: errors.length === 0 ? 'OK' : 'E_REMNANT',
      count: items.length,
      issues: issues
    };
  }

  /** 表自检：动作池与资产表互相对齐，磨损门槛递增。 */
  function selfCheck() {
    const issues = [];
    const assetIds = Object.keys(ASSETS);

    for (let i = 0; i < ACTIONS.length; i++) {
      const action = ACTIONS[i];
      if (!Array.isArray(CATALOG[action]) || !CATALOG[action].length) {
        issues.push(issue('Q105', 'error', '动作没有候选旧物件：' + action, 'catalog'));
      } else {
        for (let k = 0; k < CATALOG[action].length; k++) {
          if (!hasOwn(ASSETS, CATALOG[action][k])) {
            issues.push(issue('Q105', 'error', '动作池引用了未登记资产：' + CATALOG[action][k], 'catalog'));
          }
        }
      }
    }

    for (let i = 0; i < assetIds.length; i++) {
      const meta = ASSETS[assetIds[i]];
      if (meta.kind !== 'prop') {
        issues.push(issue('Q105', 'error', '旧物件必须是道具：' + assetIds[i], 'assets'));
      }
      if (!Array.isArray(meta.tiles) || meta.tiles.length !== 2 || meta.tiles[0] < 1 || meta.tiles[1] < 1) {
        issues.push(issue('Q105', 'error', '旧物件占格非法：' + assetIds[i], 'assets'));
      }
    }

    for (let i = 0; i < WEAR.length; i++) {
      if (i > 0 && WEAR[i].min <= WEAR[i - 1].min) {
        issues.push(issue('Q105', 'error', '磨损门槛未递增：' + WEAR[i].id, 'wear'));
      }
      if (!(WEAR[i].fade > 0 && WEAR[i].fade <= 1)) {
        issues.push(issue('Q105', 'error', '磨损透明度越界：' + WEAR[i].id, 'wear'));
      }
    }

    const errors = issues.filter(function (x) { return x.level === 'error'; });
    return {
      ok: errors.length === 0,
      code: errors.length === 0 ? 'OK' : 'E_REMNANT_SELF',
      assets: assetIds.length,
      actions: ACTIONS.length,
      issues: issues
    };
  }

  return {
    SCHEMA: SCHEMA,
    KEY: KEY,
    MAX_ENTRIES: MAX_ENTRIES,
    MAX_AUTHOR: MAX_AUTHOR,
    MAX_NOTE: MAX_NOTE,
    GRID: GRID,
    INSET: INSET,
    MAX_ITEMS: MAX_ITEMS,
    DEFAULT_MAX: DEFAULT_MAX,
    CELL_M: CELL_M,
    DAY: DAY,
    ACTIONS: ACTIONS,
    LABELS: LABELS,
    ASSETS: ASSETS,
    CATALOG: CATALOG,
    KEYWORDS: KEYWORDS,
    WEAR: WEAR,
    TONES: TONES,
    label: label,
    isRemnantAction: isRemnantAction,
    normalizeEntry: normalizeEntry,
    from: from,
    hash32: hash32,
    wearOf: wearOf,
    dayKey: dayKey,
    dayLabel: dayLabel,
    clock: clock,
    occupancyOf: occupancyOf,
    generate: generate,
    list: list,
    summary: summary,
    format: format,
    validate: validate,
    selfCheck: selfCheck
  };
});
