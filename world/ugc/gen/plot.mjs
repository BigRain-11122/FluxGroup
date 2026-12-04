/**
 * 单块地块生成（edge-first）
 *
 * 输入：区域边网里的四边（同一对象，邻居共享）+ seed + 资产注册表
 * 输出：一份能过 validate-plot 的地块 JSON
 *
 * 生成顺序（固定，保证可复现）：
 *   1. 沿"道路边"铺广场（给入世提示 I201 一个合法解）
 *   2. 内部按 5 格步长的格点放建筑（互不重叠）
 *   3. 剩余空地按概率撒道具与居民
 * 预算：三角 ≤ 28000、内容 ≤ 120 件、种类 ≤ 12（契约上限是 30000/200/12，留余量）
 */
import { rngFor, int, pick } from './rng.mjs';
import { plotEdges } from './edgenet.mjs';

const G = 32;            // 32×32 格
const CELL_M = 2;        // 每格 2m
const MAX_TRIS = 28000;
const MAX_ITEMS = 120;
const MAX_KINDS = 12;

const SURFACE = ['plaza-01', 'grass-01', 'water-01'];
const BUILDING = ['res-01', 'res-02', 'shop-01', 'tower-01'];
const PROP = ['tree-01', 'lamp-01', 'bench-01', 'sign-01'];
const RESIDENT = ['npc-res', 'npc-shop', 'npc-bot', 'npc-walker'];

export function genPlot({ seed, domain = 'city-01', x, y, net, registry }) {
  const cols = net.cols;
  const seq = y * cols + x + 1;
  const plotId = `${domain}/p-${String(seq).padStart(4, '0')}`;
  const edges = plotEdges(net, x, y);
  const r = rngFor(seed, 'plot', x, y);

  const occ = new Array(G * G).fill(false);
  const content = [];
  const kinds = new Set();
  let tris = 0;

  const meta = (id) => registry.get(id);
  // 契约要求内容退线 MARGIN=2m（C107），且不许压线；这里同时约束"pos 在退线内"与"外沿不出退线"
  const MARGIN = 2;
  const fits = (a, gx, gz) => {
    if (gx < 0 || gz < 0 || gx + a.tiles[0] > G || gz + a.tiles[1] > G) return false;
    const x = gx * CELL_M + 1;
    const z = gz * CELL_M + 1;
    if (x < MARGIN || z < MARGIN) return false;
    if (x + (a.tiles[0] - 1) * CELL_M > 64 - MARGIN) return false;
    if (z + (a.tiles[1] - 1) * CELL_M > 64 - MARGIN) return false;
    for (let i = 0; i < a.tiles[0]; i++) {
      for (let j = 0; j < a.tiles[1]; j++) if (occ[(gx + i) * G + (gz + j)]) return false;
    }
    return true;
  };
  const put = (id, gx, gz) => {
    const a = meta(id);
    if (!a) return false;
    if (content.length >= MAX_ITEMS) return false;
    if (tris + (a.tris || 0) > MAX_TRIS) return false;
    if (!kinds.has(id) && kinds.size >= MAX_KINDS) return false;
    if (!fits(a, gx, gz)) return false;
    for (let i = 0; i < a.tiles[0]; i++) {
      for (let j = 0; j < a.tiles[1]; j++) occ[(gx + i) * G + (gz + j)] = true;
    }
    kinds.add(id);
    tris += a.tris || 0;
    content.push({
      kind: a.kind || 'prop',
      asset: id,
      sprite: id,
      tiles: [a.tiles[0], a.tiles[1]],
      pos: [gx * CELL_M + 1, 0, gz * CELL_M + 1],
    });
    return true;
  };

  // 1) 道路边 → 铺广场，保证"内部连得上"
  const side = { n: [0, 0], s: [0, G - 3], w: [0, 0], e: [G - 3, 0] };
  for (const k of ['n', 'e', 's', 'w']) {
    if (!(edges[k] || []).some(e => e.kind === 'road')) continue;
    const horizontal = (k === 'n' || k === 's');
    for (let t = 1; t < G - 3; t += 3) {
      const gx = horizontal ? t : side[k][0];
      const gz = horizontal ? side[k][1] : t;
      put('plaza-01', gx, gz);
    }
  }

  // 2) 内部建筑格点（步长 5，留出通道）
  for (let gz = 3; gz <= G - 5; gz += 5) {
    for (let gx = 3; gx <= G - 5; gx += 5) {
      if (r() % 100 < 42) continue;                 // 空一些，避免填满
      const id = pick(r, BUILDING);
      put(id, gx, gz);
    }
  }

  // 3) 空地撒道具 / 居民
  for (let gz = 0; gz < G; gz += 2) {
    for (let gx = 0; gx < G; gx += 2) {
      const roll = r() % 100;
      if (roll < 18) put(pick(r, PROP), gx, gz);
      else if (roll < 24) put(pick(r, RESIDENT), gx, gz);
      else if (roll < 27) put(pick(r, SURFACE), gx, gz);
    }
  }

  return {
    schema: 'flux.plot/1',
    id: plotId,
    author: { id: 'worldgen', name: '世界生成器' },
    version: 1,
    size: { w: 64, h: 64 },
    origin: { x: x * 64, z: y * 64 },
    terrain: { type: 'flat', elevation: 0 },
    edges,
    render: { mode: 'isometric2d', pxPerMeter: 8 },
    palette: pick(r, ['warm', 'cool', 'neutral', 'neon', 'mono']),
    budget: { tris, draws: kinds.size },
    content,
  };
}

export function genRegion({ seed, domain = 'city-01', cols = 8, rows = 8, net, registry }) {
  const plots = [];
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) plots.push(genPlot({ seed, domain, x, y, net, registry }));
  }
  return plots;
}
