/* plot-store.js — M9-1 地块文件存储（CRUD；浏览器 / Node 同源）
 *
 * 存储模型：一块地一个文件，<dir>/<domain>__<p-XXXX>.json；文件内容 = 排序键 JSON。
 * 后端可插拔（同一套 CRUD 跑三种后端）：
 *   - createFsStore(dir)     Node：真实文件（先写临时文件再 rename，避免半截文件）
 *   - createMemoryStore()    测试 / 浏览器内存
 *   - createLocalStore(ls)   浏览器 localStorage
 *
 * 幂等：
 *   - save 内容不变（与键序无关）不重写文件，返回 UNCHANGED；
 *   - remove 不存在的编号不算错，返回 MISSING；
 *   - 文件里不写时间戳 / 自增序号，重复保存的字节完全一致。
 *
 * 边界：编号必须匹配地块契约 ^[a-z0-9-]+/p-[0-9]{4}$（防路径穿越），
 *       单文件上限 MAX_BYTES；坏文件在 list 里计入 bad，load 返回 E_CORRUPT。
 *
 * 本层只做存储：不做 schema 机检（M9-3）；内容哈希版本与编辑锁见 plot-version.js（M9-2）。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotStore = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const VERSION = 1;
  const EXT = '.json';
  const MAX_BYTES = 512 * 1024;
  const MAX_LIST = 4096;

  // 与 plot.schema.json 的 properties.id.pattern 完全一致
  const ID_SOURCE = '^[a-z0-9-]+/p-[0-9]{4}$';
  const ID_RE = new RegExp(ID_SOURCE);

  const CODE = {
    SAVED: 'SAVED',
    UPDATED: 'UPDATED',
    UNCHANGED: 'UNCHANGED',
    DELETED: 'DELETED',
    MISSING: 'MISSING',
    OK: 'OK',
    PARTIAL: 'PARTIAL',
    E_PLOT: 'E_PLOT',
    E_ID: 'E_ID',
    E_SIZE: 'E_SIZE',
    E_CYCLE: 'E_CYCLE',
    E_NOT_FOUND: 'E_NOT_FOUND',
    E_CORRUPT: 'E_CORRUPT',
    E_BACKEND: 'E_BACKEND'
  };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  /** 排序键 JSON：同一份数据不因属性书写顺序不同而产生不同字节。 */
  function stableStringify(value) {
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

  /** 编号校验：必须已是契约原样（不 trim），否则文件内容与文件名会不一致。 */
  function validateId(id) {
    if (typeof id !== 'string' || !ID_RE.test(id)) return { ok: false, code: CODE.E_ID };
    return { ok: true, id: id };
  }

  /** 编号 → 文件名；域和地块号都不含下划线，故 "__" 拼接可逆。 */
  function idToName(id) {
    const v = validateId(id);
    if (!v.ok) return null;
    return v.id.replace('/', '__') + EXT;
  }

  /** 文件名 → 编号；不合契约返回 null。 */
  function nameToId(name) {
    if (typeof name !== 'string' || name.slice(-EXT.length) !== EXT) return null;
    const base = name.slice(0, -EXT.length);
    const i = base.indexOf('__');
    if (i <= 0 || i + 2 >= base.length) return null;
    const id = base.slice(0, i) + '/' + base.slice(i + 2);
    return validateId(id).ok ? id : null;
  }

  /** 通用 CRUD：backend 需提供 readFile/writeFile/removeFile/listFiles，可选 stat。 */
  function createStore(backend) {
    if (!backend || typeof backend !== 'object') throw new TypeError('plot-store: backend 缺失');
    for (const fn of ['readFile', 'writeFile', 'removeFile', 'listFiles']) {
      if (typeof backend[fn] !== 'function') throw new TypeError('plot-store: backend 缺少 ' + fn);
    }

    const store = { kind: backend.kind || 'custom', dir: backend.dir || null };

    /**
     * 保存地块（覆盖写）。返回 { ok, code, id, name, bytes, existed }。
     * code：SAVED（新）/ UPDATED（内容变了）/ UNCHANGED（字节相同，未写盘）。
     */
    store.save = function (plot) {
      if (!isPlainObject(plot)) return { ok: false, code: CODE.E_PLOT, id: '', name: '' };
      const v = validateId(plot.id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof plot.id === 'string' ? plot.id : '', name: '' };
      const id = v.id;
      const name = idToName(id);

      let text;
      try { text = stableStringify(plot) + '\n'; }
      catch (e) { return { ok: false, code: CODE.E_CYCLE, id: id, name: name }; }
      const bytes = byteLength(text);
      if (bytes > MAX_BYTES) return { ok: false, code: CODE.E_SIZE, id: id, name: name, bytes: bytes };

      let prev;
      try { prev = backend.readFile(name); }
      catch (e) { return { ok: false, code: CODE.E_BACKEND, id: id, name: name, error: String(e && e.message || e) }; }

      const existed = prev !== null && prev !== undefined;
      if (existed && prev === text) {
        return { ok: true, code: CODE.UNCHANGED, id: id, name: name, bytes: bytes, existed: true };
      }

      try { backend.writeFile(name, text); }
      catch (e) { return { ok: false, code: CODE.E_BACKEND, id: id, name: name, error: String(e && e.message || e) }; }

      return {
        ok: true,
        code: existed ? CODE.UPDATED : CODE.SAVED,
        id: id,
        name: name,
        bytes: bytes,
        existed: existed
      };
    };

    /** 读取地块。返回 { ok, code, id, name, plot, bytes }。 */
    store.load = function (id) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };
      const name = idToName(v.id);

      let text;
      try { text = backend.readFile(name); }
      catch (e) { return { ok: false, code: CODE.E_BACKEND, id: v.id, name: name, error: String(e && e.message || e) }; }
      if (text === null || text === undefined)
        return { ok: false, code: CODE.E_NOT_FOUND, id: v.id, name: name };

      let plot;
      try { plot = JSON.parse(text); }
      catch (e) { return { ok: false, code: CODE.E_CORRUPT, id: v.id, name: name }; }
      if (!isPlainObject(plot) || plot.id !== v.id)
        return { ok: false, code: CODE.E_CORRUPT, id: v.id, name: name };

      return { ok: true, code: CODE.OK, id: v.id, name: name, plot: plot, bytes: byteLength(text) };
    };

    /** 列出地块（按编号排序）。坏文件计入 bad，不中断列表。 */
    store.list = function () {
      let names;
      try { names = backend.listFiles(); }
      catch (e) { return { ok: false, code: CODE.E_BACKEND, items: [], bad: 0, error: String(e && e.message || e) }; }
      if (!Array.isArray(names)) names = [];

      const items = [];
      let bad = 0;
      let truncated = false;
      for (const name of names) {
        if (typeof name !== 'string' || name.slice(-EXT.length) !== EXT) continue;
        let text;
        try { text = backend.readFile(name); }
        catch (e) { text = null; }
        if (text === null || text === undefined) { bad++; continue; }

        let plot;
        try { plot = JSON.parse(text); }
        catch (e) { bad++; continue; }
        if (!isPlainObject(plot) || !validateId(plot.id).ok) { bad++; continue; }
        if (idToName(plot.id) !== name) { bad++; continue; }   // 文件名与编号不一致

        const item = { id: plot.id, name: name, bytes: byteLength(text) };
        if (typeof backend.stat === 'function') {
          let st = null;
          try { st = backend.stat(name); } catch (e) { st = null; }
          if (st && typeof st.at === 'number' && isFinite(st.at)) item.at = Math.round(st.at);
        }
        items.push(item);
        if (items.length >= MAX_LIST) { truncated = true; break; }
      }

      items.sort(function (a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; });
      return {
        ok: true,
        code: bad ? CODE.PARTIAL : CODE.OK,
        items: items,
        bad: bad,
        truncated: truncated,
        total: items.length
      };
    };

    /** 删除地块（幂等）：DELETED / MISSING。 */
    store.remove = function (id) {
      const v = validateId(id);
      if (!v.ok) return { ok: false, code: v.code, id: typeof id === 'string' ? id : '' };
      const name = idToName(v.id);

      let prev;
      try { prev = backend.readFile(name); }
      catch (e) { return { ok: false, code: CODE.E_BACKEND, id: v.id, name: name, error: String(e && e.message || e) }; }
      const existed = prev !== null && prev !== undefined;

      try { backend.removeFile(name); }
      catch (e) { return { ok: false, code: CODE.E_BACKEND, id: v.id, name: name, error: String(e && e.message || e) }; }

      return { ok: true, code: existed ? CODE.DELETED : CODE.MISSING, id: v.id, name: name, existed: existed };
    };

    /** 是否存在（坏文件也算存在，读取失败返回 false）。 */
    store.has = function (id) {
      const v = validateId(id);
      if (!v.ok) return false;
      try {
        const text = backend.readFile(idToName(v.id));
        return text !== null && text !== undefined;
      } catch (e) { return false; }
    };

    /** CRUD 的 delete 别名（验收口径用 delete，语义同 remove）。 */
    store.delete = store.remove;

    store.ids = function () {
      const r = store.list();
      return r.items.map(function (x) { return x.id; });
    };

    return store;
  }

  function nodeRequire(name) {
    if (typeof require === 'function' && typeof module === 'object' && module && module.exports) return require(name);
    return null;
  }

  /** Node 文件后端：目录可延时创建；写入走临时文件 + rename。 */
  function createFsStore(dir) {
    const fs = nodeRequire('node:fs');
    const path = nodeRequire('node:path');
    if (!fs || !path) throw new Error('plot-store: 当前环境没有 fs，请改用 createMemoryStore / createLocalStore');
    if (typeof dir !== 'string' || !dir) throw new TypeError('plot-store: createFsStore 需要目录');

    const base = path.resolve(dir);
    function fileOf(name) {
      const p = path.resolve(base, name);
      const rel = path.relative(base, p);
      if (!rel || rel === '..' || rel.slice(0, 3) === '..' + path.sep || path.isAbsolute(rel))
        throw new Error('plot-store: 非法文件名 ' + name);
      return p;
    }

    let tmpSeq = 0;
    return createStore({
      kind: 'fs',
      dir: base,
      readFile: function (name) {
        try { return fs.readFileSync(fileOf(name), 'utf8'); }
        catch (e) { if (e && e.code === 'ENOENT') return null; throw e; }
      },
      writeFile: function (name, text) {
        fs.mkdirSync(base, { recursive: true });
        const target = fileOf(name);
        const tmp = target + '.tmp-' + (typeof process !== 'undefined' ? process.pid : 0) + '-' + (++tmpSeq);
        try {
          fs.writeFileSync(tmp, text, 'utf8');
          fs.renameSync(tmp, target);
        } catch (e) {
          try { if (fs.existsSync(tmp)) fs.unlinkSync(tmp); } catch (e2) { }
          throw e;
        }
      },
      removeFile: function (name) {
        try { fs.unlinkSync(fileOf(name)); }
        catch (e) { if (!e || e.code !== 'ENOENT') throw e; }
      },
      listFiles: function () {
        if (!fs.existsSync(base)) return [];
        return fs.readdirSync(base).filter(function (n) { return n.slice(-EXT.length) === EXT; });
      },
      stat: function (name) {
        try { return { at: fs.statSync(fileOf(name)).mtimeMs }; }
        catch (e) { return null; }
      }
    });
  }

  /** 内存后端：测试 / 浏览器；at 只存在于元数据，不写进文件内容。 */
  function createMemoryStore(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const files = new Map();
    const meta = new Map();
    const clock = typeof o.now === 'function' ? o.now : function () { return Date.now(); };

    return createStore({
      kind: 'memory',
      readFile: function (name) { return files.has(name) ? files.get(name) : null; },
      writeFile: function (name, text) {
        files.set(name, text);
        meta.set(name, { at: clock() });
      },
      removeFile: function (name) { files.delete(name); meta.delete(name); },
      listFiles: function () { return Array.from(files.keys()); },
      stat: function (name) { return meta.has(name) ? meta.get(name) : null; }
    });
  }

  /** localStorage 后端：prefix 用于与页面其他键隔离。 */
  function createLocalStore(storage, prefix) {
    if (!storage || typeof storage.getItem !== 'function' || typeof storage.setItem !== 'function')
      throw new TypeError('plot-store: createLocalStore 需要 Storage 兼容对象');
    const head = typeof prefix === 'string' ? prefix : 'ugc.plot-store:';

    function keyOf(name) { return head + name; }

    return createStore({
      kind: 'local',
      readFile: function (name) {
        const v = storage.getItem(keyOf(name));
        return v === null || v === undefined ? null : String(v);
      },
      writeFile: function (name, text) { storage.setItem(keyOf(name), text); },
      removeFile: function (name) {
        if (typeof storage.removeItem === 'function') storage.removeItem(keyOf(name));
      },
      listFiles: function () {
        const out = [];
        const len = typeof storage.length === 'number' ? storage.length : 0;
        for (let i = 0; i < len; i++) {
          const k = typeof storage.key === 'function' ? storage.key(i) : null;
          if (typeof k !== 'string' || k.slice(0, head.length) !== head) continue;
          out.push(k.slice(head.length));
        }
        return out;
      }
    });
  }

  return {
    VERSION: VERSION,
    EXT: EXT,
    MAX_BYTES: MAX_BYTES,
    MAX_LIST: MAX_LIST,
    ID_SOURCE: ID_SOURCE,
    CODE: CODE,
    stableStringify: stableStringify,
    byteLength: byteLength,
    validateId: validateId,
    idToName: idToName,
    nameToId: nameToId,
    createStore: createStore,
    createFsStore: createFsStore,
    createMemoryStore: createMemoryStore,
    createLocalStore: createLocalStore
  };
});
