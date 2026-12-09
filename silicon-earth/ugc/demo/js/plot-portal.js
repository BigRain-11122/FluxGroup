/* plot-portal.js — M8-2 门 / 传送门（纯数据；浏览器 / Node 同源）
 *
 * 门是地块之间、地块与世界之间的入口。两种写法：
 *   - 地块地址：<domain>/p-XXXX         （他地入口，落在目标地块）
 *   - 地块地址：<domain>/p-XXXX#<room>  （他地小屋，落到具体房间）
 *   - 世界 URI：scheme://...            （世界入口，交给 M10 分发协商）
 *
 * 普通门（kind=door）仍遵守 M4 契约：出门回到所属地块的当前房间（C119）；
 * 传送门（kind=portal）可以指向他地或世界，但不能指向当前房间自身（C124）。
 *
 * 本模块不碰 DOM、不读文件；渲染层消费 entries / plotEntries / drawEntries 的返回值。
 * 与 rules/constraints.mjs 的 C116 / C119 / C124 / C125 同口径，测试锁死两边一致：
 * 世界 URI 只允许 SAFE_SCHEMES（防 javascript:/data: 注入），路径能还原出本屋也算自环。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotPortal = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const MAX_TO = 200;
  const ROOM_M = 8;
  const DOOR_CLEAR = 0.75;
  const DOOR_DEPTH = 1;
  const DOOR_KINDS = ['door', 'portal'];
  const MAX_ROOM_DOORS = 8;
  const SAFE_SCHEMES = ['flux', 'ugc', 'world', 'ipfs', 'ipns', 'ar', 'https', 'http'];

  // 与 plot.schema.json 的 id / rooms[*].doors[*].to 形状一致
  const PLOT_RE = /^([a-z0-9-]+)\/(p-[0-9]{4})(?:#([a-z0-9-]{1,24}))?$/;
  const WORLD_RE = /^([a-z][a-z0-9+.-]*):\/\/(\S+)$/i;

  function text(v) {
    return typeof v === 'string' ? v.trim() : '';
  }

  function isObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  /** 解析一个门地址。返回 { ok, kind: 'plot'|'world'|'invalid', ... }。 */
  function parse(target) {
    const raw = text(target);
    if (!raw) return { ok: false, kind: 'invalid', raw: raw, reason: 'empty' };
    if (raw.length > MAX_TO) return { ok: false, kind: 'invalid', raw: raw, reason: 'too-long' };
    const m = raw.match(PLOT_RE);
    if (m) {
      return {
        ok: true,
        kind: 'plot',
        raw: raw,
        plotId: m[1] + '/' + m[2],
        roomId: m[3] || null
      };
    }
    const w = raw.match(WORLD_RE);
    if (w) {
      const scheme = w[1].toLowerCase();
      const rest = w[2];
      // 路径里若能还原出地块/房间，就用于自环判定（不要求 URI 一定带地块）
      const pm = rest.match(/([a-z0-9-]+\/p-[0-9]{4})(?:\/([a-z0-9-]{1,24}))?/);
      let roomId = pm ? (pm[2] || null) : null;
      const hm = rest.match(/#([a-z0-9-]{1,24})$/);
      if (hm) roomId = hm[1];
      return {
        ok: true,
        kind: 'world',
        raw: raw,
        scheme: scheme,
        world: rest,
        host: rest.split(/[/?#]/)[0],
        plotId: pm ? pm[1] : null,
        roomId: roomId,
        safe: SAFE_SCHEMES.indexOf(scheme) >= 0,
        uri: raw
      };
    }
    return { ok: false, kind: 'invalid', raw: raw, reason: 'format' };
  }

  /** 目标与当前地块的关系：invalid / world / self / other。 */
  function relation(target, ownerPlotId) {
    const t = typeof target === 'string' || target == null ? parse(target) : target;
    if (!t || !t.ok) return 'invalid';
    if (t.kind === 'world') {
      return t.roomId && t.plotId === text(ownerPlotId) ? 'self' : 'world';
    }
    return t.plotId === text(ownerPlotId) ? 'self' : 'other';
  }

  function doorKind(d) {
    return d && d.kind === 'portal' ? 'portal' : 'door';
  }

  /** 门的行为分类：door / portal-world / portal-plot / portal-self / invalid。 */
  function classify(d, ownerPlotId) {
    if (!isObject(d)) return 'invalid';
    const t = parse(d.to);
    if (!t.ok) return 'invalid';
    if (doorKind(d) === 'portal') {
      const rel = relation(t, ownerPlotId);
      if (rel === 'world') return 'portal-world';
      if (rel === 'other') return 'portal-plot';
      return 'portal-self';
    }
    return 'door';
  }

  /** 展示文案：世界 / 他地 / 本域 / 地址非法。 */
  function label(target, ownerPlotId) {
    const t = typeof target === 'string' || target == null ? parse(target) : target;
    if (!t || !t.ok) return '地址非法';
    if (t.kind === 'world') return '世界 · ' + t.scheme + '://' + t.world;
    const short = t.plotId.replace(/^[a-z0-9-]+\//, '') + (t.roomId ? '#' + t.roomId : '');
    return relation(t, ownerPlotId) === 'self' ? '本域 · ' + short : '他地 · ' + short;
  }

  /** 渲染配色：世界紫 / 他地蓝 / 本域黄 / 普通门青 / 非法红。 */
  function tone(d, ownerPlotId) {
    const c = classify(d, ownerPlotId);
    if (c === 'invalid') return { color: '#ef6f76', fill: 'rgba(239,111,118,.16)', label: '地址非法' };
    if (c === 'portal-world') return { color: '#b48cff', fill: 'rgba(180,140,255,.18)', label: '世界' };
    if (c === 'portal-plot') return { color: '#7fd8ff', fill: 'rgba(127,216,255,.16)', label: '他地' };
    if (c === 'portal-self') return { color: '#efcf3f', fill: 'rgba(239,207,63,.16)', label: '本域' };
    return { color: '#4fe3dc', fill: 'rgba(79,227,220,.16)', label: '回地块' };
  }

  /** 门贴在哪面墙：按到四边的距离取最近的一边（与 core.roomDoorSide 同口径）。 */
  function side(room, d) {
    if (!isObject(room) || !isObject(d) || !Array.isArray(d.pos)) return null;
    const w = (room.size && room.size.w) || ROOM_M;
    const h = (room.size && room.size.h) || ROOM_M;
    const x = Number.isFinite(d.pos[0]) ? d.pos[0] : 0;
    const z = Number.isFinite(d.pos[2]) ? d.pos[2] : 0;
    const dists = [['w', x], ['e', w - x], ['n', z], ['s', h - z]];
    dists.sort(function (a, b) { return a[1] - b[1]; });
    return dists[0][0];
  }

  /** 单个门的校验。opts = { plotId, roomId, path }。 */
  function validateDoor(door, opts) {
    const o = opts || {};
    const owner = text(o.plotId);
    const rid = text(o.roomId);
    const at = text(o.path) || 'doors';
    const out = [];

    if (!isObject(door)) {
      out.push({ code: 'C116', level: 'error', msg: '门必须是对象', path: at });
      return out;
    }
    if (door.kind !== undefined && DOOR_KINDS.indexOf(door.kind) < 0) {
      out.push({ code: 'C116', level: 'error', msg: `门 kind 非法：${String(door.kind)}`, path: at + '.kind' });
    }
    if (door.id !== undefined && (typeof door.id !== 'string' || !door.id.trim())) {
      out.push({ code: 'C116', level: 'error', msg: '门 id 不能为空', path: at + '.id' });
    }

    const t = parse(door.to);
    if (!t.ok) {
      out.push({ code: 'C116', level: 'error', msg: `门地址非法：${String(door.to)}`, path: at + '.to' });
    } else if (doorKind(door) === 'portal') {
      // 地块地址与世界 URI 都算：URI 路径能还原出本房间同样是自环
      if (t.plotId === owner && t.roomId === rid) {
        out.push({ code: 'C124', level: 'error', msg: `传送门指向自身：${t.raw}`, path: at + '.to' });
      }
      if (t.kind === 'world' && t.safe === false) {
        out.push({
          code: 'C125',
          level: 'error',
          msg: `传送门协议不在白名单：${t.scheme}://（仅 ${SAFE_SCHEMES.join('/')}）`,
          path: at + '.to'
        });
      }
    } else if (t.kind !== 'plot' || !t.roomId || t.plotId !== owner || t.roomId !== rid) {
      out.push({
        code: 'C119',
        level: 'error',
        msg: `房间门应返回所属地块 ${owner || '(缺 id)'}#${rid || '(缺房间)'}（当前 ${t.raw}）`,
        path: at + '.to'
      });
    }

    if (door.pos !== undefined && (!Array.isArray(door.pos) || door.pos.length !== 3 || !door.pos.every(Number.isFinite))) {
      out.push({ code: 'C116', level: 'error', msg: '门 pos 必须是三个有限数', path: at + '.pos' });
    }
    return out;
  }

  /** 单房间校验：门地址、重复 id、贴墙提醒。 */
  function validateRoom(plot, rid, opts) {
    const out = [];
    const room = plot && plot.rooms && plot.rooms[rid];
    if (!room) return out;
    const owner = text(plot.id || (opts && opts.plotId));
    const ids = new Set();
    (room.doors || []).forEach(function (d, i) {
      const at = 'rooms.' + rid + '.doors[' + i + ']';
      out.push.apply(out, validateDoor(d, { plotId: owner, roomId: rid, path: at }));
      if (isObject(d) && typeof d.id === 'string' && d.id) {
        const key = rid + '/' + d.id;
        if (ids.has(key)) out.push({ code: 'C116', level: 'error', msg: `房间 ${rid} 门 id 重复：${d.id}`, path: at + '.id' });
        ids.add(key);
      }
      if (isObject(d) && Array.isArray(d.pos) && d.pos.length === 3 && d.pos.every(Number.isFinite)) {
        const w = (room.size && room.size.w) || ROOM_M;
        const h = (room.size && room.size.h) || ROOM_M;
        const x = d.pos[0], z = d.pos[2];
        const nearWall = x <= 0.5 || x >= w - 0.5 || z <= 0.5 || z >= h - 0.5;
        if (!nearWall) out.push({ code: 'C116', level: 'warn', msg: `房间 ${rid} 门 ${d.id || i} 未贴墙`, path: at + '.pos' });
      }
    });
    return out;
  }

  /** 整块地校验（所有房间）。 */
  function validatePlot(plot) {
    const out = [];
    if (!isObject(plot) || !isObject(plot.rooms)) return out;
    for (const rid of Object.keys(plot.rooms)) out.push.apply(out, validateRoom(plot, rid));
    return out;
  }

  /** 单扇门的入口渲染描述（不依赖 DOM / canvas）。 */
  function entry(plot, rid, door, i) {
    const rooms = plot && plot.rooms ? plot.rooms : {};
    const room = rooms[rid] || {};
    const t = parse(door && door.to);
    return {
      id: (door && door.id) || 'd' + ((i || 0) + 1),
      index: i || 0,
      kind: doorKind(door),
      side: side(room, door),
      x: door && Array.isArray(door.pos) ? door.pos[0] : 0,
      z: door && Array.isArray(door.pos) ? door.pos[2] : 0,
      target: t,
      label: label(t, plot && plot.id),
      tone: tone(door, plot && plot.id),
      ok: !!(t && t.ok)
    };
  }

  /** 一个房间的全部入口（按数据顺序）。 */
  function entries(plot, rid) {
    const room = plot && plot.rooms ? plot.rooms[rid] : null;
    if (!room || !Array.isArray(room.doors)) return [];
    return room.doors.map(function (d, i) { return entry(plot, rid, d, i); });
  }

  /** 全地块入口统计。 */
  function summary(plot) {
    const out = { doors: 0, portals: 0, world: 0, plots: 0, self: 0, invalid: 0 };
    const rooms = plot && plot.rooms ? plot.rooms : {};
    for (const rid of Object.keys(rooms)) {
      for (const d of (rooms[rid] && rooms[rid].doors) || []) {
        const c = classify(d, plot && plot.id);
        out.doors++;
        if (doorKind(d) === 'portal') out.portals++;
        if (c === 'portal-world') out.world++;
        else if (c === 'portal-plot') out.plots++;
        else if (c === 'portal-self') out.self++;
        else if (c === 'invalid') out.invalid++;
      }
    }
    return out;
  }

  /** 地块级入口：把房间门锚到建筑外墙上（世界坐标，米），供地块视图 / 世界视图画入口。 */
  function plotEntries(plot) {
    const out = [];
    const rooms = plot && plot.rooms ? plot.rooms : {};
    const content = plot && Array.isArray(plot.content) ? plot.content : [];
    content.forEach(function (c) {
      if (!isObject(c) || !c.room || !rooms[c.room]) return;
      const room = rooms[c.room];
      const tiles = Array.isArray(c.tiles) && c.tiles.length === 2 ? c.tiles : [2, 2];
      const bw = Math.max(1, Number(tiles[0]) || 2) * 2;
      const bd = Math.max(1, Number(tiles[1]) || 2) * 2;
      const pos = Array.isArray(c.pos) ? c.pos : [1, 0, 1];
      const x0 = (Number(pos[0]) || 1) - 1;
      const z0 = (Number(pos[2]) || 1) - 1;
      const rw = (room.size && room.size.w) || ROOM_M;
      const rh = (room.size && room.size.h) || ROOM_M;
      (room.doors || []).forEach(function (d, i) {
        if (!isObject(d) || !Array.isArray(d.pos)) return;
        const sd = side(room, d);
        const fx = Math.min(1, Math.max(0, (Number(d.pos[0]) || 0) / rw));
        const fz = Math.min(1, Math.max(0, (Number(d.pos[2]) || 0) / rh));
        let x, z;
        if (sd === 'w') { x = x0; z = z0 + fz * bd; }
        else if (sd === 'e') { x = x0 + bw; z = z0 + fz * bd; }
        else if (sd === 'n') { x = x0 + fx * bw; z = z0; }
        else { x = x0 + fx * bw; z = z0 + bd; }
        const e = entry(plot, c.room, d, i);
        out.push({
          id: c.room + '/' + e.id, roomId: c.room, doorId: e.id, index: i,
          kind: e.kind, side: sd, x: x, z: z, pos: [x, 0, z],
          target: e.target, label: e.label, tone: e.tone, ok: e.ok
        });
      });
    });
    return out;
  }

  /** 用注入的 project(x,z)->{x,y} 画入口标记；返回画出的个数（Node 侧可用假 ctx 断言）。 */
  function drawEntries(ctx, list, project, opts) {
    if (!ctx || typeof project !== 'function') return 0;
    const o = opts || {};
    const r = Number(o.radius) > 0 ? Number(o.radius) : 4;
    const maxLabels = o.labels === false ? 0 : (o.maxLabels == null ? Infinity : o.maxLabels);
    let drawn = 0;
    for (const e of list || []) {
      const p = project(e.x, e.z);
      if (!p || !Number.isFinite(p.x) || !Number.isFinite(p.y)) continue;
      const color = e.tone && e.tone.color ? e.tone.color : '#4fe3dc';
      ctx.beginPath();
      ctx.moveTo(p.x, p.y - r);
      ctx.lineTo(p.x + r, p.y);
      ctx.lineTo(p.x, p.y + r);
      ctx.lineTo(p.x - r, p.y);
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
      ctx.strokeStyle = 'rgba(0,0,0,.55)';
      ctx.lineWidth = 1;
      ctx.stroke();
      if (e.kind === 'portal') {
        ctx.beginPath();
        ctx.arc(p.x, p.y, Math.max(1.4, r * 0.38), 0, Math.PI * 2);
        ctx.fillStyle = '#0d1218';
        ctx.fill();
      }
      if (drawn < maxLabels && e.label && typeof ctx.fillText === 'function') {
        ctx.font = o.font || '10px "Segoe UI","Microsoft YaHei",sans-serif';
        ctx.fillStyle = color;
        ctx.fillText('→ ' + e.label, p.x + r + 2, p.y - 2);
      }
      drawn++;
    }
    return drawn;
  }

  return {
    MAX_TO: MAX_TO,
    ROOM_M: ROOM_M,
    DOOR_CLEAR: DOOR_CLEAR,
    DOOR_DEPTH: DOOR_DEPTH,
    DOOR_KINDS: DOOR_KINDS,
    MAX_ROOM_DOORS: MAX_ROOM_DOORS,
    SAFE_SCHEMES: SAFE_SCHEMES,
    parse: parse,
    relation: relation,
    classify: classify,
    label: label,
    tone: tone,
    side: side,
    validateDoor: validateDoor,
    validateRoom: validateRoom,
    validatePlot: validatePlot,
    entry: entry,
    entries: entries,
    plotEntries: plotEntries,
    drawEntries: drawEntries,
    summary: summary
  };
});
