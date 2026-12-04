/**
 * 确定性随机（世界生成的地基）
 *
 * 规矩：
 *   - 不用 Math.random / Date / locale —— 同 seed 必须跨机逐字节一致
 *   - 每条边、每块地各自派生，互不共享随机流（新增一块不会改动别人）
 *   - 只用整数运算，结果不含浮点
 */
export function splitmix32(seed) {
  let a = seed >>> 0;
  return function next() {
    a = (a + 0x9E3779B9) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 16), 0x21f0aaad) >>> 0;
    t = Math.imul(t ^ (t >>> 15), 0x735a2d97) >>> 0;
    return (t ^ (t >>> 15)) >>> 0;
  };
}

/** 稳定的字符串→整数（FNV-1a），用于把 "v"/"plot" 这类标签揉进种子 */
export function hash32(...parts) {
  let h = 0x811c9dc5;
  for (const part of parts) {
    const s = String(part);
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    h ^= 0x2f;
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

/** 按 (seed, 标签…) 派生一个独立随机流 */
export function rngFor(seed, ...tags) {
  return splitmix32(hash32(seed, ...tags));
}

/** 从数组里按 rng 取一个 */
export function pick(rng, list) {
  return list[rng() % list.length];
}

/** [min, max] 闭区间整数 */
export function int(rng, min, max) {
  return min + (rng() % (max - min + 1));
}
