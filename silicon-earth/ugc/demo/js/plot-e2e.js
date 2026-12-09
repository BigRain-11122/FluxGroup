/* plot-e2e.js — M20 端到端走查（建地 → 进屋 → 领单 → 门牌 → 年轮）
 *
 * 一条能从零跑到落的链路脚本：把已完成的模块按玩家真实顺序串起来，用数据接口
 * 自证每一步都成立，而不是靠 UI 点按的「看起来对了」。
 *
 *   create    建地：地块骨架 → 年轮「创建」→ 落盘（M9-1）
 *   room      进屋：8×8 房间 + 家具 + 回本地块的门 → 年轮「放置」→ 落盘
 *   claim     领单：开单 → 领单 → 带地块证明交付拿赏（M12）
 *   doorplate 门牌：挂牌 → 到访 +1 → 留言一条 → 年轮「修改」→ 落盘（M11）
 *   history   年轮：读取接口回看（笔数 / 动作 / 作者）（M8-1）
 *   verify    回查：从存储重新读回，逐项对契约（内容 / 房间门 / 门牌 / 订单 / 年轮）
 *
 * 约定：
 *  - 零外部依赖：store / orders / history / doorplate 全部由调用方注入，
 *    浏览器缺省取 globalThis.UGC.*，Node 测试用 require 同源；
 *  - 时间一律用注入的 now（缺省 0），同一组参数两次走查的字节完全一致；
 *  - 任一步失败即停，返回 ok=false / verdict=FAIL，并保留已走步骤与问题清单；
 *  - 本层不碰 DOM、不读文件、不写全局状态。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotE2E = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const VERSION = 1;
  const SCHEMA = 'flux.walkthrough/1';
  const DEFAULT_PLOT = 'city-01/p-0001';
  const DEFAULT_ROOM = 'l0';
  const DEFAULT_PLAYER = '走查员';
  const DEFAULT_MESSAGE = '走查：屋已建、单已领、牌已挂。';
  const MAX_AUTHOR = 32;
  const MAX_TEXT = 120;

  const STEPS = ['create', 'room', 'claim', 'doorplate', 'history', 'verify'];
  const STEP_LABEL = {
    create: '建地',
    room: '进屋',
    claim: '领单',
    doorplate: '门牌',
    history: '年轮',
    verify: '回查'
  };

  // 依赖 → 必须存在的方法
  const DEPS = [
    { key: 'store', api: 'plotStore', need: ['save', 'load'] },
    { key: 'orders', api: 'plotOrders', need: ['openOrders', 'claim', 'deliver'] },
    { key: 'history', api: 'plotHistory', need: ['record', 'read'] },
    { key: 'doorplate', api: 'plotDoorplate', need: ['stamp', 'visit', 'leave', 'summary'] }
  ];

  function isObj(v) {
    return !!v && typeof v === 'object' && !Array.isArray(v);
  }

  function isCount(v) {
    return typeof v === 'number' && Number.isInteger(v) && v >= 0;
  }

  function clone(v) {
    return v === undefined ? undefined : JSON.parse(JSON.stringify(v));
  }

  function trimTo(v, max) {
    return String(v == null ? '' : v).trim().slice(0, max);
  }

  /** 作者字段：接受 "名字" 或 { id, name }，统一取 1..32 字名字。 */
  function authorNameOf(v) {
    const raw = isObj(v) && typeof v.name === 'string' ? v.name : v;
    return trimTo(raw, MAX_AUTHOR) || DEFAULT_PLAYER;
  }

  function ugcGlobal() {
    return typeof globalThis !== 'undefined' && isObj(globalThis.UGC) ? globalThis.UGC : {};
  }

  /** 依赖解析：显式注入优先，其次浏览器全局 UGC；缺的返回 null。 */
  function resolveDeps(opts) {
    const o = isObj(opts) ? opts : {};
    const U = ugcGlobal();
    const out = {};
    for (const d of DEPS) out[d.key] = isObj(o[d.key]) ? o[d.key] : (U[d.api] || null);
    return out;
  }

  function missingDeps(deps) {
    const missing = [];
    for (const d of DEPS) {
      const api = deps[d.key];
      if (!api) { missing.push(d.key); continue; }
      for (const fn of d.need) {
        if (typeof api[fn] !== 'function') { missing.push(d.key + '.' + fn); break; }
      }
    }
    return missing;
  }

  /** 地块骨架：与 plot.schema.json 的十个必填项逐条对齐。 */
  function makePlot(opts) {
    const o = isObj(opts) ? opts : {};
    return {
      schema: 'flux.plot/1',
      id: typeof o.id === 'string' ? o.id : DEFAULT_PLOT,
      author: { id: 'e2e-author', name: authorNameOf(o.author) },
      version: 1,
      size: { w: 64, h: 64 },
      origin: { x: 0, z: 0 },
      edges: {
        n: [{ kind: 'open' }],
        e: [{ kind: 'open' }],
        s: [{ kind: 'open' }],
        w: [{ kind: 'open' }]
      },
      palette: 'warm',
      budget: { tris: 0, draws: 0 },
      content: []
    };
  }

  /** 8×8 小屋：家具四件 + 一扇回本地块的门（C119 要求门回所属地块）。 */
  function makeRoom(roomId, plotId) {
    return {
      size: { w: 8, h: 8 },
      floor: 'wood',
      items: [
        { kind: 'prop', asset: 'bed-01', pos: [2, 0, 2], rot: 0 },
        { kind: 'prop', asset: 'table-01', pos: [5, 0, 3], rot: 0 },
        { kind: 'prop', asset: 'chair-01', pos: [5, 0, 4.5], rot: 0 },
        { kind: 'prop', asset: 'plant-01', pos: [6.5, 0, 1], rot: 0 }
      ],
      doors: [
        { id: 'door-1', kind: 'door', to: plotId + '#' + roomId, pos: [4, 0, 7], facing: 's' }
      ]
    };
  }

  function fail(code, msg, steps, extra) {
    const base = isObj(extra) ? extra : {};
    const result = {
      ok: false,
      verdict: 'FAIL',
      schema: SCHEMA,
      version: VERSION,
      code: code,
      steps: Array.isArray(steps) ? steps : [],
      issues: msg ? [{ step: base.step || '', code: code, msg: msg }] : []
    };
    Object.assign(result, base);
    result.summary = summarize(result);
    return result;
  }

  function stepRecord(id, ok, code, detail) {
    return {
      id: id,
      label: STEP_LABEL[id] || id,
      ok: !!ok,
      code: typeof code === 'string' ? code : '',
      detail: typeof detail === 'string' ? detail : ''
    };
  }

  function summarize(result) {
    const steps = Array.isArray(result && result.steps) ? result.steps : [];
    const passed = steps.filter(function (s) { return s.ok; }).length;
    const hist = Array.isArray(result && result.history) ? result.history : [];
    const order = result && isObj(result.order) ? result.order : null;
    const plate = result && isObj(result.doorplate) ? result.doorplate : null;
    return {
      steps: steps.length,
      passed: passed,
      failed: steps.length - passed,
      plotId: result && result.plotId ? result.plotId : '',
      roomId: result && result.roomId ? result.roomId : '',
      orderId: order ? order.id : '',
      orderStatus: order ? order.status : '',
      reward: order && isCount(order.reward) ? order.reward : 0,
      visits: plate && isCount(plate.visits) ? plate.visits : 0,
      messages: plate && isCount(plate.messages) ? plate.messages : 0,
      history: hist.length,
      actions: hist.map(function (e) { return e.action; })
    };
  }

  /**
   * 跑一遍全链路。
   * options = {
   *   store, orders, history, doorplate,   // 依赖（缺省取 UGC.*）
   *   now,                                  // 时间戳基准，缺省 0
   *   plotId, roomId, player, author,       // 地基参数
   *   plateNo, message,                     // 门牌参数
   *   furnish,                              // false = 不摆家具（负例：交付应为空）
   *   order                                 // 显式订单；缺省按地块自动开一单
   * }
   * 返回 { ok, verdict, steps, issues, plot, order, doorplate, history, summary, ... }。
   */
  function run(options) {
    const o = isObj(options) ? options : {};
    const deps = resolveDeps(o);
    const missing = missingDeps(deps);
    if (missing.length) return fail('E_DEP', '缺少依赖：' + missing.join('、'), [], { missing: missing });

    const now = isCount(o.now) ? o.now : 0;
    const plotId = typeof o.plotId === 'string' && o.plotId ? o.plotId : DEFAULT_PLOT;
    const roomId = typeof o.roomId === 'string' && o.roomId ? o.roomId : DEFAULT_ROOM;
    const authorName = authorNameOf(o.author !== undefined && o.author !== null ? o.author : o.player);
    const player = trimTo(o.player, MAX_AUTHOR) || authorName;
    const message = trimTo(o.message, MAX_TEXT) || DEFAULT_MESSAGE;
    const plateNo = o.plateNo === undefined || o.plateNo === null ? '' : String(o.plateNo).trim();
    const furnish = o.furnish !== false;
    const steps = [];
    const issues = [];

    const base = {
      plotId: plotId,
      roomId: roomId,
      player: player,
      now: now
    };

    /* ── 1. 建地 ───────────────────────────────────── */
    let plot = makePlot({ id: plotId, author: authorName });
    const created = deps.history.record(plot, {
      author: player,
      at: now,
      action: 'create',
      op: 'e2e-create',
      note: '走查：建地'
    });
    if (!created.ok) {
      steps.push(stepRecord('create', false, created.code, '年轮创建失败'));
      return fail(created.code, '年轮创建失败', steps, Object.assign({ plot: clone(plot) }, base));
    }
    const firstSave = deps.store.save(plot);
    if (!firstSave.ok) {
      steps.push(stepRecord('create', false, firstSave.code, '地块落盘失败'));
      return fail(firstSave.code, '地块落盘失败', steps, Object.assign({ plot: clone(plot) }, base));
    }
    steps.push(stepRecord('create', true, firstSave.code, plotId));

    /* ── 2. 进屋 ───────────────────────────────────── */
    plot.rooms = {};
    plot.rooms[roomId] = makeRoom(roomId, plotId);
    if (furnish) {
      plot.content = [
        { kind: 'building', asset: 'res-01', pos: [32, 0, 32], rot: 0, room: roomId },
        { kind: 'prop', asset: 'tree-01', pos: [28, 0, 30], rot: 0 },
        { kind: 'prop', asset: 'lamp-01', pos: [36, 0, 30], rot: 0 }
      ];
    }
    const placed = deps.history.record(plot, {
      author: player,
      at: now + 1,
      action: 'place',
      op: 'e2e-place-room',
      note: '走查：小屋与家具'
    });
    if (!placed.ok) {
      steps.push(stepRecord('room', false, placed.code, '年轮放置失败'));
      return fail(placed.code, '年轮放置失败', steps, Object.assign({ plot: clone(plot) }, base));
    }
    const roomSave = deps.store.save(plot);
    if (!roomSave.ok) {
      steps.push(stepRecord('room', false, roomSave.code, '房间落盘失败'));
      return fail(roomSave.code, '房间落盘失败', steps, Object.assign({ plot: clone(plot) }, base));
    }
    steps.push(stepRecord('room', true, roomSave.code, roomId + ' · 家具 ' + plot.rooms[roomId].items.length + ' 件'));

    /* ── 3. 领单 ───────────────────────────────────── */
    let order = isObj(o.order) ? clone(o.order) : null;
    if (!order) {
      const opened = deps.orders.openOrders(
        [{ id: plotId, kind: 'deadend', reward: 240 }],
        { now: now }
      );
      if (!opened.ok || !opened.orders.length) {
        steps.push(stepRecord('claim', false, opened.code || 'E_ORDER', '开单失败'));
        return fail(opened.code || 'E_ORDER', '开单失败', steps,
          Object.assign({ plot: clone(plot), order: null }, base));
      }
      order = opened.orders[0];
    }
    const claimed = deps.orders.claim(order, player, { now: now + 2 });
    if (!claimed.ok) {
      steps.push(stepRecord('claim', false, claimed.code, '领单失败'));
      return fail(claimed.code, '领单失败', steps,
        Object.assign({ plot: clone(plot), order: clone(claimed.order || order) }, base));
    }
    const paid = deps.orders.deliver(claimed.order, { by: player, plot: plot, at: now + 3 }, { now: now + 3 });
    if (!paid.ok) {
      steps.push(stepRecord('claim', false, paid.code, '交付失败'));
      return fail(paid.code, '交付失败', steps,
        Object.assign({ plot: clone(plot), order: clone(paid.order || claimed.order) }, base));
    }
    order = paid.order;
    steps.push(stepRecord('claim', true, paid.code, order.id + ' · 赏 ' + paid.reward));

    /* ── 4. 门牌 ───────────────────────────────────── */
    const stamped = deps.doorplate.stamp(plot, { no: plateNo });
    if (!stamped.ok) {
      steps.push(stepRecord('doorplate', false, stamped.code, '挂牌失败'));
      return fail(stamped.code, '挂牌失败', steps, Object.assign({ plot: clone(plot), order: clone(order) }, base));
    }
    const visited = deps.doorplate.visit(stamped.plot);
    if (!visited.ok) {
      steps.push(stepRecord('doorplate', false, visited.code, '到访失败'));
      return fail(visited.code, '到访失败', steps, Object.assign({ plot: clone(plot), order: clone(order) }, base));
    }
    const left = deps.doorplate.leave(visited.plot, { text: message, at: now + 4 }, { author: player, now: now + 4 });
    if (!left.ok) {
      steps.push(stepRecord('doorplate', false, left.code, '留言失败'));
      return fail(left.code, '留言失败', steps, Object.assign({ plot: clone(plot), order: clone(order) }, base));
    }
    plot = left.plot;
    const edited = deps.history.record(plot, {
      author: player,
      at: now + 5,
      action: 'edit',
      op: 'e2e-doorplate',
      note: '走查：挂牌与留言'
    });
    if (!edited.ok) {
      steps.push(stepRecord('doorplate', false, edited.code, '年轮修改失败'));
      return fail(edited.code, '年轮修改失败', steps, Object.assign({ plot: clone(plot), order: clone(order) }, base));
    }
    const plateSave = deps.store.save(plot);
    if (!plateSave.ok) {
      steps.push(stepRecord('doorplate', false, plateSave.code, '门牌落盘失败'));
      return fail(plateSave.code, '门牌落盘失败', steps, Object.assign({ plot: clone(plot), order: clone(order) }, base));
    }
    steps.push(stepRecord('doorplate', true, left.code, '门牌 ' + (stamped.doorplate ? stamped.doorplate.no : '')));

    /* ── 5. 年轮：读取接口回看 ─────────────────────── */
    const ring = deps.history.read(plot);
    const actions = ring.map(function (e) { return e.action; });
    const ringOk = ring.length === 3
      && actions.indexOf('create') >= 0
      && actions.indexOf('place') >= 0
      && actions.indexOf('edit') >= 0;
    if (!ringOk) {
      steps.push(stepRecord('history', false, 'E_RING', '年轮为 ' + ring.length + ' 笔'));
      return fail('E_RING', '年轮动作不完整：' + actions.join(','), steps,
        Object.assign({ plot: clone(plot), order: clone(order), history: clone(ring) }, base));
    }
    steps.push(stepRecord('history', true, 'OK', ring.length + ' 笔 · ' + actions.join('/')));

    /* ── 6. 回查：从存储重新读回对契约 ─────────────── */
    const loaded = deps.store.load(plotId);
    const verifyIssues = [];
    if (!loaded.ok) {
      verifyIssues.push({ code: loaded.code, msg: '回读地块失败' });
    } else {
      const p = loaded.plot;
      const room = p.rooms && p.rooms[roomId];
      if (!Array.isArray(p.content) || !p.content.length)
        verifyIssues.push({ code: 'E_CONTENT', msg: '回读后地块没有内容' });
      if (!isObj(room)) verifyIssues.push({ code: 'E_ROOM', msg: '回读后没有小屋' });
      else {
        const door = Array.isArray(room.doors) ? room.doors[0] : null;
        if (!isObj(door) || door.to !== plotId + '#' + roomId)
          verifyIssues.push({ code: 'E_DOOR', msg: '小屋的门没有回本地块' });
      }
      const dp = isObj(p.doorplate) ? p.doorplate : null;
      const expectNo = plateNo || String(plotId).slice(-4);
      if (!dp) verifyIssues.push({ code: 'E_PLATE', msg: '回读后没有门牌' });
      else {
        if (dp.no !== expectNo) verifyIssues.push({ code: 'E_PLATE', msg: '门牌号漂移：' + String(dp.no) });
        if (dp.visits !== 1) verifyIssues.push({ code: 'E_VISIT', msg: '访客计数应为 1' });
        if (!Array.isArray(dp.book) || dp.book.length !== 1)
          verifyIssues.push({ code: 'E_BOOK', msg: '留言应恰为 1 条' });
      }
      const ring2 = deps.history.read(p);
      const codes = ring2.map(function (e) { return e.action; });
      if (ring2.length !== 3) verifyIssues.push({ code: 'E_RING', msg: '回读年轮应为 3 笔' });
      else if (codes.join(',') !== 'create,place,edit')
        verifyIssues.push({ code: 'E_RING', msg: '回读年轮顺序不对：' + codes.join(',') });
    }
    if (order.status !== 'done') verifyIssues.push({ code: 'E_ORDER', msg: '订单未结案' });

    if (verifyIssues.length) {
      for (const it of verifyIssues) issues.push({ step: 'verify', code: it.code, msg: it.msg });
      steps.push(stepRecord('verify', false, verifyIssues[0].code, verifyIssues[0].msg));
      const result = Object.assign({
        ok: false,
        verdict: 'FAIL',
        schema: SCHEMA,
        version: VERSION,
        code: 'E_VERIFY',
        steps: steps,
        issues: issues
      }, base);
      result.plot = clone(plot);
      result.order = clone(order);
      result.doorplate = deps.doorplate.summary(plot);
      result.history = clone(ring);
      result.summary = summarize(result);
      return result;
    }
    steps.push(stepRecord('verify', true, 'PASS', '内容/小屋门/门牌/订单/年轮 五项一致'));

    const result = Object.assign({
      ok: true,
      verdict: 'PASS',
      schema: SCHEMA,
      version: VERSION,
      code: 'PASS',
      steps: steps,
      issues: issues
    }, base);
    result.plot = clone(plot);
    result.order = clone(order);
    result.doorplate = deps.doorplate.summary(plot);
    result.history = clone(ring);
    result.summary = summarize(result);
    return result;
  }

  /** 一行结论，供日志 / 面板直接显示。 */
  function format(result) {
    if (!isObj(result)) return '';
    const s = result.summary || summarize(result);
    const route = STEPS.map(function (id) { return STEP_LABEL[id]; }).join('→');
    if (!result.ok) {
      const first = result.issues && result.issues.length ? result.issues[0] : null;
      return 'FAIL · ' + route + ' · ' + String(result.code || 'E_UNKNOWN')
        + (first ? ' · ' + first.msg : '');
    }
    return 'PASS · ' + route + ' · ' + s.steps + ' 步 · 赏 ' + s.reward
      + ' · 访客 ' + s.visits + ' · 留言 ' + s.messages + ' · 年轮 ' + s.history;
  }

  return {
    VERSION: VERSION,
    SCHEMA: SCHEMA,
    DEFAULT_PLOT: DEFAULT_PLOT,
    DEFAULT_ROOM: DEFAULT_ROOM,
    DEFAULT_PLAYER: DEFAULT_PLAYER,
    DEFAULT_MESSAGE: DEFAULT_MESSAGE,
    STEPS: STEPS,
    STEP_LABEL: STEP_LABEL,
    makePlot: makePlot,
    makeRoom: makeRoom,
    resolveDeps: resolveDeps,
    run: run,
    format: format
  };
});
