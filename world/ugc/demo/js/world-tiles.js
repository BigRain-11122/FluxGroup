/* world-tiles.js — M5-1 世界瓦片数据层（纯数据；浏览器 / Node 同源）
 *
 * 只回答“索引 → 数据”：坐标、编号、确定性内容、共享边界接口与缓存。
 * 不碰 DOM、不读文件；渲染层（M5-2 / M5-3）只消费这里的返回对象。
 * 约定：返回的瓦片 / 边对象是共享缓存，调用方只读，不要就地修改。
 * 边界接口沿用 plot.schema.json 的 edgeList 形状：{ kind, offset, width }[]。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.worldTiles = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const GRID = 32;                       // 32×32 瓦片
  const PLOT_M = 64;                     // 每块 64m（与 schema size 一致）
  const WORLD_M = GRID * PLOT_M;
  const TILE_COUNT = GRID * GRID;
  const CITY = 'city-01';
  const TILE_SEED = 0x5eed;
  const EDGE_SEED_H = 11;
  const EDGE_SEED_V = 23;

  const KINDS = ['res', 'shop', 'park', 'farm', 'tower', 'plaza'];
  const PALETTES = ['warm', 'cool', 'neutral', 'neon', 'mono'];
  const EDGE_KINDS = ['road', 'open', 'wall'];
  const OPP = { n: 's', s: 'n', e: 'w', w: 'e' };

  const tileCache = new Map();
  const edgeCache = new Map();

  function inBounds(i, j) {
    return Number.isInteger(i) && Number.isInteger(j) &&
      i >= 0 && i < GRID && j >= 0 && j < GRID;
  }

  function tileIndex(i, j) {
    return inBounds(i, j) ? j * GRID + i : -1;
  }

  function tileId(i, j) {
    const idx = tileIndex(i, j);
    if (idx < 0) return null;
    return CITY + '/p-' + String(idx + 1).padStart(4, '0');
  }

  // 32 位整数哈希：同输入恒同输出，对坐标顺序敏感
  function hash32(a, b, seed) {
    let h = Math.imul(a | 0, 0x27d4eb2d) ^
      Math.imul(b | 0, 0x165667b1) ^
      Math.imul(seed | 0, 0x9e3779b1);
    h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
    h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
    return (h ^ (h >>> 16)) >>> 0;
  }

  // xorshift32：返回 [0,1) 的确定性序列
  function tileRandom(a, b, seed) {
    let s = hash32(a, b, seed === undefined ? 0 : seed);
    if (s === 0) s = 0x1f123bb5;
    return function () {
      s ^= (s << 13); s >>>= 0;
      s ^= (s >>> 17);
      s ^= (s << 5); s >>>= 0;
      return s / 4294967296;
    };
  }

  // 边按“边界”而非按瓦片生成：相邻两块引用同一条边（众包拼接前提）
  // 'h'：南北向分界，a=列 0..GRID-1，b=行分界 0..GRID
  // 'v'：东西向分界，a=列分界 0..GRID，b=行 0..GRID-1
  function edgeAt(orient, a, b) {
    if (orient !== 'h' && orient !== 'v') return null;
    if (!Number.isInteger(a) || !Number.isInteger(b)) return null;
    if (orient === 'h') {
      if (a < 0 || a >= GRID || b < 0 || b > GRID) return null;
    } else {
      if (a < 0 || a > GRID || b < 0 || b >= GRID) return null;
    }
    const key = orient + ':' + a + ':' + b;
    const hit = edgeCache.get(key);
    if (hit) return hit;
    const r = tileRandom(a, b, orient === 'h' ? EDGE_SEED_H : EDGE_SEED_V);
    const kind = EDGE_KINDS[Math.floor(r() * EDGE_KINDS.length)];
    const offset = 8 + Math.floor(r() * 49);   // 8..56
    const width = 4 + Math.floor(r() * 7);     // 4..10
    const list = [{ kind: kind, offset: offset, width: width }];
    edgeCache.set(key, list);
    return list;
  }

  function tileAt(i, j) {
    const idx = tileIndex(i, j);
    if (idx < 0) return null;
    const hit = tileCache.get(idx);
    if (hit) return hit;

    const r = tileRandom(i, j, TILE_SEED);
    const kind = KINDS[Math.floor(r() * KINDS.length)];
    const palette = PALETTES[Math.floor(r() * PALETTES.length)];
    const density = Math.round(r() * 1000) / 1000;

    const blocks = [];
    if (kind !== 'park') {
      const n = 2 + Math.floor(r() * 3);       // 2..4 个体块
      for (let k = 0; k < n; k++) {
        const w = 6 + Math.floor(r() * 15);     // 6..20m
        const d = 6 + Math.floor(r() * 15);
        const h = 6 + Math.floor(r() * 47);     // 6..52m
        const x = Math.floor(r() * (PLOT_M - w));
        const z = Math.floor(r() * (PLOT_M - d));
        blocks.push({ x: x, z: z, w: w, d: d, h: h });
      }
    }

    const tile = {
      i: i,
      j: j,
      index: idx,
      city: CITY,
      id: tileId(i, j),
      origin: { x: i * PLOT_M, z: j * PLOT_M },
      kind: kind,
      palette: palette,
      density: density,
      blocks: blocks,
      edges: {
        n: edgeAt('h', i, j),
        s: edgeAt('h', i, j + 1),
        w: edgeAt('v', i, j),
        e: edgeAt('v', i + 1, j)
      }
    };
    tileCache.set(idx, tile);
    return tile;
  }

  function resetCache() {
    const n = tileCache.size + edgeCache.size;
    tileCache.clear();
    edgeCache.clear();
    return n;
  }

  function cacheSize() {
    return { tiles: tileCache.size, edges: edgeCache.size };
  }

  return {
    GRID: GRID,
    PLOT_M: PLOT_M,
    WORLD_M: WORLD_M,
    TILE_COUNT: TILE_COUNT,
    CITY: CITY,
    KINDS: KINDS,
    PALETTES: PALETTES,
    EDGE_KINDS: EDGE_KINDS,
    OPP: OPP,
    inBounds: inBounds,
    tileIndex: tileIndex,
    tileId: tileId,
    hash32: hash32,
    tileRandom: tileRandom,
    edgeAt: edgeAt,
    tileAt: tileAt,
    resetCache: resetCache,
    cacheSize: cacheSize
  };
});
