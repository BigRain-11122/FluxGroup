/* plot-version-fallback.js — M26 版本降级（锁内回退 + 五级降级；浏览器 / Node 同源）
 *
 * 与 M10 分发层 / M23 运行时降级的差别：
 *   - M10 只看「本地有没有这件资产」，M23 只看「运行时能不能画出来」；
 *   - 本层多一维「版本」：世界锁（M25）钉住某件资产的哈希后，先找锁定版本
 *     （哪怕本地已经加载了更新的版本），找到才算 exact（rolledBack=真）；
 *     找不到才按 stale → alias → placeholder → hidden 逐级退。
 *
 * 五级：
 *   exact       与锁定哈希（或 ref.hash）一致；可来自已加载内容或历史版本池
 *   stale       同 id 只有别的版本（本地更新 / 锁内版本已不可得），带 target 与 hash
 *   alias       同 kind + 同 tiles 的官方别名件（地块引用不参与别名）
 *   placeholder 按尺寸生成的灰盒占位
 *   hidden      不允许占位或编号非法时彻底不画
 *
 * 本层不碰 DOM、不读文件；锁 / 注册表 / 内容池 / 历史版本全部由调用方注入。
 */
(function (root, factory) {
  const isNode = typeof module === 'object' && module && module.exports;
  const deps = isNode
    ? { dist: require('./plot-distribution.js') }
    : (root && root.UGC ? { dist: root.UGC.plotDistribution || null } : null);
  const api = factory(deps);
  if (isNode) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotVersionFallback = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (DEPS) {
  'use strict';

  const D = DEPS && DEPS.dist;
  const VERSION = 1;
  const SCHEMA = 'flux.versionfallback/1';
  const LEVELS = ['exact', 'stale', 'alias', 'placeholder', 'hidden'];
  const MAX_TILES = 8;

  // 缺件门槛沿用 M10 / M23：>20% 打水印，>60% 降 LOD
  const WARN_RATIO = 0.2;
  const COARSE_RATIO = 0.6;

  const ASSET_ID_SOURCE = D ? D.ASSET_ID_SOURCE : '^[a-z0-9][a-z0-9_-]{0,63}$';
  const ASSET_ID_RE = new RegExp(ASSET_ID_SOURCE);
  const PLOT_ID_SOURCE = D ? D.ID_SOURCE : '^[a-z0-9-]+/p-[0-9]{4}$';
  const PLOT_ID_RE = new RegExp(PLOT_ID_SOURCE);
  const VERSION_RE = D ? D.VERSION_RE : new RegExp('^v1-[0-9a-f]{16}$');

  const CODE = {
    OK: 'OK',
    EXACT: 'EXACT',
    STALE: 'STALE',
    ALIAS: 'ALIAS',
    PLACEHOLDER: 'PLACEHOLDER',
    HIDDEN: 'HIDDEN',
    DRIFT: 'DRIFT',
    ISSUES: 'ISSUES',
    E_REF: 'E_REF',
    E_ID: 'E_ID',
    E_DIST: 'E_DIST',
    E_LOCK: 'E_LOCK'
  };

  const PLACEHOLDER = {
    surface: { w: 3, d: 3, h: 0, top: '#6f7480', left: '#5d626c', right: '#494e57' },
    building: { w: 2, d: 2, h: 2, top: '#7a7470', left: '#635e5a', right: '#4b4744' },
    prop: { w: 1, d: 1, h: 1, top: '#8a8177', left: '#6f675f', right: '#544e48' }
  };
  const KIND_LABEL = { surface: '地面', building: '建筑', prop: '道具' };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function validHash(v) {
    return typeof v === 'string' && VERSION_RE.test(v);
  }

  /** 归一到三种可绘制类型；未知 / plot 一律按道具处理（占位尺寸仍可读）。 */
  function kindOf(ref) {
    const raw = isPlainObject(ref) ? String(ref.kind || '').toLowerCase() : '';
    if (raw === 'surface' || raw === 'ground' || raw === 'tile') return 'surface';
    if (raw === 'building' || raw === 'house') return 'building';
    return 'prop';
  }

  function refKindOf(ref) {
    return isPlainObject(ref) && typeof ref.kind === 'string' ? ref.kind.toLowerCase() : '';
  }

  function tilesOf(ref) {
    if (!isPlainObject(ref) || !Array.isArray(ref.tiles) || ref.tiles.length < 2) return null;
    const w = ref.tiles[0];
    const d = ref.tiles[1];
    if (!Number.isInteger(w) || !Number.isInteger(d) || w < 1 || d < 1) return null;
    return [Math.min(MAX_TILES, w), Math.min(MAX_TILES, d)];
  }

  /** 资产池输入：数组 / 注册表 / id→资产 / id→[资产版本…]（数组按旧→新排，末位为最新）。 */
  function indexPool(input) {
    const out = new Map();
    function add(asset, key) {
      if (!isPlainObject(asset)) return;
      const id = typeof asset.id === 'string' && asset.id
        ? asset.id
        : (typeof key === 'string' && key ? key : '');
      if (!ASSET_ID_RE.test(id)) return;
      const shaped = id === asset.id ? asset : Object.assign({}, asset, { id: id });
      const hash = D ? D.assetHash(shaped) : null;
      if (!hash) return;
      const list = out.get(id) || [];
      for (let i = 0; i < list.length; i++) if (list[i].hash === hash) return;
      list.push({ hash: hash, asset: shaped });
      out.set(id, list);
    }
    if (Array.isArray(input)) {
      for (let i = 0; i < input.length; i++) add(input[i]);
      return out;
    }
    if (!isPlainObject(input) || Array.isArray(input.assets)) {
      const list = isPlainObject(input) && Array.isArray(input.assets) ? input.assets : [];
      for (let i = 0; i < list.length; i++) add(list[i]);
      return out;
    }
    for (const key of Object.keys(input).sort()) {
      const value = input[key];
      if (Array.isArray(value)) {
        for (let i = 0; i < value.length; i++) add(value[i], key);
      } else {
        add(value, key);
      }
    }
    return out;
  }

  /** 已加载内容：ctx.local（id→哈希）+ ctx.assets（数组 / 注册表 / id→资产）。 */
  function liveIndex(ctx) {
    const c = isPlainObject(ctx) ? ctx : {};
    const map = new Map();
    const assets = new Map();
    const input = c.assets;
    let list = null;
    if (Array.isArray(input)) list = input;
    else if (isPlainObject(input) && Array.isArray(input.assets)) list = input.assets;
    if (list) {
      for (let i = 0; i < list.length; i++) {
        const a = list[i];
        if (isPlainObject(a) && typeof a.id === 'string' && a.id) assets.set(a.id, a);
      }
    } else if (isPlainObject(input)) {
      for (const key of Object.keys(input).sort()) {
        const v = input[key];
        if (!isPlainObject(v)) continue;
        if (typeof v.id === 'string' && v.id) assets.set(v.id, v);
        else if (ASSET_ID_RE.test(key)) assets.set(key, Object.assign({ id: key }, v));
      }
    }

    const local = isPlainObject(c.local) ? c.local : null;
    if (local) {
      for (const id of Object.keys(local).sort()) {
        const hash = local[id];
        if (!ASSET_ID_RE.test(id) || !validHash(hash)) continue;
        map.set(id, { hash: hash, asset: assets.get(id) || null });
      }
    }
    for (const [id, asset] of assets) {
      if (map.has(id)) continue;
      const hash = D ? D.assetHash(asset) : null;
      if (hash) map.set(id, { hash: hash, asset: asset });
    }
    return map;
  }

  function indices(ctx) {
    const c = isPlainObject(ctx) ? ctx : {};
    return {
      live: c._live instanceof Map ? c._live : liveIndex(c),
      pool: c._pool instanceof Map
        ? c._pool
        : indexPool(c.history !== undefined ? c.history : c.pool)
    };
  }

  function pinnedHashOf(lock, id) {
    if (!isPlainObject(lock)) return null;
    const maps = [lock.assets, lock.plots];
    for (let i = 0; i < maps.length; i++) {
      const map = maps[i];
      if (!isPlainObject(map) || !hasOwn(map, id)) continue;
      if (validHash(map[id])) return map[id];
    }
    return null;
  }

  function aliasOf(ref, id, ctx) {
    const kind = kindOf(ref);
    const tiles = tilesOf(ref);
    if (!tiles) return null;
    const key = kind + ':' + tiles[0] + 'x' + tiles[1];

    if (isPlainObject(ctx.aliases)) {
      const hit = ctx.aliases[key];
      if (typeof hit === 'string' && ASSET_ID_RE.test(hit) && hit !== id) return hit;
    }

    const registry = ctx.registry;
    let list = null;
    if (Array.isArray(registry)) list = registry;
    else if (isPlainObject(registry) && Array.isArray(registry.assets)) list = registry.assets;
    if (!list) return null;

    for (let i = 0; i < list.length; i++) {
      const a = list[i];
      if (!isPlainObject(a) || typeof a.id !== 'string' || a.id === id) continue;
      if (!ASSET_ID_RE.test(a.id)) continue;
      if (kindOf(a) !== kind) continue;
      const at = tilesOf(a);
      if (!at || at[0] !== tiles[0] || at[1] !== tiles[1]) continue;
      return a.id;
    }
    return null;
  }

  function placeholderFor(id, kind, tiles) {
    const k = PLACEHOLDER[kind] ? kind : 'prop';
    const base = PLACEHOLDER[k];
    const size = tiles || [base.w, base.d];
    const w = Math.max(1, Math.min(MAX_TILES, size[0] || base.w));
    const d = Math.max(1, Math.min(MAX_TILES, size[1] || base.d));
    return {
      id: id,
      name: '占位 · ' + KIND_LABEL[k],
      kind: k,
      w: w,
      d: d,
      h: base.h,
      top: base.top,
      left: base.left,
      right: base.right,
      tiles: [w, d],
      placeholder: true,
      level: 'placeholder'
    };
  }

  const LEVEL_CODE = {
    exact: CODE.EXACT,
    stale: CODE.STALE,
    alias: CODE.ALIAS,
    placeholder: CODE.PLACEHOLDER,
    hidden: CODE.HIDDEN
  };

  function makeResult(level, id, patch) {
    const base = {
      ok: level !== 'hidden',
      code: LEVEL_CODE[level],
      level: level,
      id: id,
      kind: 'prop',
      asset: null,
      alias: null,
      hash: null,
      target: null,
      latest: null,
      stale: false,
      rolledBack: false,
      downgraded: level !== 'exact',
      missing: level === 'placeholder' || level === 'hidden',
      steps: [level]
    };
    return Object.assign(base, patch || {});
  }

  /**
   * 解析一条资产引用。ref = { id, kind?, tiles?, hash? }。
   * ctx = { lock, registry, aliases, assets, local, history|pool, allowPlaceholder }。
   * 永远返回同一形状，不抛错：{ ok, code, level, id, kind, asset, alias, hash,
   *   target, latest, stale, rolledBack, downgraded, missing, steps }。
   */
  function resolve(ref, ctx) {
    const c = isPlainObject(ctx) ? ctx : {};
    if (!isPlainObject(ref)) {
      return makeResult('hidden', '', { code: CODE.E_REF, steps: ['hidden'] });
    }
    const id = typeof ref.id === 'string' ? ref.id : '';
    const idRe = refKindOf(ref) === 'plot' ? PLOT_ID_RE : ASSET_ID_RE;
    if (!idRe.test(id)) {
      return makeResult('hidden', id, { code: CODE.E_ID, steps: ['hidden'] });
    }
    if (!D) {
      return makeResult('hidden', id, { code: CODE.E_DIST, steps: ['hidden'] });
    }

    const kind = kindOf(ref);
    const ix = indices(c);
    const liveHit = ix.live.get(id) || null;
    const versions = ix.pool.get(id) || [];
    const latestPool = versions.length ? versions[versions.length - 1] : null;
    const refHash = typeof ref.hash === 'string' && VERSION_RE.test(ref.hash) ? ref.hash : null;
    const target = pinnedHashOf(c.lock, id) || refHash;

    if (target) {
      if (liveHit && liveHit.hash === target) {
        return makeResult('exact', id, {
          kind: kind,
          asset: liveHit.asset,
          hash: liveHit.hash,
          target: target,
          latest: liveHit.hash,
          steps: ['exact']
        });
      }
      let pinned = null;
      for (let i = 0; i < versions.length; i++) {
        if (versions[i].hash === target) { pinned = versions[i]; break; }
      }
      if (pinned) {
        const latest = liveHit ? liveHit.hash : (latestPool ? latestPool.hash : target);
        return makeResult('exact', id, {
          kind: kind,
          asset: pinned.asset,
          hash: target,
          target: target,
          latest: latest,
          rolledBack: latest !== target,
          steps: ['exact', 'exact#pinned']
        });
      }
      const fallback = liveHit || latestPool;
      if (fallback) {
        return makeResult('stale', id, {
          kind: kind,
          asset: fallback.asset,
          hash: fallback.hash,
          target: target,
          latest: fallback.hash,
          stale: true,
          steps: ['exact', 'stale']
        });
      }
    } else {
      const hit = liveHit || latestPool;
      if (hit) {
        return makeResult('exact', id, {
          kind: kind,
          asset: hit.asset,
          hash: hit.hash,
          target: null,
          latest: hit.hash,
          steps: ['exact']
        });
      }
    }

    if (refKindOf(ref) !== 'plot') {
      const aliasId = aliasOf(ref, id, c);
      if (aliasId) {
        const aLive = ix.live.get(aliasId) || null;
        const aVers = ix.pool.get(aliasId) || [];
        const aHit = aLive || (aVers.length ? aVers[aVers.length - 1] : null);
        const latest = liveHit ? liveHit.hash : (latestPool ? latestPool.hash : null);
        return makeResult('alias', id, {
          kind: kind,
          asset: aHit ? aHit.asset : null,
          alias: aliasId,
          hash: aHit ? aHit.hash : null,
          target: target,
          latest: latest,
          steps: target ? ['exact', 'stale', 'alias'] : ['exact', 'alias']
        });
      }
    }

    if (c.allowPlaceholder !== false) {
      return makeResult('placeholder', id, {
        kind: kind,
        asset: placeholderFor(id, kind, tilesOf(ref)),
        target: target,
        latest: liveHit ? liveHit.hash : (latestPool ? latestPool.hash : null),
        steps: target ? ['exact', 'stale', 'alias', 'placeholder'] : ['exact', 'alias', 'placeholder']
      });
    }

    return makeResult('hidden', id, {
      kind: kind,
      target: target,
      steps: target ? ['exact', 'stale', 'alias', 'hidden'] : ['exact', 'alias', 'hidden']
    });
  }

  /** 批量解析：五级计数、回退数、缺失率与水印 / LOD 门槛。 */
  function resolveAll(refs, ctx) {
    const list = Array.isArray(refs) ? refs : [];
    const results = [];
    const counts = { exact: 0, stale: 0, alias: 0, placeholder: 0, hidden: 0 };
    let rolledBack = 0;
    let pinned = 0;

    for (let i = 0; i < list.length; i++) {
      const r = resolve(list[i], ctx);
      results.push(r);
      counts[r.level] += 1;
      if (r.rolledBack) rolledBack += 1;
      if (r.level === 'exact' && r.target && r.hash === r.target) pinned += 1;
    }

    const total = results.length;
    const missing = counts.placeholder + counts.hidden;
    const downgraded = counts.stale + counts.alias + counts.placeholder + counts.hidden;
    const missingRatio = total ? missing / total : 0;
    return {
      ok: true,
      code: CODE.OK,
      results: results,
      counts: counts,
      total: total,
      missing: missing,
      downgraded: downgraded,
      rolledBack: rolledBack,
      pinned: pinned,
      missingRatio: missingRatio,
      watermark: missingRatio > WARN_RATIO,
      lod: missingRatio > COARSE_RATIO ? 'coarse' : 'full'
    };
  }

  /** 锁内资产逐件对账：exact / rollback（历史池里有锁定版本）/ stale / missing。 */
  function pinReport(lock, opts) {
    if (!isPlainObject(lock) || !isPlainObject(lock.assets)) {
      return { ok: false, code: CODE.E_LOCK, rows: [], counts: { exact: 0, rollback: 0, stale: 0, missing: 0 } };
    }
    const ix = indices(opts);
    const rows = [];
    const counts = { exact: 0, rollback: 0, stale: 0, missing: 0 };

    for (const id of Object.keys(lock.assets).sort()) {
      const pin = lock.assets[id];
      const live = ix.live.get(id) || null;
      const versions = ix.pool.get(id) || [];
      let hasPinned = false;
      for (let i = 0; i < versions.length; i++) {
        if (versions[i].hash === pin) { hasPinned = true; break; }
      }
      let state;
      if (live && live.hash === pin) state = 'exact';
      else if (hasPinned) state = 'rollback';
      else if (live || versions.length) state = 'stale';
      else state = 'missing';
      counts[state] += 1;
      rows.push({
        id: id,
        pin: pin,
        live: live ? live.hash : null,
        hasPinned: hasPinned,
        state: state
      });
    }

    const ok = counts.rollback + counts.stale + counts.missing === 0;
    return {
      ok: ok,
      code: ok ? CODE.OK : CODE.DRIFT,
      rows: rows,
      counts: counts,
      total: rows.length,
      exact: counts.exact,
      rollback: counts.rollback,
      stale: counts.stale,
      missing: counts.missing
    };
  }

  /** 地块引用的资产：content 与 rooms[].items，顺序稳定并带位置标签。 */
  function refsOf(plot) {
    const out = [];
    if (!isPlainObject(plot)) return out;
    function push(item, where) {
      if (!isPlainObject(item) || typeof item.asset !== 'string' || !item.asset) return;
      out.push({
        id: item.asset,
        kind: typeof item.kind === 'string' ? item.kind : '',
        tiles: Array.isArray(item.tiles) ? item.tiles.slice(0, 2) : undefined,
        where: where
      });
    }
    if (Array.isArray(plot.content)) {
      for (let i = 0; i < plot.content.length; i++) push(plot.content[i], 'content[' + i + ']');
    }
    const rooms = isPlainObject(plot.rooms) ? plot.rooms : {};
    for (const key of Object.keys(rooms).sort()) {
      const room = rooms[key];
      if (!isPlainObject(room) || !Array.isArray(room.items)) continue;
      for (let i = 0; i < room.items.length; i++) push(room.items[i], 'rooms.' + key + '[' + i + ']');
    }
    return out;
  }

  function resolvePlot(plot, ctx) {
    const refs = refsOf(plot);
    const out = resolveAll(refs, ctx);
    out.refs = refs;
    return out;
  }

  /** 预先建索引的绑定解析器；同一批内容只扫一遍。 */
  function createResolver(opts) {
    const c = isPlainObject(opts) ? opts : {};
    const ix = indices(c);
    const bound = Object.assign({}, c, { _live: ix.live, _pool: ix.pool });
    return {
      resolve: function (ref) { return resolve(ref, bound); },
      resolveAll: function (refs) { return resolveAll(refs, bound); },
      pinReport: function (lock) { return pinReport(lock, bound); },
      resolvePlot: function (plot) { return resolvePlot(plot, bound); }
    };
  }

  function summary(input) {
    const r = isPlainObject(input) ? input : null;
    if (!r) return '';
    if (Array.isArray(r.rows)) {
      const c = r.counts || {};
      return '锁 ' + (r.total || 0) + ' 件 · 精确 ' + (c.exact || 0)
        + ' · 可回退 ' + (c.rollback || 0)
        + ' · 过期 ' + (c.stale || 0)
        + ' · 缺失 ' + (c.missing || 0);
    }
    if (Array.isArray(r.results)) {
      const c = r.counts || {};
      return '资产 ' + (r.total || 0) + ' 件 · 精确 ' + (c.exact || 0)
        + ' · 降级 ' + (r.downgraded || 0)
        + '（过期 ' + (c.stale || 0)
        + ' / 别名 ' + (c.alias || 0)
        + ' / 占位 ' + (c.placeholder || 0)
        + ' / 隐藏 ' + (c.hidden || 0) + '）'
        + (r.rolledBack ? ' · 回退 ' + r.rolledBack : '')
        + (r.lod === 'coarse' ? ' · 降 LOD' : '');
    }
    return '';
  }

  function validate(input) {
    const issues = [];
    function add(code, msg) { issues.push({ code: code, msg: msg }); }
    if (!isPlainObject(input)) {
      add('V201', '自检输入必须是对象');
      return { ok: false, code: CODE.ISSUES, issues: issues };
    }

    let resolved = null;
    if (input.refs !== undefined) {
      if (!Array.isArray(input.refs)) {
        add('V201', 'refs 必须是数组');
      } else {
        resolved = resolveAll(input.refs, input);
        for (let i = 0; i < resolved.results.length; i++) {
          const r = resolved.results[i];
          if (r.level === 'hidden') add('V202', '引用不可解析：' + (r.id || '?'));
        }
        if (resolved.lod === 'coarse') add('V204', '缺件率超过 60% · 已降 LOD');
      }
    }

    if (input.lock !== undefined) {
      if (!isPlainObject(input.lock) || !isPlainObject(input.lock.assets)) {
        add('V203', '锁形态不合法');
      }
    }

    return { ok: issues.length === 0, code: issues.length ? CODE.ISSUES : CODE.OK, issues: issues, resolved: resolved };
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    LEVELS: LEVELS,
    MAX_TILES: MAX_TILES,
    WARN_RATIO: WARN_RATIO,
    COARSE_RATIO: COARSE_RATIO,
    ASSET_ID_SOURCE: ASSET_ID_SOURCE,
    PLOT_ID_SOURCE: PLOT_ID_SOURCE,
    VERSION_RE: VERSION_RE,
    CODE: CODE,
    kindOf: kindOf,
    tilesOf: tilesOf,
    pinnedHashOf: pinnedHashOf,
    indexPool: indexPool,
    liveIndex: liveIndex,
    placeholderFor: placeholderFor,
    resolve: resolve,
    resolveAll: resolveAll,
    createResolver: createResolver,
    pinReport: pinReport,
    refsOf: refsOf,
    resolvePlot: resolvePlot,
    summary: summary,
    validate: validate
  };
});
