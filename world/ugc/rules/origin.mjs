// 连接规则（J）：64m 网格归属（M43）。
// 一块地 = 一个 64×64m 格：同 origin、压格、跨格重叠都判 J204——众包世界里
// 「两块地抢同一块地皮」是装配阶段才炸的硬伤，必须在机检这一侧就拦掉。
//
// 为什么单开文件、不并进 rules/join.mjs：join.mjs 仍在 worker 的整文件哈希里
// （R50e 只放开了 validate-plot.mjs 与 test/cases/manifest.json），改它会被判
// tamper-protected 整轮回滚。新增规则文件 + 登记 PLUGIN_FILES 是引擎既有的扩展路径。
import { PLOT_SIZE } from './constants.mjs';

const span = (f) => `[${f.x},${f.x + f.w}]×[${f.z},${f.z + f.h}]`;

/**
 * 地块在世界里的占地矩形。
 * origin 不可解析时返回 null——形状由 S005（size）/ S006（origin）判，
 * 这条规则只判「两块合法地撞在一起」的几何后果，不重复报形状错误。
 */
export function footprintOf(plot) {
  if (!plot || typeof plot !== 'object' || Array.isArray(plot)) return null;
  const origin = plot.origin;
  if (!origin || typeof origin !== 'object' || Array.isArray(origin)) return null;
  const x = origin.x;
  const z = origin.z;
  if (typeof x !== 'number' || typeof z !== 'number' || !Number.isFinite(x) || !Number.isFinite(z)) return null;
  const size = plot.size;
  const w = size && typeof size === 'object' && !Array.isArray(size) && Number.isFinite(size.w) && size.w > 0
    ? size.w : PLOT_SIZE;
  const h = size && typeof size === 'object' && !Array.isArray(size) && Number.isFinite(size.h) && size.h > 0
    ? size.h : PLOT_SIZE;
  return { x, z, w, h };
}

/** 占地落在哪个 64m 网格格；负坐标向下取整（-1m 属于格 -1）。 */
export function cellOf(plot) {
  const f = footprintOf(plot);
  if (!f) return null;
  return { cx: Math.floor(f.x / PLOT_SIZE), cz: Math.floor(f.z / PLOT_SIZE) };
}

/** 两个占地矩形是否真重叠：贴边（a.x + a.w === b.x）不算，交给边契约管。 */
export function overlaps(a, b) {
  if (!a || !b) return false;
  return a.x < b.x + b.w && b.x < a.x + a.w && a.z < b.z + b.h && b.z < a.z + a.h;
}

export default {
  id: 'join-origin',
  rules: [
    {
      code: 'J204',
      requires: 'neighbor',
      check(a, ctx) {
        const b = ctx && ctx.neighbor;
        if (!b) return [];
        const fa = footprintOf(a);
        const fb = footprintOf(b);
        if (!fa || !fb) return [];

        if (fa.x === fb.x && fa.z === fb.z) {
          return [{
            code: 'J204',
            level: 'error',
            msg: `与邻居共享同一 origin（${fa.x},${fa.z}）：一块 ${PLOT_SIZE}m 网格只能挂一块地`,
            path: 'origin'
          }];
        }
        if (overlaps(fa, fb)) {
          return [{
            code: 'J204',
            level: 'error',
            msg: `与邻居的 ${PLOT_SIZE}m 网格重叠：本地块 ${span(fa)} vs 邻居 ${span(fb)}`,
            path: 'origin'
          }];
        }
        const ca = cellOf(a);
        const cb = cellOf(b);
        if (ca && cb && ca.cx === cb.cx && ca.cz === cb.cz) {
          return [{
            code: 'J204',
            level: 'error',
            msg: `与邻居同占 ${PLOT_SIZE}m 网格格（${ca.cx},${ca.cz}）：一格只能一块地`,
            path: 'origin'
          }];
        }
        return [];
      }
    }
  ]
};
