/* plot-order-board.js — M16 订单板 UI（缺口列表 + 筛选 + 一键领单 + 赏格汇总）
 *
 * M12 已经有订单数据与状态机，本层补的是「怎么看、怎么一键领」：
 *   - 缺口列表：从订单表归一出可读行（类型 / 目标 / 赏格 / 状态 / 认领人 / 主动作）；
 *   - 筛选：状态（含「我的」）/ 类型 / 赏格区间 / 关键词，四种排序 + 分页；
 *   - 赏格汇总：按状态分开算（待领 / 在办 / 已付），未结算的不算已付；
 *   - 一键领单：只在「待领」里按当前排序取第一张，转发 M12 订单板 claim。
 *
 * 读侧零依赖：接受订单数组或 M12 订单板（有 dump()），坏单丢弃、同号只留第一张。
 * 写侧不新增存储通道：仍由 plot-orders.js 的订单板执行，本层只读 + 转发。
 * 本层不碰 DOM、不读文件；浏览器挂 UGC.plotOrderBoard，Node 用 require 同源。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotOrderBoard = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const BOARD_SCHEMA = 'flux.orderboard/1';

  const KINDS = ['deadend', 'vacant'];
  const KIND_LABEL = { deadend: '断头路', vacant: '空地' };
  const STATUS = ['open', 'claimed', 'done', 'closed'];
  const STATUS_LABEL = { open: '待领', claimed: '在办', done: '已付', closed: '关单' };
  const SORTS = ['reward', 'id', 'newest', 'kind'];
  const SORT_LABEL = { reward: '赏格优先', id: '编号升序', newest: '最新优先', kind: '按类型' };
  const STATUS_FILTERS = ['all', 'open', 'claimed', 'done', 'closed', 'mine'];

  const DEFAULT_LIMIT = 10;
  const MAX_LIMIT = 50;
  const MAX_Q = 40;
  const MAX_PLAYER = 24;

  const ID_RE = /^o-[0-9]{4,}$/;
  const PLOT_RE = /^[a-z0-9-]+\/p-[0-9]{4}$/;

  function isPlainObject(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isCount(v) {
    return typeof v === 'number' && Number.isInteger(v) && v >= 0;
  }

  function toCount(v) {
    return typeof v === 'number' && Number.isInteger(v) && v >= 0 ? v : null;
  }

  function normalizePlayer(v) {
    if (typeof v !== 'string') return '';
    return v.trim().slice(0, MAX_PLAYER);
  }

  /** 订单读侧归一：坏单返回 null；赏格缺省 0；在办 / 已付必须有认领人。 */
  function normalizeOrder(raw) {
    if (!isPlainObject(raw)) return null;
    const id = typeof raw.id === 'string' ? raw.id.trim() : '';
    const target = typeof raw.target === 'string' ? raw.target.trim() : '';
    const kind = KINDS.indexOf(raw.kind) >= 0 ? raw.kind : '';
    if (!ID_RE.test(id) || !PLOT_RE.test(target) || !kind) return null;
    let status = STATUS.indexOf(raw.status) >= 0 ? raw.status : 'open';
    const claimedBy = normalizePlayer(raw.claimedBy);
    if ((status === 'claimed' || status === 'done') && !claimedBy) status = 'open';
    return {
      id: id,
      kind: kind,
      target: target,
      reward: isCount(raw.reward) ? raw.reward : 0,
      status: status,
      createdAt: isCount(raw.createdAt) ? raw.createdAt : 0,
      claimedBy: claimedBy || '',
      claimedAt: isCount(raw.claimedAt) ? raw.claimedAt : 0,
      paidAt: isCount(raw.paidAt) ? raw.paidAt : 0
    };
  }

  /** 订单数组 / M12 订单板 → 原始数组（不做归一，供 validate 查重号）。 */
  function rawList(input) {
    if (Array.isArray(input)) return input;
    if (isPlainObject(input) && typeof input.dump === 'function') {
      try {
        const out = input.dump();
        return Array.isArray(out) ? out : [];
      } catch (e) {
        return [];
      }
    }
    if (isPlainObject(input) && Array.isArray(input.orders)) return input.orders;
    return null;
  }

  function normalizeOrders(input) {
    const raw = rawList(input);
    const out = [];
    const seen = new Set();
    if (!raw) return out;
    for (const r of raw) {
      const o = normalizeOrder(r);
      if (!o || seen.has(o.id)) continue;
      seen.add(o.id);
      out.push(o);
    }
    return out;
  }

  /** 筛选参数归一：非法值回默认，赏格区间写反自动交换，limit 夹到 50。 */
  function normalizeFilters(opts) {
    const o = isPlainObject(opts) ? opts : {};
    const status = STATUS_FILTERS.indexOf(o.status) >= 0 ? o.status : 'all';
    const kind = KINDS.indexOf(o.kind) >= 0 ? o.kind : 'all';
    const sort = SORTS.indexOf(o.sort) >= 0 ? o.sort : 'reward';
    const q = typeof o.q === 'string' ? o.q.trim().slice(0, MAX_Q) : '';
    let minReward = toCount(o.minReward);
    let maxReward = toCount(o.maxReward);
    if (minReward !== null && maxReward !== null && minReward > maxReward) {
      const swap = minReward;
      minReward = maxReward;
      maxReward = swap;
    }
    const limit = isCount(o.limit) && o.limit > 0 ? Math.min(o.limit, MAX_LIMIT) : DEFAULT_LIMIT;
    const offset = isCount(o.offset) ? o.offset : 0;
    return {
      status: status,
      kind: kind,
      sort: sort,
      q: q,
      minReward: minReward,
      maxReward: maxReward,
      limit: limit,
      offset: offset,
      player: normalizePlayer(o.player)
    };
  }

  function matches(o, f) {
    if (f.status === 'mine') {
      if (!f.player || o.claimedBy !== f.player) return false;
    } else if (f.status !== 'all' && o.status !== f.status) {
      return false;
    }
    if (f.kind !== 'all' && o.kind !== f.kind) return false;
    if (f.minReward !== null && o.reward < f.minReward) return false;
    if (f.maxReward !== null && o.reward > f.maxReward) return false;
    if (f.q) {
      const hay = (o.id + ' ' + o.target + ' ' + o.kind + ' ' + KIND_LABEL[o.kind]
        + ' ' + STATUS_LABEL[o.status] + ' ' + o.claimedBy).toLowerCase();
      if (hay.indexOf(f.q.toLowerCase()) < 0) return false;
    }
    return true;
  }

  function comparator(sort) {
    if (sort === 'id') {
      return function (a, b) { return a.id < b.id ? -1 : a.id > b.id ? 1 : 0; };
    }
    if (sort === 'newest') {
      return function (a, b) {
        if (a.createdAt !== b.createdAt) return b.createdAt - a.createdAt;
        return a.id < b.id ? 1 : a.id > b.id ? -1 : 0;
      };
    }
    if (sort === 'kind') {
      return function (a, b) {
        if (a.kind !== b.kind) return a.kind < b.kind ? -1 : 1;
        if (a.reward !== b.reward) return b.reward - a.reward;
        return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
      };
    }
    return function (a, b) {
      if (a.reward !== b.reward) return b.reward - a.reward;
      return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
    };
  }

  /** 一行只给一个主动作：待领「领」、自己的「交付」、别人的「在办」。 */
  function actionOf(o, viewer) {
    if (o.status === 'open') return { code: 'claim', label: '领', enabled: true };
    if (o.status === 'claimed') {
      if (viewer && o.claimedBy === viewer) return { code: 'deliver', label: '交付', enabled: true };
      return { code: 'busy', label: '在办', enabled: false };
    }
    if (o.status === 'done') return { code: 'paid', label: '已付', enabled: false };
    return { code: 'closed', label: '关单', enabled: false };
  }

  function rowOf(order, viewer) {
    const o = normalizeOrder(order);
    if (!o) return null;
    const who = normalizePlayer(viewer);
    return {
      id: o.id,
      kind: o.kind,
      kindLabel: KIND_LABEL[o.kind],
      target: o.target,
      reward: o.reward,
      status: o.status,
      statusLabel: STATUS_LABEL[o.status],
      claimedBy: o.claimedBy,
      createdAt: o.createdAt,
      mine: !!who && o.claimedBy === who,
      action: actionOf(o, who),
      text: KIND_LABEL[o.kind] + ' · ' + o.target + ' · 赏 ' + o.reward
        + ' · ' + STATUS_LABEL[o.status] + (o.claimedBy ? ' @' + o.claimedBy : '')
    };
  }

  /** 赏格汇总：待领 / 在办 / 已付分开算，未结算的不算已付。 */
  function summary(input, opts) {
    const f = normalizeFilters(opts);
    const all = normalizeOrders(input);
    const s = {
      total: all.length,
      open: 0,
      claimed: 0,
      done: 0,
      closed: 0,
      gaps: 0,
      mine: 0,
      topReward: 0,
      byKind: { deadend: 0, vacant: 0 },
      rewards: { open: 0, claimed: 0, paid: 0 }
    };
    for (const o of all) {
      s[o.status] += 1;
      s.byKind[o.kind] += 1;
      if (o.reward > s.topReward) s.topReward = o.reward;
      if (o.status === 'open') s.rewards.open += o.reward;
      else if (o.status === 'claimed') s.rewards.claimed += o.reward;
      else if (o.status === 'done') s.rewards.paid += o.reward;
      if (f.player && o.claimedBy === f.player) s.mine += 1;
    }
    s.gaps = s.open + s.claimed;
    return s;
  }

  function filterText(opts) {
    const f = normalizeFilters(opts);
    const parts = [];
    parts.push(f.status === 'all' ? '全部状态'
      : f.status === 'mine' ? '我的订单' : STATUS_LABEL[f.status]);
    if (f.kind !== 'all') parts.push(KIND_LABEL[f.kind]);
    parts.push(SORT_LABEL[f.sort]);
    if (f.q) parts.push('关键词 ' + f.q);
    if (f.minReward !== null || f.maxReward !== null) {
      parts.push('赏 ' + (f.minReward === null ? 0 : f.minReward)
        + '–' + (f.maxReward === null ? '不限' : f.maxReward));
    }
    return parts.join(' · ');
  }

  /**
   * 缺口列表：筛选 → 排序 → 分页 → 行模型。
   * 返回 { ok, code:'GAPS', filters, viewer, rows, total, shown, hasMore,
   *        reward（本页赏格）, totalReward（筛选集赏格）, summary, filterText }。
   */
  function gapList(input, opts) {
    const f = normalizeFilters(opts);
    const all = normalizeOrders(input);
    const filtered = all.filter(function (o) { return matches(o, f); });
    filtered.sort(comparator(f.sort));
    const pageRaw = filtered.slice(f.offset, f.offset + f.limit);
    const rows = [];
    for (const o of pageRaw) {
      const r = rowOf(o, f.player);
      if (r) rows.push(r);
    }
    let totalReward = 0;
    for (const o of filtered) totalReward += o.reward;
    let reward = 0;
    for (const r of rows) reward += r.reward;
    return {
      ok: true,
      code: 'GAPS',
      filters: f,
      viewer: f.player,
      rows: rows,
      total: filtered.length,
      shown: rows.length,
      hasMore: f.offset + rows.length < filtered.length,
      reward: reward,
      totalReward: totalReward,
      summary: summary(all, { player: f.player }),
      filterText: filterText(f)
    };
  }

  function rows(input, opts) {
    return gapList(input, opts).rows;
  }

  /**
   * 一键领单：只在「待领」里按当前排序取第一张，转发订单板 claim。
   * 已付 / 关单不会被误领；筛选无货给 E_EMPTY，不偷领别的类型。
   */
  function claimNext(board, player, opts) {
    const who = normalizePlayer(player);
    if (!who) return { ok: false, code: 'E_PLAYER' };
    if (!isPlainObject(board) || typeof board.claim !== 'function') {
      return { ok: false, code: 'E_BOARD' };
    }
    const o = isPlainObject(opts) ? opts : {};
    const page = gapList(board, {
      status: 'open',
      kind: o.kind,
      sort: o.sort,
      q: o.q,
      minReward: o.minReward,
      maxReward: o.maxReward,
      limit: 1,
      offset: 0,
      player: who
    });
    if (!page.rows.length) {
      const snap = typeof board.dump === 'function' ? board.dump() : [];
      return { ok: false, code: 'E_EMPTY', orders: snap };
    }
    const pick = page.rows[0];
    const r = board.claim(pick.id, who, { now: isCount(o.now) ? o.now : 0 });
    if (!r || !r.ok) {
      return {
        ok: false,
        code: r && r.code ? r.code : 'E_CLAIM',
        id: pick.id,
        order: r && r.order ? r.order : null
      };
    }
    return {
      ok: true,
      code: r.code || 'CLAIMED',
      id: pick.id,
      order: r.order || null,
      orders: r.orders || null
    };
  }

  /** 自检 B100..B103：表形状 / 重号 / 待领带认领人 / 在办无认领人。空表不报错。 */
  function validate(input) {
    const issues = [];
    const raw = rawList(input);
    if (!raw) {
      return {
        ok: false,
        issues: [{ code: 'B100', level: 'error', msg: '订单表必须是数组或订单板' }]
      };
    }
    const seen = new Set();
    for (const item of raw) {
      if (!isPlainObject(item)) {
        issues.push({ code: 'B100', level: 'error', msg: '订单必须是对象' });
        continue;
      }
      const id = typeof item.id === 'string' ? item.id.trim() : '';
      if (id && seen.has(id)) issues.push({ code: 'B101', level: 'error', msg: '订单号重复 ' + id });
      if (id) seen.add(id);
      const claimedBy = normalizePlayer(item.claimedBy);
      if (item.status === 'open' && claimedBy) {
        issues.push({ code: 'B102', level: 'error', msg: '待领订单不该有认领人 ' + id });
      }
      if ((item.status === 'claimed' || item.status === 'done') && !claimedBy) {
        issues.push({ code: 'B103', level: 'error', msg: '在办 / 已付订单必须有认领人 ' + id });
      }
    }
    return {
      ok: !issues.some(function (x) { return x.level === 'error'; }),
      issues: issues
    };
  }

  return {
    VERSION: VERSION,
    BOARD_SCHEMA: BOARD_SCHEMA,
    KINDS: KINDS,
    KIND_LABEL: KIND_LABEL,
    STATUS: STATUS,
    STATUS_LABEL: STATUS_LABEL,
    SORTS: SORTS,
    SORT_LABEL: SORT_LABEL,
    MAX_LIMIT: MAX_LIMIT,
    DEFAULT_LIMIT: DEFAULT_LIMIT,
    normalizeOrder: normalizeOrder,
    normalizeOrders: normalizeOrders,
    normalizeFilters: normalizeFilters,
    actionOf: actionOf,
    rowOf: rowOf,
    summary: summary,
    filterText: filterText,
    gapList: gapList,
    rows: rows,
    claimNext: claimNext,
    validate: validate
  };
});
