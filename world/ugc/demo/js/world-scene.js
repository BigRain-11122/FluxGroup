/* world-scene.js — M5-3 世界相机与场景计划（纯几何；浏览器 / Node 同源）
 *
 * 只回答“相机在哪、缩放到多少、这一帧把哪些地块画到屏幕哪里”。
 * 不碰 DOM、不读文件、不改 tile 缓存：world-tiles.js 是唯一数据源，
 * world-view.js 负责 LOD 与视口裁剪，本层只做相机与屏幕坐标。
 * 世界坐标 = 米：32×32 网格、每块 64m、边长 2048m，与 plot.schema.json 的 size 一致。
 */
(function (root, factory) {
  const isNode = typeof module === 'object' && module && module.exports;
  const deps = isNode
    ? { tiles: require('./world-tiles.js'), view: require('./world-view.js') }
    : {
      tiles: root && root.UGC ? root.UGC.worldTiles : null,
      view: root && root.UGC ? root.UGC.worldView : null,
    };
  const api = factory(deps.tiles, deps.view);
  if (isNode) module.exports = api;
  if (!isNode && root) {
    root.UGC = root.UGC || {};
    root.UGC.worldScene = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (T, V) {
  const GRID = (T && T.GRID) || 32;
  const PLOT_M = (T && T.PLOT_M) || 64;
  const WORLD_M = (T && T.WORLD_M) || GRID * PLOT_M;
  const MIN_SCALE = 0.05;              // px/m，最远仍能看见世界轮廓
  const MAX_SCALE = 12;                // px/m，最近约每格 24px
  const DEFAULT_PAD = 48;              // 适应窗口时四周留白（px）
  const DEFAULT_SCALE = 0.25;

  function num(v, d) {
    const n = Number(v);
    return Number.isFinite(n) ? n : d;
  }

  function clamp(v, lo, hi) {
    return v < lo ? lo : (v > hi ? hi : v);
  }

  // 相机只保留三件事：世界中心（米）+ 缩放（px/m）；屏幕尺寸每帧传入
  function copyCamera(cam) {
    const src = cam || {};
    return {
      x: clamp(num(src.x, WORLD_M / 2), 0, WORLD_M),
      z: clamp(num(src.z, WORLD_M / 2), 0, WORLD_M),
      pxPerM: clamp(num(src.pxPerM, DEFAULT_SCALE), MIN_SCALE, MAX_SCALE),
    };
  }

  function createCamera(opts) {
    return copyCamera(opts);
  }

  // 让 2048m 世界完整落进视口（含留白）；非法尺寸回落到最小缩放
  function fitScale(vw, vh, pad) {
    const w = num(vw, 0), h = num(vh, 0);
    if (!(w > 0) || !(h > 0)) return MIN_SCALE;
    const p = pad === undefined || pad === null ? DEFAULT_PAD : Math.max(0, num(pad, 0));
    const s = Math.min((w - p * 2) / WORLD_M, (h - p * 2) / WORLD_M);
    return clamp(s > 0 ? s : MIN_SCALE, MIN_SCALE, MAX_SCALE);
  }

  function fitWorld(cam, vw, vh, pad) {
    const c = copyCamera(cam);
    return {
      x: WORLD_M / 2,
      z: WORLD_M / 2,
      pxPerM: fitScale(vw, vh, pad),
    };
  }

  function setScale(cam, pxPerM, vw, vh) {
    const c = copyCamera(cam);
    return copyCamera({ x: c.x, z: c.z, pxPerM: num(pxPerM, c.pxPerM) });
  }

  function pxPerTile(cam) {
    return copyCamera(cam).pxPerM * PLOT_M;
  }

  function worldToScreen(cam, wx, wz, vw, vh) {
    const c = copyCamera(cam);
    const w = num(vw, 0), h = num(vh, 0);
    return {
      x: (num(wx, 0) - c.x) * c.pxPerM + w / 2,
      y: (num(wz, 0) - c.z) * c.pxPerM + h / 2,
    };
  }

  function screenToWorld(cam, sx, sy, vw, vh) {
    const c = copyCamera(cam);
    const w = num(vw, 0), h = num(vh, 0);
    return {
      x: c.x + (num(sx, 0) - w / 2) / c.pxPerM,
      z: c.z + (num(sy, 0) - h / 2) / c.pxPerM,
    };
  }

  // 锚点缩放：光标下的世界点保持在光标下；非法倍率返回副本
  function zoomAt(cam, factor, sx, sy, vw, vh) {
    const c = copyCamera(cam);
    const f = Number(factor);
    if (!Number.isFinite(f) || f <= 0) return c;
    const x = num(sx, 0), y = num(sy, 0);
    const w = num(vw, 0), h = num(vh, 0);
    const anchor = screenToWorld(c, x, y, w, h);
    const scale = clamp(c.pxPerM * f, MIN_SCALE, MAX_SCALE);
    return copyCamera({
      x: anchor.x - (x - w / 2) / scale,
      z: anchor.z - (y - h / 2) / scale,
      pxPerM: scale,
    });
  }

  // 拖拽平移：画面跟着指针走（相机反向移动）
  function panBy(cam, dx, dy, vw, vh) {
    const c = copyCamera(cam);
    const px = num(dx, 0), py = num(dy, 0);
    return copyCamera({
      x: c.x - px / c.pxPerM,
      z: c.z - py / c.pxPerM,
      pxPerM: c.pxPerM,
    });
  }

  function centerOnTile(cam, i, j, vw, vh) {
    const c = copyCamera(cam);
    if (!T || typeof T.inBounds !== 'function' || !T.inBounds(i, j)) return c;
    return copyCamera({
      x: (i + 0.5) * PLOT_M,
      z: (j + 0.5) * PLOT_M,
      pxPerM: c.pxPerM,
    });
  }

  // 地块编号（schema：域/p-0001）→ 0..1023；非法返回 -1
  function plotIndexFromId(id) {
    if (id === null || id === undefined) return -1;
    const m = String(id).trim().match(/p-(\d{1,4})$/i);
    if (!m) return -1;
    const n = parseInt(m[1], 10);
    if (!(n >= 1 && n <= GRID * GRID)) return -1;
    return n - 1;
  }

  function centerOnPlot(cam, plotId, vw, vh) {
    const c = copyCamera(cam);
    const idx = plotIndexFromId(plotId);
    if (idx < 0) return c;
    const i = idx % GRID;
    const j = Math.floor(idx / GRID);
    return centerOnTile(c, i, j, vw, vh);
  }

  // 屏幕 → 地块索引；屏幕在世界外时 inside = false
  function tileAtScreen(cam, sx, sy, vw, vh) {
    const p = screenToWorld(cam, sx, sy, vw, vh);
    const i = Math.floor(p.x / PLOT_M);
    const j = Math.floor(p.z / PLOT_M);
    const inside = p.x >= 0 && p.x < WORLD_M && p.z >= 0 && p.z < WORLD_M;
    return { x: p.x, z: p.z, i: i, j: j, inside: inside };
  }

  function visibleRect(cam, vw, vh) {
    const c = copyCamera(cam);
    const w = num(vw, 0), h = num(vh, 0);
    if (!V || typeof V.viewRect !== 'function' || !(w > 0) || !(h > 0)) {
      return { x0: 0, z0: 0, x1: 0, z1: 0, i0: 0, j0: 0, i1: -1, j1: -1, tiles: 0 };
    }
    return V.viewRect(c.x, c.z, w / (2 * c.pxPerM), h / (2 * c.pxPerM));
  }

  // 一帧场景：相机 + 地面视口 + 帧预算 + 屏幕矩形列表
  function buildScene(cam, vw, vh, opts) {
    const width = num(vw, 0), height = num(vh, 0);
    const c = copyCamera(cam);
    const rect = visibleRect(c, width, height);
    const ppt = pxPerTile(c);
    const frame = (V && typeof V.buildFrame === 'function')
      ? V.buildFrame(rect, ppt, opts && opts.budget)
      : { lod: { id: 'L0', label: '全细节', minPx: 0, step: 1, units: 1 }, step: 1, pxPerTile: ppt, tiles: [], count: 0, units: 0, budget: 600, maxUnits: 600, degraded: false };

    const tiles = [];
    let drawnPlots = 0;
    for (const u of frame.tiles) {
      const plotM = PLOT_M * u.step;
      const x = (u.i * PLOT_M - c.x) * c.pxPerM + width / 2;
      const y = (u.j * PLOT_M - c.z) * c.pxPerM + height / 2;
      const size = plotM * c.pxPerM;
      const plots = u.step * u.step;
      drawnPlots += plots;
      tiles.push({
        i: u.i,
        j: u.j,
        step: u.step,
        lod: u.lod,
        id: u.id,
        x: x,
        y: y,
        w: size,
        h: size,
        plots: plots,
        tile: T && typeof T.tileAt === 'function' ? T.tileAt(u.i, u.j) : null,
      });
    }

    return {
      camera: c,
      view: rect,
      frame: frame,
      pxPerTile: ppt,
      width: width,
      height: height,
      tiles: tiles,
      drawnPlots: drawnPlots,
    };
  }

  return {
    GRID: GRID,
    PLOT_M: PLOT_M,
    WORLD_M: WORLD_M,
    MIN_SCALE: MIN_SCALE,
    MAX_SCALE: MAX_SCALE,
    DEFAULT_PAD: DEFAULT_PAD,
    createCamera: createCamera,
    normalizeCamera: copyCamera,
    fitScale: fitScale,
    fitWorld: fitWorld,
    setScale: setScale,
    pxPerTile: pxPerTile,
    worldToScreen: worldToScreen,
    screenToWorld: screenToWorld,
    zoomAt: zoomAt,
    panBy: panBy,
    centerOnTile: centerOnTile,
    centerOnPlot: centerOnPlot,
    plotIndexFromId: plotIndexFromId,
    tileAtScreen: tileAtScreen,
    visibleRect: visibleRect,
    buildScene: buildScene,
  };
});
