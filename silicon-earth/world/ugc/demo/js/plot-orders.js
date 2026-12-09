/* plot-orders.js — M12 订单板（断头路 / 空地自动开单 + 领单 + 赏格）
 *
 * 一块地值不值得共建，由世界瓦片的数据说话：
 *   - 断头路：只有 ≤1 条 road 边，且至少 2 条 wall 边（路走到头的死角）；
 *   - 空地：没有任何体块（blocks 为空）的地块；
 *   - 同一块地只开一单，重复扫描不会重复开单（按 target 去重）；
 *   - 订单号 o-0001 递增，赏格 = 基础赏 + 密度加成（确定性，无随机）。
 *
 * 领单 / 放弃 / 交付都是纯函数：一律返回新对象，输入零改写。
 * 交付必须带当前地块（plot）且编号匹配、content/objects 非空——把「开单 →
 * 领单 → 真去建造 → 交付拿赏」的共创闭环卡在数据层，而不是靠 UI 自觉。
 *
 * 本层不碰 DOM、不读文件；浏览器挂 UGC.plotOrders，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotOrders = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const ORDER_SCHEMA = 'flux.orders/1';

  const KINDS = ['deadend', 'vacant'];
  const KIND_LABEL = { deadend: '断头路', vacant: '空地' };
  const STATUS = ['open', 'claimed', 'done', 'closed'];
  const STATUS_LABEL = { open: '待领', claimed: '在办', done: '已付', closed: '关单' };

  const MAX_ORDERS = 200;             // 订单板容量（与 UI 面板一致）
  const MAX_OPEN_PER_REFRESH = 24;    // 一次重扫最多新开多少单
  const MAX_PLAYER = 24;
  const MAX_TARGET = 40;

  const REWARD_BASE = { deadend: 200, vacant: 120 };
  const REWARD_DENSITY = 40;          // 密度 0..1 → 0..40 赏格加成（按 10 取整）

  const ID_RE = /^o-[0-9]{4,}$/;
  const PLOT_RE = /^[a-z0-9-]+\/p-[0-9]{4}$/;

  const SIDES = ['n', 'e', 's', 'w'];

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isCount(v) {
    return typeof v === 'number' && Number.isInteger(v) && v >= 0;
  }

  function normalizePlayer(v) {
    if (typeof v !== 'string') return '';
    return v.trim().slice(0, MAX_PLAYER);
  }

  function copyOrder(o) {
    return {
      id: o.id,
      kind: o.kind,
      target: o.target,
      reward: o.reward,
      status: o.status,
      createdAt: o.createdAt,
      claimedBy: o.claimedBy,
      claimedAt: o.claimedAt,
      paidAt: o.paidAt
    };
  }

  /** 边数据宽容读取：schema 是 { kind }[]，测试里也允许直接写字符串。 */
  function edgeKindOf(v) {
    if (Array.isArray(v)) {
      if (!v.length) return 'open';
      const first = v[0];
      if (isPlainObject(first) && typeof first.kind === 'string') return first.kind;
      return 'open';
    }
    return typeof v === 'string' ? v : 'open';
  }

  /** 四面边 → { n, e, s, w }（缺省 open）。 */
  function edgesOf(tile) {
    const e = isPlainObject(tile) && isPlainObject(tile.edges) ? tile.edges : {};
    const out = {};
    for (const k of SIDES) out[k] = edgeKindOf(e[k]);
    return out;
  }

  /** 分类：断头路 / 空地 / 都不是。两类都命中时按「断头路」开单。 */
  function classify(tile) {
    if (!isPlainObject(tile)) {
      return {
        ok: false, code: 'E_TILE', vacant: false, deadEnd: false,
        kind: null, reasons: [], roads: 0, walls: 0
      };
    }
    const e = edgesOf(tile);
    let roads = 0;
    let walls = 0;
    for (const k of SIDES) {
      if (e[k] === 'road') roads++;
      else if (e[k] === 'wall') walls++;
    }
    const vacant = !Array.isArray(tile.blocks) || tile.blocks.length === 0;
    const deadEnd = roads <= 1 && walls >= 2;
    const reasons = [];
    if (deadEnd) reasons.push('deadend');
    if (vacant) reasons.push('vacant');
    const kind = deadEnd ? 'deadend' : vacant ? 'vacant' : null;
    return {
      ok: true,
      code: kind ? 'CANDIDATE' : 'NONE',
      vacant: vacant,
      deadEnd: deadEnd,
      kind: kind,
      reasons: reasons,
      roads: roads,
      walls: walls
    };
  }

  /** 赏格：基础赏 + 密度加成（0..40，按 10 取整），确定性可复现。 */
  function rewardOf(kind, tile) {
    const base = REWARD_BASE[kind] || 0;
    if (!base) return 0;
    const raw = isPlainObject(tile) && typeof tile.density === 'number' && isFinite(tile.density)
      ? tile.density : 0;
    const density = Math.max(0, Math.min(1, raw));
    return base + Math.round(density * REWARD_DENSITY / 10) * 10;
  }

  function titleOf(order) {
    if (!isPlainObject(order)) return '';
    return (KIND_LABEL[order.kind] || '订单') + ' · ' + (order.target || '');
  }

  /**
   * 扫描世界：provider(i, j) → 瓦片；返回候选（按 id 稳定排序，可指定 center 就近优先）。
   * 返回 { ok, code, grid, total, candidates }，total 是全部候选数（未截断）。
   */
  function scan(provider, opts) {
    const o = isPlainObject(opts) ? opts : {};
    if (typeof provider !== 'function') {
      return { ok: false, code: 'E_PROVIDER', grid: 0, total: 0, candidates: [] };
    }
    const grid = isCount(o.grid) && o.grid > 0 ? o.grid : 32;
    const limit = isCount(o.limit) && o.limit > 0 ? o.limit : MAX_ORDERS;
    const city = typeof o.city === 'string' && o.city ? o.city : 'city-01';
    const center = isPlainObject(o.center) && isFinite(o.center.i) && isFinite(o.center.j)
      ? { i: Math.floor(o.center.i), j: Math.floor(o.center.j) }
      : null;
    const all = [];
    const seen = new Set();

    for (let j = 0; j < grid; j++) {
      for (let i = 0; i < grid; i++) {
        let tile = null;
        try { tile = provider(i, j); } catch (e) { tile = null; }
        if (!isPlainObject(tile)) continue;
        const c = classify(tile);
        if (!c.kind) continue;

        let id = typeof tile.id === 'string' ? tile.id.trim() : '';
        if (!PLOT_RE.test(id)) {
          id = city + '/p-' + String(j * grid + i + 1).padStart(4, '0');
        }
        if (id.length > MAX_TARGET || !PLOT_RE.test(id) || seen.has(id)) continue;
        seen.add(id);
        all.push({
          id: id,
          i: i,
          j: j,
          kind: c.kind,
          reasons: c.reasons.slice(),
          reward: rewardOf(c.kind, tile),
          roads: c.roads,
          walls: c.walls
        });
      }
    }

    all.sort(function (a, b) {
      if (center) {
        const da = Math.abs(a.i - center.i) + Math.abs(a.j - center.j);
        const db = Math.abs(b.i - center.i) + Math.abs(b.j - center.j);
        if (da !== db) return da - db;
      }
      return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
    });

    return {
      ok: true,
      code: 'SCANNED',
      grid: grid,
      total: all.length,
      candidates: all.slice(0, limit)
    };
  }

  function maxSeq(orders) {
    let max = 0;
    for (const o of orders) {
      if (!o || typeof o.id !== 'string') continue;
      const m = /^o-([0-9]+)$/.exec(o.id);
      if (m) max = Math.max(max, Number(m[1]));
    }
    return max;
  }

  /** 订单规范化（读侧宽容）：坏单丢弃，claimed/done 必须有认领人。 */
  function normalizeOrder(raw) {
    if (!isPlainObject(raw)) return null;
    const id = typeof raw.id === 'string' ? raw.id.trim() : '';
    const target = typeof raw.target === 'string' ? raw.target.trim() : '';
    const kind = KINDS.indexOf(raw.kind) >= 0 ? raw.kind : '';
    if (!ID_RE.test(id) || !PLOT_RE.test(target) || !kind) return null;
    const reward = isCount(raw.reward) && raw.reward > 0 ? raw.reward : rewardOf(kind, null);
    let status = STATUS.indexOf(raw.status) >= 0 ? raw.status : 'open';
    const claimedBy = normalizePlayer(raw.claimedBy);
    if ((status === 'claimed' || status === 'done') && !claimedBy) status = 'open';
    return {
      id: id,
      kind: kind,
      target: target,
      reward: reward,
      status: status,
      createdAt: isCount(raw.createdAt) ? raw.createdAt : 0,
      claimedBy: claimedBy || null,
      claimedAt: isCount(raw.claimedAt) ? raw.claimedAt : 0,
      paidAt: isCount(raw.paidAt) ? raw.paidAt : 0
    };
  }

  function normalizeOrders(raw) {
    const out = [];
    const seen = new Set();
    if (!Array.isArray(raw)) return out;
    for (const r of raw) {
      const o = normalizeOrder(r);
      if (!o || seen.has(o.id)) continue;
      seen.add(o.id);
      out.push(o);
      if (out.length >= MAX_ORDERS) break;
    }
    return out;
  }

  /**
   * 自动开单：候选 → 订单。已有订单按 target 去重；订单号从现有最大号 +1。
   * opts = { existing?, now?, maxOpen? }。
   */
  function openOrders(input, opts) {
    const o = isPlainObject(opts) ? opts : {};
    const list = Array.isArray(input)
      ? input
      : isPlainObject(input) && Array.isArray(input.candidates) ? input.candidates : null;
    const existing = normalizeOrders(o.existing);
    if (!list) return { ok: false, code: 'E_CANDIDATES', opened: [], orders: existing };

    const targets = new Set(existing.map(function (x) { return x.target; }));
    const maxOpen = isCount(o.maxOpen) && o.maxOpen > 0 ? o.maxOpen : MAX_ORDERS;
    const now = isCount(o.now) ? o.now : 0;
    const orders = existing.slice();
    const opened = [];
    let seq = maxSeq(existing);

    for (const c of list) {
      if (orders.length >= MAX_ORDERS || opened.length >= maxOpen) break;
      if (!isPlainObject(c) || KINDS.indexOf(c.kind) < 0) continue;
      const target = typeof c.id === 'string' ? c.id.trim() : '';
      if (!PLOT_RE.test(target) || targets.has(target)) continue;

      seq += 1;
      const order = {
        id: 'o-' + String(seq).padStart(4, '0'),
        kind: c.kind,
        target: target,
        reward: isCount(c.reward) && c.reward > 0 ? c.reward : rewardOf(c.kind, null),
        status: 'open',
        createdAt: now,
        claimedBy: null,
        claimedAt: 0,
        paidAt: 0
      };
      targets.add(target);
      orders.push(order);
      opened.push(copyOrder(order));
    }

    return {
      ok: true,
      code: opened.length ? 'OPENED' : 'NOTHING',
      opened: opened,
      orders: orders,
      skipped: list.length - opened.length
    };
  }

  /** 领单：open → claimed；同人重领 HELD，他人已领 TAKEN，已结案 CLOSED。 */
  function claim(order, player, opts) {
    const who = normalizePlayer(player);
    if (!who) return { ok: false, code: 'E_PLAYER' };
    const o = normalizeOrder(order);
    if (!o) return { ok: false, code: 'E_ORDER' };
    if (o.status === 'claimed') {
      if (o.claimedBy === who) return { ok: true, code: 'HELD', order: copyOrder(o) };
      return { ok: false, code: 'TAKEN', order: copyOrder(o) };
    }
    if (o.status !== 'open') return { ok: false, code: 'CLOSED', order: copyOrder(o) };
    const now = isPlainObject(opts) && isCount(opts.now) ? opts.now : 0;
    const next = Object.assign({}, o, { status: 'claimed', claimedBy: who, claimedAt: now });
    return { ok: true, code: 'CLAIMED', order: next };
  }

  /** 放弃：只有认领人能退回 open，赏格与开单时间不动。 */
  function release(order, player) {
    const who = normalizePlayer(player);
    if (!who) return { ok: false, code: 'E_PLAYER' };
    const o = normalizeOrder(order);
    if (!o) return { ok: false, code: 'E_ORDER' };
    if (o.status !== 'claimed') return { ok: false, code: 'E_STATE', order: copyOrder(o) };
    if (o.claimedBy !== who) return { ok: false, code: 'E_OWNER', order: copyOrder(o) };
    const next = Object.assign({}, o, { status: 'open', claimedBy: null, claimedAt: 0 });
    return { ok: true, code: 'RELEASED', order: next };
  }

  /**
   * 交付：必须是认领人，且带当前地块证明（plot）——编号对得上、content/objects 非空。
   * 通过后 status=done、paidAt 落账，赏格随结果返回。
   */
  function deliver(order, proof, opts) {
    const o = normalizeOrder(order);
    if (!o) return { ok: false, code: 'E_ORDER' };
    const p = isPlainObject(proof) ? proof : {};
    const oo = isPlainObject(opts) ? opts : {};
    const rawBy = p.by !== undefined ? p.by : p.author !== undefined ? p.author : oo.by;
    const who = normalizePlayer(rawBy);
    if (!who) return { ok: false, code: 'E_PLAYER', order: copyOrder(o) };
    if (o.status === 'open') return { ok: false, code: 'E_CLAIM', order: copyOrder(o) };
    if (o.status !== 'claimed') return { ok: false, code: 'E_STATE', order: copyOrder(o) };
    if (o.claimedBy !== who) return { ok: false, code: 'E_OWNER', order: copyOrder(o) };

    const plot = p.plot;
    if (!isPlainObject(plot)) return { ok: false, code: 'E_PROOF', order: copyOrder(o) };
    const pid = typeof plot.id === 'string' ? plot.id.trim() : '';
    if (pid !== o.target) {
      return { ok: false, code: 'E_TARGET', order: copyOrder(o), target: o.target, got: pid };
    }
    const content = Array.isArray(plot.content) ? plot.content
      : Array.isArray(plot.objects) ? plot.objects : null;
    if (!content || !content.length) return { ok: false, code: 'E_EMPTY', order: copyOrder(o) };

    const at = isCount(p.at) ? p.at : isCount(oo.now) ? oo.now : 0;
    const next = Object.assign({}, o, { status: 'done', paidAt: at });
    return { ok: true, code: 'PAID', order: next, reward: next.reward };
  }

  /** 列表：按 status / kind / player / target 过滤，按订单号升序。 */
  function list(orders, opts) {
    const o = isPlainObject(opts) ? opts : {};
    const all = normalizeOrders(orders);
    const want = Array.isArray(o.status)
      ? o.status.filter(function (s) { return STATUS.indexOf(s) >= 0; })
      : STATUS.indexOf(o.status) >= 0 ? [o.status] : null;
    const kind = KINDS.indexOf(o.kind) >= 0 ? o.kind : null;
    const player = normalizePlayer(o.player);
    const target = typeof o.target === 'string' ? o.target.trim() : '';

    const rows = all.filter(function (x) {
      if (want && want.indexOf(x.status) < 0) return false;
      if (kind && x.kind !== kind) return false;
      if (player && x.claimedBy !== player) return false;
      if (target && x.target !== target) return false;
      return true;
    });
    rows.sort(function (a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; });
    const limit = isCount(o.limit) && o.limit > 0 ? o.limit : rows.length;
    return rows.slice(0, limit).map(copyOrder);
  }

  function stats(orders) {
    const all = normalizeOrders(orders);
    const s = {
      total: all.length,
      open: 0,
      claimed: 0,
      done: 0,
      closed: 0,
      byKind: { deadend: 0, vacant: 0 },
      rewards: { open: 0, claimed: 0, paid: 0 }
    };
    for (const o of all) {
      s[o.status] = (s[o.status] || 0) + 1;
      s.byKind[o.kind] = (s.byKind[o.kind] || 0) + 1;
      if (o.status === 'open') s.rewards.open += o.reward;
      else if (o.status === 'claimed') s.rewards.claimed += o.reward;
      else if (o.status === 'done') s.rewards.paid += o.reward;
    }
    return s;
  }

  function format(order) {
    const o = normalizeOrder(order);
    if (!o) return '';
    return (KIND_LABEL[o.kind] || '订单') + ' ' + o.target
      + ' · 赏 ' + o.reward + ' · ' + (STATUS_LABEL[o.status] || o.status)
      + (o.claimedBy ? ' @' + o.claimedBy : '');
  }

  /** 自检 O101..O107；没有订单不算错。 */
  function validate(order) {
    const issues = [];
    if (!isPlainObject(order)) {
      issues.push({ code: 'O100', level: 'error', msg: '订单必须是对象' });
      return { ok: false, issues: issues };
    }
    const id = typeof order.id === 'string' ? order.id.trim() : '';
    if (!ID_RE.test(id)) issues.push({ code: 'O101', level: 'error', msg: '订单号应形如 o-0001' });
    if (KINDS.indexOf(order.kind) < 0) issues.push({ code: 'O102', level: 'error', msg: '订单类型必须是 deadend / vacant' });
    const target = typeof order.target === 'string' ? order.target.trim() : '';
    if (!PLOT_RE.test(target)) issues.push({ code: 'O103', level: 'error', msg: '目标地块编号不合法' });
    if (!isCount(order.reward) || order.reward <= 0) issues.push({ code: 'O104', level: 'error', msg: '赏格必须是正整数' });
    if (STATUS.indexOf(order.status) < 0) issues.push({ code: 'O105', level: 'error', msg: '订单状态不合法' });
    if ((order.status === 'claimed' || order.status === 'done') && !normalizePlayer(order.claimedBy))
      issues.push({ code: 'O106', level: 'error', msg: '在办 / 已付订单必须有认领人' });
    if (order.status === 'done' && !isCount(order.paidAt))
      issues.push({ code: 'O107', level: 'error', msg: '已付订单必须记录 paidAt' });
    return { ok: !issues.some(function (x) { return x.level === 'error'; }), issues: issues };
  }

  /**
   * 订单板服务：把 provider + 订单表收口。所有写操作返回新表快照，调用方不碰内部数组。
   * opts = { provider?, orders?, now? }。
   */
  function createBoard(opts) {
    const o = isPlainObject(opts) ? opts : {};
    let provider = typeof o.provider === 'function' ? o.provider : null;
    let orders = normalizeOrders(o.orders);
    const baseNow = isCount(o.now) ? o.now : 0;

    function snap() { return orders.map(copyOrder); }
    function find(id) {
      const key = typeof id === 'string' ? id.trim() : '';
      for (const x of orders) if (x.id === key) return x;
      return null;
    }
    function put(next) {
      orders = orders.map(function (x) { return x.id === next.id ? next : x; });
      return next;
    }

    const board = {};
    board.version = VERSION;
    board.schema = ORDER_SCHEMA;
    board.setProvider = function (fn) {
      provider = typeof fn === 'function' ? fn : null;
      return !!provider;
    };
    board.scan = function (opts2) { return scan(provider, opts2); };

    // 重扫世界并补开新单；已有目标的单不再开
    board.refresh = function (opts2) {
      const oo = isPlainObject(opts2) ? opts2 : {};
      if (!provider) return { ok: false, code: 'E_PROVIDER', opened: [], orders: snap() };
      const r = scan(provider, oo);
      if (!r.ok) return { ok: false, code: r.code, opened: [], orders: snap() };
      const op = openOrders(r.candidates, {
        existing: orders,
        now: isCount(oo.now) ? oo.now : baseNow,
        maxOpen: isCount(oo.maxOpen) ? oo.maxOpen : MAX_OPEN_PER_REFRESH
      });
      orders = op.orders;
      return {
        ok: true,
        code: op.code,
        opened: op.opened,
        orders: snap(),
        scanned: r.total
      };
    };

    board.claim = function (id, player, opts2) {
      const cur = find(id);
      if (!cur) return { ok: false, code: 'E_ORDER' };
      const r = claim(cur, player, opts2);
      if (!r.ok) return r;
      put(r.order);
      return { ok: true, code: r.code, order: copyOrder(r.order), orders: snap() };
    };

    // 领第一单待领订单（按订单号），没有就 E_EMPTY
    board.claimNext = function (player, opts2) {
      const open = list(orders, { status: 'open', limit: 1 });
      if (!open.length) return { ok: false, code: 'E_EMPTY', orders: snap() };
      return board.claim(open[0].id, player, opts2);
    };

    board.release = function (id, player) {
      const cur = find(id);
      if (!cur) return { ok: false, code: 'E_ORDER' };
      const r = release(cur, player);
      if (!r.ok) return r;
      put(r.order);
      return { ok: true, code: r.code, order: copyOrder(r.order), orders: snap() };
    };

    board.deliver = function (id, proof, opts2) {
      const cur = find(id);
      if (!cur) return { ok: false, code: 'E_ORDER' };
      const r = deliver(cur, proof, opts2);
      if (!r.ok) return r;
      put(r.order);
      return {
        ok: true,
        code: r.code,
        order: copyOrder(r.order),
        reward: r.reward,
        orders: snap()
      };
    };

    board.list = function (opts2) { return list(orders, opts2); };
    board.stats = function () { return stats(orders); };
    board.get = function (id) { const cur = find(id); return cur ? copyOrder(cur) : null; };
    board.dump = function () { return snap(); };
    board.load = function (raw) {
      orders = normalizeOrders(raw);
      return { ok: true, code: 'LOADED', count: orders.length, orders: snap() };
    };
    board.size = function () { return orders.length; };

    return board;
  }

  return {
    VERSION: VERSION,
    ORDER_SCHEMA: ORDER_SCHEMA,
    KINDS: KINDS,
    KIND_LABEL: KIND_LABEL,
    STATUS: STATUS,
    STATUS_LABEL: STATUS_LABEL,
    MAX_ORDERS: MAX_ORDERS,
    MAX_OPEN_PER_REFRESH: MAX_OPEN_PER_REFRESH,
    MAX_PLAYER: MAX_PLAYER,
    REWARD_BASE: REWARD_BASE,
    ID_RE: ID_RE,
    PLOT_RE: PLOT_RE,
    edgesOf: edgesOf,
    classify: classify,
    rewardOf: rewardOf,
    titleOf: titleOf,
    scan: scan,
    openOrders: openOrders,
    normalizeOrder: normalizeOrder,
    normalizeOrders: normalizeOrders,
    claim: claim,
    release: release,
    deliver: deliver,
    list: list,
    stats: stats,
    format: format,
    validate: validate,
    createBoard: createBoard
  };
});
