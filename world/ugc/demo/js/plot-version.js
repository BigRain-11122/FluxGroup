/* plot-version.js — M9-2 内容哈希版本 + 编辑锁（TTL；浏览器 / Node 同源）
 *
 * 版本 = 内容本身：canonical(去掉 version 字段) → 稳定 JSON → 双路 FNV-1a 32 位 → 16 位十六进制。
 *   - 属性书写顺序、undefined 字段、数组空位都不影响哈希；
 *   - version（整数修订号）不参与哈希：只有内容变了才 +1；
 *   - 同一份内容在任何机器上得到同一个 `v1-<hash>`，可作为分发与锁的比对基准。
 *
 * 编辑锁 = 旁路表，不写进地块 JSON（schema 拒绝未知字段）：
 *   - 一把锁 = { id, owner, token, at, ttl, expires, base? }；
 *   - TTL 到期即视为空闲，其他持有者可接管（ACQUIRED + stale）；同持有者重取 = RENEW；
 *   - 释放必须带 token，防止过期持有者误删新锁；force 只留给管理 / 测试；
 *   - base 记录拿锁时的内容版本，verify 用来发现「拿锁期间别人改过内容」。
 *
 * 本层不碰 DOM，也不读文件；持久化由调用方把 dump() 写进旁路文件，再用 state 恢复。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotVersion = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const HASH_TAG = 'v1';
  const HASH_LEN = 16;
  const LOCK_SCHEMA = 'flux.editlock/1';
  const DEFAULT_TTL = 5 * 60 * 1000;
  const MIN_TTL = 1;
  const MAX_TTL = 30 * 60 * 1000;
  const MAX_OWNER = 32;
  const MAX_TOKEN = 128;
  const MAX_BASE = 64;

  // 与 plot.schema.json 的 properties.id.pattern 完全一致
  const ID_SOURCE = '^[a-z0-9-]+/p-[0-9]{4}$';
  const ID_RE = new RegExp(ID_SOURCE);
  const VERSION_RE = new RegExp('^' + HASH_TAG + '-[0-9a-f]{' + HASH_LEN + '}$');

  const CODE = {
    OK: 'OK',
    SAVED: 'SAVED',
    UPDATED: 'UPDATED',
    UNCHANGED: 'UNCHANGED',
    CHANGED: 'CHANGED',
    ACQUIRED: 'ACQUIRED',
    RENEW: 'RENEW',
    LOCKED: 'LOCKED',
    HELD: 'HELD',
    FREE: 'FREE',
    RELEASED: 'RELEASED',
    EXPIRED: 'EXPIRED',
    NO_LOCK: 'NO_LOCK',
    NOT_HOLDER: 'NOT_HOLDER',
    UNBOUND: 'UNBOUND',
    MATCH: 'MATCH',
    MISMATCH: 'MISMATCH',
    E_PLOT: 'E_PLOT',
    E_ID: 'E_ID',
    E_OWNER: 'E_OWNER',
    E_TTL: 'E_TTL',
    E_BASE: 'E_BASE',
    E_TOKEN: 'E_TOKEN',
    E_HASH: 'E_HASH',
    E_CYCLE: 'E_CYCLE',
    E_NOT_FOUND: 'E_NOT_FOUND',
    E_STORE: 'E_STORE'
  };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isPositiveInt(v) {
    return typeof v === 'number' && isFinite(v) && v >= 1 && Math.floor(v) === v;
  }

  /** 排序键 JSON：与 plot-store 的 stableStringify 同一语义（测试里逐字节比对）。 */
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
        const keys = Object.keys(v).sort();
        for (const k of keys) {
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

  function byteLength(text) {
    if (typeof TextEncoder !== 'undefined') return new TextEncoder().encode(text).length;
    if (typeof Buffer !== 'undefined') return Buffer.byteLength(text, 'utf8');
    return unescape(encodeURIComponent(text)).length;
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

  /** 双路 FNV-1a：一条链防溢出碰撞，一条链降低同族碰撞面；输出 16 位十六进制。 */
  function hashText(text) {
    if (typeof text !== 'string') return null;
    return hex8(fnv1a(text, 0x811c9dc5)) + hex8(fnv1a(text, 0x9e3779b9));
  }

  /** 哈希输入：去掉顶层 version（修订号是结果，不是内容）。 */
  function contentOf(plot) {
    const out = {};
    if (!isPlainObject(plot)) return out;
    for (const k of Object.keys(plot)) {
      if (k !== 'version') out[k] = plot[k];
    }
    return out;
  }

  /** 内容哈希：{ ok, code, hash, version, bytes }。 */
  function hash(plot) {
    if (!isPlainObject(plot)) return { ok: false, code: CODE.E_PLOT };
    let text;
    try { text = canonical(contentOf(plot)); }
    catch (e) { return { ok: false, code: CODE.E_CYCLE }; }
    const h = hashText(text);
    return {
      ok: true,
      code: CODE.OK,
      hash: h,
      version: HASH_TAG + '-' + h,
      bytes: byteLength(text)
    };
  }

  /**
   * 新旧内容对比（纯函数，不改输入）。
   * 返回 { ok, code: CHANGED|UNCHANGED, changed, prevHash, hash, version,
   *        prevVersion, revision, bytes, plot }
   * revision：内容变了 = max(旧修订+1, 新声明版本)；没变 = 沿用旧修订（手改版本号不算数）。
   */
  function diff(prev, next) {
    if (!isPlainObject(next)) return { ok: false, code: CODE.E_PLOT };
    if (prev !== null && prev !== undefined && !isPlainObject(prev))
      return { ok: false, code: CODE.E_PLOT };

    const nh = hash(next);
    if (!nh.ok) return { ok: false, code: nh.code };

    let ph = null;
    if (prev) {
      ph = hash(prev);
      if (!ph.ok) return { ok: false, code: ph.code };
    }

    const changed = !prev || ph.hash !== nh.hash;
    const pv = prev && isPositiveInt(prev.version) ? prev.version : 0;
    const nv = isPositiveInt(next.version) ? next.version : 0;
    const revision = changed ? Math.max(pv + 1, nv, 1) : (pv || nv || 1);

    const out = {};
    for (const k of Object.keys(next)) out[k] = next[k];
    out.version = revision;

    return {
      ok: true,
      code: changed ? CODE.CHANGED : CODE.UNCHANGED,
      changed: changed,
      prevHash: ph ? ph.hash : null,
      hash: nh.hash,
      version: HASH_TAG + '-' + nh.hash,
      prevVersion: pv,
      revision: revision,
      bytes: nh.bytes,
      plot: out
    };
  }

  /** 读取已存地块的版本信息（不改盘）。 */
  function readVersion(store, id) {
    if (!store || typeof store.load !== 'function') return { ok: false, code: CODE.E_STORE };
    const v = validateId(id);
    if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };

    let loaded;
    try { loaded = store.load(v.id); }
    catch (e) { return { ok: false, code: CODE.E_STORE, id: v.id, error: String(e && e.message || e) }; }
    if (!loaded || !loaded.ok) {
      const missing = loaded && loaded.code === 'E_NOT_FOUND';
      return { ok: false, code: missing ? CODE.E_NOT_FOUND : CODE.E_STORE, id: v.id, storeCode: loaded && loaded.code };
    }

    const h = hash(loaded.plot);
    if (!h.ok) return { ok: false, code: h.code, id: v.id };
    return {
      ok: true,
      code: CODE.OK,
      id: v.id,
      hash: h.hash,
      version: h.version,
      revision: loaded.plot.version,
      bytes: loaded.bytes !== undefined ? loaded.bytes : h.bytes,
      plot: loaded.plot
    };
  }

  /**
   * 带版本提交：读旧 → 算哈希 → 内容变了才 +1 并 save，没变零写盘。
   * 返回 { ok, code: SAVED|UPDATED|UNCHANGED|E_*, id, hash, version, revision, plot, storeCode }
   */
  function commit(store, plot) {
    if (!store || typeof store.load !== 'function' || typeof store.save !== 'function')
      return { ok: false, code: CODE.E_STORE };
    if (!isPlainObject(plot)) return { ok: false, code: CODE.E_PLOT };
    const v = validateId(plot.id);
    if (!v.ok) return { ok: false, code: v.code, id: typeof plot.id === 'string' ? plot.id : '' };

    let loaded;
    try { loaded = store.load(v.id); }
    catch (e) { return { ok: false, code: CODE.E_STORE, id: v.id, error: String(e && e.message || e) }; }

    let prev = null;
    if (loaded && loaded.ok) prev = loaded.plot;
    else if (!loaded || loaded.code !== 'E_NOT_FOUND')
      return { ok: false, code: CODE.E_STORE, id: v.id, storeCode: loaded && loaded.code };

    const d = diff(prev, plot);
    if (!d.ok) return { ok: false, code: d.code, id: v.id };

    if (!d.changed) {
      return {
        ok: true,
        code: CODE.UNCHANGED,
        id: v.id,
        hash: d.hash,
        version: d.version,
        revision: d.revision,
        plot: d.plot,
        storeCode: 'UNCHANGED'
      };
    }

    let saved;
    try { saved = store.save(d.plot); }
    catch (e) { return { ok: false, code: CODE.E_STORE, id: v.id, error: String(e && e.message || e) }; }
    if (!saved || !saved.ok) {
      return {
        ok: false,
        code: CODE.E_STORE,
        id: v.id,
        storeCode: saved && saved.code,
        hash: d.hash,
        version: d.version,
        revision: d.revision
      };
    }

    return {
      ok: true,
      code: saved.code === 'UPDATED' ? CODE.UPDATED : CODE.SAVED,
      id: v.id,
      hash: d.hash,
      version: d.version,
      revision: d.revision,
      plot: d.plot,
      storeCode: saved.code
    };
  }

  function validateId(id) {
    if (typeof id !== 'string' || !ID_RE.test(id)) return { ok: false, code: CODE.E_ID };
    return { ok: true, id: id };
  }

  function normalizeOwner(owner) {
    if (typeof owner !== 'string') return null;
    const s = owner.trim().slice(0, MAX_OWNER);
    return s || null;
  }

  function normalizeTtl(ttl) {
    if (typeof ttl !== 'number' || !isFinite(ttl)) return null;
    const n = Math.floor(ttl);
    if (n < MIN_TTL || n > MAX_TTL) return null;
    return n;
  }

  function normalizeBase(base) {
    if (base === undefined || base === null) return { ok: true, base: null };
    if (typeof base !== 'string') return { ok: false, code: CODE.E_BASE };
    const s = base.trim();
    if (!s || s.length > MAX_BASE) return { ok: false, code: CODE.E_BASE };
    return { ok: true, base: s };
  }

  /**
   * 编辑锁表（内存 / 可持久化）。
   * opts = { now, ttl, token, state }
   *   now   注入时钟（测试 / 服务器统一时间）
   *   ttl   默认 TTL（毫秒，1..30 分钟）
   *   token 自定义 token 生成器 (id, owner, at) => string
   *   state dump() 的结果或锁数组，恢复时丢弃坏记录与已过期的锁
   */
  function createLockTable(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const clock = typeof o.now === 'function' ? o.now : function () { return Date.now(); };
    const defTtl = o.ttl === undefined ? DEFAULT_TTL : normalizeTtl(o.ttl);
    if (defTtl === null) throw new TypeError('plot-version: 默认 TTL 非法');

    const locks = new Map();
    let seq = 0;

    function defaultToken(id, owner, at) {
      seq++;
      return 'lk-' + hashText(id + '\u0000' + owner + '\u0000' + at + '\u0000' + seq);
    }

    const tokenFactory = typeof o.token === 'function' ? o.token : defaultToken;

    function nextToken(id, owner, at) {
      let v = null;
      try { v = tokenFactory(id, owner, at); } catch (e) { v = null; }
      if (typeof v !== 'string' || !v.trim()) v = defaultToken(id, owner, at);
      return v.trim().slice(0, MAX_TOKEN);
    }

    function normalizeRecord(rec, now) {
      if (!isPlainObject(rec)) return null;
      const v = validateId(rec.id);
      if (!v.ok) return null;
      const owner = normalizeOwner(rec.owner);
      if (!owner) return null;
      if (typeof rec.token !== 'string' || !rec.token.trim()) return null;
      if (typeof rec.at !== 'number' || !isFinite(rec.at) || rec.at < 0) return null;
      const ttl = normalizeTtl(rec.ttl);
      if (ttl === null) return null;
      const expires = typeof rec.expires === 'number' && isFinite(rec.expires) && rec.expires > rec.at
        ? Math.floor(rec.expires) : Math.floor(rec.at + ttl);
      if (expires <= now) return null;                  // 过期锁不复活
      const nb = normalizeBase(rec.base);
      if (!nb.ok) return null;
      return {
        id: v.id,
        owner: owner,
        token: rec.token.trim().slice(0, MAX_TOKEN),
        at: Math.floor(rec.at),
        ttl: ttl,
        expires: expires,
        base: nb.base
      };
    }

    const seed = o.state;
    const seedList = Array.isArray(seed) ? seed : (seed && Array.isArray(seed.locks) ? seed.locks : []);
    const restoreAt = clock();
    for (const rec of seedList) {
      const n = normalizeRecord(rec, restoreAt);
      if (n) locks.set(n.id, n);
    }

    function shape(rec, now) {
      return {
        id: rec.id,
        owner: rec.owner,
        token: rec.token,
        at: rec.at,
        ttl: rec.ttl,
        expires: rec.expires,
        remaining: Math.max(0, rec.expires - now),
        base: rec.base
      };
    }

    /** 查锁（只读，不清过期记录）。 */
    function check(id) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };
      const rec = locks.get(v.id);
      const t = clock();
      if (!rec)
        return { ok: true, code: CODE.FREE, id: v.id, held: false, expired: false, remaining: 0 };

      if (rec.expires <= t) {
        return {
          ok: true,
          code: CODE.EXPIRED,
          id: v.id,
          held: false,
          expired: true,
          remaining: 0,
          owner: rec.owner,
          token: rec.token,
          at: rec.at,
          ttl: rec.ttl,
          expires: rec.expires,
          base: rec.base
        };
      }
      return {
        ok: true,
        code: CODE.HELD,
        id: v.id,
        held: true,
        expired: false,
        remaining: rec.expires - t,
        owner: rec.owner,
        token: rec.token,
        at: rec.at,
        ttl: rec.ttl,
        expires: rec.expires,
        base: rec.base
      };
    }

    /**
     * 拿锁 / 续锁。同持有者重取 = RENEW（token 不变）；他人持有 = LOCKED（ok:false）。
     * 过期锁可被任何人接管，返回 stale:true。
     */
    function acquire(id, owner, options) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };
      const who = normalizeOwner(owner);
      if (!who) return { ok: false, code: CODE.E_OWNER, id: v.id };

      const p = options && typeof options === 'object' ? options : {};
      const ttl = p.ttl === undefined ? defTtl : normalizeTtl(p.ttl);
      if (ttl === null) return { ok: false, code: CODE.E_TTL, id: v.id };
      const nb = normalizeBase(p.base);
      if (!nb.ok) return { ok: false, code: nb.code, id: v.id };

      const t = clock();
      let prev = locks.get(v.id);
      let stale = false;
      if (prev && prev.expires <= t) {
        locks.delete(v.id);
        prev = null;
        stale = true;
      }

      if (prev) {
        if (prev.owner === who) {
          prev.at = t;
          prev.ttl = ttl;
          prev.expires = t + ttl;
          if (nb.base !== null) prev.base = nb.base;
          return {
            ok: true,
            code: CODE.RENEW,
            id: v.id,
            owner: who,
            token: prev.token,
            at: prev.at,
            ttl: prev.ttl,
            expires: prev.expires,
            remaining: ttl,
            base: prev.base,
            renewed: true,
            stale: false
          };
        }
        return {
          ok: false,
          code: CODE.LOCKED,
          id: v.id,
          owner: who,
          holder: prev.owner,
          at: prev.at,
          ttl: prev.ttl,
          expires: prev.expires,
          remaining: prev.expires - t,
          base: prev.base,
          stale: false
        };
      }

      const rec = {
        id: v.id,
        owner: who,
        token: nextToken(v.id, who, t),
        at: t,
        ttl: ttl,
        expires: t + ttl,
        base: nb.base
      };
      locks.set(v.id, rec);
      return {
        ok: true,
        code: CODE.ACQUIRED,
        id: v.id,
        owner: who,
        token: rec.token,
        at: rec.at,
        ttl: rec.ttl,
        expires: rec.expires,
        remaining: ttl,
        base: rec.base,
        renewed: false,
        stale: stale
      };
    }

    /** 续期：只有当前持有者可以；过期锁就地清掉并返回 EXPIRED。 */
    function renew(id, owner, ttl) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };
      const who = normalizeOwner(owner);
      if (!who) return { ok: false, code: CODE.E_OWNER, id: v.id };

      const nt = ttl === undefined ? null : normalizeTtl(ttl);
      if (ttl !== undefined && nt === null) return { ok: false, code: CODE.E_TTL, id: v.id };

      const t = clock();
      const rec = locks.get(v.id);
      if (!rec) return { ok: false, code: CODE.NO_LOCK, id: v.id };
      if (rec.expires <= t) {
        locks.delete(v.id);
        return { ok: false, code: CODE.EXPIRED, id: v.id, owner: rec.owner };
      }
      if (rec.owner !== who)
        return { ok: false, code: CODE.LOCKED, id: v.id, owner: who, holder: rec.owner, remaining: rec.expires - t };

      rec.at = t;
      rec.ttl = nt === null ? rec.ttl : nt;
      rec.expires = t + rec.ttl;
      return {
        ok: true,
        code: CODE.RENEW,
        id: v.id,
        owner: who,
        token: rec.token,
        at: rec.at,
        ttl: rec.ttl,
        expires: rec.expires,
        remaining: rec.ttl,
        base: rec.base
      };
    }

    /** 释放：必须带 token；过期锁返回 EXPIRED（ok:true），不阻塞调用方重试。 */
    function release(id, token, options) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };
      if (typeof token !== 'string' || !token.trim())
        return { ok: false, code: CODE.E_TOKEN, id: v.id };

      const rec = locks.get(v.id);
      if (!rec) return { ok: true, code: CODE.NO_LOCK, id: v.id, released: false };

      const t = clock();
      if (rec.expires <= t) {
        locks.delete(v.id);
        return { ok: true, code: CODE.EXPIRED, id: v.id, released: false, owner: rec.owner };
      }

      const force = !!(options && typeof options === 'object' && options.force === true);
      if (!force && rec.token !== token.trim())
        return { ok: false, code: CODE.NOT_HOLDER, id: v.id, holder: rec.owner };

      locks.delete(v.id);
      return {
        ok: true,
        code: CODE.RELEASED,
        id: v.id,
        released: true,
        owner: rec.owner,
        forced: force && rec.token !== token.trim()
      };
    }

    /** 用当前内容版本核对锁的 base：MATCH / MISMATCH / UNBOUND / NO_LOCK / EXPIRED。 */
    function verify(id, version) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };
      if (typeof version !== 'string' || !VERSION_RE.test(version))
        return { ok: false, code: CODE.E_HASH, id: v.id };

      const c = check(v.id);
      if (!c.held) {
        return { ok: false, code: c.code === CODE.EXPIRED ? CODE.EXPIRED : CODE.NO_LOCK, id: v.id };
      }
      if (!c.base) return { ok: true, code: CODE.UNBOUND, id: v.id, owner: c.owner };
      if (c.base === version) {
        return { ok: true, code: CODE.MATCH, id: v.id, owner: c.owner, version: version };
      }
      return {
        ok: false,
        code: CODE.MISMATCH,
        id: v.id,
        owner: c.owner,
        expected: c.base,
        actual: version
      };
    }

    /** 清理过期锁；返回清掉的把数。 */
    function purge() {
      const t = clock();
      let removed = 0;
      for (const id of Array.from(locks.keys())) {
        const rec = locks.get(id);
        if (rec && rec.expires <= t) {
          locks.delete(id);
          removed++;
        }
      }
      return { ok: true, code: CODE.OK, removed: removed };
    }

    function snapshot() {
      const t = clock();
      return Array.from(locks.values())
        .sort(function (a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; })
        .map(function (rec) { return shape(rec, t); });
    }

    /** 可序列化快照：持久化只存事实，remaining 是读取时算出来的。 */
    function dump() {
      return {
        schema: LOCK_SCHEMA,
        version: VERSION,
        locks: Array.from(locks.values())
          .sort(function (a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; })
          .map(function (rec) {
            return {
              id: rec.id,
              owner: rec.owner,
              token: rec.token,
              at: rec.at,
              ttl: rec.ttl,
              expires: rec.expires,
              base: rec.base
            };
          })
      };
    }

    function clear() {
      const n = locks.size;
      locks.clear();
      return { ok: true, code: CODE.OK, removed: n };
    }

    return {
      acquire: acquire,
      check: check,
      renew: renew,
      release: release,
      verify: verify,
      purge: purge,
      snapshot: snapshot,
      dump: dump,
      clear: clear,
      has: function (id) { return check(id).held === true; },
      size: function () { return locks.size; }
    };
  }

  return {
    VERSION: VERSION,
    HASH_TAG: HASH_TAG,
    HASH_LEN: HASH_LEN,
    LOCK_SCHEMA: LOCK_SCHEMA,
    DEFAULT_TTL: DEFAULT_TTL,
    MIN_TTL: MIN_TTL,
    MAX_TTL: MAX_TTL,
    MAX_OWNER: MAX_OWNER,
    MAX_TOKEN: MAX_TOKEN,
    MAX_BASE: MAX_BASE,
    ID_SOURCE: ID_SOURCE,
    VERSION_RE: VERSION_RE,
    CODE: CODE,
    canonical: canonical,
    byteLength: byteLength,
    hashText: hashText,
    contentOf: contentOf,
    hash: hash,
    diff: diff,
    readVersion: readVersion,
    commit: commit,
    validateId: validateId,
    createLockTable: createLockTable
  };
});
