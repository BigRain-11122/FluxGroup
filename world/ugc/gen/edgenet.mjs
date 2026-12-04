/**
 * 区域边网（Edge Network）
 *
 * 这是"拼得上"的唯一保证：**边先生成，地块只是引用它**。
 * 8×8 区域 = 9×8 条竖边 + 8×9 条横边；A 的东边与 B 的西边是同一个对象，
 * 序列化后字面相等，J201/J202 必然通过——不需要"生成完再赌一把"。
 *
 * 边形状（与契约一致）：
 *   []                          → open
 *   [{kind:'wall', offset}]     → 边界墙
 *   [{kind:'road', offset, width}] → 道路（J201 按 offset/width 集合比对）
 */
import { rngFor, int } from './rng.mjs';

const PLOT_SIZE = 64;

function makeEdge(seed, orient, i, j) {
  const r = rngFor(seed, 'edge', orient, i, j);
  const roll = r() % 100;
  if (roll < 16) return [];                                   // 16% 开放，给公园/广场留口子
  if (roll < 30) return [{ kind: 'wall', offset: 32 }];        // 14% 边界墙
  const width = int(r, 4, 10);
  const offset = int(r, 8, PLOT_SIZE - width);                // 保证 offset+width ≤ 64
  return [{ kind: 'road', offset, width }];
}

export function buildEdgeNet(seed, cols, rows) {
  const v = [];   // v[i][j]：第 i 条竖边（i=0..cols），第 j 行
  for (let i = 0; i <= cols; i++) {
    v[i] = [];
    for (let j = 0; j < rows; j++) v[i][j] = makeEdge(seed, 'v', i, j);
  }
  const h = [];   // h[j][i]：第 j 条横边（j=0..rows），第 i 列
  for (let j = 0; j <= rows; j++) {
    h[j] = [];
    for (let i = 0; i < cols; i++) h[j][i] = makeEdge(seed, 'h', i, j);
  }
  return { seed, cols, rows, v, h };
}

/** 取某地块四边（同一对象被邻居共享，序列化后字面一致） */
export function plotEdges(net, x, y) {
  return {
    n: net.h[y][x],
    s: net.h[y + 1][x],
    w: net.v[x][y],
    e: net.v[x + 1][y],
  };
}

/** 边集合签名（和 rules/join.mjs 同口径），用于自检相邻是否匹配 */
export function edgeSet(edges) {
  const set = new Set();
  for (const e of edges || []) set.add(`${e.offset ?? 0}/${e.width ?? 0}`);
  return [...set].sort().join(',');
}
