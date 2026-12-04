#!/usr/bin/env node
/**
 * components.mjs —— 构件生成器（相邻关系产生美术结果）
 *
 * 坐标约定（与团结定版机位一致）：
 *   x 向右、y 向上；**街道在 z < 0，店面朝 -z**，建筑体在 z ≥ 0。
 *   yaw 25° 的相机在街上（z<0），看向 +z，正好看到正立面与一侧山墙。
 *
 * 核心主张（CEO 2026-12-04）：
 *   玩家拉出 6 米雨棚 → 两端有端盖、中间是连续檐口、靠墙有连接件、下方有阴影代理；
 *   缩短 2 米，这些关系仍然成立。**不是六个相同的一米盒子排成一列。**
 *
 * 输出：{ model: Map<'x,y,z', matKey>, parts: [...], meta }
 */

export const VOXEL_M = 0.25;
const V = (m) => Math.round(m / VOXEL_M);

export const MATS = {
  ceramic: { albedo: [232, 228, 220], rough: 0.42 },   // 浅色陶瓷外壳
  metal: { albedo: [58, 62, 68], rough: 0.30 },        // 深色金属内衬
  glass: { albedo: [120, 190, 210], rough: 0.18, emissive: 1.0 }, // 半透明检修罩
  stone: { albedo: [150, 148, 143], rough: 0.78 },     // 人行道
  shadow: { albedo: [26, 28, 32], rough: 1.0 },        // 阴影/遮挡代理
  light: { albedo: [150, 220, 240], rough: 0.2, emissive: 1.0 },  // 状态光
};

function put(model, x, y, z, mat) { if (y >= 0) model.set(`${x},${y},${z}`, mat); }
function box(model, x0, x1, y0, y1, z0, z1, mat) {
  for (let x = x0; x <= x1; x++)
    for (let y = y0; y <= y1; y++)
      for (let z = z0; z <= z1; z++) put(model, x, y, z, mat);
}

/**
 * 雨棚：跨 [x0, x0+length]，悬挑在 z ∈ [-depth, 0]
 *  檐口连续 / 前檐连续 / 端盖仅两端 / 靠墙连接件 / 阴影代理
 */
export function awningSpan({ x0M, lengthM, depthM = 2.5, riseM = 2.6, thickM = 0.25 }) {
  const x0 = V(x0M), x1 = V(x0M + lengthM) - 1;
  const zFar = -(V(depthM) - 1), zNear = 0;
  const y = V(riseM);
  const t = Math.max(1, V(thickM));
  const model = new Map();
  const parts = [];

  const T2 = Math.max(t, V(0.5));
  box(model, x0, x1, y, y + T2 - 1, zFar, zNear, 'ceramic');            // 檐口板（连续，0.5m 厚）
  parts.push({ kind: 'cornice', spanM: [x0M, x0M + lengthM], y });

  box(model, x0, x1, y - V(0.75), y - 1, zFar, zFar + t - 1, 'ceramic'); // 前檐竖板（0.75m 高）
  box(model, x0, x1, y - V(0.75), y - V(0.5) - 1, zFar, zFar, 'metal');  // 前檐下沿深色压条
  parts.push({ kind: 'fascia', spanM: [x0M, x0M + lengthM], y });

  for (const x of [x0, x1]) {                                           // 端盖：仅两端
    box(model, x, x, y - V(1.0), y + T2 - 1, zFar, zNear, 'metal');
    parts.push({ kind: 'endcap', atM: x * VOXEL_M, y });
  }

  box(model, x0, x1, y - 1, y, 0, 0, 'metal');                          // 靠墙连接件（连续一条）
  parts.push({ kind: 'connector', spanM: [x0M, x0M + lengthM], y });

  box(model, x0, x1, 0, 0, zFar, -1, 'shadow');                         // 阴影代理
  parts.push({ kind: 'shadowProxy', spanM: [x0M, x0M + lengthM], depthM });

  return { model, parts, meta: { kind: 'awning', spanM: lengthM, depthM } };
}

/**
 * 店面墙：实体墙（z ∈ [0, T-1]）+ 凹入口（挖洞 + 门框包边）+ 可选外角
 */
