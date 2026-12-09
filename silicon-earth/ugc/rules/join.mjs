// 连接规则（J）：跨地块契约。这是众包能拼上的命门。
import { PLOT_SIZE, SIDE_LABEL } from './constants.mjs';

function setOf(list, kind) {
  return (list || [])
    .filter(e => e && e.kind === kind)
    .map(e => `${e.offset}/${e.width ?? 0}`)
    .sort()
    .join(',');
}

function adjacentSides(a, b) {
  if (!a?.origin || !b?.origin) return null;
  const dx = b.origin.x - a.origin.x;
  const dz = b.origin.z - a.origin.z;
  if (dx === PLOT_SIZE && dz === 0) return ['e', 'w'];
  if (dx === -PLOT_SIZE && dz === 0) return ['w', 'e'];
  if (dz === PLOT_SIZE && dx === 0) return ['s', 'n'];
  if (dz === -PLOT_SIZE && dx === 0) return ['n', 's'];
  return null;
}

export default {
  id: 'join',
  rules: [
    {
      code: 'J201',
      requires: 'neighbor',
      check(a, ctx) {
        const b = ctx.neighbor;
        if (!b) return [];
        const sides = adjacentSides(a, b);
        if (!sides) return [{ code: 'J203', level: 'info', msg: '两块地不相邻，跳过连接检查' }];

        const [sa, sb] = sides;
        const out = [];
        const pairs = [['road', 'J201'], ['water', 'J202']];
        for (const [kind, code] of pairs) {
          const va = setOf(a.edges?.[sa], kind);
          const vb = setOf(b.edges?.[sb], kind);
          if (va !== vb) {
            out.push({
              code,
              level: 'error',
              msg: `${SIDE_LABEL[sa]}边与邻居${SIDE_LABEL[sb]}边的 ${kind} 接口不匹配：[${va || '无'}] vs [${vb || '无'}]`,
              path: `edges.${sa}`
            });
          }
        }
        return out;
      }
    }
  ]
};
