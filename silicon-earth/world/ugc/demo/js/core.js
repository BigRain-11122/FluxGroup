window.UGC = window.UGC || {};
(function (U) {
  // 单位以 world.units.json 为唯一真源（经 tools/gen-units.mjs 生成 world-units.js）。
  // 这里只做"读不到就回退到旧常量"的兼容，避免离线/旧页面直接崩。
  const WU = U.worldUnits || null;
  const world = WU && WU.world ? WU.world : null;
  const cam = WU && WU.camera ? WU.camera : null;

  // 2026-12-05 群审重构：全部从单位表派生，回退值也必须是 D18 定版值。
  U.PLOT_M = world && world.plotMeters ? world.plotMeters : 48;
  U.CELL_M = world && world.terrain && world.terrain.cellM ? world.terrain.cellM : 0.5;
  U.G = Math.round(U.PLOT_M / U.CELL_M);                           // 48/0.5 = 96×96 地形格
  U.CAMERA = {
    pitch: cam && cam.pitchDeg != null ? cam.pitchDeg : 55,
    fov: cam && cam.fovDeg != null ? cam.fovDeg : null,
    yaw: cam && cam.yawDeg != null ? cam.yawDeg : 25
  };
  U.TW = 18;           // 半菱形宽（px，legacy 等距投影辅助）
  U.TH = Math.round(U.TW * Math.sin(U.CAMERA.pitch * Math.PI / 180) * 100) / 100; // 由定版俯角派生（≈14.74）
  U.MAX_TRIS = 30000;
  U.MAX_DRAWS = 12;
  U.MAX_ITEMS = 200;
  U.ROOM_M = 8;        // 小屋 8m × 8m（M4）
  U.ROOM_MARGIN = 0.25; // 家具离墙 25cm，与机检 ROOM_MARGIN 一致
  U.DOOR_CLEAR = 0.75; // 门洞两侧各 0.75m（与引擎 C122 同口径）
  U.DOOR_DEPTH = 1;    // 门内侧 1m 净空

  /* ── 输出闸（安全席 P0）：任何玩家可控文本进 HTML 前都过这里 ──
     本工具的数据来自 localStorage / 导入 JSON / 上传文件名 / 玩家输入，
     一律按"外部不可信输入"处理。拼 HTML 的地方只允许拼 esc() 之后的字符串。 */
  U.esc = function (v) {
    return String(v == null ? '' : v)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  };

  /* ── 输入闸：这些形状才允许进入状态树 ── */
  U.ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,31}\/p-[A-Za-z0-9-]{1,16}$/;  // 地块编号 city-01/p-0001
  U.ROOM_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,23}$/;                       // 房间 id r-3-5
  U.ASSET_RE = /^[a-z0-9][a-z0-9-]{1,39}$/;                              // 资产 id

  // 只认资产白名单里的自有属性，挡掉 constructor / __proto__ / toString 这类原型链成员
  U.hasAsset = function (id) {
    return typeof id === 'string' && U.ASSET_RE.test(id)
      && Object.prototype.hasOwnProperty.call(U.assetMap, id)
      && !!U.assetMap[id] && typeof U.assetMap[id] === 'object';
  };

  U.state = {
    objects: [],                                  // {gx,gz,id}
    occ: new Array(U.G * U.G).fill(null),         // 占用表
    rooms: {},                                    // roomId -> {size,floor,items,doors}
    roomMode: false,
    roomId: null,
    roomSelected: null,
    roomHover: null,
    roomStartedAt: 0,
    edges: { n: 'road', e: 'road', s: 'road', w: 'road' },
    palette: 'warm',
    selected: 'res-01',
    armed: false,    // 是否处于"已拿资产、待放置"状态（决定是否显示取消入口）
    selectedObj: null,
    view: { ox: 0, oy: 0, zoom: 1, pitch: 55 },
    hover: null,
    worldMode: false,
    history: [],
    future: [],
    ring: [],        // 年轮：append-only 变更记录（M8-1），不进撤销快照
    traces: [],      // 前任痕迹（M13）：由年轮重算，派生数据，不落盘、不进撤销快照
    tracesOn: true,  // 痕迹显示开关（M13）
    remnants: [],    // 前任旧物件（M33）：由年轮 + 地块内容重算，派生数据，不落盘
    remnantsOn: true, // 旧物件显示开关（M33）
    doorplate: null, // 门牌 / 访客 / 留言（M11），旁路账，不进撤销快照
    dirty: false,
  };

  U.iso = function (gx, gz) {
    return { x: (gx - gz) * U.TW, y: (gx + gz) * U.TH };
  };

  // 俯角（度）；D18 定版 55°。正式机位不旋转不缩放，这里只为辅助查看保留。
  U.setPitch = function (deg) {
    deg = Math.max(30, Math.min(75, deg || U.CAMERA.pitch));
    U.state.view.pitch = deg;
    if (U.cam) U.cam.pitch = deg;
    if (U.render && U.render.fit) U.render.fit();
  };

  U.snapshot = function () {
    const s = U.state;
    return JSON.stringify({ objects: s.objects, edges: s.edges, palette: s.palette, rooms: s.rooms });
  };

  U.applySnapshot = function (str) {
    const d = JSON.parse(str);
    const s = U.state;
    s.objects = d.objects || [];
    s.edges = d.edges || { n: 'road', e: 'road', s: 'road', w: 'road' };
    s.palette = d.palette || 'warm';
    s.rooms = d.rooms || {};
    s.roomSelected = null;   // 快照回放后旧引用失效，避免画出幽灵选中框
    s.roomHover = null;
    if (s.roomMode && !s.rooms[s.roomId]) U.exitRoomState();
    U.rebuildOcc();
  };

  // 房间状态收口（不碰 DOM）：render/ui 各自补界面动作
  U.exitRoomState = function () {
    const s = U.state;
    s.roomMode = false;
    s.roomId = null;
    s.roomSelected = null;
    s.roomHover = null;
  };

  U.newRoom = function (id, plotId) {
    return {
      id: id,
      size: { w: U.ROOM_M, h: U.ROOM_M },
      floor: 'wood-01',
      items: [],
      doors: [{
        id: 'd1',
        kind: 'door',
        to: (plotId || 'city-01/p-0001') + '#' + id,
        pos: [0, 0, 4],
        facing: 'w'
      }]
    };
  };

  U.roomDoorSide = function (room, d) {
    if (!room || !d || !Array.isArray(d.pos)) return null;
    const w = (room.size && room.size.w) || U.ROOM_M;
    const h = (room.size && room.size.h) || U.ROOM_M;
    const x = d.pos[0], z = d.pos[2];
    const dists = [['w', x], ['e', w - x], ['n', z], ['s', h - z]];
    dists.sort(function (a, b) { return a[1] - b[1]; });
    return dists[0][0];
  };

  // 门口净空（1.5m 宽 × 1m 深），与引擎 C122 同口径
  U.roomDoorZones = function (room) {
    const out = [];
    if (!room) return out;
    const w = (room.size && room.size.w) || U.ROOM_M;
    const h = (room.size && room.size.h) || U.ROOM_M;
    for (const d of room.doors || []) {
      if (!d || !Array.isArray(d.pos)) continue;
      const x = d.pos[0], z = d.pos[2];
      const side = U.roomDoorSide(room, d);
      if (side === 'w') out.push({ x0: 0, x1: U.DOOR_DEPTH, z0: z - U.DOOR_CLEAR, z1: z + U.DOOR_CLEAR });
      else if (side === 'e') out.push({ x0: w - U.DOOR_DEPTH, x1: w, z0: z - U.DOOR_CLEAR, z1: z + U.DOOR_CLEAR });
      else if (side === 'n') out.push({ z0: 0, z1: U.DOOR_DEPTH, x0: x - U.DOOR_CLEAR, x1: x + U.DOOR_CLEAR });
      else out.push({ z0: h - U.DOOR_DEPTH, z1: h, x0: x - U.DOOR_CLEAR, x1: x + U.DOOR_CLEAR });
    }
    return out;
  };

  U.roomDoorBlocked = function (room, gx, gz, a) {
    if (!a) return false;
    for (const z of U.roomDoorZones(room)) {
      if (gx < z.x1 - 1e-9 && z.x0 < gx + a.w - 1e-9
        && gz < z.z1 - 1e-9 && z.z0 < gz + a.d - 1e-9) return true;
    }
    return false;
  };

  U.roomFreeAt = function (room, gx, gz, a) {
    if (!room || !a) return false;
    if (gx < 0 || gz < 0 || gx + a.w > room.size.w || gz + a.d > room.size.h) return false;
    if (U.roomDoorBlocked(room, gx, gz, a)) return false;
    for (const it of room.items) {
      const b = U.assetMap[it.id];
      if (!b) continue;
      const apart = gx + a.w <= it.gx || it.gx + b.w <= gx
        || gz + a.d <= it.gz || it.gz + b.d <= gz;
      if (!apart) return false;
    }
    return true;
  };

  U.roomItemAt = function (room, gx, gz) {
    if (!room) return null;
    for (const it of room.items) {
      const b = U.assetMap[it.id];
      if (!b) continue;
      if (gx >= it.gx && gx < it.gx + b.w && gz >= it.gz && gz < it.gz + b.d) return it;
    }
    return null;
  };

  U.rebuildOcc = function () {
    const s = U.state;
    s.occ = new Array(U.G * U.G).fill(null);
    for (const o of s.objects) {
      const a = U.assetMap[o.id];
      if (!a) continue;
      for (let i = 0; i < a.w; i++) for (let j = 0; j < a.d; j++) {
        const gx = o.gx + i, gz = o.gz + j;
        if (gx < U.G && gz < U.G) s.occ[gx * U.G + gz] = o;
      }
    }
  };

  U.pushHistory = function () {
    const s = U.state;
    s.history.push(U.snapshot());
    if (s.history.length > 80) s.history.shift();
    s.future.length = 0;
  };

  U.undo = function () {
    const s = U.state;
    if (!s.history.length) return false;
    s.future.push(U.snapshot());
    U.applySnapshot(s.history.pop());
    return true;
  };

  U.redo = function () {
    const s = U.state;
    if (!s.future.length) return false;
    s.history.push(U.snapshot());
    U.applySnapshot(s.future.pop());
    return true;
  };

  U.markDirty = function (v) {
    U.state.dirty = v !== false;
    if (U.ui && U.ui.saveState) U.ui.saveState();
  };
})(window.UGC);
