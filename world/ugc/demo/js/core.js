window.UGC = window.UGC || {};
(function (U) {
  U.G = 32;            // 32×32 格
  U.PLOT_M = 64;       // 64m × 64m
  U.CELL_M = 2;        // 每格 2m
  U.TW = 18;           // 半菱形宽（px）
  U.TH = 9;            // 半菱形高（px），由 view.pitch 决定
  U.MAX_TRIS = 30000;
  U.MAX_DRAWS = 12;
  U.MAX_ITEMS = 200;

  U.state = {
    objects: [],                                  // {gx,gz,id}
    occ: new Array(U.G * U.G).fill(null),         // 占用表
    edges: { n: 'road', e: 'road', s: 'road', w: 'road' },
    palette: 'warm',
    selected: 'res-01',
    selectedObj: null,
    view: { ox: 0, oy: 0, zoom: 1, pitch: 0.78 },
    hover: null,
    worldMode: false,
    history: [],
    future: [],
    dirty: false,
  };

  U.iso = function (gx, gz) {
    return { x: (gx - gz) * U.TW, y: (gx + gz) * U.TH };
  };

  // 俯角（度）。56° = 魔兽争霸/星际争霸 的默认相机俯角。
  U.setPitch = function (deg) {
    deg = Math.max(30, Math.min(75, deg || 56));
    U.state.view.pitch = deg;
    if (U.cam) U.cam.pitch = deg;
    if (U.render && U.render.fit) U.render.fit();
  };

  U.snapshot = function () {
    const s = U.state;
    return JSON.stringify({ objects: s.objects, edges: s.edges, palette: s.palette });
  };

  U.applySnapshot = function (str) {
    const d = JSON.parse(str);
    const s = U.state;
    s.objects = d.objects || [];
    s.edges = d.edges || { n: 'road', e: 'road', s: 'road', w: 'road' };
    s.palette = d.palette || 'warm';
    U.rebuildOcc();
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