export function facadeWall({ widthM = 12, heightM = 4.2, thickM = 0.75, recess = null, corner = false }) {
  const W = V(widthM), H = V(heightM), T = Math.max(1, V(thickM));
  const model = new Map();
  const parts = [];
  box(model, 0, W - 1, 0, H - 1, 0, T - 1, 'ceramic');
  box(model, 0, W - 1, 0, V(0.35) - 1, 0, 0, 'metal');              // 勒脚（深色，压住地面）
  box(model, 0, W - 1, H - V(0.3), H - 1, 0, 0, 'metal');           // 压顶（深色，收边）
  parts.push({ kind: 'wall', spanM: [0, widthM], heightM });

  if (recess) {
    const rx0 = V(recess.xM), rw = V(recess.widthM), rh = V(recess.heightM), rd = V(recess.depthM);
    for (let x = rx0; x < rx0 + rw; x++)
      for (let y = 0; y < rh; y++)
        for (let z = 0; z < rd; z++) model.delete(`${x},${y},${z}`);
    // 内衬：后壁 + 两侧 + 顶
    for (let x = rx0; x < rx0 + rw; x++) for (let y = 0; y < rh; y++) put(model, x, y, rd - 1, 'metal');
    for (let y = 0; y < rh; y++) for (let z = 1; z < rd - 1; z++) {
      put(model, rx0, y, z, 'metal'); put(model, rx0 + rw - 1, y, z, 'metal');
    }
    for (let x = rx0; x < rx0 + rw; x++) for (let z = 1; z < rd - 1; z++) put(model, x, rh - 1, z, 'metal');
    parts.push({ kind: 'recess', spanM: [recess.xM, recess.xM + recess.widthM], heightM: recess.heightM, depthM: recess.depthM });

    // 门框包边：洞口外缘一圈
    for (let y = 0; y < rh + 1; y++) { put(model, rx0 - 1, y, 0, 'metal'); put(model, rx0 + rw, y, 0, 'metal'); }
    for (let x = rx0 - 1; x <= rx0 + rw; x++) put(model, x, rh, 0, 'metal');
    parts.push({ kind: 'doorFrame', spanM: [recess.xM, recess.xM + recess.widthM], heightM: recess.heightM });
  }

  if (corner) {
    box(model, -T, -1, 0, H - 1, 0, T - 1, 'ceramic');
    parts.push({ kind: 'outerCorner', atM: 0, heightM });
  }
  return { model, parts, meta: { kind: 'facade', widthM, heightM } };
}

/** 检修托架：硅基居民把前臂放上去、合拢、门侧亮起状态光 */
export function serviceBracket({ xM, yM = 0.9, widthM = 0.75, depthM = 0.5 }) {
  const x0 = V(xM), w = Math.max(1, V(widthM)), zFar = -(V(depthM) - 1), y = V(yM);
  const model = new Map();
  box(model, x0, x0 + w - 1, y, y, zFar, 0, 'metal');        // 托板（悬挑）
  box(model, x0, x0, y - 1, y, 0, 0, 'metal');               // 靠墙支架
  box(model, x0 + w - 1, x0 + w - 1, y - 1, y, 0, 0, 'metal');
  box(model, x0, x0 + w - 1, y + 1, y + 1, -1, 0, 'glass');  // 检修罩
  box(model, x0 + w, x0 + w, y + 1, y + 1, 0, 0, 'light');   // 状态光
  return {
    model,
    parts: [{ kind: 'bracket', spanM: [xM, xM + widthM] }, { kind: 'visor', spanM: [xM, xM + widthM] }, { kind: 'statusLight', atM: xM + widthM }],
    meta: { kind: 'bracket' },
  };
}

/** 人行道一段（台面 0.15m） */
export function sidewalk({ widthM = 12, depthM = 3, curbM = 0.15 }) {
  const model = new Map();
  box(model, 0, V(widthM) - 1, 0, Math.max(0, V(curbM) - 1), -V(depthM), -1, 'stone');
  return { model, parts: [{ kind: 'sidewalk', spanM: [0, widthM], depthM }], meta: { kind: 'sidewalk' } };
}

/** 居民灰模：1.75m */
export function resident({ xM = 6, zM = -1.6, heightM = 1.75 }) {
  const model = new Map();
  const x = V(xM), z = V(zM), h = V(heightM);
  box(model, x, x + 1, 0, h - 1, z, z + 1, 'metal');
  box(model, x, x + 1, h, h + 1, z, z + 1, 'metal');
  return { model, parts: [{ kind: 'resident', atM: [xM, zM], heightM }], meta: { kind: 'resident' } };
}

export function merge(...comps) {
  const model = new Map();
  const parts = [];
  for (const c of comps) {
    for (const [k, v] of c.model) model.set(k, v);
    parts.push(...c.parts);
  }
  return { model, parts };
}
