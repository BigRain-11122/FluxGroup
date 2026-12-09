/* plot-districts.js — M30 官方样板街区 ×3（纯数据；浏览器 / Node 同源）
 *
 * 三个 8×8 街区（每街区 8×8 = 64 块地，三街区共 192 块）：
 *   骨架 skeleton = 街道边网 + 每块地的建筑/道具（四种母题确定性轮换）
 *   地标 landmark = 每街区一块，中央塔楼 + 四角广场 + 灯列
 *   预留 reserved = 每街区六块，只铺草与预留牌，留给玩家认领
 * 邻居共边（A.e 与 B.w 是同一对象序列化结果），官方件与玩家件用同一套机检。
 * 角色写在 extensions.district（schema 的第三方扩展位），不改契约、不改注册表。
 * 不碰 DOM、不读文件；返回对象只读，调用方不要就地修改。
 */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module && module.exports) module.exports = api;
  if (root) {
    root.UGC = root.UGC || {};
    root.UGC.plotDistricts = api;
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const GRID = 8;                 // 街区 8×8 地块
  const PLOT_M = 64;              // 每块 64m（与 schema size 一致）
  const WORLD_GRID = 32;          // 世界 32×32 地块
  const CITY = 'city-01';
  const ROLES = ['skeleton', 'landmark', 'reserved'];
  const PLOT_RE = /^[a-z0-9-]+\/p-[0-9]{4}$/;

  // 三个街区落在世界网格的对角位置，互不重叠、互不相邻（街区之间留空给未来扩展）
  const DISTRICTS = [
    { id: 'D1', name: '启明街区', anchor: { x: 0, z: 0 }, palette: 'warm', seed: 0x51a7 },
    { id: 'D2', name: '潮汐街区', anchor: { x: 12, z: 12 }, palette: 'cool', seed: 0x7c3b },
    { id: 'D3', name: '喧夜街区', anchor: { x: 20, z: 20 }, palette: 'neon', seed: 0x2d9e }
  ];

  // 资产元数据只用于预算 / 世界视图换算；真实入册以 assets.registry.json 为准。
  // 测试会逐项比对两者，防止这里悄悄漂移。
  const ASSET_META = {
    'plaza-01': { kind: 'surface', tiles: [3, 3], tris: 400, h: 0 },
    'grass-01': { kind: 'surface', tiles: [3, 3], tris: 60, h: 0 },
    'res-01': { kind: 'building', tiles: [2, 2], tris: 600, h: 12 },
    'res-02': { kind: 'building', tiles: [2, 3], tris: 550, h: 10 },
    'shop-01': { kind: 'building', tiles: [2, 3], tris: 500, h: 9 },
    'tower-01': { kind: 'building', tiles: [2, 2], tris: 900, h: 46 },
    'tree-01': { kind: 'prop', tiles: [1, 1], tris: 180, h: 5 },
    'lamp-01': { kind: 'prop', tiles: [1, 1], tris: 80, h: 4 },
    'bench-01': { kind: 'prop', tiles: [1, 1], tris: 90, h: 1 },
    'sign-01': { kind: 'prop', tiles: [1, 1], tris: 70, h: 3 },
    'npc-res': { kind: 'prop', tiles: [1, 1], tris: 120, h: 2 },
    'npc-shop': { kind: 'prop', tiles: [1, 1], tris: 120, h: 2 },
    'npc-bot': { kind: 'prop', tiles: [1, 1], tris: 120, h: 2 },
    'npc-walker': { kind: 'prop', tiles: [1, 1], tris: 120, h: 2 }
  };

  // 每街区一块地标、六块预留（坐标固定，便于玩家记住"哪儿还有空地"）
  const LANDMARK_AT = { x: 3, z: 3 };
  const RESERVED_AT = [[0, 0], [0, 1], [1, 0], [7, 7], [7, 6], [6, 7]];

  const VARIANTS = {
    residential: [
      { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [1, 0, 1] },
      { kind: 'building', asset: 'res-01', tiles: [2, 2], pos: [10, 0, 10] },
      { kind: 'building', asset: 'res-02', tiles: [2, 3], pos: [28, 0, 12] },
      { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [8, 0, 30] },
      { kind: 'prop', asset: 'bench-01', tiles: [1, 1], pos: [12, 0, 30] },
      { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [20, 0, 6] },
      { kind: 'prop', asset: 'npc-res', tiles: [1, 1], pos: [44, 0, 40] }
    ],
    commercial: [
      { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [1, 0, 1] },
      { kind: 'building', asset: 'shop-01', tiles: [2, 3], pos: [10, 0, 8] },
      { kind: 'building', asset: 'shop-01', tiles: [2, 3], pos: [26, 0, 8] },
      { kind: 'building', asset: 'shop-01', tiles: [2, 3], pos: [42, 0, 8] },
      { kind: 'prop', asset: 'sign-01', tiles: [1, 1], pos: [20, 0, 26] },
      { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [14, 0, 26] },
      { kind: 'prop', asset: 'npc-shop', tiles: [1, 1], pos: [34, 0, 30] },
      { kind: 'prop', asset: 'npc-walker', tiles: [1, 1], pos: [46, 0, 30] }
    ],
    civic: [
      { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [1, 0, 1] },
      { kind: 'surface', asset: 'grass-01', tiles: [3, 3], pos: [22, 0, 22] },
      { kind: 'building', asset: 'res-01', tiles: [2, 2], pos: [6, 0, 34] },
      { kind: 'building', asset: 'res-01', tiles: [2, 2], pos: [20, 0, 34] },
      { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [36, 0, 30] },
      { kind: 'prop', asset: 'bench-01', tiles: [1, 1], pos: [40, 0, 30] },
      { kind: 'prop', asset: 'npc-bot', tiles: [1, 1], pos: [14, 0, 20] },
      { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [28, 0, 20] }
    ],
    park: [
      { kind: 'surface', asset: 'grass-01', tiles: [3, 3], pos: [1, 0, 1] },
      { kind: 'surface', asset: 'grass-01', tiles: [3, 3], pos: [24, 0, 24] },
      { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [6, 0, 6] },
      { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [14, 0, 8] },
      { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [8, 0, 20] },
      { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [20, 0, 14] },
      { kind: 'prop', asset: 'bench-01', tiles: [1, 1], pos: [12, 0, 12] },
      { kind: 'prop', asset: 'npc-walker', tiles: [1, 1], pos: [30, 0, 30] },
      { kind: 'building', asset: 'res-01', tiles: [2, 2], pos: [40, 0, 40] }
    ]
  };
  const VARIANT_ORDER = ['residential', 'commercial', 'civic', 'park'];

  const LANDMARK_ITEMS = [
    { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [1, 0, 1] },
    { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [24, 0, 1] },
    { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [1, 0, 24] },
    { kind: 'surface', asset: 'plaza-01', tiles: [3, 3], pos: [24, 0, 24] },
    { kind: 'landmark', asset: 'tower-01', tiles: [2, 2], pos: [28, 0, 28] },
    { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [18, 0, 18] },
    { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [38, 0, 18] },
    { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [18, 0, 38] },
    { kind: 'prop', asset: 'lamp-01', tiles: [1, 1], pos: [38, 0, 38] },
    { kind: 'prop', asset: 'sign-01', tiles: [1, 1], pos: [30, 0, 22] },
    { kind: 'prop', asset: 'npc-bot', tiles: [1, 1], pos: [26, 0, 34] }
  ];

  const RESERVED_ITEMS = [
    { kind: 'surface', asset: 'grass-01', tiles: [3, 3], pos: [1, 0, 1] },
    { kind: 'prop', asset: 'sign-01', tiles: [1, 1], pos: [30, 0, 30] },
    { kind: 'prop', asset: 'tree-01', tiles: [1, 1], pos: [10, 0, 10] }
  ];

  function hash32(a, b, seed) {
    let h = Math.imul(a | 0, 0x27d4eb2d) ^
      Math.imul(b | 0, 0x165667b1) ^
      Math.imul(seed | 0, 0x9e3779b1);
    h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
    h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
    return (h ^ (h >>> 16)) >>> 0;
  }

  // FNV-1a 32：给街区内容一个稳定指纹（同输入恒同输出）
  function digest(value) {
    const text = JSON.stringify(value);
    let h = 0x811c9dc5;
    for (let i = 0; i < text.length; i++) {
      h ^= text.charCodeAt(i);
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    return 'h-' + h.toString(16).padStart(8, '0');
  }

  function cloneItems(list) {
    return list.map(function (it) {
      const out = { kind: it.kind, pos: it.pos.slice() };
      if (it.asset) out.asset = it.asset;
      if (it.tiles) out.tiles = it.tiles.slice();
      return out;
    });
  }

  function metaOf(id) {
    return Object.prototype.hasOwnProperty.call(ASSET_META, id) ? ASSET_META[id] : null;
  }

  function districtMeta(id) {
    for (let i = 0; i < DISTRICTS.length; i++) {
      if (DISTRICTS[i].id === id) return DISTRICTS[i];
    }
    return null;
  }

  function roleAt(x, z) {
    if (x === LANDMARK_AT.x && z === LANDMARK_AT.z) return 'landmark';
    for (let i = 0; i < RESERVED_AT.length; i++) {
      if (RESERVED_AT[i][0] === x && RESERVED_AT[i][1] === z) return 'reserved';
    }
    return 'skeleton';
  }

  // 街道骨架：偶数界线是主街，3/5 是巷口，其余是院墙；边界对象按界线缓存 → 邻居共边
  function edgeKind(boundary) {
    if (boundary % 2 === 0) return 'road';
    if (boundary === 3 || boundary === 5) return 'open';
    return 'wall';
  }

  function edgeList(kind) {
    if (kind === 'road') return [{ kind: 'road', offset: 28, width: 8 }];
    if (kind === 'wall') return [{ kind: 'wall', offset: 32 }];
    return [];
  }

  function budgetOf(content) {
    let tris = 0;
    const draws = new Set();
    for (let i = 0; i < content.length; i++) {
      const c = content[i];
      const meta = c.asset ? metaOf(c.asset) : null;
      if (meta) tris += meta.tris;
      else if (c.kind === 'road') tris += 40;
      if (c.asset) draws.add(c.asset);
      else draws.add(c.kind);
    }
    return {
      tris: Math.min(tris, 30000),
      draws: Math.min(draws.size, 12)
    };
  }

  function contentFor(role, x, z, seed) {
    if (role === 'landmark') return cloneItems(LANDMARK_ITEMS);
    if (role === 'reserved') return cloneItems(RESERVED_ITEMS);
    const pick = hash32(x, z, seed) % VARIANT_ORDER.length;
    return cloneItems(VARIANTS[VARIANT_ORDER[pick]]);
  }

  function buildDistrict(id) {
    const d = districtMeta(id);
    if (!d) return null;

    const vCache = new Map();
    const hCache = new Map();
    const edgeAt = function (orient, boundary, row) {
      const cache = orient === 'v' ? vCache : hCache;
      const key = boundary + ':' + row;
      const hit = cache.get(key);
      if (hit) return hit;
      const list = edgeList(edgeKind(boundary));
      cache.set(key, list);
      return list;
    };

    const plots = [];
    const byRole = { skeleton: 0, landmark: 0, reserved: 0 };
    let triTotal = 0;
    let maxTris = 0;

    for (let z = 0; z < GRID; z++) {
      for (let x = 0; x < GRID; x++) {
        const role = roleAt(x, z);
        const wx = d.anchor.x + x;
        const wz = d.anchor.z + z;
        const seq = wz * WORLD_GRID + wx + 1;
        const content = contentFor(role, x, z, d.seed);
        const budget = budgetOf(content);
        triTotal += budget.tris;
        if (budget.tris > maxTris) maxTris = budget.tris;
        byRole[role]++;

        plots.push({
          schema: 'flux.plot/1',
          id: CITY + '/p-' + String(seq).padStart(4, '0'),
          author: { id: 'worldgen', name: '官方样板' },
          version: 1,
          size: { w: PLOT_M, h: PLOT_M },
          origin: { x: wx * PLOT_M, z: wz * PLOT_M },
          terrain: { type: 'flat', elevation: 0 },
          edges: {
            n: edgeAt('h', z, x),
            e: edgeAt('v', x + 1, z),
            s: edgeAt('h', z + 1, x),
            w: edgeAt('v', x, z)
          },
          render: { mode: 'isometric2d', pxPerMeter: 8 },
          palette: d.palette,
          budget: budget,
          content: content,
          extensions: {
            district: d.id,
            districtName: d.name,
            role: role,
            localX: x,
            localY: z
          }
        });
      }
    }

    const hash = digest(plots.map(function (p) {
      return { id: p.id, origin: p.origin, role: p.extensions.role, content: p.content };
    }));

    return {
      id: d.id,
      name: d.name,
      domain: CITY,
      palette: d.palette,
      anchor: { x: d.anchor.x, z: d.anchor.z },
      cols: GRID,
      rows: GRID,
      count: plots.length,
      roles: byRole,
      stats: {
        plots: plots.length,
        triTotal: triTotal,
        maxTris: maxTris,
        maxDraws: plots.reduce(function (m, p) { return Math.max(m, p.budget.draws); }, 0),
        reserved: byRole.reserved,
        landmark: byRole.landmark
      },
      hash: hash,
      plots: plots
    };
  }

  function buildAll() {
    return DISTRICTS.map(function (d) { return buildDistrict(d.id); });
  }

  function plotAt(id, x, z) {
    if (!Number.isInteger(x) || !Number.isInteger(z)) return null;
    if (x < 0 || z < 0 || x >= GRID || z >= GRID) return null;
    const d = buildDistrict(id);
    if (!d) return null;
    return d.plots[z * GRID + x] || null;
  }

  // 8×8 街区 → 世界视图瓦片形状（world-tiles 同口径），供未来世界视图叠加
  function asTile(plot) {
    if (!plot || !plot.extensions) return null;
    const counts = {};
    const blocks = [];
    for (let i = 0; i < plot.content.length; i++) {
      const c = plot.content[i];
      const meta = c.asset ? metaOf(c.asset) : null;
      if (!meta) continue;
      if (meta.h > 0) {
        const t = c.tiles || meta.tiles || [1, 1];
        blocks.push({
          x: c.pos[0],
          z: c.pos[2],
          w: t[0] * 2,
          d: t[1] * 2,
          h: meta.h
        });
      }
      if (meta.kind === 'building') counts[c.asset] = (counts[c.asset] || 0) + 1;
    }
    const dominant = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a] || (a < b ? -1 : 1); })[0] || '';
    let kind = 'plaza';
    if (plot.extensions.role === 'landmark') kind = 'plaza';
    else if (/^res/.test(dominant)) kind = 'res';
    else if (/^shop/.test(dominant)) kind = 'shop';
    else if (/^tower/.test(dominant)) kind = 'tower';
    else if (plot.content.some(function (c) { return c.asset === 'grass-01'; })) kind = 'park';

    return {
      i: plot.extensions.localX,
      j: plot.extensions.localY,
      index: plot.extensions.localY * GRID + plot.extensions.localX,
      city: CITY,
      id: plot.id,
      origin: { x: plot.origin.x, z: plot.origin.z },
      kind: kind,
      palette: plot.palette,
      density: Math.min(1, Math.round((plot.content.length / 12) * 1000) / 1000),
      blocks: blocks,
      edges: plot.edges
    };
  }

  // 街区局部坐标 → 地块（越界 null）。可直接喂给订单扫描 / 世界视图
  function provider(id) {
    const d = buildDistrict(id);
    if (!d) return null;
    return function (x, z) { return (x >= 0 && z >= 0 && x < GRID && z < GRID) ? d.plots[z * GRID + x] : null; };
  }

  // 世界坐标（32×32）→ 样板街区地块；不在任何街区内返回 null
  function worldPlotAt(i, j) {
    if (!Number.isInteger(i) || !Number.isInteger(j)) return null;
    for (let k = 0; k < DISTRICTS.length; k++) {
      const d = DISTRICTS[k];
      const x = i - d.anchor.x;
      const z = j - d.anchor.z;
      if (x >= 0 && z >= 0 && x < GRID && z < GRID) {
        const built = buildDistrict(d.id);
        return built.plots[z * GRID + x];
      }
    }
    return null;
  }

  function validate(id) {
    const d = buildDistrict(id);
    if (!d) return { ok: false, code: 'E_DISTRICT', id: String(id), issues: ['没有这个街区'], plots: 0 };
    const issues = [];
    const seen = new Set();
    const margin = 2;

    if (d.plots.length !== GRID * GRID) issues.push('地块数不是 ' + (GRID * GRID));
    for (let z = 0; z < GRID; z++) {
      for (let x = 0; x < GRID; x++) {
        const p = d.plots[z * GRID + x];
        if (!PLOT_RE.test(p.id)) issues.push(p.id + ' 编号形状非法');
        if (seen.has(p.id)) issues.push(p.id + ' 编号重复');
        seen.add(p.id);
        if (p.origin.x !== (d.anchor.x + x) * PLOT_M || p.origin.z !== (d.anchor.z + z) * PLOT_M)
          issues.push(p.id + ' origin 与街区锚点不一致');
        if (p.budget.tris > 30000) issues.push(p.id + ' 超三角预算');
        if (p.budget.draws > 12) issues.push(p.id + ' 超批次预算');
        if (p.content.length > 200) issues.push(p.id + ' 内容超上限');
        for (let i = 0; i < p.content.length; i++) {
          const c = p.content[i];
          if (c.kind !== 'surface' && c.kind !== 'road') {
            if (!(c.pos[0] >= margin && c.pos[0] <= PLOT_M - margin
              && c.pos[2] >= margin && c.pos[2] <= PLOT_M - margin))
              issues.push(p.id + ' content[' + i + '] 越界');
          }
          if (c.asset && !metaOf(c.asset)) issues.push(p.id + ' 未登记资产 ' + c.asset);
        }
        if (x + 1 < GRID) {
          const next = d.plots[z * GRID + x + 1];
          if (JSON.stringify(p.edges.e) !== JSON.stringify(next.edges.w))
            issues.push(p.id + ' 东边与邻居西边不一致');
        }
        if (z + 1 < GRID) {
          const next = d.plots[(z + 1) * GRID + x];
          if (JSON.stringify(p.edges.s) !== JSON.stringify(next.edges.n))
            issues.push(p.id + ' 南边与邻居北边不一致');
        }
      }
    }
    if (d.roles.landmark !== 1) issues.push('地标数不是 1');
    if (d.roles.reserved < 1) issues.push('没有预留地块');
    if (d.roles.skeleton + d.roles.landmark + d.roles.reserved !== GRID * GRID)
      issues.push('角色计数之和不是 64');

    return {
      ok: issues.length === 0,
      code: issues.length === 0 ? 'OK' : 'E_SELFCHECK',
      id: d.id,
      plots: d.plots.length,
      issues: issues
    };
  }

  function summary(id) {
    const d = buildDistrict(id);
    if (!d) return '';
    return d.name + ' ' + d.id + ' · ' + d.cols + '×' + d.rows + '=' + d.count
      + ' · 骨架 ' + d.roles.skeleton + ' · 地标 ' + d.roles.landmark
      + ' · 预留 ' + d.roles.reserved + ' · 三角 ' + d.stats.triTotal;
  }

  return {
    GRID: GRID,
    PLOT_M: PLOT_M,
    WORLD_GRID: WORLD_GRID,
    CITY: CITY,
    ROLES: ROLES,
    DISTRICTS: DISTRICTS,
    ASSET_META: ASSET_META,
    LANDMARK_AT: LANDMARK_AT,
    RESERVED_AT: RESERVED_AT,
    hash32: hash32,
    digest: digest,
    districtMeta: districtMeta,
    buildDistrict: buildDistrict,
    buildAll: buildAll,
    plotAt: plotAt,
    provider: provider,
    worldPlotAt: worldPlotAt,
    asTile: asTile,
    validate: validate,
    summary: summary,
    format: summary
  };
});
