/* plot-distribution.js — M10 分发与版本协商（manifest / 五级降级 / 增量包；浏览器 / Node 同源）
 *
 * 三层：
 *   1. manifest —— 一块（或一个区域）的地块与资产只存 id → 内容哈希，清单自洽可对账；
 *      清单哈希与 M9-2 的 `v1-<hash>` 同口径（去掉顶层 version 的稳定 JSON → 双路 FNV-1a）。
 *   2. 五级降级 —— exact → stale → official-alias → placeholder → hidden；
 *      缺资产 / 缺地块不抛错，逐级停下并给出可渲染的占位体。
 *   3. 增量包 —— 差异 → 分块 → have[]/need[] → 带哈希守卫的墓碑应用；
 *      只搬运变化项，删除项必须「本地哈希仍匹配」才生效。
 *
 * 本层不碰 DOM、不读文件；清单来源、资产表、时钟全部由调用方注入。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotDistribution = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const MANIFEST_SCHEMA = 'flux.manifest/1';
  const PACK_SCHEMA = 'flux.pack/1';
  const POINTER_SCHEMA = 'flux.manifestpointer/1';
  const HASH_TAG = 'v1';
  const HASH_LEN = 16;
  const DEFAULT_CHUNK = 8 * 1024 * 1024;
  const MIN_CHUNK = 64;
  const MAX_CHUNK = 64 * 1024 * 1024;
  const MAX_RULESET = 64;
  const LEVELS = ['exact', 'stale', 'official-alias', 'placeholder', 'hidden'];

  // 与 plot.schema.json 的 properties.id.pattern 完全一致
  const ID_SOURCE = '^[a-z0-9-]+/p-[0-9]{4}$';
  const ID_RE = new RegExp(ID_SOURCE);
  const ASSET_ID_SOURCE = '^[a-z0-9][a-z0-9_-]{0,63}$';
  const ASSET_ID_RE = new RegExp(ASSET_ID_SOURCE);
  const REGION_RE = new RegExp('^[a-z0-9-]{1,32}$');
  const VERSION_RE = new RegExp('^' + HASH_TAG + '-[0-9a-f]{' + HASH_LEN + '}$');

  const ASSET_FIELDS = ['id', 'kind', 'tiles', 'license', 'place', 'source'];
  const PLACEHOLDER_COLOR = {
    building: '#8b6f47',
    prop: '#6aa84f',
    road: '#7a7a7a',
    surface: '#3f6f5f',
    landmark: '#c8a24a',
    plot: '#5b6b7a'
  };

  const CODE = {
    OK: 'OK',
    EXACT: 'EXACT',
    STALE: 'STALE',
    ALIAS: 'ALIAS',
    PLACEHOLDER: 'PLACEHOLDER',
    HIDDEN: 'HIDDEN',
    MATCH: 'MATCH',
    MISMATCH: 'MISMATCH',
    E_OPTS: 'E_OPTS',
    E_MANIFEST: 'E_MANIFEST',
    E_PACK: 'E_PACK',
    E_POINTER: 'E_POINTER',
    E_REGION: 'E_REGION',
    E_SCOPE: 'E_SCOPE',
    E_EPOCH: 'E_EPOCH',
    E_REF: 'E_REF',
    E_ID: 'E_ID'
  };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isPositiveInt(v) {
    return typeof v === 'number' && isFinite(v) && v >= 1 && Math.floor(v) === v;
  }

  function validRegion(v) {
    return typeof v === 'string' && REGION_RE.test(v);
  }

  function validRuleset(v) {
    if (typeof v !== 'string') return false;
    const s = v.trim();
    return s.length >= 1 && s.length <= MAX_RULESET;
  }

  function byteLength(text) {
    if (typeof TextEncoder !== 'undefined') return new TextEncoder().encode(text).length;
    if (typeof Buffer !== 'undefined') return Buffer.byteLength(text, 'utf8');
    return unescape(encodeURIComponent(text)).length;
  }

  function sortObject(map) {
    const out = {};
    for (const k of Object.keys(map).sort()) out[k] = map[k];
    return out;
  }

  /** 排序键 JSON：属性顺序 / undefined 字段 / 数组空位都不影响结果；循环引用抛错。 */
  function canonical(value) {
    const seen = new Set();
    function walk(v) {
      if (v === null) return 'null';
      const t = typeof v;
      if (t === 'number') return isFinite(v) ? JSON.stringify(v) : 'null';
      if (t === 'string' || t === 'boolean') return JSON.stringify(v);
      if (t === 'undefined' || t === 'function' || t === 'symbol') return undefined;
      if (t !== 'object') return JSON.stringify(String(v));
      if (seen.has(v)) throw new Error('cycle');
      seen.add(v);
      let out;
      if (Array.isArray(v)) {
        const parts = [];
        for (let i = 0; i < v.length; i++) {
          const s = walk(v[i]);
          parts.push(s === undefined ? 'null' : s);
        }
        out = '[' + parts.join(',') + ']';
      } else {
        const parts = [];
        for (const k of Object.keys(v).sort()) {
          const s = walk(v[k]);
          if (s !== undefined) parts.push(JSON.stringify(k) + ':' + s);
        }
        out = '{' + parts.join(',') + '}';
      }
      seen.delete(v);
      return out;
    }
    const out = walk(value);
    return out === undefined ? 'null' : out;
  }

  function fnv1a(text, seed) {
    let h = seed >>> 0;
    for (let i = 0; i < text.length; i++) {
      h ^= text.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  }

  function hex8(n) {
    return ('00000000' + (n >>> 0).toString(16)).slice(-8);
  }

  /** 双路 FNV-1a，16 位十六进制；与 M9-2 的版本哈希同族。 */
  function hashText(text) {
    return hex8(fnv1a(text, 0x811c9dc5)) + hex8(fnv1a(text, 0x9e3779b9));
  }

  /** 输入字符串或任意值 → `v1-<16hex>`；循环引用返回 null。 */
  function hashValue(value) {
    let text;
    if (typeof value === 'string') {
      text = value;
    } else {
      try { text = canonical(value); } catch (e) { return null; }
    }
    return HASH_TAG + '-' + hashText(text);
  }

  /** 地块内容哈希：去掉顶层 version（修订号是结果，不是内容）。 */
  function contentOf(plot) {
    const out = {};
    if (!isPlainObject(plot)) return out;
    for (const k of Object.keys(plot)) {
      if (k !== 'version') out[k] = plot[k];
    }
    return out;
  }

  function plotHash(plot) {
    if (!isPlainObject(plot)) return null;
    let text;
    try { text = canonical(contentOf(plot)); } catch (e) { return null; }
    return hashValue(text);
  }

  /** 资产指纹：只取分发相关字段，名称变化不让全量清单失效。 */
  function assetHash(asset) {
    if (!isPlainObject(asset)) return null;
    const fp = {};
    for (const f of ASSET_FIELDS) {
      if (asset[f] !== undefined) fp[f] = asset[f];
    }
    try { canonical(fp); } catch (e) { return null; }
    return hashValue(fp);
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

  function collectPlots(list, skipped) {
    const out = {};
    for (let i = 0; i < list.length; i++) {
      const ent = list[i] || {};
      const v = ent.value;
      if (!isPlainObject(v)) { skipped.push({ id: typeof ent.key === 'string' ? ent.key : '', code: 'E_PLOT' }); continue; }
      const id = typeof v.id === 'string' ? v.id : (typeof ent.key === 'string' ? ent.key : '');
      if (!ID_RE.test(id)) { skipped.push({ id: id, code: 'E_ID' }); continue; }
      if (ent.key !== null && ent.key !== undefined && v.id !== undefined && v.id !== ent.key) {
        skipped.push({ id: id, code: 'E_KEY' });
        continue;
      }
      if (Object.prototype.hasOwnProperty.call(out, id)) { skipped.push({ id: id, code: 'E_DUP' }); continue; }
      const h = plotHash(v);
      if (!h) { skipped.push({ id: id, code: 'E_CYCLE' }); continue; }
      out[id] = h;
    }
    return out;
  }

  function collectAssets(list, skipped) {
    const out = {};
    for (let i = 0; i < list.length; i++) {
      const ent = list[i] || {};
      const v = ent.value;
      if (!isPlainObject(v)) { skipped.push({ id: typeof ent.key === 'string' ? ent.key : '', code: 'E_ASSET' }); continue; }
      const id = typeof v.id === 'string' ? v.id : (typeof ent.key === 'string' ? ent.key : '');
      if (!ASSET_ID_RE.test(id)) { skipped.push({ id: id, code: 'E_ID' }); continue; }
      if (ent.key !== null && ent.key !== undefined && v.id !== undefined && v.id !== ent.key) {
        skipped.push({ id: id, code: 'E_KEY' });
        continue;
      }
      if (Object.prototype.hasOwnProperty.call(out, id)) { skipped.push({ id: id, code: 'E_DUP' }); continue; }
      const h = assetHash(v);
      if (!h) { skipped.push({ id: id, code: 'E_CYCLE' }); continue; }
      out[id] = h;
    }
    return out;
  }

  /**
   * 组装清单：counts / bytes / hash 全部由两张表推导，跨机可复现。
   * 注意 hash 覆盖除自身以外的全部字段（含 counts / bytes），verify 用同一口径重算。
   */
  function assembleManifest(region, epoch, ruleset, assets, plots) {
    const a = sortObject(assets);
    const p = sortObject(plots);
    const body = {
      schema: MANIFEST_SCHEMA,
      version: VERSION,
      region: region,
      epoch: epoch,
      ruleset: ruleset,
      assets: a,
      plots: p,
      counts: { assets: Object.keys(a).length, plots: Object.keys(p).length }
    };
    body.bytes = byteLength(canonical(body));
    body.hash = hashValue(body);
    return body;
  }

  /**
   * 建清单。
   * opts = { region, epoch, ruleset, plots?, assets? }
   * 坏条目只跳过（skipped），只有根本参数不合法才 E_OPTS。
   */
  function buildManifest(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    if (!validRegion(o.region)) return { ok: false, code: CODE.E_OPTS, field: 'region' };
    if (!isPositiveInt(o.epoch)) return { ok: false, code: CODE.E_OPTS, field: 'epoch' };
    if (!validRuleset(o.ruleset)) return { ok: false, code: CODE.E_OPTS, field: 'ruleset' };
    const pe = entriesOf(o.plots);
    if (!pe.ok) return { ok: false, code: CODE.E_OPTS, field: 'plots' };
    const ae = entriesOf(o.assets);
    if (!ae.ok) return { ok: false, code: CODE.E_OPTS, field: 'assets' };

    const skipped = [];
    const assets = collectAssets(ae.list, skipped);
    const plots = collectPlots(pe.list, skipped);
    const manifest = assembleManifest(o.region, o.epoch, o.ruleset, assets, plots);
    return {
      ok: true,
      code: CODE.OK,
      manifest: manifest,
      skipped: skipped,
      meta: { region: o.region, epoch: o.epoch, ruleset: o.ruleset }
    };
  }

  /** 按地块编号域名分片；资产表在每个分片共享。 */
  function buildShards(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    if (!isPositiveInt(o.epoch)) return { ok: false, code: CODE.E_OPTS, field: 'epoch' };
    if (!validRuleset(o.ruleset)) return { ok: false, code: CODE.E_OPTS, field: 'ruleset' };
    const pe = entriesOf(o.plots);
    if (!pe.ok) return { ok: false, code: CODE.E_OPTS, field: 'plots' };
    const ae = entriesOf(o.assets);
    if (!ae.ok) return { ok: false, code: CODE.E_OPTS, field: 'assets' };

    const skipped = [];
    const assets = collectAssets(ae.list, skipped);
    const buckets = Object.create(null);
    for (let i = 0; i < pe.list.length; i++) {
      const ent = pe.list[i] || {};
      const v = ent.value;
      const id = isPlainObject(v) && typeof v.id === 'string'
        ? v.id
        : (typeof ent.key === 'string' ? ent.key : '');
      if (!ID_RE.test(id)) { skipped.push({ id: id, code: 'E_ID' }); continue; }
      const domain = id.split('/')[0];
      if (!buckets[domain]) buckets[domain] = [];
      buckets[domain].push({ key: null, value: v });
    }

    const shards = [];
    for (const region of Object.keys(buckets).sort()) {
      const plots = collectPlots(buckets[region], skipped);
      shards.push({
        region: region,
        manifest: assembleManifest(region, o.epoch, o.ruleset, assets, plots)
      });
    }
    return { ok: true, code: CODE.OK, shards: shards, skipped: skipped, count: shards.length };
  }

  function checkMap(map, kind, errors) {
    if (!isPlainObject(map)) { errors.push(kind); return; }
    for (const id of Object.keys(map)) {
      const okId = kind === 'assets' ? ASSET_ID_RE.test(id) : ID_RE.test(id);
      if (!okId) { errors.push(kind + ':' + id); continue; }
      if (!VERSION_RE.test(String(map[id]))) errors.push(kind + ':' + id);
    }
  }

  /** 清单自洽：schema / 区域 / epoch / ruleset / 两张表的 id 与哈希 / counts / 清单哈希。 */
  function verifyManifest(m) {
    const errors = [];
    if (!isPlainObject(m)) return { ok: false, code: CODE.E_MANIFEST, errors: ['schema'] };
    if (m.schema !== MANIFEST_SCHEMA) errors.push('schema');
    if (!validRegion(m.region)) errors.push('region');
    if (!isPositiveInt(m.epoch)) errors.push('epoch');
    if (!validRuleset(m.ruleset)) errors.push('ruleset');
    checkMap(m.assets, 'assets', errors);
    checkMap(m.plots, 'plots', errors);

    const counts = m.counts;
    const assets = isPlainObject(m.assets) ? m.assets : {};
    const plots = isPlainObject(m.plots) ? m.plots : {};
    if (!isPlainObject(counts) ||
      counts.assets !== Object.keys(assets).length ||
      counts.plots !== Object.keys(plots).length) {
      errors.push('counts');
    }

    const rest = {};
    for (const k of Object.keys(m)) if (k !== 'hash') rest[k] = m[k];
    if (hashValue(rest) !== m.hash) errors.push('hash');

    return { ok: errors.length === 0, code: errors.length ? CODE.E_MANIFEST : CODE.OK, errors: errors };
  }

  /** 指针即 `current.json`：只写元信息，不重复清单正文。 */
  function makePointer(manifest) {
    if (!isPlainObject(manifest)) {
      return { schema: POINTER_SCHEMA, region: '', epoch: 0, manifestHash: '', ruleset: '' };
    }
    return {
      schema: POINTER_SCHEMA,
      region: manifest.region,
      epoch: manifest.epoch,
      manifestHash: manifest.hash,
      ruleset: manifest.ruleset
    };
  }

  function checkPointer(pointer, manifest) {
    if (!isPlainObject(pointer) ||
      pointer.schema !== POINTER_SCHEMA ||
      !validRegion(pointer.region) ||
      !isPositiveInt(pointer.epoch) ||
      typeof pointer.manifestHash !== 'string' ||
      !VERSION_RE.test(pointer.manifestHash) ||
      !validRuleset(pointer.ruleset)) {
      return { ok: false, code: CODE.E_POINTER };
    }
    if (!isPlainObject(manifest)) return { ok: false, code: CODE.E_MANIFEST };
    const same = pointer.region === manifest.region &&
      pointer.epoch === manifest.epoch &&
      pointer.manifestHash === manifest.hash &&
      pointer.ruleset === manifest.ruleset;
    return { ok: same, code: same ? CODE.MATCH : CODE.MISMATCH, pointer: pointer };
  }

  function diffMap(prev, next) {
    const a = isPlainObject(prev) ? prev : {};
    const b = isPlainObject(next) ? next : {};
    const added = [], changed = [], removed = [], unchanged = [];
    for (const id of Object.keys(b).sort()) {
      if (!Object.prototype.hasOwnProperty.call(a, id)) added.push(id);
      else if (a[id] !== b[id]) changed.push(id);
      else unchanged.push(id);
    }
    for (const id of Object.keys(a).sort()) {
      if (!Object.prototype.hasOwnProperty.call(b, id)) removed.push(id);
    }
    return {
      added: added,
      changed: changed,
      removed: removed,
      unchanged: unchanged,
      counts: {
        added: added.length,
        changed: changed.length,
        removed: removed.length,
        unchanged: unchanged.length
      }
    };
  }

  function diffManifests(prev, next) {
    if (!isPlainObject(prev) || !isPlainObject(next)) return { ok: false, code: CODE.E_MANIFEST };
    if (prev.region !== next.region) return { ok: false, code: CODE.E_REGION };
    const assets = diffMap(prev.assets, next.assets);
    const plots = diffMap(prev.plots, next.plots);
    return {
      ok: true,
      code: CODE.OK,
      assets: assets,
      plots: plots,
      counts: { assets: assets.counts, plots: plots.counts }
    };
  }

  /**
   * 版本协商：epoch 前进 accept；同 epoch 同哈希 none；同 epoch 异哈希 refresh；
   * 远端更旧 keep；坏远端有上一版则 rollback，否则 reject。
   */
  function negotiate(local, remote, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const rv = verifyManifest(remote);
    if (!rv.ok) {
      const prev = o.previous;
      if (isPlainObject(prev) && verifyManifest(prev).ok) {
        return { ok: true, action: 'rollback', manifest: prev, reason: 'BAD_REMOTE' };
      }
      return { ok: false, code: CODE.E_MANIFEST, action: 'reject' };
    }

    if (!local) return { ok: true, action: 'accept', manifest: remote, reason: 'NO_LOCAL' };

    const lv = verifyManifest(local);
    if (!lv.ok) return { ok: true, action: 'accept', manifest: remote, reason: 'LOCAL_INVALID' };
    if (local.region !== remote.region) return { ok: false, code: CODE.E_REGION, action: 'reject' };

    if (remote.epoch > local.epoch) {
      return { ok: true, action: 'accept', manifest: remote, reason: 'NEW_EPOCH' };
    }
    if (remote.epoch < local.epoch) {
      return { ok: true, action: 'keep', manifest: local, reason: 'REMOTE_OLDER' };
    }
    if (remote.hash === local.hash) {
      return { ok: true, action: 'none', manifest: local, reason: 'SAME' };
    }
    return { ok: true, action: 'refresh', manifest: remote, reason: 'SAME_EPOCH_DIFF' };
  }

  function tilesKey(tiles) {
    if (!Array.isArray(tiles) || tiles.length !== 2) return '';
    if (!isPositiveInt(tiles[0]) || !isPositiveInt(tiles[1])) return '';
    return tiles[0] + 'x' + tiles[1];
  }

  function registryList(registry) {
    if (Array.isArray(registry)) return registry;
    if (isPlainObject(registry) && Array.isArray(registry.assets)) return registry.assets;
    return [];
  }

  function pickAlias(ref, ctx) {
    const kind = typeof ref.kind === 'string' ? ref.kind : '';
    const tk = tilesKey(ref.tiles);
    if (!kind || !tk) return null;

    if (isPlainObject(ctx.aliases)) {
      const key = kind + ':' + tk;
      const hit = ctx.aliases[key];
      if (typeof hit === 'string' && ASSET_ID_RE.test(hit)) {
        const list = registryList(ctx.registry);
        for (let i = 0; i < list.length; i++) {
          if (list[i] && list[i].id === hit) return { id: hit, hash: assetHash(list[i]) };
        }
        return { id: hit, hash: null };
      }
    }

    const list = registryList(ctx.registry);
    for (let i = 0; i < list.length; i++) {
      const a = list[i];
      if (!isPlainObject(a)) continue;
      if (a.kind === kind && tilesKey(a.tiles) === tk) {
        return { id: a.id, hash: assetHash(a) };
      }
    }
    return null;
  }

  function placeholderFor(ref) {
    const kind = typeof ref.kind === 'string' && ref.kind ? ref.kind : 'prop';
    let w = 1, h = 1;
    if (Array.isArray(ref.tiles) && ref.tiles.length === 2) {
      if (isPositiveInt(ref.tiles[0])) w = Math.min(8, ref.tiles[0]);
      if (isPositiveInt(ref.tiles[1])) h = Math.min(8, ref.tiles[1]);
    }
    return {
      kind: kind,
      tiles: [w, h],
      w: w * 2,
      h: h * 2,
      color: PLACEHOLDER_COLOR[kind] || PLACEHOLDER_COLOR.prop
    };
  }

  /**
   * 五级降级：exact → stale → official-alias → placeholder → hidden，逐级停下，不抛错。
   * ref = { id, kind?, tiles?, hash? }；kind='plot' 时跳过官方别名级。
   * ctx = { local:{id→hash}, registry, aliases, allowPlaceholder }
   */
  function resolve(ref, ctx) {
    const c = ctx && typeof ctx === 'object' ? ctx : {};
    if (!isPlainObject(ref)) return { ok: false, code: CODE.E_REF, level: 'hidden', missing: true };

    const kind = ref.kind === 'plot' ? 'plot' : 'asset';
    const id = typeof ref.id === 'string' ? ref.id : '';
    const idOk = kind === 'plot' ? ID_RE.test(id) : ASSET_ID_RE.test(id);
    if (!idOk) return { ok: false, code: CODE.E_ID, level: 'hidden', missing: true, id: id };

    const local = isPlainObject(c.local) ? c.local : {};
    if (Object.prototype.hasOwnProperty.call(local, id)) {
      const localHash = local[id];
      if (!ref.hash || ref.hash === localHash) {
        return { ok: true, level: 'exact', code: CODE.EXACT, id: id, kind: kind, hash: localHash };
      }
      return {
        ok: true,
        level: 'stale',
        code: CODE.STALE,
        id: id,
        kind: kind,
        hash: localHash,
        expected: ref.hash,
        stale: true
      };
    }

    if (kind === 'asset') {
      const alias = pickAlias(ref, c);
      if (alias) {
        return {
          ok: true,
          level: 'official-alias',
          code: CODE.ALIAS,
          id: id,
          kind: kind,
          alias: alias.id,
          hash: alias.hash,
          aliased: true
        };
      }
    }

    if (c.allowPlaceholder !== false) {
      return {
        ok: true,
        level: 'placeholder',
        code: CODE.PLACEHOLDER,
        id: id,
        kind: kind,
        placeholder: placeholderFor(ref)
      };
    }

    return { ok: true, level: 'hidden', code: CODE.HIDDEN, id: id, kind: kind, missing: true };
  }

  function resolveAll(refs, ctx) {
    const list = Array.isArray(refs) ? refs : [];
    const results = [];
    const counts = { exact: 0, stale: 0, 'official-alias': 0, placeholder: 0, hidden: 0, alias: 0 };
    for (let i = 0; i < list.length; i++) {
      const r = resolve(list[i], ctx);
      results.push(r);
      if (r.level === 'official-alias') {
        counts['official-alias']++;
        counts.alias++;
      } else if (counts[r.level] !== undefined) {
        counts[r.level]++;
      }
    }
    const total = results.length;
    const missing = counts.placeholder + counts.hidden;
    return {
      ok: true,
      results: results,
      counts: counts,
      total: total,
      missing: missing,
      missingRatio: total ? missing / total : 0
    };
  }

  /** 容错门槛：>20% 打水印；>60% 降 LOD（不阻断进入）。 */
  function tolerance(missingRatio) {
    const r = typeof missingRatio === 'number' && isFinite(missingRatio) ? missingRatio : 0;
    return { watermark: r > 0.2, lod: r > 0.6 ? 'coarse' : 'full' };
  }

  function itemToken(item) {
    return item.kind + ':' + item.id;
  }

  /**
   * 增量包：只带新增/变更；删除项作墓碑（带旧哈希）。
   * opts = { chunkBytes } 目标分块大小（64B–64MB，默认 8MB）。
   */
  function planPack(prev, next, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const nv = verifyManifest(next);
    if (!nv.ok) return { ok: false, code: CODE.E_MANIFEST, errors: nv.errors };
    if (prev) {
      const pv = verifyManifest(prev);
      if (!pv.ok) return { ok: false, code: CODE.E_MANIFEST, errors: pv.errors };
      if (prev.region !== next.region || prev.ruleset !== next.ruleset) {
        return { ok: false, code: CODE.E_SCOPE };
      }
      if (prev.epoch > next.epoch) return { ok: false, code: CODE.E_EPOCH };
    }

    const chunkBytes = o.chunkBytes === undefined ? DEFAULT_CHUNK : o.chunkBytes;
    if (!isPositiveInt(chunkBytes) || chunkBytes < MIN_CHUNK || chunkBytes > MAX_CHUNK) {
      return { ok: false, code: CODE.E_OPTS, field: 'chunkBytes' };
    }

    const pm = prev
      ? { assets: prev.assets || {}, plots: prev.plots || {} }
      : { assets: {}, plots: {} };
    const nm = { assets: next.assets || {}, plots: next.plots || {} };

    const items = [];
    const removed = [];
    let added = 0, changed = 0, unchanged = 0;

    for (const kind of ['assets', 'plots']) {
      const p = isPlainObject(pm[kind]) ? pm[kind] : {};
      const n = isPlainObject(nm[kind]) ? nm[kind] : {};
      for (const id of Object.keys(n).sort()) {
        if (!Object.prototype.hasOwnProperty.call(p, id)) {
          added++;
          items.push({ kind: kind, id: id, hash: n[id] });
        } else if (p[id] !== n[id]) {
          changed++;
          items.push({ kind: kind, id: id, hash: n[id] });
        } else {
          unchanged++;
        }
      }
      for (const id of Object.keys(p).sort()) {
        if (!Object.prototype.hasOwnProperty.call(n, id)) {
          removed.push({ kind: kind, id: id, hash: p[id] });
        }
      }
    }

    let totalBytes = 0;
    const chunks = [];
    let cur = [];
    let curBytes = 0;
    for (let i = 0; i < items.length; i++) {
      const b = byteLength(canonical(items[i]));
      if (cur.length && curBytes + b > chunkBytes) {
        chunks.push({ index: chunks.length, items: cur, bytes: curBytes });
        cur = [];
        curBytes = 0;
      }
      cur.push(items[i]);
      curBytes += b;
      totalBytes += b;
    }
    if (cur.length) chunks.push({ index: chunks.length, items: cur, bytes: curBytes });

    let tombBytes = 0;
    for (let i = 0; i < removed.length; i++) tombBytes += byteLength(canonical(removed[i]));

    const pack = {
      schema: PACK_SCHEMA,
      version: VERSION,
      region: next.region,
      ruleset: next.ruleset,
      fromEpoch: prev ? prev.epoch : 0,
      toEpoch: next.epoch,
      hash: next.hash,
      chunkBytes: chunkBytes,
      items: items,
      chunks: chunks,
      removed: removed,
      need: items.map(itemToken),
      counts: {
        added: added,
        changed: changed,
        unchanged: unchanged,
        removed: removed.length,
        items: items.length,
        chunks: chunks.length,
        bytes: totalBytes,
        tombBytes: tombBytes,
        totalBytes: totalBytes + tombBytes
      }
    };
    return {
      ok: true,
      code: CODE.OK,
      pack: pack,
      diff: { added: added, changed: changed, removed: removed.length, unchanged: unchanged }
    };
  }

  /** 只回答「哪些还要传」：have 可给 `kind:id` 或裸 id；最终仍以哈希为准。 */
  function sync(pack, opts) {
    if (!isPlainObject(pack) || pack.schema !== PACK_SCHEMA || !Array.isArray(pack.items)) {
      return { ok: false, code: CODE.E_PACK };
    }
    const o = opts && typeof opts === 'object' ? opts : {};
    const have = Array.isArray(o.have) ? o.have : [];
    const seen = new Set();
    for (let i = 0; i < have.length; i++) {
      const h = have[i];
      if (typeof h !== 'string' || !h) continue;
      seen.add(h);
      if (h.indexOf(':') < 0) {
        seen.add('assets:' + h);
        seen.add('plots:' + h);
      }
    }

    const need = [];
    const skipped = [];
    for (let i = 0; i < pack.items.length; i++) {
      const it = pack.items[i];
      if (!it || typeof it.id !== 'string' || typeof it.kind !== 'string') {
        return { ok: false, code: CODE.E_PACK };
      }
      if (seen.has(itemToken(it))) skipped.push(it);
      else need.push(it);
    }

    const chunkBytes = isPositiveInt(pack.chunkBytes) ? pack.chunkBytes : DEFAULT_CHUNK;
    const chunks = [];
    let cur = [];
    let curBytes = 0;
    for (let i = 0; i < need.length; i++) {
      const b = byteLength(canonical(need[i]));
      if (cur.length && curBytes + b > chunkBytes) {
        chunks.push({ index: chunks.length, items: cur, bytes: curBytes });
        cur = [];
        curBytes = 0;
      }
      cur.push(need[i]);
      curBytes += b;
    }
    if (cur.length) chunks.push({ index: chunks.length, items: cur, bytes: curBytes });

    return {
      ok: true,
      code: CODE.OK,
      need: need,
      skipped: skipped,
      chunks: chunks,
      counts: { need: need.length, skipped: skipped.length, total: pack.items.length }
    };
  }

  /**
   * 应用增量包：墓碑只在「本地哈希仍匹配」时删除（防重新上架被旧墓碑误删）。
   * 应用后重算清单哈希，matched 表示是否与包内目标 hash 一致。
   */
  function applyPack(base, pack) {
    if (!isPlainObject(base) || !isPlainObject(pack) || pack.schema !== PACK_SCHEMA) {
      return { ok: false, code: CODE.E_PACK };
    }
    if (!verifyManifest(base).ok) return { ok: false, code: CODE.E_MANIFEST };
    if (pack.region !== base.region || pack.ruleset !== base.ruleset) {
      return { ok: false, code: CODE.E_SCOPE };
    }
    if (!Array.isArray(pack.items) || !isPositiveInt(pack.toEpoch)) {
      return { ok: false, code: CODE.E_PACK };
    }

    const assets = Object.assign({}, base.assets || {});
    const plots = Object.assign({}, base.plots || {});
    const maps = { assets: assets, plots: plots };

    let added = 0, updated = 0;
    for (let i = 0; i < pack.items.length; i++) {
      const it = pack.items[i];
      if (!isPlainObject(it) ||
        (it.kind !== 'assets' && it.kind !== 'plots') ||
        typeof it.id !== 'string' ||
        !VERSION_RE.test(String(it.hash))) {
        return { ok: false, code: CODE.E_PACK };
      }
      const m = maps[it.kind];
      if (Object.prototype.hasOwnProperty.call(m, it.id)) updated++;
      else added++;
      m[it.id] = it.hash;
    }

    let removed = 0, kept = 0;
    const tombstones = Array.isArray(pack.removed) ? pack.removed : [];
    for (let i = 0; i < tombstones.length; i++) {
      const t = tombstones[i];
      if (!isPlainObject(t) || (t.kind !== 'assets' && t.kind !== 'plots') || typeof t.id !== 'string') continue;
      const m = maps[t.kind];
      if (Object.prototype.hasOwnProperty.call(m, t.id) && m[t.id] === t.hash) {
        delete m[t.id];
        removed++;
      } else {
        kept++;
      }
    }

    const manifest = assembleManifest(base.region, pack.toEpoch, base.ruleset, assets, plots);
    const matched = !pack.hash || manifest.hash === pack.hash;
    return {
      ok: true,
      code: matched ? CODE.OK : 'HASH_MISMATCH',
      matched: matched,
      manifest: manifest,
      applied: { added: added, updated: updated, removed: removed, kept: kept }
    };
  }

  return {
    VERSION: VERSION,
    MANIFEST_SCHEMA: MANIFEST_SCHEMA,
    PACK_SCHEMA: PACK_SCHEMA,
    POINTER_SCHEMA: POINTER_SCHEMA,
    HASH_TAG: HASH_TAG,
    HASH_LEN: HASH_LEN,
    DEFAULT_CHUNK: DEFAULT_CHUNK,
    MIN_CHUNK: MIN_CHUNK,
    MAX_CHUNK: MAX_CHUNK,
    MAX_RULESET: MAX_RULESET,
    LEVELS: LEVELS,
    ID_SOURCE: ID_SOURCE,
    ASSET_ID_SOURCE: ASSET_ID_SOURCE,
    VERSION_RE: VERSION_RE,
    CODE: CODE,
    canonical: canonical,
    byteLength: byteLength,
    hashValue: hashValue,
    contentOf: contentOf,
    plotHash: plotHash,
    assetHash: assetHash,
    buildManifest: buildManifest,
    buildShards: buildShards,
    verifyManifest: verifyManifest,
    makePointer: makePointer,
    checkPointer: checkPointer,
    diffManifests: diffManifests,
    negotiate: negotiate,
    resolve: resolve,
    resolveAll: resolveAll,
    tolerance: tolerance,
    planPack: planPack,
    sync: sync,
    applyPack: applyPack
  };
});
