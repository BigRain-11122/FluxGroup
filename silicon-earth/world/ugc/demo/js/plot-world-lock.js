/* plot-world-lock.js — M25 world.lock 闭包（钉资产版本 / 闭环检查 / 一键复现；浏览器 / Node 同源）
 *
 * 世界钉死 = 把一份 M10 manifest 的 epoch / ruleset / 资产指纹 / 地块哈希整份写成 lock，
 * 之后任何人拿到同一批内容都能重算出同一个清单哈希；缺一件、改一件都能被指出来。
 *
 * 三层：
 *   1. lock —— manifest 的只读快照 + 自校验 digest（跨机字节可复现，不带时间戳）。
 *   2. 对账 —— diffLock（锁 vs 新清单）/ checkAssetPins（锁 vs 资产注册表）/
 *      closure（地块 content 与 rooms.items 引用的资产是否都在锁内）。
 *   3. 复现 —— reproduce() 只接收哈希匹配的内容，重建清单并与锁内 manifestHash 对账；
 *      同一把锁 + 同一批内容 → 同一个 digest，多一件少一件都会显形。
 *
 * 约定：
 *  - 不碰 DOM、不读文件；内容池与注册表全部由调用方注入；
 *  - 哈希口径完全复用 plot-distribution（v1-<16hex>），不另立一套；
 *  - 缺省不发明内容：锁里没有的地块 / 资产一律不算进复现清单，只记 extra。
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
    root.UGC.plotWorldLock = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (DEPS) {
  'use strict';

  const D = DEPS && DEPS.dist;
  const VERSION = 1;
  const SCHEMA = 'flux.worldlock/1';
  const MAX_LABEL = 48;
  const REGION_RE = new RegExp('^[a-z0-9-]{1,32}$');
  const MAX_RULESET = 64;

  const CODE = {
    OK: 'OK',
    DRIFT: 'DRIFT',
    OPEN: 'OPEN',
    E_LOCK: 'E_LOCK',
    E_MANIFEST: 'E_MANIFEST',
    E_INPUT: 'E_INPUT',
    E_REGION: 'E_REGION',
    E_ID: 'E_ID',
    E_MISSING: 'E_MISSING'
  };

  const NO_DIST = { ok: false, code: CODE.E_LOCK, errors: ['dist'] };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function hasOwn(obj, key) {
    return Object.prototype.hasOwnProperty.call(obj, key);
  }

  function isPositiveInt(v) {
    return typeof v === 'number' && isFinite(v) && v >= 1 && Math.floor(v) === v;
  }

  function validRuleset(v) {
    if (typeof v !== 'string') return false;
    const s = v.trim();
    return s.length >= 1 && s.length <= MAX_RULESET;
  }

  function validHash(v) {
    if (typeof v !== 'string') return false;
    if (D) return D.VERSION_RE.test(v);
    return /^v1-[0-9a-f]{16}$/.test(v);
  }

  function sortMap(map) {
    const out = {};
    for (const k of Object.keys(map).sort()) out[k] = map[k];
    return out;
  }

  /**
   * 统一输入形态：[{key, value}]。
   * 支持数组、id→对象 映射、整份 assets.registry.json（{schema, assets:[...]}）。
   */
  function entriesOf(input) {
    if (input === undefined || input === null) return { ok: true, list: [] };
    if (Array.isArray(input)) {
      return { ok: true, list: input.map(function (v) { return { key: null, value: v }; }) };
    }
    if (isPlainObject(input)) {
      if (typeof input.schema === 'string' && Array.isArray(input.assets)) {
        return { ok: true, list: input.assets.map(function (v) { return { key: null, value: v }; }) };
      }
      return {
        ok: true,
        list: Object.keys(input).map(function (k) { return { key: k, value: input[k] }; })
      };
    }
    return { ok: false };
  }

  /** 建 id→对象 索引：编号必须合法，键与 id 不一致、重复条目只跳过不抛错。 */
  function indexOf(input, kind) {
    const ent = entriesOf(input);
    if (!ent.ok) return { ok: false, code: CODE.E_INPUT };
    const idRe = kind === 'assets' ? new RegExp(D ? D.ASSET_ID_SOURCE : '^[a-z0-9][a-z0-9_-]{0,63}$')
      : new RegExp(D ? D.ID_SOURCE : '^[a-z0-9-]+/p-[0-9]{4}$');
    const map = {};
    const skipped = [];
    for (let i = 0; i < ent.list.length; i++) {
      const e = ent.list[i] || {};
      const v = e.value;
      if (!isPlainObject(v)) {
        skipped.push({ id: typeof e.key === 'string' ? e.key : '', code: 'E_VALUE' });
        continue;
      }
      const id = typeof v.id === 'string' ? v.id : (typeof e.key === 'string' ? e.key : '');
      if (!idRe.test(id)) { skipped.push({ id: id, code: 'E_ID' }); continue; }
      if (e.key !== null && e.key !== undefined && v.id !== undefined && v.id !== e.key) {
        skipped.push({ id: id, code: 'E_KEY' });
        continue;
      }
      if (hasOwn(map, id)) { skipped.push({ id: id, code: 'E_DUP' }); continue; }
      map[id] = v;
    }
    return { ok: true, code: CODE.OK, map: map, skipped: skipped };
  }

  function checkMap(map, kind, errors) {
    if (!isPlainObject(map)) { errors.push(kind); return; }
    for (const id of Object.keys(map)) {
      const okId = kind === 'assets'
        ? new RegExp(D ? D.ASSET_ID_SOURCE : '^[a-z0-9][a-z0-9_-]{0,63}$').test(id)
        : new RegExp(D ? D.ID_SOURCE : '^[a-z0-9-]+/p-[0-9]{4}$').test(id);
      if (!okId) { errors.push(kind + ':' + id); continue; }
      if (!validHash(map[id])) errors.push(kind + ':' + id);
    }
  }

  /** 把一份合法 manifest 钉成 lock；label 只影响 digest，不冒充内容。 */
  function buildLock(manifest, opts) {
    if (!D) return NO_DIST;
    const mv = D.verifyManifest(manifest);
    if (!mv.ok) return { ok: false, code: CODE.E_MANIFEST, errors: mv.errors };
    const o = opts && typeof opts === 'object' ? opts : {};
    const label = typeof o.label === 'string' && o.label.trim()
      ? o.label.trim().slice(0, MAX_LABEL)
      : manifest.region;
    const assets = sortMap(manifest.assets || {});
    const plots = sortMap(manifest.plots || {});
    const body = {
      schema: SCHEMA,
      version: VERSION,
      label: label,
      region: manifest.region,
      epoch: manifest.epoch,
      ruleset: manifest.ruleset,
      manifestHash: manifest.hash,
      assets: assets,
      plots: plots,
      counts: { assets: Object.keys(assets).length, plots: Object.keys(plots).length }
    };
    body.digest = D.hashValue(body);
    return { ok: true, code: CODE.OK, lock: body };
  }

  function verifyLock(lock) {
    if (!D) return NO_DIST;
    if (!isPlainObject(lock)) return { ok: false, code: CODE.E_LOCK, errors: ['schema'] };
    const errors = [];
    if (lock.schema !== SCHEMA) errors.push('schema');
    if (lock.version !== VERSION) errors.push('version');
    if (typeof lock.label !== 'string' || !lock.label || lock.label.length > MAX_LABEL) errors.push('label');
    if (typeof lock.region !== 'string' || !REGION_RE.test(lock.region)) errors.push('region');
    if (!isPositiveInt(lock.epoch)) errors.push('epoch');
    if (!validRuleset(lock.ruleset)) errors.push('ruleset');
    if (!validHash(lock.manifestHash)) errors.push('manifestHash');
    checkMap(lock.assets, 'assets', errors);
    checkMap(lock.plots, 'plots', errors);

    const assets = isPlainObject(lock.assets) ? lock.assets : {};
    const plots = isPlainObject(lock.plots) ? lock.plots : {};
    const counts = lock.counts;
    if (!isPlainObject(counts) ||
      counts.assets !== Object.keys(assets).length ||
      counts.plots !== Object.keys(plots).length) {
      errors.push('counts');
    }

    if (lockDigest(lock) !== lock.digest) errors.push('digest');
    return { ok: errors.length === 0, code: errors.length ? CODE.E_LOCK : CODE.OK, errors: errors };
  }

  /** lock 自身的 digest（不含 digest 字段的稳定 JSON 哈希）。 */
  function lockDigest(lock) {
    if (!D || !isPlainObject(lock)) return null;
    const rest = {};
    for (const k of Object.keys(lock)) if (k !== 'digest') rest[k] = lock[k];
    return D.hashValue(rest);
  }

  function pinOf(lock, id) {
    if (!isPlainObject(lock) || typeof id !== 'string' || !id) {
      return { ok: false, code: CODE.E_ID, id: id };
    }
    if (isPlainObject(lock.assets) && hasOwn(lock.assets, id)) {
      return { ok: true, code: CODE.OK, id: id, kind: 'asset', hash: lock.assets[id] };
    }
    if (isPlainObject(lock.plots) && hasOwn(lock.plots, id)) {
      return { ok: true, code: CODE.OK, id: id, kind: 'plot', hash: lock.plots[id] };
    }
    return { ok: false, code: CODE.E_MISSING, id: id };
  }

  function compareMaps(pinned, current) {
    const exact = [], changed = [], missing = [], extra = [];
    for (const id of Object.keys(pinned).sort()) {
      if (!hasOwn(current, id)) missing.push(id);
      else if (current[id] === pinned[id]) exact.push(id);
      else changed.push(id);
    }
    for (const id of Object.keys(current).sort()) {
      if (!hasOwn(pinned, id)) extra.push(id);
    }
    return {
      exact: exact,
      changed: changed,
      missing: missing,
      extra: extra,
      counts: {
        exact: exact.length,
        changed: changed.length,
        missing: missing.length,
        extra: extra.length
      }
    };
  }

  /** 锁 vs 新清单：漂移 = 有 changed / missing / extra 任一项。 */
  function diffLock(lock, manifest) {
    if (!D) return NO_DIST;
    const lv = verifyLock(lock);
    if (!lv.ok) return { ok: false, code: CODE.E_LOCK, errors: lv.errors };
    const mv = D.verifyManifest(manifest);
    if (!mv.ok) return { ok: false, code: CODE.E_MANIFEST, errors: mv.errors };
    if (lock.region !== manifest.region) return { ok: false, code: CODE.E_REGION };

    const assets = compareMaps(lock.assets || {}, manifest.assets || {});
    const plots = compareMaps(lock.plots || {}, manifest.plots || {});
    const drift = assets.counts.changed + assets.counts.missing + assets.counts.extra +
      plots.counts.changed + plots.counts.missing + plots.counts.extra > 0;
    return {
      ok: !drift,
      code: drift ? CODE.DRIFT : CODE.OK,
      drift: drift,
      assets: assets,
      plots: plots,
      counts: { assets: assets.counts, plots: plots.counts }
    };
  }

  /** 锁 vs 资产注册表：逐件重算指纹，pinned / changed / missing 三分。 */
  function checkAssetPins(lock, registry) {
    if (!D) return NO_DIST;
    const lv = verifyLock(lock);
    if (!lv.ok) return { ok: false, code: CODE.E_LOCK, errors: lv.errors };
    if (registry === undefined || registry === null) return { ok: false, code: CODE.E_INPUT };
    const idx = indexOf(registry, 'assets');
    if (!idx.ok) return { ok: false, code: CODE.E_INPUT };

    const rows = [];
    const missing = [], changed = [];
    for (const id of Object.keys(lock.assets || {}).sort()) {
      const expected = lock.assets[id];
      if (!hasOwn(idx.map, id)) {
        rows.push({ id: id, expected: expected, actual: null, state: 'missing' });
        missing.push(id);
        continue;
      }
      const actual = D.assetHash(idx.map[id]);
      const state = actual === expected ? 'pinned' : 'changed';
      rows.push({ id: id, expected: expected, actual: actual, state: state });
      if (state === 'changed') changed.push(id);
    }
    const extra = Object.keys(idx.map).sort().filter(function (id) { return !hasOwn(lock.assets, id); });
    const ok = missing.length === 0 && changed.length === 0;
    return {
      ok: ok,
      code: ok ? CODE.OK : CODE.DRIFT,
      rows: rows,
      missing: missing,
      changed: changed,
      extra: extra,
      counts: { pinned: rows.length - missing.length - changed.length, changed: changed.length, missing: missing.length, extra: extra.length }
    };
  }

  function collectRefs(plot, out) {
    if (!isPlainObject(plot)) return;
    const push = function (item) {
      if (isPlainObject(item) && typeof item.asset === 'string' && item.asset) out.push(item.asset);
    };
    if (Array.isArray(plot.content)) plot.content.forEach(push);
    const rooms = isPlainObject(plot.rooms) ? plot.rooms : {};
    for (const key of Object.keys(rooms).sort()) {
      const room = rooms[key];
      if (isPlainObject(room) && Array.isArray(room.items)) room.items.forEach(push);
    }
  }

  /**
   * 资产闭包：地块 content / rooms.items 里引用的每个 asset 都必须在锁内。
   * opts.known = 资产注册表（或数组），用来把「锁外但存在」的外来件与「完全未知」分开。
   */
  function closure(lock, plots, opts) {
    if (!D) return NO_DIST;
    const lv = verifyLock(lock);
    if (!lv.ok) return { ok: false, code: CODE.E_LOCK, errors: lv.errors };
    const idx = indexOf(plots, 'plots');
    if (!idx.ok) return { ok: false, code: CODE.E_INPUT };

    const o = opts && typeof opts === 'object' ? opts : {};
    const known = new Set();
    if (o.known !== undefined && o.known !== null) {
      const ki = indexOf(o.known, 'assets');
      if (!ki.ok) return { ok: false, code: CODE.E_INPUT };
      for (const id of Object.keys(ki.map)) known.add(id);
    }

    const refs = new Set();
    const badRefs = new Set();
    const unpinnedPlots = [];
    for (const id of Object.keys(idx.map).sort()) {
      if (!hasOwn(lock.plots || {}, id)) unpinnedPlots.push(id);
      const list = [];
      collectRefs(idx.map[id], list);
      for (let i = 0; i < list.length; i++) {
        const ref = list[i];
        if (!new RegExp(D.ASSET_ID_SOURCE).test(ref)) { badRefs.add(ref); continue; }
        refs.add(ref);
      }
    }

    const sortedRefs = Array.from(refs).sort();
    const open = sortedRefs.filter(function (id) { return !hasOwn(lock.assets || {}, id); });
    const foreign = open.filter(function (id) { return known.has(id); });
    const used = new Set(sortedRefs.filter(function (id) { return hasOwn(lock.assets || {}, id); }));
    const unused = Object.keys(lock.assets || {}).sort().filter(function (id) { return !used.has(id); });
    const assetsClosed = open.length === 0 && badRefs.size === 0;
    const plotsPinned = unpinnedPlots.length === 0;
    const closed = assetsClosed && plotsPinned;

    return {
      ok: closed,
      code: closed ? CODE.OK : CODE.OPEN,
      closed: closed,
      assetsClosed: assetsClosed,
      plotsPinned: plotsPinned,
      refs: sortedRefs,
      open: open,
      foreign: foreign,
      badRefs: Array.from(badRefs).sort(),
      unused: unused,
      unpinnedPlots: unpinnedPlots,
      counts: {
        plots: Object.keys(idx.map).length,
        refs: sortedRefs.length,
        open: open.length,
        foreign: foreign.length,
        badRefs: badRefs.size,
        unused: unused.length,
        unpinnedPlots: unpinnedPlots.length
      }
    };
  }

  /**
   * 一键复现：按锁里钉死的 id 收内容，哈希不符的不收（stale），锁外的不要（extra），
   * 重建清单后与 manifestHash 对账。complete = 无缺失无过期。
   */
  function reproduce(lock, opts) {
    if (!D) return NO_DIST;
    const lv = verifyLock(lock);
    if (!lv.ok) return { ok: false, code: CODE.E_LOCK, errors: lv.errors };
    const o = opts && typeof opts === 'object' ? opts : {};
    const ai = indexOf(o.assets, 'assets');
    const pi = indexOf(o.plots, 'plots');
    if (!ai.ok || !pi.ok) return { ok: false, code: CODE.E_INPUT };

    const pickedAssets = {};
    const pickedPlots = {};
    const missing = { assets: [], plots: [] };
    const stale = { assets: [], plots: [] };
    const extra = { assets: [], plots: [] };

    for (const id of Object.keys(lock.assets || {}).sort()) {
      if (!hasOwn(ai.map, id)) { missing.assets.push(id); continue; }
      if (D.assetHash(ai.map[id]) !== lock.assets[id]) { stale.assets.push(id); continue; }
      pickedAssets[id] = ai.map[id];
    }
    for (const id of Object.keys(lock.plots || {}).sort()) {
      if (!hasOwn(pi.map, id)) { missing.plots.push(id); continue; }
      if (D.plotHash(pi.map[id]) !== lock.plots[id]) { stale.plots.push(id); continue; }
      pickedPlots[id] = pi.map[id];
    }
    for (const id of Object.keys(ai.map).sort()) {
      if (!hasOwn(lock.assets, id)) extra.assets.push(id);
    }
    for (const id of Object.keys(pi.map).sort()) {
      if (!hasOwn(lock.plots, id)) extra.plots.push(id);
    }

    const built = D.buildManifest({
      region: lock.region,
      epoch: lock.epoch,
      ruleset: lock.ruleset,
      assets: pickedAssets,
      plots: pickedPlots
    });
    if (!built.ok) {
      return { ok: false, code: CODE.E_MANIFEST, field: built.field, errors: built.errors };
    }

    const manifest = built.manifest;
    const complete = missing.assets.length === 0 && missing.plots.length === 0 &&
      stale.assets.length === 0 && stale.plots.length === 0;
    const matched = complete && manifest.hash === lock.manifestHash;
    const cl = closure(lock, pickedPlots, o);

    return {
      ok: true,
      code: matched ? CODE.OK : CODE.DRIFT,
      matched: matched,
      complete: complete,
      manifest: manifest,
      digest: manifest.hash,
      missing: missing,
      stale: stale,
      extra: extra,
      closure: cl,
      counts: {
        assets: Object.keys(pickedAssets).length,
        plots: Object.keys(pickedPlots).length,
        lockedAssets: Object.keys(lock.assets || {}).length,
        lockedPlots: Object.keys(lock.plots || {}).length
      }
    };
  }

  function summary(lock) {
    const v = verifyLock(lock);
    const counts = isPlainObject(lock) && isPlainObject(lock.counts) ? lock.counts : {};
    return {
      ok: v.ok,
      code: v.code,
      schema: isPlainObject(lock) ? lock.schema : undefined,
      label: isPlainObject(lock) ? lock.label : '',
      region: isPlainObject(lock) ? lock.region : '',
      epoch: isPlainObject(lock) ? lock.epoch : 0,
      ruleset: isPlainObject(lock) ? lock.ruleset : '',
      assets: counts.assets || 0,
      plots: counts.plots || 0,
      digest: isPlainObject(lock) ? lock.digest : '',
      errors: v.errors || []
    };
  }

  function format(lock) {
    if (!isPlainObject(lock)) return '';
    const s = summary(lock);
    return `${s.label || 'world'} · ${s.region || '?'} · e${s.epoch || 0} · A${s.assets}/P${s.plots} · ${s.digest || '?'}`;
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    MAX_LABEL: MAX_LABEL,
    CODE: CODE,
    ID_SOURCE: D ? D.ID_SOURCE : '^[a-z0-9-]+/p-[0-9]{4}$',
    ASSET_ID_SOURCE: D ? D.ASSET_ID_SOURCE : '^[a-z0-9][a-z0-9_-]{0,63}$',
    entriesOf: entriesOf,
    buildLock: buildLock,
    verifyLock: verifyLock,
    lockDigest: lockDigest,
    pinOf: pinOf,
    diffLock: diffLock,
    checkAssetPins: checkAssetPins,
    closure: closure,
    reproduce: reproduce,
    summary: summary,
    format: format
  };
});
