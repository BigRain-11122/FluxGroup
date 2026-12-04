/* plot-axiom.js — M32 视觉公理表（色板 / 磨损 / 光源白名单 + 越界降级）
 *
 * 三张表，一台可复算的降级器：
 *   1. 色板：五种配色（与 plot.schema.json 的 palette 枚举同源），每种带基色 / 亮面 / 暗面 / 洗色 / 强调色
 *      与「相容色板」清单；地块色板与内容色板不相容时，运行时重着色到地块色板。
 *   2. 磨损：四档（新成 / 常用 / 风雨 / 残迹），按年轮里最早一笔推算年龄，也可显式指定；
 *      磨损只改绘制颜色与粗糙度，不写进地块 JSON。
 *   3. 光源白名单：只有登记在案的三件可以发光（路灯 / 落地灯 / 霓虹招牌），招牌只在霓虹 / 冷雾 / 中性
 *      可用；越界光源运行时降级为不发光。
 *
 * 越界资产降级 resolve() / resolveAll() 永远返回同一形状：
 *   exact（原样）→ palette（重着色）→ light-off（熄灯）→ placeholder（灰盒）→ hidden（不画）。
 * 本模块不碰 DOM、不读文件、不 require；浏览器挂 UGC.plotAxiom，Node 用 require 同源。
 * 不改 plot.schema.json、不改 assets.registry.json，纯旁路视觉层。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotAxiom = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const SCHEMA = 'flux.axiom/1';
  const PALETTE_IDS = ['warm', 'cool', 'neutral', 'neon', 'mono'];
  const WEAR_IDS = ['fresh', 'used', 'weathered', 'ruin'];
  const KINDS = ['surface', 'building', 'prop'];
  const DAY = 24 * 60 * 60 * 1000;

  // 五种色板：base 为地面基色，light / shade 为受光面与背光面，wash 用于越界重着色，accent 为主要点缀。
  // accept 是「允许在本色板世界里出现的内容色板」；neutral / neon 容得下全部，warm / cool / mono 各有边界。
  const PALETTES = [
    {
      id: 'warm', name: '暖阳',
      base: '#c9a46e', light: '#f0dcb8', shade: '#7a5a36', wash: '#b98f5e', accent: '#efcf3f',
      accept: ['warm', 'neutral']
    },
    {
      id: 'cool', name: '冷雾',
      base: '#6f97a8', light: '#d6e6ee', shade: '#3e5a68', wash: '#7f97a4', accent: '#4fe3dc',
      accept: ['cool', 'neutral']
    },
    {
      id: 'neutral', name: '中性',
      base: '#b3ab9d', light: '#e6e0d6', shade: '#6d675c', wash: '#b3ab9d', accent: '#4fe3dc',
      accept: ['warm', 'cool', 'neutral', 'neon', 'mono']
    },
    {
      id: 'neon', name: '霓虹',
      base: '#4a3f6b', light: '#7ef2e8', shade: '#211b33', wash: '#4a3f6b', accent: '#ff5fd2',
      accept: ['warm', 'cool', 'neutral', 'neon', 'mono']
    },
    {
      id: 'mono', name: '单色',
      base: '#8a8a86', light: '#d8d8d4', shade: '#4a4a48', wash: '#8a8a86', accent: '#d8d8d4',
      accept: ['mono', 'neutral']
    }
  ];

  // 磨损四档：ageMin 是进入本档的最小年龄（毫秒）；darken / desaturate 直接作用于绘制颜色。
  const WEAR_LEVELS = [
    { id: 'fresh', label: '新成', index: 0, ageMin: 0, darken: 0, desaturate: 0, roughness: 'smooth' },
    { id: 'used', label: '常用', index: 1, ageMin: 1 * DAY, darken: 0.06, desaturate: 0.05, roughness: 'worn' },
    { id: 'weathered', label: '风雨', index: 2, ageMin: 7 * DAY, darken: 0.13, desaturate: 0.12, roughness: 'rough' },
    { id: 'ruin', label: '残迹', index: 3, ageMin: 30 * DAY, darken: 0.22, desaturate: 0.22, roughness: 'broken' }
  ];

  // 光源白名单：只有这三件能发光；palettes 决定它在哪些色板世界里能亮。
  // 招牌是「霓虹世界」的点缀，暖阳 / 单色世界里熄灯成哑光牌。
  const LIGHT_SOURCES = [
    { id: 'lamp-01', purpose: '路灯', color: '#f4e6a8', radius: 4, intensity: 0.7, palettes: PALETTE_IDS.slice() },
    { id: 'lamp-02', purpose: '落地灯', color: '#f2e3a8', radius: 2.5, intensity: 0.55, palettes: PALETTE_IDS.slice() },
    { id: 'sign-01', purpose: '霓虹招牌', color: '#efcf3f', radius: 3, intensity: 0.45, palettes: ['neon', 'cool', 'neutral'] }
  ];

  // 占位灰盒：与 M23 的缺资产占位同色，保证降级后仍是同一个世界
  const PLACEHOLDER = {
    surface: { top: '#6f7480', left: '#5d626c', right: '#494e57' },
    building: { top: '#7a7470', left: '#635e5a', right: '#4b4744' },
    prop: { top: '#8a8177', left: '#6f675f', right: '#544e48' }
  };

  // 资产视觉规格：颜色取自 demo/js/assets.js 的程序化占位件；
  // palette 是它天然所属的色板，wear 是磨损敏感度（0=耐旧，1=一碰就旧）。
  // light:true 的件必须同时出现在 LIGHT_SOURCES，自检会逐项核对。
  const ASSET_VISUAL = {
    'plaza-01':   { kind: 'surface',  palette: 'neutral', wear: 0.6, top: '#b3ab9d', left: '#a0968a', right: '#8b8176' },
    'grass-01':   { kind: 'surface',  palette: 'cool',    wear: 0.5, top: '#5f7a52', left: '#54704a', right: '#475f3e' },
    'water-01':   { kind: 'surface',  palette: 'cool',    wear: 0.0, top: '#3f6f86', left: '#376175', right: '#2f5466' },
    'res-01':     { kind: 'building', palette: 'warm',    wear: 0.8, top: '#e3d6c1', left: '#b9a888', right: '#8c7a60' },
    'res-02':     { kind: 'building', palette: 'warm',    wear: 0.8, top: '#dccdb6', left: '#b0a084', right: '#847460' },
    'shop-01':    { kind: 'building', palette: 'cool',    wear: 0.7, top: '#cdd8e4', left: '#a3b1c1', right: '#77879a' },
    'tower-01':   { kind: 'building', palette: 'neutral', wear: 0.6, top: '#cfe0d8', left: '#a7bdb3', right: '#77897f' },
    'tree-01':    { kind: 'prop',     palette: 'cool',    wear: 0.4, top: '#8fbf7a', left: '#6a9a58', right: '#4d7540' },
    'lamp-01':    { kind: 'prop',     palette: 'warm',    wear: 0.5, light: true, top: '#f4e6a8', left: '#cfc38c', right: '#9b9066' },
    'bench-01':   { kind: 'prop',     palette: 'warm',    wear: 0.9, top: '#b98f5e', left: '#94714a', right: '#6f5537' },
    'sign-01':    { kind: 'prop',     palette: 'neutral', wear: 0.5, light: true, top: '#efcf3f', left: '#c9ab35', right: '#9b8228' },
    'npc-res':    { kind: 'prop',     palette: 'warm',    wear: 0.0, top: '#e8c9a0', left: '#c9a780', right: '#9b7f60' },
    'npc-shop':   { kind: 'prop',     palette: 'warm',    wear: 0.0, top: '#f0d9b5', left: '#cfb894', right: '#a08e70' },
    'npc-bot':    { kind: 'prop',     palette: 'cool',    wear: 0.0, top: '#bcd7e0', left: '#9dbac4', right: '#76919a' },
    'npc-walker': { kind: 'prop',     palette: 'neutral', wear: 0.0, top: '#d6c7e0', left: '#b6a7c0', right: '#8a7d96' },
    'bed-01':     { kind: 'prop',     palette: 'warm',    wear: 0.7, top: '#d8c7b0', left: '#b8a790', right: '#8a7c68' },
    'table-01':   { kind: 'prop',     palette: 'warm',    wear: 0.8, top: '#c9a878', left: '#a98a60', right: '#7d6544' },
    'chair-01':   { kind: 'prop',     palette: 'warm',    wear: 0.8, top: '#b08a5e', left: '#906f48', right: '#6a5234' },
    'cabinet-01': { kind: 'prop',     palette: 'warm',    wear: 0.7, top: '#a8835a', left: '#886646', right: '#634a32' },
    'shelf-01':   { kind: 'prop',     palette: 'warm',    wear: 0.7, top: '#9a7a52', left: '#7a5e3e', right: '#58442c' },
    'lamp-02':    { kind: 'prop',     palette: 'warm',    wear: 0.4, light: true, top: '#f2e3a8', left: '#cbbd85', right: '#9a8f63' },
    'rug-01':     { kind: 'prop',     palette: 'warm',    wear: 0.9, top: '#a86a6a', left: '#885254', right: '#683c3e' },
    'plant-01':   { kind: 'prop',     palette: 'cool',    wear: 0.3, top: '#7fa86a', left: '#5f8a4e', right: '#456639' }
  };

  const PALETTE_MAP = Object.create(null);
  for (let i = 0; i < PALETTES.length; i++) PALETTE_MAP[PALETTES[i].id] = PALETTES[i];

  const LIGHT_MAP = Object.create(null);
  for (let i = 0; i < LIGHT_SOURCES.length; i++) LIGHT_MAP[LIGHT_SOURCES[i].id] = LIGHT_SOURCES[i];

  // 没有视觉规格、但 id 看起来像灯：按「未入白名单」点名，而不是默默降级
  const EMISSIVE_ID = /(^|[-_])(lamp|light|lantern|beacon|neon|glow|bulb)([-_]|$)/i;

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function deepClone(v) {
    return JSON.parse(JSON.stringify(v));
  }

  function isHex(value) {
    return typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value);
  }

  function parseHex(hex) {
    if (!isHex(hex)) return null;
    const n = parseInt(hex.slice(1), 16);
    return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 };
  }

  function toHex(c) {
    function one(v) {
      const n = Math.max(0, Math.min(255, Math.round(v)));
      const s = n.toString(16);
      return s.length === 1 ? '0' + s : s;
    }
    return '#' + one(c.r) + one(c.g) + one(c.b);
  }

  function mixHex(a, b, t) {
    const ca = parseHex(a);
    const cb = parseHex(b);
    if (!ca || !cb) return isHex(a) ? a : b;
    const f = Math.max(0, Math.min(1, t));
    return toHex({
      r: ca.r + (cb.r - ca.r) * f,
      g: ca.g + (cb.g - ca.g) * f,
      b: ca.b + (cb.b - ca.b) * f
    });
  }

  function toneHex(hex, wear, sensitivity) {
    const c = parseHex(hex);
    if (!c) return hex;
    const w = wear || WEAR_LEVELS[0];
    const s = typeof sensitivity === 'number' && sensitivity >= 0 && sensitivity <= 1 ? sensitivity : 1;
    const scale = 0.5 + 0.5 * s;
    const luma = 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b;
    const d = (w.desaturate || 0) * scale;
    const k = 1 - (w.darken || 0) * scale;
    return toHex({
      r: (c.r + (luma - c.r) * d) * k,
      g: (c.g + (luma - c.g) * d) * k,
      b: (c.b + (luma - c.b) * d) * k
    });
  }

  function applyWear(colors, wear, sensitivity) {
    return {
      top: toneHex(colors.top, wear, sensitivity),
      left: toneHex(colors.left, wear, sensitivity),
      right: toneHex(colors.right, wear, sensitivity)
    };
  }

  function issue(code, level, msg, path) {
    const out = { code: code, level: level, msg: msg };
    if (path) out.path = path;
    return out;
  }

  function error(code, msg, path) { return issue(code, 'error', msg, path); }
  function warn(code, msg, path) { return issue(code, 'warn', msg, path); }

  function findPalette(id) {
    return typeof id === 'string' && PALETTE_MAP[id] ? PALETTE_MAP[id] : null;
  }

  function visualOf(id) {
    return typeof id === 'string' && hasOwn(ASSET_VISUAL, id) ? ASSET_VISUAL[id] : null;
  }

  function paletteAccepts(paletteId, itemPalette) {
    const p = findPalette(paletteId);
    if (!p || typeof itemPalette !== 'string') return false;
    return p.accept.indexOf(itemPalette) >= 0;
  }

  function palettes() {
    return deepClone(PALETTES);
  }

  function paletteOf(id) {
    const p = findPalette(id);
    return p ? deepClone(p) : null;
  }

  function wearLevels() {
    return deepClone(WEAR_LEVELS);
  }

  function lightSources() {
    return deepClone(LIGHT_SOURCES);
  }

  function isEmissiveId(id) {
    return typeof id === 'string' && EMISSIVE_ID.test(id);
  }

  /**
   * 光源解析：不发光返回 null；发光但不在本世界白名单返回 { ok:false, reason }。
   * 调用方拿到 ok:false 时应熄灭 glow，而不是把整件资产藏掉。
   */
  function lightFor(assetId, paletteId) {
    const v = visualOf(assetId);
    if (!v || !v.light) return null;
    const src = LIGHT_MAP[assetId];
    const palette = typeof paletteId === 'string' ? paletteId : '';
    if (!src) {
      return { ok: false, id: assetId, palette: palette, reason: 'not-whitelisted' };
    }
    if (src.palettes.indexOf(palette) < 0) {
      return { ok: false, id: assetId, palette: palette, reason: 'palette' };
    }
    return {
      ok: true,
      id: assetId,
      palette: palette,
      purpose: src.purpose,
      color: src.color,
      radius: src.radius,
      intensity: src.intensity
    };
  }

  function normalizeWear(value) {
    if (typeof value === 'string') {
      const i = WEAR_IDS.indexOf(value);
      return i >= 0 ? i : null;
    }
    if (typeof value === 'number' && isFinite(value)) {
      if (Number.isInteger(value) && value >= 0 && value <= 3) return value;
      if (value >= 0 && value <= 1) {
        if (value < 0.25) return 0;
        if (value < 0.5) return 1;
        if (value < 0.75) return 2;
        return 3;
      }
    }
    return null;
  }

  function wearForOpt(value) {
    if (value === undefined || value === null) return WEAR_LEVELS[0];
    const idx = normalizeWear(value);
    return idx === null ? WEAR_LEVELS[0] : WEAR_LEVELS[idx];
  }

  function wearCopy(level) {
    const w = level || WEAR_LEVELS[0];
    return {
      id: w.id,
      label: w.label,
      index: w.index,
      darken: w.darken,
      desaturate: w.desaturate,
      roughness: w.roughness
    };
  }

  function earliestAt(plot) {
    const h = Array.isArray(plot && plot.history) ? plot.history : [];
    let createAt = null;
    let anyAt = null;
    for (let i = 0; i < h.length; i++) {
      const e = h[i];
      if (!e || typeof e.at !== 'number' || !isFinite(e.at) || e.at < 0) continue;
      if (e.action === 'create' && (createAt === null || e.at < createAt)) createAt = e.at;
      if (anyAt === null || e.at < anyAt) anyAt = e.at;
    }
    return createAt !== null ? createAt : anyAt;
  }

  /**
   * 磨损推算：显式指定（opts.wear / plot.extensions.wear）优先，其次按年轮最早一笔的年龄。
   * 返回固定形状；不可识别的显式值返回 ok:false（调用方报 V405），绘制仍回落到新成。
   */
  function wearOf(plot, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    let raw;
    let source = 'default';
    if (o.wear !== undefined && o.wear !== null) {
      raw = o.wear;
      source = 'opts';
    } else if (isPlainObject(plot) && isPlainObject(plot.extensions) && plot.extensions.wear !== undefined) {
      raw = plot.extensions.wear;
      source = 'extensions';
    }
    if (raw !== undefined && raw !== null) {
      const idx = normalizeWear(raw);
      if (idx === null) {
        const w = WEAR_LEVELS[0];
        return {
          ok: false, code: 'E_WEAR', raw: raw, source: source,
          id: '', label: '', index: 0, age: 0,
          darken: w.darken, desaturate: w.desaturate, roughness: w.roughness
        };
      }
      const w = WEAR_LEVELS[idx];
      return {
        ok: true, code: 'OK', raw: raw, source: source,
        id: w.id, label: w.label, index: w.index, age: 0,
        darken: w.darken, desaturate: w.desaturate, roughness: w.roughness
      };
    }
    const now = typeof o.now === 'number' && isFinite(o.now) ? o.now : Date.now();
    const at = earliestAt(plot);
    const age = at === null ? 0 : Math.max(0, now - at);
    let idx = 0;
    for (let i = 0; i < WEAR_LEVELS.length; i++) {
      if (age >= WEAR_LEVELS[i].ageMin) idx = i;
    }
    const w = WEAR_LEVELS[idx];
    return {
      ok: true, code: 'OK', raw: null, source: 'age',
      id: w.id, label: w.label, index: w.index, age: age,
      darken: w.darken, desaturate: w.desaturate, roughness: w.roughness
    };
  }

  function flattenItems(plot) {
    const out = [];
    const content = Array.isArray(plot && plot.content) ? plot.content : [];
    for (let i = 0; i < content.length; i++) {
      out.push({ item: content[i], path: 'content[' + i + ']', where: 'plot' });
    }
    const rooms = isPlainObject(plot && plot.rooms) ? plot.rooms : {};
    const keys = Object.keys(rooms);
    for (let k = 0; k < keys.length; k++) {
      const room = rooms[keys[k]];
      if (!isPlainObject(room)) continue;
      const items = Array.isArray(room.items) ? room.items : [];
      for (let i = 0; i < items.length; i++) {
        out.push({ item: items[i], path: 'rooms.' + keys[k] + '.items[' + i + ']', where: 'room' });
      }
    }
    return out;
  }

  function report(plot, palette, wear, issues, count) {
    const errors = issues.filter(function (i) { return i.level === 'error'; });
    const warns = issues.filter(function (i) { return i.level === 'warn'; });
    return {
      ok: errors.length === 0,
      code: errors.length === 0 ? 'OK' : 'E_AXIOM',
      plotId: (plot && typeof plot.id === 'string') ? plot.id : '(无 id)',
      palette: palette || '',
      wear: wear && wear.id ? wear.id : '',
      items: count || 0,
      issues: issues,
      errors: errors,
      warns: warns
    };
  }

  /**
   * 视觉公理校验：只抓「世界级非法」，风格越界统一给 warn 并交给运行时降级。
   *   V401 地块色板不在白名单（error）
   *   V402 内容项色板不在白名单（error）
   *   V403 色板越界（warn，运行时重着色）
   *   V404 光源越界（warn，运行时熄灯）
   *   V405 磨损档位不可识别（error）
   *   V406 资产没有视觉规格（warn，运行时灰盒）
   */
  function check(plot, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const issues = [];
    if (!isPlainObject(plot)) {
      issues.push(error('V401', '地块必须是对象', 'plot'));
      return report(plot, '', null, issues, 0);
    }

    const palette = typeof plot.palette === 'string' ? plot.palette : '';
    if (PALETTE_IDS.indexOf(palette) < 0) {
      issues.push(error('V401', '地块色板不在白名单：' + (palette || '(缺失)')
        + '（白名单 ' + PALETTE_IDS.join('/') + '）', 'palette'));
    }

    const wear = wearOf(plot, o);
    if (!wear.ok) {
      issues.push(error('V405', '磨损档位不可识别：' + String(wear.raw)
        + '（可用 ' + WEAR_IDS.join('/') + ' 或 0~3）', 'wear'));
    }

    const flat = flattenItems(plot);
    for (let i = 0; i < flat.length; i++) {
      const c = flat[i].item;
      const at = flat[i].path;
      if (!isPlainObject(c)) {
        issues.push(error('V406', '内容项必须是对象', at));
        continue;
      }

      const asset = typeof c.asset === 'string' ? c.asset : '';
      const visual = asset ? visualOf(asset) : null;

      if (asset && !visual) {
        issues.push(warn('V406', '资产没有视觉规格，运行时降级为灰盒：' + asset, at + '.asset'));
      }

      let itemPalette = '';
      if (c.palette !== undefined) {
        if (typeof c.palette !== 'string' || PALETTE_IDS.indexOf(c.palette) < 0) {
          issues.push(error('V402', '内容项色板不在白名单：' + String(c.palette), at + '.palette'));
        } else {
          itemPalette = c.palette;
        }
      }

      const natural = visual ? visual.palette : '';
      const effective = itemPalette || natural;
      if (effective && PALETTE_IDS.indexOf(palette) >= 0 && !paletteAccepts(palette, effective)) {
        const p = findPalette(palette);
        issues.push(warn('V403', '色板越界：' + effective + ' 不在 ' + (p ? p.name : palette)
          + '（' + palette + '）的相容色板，运行时重着色', at + (itemPalette ? '.palette' : '.asset')));
      }

      if (asset) {
        const light = lightFor(asset, palette);
        if (light && !light.ok) {
          issues.push(warn('V404', '光源越界：' + asset + ' 不在 ' + palette
            + ' 的光源白名单（' + light.reason + '），运行时熄灯', at + '.asset'));
        } else if (!visual && isEmissiveId(asset)) {
          issues.push(warn('V404', '光源未入白名单：' + asset
            + '（先登记视觉规格与光源白名单），运行时按灰盒处理', at + '.asset'));
        }
      }
    }

    return report(plot, palette, wear, issues, flat.length);
  }

  /**
   * 校验输入：plugin() 可直接并入 validate-plot 的 plugins 数组。
   * 规则码 V400；不写进默认 PLUGIN_FILES，旧用例零影响。
   */
  function plugin(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    return {
      id: 'axiom',
      rules: [
        {
          code: 'V400',
          check: function (plot) {
            return check(plot, o).issues;
          }
        }
      ]
    };
  }

  function hiddenResult(id, code, wear) {
    return {
      ok: false, code: code || 'AX_HIDDEN', level: 'hidden', id: id || '', kind: '',
      colors: null, glow: null, wear: wearCopy(wear), placeholder: false, degraded: true
    };
  }

  function colorBlock(v) {
    return { top: v.top, left: v.left, right: v.right };
  }

  /**
   * 单件资产降级：exact → palette → light-off → placeholder → hidden。
   * 返回可直接交给绘制的 { colors, glow, wear }，不改入参。
   */
  function resolve(item, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const palette = PALETTE_IDS.indexOf(o.palette) >= 0 ? o.palette : 'neutral';
    const wear = wearForOpt(o.wear);

    if (!isPlainObject(item)) return hiddenResult('', 'AX_HIDDEN', wear);
    const id = typeof item.asset === 'string' ? item.asset : '';
    if (!id) return hiddenResult('', 'AX_HIDDEN', wear);

    const visual = visualOf(id);
    const kind = KINDS.indexOf(item.kind) >= 0 ? item.kind : (visual ? visual.kind : 'prop');

    if (!visual) {
      if (o.allowPlaceholder === false) return hiddenResult(id, 'AX_HIDDEN', wear);
      const base = PLACEHOLDER[kind] || PLACEHOLDER.prop;
      return {
        ok: true, code: 'AX_PLACEHOLDER', level: 'placeholder', id: id, kind: kind,
        colors: applyWear(colorBlock(base), wear, 1),
        glow: null, wear: wearCopy(wear), placeholder: true, degraded: true
      };
    }

    const itemPalette = (typeof item.palette === 'string' && PALETTE_IDS.indexOf(item.palette) >= 0)
      ? item.palette : visual.palette;
    let level = 'exact';
    let code = 'AX_EXACT';
    let colors = colorBlock(visual);

    if (itemPalette && !paletteAccepts(palette, itemPalette)) {
      const p = findPalette(palette);
      const wash = p ? p.wash : '#b3ab9d';
      colors = {
        top: mixHex(colors.top, wash, 0.45),
        left: mixHex(colors.left, wash, 0.45),
        right: mixHex(colors.right, wash, 0.45)
      };
      level = 'palette';
      code = 'AX_PALETTE';
    }

    colors = applyWear(colors, wear, visual.wear);

    let glow = null;
    if (visual.light) {
      const light = lightFor(id, palette);
      if (light && light.ok) {
        glow = { color: light.color, radius: light.radius, intensity: light.intensity };
      } else if (level === 'exact') {
        level = 'light-off';
        code = 'AX_LIGHT_OFF';
      }
    }

    return {
      ok: true, code: code, level: level, id: id, kind: kind,
      colors: colors, glow: glow, wear: wearCopy(wear),
      placeholder: false, degraded: level !== 'exact'
    };
  }

  /**
   * 整块地降级：content + 各房间 items 一起算，返回逐件结果与档位计数。
   * 地块色板非法时回落到 neutral；磨损按地块年龄推算（也可 opts.wear 显式覆盖）。
   */
  function resolveAll(plot, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    let palette = 'neutral';
    if (PALETTE_IDS.indexOf(o.palette) >= 0) palette = o.palette;
    else if (isPlainObject(plot) && PALETTE_IDS.indexOf(plot.palette) >= 0) palette = plot.palette;

    let wearId = o.wear;
    if (wearId === undefined || wearId === null) {
      const w = wearOf(plot, { now: o.now });
      wearId = w.ok ? w.id : 'fresh';
    }
    const wear = wearForOpt(wearId);

    const flat = flattenItems(plot);
    const items = [];
    const counts = { exact: 0, palette: 0, lightOff: 0, placeholder: 0, hidden: 0 };
    for (let i = 0; i < flat.length; i++) {
      const res = resolve(flat[i].item, {
        palette: palette,
        wear: wear.id,
        allowPlaceholder: o.allowPlaceholder
      });
      items.push({
        path: flat[i].path,
        where: flat[i].where,
        ok: res.ok,
        code: res.code,
        level: res.level,
        id: res.id,
        kind: res.kind,
        colors: res.colors,
        glow: res.glow,
        placeholder: res.placeholder
      });
      if (res.level === 'exact') counts.exact++;
      else if (res.level === 'palette') counts.palette++;
      else if (res.level === 'light-off') counts.lightOff++;
      else if (res.level === 'placeholder') counts.placeholder++;
      else counts.hidden++;
    }

    const total = items.length;
    return {
      ok: counts.hidden === 0,
      code: counts.hidden === 0 ? 'OK' : 'E_AXIOM_DEGRADED',
      palette: palette,
      wear: wear.id,
      total: total,
      counts: counts,
      degraded: total - counts.exact,
      items: items
    };
  }

  function collectKeys(input) {
    if (!input) return null;
    if (Array.isArray(input)) return input.slice();
    if (typeof input.forEach === 'function') {
      const out = [];
      input.forEach(function (value, key) {
        out.push(typeof key === 'string' ? key : value);
      });
      return out;
    }
    return null;
  }

  /**
   * 表自检：色板 / 磨损 / 光源 / 资产视觉规格彼此自洽；
   * 传入资产 id 集合（数组 / Set / Map）时，再与注册表逐项对账。
   */
  function selfCheck(assetIds) {
    const issues = [];

    for (let i = 0; i < PALETTES.length; i++) {
      const p = PALETTES[i];
      if (!p.name) issues.push(error('X405', '色板缺少名称：' + p.id, 'palette'));
      if (PALETTE_IDS.indexOf(p.id) !== i) issues.push(error('X405', '色板顺序与白名单不一致：' + p.id, 'palette'));
      if (!isHex(p.base) || !isHex(p.light) || !isHex(p.shade) || !isHex(p.wash) || !isHex(p.accent)) {
        issues.push(error('X405', '色板颜色非法：' + p.id, 'palette'));
      }
      if (!Array.isArray(p.accept) || p.accept.indexOf(p.id) < 0) {
        issues.push(error('X405', '色板相容清单缺少自身：' + p.id, 'palette'));
      }
    }

    for (let i = 0; i < WEAR_LEVELS.length; i++) {
      const w = WEAR_LEVELS[i];
      if (w.id !== WEAR_IDS[i] || w.index !== i) {
        issues.push(error('X405', '磨损档位顺序不对：' + w.id, 'wear'));
      }
      if (w.darken < 0 || w.darken > 1 || w.desaturate < 0 || w.desaturate > 1) {
        issues.push(error('X405', '磨损强度越界：' + w.id, 'wear'));
      }
      if (i > 0 && w.ageMin <= WEAR_LEVELS[i - 1].ageMin) {
        issues.push(error('X405', '磨损年龄门槛未递增：' + w.id, 'wear'));
      }
    }

    for (let i = 0; i < LIGHT_SOURCES.length; i++) {
      const src = LIGHT_SOURCES[i];
      const v = visualOf(src.id);
      if (!v || !v.light) {
        issues.push(error('X404', '光源白名单里的件没有视觉规格 / 未标记发光：' + src.id, 'light'));
      }
      if (!isHex(src.color) || !(src.radius > 0) || !(src.intensity >= 0 && src.intensity <= 1)) {
        issues.push(error('X404', '光源参数非法：' + src.id, 'light'));
      }
      if (!Array.isArray(src.palettes) || !src.palettes.length) {
        issues.push(error('X404', '光源没有可用色板：' + src.id, 'light'));
      } else {
        for (let k = 0; k < src.palettes.length; k++) {
          if (PALETTE_IDS.indexOf(src.palettes[k]) < 0) {
            issues.push(error('X404', '光源引用了未知色板：' + src.id + '/' + src.palettes[k], 'light'));
          }
        }
      }
    }

    const visualIds = Object.keys(ASSET_VISUAL);
    for (let i = 0; i < visualIds.length; i++) {
      const id = visualIds[i];
      const v = ASSET_VISUAL[id];
      if (KINDS.indexOf(v.kind) < 0) issues.push(error('X403', '视觉规格 kind 非法：' + id, 'assets'));
      if (PALETTE_IDS.indexOf(v.palette) < 0) issues.push(error('X403', '视觉规格色板非法：' + id, 'assets'));
      if (!isHex(v.top) || !isHex(v.left) || !isHex(v.right)) {
        issues.push(error('X403', '视觉规格颜色非法：' + id, 'assets'));
      }
      if (typeof v.wear !== 'number' || v.wear < 0 || v.wear > 1) {
        issues.push(error('X403', '视觉规格磨损敏感度越界：' + id, 'assets'));
      }
      if (v.light && !LIGHT_MAP[id]) {
        issues.push(error('X404', '发光件不在光源白名单：' + id, 'light'));
      }
      if (!v.light && LIGHT_MAP[id]) {
        issues.push(error('X404', '光源白名单里的件未标记发光：' + id, 'light'));
      }
    }

    const keys = collectKeys(assetIds);
    if (keys) {
      const set = new Set(keys);
      for (let i = 0; i < keys.length; i++) {
        if (!hasOwn(ASSET_VISUAL, keys[i])) {
          issues.push(error('X401', '缺少视觉规格：' + keys[i], 'assets'));
        }
      }
      for (let i = 0; i < visualIds.length; i++) {
        if (!set.has(visualIds[i])) {
          issues.push(error('X402', '视觉表引用了未登记资产：' + visualIds[i], 'assets'));
        }
      }
    }

    const errors = issues.filter(function (it) { return it.level === 'error'; });
    return {
      ok: errors.length === 0,
      code: errors.length === 0 ? 'OK' : 'E_SELFCHECK',
      assets: visualIds.length,
      palettes: PALETTES.length,
      lights: LIGHT_SOURCES.length,
      issues: issues
    };
  }

  function summary(id) {
    const p = findPalette(id);
    if (!p) return '';
    const lights = [];
    for (let i = 0; i < LIGHT_SOURCES.length; i++) {
      if (LIGHT_SOURCES[i].palettes.indexOf(p.id) >= 0) lights.push(LIGHT_SOURCES[i].id);
    }
    return p.name + ' · ' + p.id + ' · 相容 ' + p.accept.join('/')
      + ' · 光源 ' + (lights.length ? lights.join('/') : '无');
  }

  return {
    SCHEMA: SCHEMA,
    PALETTE_IDS: PALETTE_IDS,
    WEAR_IDS: WEAR_IDS,
    KINDS: KINDS,
    ASSET_VISUAL: ASSET_VISUAL,
    palettes: palettes,
    paletteOf: paletteOf,
    wearLevels: wearLevels,
    lightSources: lightSources,
    lightFor: lightFor,
    isEmissiveId: isEmissiveId,
    paletteAccepts: paletteAccepts,
    wearOf: wearOf,
    check: check,
    plugin: plugin,
    resolve: resolve,
    resolveAll: resolveAll,
    selfCheck: selfCheck,
    summary: summary,
    format: summary
  };
});
