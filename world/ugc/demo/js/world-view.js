/* world-view.js — M5-2 LOD 与视口裁剪（纯几何；浏览器 / Node 同源）
 *
 * 只回答“视口里画哪些瓦片、用多粗的档、这一帧多少个绘制单元”。
 * 不碰 DOM、不读文件、不改 tile 缓存：world-tiles.js 仍是唯一数据源。
 * 返回的帧 / 瓦片列表每次新建，调用方可安全排序或标记；LOD 描述对象为冻结共享件。
 * 世界坐标 = 米：32×32 网格、每块 64m、边长 2048m，与 plot.schema.json 的 size 一致。
 */
(function (root, factory) {
  const isNode = typeof module === 'object' && module && module.exports;
  const deps = isNode ? require('./world-tiles.js')
    : (root && root.UGC ? root.UGC.worldTiles : null);
  const api = factory(deps);
  if (isNode) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.worldView = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function (T) {
  const GRID = (T && T.GRID) || 32;
  const PLOT_M = (T && T.PLOT_M) || 64;
  const WORLD_M = (T && T.WORLD_M) || GRID * PLOT_M;

  const MAX_UNITS = 600;                 // 每帧绘制单元上限（验收线）

  // 四级 LOD：units = 每个绘制单元（瓦片或聚合块）的成本
  const LODS = Object.freeze([
    Object.freeze({ id: 'L0', label: '全细节', minPx: 96, step: 1, units: 4 }),
    Object.freeze({ id: 'L1', label: '结构',   minPx: 40, step: 1, units: 1 }),
    Object.freeze({ id: 'L2', label: '色块',   minPx: 12, step: 2, units: 1 }),
    Object.freeze({ id: 'L3', label: '聚合',   minPx: 0,  step: 4, units: 1 }),
  ]);

  function clamp(v, lo, hi) {
    return v < lo ? lo : (v > hi ? hi : v);
  }

  function emptyRect() {
    return { x0: 0, z0: 0, x1: 0, z1: 0, i0: 0, j0: 0, i1: -1, j1: -1, tiles: 0 };
  }

  // 档位引用（id 字符串 / 下标 / LOD 对象）→ 下标；无法识别返回 -1
  function lodIndex(lod) {
    if (lod === null || lod === undefined) return -1;
    if (typeof lod === 'number') {
      return Number.isInteger(lod) && lod >= 0 && lod < LODS.length ? lod : -1;
    }
    if (typeof lod === 'string') {
      for (let k = 0; k < LODS.length; k++) if (LODS[k].id === lod) return k;
      return -1;
    }
    if (typeof lod === 'object') {
      if (typeof lod.id === 'string') {
        const byId = lodIndex(lod.id);
        if (byId >= 0) return byId;
      }
      for (let k = 0; k < LODS.length; k++) if (LODS[k] === lod) return k;
    }
    return -1;
  }

  // px/地块 → 档位；非有限值或非正数按最保守档（L3）处理
  function lodFor(pxPerTile) {
    const px = Number(pxPerTile);
    if (!Number.isFinite(px) || px <= 0) return LODS[LODS.length - 1];
    for (let k = 0; k < LODS.length; k++) {
      if (px >= LODS[k].minPx) return LODS[k];
    }
    return LODS[LODS.length - 1];
  }

  function resolveLod(lod) {
    const k = lodIndex(lod);
    return k >= 0 ? LODS[k] : LODS[LODS.length - 1];
  }

  // 地面视口矩形（中心 + 半宽半高，米）→ 夹到世界内的瓦片区间（含端点）
  function viewRect(cx, cz, halfW, halfH) {
    const x = Number(cx), z = Number(cz);
    const hw = Number(halfW), hh = Number(halfH);
    if (![x, z, hw, hh].every(Number.isFinite)) return emptyRect();

    const ax = Math.abs(hw), az = Math.abs(hh);
    if (x + ax <= 0 || x - ax >= WORLD_M || z + az <= 0 || z - az >= WORLD_M) return emptyRect();

    const x0 = clamp(x - ax, 0, WORLD_M);
    const x1 = clamp(x + ax, 0, WORLD_M);
    const z0 = clamp(z - az, 0, WORLD_M);
    const z1 = clamp(z + az, 0, WORLD_M);

    let i0 = clamp(Math.floor(x0 / PLOT_M), 0, GRID - 1);
    let i1 = clamp(Math.ceil(x1 / PLOT_M) - 1, 0, GRID - 1);
    let j0 = clamp(Math.floor(z0 / PLOT_M), 0, GRID - 1);
    let j1 = clamp(Math.ceil(z1 / PLOT_M) - 1, 0, GRID - 1);
    if (i1 < i0) i1 = i0;               // 零宽矩形仍归一到所在瓦片
    if (j1 < j0) j1 = j0;

    return {
      x0: x0, z0: z0, x1: x1, z1: z1,
      i0: i0, j0: j0, i1: i1, j1: j1,
      tiles: (i1 - i0 + 1) * (j1 - j0 + 1),
    };
  }

  // 可见瓦片 / 聚合块：按 step 对齐到粗网格（部分覆盖也算），保证不重不漏
  function visibleTiles(rect, lod) {
    const L = resolveLod(lod);
    const out = [];
    if (!rect || rect.tiles === 0) return out;

    const ri0 = Number(rect.i0), ri1 = Number(rect.i1);
    const rj0 = Number(rect.j0), rj1 = Number(rect.j1);
    if (![ri0, ri1, rj0, rj1].every(Number.isFinite)) return out;
    if (ri1 < 0 || ri0 > GRID - 1 || rj1 < 0 || rj0 > GRID - 1) return out;   // 与网格不相交

    const i0 = clamp(Math.floor(ri0), 0, GRID - 1);
    const i1 = clamp(Math.floor(ri1), 0, GRID - 1);
    const j0 = clamp(Math.floor(rj0), 0, GRID - 1);
    const j1 = clamp(Math.floor(rj1), 0, GRID - 1);
    if (i1 < i0 || j1 < j0) return out;

    const step = L.step;
    const ai = Math.floor(i0 / step) * step;
    const aj = Math.floor(j0 / step) * step;

    for (let j = aj; j <= j1; j += step) {
      for (let i = ai; i <= i1; i += step) {
        out.push({
          i: i,
          j: j,
          step: step,
          lod: L.id,
          id: T && typeof T.tileId === 'function' ? T.tileId(i, j) : null,
        });
      }
    }
    return out;
  }

  // 预算：缺省 / 非法 → 上限；显式值夹到 [0, MAX_UNITS]
  function frameBudget(budget) {
    if (budget === undefined || budget === null) return MAX_UNITS;
    const b = Number(budget);
    if (!Number.isFinite(b)) return MAX_UNITS;
    return clamp(Math.round(b), 0, MAX_UNITS);
  }

  // 一帧的绘制计划：自然档超预算时逐级降档（只降不升）
  function buildFrame(rect, pxPerTile, budget) {
    const limit = frameBudget(budget);
    let idx = lodIndex(lodFor(pxPerTile));
    if (idx < 0) idx = LODS.length - 1;

    let lod = LODS[idx];
    let tiles = visibleTiles(rect, lod);
    let degraded = false;

    while (tiles.length * lod.units > limit && idx < LODS.length - 1) {
      idx++;
      lod = LODS[idx];
      tiles = visibleTiles(rect, lod);
      degraded = true;
    }

    let units = tiles.length * lod.units;
    if (units > limit) {                // 预算 0 等极端值：本帧不画，档位仍报最粗
      tiles = [];
      units = 0;
    }

    return {
      lod: lod,
      step: lod.step,
      pxPerTile: Number(pxPerTile),
      tiles: tiles,
      count: tiles.length,
      units: units,
      budget: limit,
      maxUnits: MAX_UNITS,
      degraded: degraded,
    };
  }

  // 渲染相机（render.js 的 cam）→ 地面视口矩形：四角反投影到 y=0 平面
  function rectFromCam(cam, W, H) {
    const full = viewRect(WORLD_M / 2, WORLD_M / 2, WORLD_M / 2, WORLD_M / 2);
    if (!cam || !cam.eye || !(Number(W) > 0) || !(Number(H) > 0)) return full;

    const w = Number(W), h = Number(H);
    const eye = cam.eye;
    const fwd = cam.forward, right = cam.right, up = cam.upv;
    if (!eye || !fwd || !right || !up) return full;

    const fov = Number(cam.fov) > 0 ? Number(cam.fov) : 30;
    const aspect = Number(cam.aspect) > 0 ? Number(cam.aspect) : w / h;
    const padX = Number(cam.padX) || 0;
    const padY = Number(cam.padY) || 0;
    const tanF = Math.tan(fov * Math.PI / 360);

    const corners = [[0, 0], [w, 0], [w, h], [0, h]];
    let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;

    for (const [sx, sy] of corners) {
      const nx = ((sx - padX) / w) * 2 - 1;
      const ny = -((sy - padY) / h) * 2 + 1;
      const dcx = nx * aspect * tanF;
      const dcy = ny * tanF;
      const dir = {
        x: right.x * dcx + up.x * dcy + fwd.x,
        y: right.y * dcx + up.y * dcy + fwd.y,
        z: right.z * dcx + up.z * dcy + fwd.z,
      };
      if (Math.abs(dir.y) < 1e-6) continue;
      const t = -eye.y / dir.y;
      if (!(t > 0)) continue;
      const px = eye.x + dir.x * t;
      const pz = eye.z + dir.z * t;
      if (!Number.isFinite(px) || !Number.isFinite(pz)) continue;
      if (px < minX) minX = px;
      if (px > maxX) maxX = px;
      if (pz < minZ) minZ = pz;
      if (pz > maxZ) maxZ = pz;
    }

    if (!Number.isFinite(minX) || !Number.isFinite(minZ)) return full;
    return viewRect((minX + maxX) / 2, (minZ + maxZ) / 2, (maxX - minX) / 2, (maxZ - minZ) / 2);
  }

  return {
    GRID: GRID,
    PLOT_M: PLOT_M,
    WORLD_M: WORLD_M,
    MAX_UNITS: MAX_UNITS,
    LODS: LODS,
    lodIndex: lodIndex,
    lodFor: lodFor,
    viewRect: viewRect,
    visibleTiles: visibleTiles,
    buildFrame: buildFrame,
    rectFromCam: rectFromCam,
  };
});
