/* plot-io.js — M28 导入导出（JSON / 分享链接）
 *
 * 职责：把「一份地块怎么带出去、怎么带回来」收敛成一层纯函数：
 *   - 导出：排序键 JSON（同内容字节一致），可加信封；文件名与 M9-1 同源；
 *   - 导入：只解析与验收，不写存储（写入由调用方注入 apply / store）；
 *   - 分享链接：flux://plot/<id>[#<room>] 与 #p=<base64url> 内嵌地块两条形态；
 *   - 安全：一切坏输入走返回码而非抛错；体积 / 编号 / 形状三道闸。
 *
 * 依赖：零 require；不碰 DOM、不读文件。浏览器挂 UGC.plotIo，Node require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotIo = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const SCHEMA = 'flux.io/1';                  // 分享信封（纯地块 JSON 用于直接导入）
  const PLOT_SCHEMA = 'flux.plot/1';
  const LINK_SCHEME = 'flux://plot/';
  const LINK_SCHEMA = 'flux.iolink/1';

  // 与 plot.schema.json 的 properties.id.pattern 完全一致（也等同 M9-1 的 ID_SOURCE）
  const PLOT_ID_SOURCE = '^[a-z0-9-]+/p-[0-9]{4}$';
  const PLOT_ID_RE = new RegExp(PLOT_ID_SOURCE);
  const ROOM_ID_RE = /^[a-z0-9-]{1,32}$/;

  const MAX_JSON = 2 * 1024 * 1024;            // 与 io.apply 的 2MB 硬上限一致
  const MAX_PAYLOAD = 8 * 1024;                // 链接内嵌地块的原始字节上限
  const MAX_LINK = 16 * 1024;                  // 整条链接长度上限
  const DEFAULT_INDENT = 2;
  const MAX_INDENT = 10;

  const CODE = {
    EXPORTED: 'EXPORTED',
    PARSED: 'PARSED',
    IMPORTED: 'IMPORTED',
    LINKED: 'LINKED',
    LINK: 'LINK',
    DECODED: 'DECODED',
    OK: 'OK',
    E_PLOT: 'E_PLOT',
    E_ID: 'E_ID',
    E_SIZE: 'E_SIZE',
    E_TEXT: 'E_TEXT',
    E_JSON: 'E_JSON',
    E_SHAPE: 'E_SHAPE',
    E_ENVELOPE: 'E_ENVELOPE',
    E_LINK: 'E_LINK',
    E_PAYLOAD: 'E_PAYLOAD',
    E_REJECT: 'E_REJECT'
  };

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function normalizeAt(value) {
    if (typeof value !== 'number' || !isFinite(value) || value < 0) return null;
    return Math.floor(value);
  }

  /**
   * 排序键 JSON：对象键按字典序输出，同一份数据不因属性书写顺序不同而分叉。
   * indent > 0 时输出缩进版本（与 JSON.stringify(x, null, n) 同形），默认紧凑。
   */
  function serialize(value, indent) {
    const gap = typeof indent === 'number' && isFinite(indent) && indent > 0
      ? ' '.repeat(Math.min(MAX_INDENT, Math.floor(indent)))
      : '';
    const seen = new Set();

    function pad(depth) { return gap ? gap.repeat(depth) : ''; }

    function walk(v, depth) {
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
          const s = walk(v[i], depth + 1);
          parts.push(s === undefined ? 'null' : s);
        }
        if (!parts.length) out = '[]';
        else if (!gap) out = '[' + parts.join(',') + ']';
        else out = '[\n' + parts.map(function (p) { return pad(depth + 1) + p; }).join(',\n') + '\n' + pad(depth) + ']';
      } else {
        const parts = [];
        const keys = Object.keys(v).sort();
        for (const k of keys) {
          const s = walk(v[k], depth + 1);
          if (s !== undefined) parts.push(JSON.stringify(k) + ':' + (gap ? ' ' : '') + s);
        }
        if (!parts.length) out = '{}';
        else if (!gap) out = '{' + parts.join(',') + '}';
        else out = '{\n' + parts.map(function (p) { return pad(depth + 1) + p; }).join(',\n') + '\n' + pad(depth) + '}';
      }
      seen.delete(v);
      return out;
    }

    const out = walk(value, 0);
    return out === undefined ? 'null' : out;
  }

  function stableStringify(value) {
    return serialize(value, 0);
  }

  function byteLength(text) {
    if (typeof TextEncoder !== 'undefined') return new TextEncoder().encode(text).length;
    if (typeof Buffer !== 'undefined') return Buffer.byteLength(text, 'utf8');
    return unescape(encodeURIComponent(text)).length;
  }

  function clone(value) {
    return JSON.parse(serialize(value, 0));
  }

  /** 编号校验：必须已是契约原样（不 trim），否则文件名与内容会不一致（沿用 M9-1 口径）。 */
  function validateId(id) {
    if (typeof id !== 'string' || !PLOT_ID_RE.test(id)) return { ok: false, code: CODE.E_ID };
    return { ok: true, id: id };
  }

  /** 文件名与 M9-1 同一形状：<domain>__<p-XXXX>.json。 */
  function fileNameOf(input) {
    const id = typeof input === 'string' ? input : (isPlainObject(input) ? input.id : '');
    const v = validateId(id);
    if (!v.ok) return '';
    return v.id.replace('/', '__') + '.json';
  }

  function revisionOf(plot) {
    return Number.isInteger(plot.version) ? plot.version : null;
  }

  /**
   * 导出：text 为可直接粘贴 / 落盘的 JSON。
   * 默认导出纯地块（与 io.apply、store.save 直接对接）；envelope=true 才加分享信封。
   */
  function exportJSON(plot, opts) {
    if (!isPlainObject(plot)) return { ok: false, code: CODE.E_PLOT, id: '' };

    const v = validateId(plot.id);
    if (!v.ok) return { ok: false, code: CODE.E_ID, id: '', field: 'id' };

    const o = opts && typeof opts === 'object' ? opts : {};
    const indent = o.pretty === undefined ? DEFAULT_INDENT : o.pretty;
    const at = normalizeAt(o.now === undefined ? 0 : o.now);

    let doc;
    try {
      const body = clone(plot);
      doc = o.envelope === true
        ? { schema: SCHEMA, version: VERSION, exportedAt: at === null ? 0 : at, plot: body }
        : body;
    } catch (e) {
      return { ok: false, code: CODE.E_PLOT, id: v.id, error: 'cycle' };
    }

    let text;
    try { text = serialize(doc, indent); }
    catch (e) { return { ok: false, code: CODE.E_PLOT, id: v.id, error: 'cycle' }; }

    const bytes = byteLength(text);
    if (bytes > MAX_JSON) return { ok: false, code: CODE.E_SIZE, id: v.id, bytes: bytes };

    return {
      ok: true,
      code: CODE.EXPORTED,
      id: v.id,
      revision: revisionOf(plot),
      bytes: bytes,
      text: text,
      fileName: fileNameOf(v.id),
      envelope: o.envelope === true,
      at: at
    };
  }

  /**
   * 解析：纯地块 JSON 或分享信封都收；只读不写，返回地块副本。
   * 信封 version 只要求是正整数（未来版本仍可读，未知字段原样保留）。
   */
  function parse(text) {
    if (typeof text !== 'string') return { ok: false, code: CODE.E_TEXT };
    const raw = text.trim();
    if (!raw) return { ok: false, code: CODE.E_TEXT };

    const bytes = byteLength(raw);
    if (bytes > MAX_JSON) return { ok: false, code: CODE.E_SIZE, bytes: bytes };

    let doc;
    try { doc = JSON.parse(raw); }
    catch (e) { return { ok: false, code: CODE.E_JSON }; }

    if (!isPlainObject(doc)) return { ok: false, code: CODE.E_SHAPE, field: 'root' };

    let plot = doc;
    let envelope = false;
    let at = null;

    if (doc.schema === SCHEMA) {
      if (!isPlainObject(doc.plot)) {
        return { ok: false, code: CODE.E_ENVELOPE, field: 'plot' };
      }
      if (doc.version !== undefined && (!Number.isInteger(doc.version) || doc.version < 1)) {
        return { ok: false, code: CODE.E_ENVELOPE, field: 'version' };
      }
      plot = doc.plot;
      envelope = true;
      at = normalizeAt(doc.exportedAt);
    }

    if (!isPlainObject(plot)) return { ok: false, code: CODE.E_SHAPE, field: 'plot' };
    if (plot.schema !== undefined && plot.schema !== PLOT_SCHEMA) {
      return { ok: false, code: CODE.E_SHAPE, field: 'schema' };
    }
    // 与 io.apply 同一道形状闸：导入必须带 content 数组
    if (!Array.isArray(plot.content)) return { ok: false, code: CODE.E_SHAPE, field: 'content' };

    const v = validateId(plot.id);
    if (!v.ok) return { ok: false, code: CODE.E_ID, field: 'id' };

    let body;
    try { body = clone(plot); }
    catch (e) { return { ok: false, code: CODE.E_PLOT, id: v.id, error: 'cycle' }; }

    return {
      ok: true,
      code: CODE.PARSED,
      plot: body,
      id: v.id,
      revision: revisionOf(plot),
      bytes: bytes,
      envelope: envelope,
      at: at,
      source: envelope ? 'envelope' : 'plot'
    };
  }

  /**
   * 导入：parse + 可选 apply(plot) 一次性接线。
   * apply 返回假值或抛错 → E_REJECT，不产生部分写入（写入语义由调用方保证）。
   */
  function importJSON(text, opts) {
    const parsed = parse(text);
    if (!parsed.ok) return parsed;

    const o = opts && typeof opts === 'object' ? opts : {};
    if (typeof o.apply !== 'function') {
      return Object.assign({}, parsed, { applied: null });
    }

    let applied;
    try { applied = o.apply(parsed.plot); }
    catch (e) { return Object.assign({}, parsed, { ok: false, code: CODE.E_REJECT, applied: false, error: 'throw' }); }

    if (!applied) {
      return Object.assign({}, parsed, { ok: false, code: CODE.E_REJECT, applied: false });
    }
    return Object.assign({}, parsed, { code: CODE.IMPORTED, applied: true });
  }

  /* ── base64url（无环境依赖：手写 UTF-8 与 base64，Node / 浏览器同源） ── */

  const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';

  function utf8Bytes(text) {
    const out = [];
    for (let i = 0; i < text.length; i++) {
      let c = text.charCodeAt(i);
      if (c >= 0xd800 && c <= 0xdbff && i + 1 < text.length) {
        const d = text.charCodeAt(i + 1);
        if (d >= 0xdc00 && d <= 0xdfff) {
          c = 0x10000 + ((c - 0xd800) << 10) + (d - 0xdc00);
          i++;
        }
      }
      if (c < 0x80) out.push(c);
      else if (c < 0x800) out.push(0xc0 | (c >> 6), 0x80 | (c & 63));
      else if (c < 0x10000) out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
      else out.push(0xf0 | (c >> 18), 0x80 | ((c >> 12) & 63), 0x80 | ((c >> 6) & 63), 0x80 | (c & 63));
    }
    return out;
  }

  function utf8Text(bytes) {
    let out = '';
    let i = 0;
    while (i < bytes.length) {
      const b = bytes[i];
      let c;
      let need;
      if (b < 0x80) { c = b; need = 0; }
      else if ((b & 0xe0) === 0xc0) { c = b & 0x1f; need = 1; }
      else if ((b & 0xf0) === 0xe0) { c = b & 0x0f; need = 2; }
      else if ((b & 0xf8) === 0xf0) { c = b & 0x07; need = 3; }
      else return null;

      if (i + need >= bytes.length) return null;
      for (let k = 1; k <= need; k++) {
        const nb = bytes[i + k];
        if ((nb & 0xc0) !== 0x80) return null;
        c = (c << 6) | (nb & 0x3f);
      }
      if (need === 1 && c < 0x80) return null;
      if (need === 2 && (c < 0x800 || (c >= 0xd800 && c <= 0xdfff))) return null;
      if (need === 3 && (c < 0x10000 || c > 0x10ffff)) return null;

      out += String.fromCodePoint(c);
      i += need + 1;
    }
    return out;
  }

  function b64urlEncode(bytes) {
    let out = '';
    for (let i = 0; i < bytes.length; i += 3) {
      const b0 = bytes[i];
      const b1 = i + 1 < bytes.length ? bytes[i + 1] : -1;
      const b2 = i + 2 < bytes.length ? bytes[i + 2] : -1;
      out += B64[b0 >> 2];
      out += B64[((b0 & 3) << 4) | (b1 < 0 ? 0 : b1 >> 4)];
      if (b1 < 0) break;
      out += B64[((b1 & 15) << 2) | (b2 < 0 ? 0 : b2 >> 6)];
      if (b2 < 0) break;
      out += B64[b2 & 63];
    }
    return out;
  }

  function b64urlBytes(s) {
    const out = [];
    let buf = 0;
    let bits = 0;
    for (let i = 0; i < s.length; i++) {
      const idx = B64.indexOf(s[i]);
      if (idx < 0) return null;
      buf = (buf << 6) | idx;
      bits += 6;
      if (bits >= 8) {
        bits -= 8;
        out.push((buf >> bits) & 0xff);
        buf &= (1 << bits) - 1;
      }
    }
    if (bits >= 6) return null;
    if (bits > 0 && (buf & ((1 << bits) - 1)) !== 0) return null;
    return out;
  }

  /** 链接内嵌的地块负载：只存排序键 JSON 的 base64url，不带时间戳。 */
  function payloadOf(plot) {
    if (!isPlainObject(plot)) return { ok: false, code: CODE.E_PLOT, id: '' };
    const v = validateId(plot.id);
    if (!v.ok) return { ok: false, code: CODE.E_ID, id: '', field: 'id' };

    let text;
    try { text = serialize(plot, 0); }
    catch (e) { return { ok: false, code: CODE.E_PLOT, id: v.id, error: 'cycle' }; }

    const bytes = byteLength(text);
    if (bytes > MAX_PAYLOAD) return { ok: false, code: CODE.E_PAYLOAD, id: v.id, bytes: bytes };

    return {
      ok: true,
      code: CODE.OK,
      id: v.id,
      bytes: bytes,
      text: text,
      b64: b64urlEncode(utf8Bytes(text))
    };
  }

  /** 纯深链：只带编号（[#<room>] 可指向小屋）；编号不合法返回空串。 */
  function shareLink(id, opts) {
    const raw = typeof id === 'string' ? id : (isPlainObject(id) ? id.id : '');
    const v = validateId(raw);
    if (!v.ok) return '';

    const o = opts && typeof opts === 'object' ? opts : {};
    const room = typeof o.room === 'string' && ROOM_ID_RE.test(o.room) ? o.room : '';
    return LINK_SCHEME + v.id + (room ? '#' + room : '');
  }

  /** 带地块的分享链接：flux://plot/<id>#p=<base64url>，超体积返回 E_PAYLOAD。 */
  function encodeLink(plot, opts) {
    const o = opts && typeof opts === 'object' ? opts : {};
    const p = payloadOf(plot);
    if (!p.ok) return p;

    const room = typeof o.room === 'string' && ROOM_ID_RE.test(o.room) ? o.room : '';
    const link = LINK_SCHEME + p.id + (room ? '#' + room + '&' : '#') + 'p=' + p.b64;
    if (link.length > MAX_LINK) {
      return { ok: false, code: CODE.E_PAYLOAD, id: p.id, bytes: p.bytes, length: link.length };
    }

    return {
      ok: true,
      code: CODE.LINKED,
      schema: LINK_SCHEMA,
      id: p.id,
      link: link,
      room: room || null,
      bytes: p.bytes,
      length: link.length,
      payload: true
    };
  }

  /**
   * 链接解析：纯深链返回 LINK（不带地块），带 #p= 返回 DECODED（地块副本）。
   * 链接内编号与负载内编号不一致 → E_ID，防止「换个编号冒充别人地块」。
   */
  function parseLink(text) {
    if (typeof text !== 'string') return { ok: false, code: CODE.E_LINK };
    const raw = text.trim();
    if (!raw) return { ok: false, code: CODE.E_LINK };
    if (raw.length > MAX_LINK) return { ok: false, code: CODE.E_SIZE, length: raw.length };
    if (raw.indexOf(LINK_SCHEME) !== 0) return { ok: false, code: CODE.E_LINK };

    const rest = raw.slice(LINK_SCHEME.length);
    const hash = rest.indexOf('#');
    const addr = hash < 0 ? rest : rest.slice(0, hash);
    const frag = hash < 0 ? '' : rest.slice(hash + 1);

    const v = validateId(addr);
    if (!v.ok) return { ok: false, code: CODE.E_ID, field: 'id' };

    let room = null;
    let payload = '';
    if (frag) {
      const parts = frag.split('&');
      for (let i = 0; i < parts.length; i++) {
        const part = parts[i];
        if (part.indexOf('p=') === 0) payload = part.slice(2);
        else if (part.indexOf('room=') === 0) {
          const r = part.slice(5);
          if (!ROOM_ID_RE.test(r)) return { ok: false, code: CODE.E_ID, field: 'room' };
          room = r;
        } else if (ROOM_ID_RE.test(part)) {
          room = part;
        }
      }
    }

    if (!payload) {
      return {
        ok: true,
        code: CODE.LINK,
        id: v.id,
        room: room,
        payload: false,
        plot: null,
        bytes: 0,
        text: ''
      };
    }

    const bytes = b64urlBytes(payload);
    if (!bytes) return { ok: false, code: CODE.E_PAYLOAD, id: v.id };

    const body = utf8Text(bytes);
    if (!body) return { ok: false, code: CODE.E_PAYLOAD, id: v.id };
    if (byteLength(body) > MAX_PAYLOAD) return { ok: false, code: CODE.E_PAYLOAD, id: v.id };

    const parsed = parse(body);
    if (!parsed.ok) {
      return {
        ok: false,
        code: parsed.code === CODE.E_SIZE ? CODE.E_PAYLOAD : parsed.code,
        id: v.id,
        field: parsed.field
      };
    }
    if (parsed.id !== v.id) return { ok: false, code: CODE.E_ID, id: v.id, field: 'id' };

    return {
      ok: true,
      code: CODE.DECODED,
      id: v.id,
      room: room,
      payload: true,
      plot: parsed.plot,
      bytes: parsed.bytes,
      text: body
    };
  }

  /** 一行摘要（面板 / 日志可直接显示）。 */
  function format(result) {
    if (!isPlainObject(result)) return '';
    if (typeof result.link === 'string' && result.link) {
      return '分享链接 · ' + result.link.length + ' 字符' + (result.payload ? ' · 含地块' : '');
    }
    if (typeof result.bytes === 'number' && isFinite(result.bytes)) {
      const kb = Math.round((result.bytes / 1024) * 10) / 10;
      return '导出 ' + (result.id || '地块') + ' · ' + kb + ' KB';
    }
    return '';
  }

  /** 自检 I101..I104：输入形状 / 地块可导出 / 体积上限 / 链接可解析。 */
  function validate(input) {
    const issues = [];
    function add(code, msg) { issues.push({ code: code, msg: msg }); }

    if (!isPlainObject(input)) {
      add('I101', '自检输入必须是对象');
      return { ok: false, code: 'ISSUES', issues: issues, total: 0 };
    }

    let total = 0;

    if (input.plot !== undefined) {
      total++;
      const r = exportJSON(input.plot, { now: input.now, pretty: 0 });
      if (!r.ok) {
        if (r.code === CODE.E_SIZE) add('I103', '地块导出超过 ' + MAX_JSON + ' 字节');
        else add('I102', '地块无法导出（' + r.code + '）');
      }
    }

    if (input.text !== undefined) {
      total++;
      const r = parse(input.text);
      if (!r.ok) {
        if (r.code === CODE.E_SIZE) add('I103', '文本超过 ' + MAX_JSON + ' 字节');
        else add('I102', '文本无法导入（' + r.code + '）');
      }
    }

    if (input.link !== undefined) {
      total++;
      const r = parseLink(input.link);
      if (!r.ok) {
        if (r.code === CODE.E_SIZE || r.code === CODE.E_PAYLOAD) add('I103', '链接体积超上限');
        else add('I104', '链接无法解析（' + r.code + '）');
      }
    }

    return { ok: issues.length === 0, code: issues.length ? 'ISSUES' : 'OK', issues: issues, total: total };
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    PLOT_SCHEMA: PLOT_SCHEMA,
    LINK_SCHEME: LINK_SCHEME,
    LINK_SCHEMA: LINK_SCHEMA,
    PLOT_ID_SOURCE: PLOT_ID_SOURCE,
    PLOT_ID_RE: PLOT_ID_RE,
    ROOM_ID_RE: ROOM_ID_RE,
    MAX_JSON: MAX_JSON,
    MAX_PAYLOAD: MAX_PAYLOAD,
    MAX_LINK: MAX_LINK,
    DEFAULT_INDENT: DEFAULT_INDENT,
    CODE: CODE,
    stableStringify: stableStringify,
    byteLength: byteLength,
    validateId: validateId,
    fileNameOf: fileNameOf,
    exportJSON: exportJSON,
    parse: parse,
    importJSON: importJSON,
    payloadOf: payloadOf,
    shareLink: shareLink,
    encodeLink: encodeLink,
    parseLink: parseLink,
    format: format,
    validate: validate
  };
});
