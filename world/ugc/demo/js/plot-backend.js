/* plot-backend.js — M29 后端适配层（本地 mock 与真实后端同一接口）
 *
 * 职责：把「编辑器怎么跟后端说话」收敛成一份协议 + 一个客户端：
 *   - 协议：请求 { schema:'flux.backend/1', op, payload } → 回包 { schema, ok, code, data }；
 *   - 驱动：createMockBackend({ store, check }) 进程内跑（复用 M9-1 存储与 M9-3 校验服务）；
 *           createHttpBackend({ fetch, base }) 走网络（fetch 可注入，便于测试与未来换实现）；
 *   - 客户端：createClient(driver) 对两种驱动暴露完全相同的异步方法表（INTERFACE）。
 *   - 失败：一切异常走返回码，不抛出；超时 / 网络 / 非 2xx / 坏回包分开记。
 *
 * 依赖：零 require；不碰 DOM、不读文件。存储与校验服务全部注入。
 * 浏览器挂 UGC.plotBackend，Node require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotBackend = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const REQ_SCHEMA = 'flux.backend/1';
  const RES_SCHEMA = 'flux.backend/1';

  // 与 plot.schema.json 的 properties.id.pattern 完全一致（也等同 M9-1 / M28）
  const ID_SOURCE = '^[a-z0-9-]+/p-[0-9]{4}$';
  const ID_RE = new RegExp(ID_SOURCE);

  const OPS = ['ping', 'load', 'save', 'list', 'remove', 'submit', 'run', 'gate'];
  const INTERFACE = OPS.slice();

  const MAX_BODY = 2 * 1024 * 1024;          // 与 io.apply / plot-io 同一硬上限
  const DEFAULT_TIMEOUT = 8000;              // 客户端超时（毫秒）
  const MAX_TIMEOUT = 60000;
  const MAX_MESSAGE = 200;

  const CODE = {
    OK: 'OK',
    E_OP: 'E_OP',
    E_SIZE: 'E_SIZE',
    E_CYCLE: 'E_CYCLE',
    E_RESPONSE: 'E_RESPONSE',
    E_STATUS: 'E_STATUS',
    E_NETWORK: 'E_NETWORK',
    E_TIMEOUT: 'E_TIMEOUT',
    E_UNAVAILABLE: 'E_UNAVAILABLE',
    E_CONFIG: 'E_CONFIG',
    E_BACKEND: 'E_BACKEND'
  };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function messageOf(e) {
    const raw = e && e.message !== undefined ? e.message : e;
    const s = typeof raw === 'string' ? raw.trim() : String(raw === undefined || raw === null ? '' : raw);
    return s ? s.slice(0, MAX_MESSAGE) : '未知错误';
  }

  function byteLength(text) {
    if (typeof TextEncoder !== 'undefined') return new TextEncoder().encode(text).length;
    if (typeof Buffer !== 'undefined') return Buffer.byteLength(text, 'utf8');
    return unescape(encodeURIComponent(text)).length;
  }

  function normalizeTimeout(value) {
    if (typeof value !== 'number' || !isFinite(value)) return null;
    const n = Math.floor(value);
    if (n < 0 || n > MAX_TIMEOUT) return null;
    return n;
  }

  function validateId(id) {
    if (typeof id !== 'string' || !ID_RE.test(id)) return { ok: false, code: 'E_ID' };
    return { ok: true, id: id };
  }

  function envelope(ok, code, data, message) {
    const out = {
      schema: RES_SCHEMA,
      ok: ok === true,
      code: typeof code === 'string' && code ? code : CODE.E_RESPONSE,
      data: isPlainObject(data) ? data : {}
    };
    if (message) out.message = messageOf(message);
    return out;
  }

  function fail(code, op, message) {
    return envelope(false, code, { op: op }, message);
  }

  /** 驱动结果 → 回包 data（ok / code 走信封，不重复进 data）。 */
  function dataOf(result) {
    const out = {};
    if (!isPlainObject(result)) return out;
    for (const k of Object.keys(result)) {
      if (k === 'ok' || k === 'code') continue;
      out[k] = result[k];
    }
    return out;
  }

  /**
   * 请求编码：唯一入口，负责 op 白名单与 2MB 体积闸。
   * payload 省略时写 null；不可序列化（循环引用）返回 E_CYCLE。
   */
  function encodeRequest(op, payload) {
    if (typeof op !== 'string' || OPS.indexOf(op) < 0) {
      return { ok: false, code: CODE.E_OP, op: typeof op === 'string' ? op : '' };
    }

    const body = { schema: REQ_SCHEMA, op: op, payload: payload === undefined ? null : payload };
    let text;
    try { text = JSON.stringify(body); }
    catch (e) { return { ok: false, code: CODE.E_CYCLE, op: op, error: 'cycle' }; }
    if (typeof text !== 'string') return { ok: false, code: CODE.E_CYCLE, op: op, error: 'cycle' };

    const bytes = byteLength(text);
    if (bytes > MAX_BODY) return { ok: false, code: CODE.E_SIZE, op: op, bytes: bytes };

    return { ok: true, code: CODE.OK, op: op, body: body, text: text, bytes: bytes };
  }

  /**
   * 回包解码：对象或 JSON 文本都收。
   * 只认 { schema, ok:boolean, code:string, data?:object }；其余形状一律 E_RESPONSE。
   */
  function decodeResponse(raw) {
    let doc = raw;

    if (typeof raw === 'string') {
      const text = raw.trim();
      if (!text) return { schemaOk: false, code: CODE.E_RESPONSE, field: 'body' };
      const bytes = byteLength(text);
      if (bytes > MAX_BODY) return { schemaOk: false, code: CODE.E_SIZE, bytes: bytes };
      try { doc = JSON.parse(text); }
      catch (e) { return { schemaOk: false, code: CODE.E_RESPONSE, field: 'json' }; }
    }

    if (!isPlainObject(doc)) return { schemaOk: false, code: CODE.E_RESPONSE, field: 'root' };
    if (doc.schema !== RES_SCHEMA) return { schemaOk: false, code: CODE.E_RESPONSE, field: 'schema' };
    if (typeof doc.ok !== 'boolean') return { schemaOk: false, code: CODE.E_RESPONSE, field: 'ok' };
    if (typeof doc.code !== 'string' || !doc.code) return { schemaOk: false, code: CODE.E_RESPONSE, field: 'code' };

    return {
      schemaOk: true,
      ok: doc.ok,
      code: doc.code,
      data: isPlainObject(doc.data) ? doc.data : {},
      message: doc.message === undefined ? null : messageOf(doc.message)
    };
  }

  /**
   * 本地 mock 驱动：协议与真实后端一致，只是把 op 落在进程内。
   * 依赖注入：store（M9-1，CRUD）/ check（M9-3，工单）；缺哪个哪个 op 就 E_UNAVAILABLE。
   */
  function createMockBackend(deps) {
    const d = deps && typeof deps === 'object' ? deps : {};
    const store = d.store && typeof d.store === 'object' ? d.store : null;
    const check = d.check && typeof d.check === 'object' ? d.check : null;
    const clock = typeof d.now === 'function' ? d.now : function () { return Date.now(); };
    let served = 0;

    function needStore(op) { return store ? null : fail(CODE.E_UNAVAILABLE, op, '存储层未注入'); }
    function needCheck(op) { return check ? null : fail(CODE.E_UNAVAILABLE, op, '校验服务未注入'); }

    function request(op, payload) {
      served += 1;
      if (typeof op !== 'string' || OPS.indexOf(op) < 0) return fail(CODE.E_OP, op);

      const p = isPlainObject(payload) ? payload : {};
      try {
        if (op === 'ping') {
          return envelope(true, CODE.OK, { mode: 'mock', version: VERSION, at: clock() });
        }

        if (op === 'load' || op === 'remove') {
          const gap = needStore(op);
          if (gap) return gap;
          const r = op === 'load' ? store.load(p.id) : store.remove(p.id);
          return envelope(r && r.ok, r && r.code, dataOf(r), r && !r.ok ? (r.error || '存储返回 ' + r.code) : null);
        }

        if (op === 'save') {
          const gap = needStore(op);
          if (gap) return gap;
          const plot = p.plot !== undefined ? p.plot : p;
          const r = store.save(plot);
          return envelope(r && r.ok, r && r.code, dataOf(r), r && !r.ok ? (r.error || '存储返回 ' + r.code) : null);
        }

        if (op === 'list') {
          const gap = needStore(op);
          if (gap) return gap;
          const r = store.list();
          return envelope(r && r.ok, r && r.code, dataOf(r), r && !r.ok ? (r.error || '存储返回 ' + r.code) : null);
        }

        if (op === 'submit' || op === 'run' || op === 'gate') {
          const gap = needCheck(op);
          if (gap) return gap;
          let r;
          if (op === 'submit') r = check.submit(p.plot, p.options);
          else if (op === 'run') r = check.run(p.jobId, p.options);
          else r = check.gate(p.jobId);
          return envelope(r && r.ok, r && r.code, dataOf(r), r && !r.ok ? '校验服务返回 ' + r.code : null);
        }

        return fail(CODE.E_OP, op);
      } catch (e) {
        return fail(CODE.E_BACKEND, op, messageOf(e));
      }
    }

    return {
      mode: 'mock',
      request: request,
      served: function () { return served; }
    };
  }

  /**
   * HTTP 驱动：把同一份请求信封 POST 到 <base>/<op>，回包走同一份解码闸。
   * fetch 缺省取全局 fetch；显式传 fetch:null 表示「没有网络实现」，prerequisite 测试可钉死。
   */
  function createHttpBackend(opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const base = typeof o.base === 'string' ? o.base.replace(/\/+$/, '') : '';
    const impl = o.fetch === null ? null
      : (typeof o.fetch === 'function' ? o.fetch
        : (typeof fetch === 'function' ? fetch : null));
    const headers = Object.assign(
      { 'content-type': 'application/json' },
      isPlainObject(o.headers) ? o.headers : {}
    );
    let served = 0;

    function request(op, payload) {
      served += 1;
      if (typeof op !== 'string' || OPS.indexOf(op) < 0) return Promise.resolve(fail(CODE.E_OP, op));
      if (!impl) return Promise.resolve(fail(CODE.E_UNAVAILABLE, op, '未提供 fetch'));
      if (!base) return Promise.resolve(fail(CODE.E_CONFIG, op, '未配置 base'));

      const enc = encodeRequest(op, payload);
      if (!enc.ok) return Promise.resolve(fail(enc.code, op, '请求体不合法'));

      let res;
      try { res = impl(base + '/' + op, { method: 'POST', headers: headers, body: enc.text }); }
      catch (e) { return Promise.resolve(fail(CODE.E_NETWORK, op, messageOf(e))); }

      return Promise.resolve(res).then(function (r) {
        if (!isPlainObject(r)) return fail(CODE.E_RESPONSE, op, '回包对象缺失');

        const status = typeof r.status === 'number' ? r.status : 200;
        if (status < 200 || status >= 300) return fail(CODE.E_STATUS, op, 'HTTP ' + status);

        let body;
        if (typeof r.text === 'function') body = r.text();
        else if (typeof r.json === 'function') body = r.json();
        else body = r.body;

        return Promise.resolve(body).then(function (raw) {
          const d = decodeResponse(raw);
          if (!d.schemaOk) return fail(d.code, op, '回包不符合协议');
          return envelope(d.ok, d.code, d.data, d.message);
        }, function (e) {
          return fail(CODE.E_RESPONSE, op, messageOf(e));
        });
      }, function (e) {
        return fail(CODE.E_NETWORK, op, messageOf(e));
      });
    }

    return {
      mode: 'http',
      request: request,
      served: function () { return served; }
    };
  }

  /**
   * 客户端：两种驱动共用一份方法表。
   * 所有方法返回 Promise<{ ok, code, op, data, ...data 字段 }>；不抛错。
   * timeout = 0 表示不设超时闸（进程内 mock 常用）。
   */
  function createClient(driver, opts) {
    if (!driver || typeof driver.request !== 'function') {
      throw new TypeError('plot-backend: driver.request 缺失');
    }

    const o = opts && typeof opts === 'object' ? opts : {};
    const timeout = o.timeout === undefined ? DEFAULT_TIMEOUT : normalizeTimeout(o.timeout);
    if (timeout === null) throw new TypeError('plot-backend: 超时非法');
    const mode = typeof driver.mode === 'string' ? driver.mode : 'custom';

    function result(raw, op) {
      const d = decodeResponse(raw);
      if (!d.schemaOk) return { ok: false, code: d.code, op: op, data: {} };

      const out = { ok: d.ok, code: d.code, op: op };
      if (d.message) out.message = d.message;
      for (const k of Object.keys(d.data)) {
        if (!(k in out)) out[k] = d.data[k];
      }
      out.data = d.data;
      return out;
    }

    function call(op, payload) {
      const enc = encodeRequest(op, payload);
      if (!enc.ok) return Promise.resolve({ ok: false, code: enc.code, op: op, data: {} });

      let pending;
      try { pending = driver.request(op, payload); }
      catch (e) { return Promise.resolve({ ok: false, code: CODE.E_BACKEND, op: op, message: messageOf(e), data: {} }); }
      if (!pending || typeof pending.then !== 'function') pending = Promise.resolve(pending);

      if (!timeout) {
        return pending.then(function (value) { return result(value, op); },
          function (e) { return { ok: false, code: CODE.E_NETWORK, op: op, message: messageOf(e), data: {} }; });
      }

      return new Promise(function (resolve) {
        let settled = false;
        const timer = setTimeout(function () {
          if (settled) return;
          settled = true;
          resolve({ ok: false, code: CODE.E_TIMEOUT, op: op, timeout: timeout, data: {} });
        }, timeout);

        pending.then(function (value) {
          if (settled) return;
          settled = true;
          clearTimeout(timer);
          resolve(result(value, op));
        }, function (e) {
          if (settled) return;
          settled = true;
          clearTimeout(timer);
          resolve({ ok: false, code: CODE.E_NETWORK, op: op, message: messageOf(e), data: {} });
        });
      });
    }

    const client = {
      mode: mode,
      timeout: timeout,
      call: call,
      ping: function () { return call('ping', {}); },
      load: function (id) { return call('load', { id: id }); },
      save: function (plot) { return call('save', { plot: plot }); },
      list: function () { return call('list', {}); },
      remove: function (id) { return call('remove', { id: id }); },
      submit: function (plot, options) { return call('submit', { plot: plot, options: options }); },
      run: function (jobId, options) { return call('run', { jobId: jobId, options: options }); },
      gate: function (jobId) { return call('gate', { jobId: jobId }); },
      describe: function () { return { mode: mode, ops: INTERFACE.slice(), timeout: timeout }; }
    };

    return client;
  }

  /** 接口完备性检查：缺哪个方法就报哪个（同一接口的机器可判形式）。 */
  function missingMethods(target) {
    const miss = [];
    for (const name of INTERFACE) {
      if (!target || typeof target[name] !== 'function') miss.push(name);
    }
    return miss;
  }

  function format(result) {
    if (!isPlainObject(result)) return '';
    const op = typeof result.op === 'string' && result.op ? result.op : '后端';
    return op + ' · ' + (typeof result.code === 'string' ? result.code : '?');
  }

  /**
   * 自检 N101..N104：输入形状 / 请求与回包协议 / 客户端接口完备 / 体积上限。
   * 每个输入面单独计数（request / response / client 三面可同时给）。
   */
  function validate(input) {
    const issues = [];
    function add(code, msg) { issues.push({ code: code, msg: msg }); }

    if (!isPlainObject(input)) {
      add('N101', '自检输入必须是对象');
      return { ok: false, code: 'ISSUES', issues: issues, total: 0 };
    }

    let total = 0;

    if (input.request !== undefined) {
      total++;
      const r = isPlainObject(input.request)
        ? encodeRequest(input.request.op, input.request.payload)
        : { ok: false, code: CODE.E_OP };
      if (!r.ok) {
        if (r.code === CODE.E_SIZE) add('N104', '请求体超过 ' + MAX_BODY + ' 字节');
        else add('N102', '请求不合协议（' + r.code + '）');
      }
    }

    if (input.response !== undefined) {
      total++;
      const d = decodeResponse(input.response);
      if (!d.schemaOk) {
        if (d.code === CODE.E_SIZE) add('N104', '回包超过 ' + MAX_BODY + ' 字节');
        else add('N102', '回包不合协议（' + d.code + '）');
      }
    }

    if (input.client !== undefined) {
      total++;
      const miss = missingMethods(input.client);
      if (miss.length) add('N103', '客户端缺少方法：' + miss.join(', '));
    }

    return { ok: issues.length === 0, code: issues.length ? 'ISSUES' : 'OK', issues: issues, total: total };
  }

  return {
    VERSION: VERSION,
    REQ_SCHEMA: REQ_SCHEMA,
    RES_SCHEMA: RES_SCHEMA,
    ID_SOURCE: ID_SOURCE,
    ID_RE: ID_RE,
    OPS: OPS,
    INTERFACE: INTERFACE,
    MAX_BODY: MAX_BODY,
    DEFAULT_TIMEOUT: DEFAULT_TIMEOUT,
    MAX_TIMEOUT: MAX_TIMEOUT,
    CODE: CODE,
    byteLength: byteLength,
    validateId: validateId,
    normalizeTimeout: normalizeTimeout,
    encodeRequest: encodeRequest,
    decodeResponse: decodeResponse,
    createMockBackend: createMockBackend,
    createHttpBackend: createHttpBackend,
    createClient: createClient,
    missingMethods: missingMethods,
    format: format,
    validate: validate
  };
});
